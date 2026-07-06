import math
import time

from . import track_data

# Actual 2026 season grid (22 drivers, 11 teams, including Cadillac newcomer).
# Used only for mock live mode.
_DRIVERS = [
    (1, "VER", "Max Verstappen", "Red Bull Racing", "#3671C6"),
    (6, "HAD", "Isack Hadjar", "Red Bull Racing", "#3671C6"),
    (16, "LEC", "Charles Leclerc", "Ferrari", "#E8002D"),
    (44, "HAM", "Lewis Hamilton", "Ferrari", "#E8002D"),
    (63, "RUS", "George Russell", "Mercedes", "#27F4D2"),
    (12, "ANT", "Kimi Antonelli", "Mercedes", "#27F4D2"),
    (4, "NOR", "Lando Norris", "McLaren", "#FF8000"),
    (81, "PIA", "Oscar Piastri", "McLaren", "#FF8000"),
    (14, "ALO", "Fernando Alonso", "Aston Martin", "#229971"),
    (18, "STR", "Lance Stroll", "Aston Martin", "#229971"),
    (10, "GAS", "Pierre Gasly", "Alpine", "#0093CC"),
    (43, "COL", "Franco Colapinto", "Alpine", "#0093CC"),
    (23, "ALB", "Alexander Albon", "Williams", "#64C4FF"),
    (55, "SAI", "Carlos Sainz", "Williams", "#64C4FF"),
    (30, "LAW", "Liam Lawson", "Racing Bulls", "#6692FF"),
    (50, "LIN", "Arvid Lindblad", "Racing Bulls", "#6692FF"),
    (27, "HUL", "Nico Hulkenberg", "Audi", "#F50537"),
    (5, "BOR", "Gabriel Bortoleto", "Audi", "#F50537"),
    (31, "OCO", "Esteban Ocon", "Haas", "#B6BABD"),
    (87, "BEA", "Oliver Bearman", "Haas", "#B6BABD"),
    (11, "PER", "Sergio Perez", "Cadillac", "#E1E1E1"),
    (77, "BOT", "Valtteri Bottas", "Cadillac", "#E1E1E1"),
]

DEMO_LAP_SECONDS = 14.0  # how much real time one lap takes in the demo (slower = smoother, more realistic feel)
FINISH_SECONDS = 20.0  # how long the finish screen is shown before the next round

# Retirements as a fraction of race distance (works for any lap count):
# driver index in _DRIVERS -> fraction of total_laps when they retire.
_RETIREMENT_FRACS = {11: 0.15, 9: 0.42, 16: 0.79}  # COL, STR, HUL

# Full 2026 calendar (24 rounds), in season order: (location, country, laps).
# `location` must match a circuit registered in track_data (Location/Name).
_MOCK_CIRCUITS = [
    ("Melbourne", "Australia", 58),
    ("Shanghai", "China", 56),
    ("Suzuka", "Japan", 53),
    ("Sakhir", "Bahrain", 57),
    ("Jeddah", "Saudi Arabia", 50),
    ("Miami", "United States", 57),
    ("Montreal", "Canada", 70),
    ("Monaco", "Monaco", 78),
    ("Barcelona", "Spain", 66),
    ("Spielberg", "Austria", 71),
    ("Silverstone", "Great Britain", 52),
    ("Spa Francorchamps", "Belgium", 44),
    ("Budapest", "Hungary", 70),
    ("Zandvoort", "Netherlands", 72),
    ("Monza", "Italy", 53),
    ("Madrid", "Spain", 57),
    ("Baku", "Azerbaijan", 51),
    ("Singapore", "Singapore", 62),
    ("Austin", "United States", 56),
    ("Mexico City", "Mexico", 71),
    ("Sao Paulo", "Brazil", 71),
    ("Las Vegas", "United States", 50),
    ("Lusail", "Qatar", 57),
    ("Yas Marina", "Abu Dhabi", 58),
]


def _build_slots():
    slots = []
    offset = 0.0
    for location, country, laps in _MOCK_CIRCUITS:
        track = track_data.get_circuit(location)
        if track is None:
            continue
        run = laps * DEMO_LAP_SECONDS
        cycle = run + FINISH_SECONDS
        slots.append(
            {
                "location": location,
                "country": country,
                "laps": laps,
                "track": track,
                "run": run,
                "cycle": cycle,
                "start": offset,
            }
        )
        offset += cycle
    return slots, offset


