from datetime import datetime, timezone

from ..cache import cache_get, cache_set
from ..config import settings
from ..http_client import get_client


async def _fetch(path: str, ttl: int, cache_key: str):
    cached = cache_get(cache_key)
    if cached is not None:
        return cached
    client = get_client()
    url = f"{settings.openf1_base}/{path}"
    resp = await client.get(url)
    resp.raise_for_status()
    data = resp.json()
    cache_set(cache_key, data, ttl)
    return data


async def get_latest_session():
    data = await _fetch(
        "sessions?session_key=latest", settings.ttl_live, "openf1:latest_session"
    )
    if not data:
        return None
    return data[0] if isinstance(data, list) else data


def is_session_live(session) -> bool:
    if not session:
        return False
    try:
        start = datetime.fromisoformat(session["date_start"].replace("Z", "+00:00"))
        end = datetime.fromisoformat(session["date_end"].replace("Z", "+00:00"))
    except (KeyError, ValueError, AttributeError, TypeError):
        return False
    return start <= datetime.now(timezone.utc) <= end


async def get_drivers():
    return await _fetch(
        "drivers?session_key=latest", settings.ttl_live * 20, "openf1:drivers"
    )


async def get_positions():
    return await _fetch(
        "position?session_key=latest", settings.ttl_live, "openf1:position"
    )


async def get_intervals():
    return await _fetch(
        "intervals?session_key=latest", settings.ttl_live, "openf1:intervals"
    )


async def get_locations():
    return await _fetch(
        "location?session_key=latest", settings.ttl_live, "openf1:location"
    )
