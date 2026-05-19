import json
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from database import get_all_dates, get_news_by_date, init_db, save_news
from news_service import component_color, fetch_trending_ai_news, score_color
from scheduler import start_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    start_scheduler()
    today = str(date.today())
    if not get_news_by_date(today):
        try:
            articles = await fetch_trending_ai_news()
            save_news(today, articles)
            print(f"[startup] Fetched {len(articles)} articles for {today}")
        except Exception as exc:
            print(f"[startup] Initial fetch failed: {exc}")
    yield


app = FastAPI(title="AI News Dashboard", lifespan=lifespan)
app.mount("/static", StaticFiles(directory="static"), name="static")


def _parse_categories(article: dict) -> dict:
    raw = article.pop("category", None) or ""
    article["categories"] = [c for c in raw.split(",") if c] or ["General"]
    raw_breakdown = article.get("score_breakdown")
    if isinstance(raw_breakdown, str):
        try:
            article["score_breakdown"] = json.loads(raw_breakdown)
        except Exception:
            article["score_breakdown"] = {}
    article["score_color"] = score_color(article.get("score") or 0.0)
    b = article.get("score_breakdown") or {}
    if b:
        article["component_colors"] = {
            "impact":   component_color(b.get("impact",   0.0), 0.4),
            "category": component_color(b.get("category", 0.0), 0.2),
            "source":   component_color(b.get("source",   0.0), 0.1),
            "recency":  component_color(b.get("recency",  0.0), 0.3),
        }
    return article


@app.get("/", include_in_schema=False)
async def index():
    return FileResponse("static/index.html")


@app.get("/api/news/today")
async def get_today(category: Optional[str] = Query(None)):
    today = str(date.today())
    articles = [_parse_categories(a) for a in get_news_by_date(today)]
    if category:
        articles = [a for a in articles if category in a["categories"]]
    return {"date": today, "articles": articles}


@app.get("/api/history")
async def get_history():
    return {"dates": get_all_dates()}


@app.get("/api/news/{fetch_date}")
async def get_by_date(fetch_date: str, category: Optional[str] = Query(None)):
    articles = [_parse_categories(a) for a in get_news_by_date(fetch_date)]
    if not articles:
        raise HTTPException(status_code=404, detail="No news stored for this date")
    if category:
        articles = [a for a in articles if category in a["categories"]]
    return {"date": fetch_date, "articles": articles}


@app.post("/api/news/refresh")
async def refresh():
    today = str(date.today())
    try:
        articles = await fetch_trending_ai_news()
        save_news(today, articles)
        return {"status": "ok", "count": len(articles), "date": today}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))
