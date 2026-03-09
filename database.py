"""Make Comics Fly — SQLite Database"""

import sqlite3
from datetime import datetime, timedelta, timezone

from config import DB_PATH


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS comics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            crawl_time TEXT NOT NULL,
            platform TEXT NOT NULL,
            chart_type TEXT NOT NULL,
            rank INTEGER NOT NULL,
            comic_id TEXT NOT NULL,
            title TEXT NOT NULL,
            author TEXT,
            style TEXT,
            fans INTEGER,
            last_ep INTEGER,
            is_finish INTEGER DEFAULT 0,
            cover_url TEXT,
            extra_json TEXT,
            UNIQUE(crawl_time, platform, chart_type, comic_id)
        );

        CREATE INDEX IF NOT EXISTS idx_comics_crawl
            ON comics(crawl_time, platform, chart_type);

        CREATE INDEX IF NOT EXISTS idx_comics_id
            ON comics(comic_id, platform, chart_type);

        CREATE TABLE IF NOT EXISTS crawl_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            crawl_time TEXT NOT NULL,
            platform TEXT NOT NULL,
            chart_type TEXT NOT NULL,
            count INTEGER DEFAULT 0,
            status TEXT DEFAULT 'ok',
            error TEXT,
            duration REAL
        );
    """)
    conn.commit()
    conn.close()


def insert_comics(crawl_time, platform, chart_type, items):
    conn = get_db()
    n = 0
    for item in items:
        try:
            conn.execute("""
                INSERT OR REPLACE INTO comics
                    (crawl_time, platform, chart_type, rank, comic_id,
                     title, author, style, fans, last_ep, is_finish, cover_url, extra_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                crawl_time, platform, chart_type,
                item.get('rank'), item.get('comic_id'),
                item.get('title'), item.get('author'),
                item.get('style'), item.get('fans'),
                item.get('last_ep'), int(item.get('is_finish', 0)),
                item.get('cover_url'), item.get('extra_json'),
            ))
            n += 1
        except Exception as e:
            print(f"  ⚠️ DB insert error for {item.get('title')}: {e}")
    conn.commit()
    conn.close()
    return n


def log_crawl(crawl_time, platform, chart_type, count, status='ok', error=None, duration=None):
    conn = get_db()
    conn.execute("""
        INSERT INTO crawl_log (crawl_time, platform, chart_type, count, status, error, duration)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (crawl_time, platform, chart_type, count, status, error, duration))
    conn.commit()
    conn.close()


def get_latest_crawl_time(platform=None, chart_type=None):
    conn = get_db()
    if platform and chart_type:
        row = conn.execute(
            "SELECT MAX(crawl_time) as t FROM comics WHERE platform=? AND chart_type=?",
            (platform, chart_type)
        ).fetchone()
    else:
        row = conn.execute("SELECT MAX(crawl_time) as t FROM comics").fetchone()
    conn.close()
    return row['t'] if row else None


def get_previous_crawl_time(current_time, platform, chart_type):
    conn = get_db()
    row = conn.execute("""
        SELECT MAX(crawl_time) as t FROM comics
        WHERE platform=? AND chart_type=? AND crawl_time<?
    """, (platform, chart_type, current_time)).fetchone()
    conn.close()
    return row['t'] if row else None


def get_comics_at(crawl_time, platform, chart_type):
    conn = get_db()
    rows = conn.execute("""
        SELECT * FROM comics
        WHERE crawl_time=? AND platform=? AND chart_type=?
        ORDER BY rank
    """, (crawl_time, platform, chart_type)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_all_crawl_times(days=7):
    conn = get_db()
    since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    rows = conn.execute(
        "SELECT DISTINCT crawl_time FROM comics WHERE crawl_time>=? ORDER BY crawl_time",
        (since,)
    ).fetchall()
    conn.close()
    return [r['crawl_time'] for r in rows]


def get_all_chart_keys_at(crawl_time):
    conn = get_db()
    rows = conn.execute(
        "SELECT DISTINCT platform, chart_type FROM comics WHERE crawl_time=?",
        (crawl_time,)
    ).fetchall()
    conn.close()
    return [(r['platform'], r['chart_type']) for r in rows]


def get_comic_history(comic_id, platform, chart_type, days=30):
    conn = get_db()
    since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    rows = conn.execute("""
        SELECT crawl_time, rank FROM comics
        WHERE comic_id=? AND platform=? AND chart_type=? AND crawl_time>=?
        ORDER BY crawl_time
    """, (comic_id, platform, chart_type, since)).fetchall()
    conn.close()
    return [dict(r) for r in rows]
