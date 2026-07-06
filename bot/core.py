"""Shared Bot and Dispatcher instances used across handler modules."""
from aiogram import Bot, Dispatcher

from .settings import BOT_TOKEN

if not BOT_TOKEN:
    raise SystemExit("BOT_TOKEN is not set (see .env.example)")

bot = Bot(BOT_TOKEN)
dp = Dispatcher()
