from ..cache import cache_get, cache_set
from ..config import settings
from ..http_client import get_client


def _dig(data, *keys, default=None):
    """Walk nested dict keys explicitly, returning default on any missing step."""
    current = data
    for key in keys:
        if not isinstance(current, dict) or key not in current:
            return default
        current = current[key]
    return current if current is not None else default


async def _fetch(path: str, ttl: int, cache_key: str):
    cached = cache_get(cache_key)
    if cached is not None:
        return cached
    client = get_client()
    url = f"{settings.jolpica_base}/{path}"
    resp = await client.get(url)
    resp.raise_for_status()
    data = resp.json()
    cache_set(cache_key, data, ttl)
    return data


def _races(data):
    return _dig(data, "MRData", "RaceTable", "Races", default=[])


def _standings_lists(data):
    return _dig(data, "MRData", "StandingsTable", "StandingsLists", default=[])


async def get_next_race():
    data = await _fetch("current/next.json", settings.ttl_schedule, "jolpica:next")
    races = _races(data)
    return races[0] if races else None


async def get_schedule():
    data = await _fetch("current.json", settings.ttl_schedule, "jolpica:schedule")
    return _races(data)


async def get_last_results():
    data = await _fetch(
        "current/last/results.json", settings.ttl_results, "jolpica:last_results"
    )
    races = _races(data)
    return races[0] if races else None


async def get_driver_standings():
    data = await _fetch(
        "current/driverStandings.json",
        settings.ttl_standings,
        "jolpica:driver_standings",
    )
    lists = _standings_lists(data)
    return lists[0].get("DriverStandings", []) if lists else []


async def get_constructor_standings():
    data = await _fetch(
        "current/constructorStandings.json",
        settings.ttl_standings,
        "jolpica:constructor_standings",
    )
    lists = _standings_lists(data)
    return lists[0].get("ConstructorStandings", []) if lists else []
