#!/usr/bin/env bash
# F1 Live - unified management script.
# One entry point for setup, config, running, tunneling, building and linking.
# It fills in .env values itself: generated CORS, auto-detected ngrok URL,
# and it even sets the Telegram menu button via the Bot API.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND="$ROOT/backend"
BOT="$ROOT/bot"
FRONTEND="$ROOT/frontend"
VENV="$ROOT/.venv"
NGROK_API="http://127.0.0.1:4040/api/tunnels"
CF_LOG="$ROOT/.logs/cloudflared.log"

c_blue="\033[1;34m"; c_grn="\033[1;32m"; c_yel="\033[1;33m"; c_red="\033[1;31m"; c_off="\033[0m"
say()  { echo -e "${c_blue}▸${c_off} $*"; }
ok()   { echo -e "${c_grn}✔${c_off} $*"; }
warn() { echo -e "${c_yel}⚠${c_off} $*"; }
die()  { echo -e "${c_red}✖${c_off} $*" >&2; exit 1; }

# --- small helpers ---------------------------------------------------------

ask() {  # ask "Prompt" "default" -> echoes answer
  local prompt="$1" def="${2:-}" ans
  if [ -n "$def" ]; then
    read -r -p "$prompt [$def]: " ans || true
    echo "${ans:-$def}"
  else
    read -r -p "$prompt: " ans || true
    echo "$ans"
  fi
}

ensure_env() {  # ensure_env <dir> : copy .env.example -> .env if missing
  local dir="$1"
  if [ ! -f "$dir/.env" ] && [ -f "$dir/.env.example" ]; then
    cp "$dir/.env.example" "$dir/.env"
    ok "created $dir/.env from example"
  fi
}

set_env_var() {  # set_env_var <file> <KEY> <value> : upsert KEY=value
  local file="$1" key="$2" val="$3"
  touch "$file"
  if grep -qE "^${key}=" "$file"; then
    # portable in-place edit (works on macOS + Linux)
    python3 - "$file" "$key" "$val" <<'PY'
import re, sys
file, key, val = sys.argv[1], sys.argv[2], sys.argv[3]
text = open(file, encoding="utf-8").read()
text = re.sub(rf"(?m)^{re.escape(key)}=.*$", f"{key}={val}", text)
open(file, "w", encoding="utf-8").write(text)
PY
  else
    printf '%s=%s\n' "$key" "$val" >> "$file"
  fi
}

read_env_var() {  # read_env_var <file> <KEY> -> echoes value
  local file="$1" key="$2"
  [ -f "$file" ] || return 0
  grep -E "^${key}=" "$file" | tail -n1 | cut -d= -f2-
}

detect_ngrok_url() {  # echoes first https public tunnel URL, or empty
  curl -s "$NGROK_API" 2>/dev/null \
    | python3 -c "import sys,json;\ntry:\n  d=json.load(sys.stdin)\n  print(next((t['public_url'] for t in d.get('tunnels',[]) if t.get('public_url','').startswith('https')), ''))\nexcept Exception:\n  print('')" 2>/dev/null || true
}

detect_cloudflared_url() {  # echoes the trycloudflare URL from the tunnel log, or empty
  [ -f "$CF_LOG" ] || return 0
  grep -Eo 'https://[a-z0-9-]+\.trycloudflare\.com' "$CF_LOG" 2>/dev/null | tail -n1 || true
}

py() { "$VENV/bin/python" "$@"; }

# --- commands --------------------------------------------------------------

pick_python() {  # prefer a wheel-friendly interpreter (3.11-3.13), else fall back
  local c v
  for c in python3.13 python3.12 python3.11 python3; do
    command -v "$c" >/dev/null 2>&1 || continue
    v="$("$c" -c 'import sys;print("%d.%d"%sys.version_info[:2])' 2>/dev/null)"
    case "$v" in 3.10|3.11|3.12|3.13) echo "$c"; return 0 ;; esac
  done
  echo "python3"  # last resort (e.g. 3.14) - relies on prebuilt wheels
}

