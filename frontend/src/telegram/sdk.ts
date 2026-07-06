// Тонкая обёртка над Telegram WebApp.
// initData берём сырым (для HMAC-проверки на бэке).

declare global {
  interface Window {
    Telegram?: {
      WebApp?: any
    }
  }
}

export function getWebApp(): any | null {
  return window.Telegram?.WebApp ?? null
}

export function getInitData(): string {
  return getWebApp()?.initData ?? ""
}

export function getTelegramLang(): string {
  const code = getWebApp()?.initDataUnsafe?.user?.language_code ?? ""
  return code.startsWith("ru") ? "ru" : "en"
}

export function getDeviceTimezone(): string {
  try {
    return Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC"
  } catch {
    return "UTC"
  }
}

export function initTelegram(): void {
  const wa = getWebApp()
  if (wa) {
    try {
      wa.ready()
      wa.expand()
    } catch {
      /* no-op */
    }
  }
}
