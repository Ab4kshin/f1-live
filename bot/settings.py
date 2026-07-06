"""Bot configuration and shared constants, loaded from the environment."""
import logging
import os
from pathlib import Path

from dotenv import load_dotenv

_BOT_DIR = Path(__file__).resolve().parent
load_dotenv(_BOT_DIR / ".env")

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
WEBAPP_URL = os.environ.get("WEBAPP_URL", "")
API_BASE_URL = os.environ.get("API_BASE_URL", "http://localhost:8000")
_DEFAULT_DB = _BOT_DIR.parent / "backend" / "data" / "f1live.sqlite3"
DB_PATH = os.environ.get("DB_PATH") or str(_DEFAULT_DB)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("f1live-bot")

SESSION_KEYS = ["practice", "quali", "sprint", "race"]
TIMING_KEYS = ["day", "1h", "10m", "start"]
TIMING_SECONDS = {"day": 24 * 3600, "1h": 3600, "10m": 600, "start": 0}

# Rough delay after a session's START time before results are usually available.
# Used to fire the "results ready" push (the send_results toggle).
RESULTS_AFTER_SECONDS = {
    "practice": 90 * 60,
    "quali": 90 * 60,
    "sprint": 90 * 60,
    "race": 150 * 60,
}

SESSION_FIELD_MAP = {
    "fp1": "practice",
    "fp2": "practice",
    "fp3": "practice",
    "qualifying": "quali",
    "sprint_qualifying": "quali",
    "sprint": "sprint",
    "race": "race",
}
