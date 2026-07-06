"""F1 Live Telegram bot: wires commands, callbacks and the reminder scheduler.

Onboarding is a single, self-editing message (language -> timezone -> reminders
-> done) so no stale keyboards are ever left "hanging" in the chat.
"""
import asyncio

from aiogram import F
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    WebAppInfo,
)
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from .api import api_get, countdown, fmt_dt
from .core import bot, dp
from .db import (
    get_lang,
    get_sub,
    get_tz,
    has_prefs,
    save_sub,
    set_lang,
    set_tz,
)
from .keyboards import (
    kb_language,
    kb_open_app,
    kb_reminders,
    kb_settings,
    kb_timezone,
)
from .locales import t
from .scheduler import check_reminders
from .settings import API_BASE_URL, WEBAPP_URL, logger

DEFAULT_SUB = {
    "enabled": 1,
    "sessions": {"race", "quali", "sprint"},
    "timings": {"day", "1h", "10m"},
    "send_results": 1,
}


async def _safe_edit(message: Message, text: str, kb=None):
    """Edit a message in place; fall back to sending a new one if needed.

    Editing keeps the onboarding flow inside one message so previous steps
    (e.g. the language picker) never linger with live buttons.
    """
    try:
        await message.edit_text(text, reply_markup=kb)
    except TelegramBadRequest as e:
        logger.debug("edit failed, sending new message: %s", e)
        await message.answer(text, reply_markup=kb)


# --------------------------------------------------------------------------- #
# /start + onboarding
# --------------------------------------------------------------------------- #
@dp.message(Command("start"))
async def cmd_start(msg: Message):
    if has_prefs(msg.from_user.id):
        await show_main(msg)
    else:
        await msg.answer(t("en", "choose_language"), reply_markup=kb_language())


async def show_main(msg_or_uid, chat_id=None):
    if isinstance(msg_or_uid, Message):
        uid = msg_or_uid.from_user.id
        send = msg_or_uid.answer
    else:
        uid = msg_or_uid
        send = lambda text, **kw: bot.send_message(chat_id or uid, text, **kw)
    lang = get_lang(uid)
    text = f"{t(lang,'setup_done')}\n\n{t(lang,'main_menu')}"
    await send(text, reply_markup=kb_open_app(lang))


@dp.callback_query(F.data.startswith("lang:"))
async def cb_lang(cq: CallbackQuery):
    lang = cq.data.split(":")[1]
    uid = cq.from_user.id
    first_time = not has_prefs(uid)
    set_lang(uid, lang)
    await cq.answer(t(lang, "lang_set"))
    if first_time:
        # advance the SAME message to the timezone step
        await _safe_edit(cq.message, t(lang, "ask_timezone"), kb_timezone(lang))
    else:
        # language switched from Settings -> re-render settings in place
        await render_settings(cq.message, uid, edit=True)


@dp.callback_query(F.data.startswith("tz:"))
async def cb_tz(cq: CallbackQuery):
    tz = cq.data.split(":", 1)[1]
    uid = cq.from_user.id
    set_tz(uid, tz)
    lang = get_lang(uid)
    await cq.answer(t(lang, "tz_set", tz=tz))
    await _safe_edit(cq.message, t(lang, "ask_reminders"), kb_reminders(lang))


@dp.callback_query(F.data == "rem:all")
async def cb_rem_all(cq: CallbackQuery):
    uid = cq.from_user.id
    save_sub(uid, cq.message.chat.id, dict(DEFAULT_SUB, sessions={"practice", "quali", "sprint", "race"}, timings={"day", "1h", "10m", "start"}))
    await cq.answer()
    await _finish_onboarding(cq)


@dp.callback_query(F.data == "rem:none")
async def cb_rem_none(cq: CallbackQuery):
    uid = cq.from_user.id
    save_sub(
        uid,
        cq.message.chat.id,
        {"enabled": 0, "sessions": set(), "timings": set(), "send_results": 0},
    )
    await cq.answer()
    await _finish_onboarding(cq)


async def _finish_onboarding(cq: CallbackQuery):
    lang = get_lang(cq.from_user.id)
    text = f"{t(lang,'setup_done')}\n\n{t(lang,'main_menu')}"
    await _safe_edit(cq.message, text, kb_open_app(lang))


# --------------------------------------------------------------------------- #
# Settings
# --------------------------------------------------------------------------- #
@dp.callback_query(F.data == "settings")
async def cb_open_settings(cq: CallbackQuery):
    await cq.answer()
    await render_settings(cq.message, cq.from_user.id, edit=True)


@dp.message(Command("settings"))
async def cmd_settings(msg: Message):
    await render_settings(msg, msg.from_user.id, edit=False)


async def render_settings(message: Message, uid: int, edit: bool = False):
    lang = get_lang(uid)
    sub = get_sub(uid)
    if not sub["sessions"] and not sub["enabled"]:
        sub = dict(DEFAULT_SUB, sessions=set(DEFAULT_SUB["sessions"]), timings=set(DEFAULT_SUB["timings"]))
        save_sub(uid, message.chat.id, sub)
    text = f"{t(lang,'settings_title')}\n{t(lang,'timezone')}: {get_tz(uid)}"
    kb = kb_settings(lang, sub)
    if edit:
        await _safe_edit(message, text, kb)
    else:
        await message.answer(text, reply_markup=kb)


