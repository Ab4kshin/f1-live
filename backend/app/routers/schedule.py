from fastapi import APIRouter, Depends

from ..ratelimit import rate_limit
from ..services import jolpica

router = APIRouter(prefix="/api", tags=["schedule"], dependencies=[Depends(rate_limit)])


def _sessions(race):
    out = {}
    mapping = {
        "FirstPractice": "fp1",
        "SecondPractice": "fp2",
        "ThirdPractice": "fp3",
        "Qualifying": "qualifying",
        "Sprint": "sprint",
        "SprintQualifying": "sprint_qualifying",
    }
    for k, v in mapping.items():
        if k in race:
            out[v] = {"date": race[k].get("date"), "time": race[k].get("time")}
    out["race"] = {"date": race.get("date"), "time": race.get("time")}
    return out


def _fmt_race(race):
    if not race:
        return None
    circuit = race.get("Circuit") or {}
    location = circuit.get("Location") or {}
    return {
        "round": race.get("round"),
        "race_name": race.get("raceName"),
        "circuit": circuit.get("circuitName"),
        "locality": location.get("locality"),
        "country": location.get("country"),
        "date": race.get("date"),
        "time": race.get("time"),
        "sessions": _sessions(race),
    }


@router.get("/next-race")
async def next_race():
    try:
        race = await jolpica.get_next_race()
        return {"race": _fmt_race(race)}
    except Exception:
        return {"race": None, "error": "upstream_unavailable"}


@router.get("/schedule")
async def schedule():
    try:
        races = await jolpica.get_schedule()
        return {"races": [_fmt_race(r) for r in races]}
    except Exception:
        return {"races": [], "error": "upstream_unavailable"}