pyver() { "$1" -c 'import sys;print("%d.%d"%sys.version_info[:2])' 2>/dev/null || echo '?'; }

cmd_setup() {
  local py pyv cur
  py="$(pick_python)"; pyv="$(pyver "$py")"
  say "Setting up Python venv ($VENV) with $py (Python $pyv)"
  if [ "$pyv" = "3.14" ] || [ "$pyv" = "?" ]; then
    warn "Python $pyv is brand-new; if a dep has no wheel yet, install python@3.12 (brew install python@3.12) and rerun."
  fi
  # recreate a stale venv built with a different interpreter (e.g. an old 3.14 attempt)
  if [ -d "$VENV" ]; then
    cur="$(pyver "$VENV/bin/python")"
    if [ "$cur" != "$pyv" ]; then
      warn "Existing venv uses Python $cur; recreating with $pyv"
      rm -rf "$VENV"
    fi
  fi
  [ -d "$VENV" ] || "$py" -m venv "$VENV"
  # let native builds work even on very new interpreters via the stable ABI
  export PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1
  "$VENV/bin/pip" install -q --upgrade pip setuptools wheel
  "$VENV/bin/pip" install -q -r "$BACKEND/requirements.txt"
  "$VENV/bin/pip" install -q -r "$BOT/requirements.txt"
  ok "Python deps installed"

  ensure_env "$BACKEND"
  ensure_env "$BOT"

  say "Installing frontend deps"
  ( cd "$FRONTEND" && npm install --silent )
  ok "Frontend deps installed"
  echo
  ok "Setup complete. Next: ./f1live.sh config"
}

cmd_config() {
  ensure_env "$BACKEND"; ensure_env "$BOT"
  say "Interactive config (Enter keeps current value)"

  local cur_token token mock
  cur_token="$(read_env_var "$BOT/.env" BOT_TOKEN)"
  token="$(ask 'BOT_TOKEN from @BotFather' "$cur_token")"
  [ -n "$token" ] || die "BOT_TOKEN is required"

  # token is needed by the bot AND by the backend (initData HMAC verification)
  set_env_var "$BOT/.env" BOT_TOKEN "$token"
  set_env_var "$BACKEND/.env" BOT_TOKEN "$token"

  mock="$(ask 'Mock live mode for local testing? (true/false)' 'true')"
  set_env_var "$BACKEND/.env" USE_MOCK_LIVE "$mock"

  ok "Wrote BOT_TOKEN to backend/.env + bot/.env, USE_MOCK_LIVE=$mock"
  echo
  ok "Local dev:   ./f1live.sh dev"
  ok "Phone test:  ./f1live.sh ngrok   (new terminal)  then  ./f1live.sh build"
}

cmd_dev() {
  ensure_env "$BACKEND"; ensure_env "$BOT"
  [ -d "$VENV" ] || die "Run ./f1live.sh setup first"
  mkdir -p "$ROOT/.logs"
  trap 'kill 0 2>/dev/null || true' EXIT INT TERM

  # Free port 8000 so a STALE backend (started before the app was built) can't
  # keep answering the tunnel with a cached "no dist" state.
  if command -v lsof >/dev/null 2>&1; then
    lsof -ti tcp:8000 2>/dev/null | xargs kill -9 2>/dev/null || true
  fi

  # Phone/serve mode (WEBAPP_URL set) needs a built frontend/dist, otherwise the
  # backend serves API only and the app URL returns Not Found. Build if missing.
  local _webapp_url; _webapp_url="$(read_env_var "$BOT/.env" WEBAPP_URL)"
  if [ -n "$_webapp_url" ] && [ ! -f "$FRONTEND/dist/index.html" ]; then
    warn "WEBAPP_URL is set but frontend/dist is missing — building it now..."
    [ -d "$FRONTEND/node_modules" ] || ( cd "$FRONTEND" && npm install )
    ( cd "$FRONTEND" && npm run build ) || die "Frontend build failed. Run ./f1live.sh serve manually."
  fi

  say "Starting backend on http://localhost:8000"
  ( cd "$BACKEND" && "$VENV/bin/uvicorn" app.main:app --reload --port 8000 \
      > "$ROOT/.logs/backend.log" 2>&1 ) &

  # wait for backend health before starting the bot
  for _ in $(seq 1 30); do
    if curl -sf http://localhost:8000/api/health >/dev/null 2>&1; then break; fi
    sleep 0.5
  done
  ok "Backend is up (logs: .logs/backend.log)"

  say "Starting frontend dev server on http://localhost:5173"
  ( cd "$FRONTEND" && npm run dev > "$ROOT/.logs/frontend.log" 2>&1 ) &

  say "Starting bot (long polling)"
  ( cd "$ROOT" && "$VENV/bin/python" -m bot.bot > "$ROOT/.logs/bot.log" 2>&1 ) &

  ok "All services running. Ctrl+C to stop. Tailing logs:"
  tail -f "$ROOT/.logs/backend.log" "$ROOT/.logs/bot.log" "$ROOT/.logs/frontend.log"
}

