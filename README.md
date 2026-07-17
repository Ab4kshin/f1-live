# F1 Live — Telegram Mini App

🇬🇧 **English** · [🇷🇺 Русский](README.ru.md)

![status](https://img.shields.io/badge/status-active-brightgreen) ![license](https://img.shields.io/badge/license-MIT-blue) ![python](https://img.shields.io/badge/python-3.11%2B-blue) ![node](https://img.shields.io/badge/node-18%2B-green)

A Telegram Mini App for Formula 1 fans: a countdown to the next Grand Prix,
results, drivers'/constructors' standings, and a live dashboard with an
animated track map. Comes with a companion bot that sends session reminders
in your own timezone.

## ✨ Features

- 🏁 **Next race countdown** — the full weekend schedule (FP1-3, Qualifying, Sprint, Race) converted to your local time
- 📊 **Results & standings** — drivers' and constructors' championships via Jolpica-F1 (Ergast-compatible)
- 🔴 **Live dashboard** — real-time positions, gaps, and a track map where each driver moves smoothly around the circuit; a built-in mock mode lets you demo it without a real session
- 🔔 **Smart reminders** — the bot pings subscribers before practice/qualifying/sprint/race (day before, 1h, 10m, at start) and again once results are ready — all timezone-aware
- 🌍 **Bilingual** — full RU/EN localization in both the bot and the Mini App
- 🔐 **Secure by design** — Telegram `initData` is verified with HMAC on the backend; no secrets are ever shipped to the frontend

## 📸 Screenshots

> Drop your captures into `docs/screenshots/` using the file names below and
> this table will render them automatically. See
> [`docs/SCREENSHOTS.md`](docs/SCREENSHOTS.md) for exactly what to capture and
> tips for making them look good on GitHub.

**Bot** (horizontal screenshots)

<table>
<tr>
<td align="center"><img src="docs/screenshots/bot-onboarding.png" width="420"/><br/><sub>Bot onboarding</sub></td>
<td align="center"><img src="docs/screenshots/bot-main-menu.png" width="420"/><br/><sub>Bot main menu</sub></td>
</tr>
<tr>
<td align="center"><img src="docs/screenshots/bot-settings.png" width="420"/><br/><sub>Reminder settings</sub></td>
<td align="center"><img src="docs/screenshots/bot-reminder.png" width="420"/><br/><sub>Session reminder</sub></td>
</tr>
</table>

**Mini App** (phone screenshots)

<table>
<tr>
<td align="center"><img src="docs/screenshots/app-next-race.png" width="230"/><br/><sub>Next race</sub></td>
<td align="center"><img src="docs/screenshots/app-live-map.png" width="230"/><br/><sub>Live track map</sub></td>
<td align="center"><img src="docs/screenshots/app-live-positions.png" width="230"/><br/><sub>Live positions</sub></td>
</tr>
<tr>
<td align="center"><img src="docs/screenshots/app-results.png" width="230"/><br/><sub>Results</sub></td>
<td align="center"><img src="docs/screenshots/app-standings.png" width="230"/><br/><sub>Standings</sub></td>
<td></td>
</tr>
</table>

## 🧱 Tech stack

- **Frontend:** React + Vite + TypeScript, `@telegram-apps/telegram-ui` + `@telegram-apps/sdk-react`. Dark theme by default, adapts to the Telegram theme.
- **Backend:** Python + FastAPI — proxies and caches upstream APIs (with TTLs), validates `initData`.
- **Database:** SQLite (shared between backend and bot).
- **Bot:** aiogram + APScheduler (reminders + results pushes).
- **Data sources:** OpenF1 API (live telemetry) + Jolpica-F1 / Ergast (schedule, results, standings).

## 📂 Project structure

```
f1-live/
├─ backend/            # FastAPI: proxy + cache + initData validation
│  ├─ app/
│  │  ├─ main.py         # FastAPI entry point
│  │  ├─ config.py       # settings loaded from .env
│  │  ├─ db.py           # SQLite init
│  │  ├─ cache.py        # TTL cache
│  │  ├─ telegram.py     # initData HMAC verification
│  │  ├─ services/       # OpenF1 and Jolpica clients
│  │  └─ routers/        # API endpoints
│  ├─ requirements.txt
│  └─ .env.example
├─ bot/                # aiogram bot + reminder scheduler
│  ├─ bot.py           # command/callback handlers + entry point
│  ├─ core.py          # shared Bot/Dispatcher
│  ├─ settings.py      # env + constants
│  ├─ db.py            # SQLite access
│  ├─ keyboards.py     # inline keyboards
│  ├─ api.py           # HTTP client to the backend + date formatting
│  ├─ scheduler.py     # background reminders
│  ├─ locales/         # RU / EN strings
│  ├─ requirements.txt
│  └─ .env.example
├─ frontend/           # React + Vite Mini App
│  ├─ src/
│  ├─ package.json
│  ├─ netlify.toml
│  └─ .env.example
├─ docs/
│  ├─ SCREENSHOTS.md   # what to capture for the README
│  └─ screenshots/     # put your PNGs here
└─ f1live.sh           # single management script (setup/config/dev/ngrok/build/webapp)
```

## 🛠 The `f1live.sh` script

Everything is driven by one script. It fills in `.env` files itself (writes
`BOT_TOKEN` to both backend and bot, generates `CORS_ORIGINS`), auto-detects
the ngrok/cloudflared tunnel URL, and even sets the Mini App menu button via
the Bot API.

```bash
./f1live.sh setup            # venv + backend/bot/frontend deps, creates .env from examples
./f1live.sh config           # asks for BOT_TOKEN and mock mode, writes .env files
./f1live.sh dev              # runs backend + frontend + bot locally (with a health check)
./f1live.sh ngrok            # HTTPS tunnel to the backend for phone testing
./f1live.sh cloudflared      # same, via cloudflared (no browser interstitial)
./f1live.sh serve [url]      # single-origin: backend serves the built app (recommended for phone testing)
./f1live.sh build [api-url]  # builds the frontend for a separate host (e.g. Netlify)
./f1live.sh webapp <url>     # sets the Mini App URL, CORS, and the Telegram menu button
./f1live.sh mock on|off      # toggles mock live data
./f1live.sh help             # full help
```

---

## Step 0. Requirements

- **Node.js 18+** and **npm** (frontend)
- **Python 3.11+** (backend and bot)
- A bot token from [@BotFather](https://t.me/BotFather)

On macOS via Homebrew:
```bash
brew install node python@3.11
```

---

## Step 1. Run locally

Everything goes through the one script:

```bash
cd f1-live
./f1live.sh setup     # venv + backend/bot/frontend deps, creates .env from examples
./f1live.sh config    # asks for BOT_TOKEN and mock mode, writes backend/.env and bot/.env
./f1live.sh dev       # starts backend (:8000) + frontend (:5173) + bot
```

Check the backend at `http://localhost:8000/api/health` and the frontend at
`http://localhost:5173`. Logs are written to `.logs/`.

Mock live mode (no real session needed) is enabled during `config`, or
separately with `./f1live.sh mock on`.

> ⚠️ A plain browser has no `window.Telegram.WebApp`, so `initData` will be
> empty there. To test it as a real Mini App, see Step 2 below.

---

## Step 2. Test as a real Mini App (phone)

Telegram requires an HTTPS URL for Mini Apps. The simplest path is
single-origin mode via a quick tunnel:

```bash
brew install cloudflared   # or: brew install ngrok

# terminal A: HTTPS tunnel to the backend
./f1live.sh cloudflared    # or: ./f1live.sh ngrok

# terminal B: build the app and let the backend serve it (auto-detects the tunnel URL)
./f1live.sh serve
./f1live.sh dev
```

Open the bot on your phone → `/start` → the **Open App** menu button.

---

## Step 3. Deploy to a VPS + Netlify

### 3.1 Frontend → Netlify

```bash
cd f1-live
./f1live.sh build https://<your-vps-backend-address>   # sets VITE_API_BASE_URL and builds frontend/dist
```
Then either drag the `frontend/dist` folder to https://app.netlify.com/drop,
or connect the repo to Netlify (already configured via `netlify.toml`). Set
the `VITE_API_BASE_URL` environment variable in Netlify to your VPS backend's
HTTPS address.

### 3.2 Backend + bot → VPS

On the server (Ubuntu):
```bash
sudo apt update && sudo apt install -y python3-venv python3-pip
git clone <your-repo-url> && cd f1-live

./f1live.sh setup                              # venv + deps
./f1live.sh config                             # BOT_TOKEN (written to backend and bot)
./f1live.sh webapp https://<your-netlify-domain>   # WEBAPP_URL + CORS + menu button
./f1live.sh dev                                # or run backend/bot as systemd services (below)
```

**Recommended:** put nginx in front of the backend as an HTTPS (Let's
Encrypt) reverse proxy, and run the backend/bot as systemd services.

Example `/etc/systemd/system/f1-backend.service`:
```ini
[Unit]
Description=F1 Live backend
After=network.target

[Service]
WorkingDirectory=/root/f1-live/backend
ExecStart=/root/f1-live/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
```

---

## 🔐 Security

- Secrets live only in `.env`, which is git-ignored. Only `.env.example` is committed.
- The frontend ships **no secrets at all** (the bot token only ever lives on the backend).
- `initData` is verified with HMAC on the backend (`app/telegram.py`).
- All SQL uses parameterized queries.
- Errors are never leaked with stack traces; the API is rate-limited.
- Before deploying, run: `ruff check`, `bandit -r backend/app`, `pip-audit`, `npm audit`.

## ⚙️ Environment variables

See `.env.example` in each folder. The key ones:

| Variable | Where | Description |
|---|---|---|
| `BOT_TOKEN` | backend, bot | token from BotFather |
| `WEBAPP_URL` | bot | HTTPS URL of the Mini App |
| `API_BASE_URL` | bot | backend address |
| `VITE_API_BASE_URL` | frontend | public backend address |
| `USE_MOCK_LIVE` | backend | `true` — use mock live data |
| `CORS_ORIGINS` | backend | allowed frontend origins |
| `DB_PATH` | backend, bot | shared SQLite path |

## 📄 License

MIT — see [LICENSE](LICENSE). Data comes from the public [OpenF1](https://openf1.org/)
and [Jolpica-F1](https://github.com/jolpica/jolpica-f1) APIs; this project is not
affiliated with Formula 1, the FIA, or any team.

---

See you on track! 🏁
