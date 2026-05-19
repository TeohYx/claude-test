# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run dev server (auto-fetches today's news on startup)
uvicorn main:app --reload --port 8000

# Run on custom port
uvicorn main:app --port 3000
```

Visit `http://localhost:8000` after startup.

## Architecture

**No API key required** — news is pulled from public RSS feeds (TechCrunch, VentureBeat, The Verge, Ars Technica, MIT Tech Review, Wired, Reuters).

| File | Role |
|------|------|
| `main.py` | FastAPI app, routes, startup lifespan |
| `news_service.py` | Async RSS fetch → top 5 articles by recency |
| `database.py` | SQLite helpers (`news.db` created at runtime) |
| `scheduler.py` | APScheduler runs `_daily_fetch` every day at 08:00 |
| `static/index.html` | Single-file SPA — no build step |

**Startup flow**: `lifespan` in `main.py` calls `init_db()` → `start_scheduler()` → auto-fetches today if DB has no entries for today.

**API routes**:
- `GET /api/news/today` — today's top 5
- `GET /api/news/{date}` — history by date (`YYYY-MM-DD`)
- `GET /api/history` — list of all stored dates
- `POST /api/news/refresh` — re-fetch and overwrite today's entries

**Data flow**: `fetch_trending_ai_news()` fetches up to 8 entries from each feed concurrently, strips HTML, deduplicates by URL, returns top 5 sorted by `published_parsed` timestamp. `save_news()` clears existing rows for the date before inserting, so refresh is idempotent.

## Agent skills

### Issue tracker

Issues live in GitHub Issues (`TeohYx/claude-test`). See `docs/agents/issue-tracker.md`.

### Triage labels

Default five-label vocabulary (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

### Domain docs

Single-context — `CONTEXT.md` + `docs/adr/` at repo root. See `docs/agents/domain.md`.
