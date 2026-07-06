import { getInitData } from "../telegram/sdk"

// Empty string => same-origin, relative /api calls. That works when the
// backend serves the built app (single-origin mode) and, in dev, via the Vite
// proxy (see vite.config.ts). Set VITE_API_BASE_URL only for a separate host
// (e.g. a Netlify front talking to an ngrok backend).
const BASE = import.meta.env.VITE_API_BASE_URL ?? ""

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    // Сырой initData для HMAC-проверки на бэке (не секрет, подписан Telegram)
    "X-Telegram-Init-Data": getInitData(),
    // Бесплатный ngrok отдаёт HTML-заглушку (browser warning) на API-запросы
    // из браузера — этот заголовок говорит ему проксировать напрямую. Безвреден на любом другом хосте.
    "ngrok-skip-browser-warning": "true",
    ...(init?.headers as Record<string, string>),
  }
  const res = await fetch(`${BASE}${path}`, { ...init, headers })
  if (!res.ok) throw new Error(`HTTP ${res.status}`)
  return res.json() as Promise<T>
}

export const api = {
  nextRace: () => request<{ race: any }>("/api/next-race"),
  lastResults: () => request<{ race: any }>("/api/results/last"),
  driverStandings: () => request<{ standings: any[] }>("/api/standings/drivers"),
  constructorStandings: () =>
    request<{ standings: any[] }>("/api/standings/constructors"),
  liveStatus: () => request<any>("/api/live/status"),
  livePositions: () => request<{ positions: any[] }>("/api/live/positions"),
  liveMap: () => request<{ points: any[] }>("/api/live/map"),
  getPrefs: () => request<{ timezone: string; lang: string }>("/api/prefs"),
  // Report the timezone only. We deliberately do NOT send `lang` here so the
  // auto timezone update never overwrites the language chosen in the bot.
  setTimezone: (timezone: string) =>
    request("/api/prefs/timezone", {
      method: "POST",
      body: JSON.stringify({ timezone }),
    }),
}
