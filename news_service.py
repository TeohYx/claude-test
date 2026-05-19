import html
import re
import time
from datetime import datetime, timezone
from typing import Optional

import feedparser
import httpx

RSS_FEEDS = [
    ("TechCrunch AI",    "https://techcrunch.com/category/artificial-intelligence/feed/"),
    ("VentureBeat AI",   "https://venturebeat.com/category/ai/feed/"),
    ("The Verge AI",     "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml"),
    ("Ars Technica",     "https://feeds.arstechnica.com/arstechnica/technology-lab"),
    ("MIT Tech Review",  "https://www.technologyreview.com/feed/"),
    ("Wired AI",         "https://www.wired.com/feed/tag/ai/latest/rss"),
    ("Reuters Tech",     "https://feeds.reuters.com/reuters/technologyNews"),
]

_HTML_TAG_RE = re.compile(r"<[^>]+>")
_IMG_SRC_RE  = re.compile(r'<img[^>]+src=["\']([^"\']+)["\']', re.IGNORECASE)

# ── Scoring ───────────────────────────────────────────────────────────────────

_IMPACT_KEYWORDS: list[tuple[float, list[str]]] = [
    (1.0, ["breakthrough", "first ever", "historic", "world first",
           "banned", "illegal", "shutdown", "existential", "crisis"]),
    (0.7, ["major", "significant", "landmark", "unprecedented",
           "billion", "trillion", "massive layoff", "acqui"]),
    (0.4, ["raises", "announces", "new model", "regulation",
           "warning", "risk", "concern", "study shows"]),
    (0.1, ["update", "version", "feature", "now available",
           "rolls out", "plugin", "integrates"]),
]

_CATEGORY_SCORES: dict[str, float] = {
    "Policy": 1.0, "Research": 0.9, "Robotics": 0.7,
    "LLMs": 0.6, "Business": 0.5, "Products": 0.3, "General": 0.2,
}

_SOURCE_SCORES: dict[str, float] = {
    "MIT Tech Review": 1.0, "Reuters Tech": 0.9, "Ars Technica": 0.8,
    "Wired AI": 0.6, "VentureBeat AI": 0.5, "The Verge AI": 0.4,
    "TechCrunch AI": 0.3,
}


def _score_recency(ts: float) -> float:
    age_h = (time.time() - ts) / 3600
    if age_h <= 3:   return 1.0
    if age_h <= 8:   return 0.8
    if age_h <= 16:  return 0.5
    if age_h <= 24:  return 0.2
    return 0.0


def _score_keywords(title: str, description: str) -> float:
    text = (title + " " + (description or "")).lower()
    for score, keywords in _IMPACT_KEYWORDS:
        if any(kw in text for kw in keywords):
            return score
    return 0.0


def _score_category(category: str) -> float:
    cats = [c.strip() for c in (category or "").split(",") if c.strip()]
    return max((_CATEGORY_SCORES.get(c, 0.2) for c in cats), default=0.2)


def _score_source(source: str) -> float:
    return _SOURCE_SCORES.get(source or "", 0.3)


def score_color(score: float) -> str:
    if score <= 0.1:
        return "red"
    if score < 0.5:
        return "orange"
    return "green"


def component_color(weighted: float, max_weight: float) -> str:
    return score_color(weighted)


def _compute_score(article: dict) -> tuple[float, dict]:
    recency  = _score_recency(article["_ts"])
    keyword  = _score_keywords(article["title"], article["description"])
    category = _score_category(article["category"])
    source   = _score_source(article["source"])
    breakdown = {
        "recency":  round(recency  * 0.3, 4),
        "impact":   round(keyword  * 0.4, 4),
        "category": round(category * 0.2, 4),
        "source":   round(source   * 0.1, 4),
    }
    return round(sum(breakdown.values()), 4), breakdown


# ── Category classification ────────────────────────────────────────────────────

CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "Policy":   ["regulation", "regulator", "law ", "ban ", "congress", "senate",
                 "european union", " eu ", "governance", "policy", "legal ",
                 "liability", "legislation", "copyright", "privacy", " act ",
                 "compliance", "antitrust"],
    "Research": ["paper", " study", "benchmark", "dataset", "arxiv",
                 "researcher", "scientist", "architecture", "breakthrough",
                 "university", "mit ", "stanford", "deepmind", "laboratory"],
    "Robotics": ["robot", "humanoid", "autonomous vehicle", "self-driving",
                 "drone", "embodied ai", "boston dynamics", "physical ai",
                 "automation", "mechanical arm"],
    "LLMs":     ["gpt", " llm", "large language model", "language model",
                 "chatgpt", "gemini", "claude", "llama", "mistral",
                 "openai", "anthropic", "chatbot", "generative ai",
                 "foundation model", "transformer", "reasoning model", "prompt"],
    "Business": ["funding", "acquisition", "acquir", "valuation", " ipo",
                 "revenue", " billion", " million", " raised", "investor",
                 "startup", "venture", "layoff", "partnership", "merger"],
    "Products": ["launch", "releases", "announced", "now available", "rolls out",
                 "new feature", "update", "version", "tool", "platform",
                 " api", "plugin", "integrat"],
}


def _classify(title: str, description: str) -> str:
    text = (title + " " + (description or "")).lower()
    matched = [cat for cat, kws in CATEGORY_KEYWORDS.items() if any(kw in text for kw in kws)]
    return ",".join(matched) if matched else "General"


def _strip_html(text: str) -> str:
    return _HTML_TAG_RE.sub("", text or "").strip()


def _parse_date(entry) -> Optional[datetime]:
    parsed = getattr(entry, "published_parsed", None) or getattr(entry, "updated_parsed", None)
    if parsed:
        try:
            return datetime.fromtimestamp(time.mktime(parsed), tz=timezone.utc)
        except Exception:
            pass
    return None


def _extract_image(entry) -> Optional[str]:
    for attr in ("media_content", "media_thumbnail"):
        items = entry.get(attr, [])
        if items and isinstance(items, list) and items[0].get("url"):
            return html.unescape(items[0]["url"])
    for enc in entry.get("enclosures", []):
        if "image" in enc.get("type", ""):
            url = enc.get("href") or enc.get("url")
            return html.unescape(url) if url else None
    for attr in ("content", "summary"):
        val = entry.get(attr)
        if isinstance(val, list):
            val = val[0].get("value", "") if val else ""
        m = _IMG_SRC_RE.search(val or "")
        if m:
            return html.unescape(m.group(1))
    return None


async def fetch_trending_ai_news() -> list[dict]:
    all_articles: list[dict] = []

    async with httpx.AsyncClient(timeout=20, follow_redirects=True) as client:
        for source_name, feed_url in RSS_FEEDS:
            try:
                resp = await client.get(
                    feed_url, headers={"User-Agent": "Mozilla/5.0 (compatible; AINewsDashboard/1.0)"}
                )
                if resp.status_code != 200:
                    continue
                feed = feedparser.parse(resp.text)
                for entry in feed.entries[:8]:
                    title = _strip_html(entry.get("title", ""))
                    if not title or title == "[Removed]":
                        continue
                    pub = _parse_date(entry)
                    desc = _strip_html(entry.get("summary", ""))[:280]
                    all_articles.append({
                        "title":       title,
                        "description": desc,
                        "url":         entry.get("link", ""),
                        "source":      source_name,
                        "publishedAt": pub.isoformat() if pub else None,
                        "image_url":   _extract_image(entry),
                        "_ts":         pub.timestamp() if pub else 0.0,
                        "category":    _classify(title, desc),
                    })
            except Exception as exc:
                print(f"[news_service] {source_name} failed: {exc}")

    # Score each article, deduplicate by URL, sort by impact score desc, take top 5
    for article in all_articles:
        score, breakdown = _compute_score(article)
        article["score"] = score
        article["score_breakdown"] = breakdown

    seen: set[str] = set()
    results: list[dict] = []
    for article in sorted(all_articles, key=lambda a: a["score"], reverse=True):
        url = article["url"]
        if url and url not in seen:
            seen.add(url)
            article.pop("_ts")
            results.append(article)
        if len(results) == 5:
            break

    return results
