from fastapi import APIRouter, Depends

from ..ratelimit import rate_limit
from ..services import jolpica

router = APIRouter(prefix="/api", tags=["standings"], dependencies=[Depends(rate_limit)])


@router.get("/standings/drivers")
async def drivers_standings():
    try:
        rows = await jolpica.get_driver_standings()
        out = []
        for s in rows:
            drv = s.get("Driver", {})
            cons = s.get("Constructors", [{}])
            out.append(
                {
                    "position": s.get("position"),
                    "points": s.get("points"),
                    "wins": s.get("wins"),
                    "driver": f"{drv.get('givenName','')} {drv.get('familyName','')}".strip(),
                    "code": drv.get("code"),
                    "team": cons[-1].get("name") if cons else None,
                }
            )
        return {"standings": out}
    except Exception:
        return {"standings": [], "error": "upstream_unavailable"}


@router.get("/standings/constructors")
async def constructors_standings():
    try:
        rows = await jolpica.get_constructor_standings()
        out = []
        for s in rows:
            con = s.get("Constructor", {})
            out.append(
                {
                    "position": s.get("position"),
                    "points": s.get("points"),
                    "wins": s.get("wins"),
                    "team": con.get("name"),
                    "nationality": con.get("nationality"),
                }
            )
        return {"standings": out}
    except Exception:
        return {"standings": [], "error": "upstream_unavailable"}
