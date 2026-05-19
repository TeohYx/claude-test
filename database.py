import json
import sqlite3
from pathlib import Path

DB_PATH = Path("news.db")


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS news_items (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                fetch_date   TEXT NOT NULL,
                rank         INTEGER NOT NULL,
                title        TEXT NOT NULL,
                description  TEXT,
                url          TEXT NOT NULL,
                source       TEXT,
                published_at TEXT,
                image_url    TEXT,
                category     TEXT,
                score        REAL DEFAULT 0,
                score_breakdown TEXT,
                created_at   TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(fetch_date, url)
            )
        """)
        for col, typedef in [
            ("category",        "TEXT"),
            ("score",           "REAL DEFAULT 0"),
            ("score_breakdown", "TEXT"),
        ]:
            try:
                conn.execute(f"ALTER TABLE news_items ADD COLUMN {col} {typedef}")
            except Exception:
                pass
        conn.commit()


def save_news(fetch_date: str, items: list[dict]):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("DELETE FROM news_items WHERE fetch_date = ?", (fetch_date,))
        for rank, item in enumerate(items[:5], 1):
            source = item.get("source")
            if isinstance(source, dict):
                source = source.get("name", "")
            breakdown = item.get("score_breakdown")
            conn.execute(
                """
                INSERT OR REPLACE INTO news_items
                    (fetch_date, rank, title, description, url, source, published_at,
                     image_url, category, score, score_breakdown)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    fetch_date, rank,
                    item.get("title", ""),
                    item.get("description", ""),
                    item.get("url", ""),
                    source,
                    item.get("publishedAt"),
                    item.get("image_url"),
                    item.get("category"),
                    item.get("score", 0.0),
                    json.dumps(breakdown) if breakdown else None,
                ),
            )
        conn.commit()


def get_news_by_date(fetch_date: str) -> list[dict]:
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT * FROM news_items WHERE fetch_date = ? ORDER BY rank",
            (fetch_date,),
        ).fetchall()
        return [dict(row) for row in rows]


def get_all_dates() -> list[str]:
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute(
            "SELECT DISTINCT fetch_date FROM news_items ORDER BY fetch_date DESC"
        ).fetchall()
        return [row[0] for row in rows]
