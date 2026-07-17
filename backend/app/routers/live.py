from datetime import datetime, timedelta, timezone

import httpx
from fastapi import APIRouter, Depends

from .. import mocks
from ..config import settings
from ..ratelimit import rate_limit
from ..services import jolpica, openf1

router = APIRouter(
    prefix="/api/live", tags=["live"], dependencies=[Depends(rate_limit)]
)

# Maps Jolpica's raw weekend-session keys to a short session-type tag.
_SCHEDULE_SESSION_KEYS = {
    "FirstPractice": "fp1",
    "SecondPractice": "fp2",
    "ThirdPractice": "fp3",
    "Qualifying": "qualifying",
    "SprintQualifying": "sprint_qualifying",
    "Sprint": "sprint",
}


def _parse_dt(date_str, time_str):
    if not date_str:
        return None
    try:
        raw = f"{date_str}T{(time_str or '00:00:00Z')}".replace("Z", "+00:00")
        return datetime.fromisoformat(raw)
    except (ValueError, TypeError):
        return None


async def _next_upcoming_session():
    """The true next session on the calendar (fp/quali/sprint/race), picked
    from Jolpica's schedule. OpenF1's "latest" session can be the most recent
    ONE THAT ALREADY HAPPENED, which is wrong to show as "next".
    """
    race = await jolpica.get_next_race()
    if not race:
        return None
    circuit = race.get("Circuit") or {}
    location = circuit.get("Location") or {}
    candidates = []
    for raw_key, stype in _SCHEDULE_SESSION_KEYS.items():
        sinfo = race.get(raw_key)
        if not sinfo:
            continue
        dt = _parse_dt(sinfo.get("date"), sinfo.get("time"))
        if dt:
            candidates.append((dt, stype))
    race_dt = _parse_dt(race.get("date"), race.get("time"))
    if race_dt:
        candidates.append((race_dt, "race"))
    now = datetime.now(timezone.utc)
    upcoming = sorted((c for c in candidates if c[0] >= now), key=lambda c: c[0])
    if not upcoming:
        return None
    dt, stype = upcoming[0]
    return {
        "session_name": stype,
        "session_type": stype,
        "country_name": location.get("country"),
        "circuit_short_name": circuit.get("circuitName"),
        "date_start": dt.isoformat(),
    }


def _latest_per_driver(rows, key="driver_number"):
    latest = {}
    for r in rows or []:
        dn = r.get(key)
        if dn is None:
            continue
        prev = latest.get(dn)
        if prev is None or (r.get("date", "") > prev.get("date", "")):
            latest[dn] = r
    return latest


# --- Retired / pit-lane inference --------------------------------------
# OpenF1's live endpoints have no explicit "retired" or "currently in pit"
# flag, so we infer both from timing gaps. These thresholds are heuristics
# and may need tuning against a real session:
#   - OUT: no fresh position/location sample compared to the rest of the
#     field for a while -> likely retired or parked in the garage.
#   - PIT: a pit-lane stop event landed very recently -> likely still in
#     the pit lane right now.
_STALE_AFTER = timedelta(seconds=45)
_PIT_WINDOW = timedelta(seconds=35)


def _parse_date(raw):
    if not raw:
        return None
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None


def _freshest_date(rows):
    dates = [d for d in (_parse_date(r.get("date")) for r in rows or []) if d]
    return max(dates) if dates else None


def _pit_drivers(pit_raw, reference):
    """Driver numbers with a pit-lane stop event inside the recent window."""
    if not reference:
        return set()
    out = set()
    for r in pit_raw or []:
        dt = _parse_date(r.get("date"))
        dn = r.get("driver_number")
        if dt is not None and dn is not None and reference - dt <= _PIT_WINDOW:
            out.add(dn)
    return out


