import json
import time

from .db import get_conn


def cache_get(key: str):
    conn = get_conn()
    row = conn.execute(
        "SELECT payload, expires_at FROM api_cache WHERE key = ?", (key,)
    ).fetchone()
    if not row:
        return None
    payload, expires_at = row
    if expires_at < time.time():
        conn.execute("DELETE FROM api_cache WHERE key = ?", (key,))
        conn.commit()
        return None
    try:
        return json.loads(payload)
    except (ValueError, TypeError):
        return None


def cache_set(key: str, value, ttl: int) -> None:
    conn = get_conn()
    conn.execute(
        "INSERT OR REPLACE INTO api_cache(key, payload, expires_at) VALUES(?, ?, ?)",
        (key, json.dumps(value), time.time() + ttl),
    )
    conn.commit()