_SLOTS, _TOTAL_CYCLE = _build_slots()


def _current_slot(t: float):
    rt = t % _TOTAL_CYCLE
    for slot in _SLOTS:
        local = rt - slot["start"]
        if local < slot["cycle"]:
            return slot, local
    last = _SLOTS[-1]
    return last, last["cycle"] - 0.001


def mock_track():
    """Full real track outline (closed loop) of the currently active circuit."""
    slot, _ = _current_slot(time.time())
    return track_data.track_points(slot["track"])


def _pace_score(i: int, tsec: float) -> float:
    """Lower is better in the order. Oscillation drives overtakes over time."""
    base = i * 1.0
    wobble = math.sin(tsec / 18.0 + i * 1.7) * 2.4 + math.sin(tsec / 6.5 + i * 0.5) * 0.9
    return base + wobble


def race_snapshot():
    """Current race state: active circuit, lap, order, retirements, finish."""
    t = time.time()
    slot, local = _current_slot(t)
    total_laps = slot["laps"]
    finished = local >= slot["run"]
    if finished:
        lap = total_laps
        eff = slot["run"] - 0.001
    else:
        lap = int(local / DEMO_LAP_SECONDS) + 1
        eff = local

    active = []
    retired = []
    for i, d in enumerate(_DRIVERS):
        frac = _RETIREMENT_FRACS.get(i)
        rl = max(1, round(frac * total_laps)) if frac is not None else None
        if rl is not None and lap >= rl:
            retired.append((i, d, rl))
        else:
            active.append((i, d))

    active.sort(key=lambda x: _pace_score(x[0], eff))
    # Retired drivers rank below active ones; later retirements rank higher.
    retired.sort(key=lambda x: -x[2])
    return {
        "t": t,
        "eff": eff,
        "lap": lap,
        "total_laps": total_laps,
        "finished": finished,
        "slot": slot,
        "active": active,
        "retired": retired,
    }


def mock_positions():
    snap = race_snapshot()
    rows = []
    pos = 1
    cum_gap = 0.0
    for rank, (i, d) in enumerate(snap["active"]):
        num, code, name, team, color = d
        if rank == 0:
            gap = "LEADER"
        else:
            cum_gap += 0.4 + 0.9 * (0.5 + 0.5 * math.sin(snap["t"] / 8.0 + i))
            gap = f"+{cum_gap:.3f}"
        rows.append(
            {
                "position": pos,
                "driver_number": num,
                "code": code,
                "name": name,
                "team": team,
                "team_color": color,
                "gap": gap,
                "status": "RUNNING",
            }
        )
        pos += 1
    for (i, d, rl) in snap["retired"]:
        num, code, name, team, color = d
        rows.append(
            {
                "position": pos,
                "driver_number": num,
                "code": code,
                "name": name,
                "team": team,
                "team_color": color,
                "gap": "DNF",
                "status": "DNF",
            }
        )
        pos += 1
    return rows


def mock_locations():
    """Running cars placed on the real track outline in race order.
    Retired cars are not shown on the map. Position changes smoothly over time.
    """
    snap = race_snapshot()
    t = snap["t"]
    order = snap["active"]
    n = max(len(order), 1)
    track = snap["slot"]["track"]
    lead_s = (t / DEMO_LAP_SECONDS) % 1.0
    pts = []
    for rank, (i, d) in enumerate(order):
        num, code, _n, _tm, color = d
        s = (lead_s - rank * (0.85 / n)) % 1.0
        x, y = track_data.point_at(track, s)
        pts.append(
            {
                "driver_number": num,
                "code": code,
                "team_color": color,
                # fraction of lap completed [0..1) — the frontend moves cars smoothly along the track line
                "s": round(s, 5),
                "x": round(x, 1),
                "y": round(y, 1),
            }
        )
    return pts


def mock_session():
    snap = race_snapshot()
    slot = snap["slot"]
    return {
        "session_name": "Race",
        "session_type": "Race",
        "country_name": slot["country"],
        "circuit_short_name": slot["location"],
        "date_start": None,
        "lap": snap["lap"],
        "total_laps": snap["total_laps"],
    }
