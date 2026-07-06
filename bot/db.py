"""SQLite access for user language, timezone and reminder subscriptions.

The database file is shared with the backend so the Mini App and the bot see
the same timezone/preferences.
"""
import os
import sqlite3
import time

from .settings import DB_PATH


def db():
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS user_prefs (
            user_id INTEGER PRIMARY KEY, timezone TEXT DEFAULT 'UTC',
            lang TEXT DEFAULT 'en', updated_at REAL);
        CREATE TABLE IF NOT EXISTS subscriptions (
            user_id INTEGER PRIMARY KEY, chat_id INTEGER, enabled INTEGER DEFAULT 1,
            sessions TEXT DEFAULT 'race,quali,sprint', timings TEXT DEFAULT 'day,1h,10m',
            send_results INTEGER DEFAULT 1);
        CREATE TABLE IF NOT EXISTS sent_notifications (id TEXT PRIMARY KEY, created_at REAL);
        """
    )
    return conn


def get_lang(user_id: int) -> str:
    conn = db()
    row = conn.execute(
        "SELECT lang FROM user_prefs WHERE user_id = ?", (user_id,)
    ).fetchone()
    conn.close()
    return row[0] if row and row[0] else "en"


def get_tz(user_id: int) -> str:
    conn = db()
    row = conn.execute(
        "SELECT timezone FROM user_prefs WHERE user_id = ?", (user_id,)
    ).fetchone()
    conn.close()
    return row[0] if row and row[0] else "UTC"


def set_lang(user_id: int, lang: str):
    conn = db()
    conn.execute(
        """INSERT INTO user_prefs(user_id, lang, updated_at) VALUES(?,?,?)
           ON CONFLICT(user_id) DO UPDATE SET lang=excluded.lang,
           updated_at=excluded.updated_at""",
        (user_id, lang, time.time()),
    )
    conn.commit()
    conn.close()


def set_tz(user_id: int, tz: str):
    conn = db()
    conn.execute(
        """INSERT INTO user_prefs(user_id, timezone, updated_at) VALUES(?,?,?)
           ON CONFLICT(user_id) DO UPDATE SET timezone=excluded.timezone,
           updated_at=excluded.updated_at""",
        (user_id, tz, time.time()),
    )
    conn.commit()
    conn.close()


def has_prefs(user_id: int) -> bool:
    conn = db()
    row = conn.execute(
        "SELECT 1 FROM user_prefs WHERE user_id = ?", (user_id,)
    ).fetchone()
    conn.close()
    return bool(row)


def get_sub(user_id: int):
    conn = db()
    row = conn.execute(
        "SELECT enabled, sessions, timings, send_results FROM subscriptions WHERE user_id = ?",
        (user_id,),
    ).fetchone()
    conn.close()
    if not row:
        return {"enabled": 0, "sessions": set(), "timings": set(), "send_results": 1}
    return {
        "enabled": row[0],
        "sessions": set(filter(None, (row[1] or "").split(","))),
        "timings": set(filter(None, (row[2] or "").split(","))),
        "send_results": row[3],
    }


def save_sub(user_id: int, chat_id: int, sub: dict):
    conn = db()
    conn.execute(
        """INSERT INTO subscriptions(user_id, chat_id, enabled, sessions, timings, send_results)
           VALUES(?,?,?,?,?,?)
           ON CONFLICT(user_id) DO UPDATE SET chat_id=excluded.chat_id,
             enabled=excluded.enabled, sessions=excluded.sessions,
             timings=excluded.timings, send_results=excluded.send_results""",
        (
            user_id,
            chat_id,
            sub["enabled"],
            ",".join(sorted(sub["sessions"])),
            ",".join(sorted(sub["timings"])),
            sub["send_results"],
        ),
    )
    conn.commit()
    conn.close()


def already_sent(nid: str) -> bool:
    conn = db()
    row = conn.execute(
        "SELECT 1 FROM sent_notifications WHERE id = ?", (nid,)
    ).fetchone()
    if row:
        conn.close()
        return True
    conn.execute(
        "INSERT OR IGNORE INTO sent_notifications(id, created_at) VALUES(?,?)",
        (nid, time.time()),
    )
    conn.commit()
    conn.close()
    return False
