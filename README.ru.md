# F1 Live — Telegram Mini App

[🇬🇧 English](README.md) · 🇷🇺 **Русский**

![status](https://img.shields.io/badge/status-active-brightgreen) ![license](https://img.shields.io/badge/license-MIT-blue) ![python](https://img.shields.io/badge/python-3.11%2B-blue) ![node](https://img.shields.io/badge/node-18%2B-green)

Мини-приложение для фанатов Формулы-1: ближайшая гонка с обратным отсчётом,
результаты, зачёт пилотов/конструкторов и live-табло с анимированной картой
трассы. Плюс бот с напоминаниями о сессиях в твоём часовом поясе.

## ✨ Возможности

- 🏁 **Отсчёт до гонки** — полное расписание уикенда (Свободные заезды 1-3, Квалификация, Спринт, Гонка) в твоём местном времени
- 📊 **Результаты и зачёт** — кубки пилотов и конструкторов через Jolpica-F1 (совместимо с Ergast)
- 🔴 **Live-табло** — позиции и гэпы в реальном времени, карта трассы, по которой каждый пилот плавно движется по кругу; встроенный mock-режим позволяет показать это без реальной сессии
- 🔔 **Умные напоминания** — бот пишет перед практикой/квалификацией/спринтом/гонкой (за день, за 1ч, за 10мин, на старте) и ещё раз когда готовы результаты — с учётом часового пояса
- 🌍 **Двуязычность** — полная локализация RU/EN и в боте, и в Mini App
- 🔐 **Безопасность по дизайну** — `initData` от Telegram проверяется по HMAC на бэкенде; в фронте нет никаких секретов

## 📸 Скриншоты

> Положи свои скрины в `docs/screenshots/` под указанными ниже именами — и таблица
> подтянет их автоматически. См. [`docs/SCREENSHOTS.md`](docs/SCREENSHOTS.md) — там расписано,
> что именно снимать и как сделать, чтобы они красиво отображались на GitHub.

**Бот** (горизонтальные скрины)

<table>
<tr>
<td align="center"><img src="docs/screenshots/bot-onboarding.png" width="420"/><br/><sub>Онбординг бота</sub></td>
<td align="center"><img src="docs/screenshots/bot-main-menu.png" width="420"/><br/><sub>Главное меню бота</sub></td>
</tr>
<tr>
<td align="center"><img src="docs/screenshots/bot-settings.png" width="420"/><br/><sub>Настройки напоминаний</sub></td>
<td align="center"><img src="docs/screenshots/bot-reminder.png" width="420"/><br/><sub>Напоминание о сессии</sub></td>
</tr>
</table>

**Mini App** (скрины с телефона)

<table>
<tr>
<td align="center"><img src="docs/screenshots/app-next-race.png" width="230"/><br/><sub>Ближайшая гонка</sub></td>
<td align="center"><img src="docs/screenshots/app-live-map.png" width="230"/><br/><sub>Карта трассы live</sub></td>
<td align="center"><img src="docs/screenshots/app-live-positions.png" width="230"/><br/><sub>Позиции live</sub></td>
</tr>
<tr>
<td align="center"><img src="docs/screenshots/app-results.png" width="230"/><br/><sub>Результаты</sub></td>
<td align="center"><img src="docs/screenshots/app-standings.png" width="230"/><br/><sub>Зачёт</sub></td>
<td></td>
</tr>
</table>

## 🧱 Стек

- **Frontend:** React + Vite + TypeScript, `@telegram-apps/telegram-ui` + `@telegram-apps/sdk-react`. Тёмная тема по умолчанию, подстраивается под тему Telegram.
- **Backend:** Python + FastAPI — проксирует и кэширует внешние API (TTL), валидирует initData.
- **БД:** SQLite (общая для бэкенда и бота).
- **Бот:** aiogram + APScheduler (напоминания + результаты).
- **Данные:** OpenF1 API (live) + Jolpica-F1 / Ergast (расписание, результаты, зачёт).

## 📂 Структура

```
f1-live/
├─ backend/            # FastAPI: прокси + кэш + валидация initData
│  ├─ app/
│  │  ├─ main.py         # точка входа FastAPI
│  │  ├─ config.py       # настройки из .env
│  │  ├─ db.py           # инициализация SQLite
│  │  ├─ cache.py        # кэш с TTL
│  │  ├─ telegram.py     # HMAC-проверка initData
│  │  ├─ services/       # клиенты OpenF1 и Jolpica
│  │  └─ routers/        # эндпоинты API
│  ├─ requirements.txt
│  └─ .env.example
├─ bot/                # aiogram-бот + планировщик напоминаний
│  ├─ bot.py           # хендлеры команд/колбэков + запуск
│  ├─ core.py          # общие Bot/Dispatcher
│  ├─ settings.py      # env + константы
│  ├─ db.py            # доступ к SQLite
│  ├─ keyboards.py     # inline-клавиатуры
│  ├─ api.py           # HTTP-клиент к бэкенду + формат дат
│  ├─ scheduler.py     # фоновые напоминания
│  ├─ locales/         # RU / EN
│  ├─ requirements.txt
│  └─ .env.example
├─ frontend/           # React + Vite Mini App
│  ├─ src/
│  ├─ package.json
│  ├─ netlify.toml
│  └─ .env.example
├─ docs/
│  ├─ SCREENSHOTS.md   # что снимать для README
│  └─ screenshots/     # сюда клади свои PNG
└─ f1live.sh           # единый скрипт управления (setup/config/dev/ngrok/build/webapp)
```

## 🛠 Скрипт `f1live.sh`

Всё управление — через один скрипт. Он сам заполняет `.env` (пишет `BOT_TOKEN` в backend и bot,
генерирует `CORS_ORIGINS`), сам находит URL туннеля ngrok/cloudflared и даже ставит кнопку
меню Mini App через Bot API.

```bash
./f1live.sh setup            # venv + зависимости backend/bot/frontend, создаёт .env из примеров
./f1live.sh config           # спросит BOT_TOKEN и mock-режим, запишет .env
./f1live.sh dev              # backend + frontend + bot локально (с health-check)
./f1live.sh ngrok            # HTTPS-туннель к бэкенду для теста на телефоне
./f1live.sh cloudflared      # то же, но через cloudflared (без предупреждения браузера)
./f1live.sh serve [url]      # один ориджин: бэкенд сам отдаёт собранное приложение (рекомендуется для телефона)
./f1live.sh build [api-url]  # сборка фронта для отдельного хостинга (например, Netlify)
./f1live.sh webapp <url>     # задать URL Mini App, CORS и кнопку меню в Telegram
./f1live.sh mock on|off      # переключить mock live-данные
./f1live.sh help             # полная справка
```

---

## Шаг 0. Требования

- **Node.js 18+** и **npm** (для фронта)
- **Python 3.11+** (для бэкенда и бота)
- Токен бота от [@BotFather](https://t.me/BotFather)

На Mac через Homebrew:
```bash
brew install node python@3.11
```

---

## Шаг 1. Локальный запуск

Всё через единый скрипт:

```bash
cd f1-live
./f1live.sh setup     # venv + зависимости backend/bot/frontend, создаёт .env из примеров
./f1live.sh config    # спросит BOT_TOKEN и mock-режим, сам запишет backend/.env и bot/.env
./f1live.sh dev       # поднимет backend (:8000) + frontend (:5173) + bot
```

Проверь бэкенд: `http://localhost:8000/api/health`, фронт: `http://localhost:5173`. Логи пишутся в `.logs/`.

Мок-режим live-данных (без реальной гонки) включается на шаге `config` или отдельно: `./f1live.sh mock on`.

> ⚠️ В обычном браузере нет `window.Telegram.WebApp`, поэтому initData будет пустым. Чтобы тестить как
> Mini App — см. шаг 2 ниже.

---

## Шаг 2. Тест как Mini App на телефоне

Telegram требует HTTPS-адрес для Mini App. Проще всего — один ориджин через быстрый туннель:

```bash
brew install cloudflared   # или: brew install ngrok

# терминал A: HTTPS-туннель к бэкенду
./f1live.sh cloudflared    # или: ./f1live.sh ngrok

# терминал B: соберёт приложение и отдаст его через бэкенд (сам найдёт URL туннеля)
./f1live.sh serve
./f1live.sh dev
```

Открой бота на телефоне → `/start` → кнопка «Открыть приложение».

---

## Шаг 3. Деплой на VPS + Netlify

### 3.1 Фронт → Netlify

```bash
cd f1-live
./f1live.sh build https://<адрес-VPS-бэкенда>   # пропишет VITE_API_BASE_URL и соберёт frontend/dist
```
Затем либо п��ретащи папку `frontend/dist` на https://app.netlify.com/drop, либо подключи репо к Netlify
(настройки уже в `netlify.toml`). В Netlify укажи переменную `VITE_API_BASE_URL` = адрес твоего VPS-бэкенда (https).

### 3.2 Бэкенд + бот → VPS

На сервере (Ubuntu):
```bash
sudo apt update && sudo apt install -y python3-venv python3-pip
git clone <твой-репо> && cd f1-live

./f1live.sh setup                       # venv + зависимости
./f1live.sh config                      # BOT_TOKEN (запишется в backend и bot)
./f1live.sh webapp https://<netlify-домен>   # WEBAPP_URL + CORS + кнопка меню
./f1live.sh dev                         # или держи backend/bot как systemd-сервисы (ниже)
```

**Рекомендуется:** поставить nginx как reverse-proxy с HTTPS (Let's Encrypt) перед бэкендом и держать бэкенд/бот как systemd-сервисы (пример ниже).

Пример `/etc/systemd/system/f1-backend.service`:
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

## 🔐 Безопасность (учтено в коде)

- Секреты только в `.env`, который в `.gitignore`. В репо — только `.env.example`.
- В фронте **нет никаких секретов** (токен бота только на бэке).
- initData проверяется по HMAC на бэке (`app/telegram.py`).
- Все SQL — параметризованные запросы.
- Ошибки наружу — без стектрейсов; rate-limit на API.
- Перед деплоем прогони: `ruff check`, `bandit -r backend/app`, `pip-audit`, `npm audit`.

## ⚙️ Переменные окружения

См. `.env.example` в каждой папке. Ключевые:

| Переменная | Где | Описание |
|---|---|---|
| `BOT_TOKEN` | backend, bot | токен от BotFather |
| `WEBAPP_URL` | bot | https-адрес Mini App |
| `API_BASE_URL` | bot | адрес бэкенда |
| `VITE_API_BASE_URL` | frontend | адрес бэкенда (публичный) |
| `USE_MOCK_LIVE` | backend | `true` — mock live-данные |
| `CORS_ORIGINS` | backend | разрешённые домены фронта |
| `DB_PATH` | backend, bot | путь к SQLite (общий) |

## 📄 Лицензия

MIT — см. [LICENSE](LICENSE). Данные берутся из публичных API [OpenF1](https://openf1.org/) и
[Jolpica-F1](https://github.com/jolpica/jolpica-f1); проект не аффилирован с Formula 1, FIA или какой-либо командой.

---

Удачи на трассе! 🏁
