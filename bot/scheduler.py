"""Background reminders: scan the next race and notify subscribers on time.

Handles two kinds of pushes, both de-duplicated via ``sent_notifications``:
- pre-session reminders (day / 1h / 10m / at start), and
- "results ready" pings a while after a session's start (the "send_results"
  toggle). Results rely on the session still being part of /api/next-race, which
  covers practice/quali/sprint reliably during a race weekend.
"""
from dataclasses import dataclass
from datetime import datetime, timezone

from aiogram.exceptions import TelegramAPIError

from .api import api_get, fmt_dt
from .core import bot
from .db import already_sent, db, get_lang, get_tz
from .keyboards import kb_open_app
from .locales import t
from .settings import (
    RESULTS_AFTER_SECONDS,
    SESSION_FIELD_MAP,
    TIMING_SECONDS,
    logger,
)


@dataclass
class RaceCtx:
    """Race-wide context shared across every subscriber in one scan."""

    race: dict
    sessions: dict
    now: datetime


@dataclass
class Subscriber:
    """A single subscriber and their reminder preferences."""

    uid: int
    chat_id: int
    lang: str
    tz: str
    sessions: set
    timings: set
    send_results: int


async def check_reminders():
    data = await api_get("/api/next-race")
    race = (data or {}).get("race")
    if not race:
        return
    ctx = RaceCtx(
        race=race,
        sessions=race.get("sessions", {}),
        now=datetime.now(timezone.utc),
    )

    conn = db()
    rows = conn.execute(
        "SELECT user_id, chat_id, sessions, timings, send_results "
        "FROM subscriptions WHERE enabled = 1"
    ).fetchall()
    conn.close()

    for uid, chat_id, sess_csv, tim_csv, send_results in rows:
        sub = Subscriber(
            uid=uid,
            chat_id=chat_id,
            lang=get_lang(uid),
            tz=get_tz(uid),
            sessions=set(filter(None, (sess_csv or "").split(","))),
            timings=set(filter(None, (tim_csv or "").split(","))),
            send_results=send_results,
        )
        await _notify_user(ctx, sub)


async def _notify_user(ctx: RaceCtx, sub: Subscriber):
    for skey, sinfo in ctx.sessions.items():
        stype = SESSION_FIELD_MAP.get(skey)
        if not stype or stype not in sub.sessions or not sinfo.get("date"):
            continue
        start_dt = _parse_start(sinfo)
        if start_dt is None:
            continue
        secs_to = (start_dt - ctx.now).total_seconds()
        await _maybe_reminder(ctx, sub, skey, sinfo, stype, secs_to)
        if sub.send_results:
            await _maybe_results(ctx, sub, skey, sinfo, stype, secs_to)


async def _maybe_reminder(ctx, sub, skey, sinfo, stype, secs_to):
    for tkey in sub.timings:
        target = TIMING_SECONDS[tkey]
        if target <= secs_to < target + 60:
            await _send_reminder(ctx, sub, skey, sinfo, stype, tkey)


async def _maybe_results(ctx, sub, skey, sinfo, stype, secs_to):
    # secs_to is negative once the session has started; time since start = -secs_to
    since_start = -secs_to
    delay = RESULTS_AFTER_SECONDS.get(stype, 7200)
    if delay <= since_start < delay + 60:
        await _send_results(ctx, sub, skey, sinfo, stype)


def _parse_start(sinfo):
    try:
        raw = f"{sinfo['date']}T{(sinfo.get('time') or '00:00:00Z')}".replace("Z", "+00:00")
        return datetime.fromisoformat(raw)
    except (ValueError, TypeError):
        return None


async def _send_reminder(ctx: RaceCtx, sub: Subscriber, skey, sinfo, stype, tkey):
    nid = f"rem:{sub.uid}:{skey}:{tkey}:{sinfo['date']}"
    if already_sent(nid):
        return
    when = fmt_dt(sinfo.get("date"), sinfo.get("time"), sub.tz)
    text = t(
        sub.lang,
        "reminder_msg",
        session=t(sub.lang, "session_" + stype),
        race=ctx.race.get("race_name", ""),
        rel=t(sub.lang, "timing_" + tkey),
        when=when,
    )
    await _push(sub, text, "reminder")


async def _send_results(ctx: RaceCtx, sub: Subscriber, skey, sinfo, stype):
    nid = f"res:{sub.uid}:{skey}:{sinfo['date']}"
    if already_sent(nid):
        return
    text = t(
        sub.lang,
        "results_msg",
        session=t(sub.lang, "session_" + stype),
        race=ctx.race.get("race_name", ""),
    )
    await _push(sub, text, "results")


async def _push(sub: Subscriber, text: str, kind: str):
    try:
        await bot.send_message(
            sub.chat_id or sub.uid, text, reply_markup=kb_open_app(sub.lang)
        )
    except TelegramAPIError as e:
        logger.warning("send %s failed for %s: %s", kind, sub.uid, e)