@router.get("/status")
async def live_status():
    if settings.use_mock_live:
        snap = mocks.race_snapshot()
        return {
            "is_live": True,
            "session": mocks.mock_session(),
            "race_finished": snap["finished"],
            "mock": True,
        }
    try:
        session = await openf1.get_latest_session()
        live = openf1.is_session_live(session)
        if live:
            sess = {
                "session_name": session.get("session_name"),
                "session_type": session.get("session_type"),
                "country_name": session.get("country_name"),
                "circuit_short_name": session.get("circuit_short_name"),
                "date_start": session.get("date_start"),
            }
            return {"is_live": True, "session": sess, "mock": False}
        # Not live: show the real NEXT session from the schedule, not
        # OpenF1's "latest" session (which may already be in the past).
        upcoming = await _next_upcoming_session()
        return {"is_live": False, "session": upcoming, "mock": False}
    except httpx.HTTPStatusError as exc:
        # 401/403 from OpenF1 means real-time data needs an authenticated
        # (paid sponsor) account. Surface a distinct error so the client can
        # explain it instead of silently showing "no active session".
        if exc.response is not None and exc.response.status_code in (401, 403):
            upcoming = await _next_upcoming_session()
            return {
                "is_live": False,
                "session": upcoming,
                "error": "openf1_auth_required",
            }
        return {"is_live": False, "session": None, "error": "upstream_unavailable"}
    except Exception:
        return {"is_live": False, "session": None, "error": "upstream_unavailable"}


@router.get("/positions")
async def live_positions():
    if settings.use_mock_live:
        return {"positions": mocks.mock_positions(), "mock": True}
    try:
        drivers_raw = await openf1.get_drivers() or []
        pos_raw = await openf1.get_positions() or []
        int_raw = await openf1.get_intervals() or []
        pit_raw = await openf1.get_pit() or []
        dinfo = {d.get("driver_number"): d for d in drivers_raw}
        latest_pos = _latest_per_driver(pos_raw)
        latest_int = _latest_per_driver(int_raw)
        freshest = _freshest_date(pos_raw)
        pit_now = _pit_drivers(pit_raw, freshest)
        out = []
        for dn, p in latest_pos.items():
            d = dinfo.get(dn, {})
            interval = latest_int.get(dn, {})
            gap = interval.get("interval")
            row_date = _parse_date(p.get("date"))
            status = None
            if dn in pit_now:
                status = "PIT"
            elif freshest and row_date and (freshest - row_date) > _STALE_AFTER:
                status = "OUT"
            out.append(
                {
                    "position": p.get("position"),
                    "driver_number": dn,
                    "code": d.get("name_acronym"),
                    "name": d.get("full_name"),
                    "team": d.get("team_name"),
                    "team_color": f"#{d.get('team_colour')}" if d.get("team_colour") else "#888",
                    "gap": gap if gap is not None else "-",
                    "status": status,
                }
            )
        # Likely-retired/boxed drivers sink to the bottom, same as the mock feed.
        out.sort(
            key=lambda r: (
                r["status"] == "OUT",
                r["position"] is None,
                r["position"] or 999,
            )
        )
        return {"positions": out, "mock": False}
    except Exception:
        return {"positions": [], "error": "upstream_unavailable"}


@router.get("/map")
async def live_map():
    if settings.use_mock_live:
        return {
            "points": mocks.mock_locations(),
            "track": mocks.mock_track(),
            "lap_seconds": mocks.DEMO_LAP_SECONDS,
            "mock": True,
        }
    try:
        drivers_raw = await openf1.get_drivers() or []
        loc_raw = await openf1.get_locations() or []
        pit_raw = await openf1.get_pit() or []
        dinfo = {d.get("driver_number"): d for d in drivers_raw}
        latest = _latest_per_driver(loc_raw)
        freshest = _freshest_date(loc_raw)
        pit_now = _pit_drivers(pit_raw, freshest)
        pts = []
        for dn, l in latest.items():
            row_date = _parse_date(l.get("date"))
            is_stale = (
                freshest is not None
                and row_date is not None
                and (freshest - row_date) > _STALE_AFTER
            )
            if is_stale and dn not in pit_now:
                # Likely retired or parked in the garage -- hide from the map,
                # same as the mock feed does for retired cars.
                continue
            d = dinfo.get(dn, {})
            pts.append(
                {
                    "driver_number": dn,
                    "code": d.get("name_acronym"),
                    "team_color": f"#{d.get('team_colour')}" if d.get("team_colour") else "#888",
                    "x": l.get("x"),
                    "y": l.get("y"),
                }
            )
        return {"points": pts, "mock": False}
    except Exception:
        return {"points": [], "error": "upstream_unavailable"}
