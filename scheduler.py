import asyncio
from datetime import date

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger


def _daily_fetch():
    from database import save_news
    from news_service import fetch_trending_ai_news

    try:
        articles = asyncio.run(fetch_trending_ai_news())
        today = str(date.today())
        save_news(today, articles)
        print(f"[scheduler] Stored {len(articles)} articles for {today}")
    except Exception as exc:
        print(f"[scheduler] Daily fetch failed: {exc}")


def start_scheduler() -> BackgroundScheduler:
    scheduler = BackgroundScheduler()
    scheduler.add_job(_daily_fetch, CronTrigger(hour=8, minute=0))
    scheduler.start()
    return scheduler
