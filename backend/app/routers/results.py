from fastapi import APIRouter, Depends

from ..ratelimit import rate_limit
from ..services import jolpica

router = APIRouter(prefix="/api", tags=["results"], dependencies=[Depends(rate_limit)])


def _fmt_result(r):
    drv = r.get("Driver") or {}
    con = r.get("Constructor") or {}
    time_info = r.get("Time") or {}
    return {
        "position": r.get("position"),
        "driver": f"{drv.get('givenName','')} {drv.get('familyName','')}".strip(),
        "code": drv.get("code"),
        "team": con.get("name"),
        "time": time_info.get("time") if time_info else r.get("status"),
        "points": r.get("points"),
        "status": r.get("status"),
    }


@router.get("/results/last")
async def last_results():
    try:
        race = await jolpica.get_last_results()
        if not race:
            return {"race": None}
        circuit = race.get("Circuit") or {}
        return {
            "race": {
                "race_name": race.get("raceName"),
                "circuit": circuit.get("circuitName"),
                "date": race.get("date"),
                "round": race.get("round"),
                "results": [_fmt_result(r) for r in race.get("Results", [])],
            }
        }
    except Exception:
        return {"race": None, "error": "upstream_unavailable"}
