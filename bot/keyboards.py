"""Inline keyboard builders for the bot UI."""
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

from .locales import t
from .settings import SESSION_KEYS, TIMING_KEYS, WEBAPP_URL


def kb_language():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🇬🇧 English", callback_data="lang:en"),
                InlineKeyboardButton(text="🇷🇺 Русский", callback_data="lang:ru"),
            ]
        ]
    )


def kb_timezone(lang):
    # NOTE: no "open app to auto-detect" button here on purpose. An inline
    # web_app button does NOT send a callback back to the bot, so it would
    # leave onboarding stuck on this step. The app already auto-updates the
    # timezone on every open, so the quick-picks below are enough to finish
    # onboarding, and the precise zone is corrected on first app open.
    rows = []
    common = [
        "UTC",
        "Europe/London",
        "Europe/Moscow",
        "Asia/Yekaterinburg",
        "America/New_York",
    ]
    for i in range(0, len(common), 2):
        rows.append(
            [
                InlineKeyboardButton(text=z, callback_data=f"tz:{z}")
                for z in common[i : i + 2]
            ]
        )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def kb_reminders(lang):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t(lang, "rem_all"), callback_data="rem:all")],
            [InlineKeyboardButton(text=t(lang, "rem_custom"), callback_data="settings")],
            [InlineKeyboardButton(text=t(lang, "rem_none"), callback_data="rem:none")],
        ]
    )


def kb_open_app(lang):
    if not WEBAPP_URL:
        return None
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t(lang, "open_app"), web_app=WebAppInfo(url=WEBAPP_URL))]
        ]
    )


def _mark(on):
    return "✅" if on else "⬜"


def kb_settings(lang, sub):
    rows = [
        [
            InlineKeyboardButton(
                text=f"🔔 {t(lang,'reminders')}: {t(lang,'on') if sub['enabled'] else t(lang,'off')}",
                callback_data="set:toggle_enabled",
            )
        ],
    ]
    srow = [
        InlineKeyboardButton(
            text=f"{_mark(s in sub['sessions'])} {t(lang, 'session_' + s)}",
            callback_data=f"set:sess:{s}",
        )
        for s in SESSION_KEYS
    ]
    rows.append(srow[:2])
    rows.append(srow[2:])
    trow = [
        InlineKeyboardButton(
            text=f"{_mark(tm in sub['timings'])} {t(lang, 'timing_' + tm)}",
            callback_data=f"set:tim:{tm}",
        )
        for tm in TIMING_KEYS
    ]
    rows.append(trow[:2])
    rows.append(trow[2:])
    rows.append(
        [
            InlineKeyboardButton(
                text=f"📊 {t(lang,'results_toggle')}: {t(lang,'on') if sub['send_results'] else t(lang,'off')}",
                callback_data="set:toggle_results",
            )
        ]
    )
    rows.append(
        [
            InlineKeyboardButton(text="🇬🇧 EN", callback_data="lang:en"),
            InlineKeyboardButton(text="🇷🇺 RU", callback_data="lang:ru"),
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)