cmd_ngrok() {
  command -v ngrok >/dev/null 2>&1 || die "ngrok is not installed (https://ngrok.com/download)"
  say "Tunneling backend :8000 (Netlify front will call this HTTPS URL)"
  exec ngrok http 8000
}

cmd_cloudflared() {
  # Free quick-tunnel to :8000. Unlike free ngrok, cloudflared has NO browser
  # interstitial, so API calls just work. The URL changes on each run, but in
  # 'serve' mode the build is URL-agnostic (relative /api), so a new URL only
  # needs a re-point (./f1live.sh webapp <url>), never a rebuild.
  command -v cloudflared >/dev/null 2>&1 || die "cloudflared is not installed (brew install cloudflared)"
  mkdir -p "$ROOT/.logs"
  : > "$CF_LOG"
  say "Tunneling backend :8000 via cloudflared (the https://...trycloudflare.com URL appears below)"
  warn "URL changes each run. After it changes:  ./f1live.sh webapp <new-url>  (no rebuild needed), then restart the bot."
  cloudflared tunnel --url http://localhost:8000 2>&1 | tee "$CF_LOG"
}

set_menu_button() {  # set_menu_button <url> : point the Telegram menu button at the Mini App
  local url="$1" token
  token="$(read_env_var "$BOT/.env" BOT_TOKEN)"
  [ -n "$token" ] || { warn "No BOT_TOKEN yet; skipping menu button."; return 0; }
  say "Setting Telegram menu button via Bot API"
  local payload="{\"menu_button\":{\"type\":\"web_app\",\"text\":\"F1 Live\",\"web_app\":{\"url\":\"$url\"}}}"
  if curl -sf "https://api.telegram.org/bot${token}/setChatMenuButton" \
       -H 'Content-Type: application/json' -d "$payload" >/dev/null; then
    ok "Menu button now opens the Mini App"
  else
    warn "Could not set menu button automatically (set it in @BotFather)."
  fi
}

cmd_build() {
  ensure_env "$FRONTEND"; ensure_env "$BACKEND"; ensure_env "$BOT"
  local api_url="${1:-}" front_url="${2:-}"
  if [ -z "$api_url" ]; then
    say "Auto-detecting ngrok backend URL..."
    api_url="$(detect_ngrok_url)"
  fi
  [ -n "$api_url" ] || die "No API URL. Start './f1live.sh ngrok' or pass one: ./f1live.sh build https://api.example.com [https://your-app.netlify.app]"

  # Drop trailing slashes: CORS origins and the API base must not end with '/'.
  api_url="${api_url%/}"; front_url="${front_url%/}"

  set_env_var "$FRONTEND/.env" VITE_API_BASE_URL "$api_url"
  ok "VITE_API_BASE_URL=$api_url"

  if [ -n "$front_url" ]; then
    # Netlify URL is known now -> write it EVERYWHERE, including bot/.env WEBAPP_URL.
    set_env_var "$BACKEND/.env" CORS_ORIGINS "http://localhost:5173,$api_url,$front_url"
    set_env_var "$BOT/.env" WEBAPP_URL "$front_url"
    ok "WEBAPP_URL=$front_url written to bot/.env"
    set_menu_button "$front_url"
  else
    set_env_var "$BACKEND/.env" CORS_ORIGINS "http://localhost:5173,$api_url"
  fi

  say "Building frontend"
  ( cd "$FRONTEND" && npm run build )
  if [ -n "$front_url" ]; then
    ok "Built frontend/dist — deploy it to Netlify ($front_url), then restart the bot."
  else
    ok "Built frontend/dist — deploy to Netlify, then: ./f1live.sh webapp <netlify-url>"
  fi
}