def _toggle_enabled(sub, _key):
    sub["enabled"] = 0 if sub["enabled"] else 1


def _toggle_results(sub, _key):
    sub["send_results"] = 0 if sub["send_results"] else 1


def _toggle_session(sub, key):
    sub["sessions"] ^= {key}


def _toggle_timing(sub, key):
    sub["timings"] ^= {key}


SETTINGS_ACTIONS = {
    "toggle_enabled": _toggle_enabled,
    "toggle_results": _toggle_results,
    "sess": _toggle_session,
    "tim": _toggle_timing,
}


@dp.callback_query(F.data.startswith("set:"))
async def cb_settings(cq: CallbackQuery):
    uid = cq.from_user.id
    lang = get_lang(uid)
    sub = get_sub(uid)
    parts = cq.data.split(":")
    action = parts[1]
    key = parts[2] if len(parts) > 2 else None
    apply_action = SETTINGS_ACTIONS.get(action)
    if apply_action is None:
        await cq.answer()
        return
    apply_action(sub, key)
    save_sub(uid, cq.message.chat.id, sub)
    await cq.answer()
    try:
        await cq.message.edit_reply_markup(reply_markup=kb_settings(lang, sub))
    except TelegramBadRequest as e:
        logger.debug("settings markup not modified: %s", e)


# --------------------------------------------------------------------------- #
# Commands
# --------------------------------------------------------------------------- #
@dp.message(Command("next"))
async def cmd_next(msg: Message):
    uid = msg.from_user.id
    lang = get_lang(uid)
    tz = get_tz(uid)
    data = await api_get("/api/next-race")
    race = (data or {}).get("race")
    if not race:
        await msg.answer(t(lang, "no_next"))
        return
    when = fmt_dt(race.get("date"), race.get("time"), tz)
    cd = countdown(race.get("date"), race.get("time"))
    await msg.answer(
        t(
            lang,
            "next_race",
            name=race.get("race_name", ""),
            circuit=race.get("circuit", ""),
            when=when,
            countdown=cd,
        ),
        reply_markup=kb_open_app(lang),
    )


@dp.message(Command("live"))
async def cmd_live(msg: Message):
    uid = msg.from_user.id
    lang = get_lang(uid)
    data = await api_get("/api/live/status")
    if data and data.get("is_live"):
        sess = data.get("session") or {}
        name = sess.get("country_name") or sess.get("session_name") or "F1"
        kb = None
        if WEBAPP_URL:
            kb = InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(text=t(lang, "open_live"), web_app=WebAppInfo(url=WEBAPP_URL))]
                ]
            )
        await msg.answer(t(lang, "live_on", name=name), reply_markup=kb)
    else:
        await msg.answer(t(lang, "live_off"), reply_markup=kb_open_app(lang))


@dp.message(Command("help"))
async def cmd_help(msg: Message):
    await msg.answer(t(get_lang(msg.from_user.id), "help"))


@dp.message(Command("testnotify"))
async def cmd_testnotify(msg: Message):
    """Send a sample reminder right now, bypassing the countdown window and
    de-dup, so notification wording/formatting can be checked on demand.
    """
    uid = msg.from_user.id
    lang = get_lang(uid)
    tz = get_tz(uid)
    data = await api_get("/api/next-race")
    race = (data or {}).get("race")
    sessions = (race or {}).get("sessions") or {}
    if not race or not sessions:
        await msg.answer(t(lang, "no_next"))
        return
    # Prefer the race session if present, else whatever comes first.
    skey, sinfo = sessions.get("race") and ("race", sessions["race"]) or next(
        iter(sessions.items())
    )
    stype = {
        "fp1": "practice",
        "fp2": "practice",
        "fp3": "practice",
        "qualifying": "quali",
        "sprint_qualifying": "quali",
        "sprint": "sprint",
        "race": "race",
    }.get(skey, "race")
    when = fmt_dt(sinfo.get("date"), sinfo.get("time"), tz)
    reminder = t(
        lang,
        "reminder_msg",
        session=t(lang, "session_" + stype),
        race=race.get("race_name", ""),
        rel=t(lang, "timing_10m"),
        when=when,
    )
    results = t(
        lang,
        "results_msg",
        session=t(lang, "session_" + stype),
        race=race.get("race_name", ""),
    )
    await msg.answer(f"🧪 TEST\n\n{reminder}", reply_markup=kb_open_app(lang))
    await msg.answer(f"🧪 TEST\n\n{results}")


async def main():
    scheduler = AsyncIOScheduler(timezone="UTC")
    scheduler.add_job(check_reminders, "interval", minutes=1)
    scheduler.start()
    logger.info("Bot started. WebApp: %s | API: %s", WEBAPP_URL or "(not set)", API_BASE_URL)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
