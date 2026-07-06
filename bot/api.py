"""HTTP helpers for the F1 Live backend and datetime formatting utilities."""
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import httpx

from .settings import API_BASE_URL, logger


async def api_get(path: str):
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(f"{API_BASE_URL}{path}")
            r.raise_for_status()
            return r.json()
    except (httpx.HTTPError, ValueError) as e:
        logger.warning("API error %s: %s", path, e)
        return None


def fmt_dt(date_str, time_str, tz_name):
    """Format an ISO date + UTC time as a localized 'DD Mon HH:MM' string."""
    if not date_str:
        return "TBA"
    try:
        raw = f"{date_str}T{(time_str or '00:00:00Z')}".replace("Z", "+00:00")
        dt = datetime.fromisoformat(raw)
        return dt.astimezone(ZoneInfo(tz_name)).strftime("%d %b %H:%M")
    except (ValueError, TypeError):
        return date_str


def countdown(date_str, time_str):
    """Return a 'Xd Yh Zm' string until the given UTC datetime, or a fallback."""
    try:
        raw = f"{date_str}T{(time_str or '00:00:00Z')}".replace("Z", "+00:00")
        dt = datetime.fromisoformat(raw)
    except (ValueError, TypeError):
        return ""
    secs = int((dt - datetime.now(timezone.utc)).total_seconds())
    if secs <= 0:
        return "now / soon"
    days, rem = divmod(secs, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, _ = divmod(rem, 60)
    return f"{days}d {hours}h {minutes}m"
