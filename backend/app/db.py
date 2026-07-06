import os
import sqlite3
import threading

from .config import settings

_local = threading.local()


def get_conn() -> sqlite3.Connection:
    """Одно соединение на поток (SQLite не любит шаринг между потоками)."""
    conn = getattr(_local, "conn", None)
    if conn is None:
        os.makedirs(os.path.dirname(settings.db_path) or ".", exist_ok=True)
        conn = sqlite3.connect(settings.db_path, check_same_thread=False)
        conn.execute("PRAGMA journal_mode=WAL;")
        _local.conn = conn
    return conn


def init_db() -> None:
    conn = get_conn()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS api_cache (
            key        TEXT PRIMARY KEY,
            payload    TEXT NOT NULL,
            expires_at REAL NOT NULL
        );

        CREATE TABLE IF NOT EXISTS user_prefs (
            user_id    INTEGER PRIMARY KEY,
            timezone   TEXT DEFAULT 'UTC',
            lang       TEXT DEFAULT 'en',
            updated_at REAL
        );

        CREATE TABLE IF NOT EXISTS subscriptions (
            user_id      INTEGER PRIMARY KEY,
            chat_id      INTEGER,
            enabled      INTEGER DEFAULT 1,
            sessions     TEXT DEFAULT 'race,quali,sprint',
            timings      TEXT DEFAULT 'day,1h,10m',
            send_results INTEGER DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS favorites (
            user_id    INTEGER NOT NULL,
            kind       TEXT NOT NULL,
            ref_id     TEXT NOT NULL,
            created_at REAL,
            PRIMARY KEY (user_id, kind, ref_id)
        );

        CREATE TABLE IF NOT EXISTS sent_notifications (
            id         TEXT PRIMARY KEY,
            created_at REAL
        );
        """
    )
    conn.commit()
