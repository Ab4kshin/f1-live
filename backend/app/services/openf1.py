import time
from datetime import datetime, timezone

from ..cache import cache_get, cache_set
from ..config import settings
from ..http_client import get_client

# --- OAuth2 token cache -----------------------------------------------------
# OpenF1 gates real-time data (session_key=latest during a live session)
# behind an authenticated sponsor account. We exchange username/password for a
# short-lived (~1h) Bearer token and cache it in memory, refreshing before it
# expires. Historical endpoints stay free, so if no creds are set we simply
# send no Authorization header.
_token: str | None = None
_token_expiry: float = 0.0


def has_credentials() -> bool:
    return bool(
        settings.openf1_token_url
        and settings.openf1_username
        and settings.openf1_password
    )


async def _get_token() -> str | None:
    global _token, _token_expiry
    if not has_credentials():
        return None
    now = time.time()
    # Reuse the cached token until ~60s before expiry.
    if _token and now < _token_expiry - 60:
        return _token
    client = get_client()
    resp = await client.post(
        settings.openf1_token_url,
        data={
            "grant_type": "password",
            "username": settings.openf1_username,
            "password": settings.openf1_password,
        },
    )
    resp.raise_for_status()
    payload = resp.json()
    _token = payload.get("access_token")
    try:
        expires_in = int(payload.get("expires_in", 3600))
    except (TypeError, ValueError):
        expires_in = 3600
    _token_expiry = now + expires_in
    return _token


async def _fetch(path: str, ttl: int, cache_key: str):
    cached = cache_get(cache_key)
    if cached is not None:
        return cached
    client = get_client()
    headers = {}
    token = await _get_token()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    url = f"{settings.openf1_base}/{path}"
    resp = await client.get(url, headers=headers)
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


async def get_pit():
    # Pit-lane stop events (date + duration). OpenF1 has no continuous
    # "currently in pit" flag, so callers treat a recent event as "in pit now".
    return await _fetch(
        "pit?session_key=latest", settings.ttl_live * 10, "openf1:pit"
    )
