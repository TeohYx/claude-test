# AI News Dashboard

Aggregates AI news from public RSS feeds, ranks articles by real-world impact, and displays them in a daily top-5 feed.

## Language

**Impact Score**:
A 0–1 weighted score representing how stunning or world-impactful a news article is.
_Avoid_: ranking score, relevance score, quality score

**Score Breakdown**:
The four weighted per-component contributions that sum to the Impact Score: recency, impact, category, source.
_Avoid_: score components, sub-scores

**Impact Keywords**:
Tier-based keywords in title and description that proxy for "stunning" content. Four tiers: 1.0 (breakthrough/crisis), 0.7 (major/unprecedented), 0.4 (regulation/warning), 0.1 (update/feature). Highest matched tier wins.
_Avoid_: signal keywords, content keywords

**Recency Score**:
Time-decay component of Impact Score. 0–3h=1.0, 3–8h=0.8, 8–16h=0.5, 16–24h=0.2, >24h=0.0.
_Avoid_: freshness score, time score

**Category Weight**:
Per-category multiplier reflecting real-world domain importance: Policy=1.0, Research=0.9, Robotics=0.7, LLMs=0.6, Business=0.5, Products=0.3, General=0.2.
_Avoid_: topic weight, category score

**Source Weight**:
Per-source multiplier reflecting editorial credibility: MIT Tech Review=1.0, Reuters Tech=0.9, Ars Technica=0.8, Wired AI=0.6, VentureBeat AI=0.5, The Verge AI=0.4, TechCrunch AI=0.3.
_Avoid_: publisher weight, feed weight

**Daily Top 5**:
The five highest-scoring articles for a given calendar date, stored and served after deduplication by URL.
_Avoid_: trending articles, top stories

## Relationships

- An **Article** has exactly one **Impact Score**
- An **Impact Score** has exactly one **Score Breakdown**
- A **Score Breakdown** is composed of four weighted components: recency (×0.3), impact keywords (×0.4), category (×0.2), source (×0.1)
- **Category Weight** and **Source Weight** are inputs to the **Score Breakdown**
- **Daily Top 5** is determined by sorting articles by **Impact Score** descending

## Example dialogue

> **Dev:** "Why did this Reuters article rank above the MIT Tech Review piece?"
> **Domain expert:** "Check the **Score Breakdown** — the Reuters article likely matched a tier-1 **Impact Keyword** like 'breakthrough', which contributes 0.4 to the **Impact Score**. MIT Tech Review has a higher **Source Weight** (1.0 vs 0.9), but that only contributes 0.1 to the total."