cmd_webapp() {
  local url="${1:-}"
  [ -n "$url" ] || die "Usage: ./f1live.sh webapp https://your-app.netlify.app"
  url="${url%/}"  # no trailing slash (breaks CORS origin matching)
  ensure_env "$BOT"; ensure_env "$BACKEND"

  set_env_var "$BOT/.env" WEBAPP_URL "$url"
  # allow the Mini App origin through CORS on the backend
  local existing; existing="$(read_env_var "$BACKEND/.env" CORS_ORIGINS)"
  if [ -n "$existing" ] && ! echo "$existing" | grep -q "$url"; then
    set_env_var "$BACKEND/.env" CORS_ORIGINS "$existing,$url"
  else
    set_env_var "$BACKEND/.env" CORS_ORIGINS "http://localhost:5173,$url"
  fi
  ok "WEBAPP_URL set + CORS updated"

  # auto-configure the Telegram menu button to open the Mini App
  local token; token="$(read_env_var "$BOT/.env" BOT_TOKEN)"
  if [ -n "$token" ]; then
    say "Setting Telegram menu button via Bot API"
    local payload; payload="{\"menu_button\":{\"type\":\"web_app\",\"text\":\"F1 Live\",\"web_app\":{\"url\":\"$url\"}}}"
    if curl -sf "https://api.telegram.org/bot${token}/setChatMenuButton" \
         -H 'Content-Type: application/json' -d "$payload" >/dev/null; then
      ok "Menu button now opens the Mini App"
    else
      warn "Could not set menu button automatically (set it in @BotFather)."
    fi
  fi
  ok "Restart the bot to pick up the new WEBAPP_URL."
}

cmd_serve() {
  # Single-origin phone testing: the backend serves the built app, so ONE ngrok
  # tunnel (to :8000) is enough. No Netlify, no CORS, no second tunnel. The
  # public URL is written to bot/.env WEBAPP_URL automatically.
  ensure_env "$FRONTEND"; ensure_env "$BOT"; ensure_env "$BACKEND"
  local url="${1:-}"
  if [ -z "$url" ]; then
    say "Auto-detecting tunnel URL (ngrok, then cloudflared)..."
    url="$(detect_ngrok_url)"
    [ -n "$url" ] || url="$(detect_cloudflared_url)"
  fi
  [ -n "$url" ] || die "No public URL. Start a tunnel first ('./f1live.sh ngrok' OR './f1live.sh cloudflared'), or pass one: ./f1live.sh serve https://xxxx.trycloudflare.com"
  url="${url%/}"  # no trailing slash (breaks CORS origin matching)

  # Relative API base -> same-origin calls served by the backend (no CORS).
  set_env_var "$FRONTEND/.env" VITE_API_BASE_URL ""
  set_env_var "$BOT/.env" WEBAPP_URL "$url"
  set_env_var "$BACKEND/.env" CORS_ORIGINS "$url"
  ok "WEBAPP_URL=$url written to bot/.env"

  say "Building frontend (same-origin API)"
  [ -d "$FRONTEND/node_modules" ] || ( cd "$FRONTEND" && npm install )
  ( cd "$FRONTEND" && npm run build ) || die "Frontend build failed. Fix the errors above, then re-run ./f1live.sh serve."
  [ -f "$FRONTEND/dist/index.html" ] || die "Build finished but frontend/dist/index.html is missing - the backend cannot serve the app."
  ok "Built frontend/dist — the backend will serve it at $url"

  set_menu_button "$url"
  echo
  ok "Now run:  ./f1live.sh dev    (backend serves the app at $url)"
  ok "Open the bot on your phone -> menu button 'F1 Live'."
}

cmd_mock() {
  ensure_env "$BACKEND"
  local mode="${1:-}"
  case "$mode" in
    on|true)  set_env_var "$BACKEND/.env" USE_MOCK_LIVE true;  ok "Mock live: ON" ;;
    off|false) set_env_var "$BACKEND/.env" USE_MOCK_LIVE false; ok "Mock live: OFF" ;;
    *) die "Usage: ./f1live.sh mock on|off" ;;
  esac
}

cmd_help() {
  cat <<'EOF'
F1 Live - management script

Usage: ./f1live.sh <command> [args]

  setup                      Create venv, install backend/bot/frontend deps, seed .env files
  config                     Prompt for BOT_TOKEN + mock mode, write .env files
  dev                        Run backend + frontend + bot locally (with health check)
  ngrok                      Expose the backend over HTTPS for phone testing (free tier has a browser interstitial)
  cloudflared                Expose the backend over HTTPS via cloudflared quick-tunnel (no interstitial)
  serve [url]                SINGLE-ORIGIN: build the app, let the backend serve it, and
                             write WEBAPP_URL (bot/.env) + menu button. One ngrok tunnel,
                             no CORS, no Netlify. Auto-detects the tunnel if url omitted.
  build [api-url] [front]    Build the frontend for a SEPARATE host (e.g. Netlify).
                             api-url = backend URL (auto-detected if omitted).
                             front   = public front URL -> ALSO written to bot/.env WEBAPP_URL.
  webapp <url>               Set the Mini App URL in bot/.env, CORS, and Telegram menu button
  mock on|off                Toggle live mock mode in backend/.env
  help                       Show this help

Typical flows:
  Local browser:  ./f1live.sh setup && ./f1live.sh config && ./f1live.sh dev

  Phone (easiest, single-origin, cloudflared - recommended):
                  ./f1live.sh cloudflared     (terminal A, copy the https://...trycloudflare.com URL)
                  ./f1live.sh serve           (terminal B, auto-detects the tunnel)
                  ./f1live.sh dev             (terminal B)
                  # when the cloudflared URL changes later, no rebuild - just re-point:
                  ./f1live.sh webapp <new-trycloudflare-url>   (then restart the bot)

  Phone (single-origin via ngrok):
                  ./f1live.sh ngrok           (terminal A)
                  ./f1live.sh serve           (terminal B, auto-detects the tunnel)
                  ./f1live.sh dev             (terminal B)

  Phone (separate Netlify front):
                  ./f1live.sh ngrok           (terminal A)
                  ./f1live.sh build           (terminal B, auto-detects backend tunnel)
                  # deploy frontend/dist to Netlify, then:
                  ./f1live.sh webapp https://your-app.netlify.app
                  # or, once you already know the Netlify URL, in one go:
                  ./f1live.sh build https://<backend>.ngrok-free.dev https://your-app.netlify.app
EOF
}

main() {
  local cmd="${1:-help}"; shift || true
  case "$cmd" in
    setup)  cmd_setup "$@" ;;
    config) cmd_config "$@" ;;
    dev)    cmd_dev "$@" ;;
    ngrok)  cmd_ngrok "$@" ;;
    cloudflared|cf) cmd_cloudflared "$@" ;;
    build)  cmd_build "$@" ;;
    serve)  cmd_serve "$@" ;;
    webapp|miniapp) cmd_webapp "$@" ;;
    mock)   cmd_mock "$@" ;;
    help|-h|--help) cmd_help ;;
    *) warn "Unknown command: $cmd"; cmd_help; exit 1 ;;
  esac
}

main "$@"
