// Тема: следуем теме Telegram; тёмная по умолчанию.
import { getWebApp } from "./sdk"

export function currentColorScheme(): "light" | "dark" {
  const wa = getWebApp()
  const scheme = wa?.colorScheme
  if (scheme === "light" || scheme === "dark") return scheme
  return "dark" // дефолт — тёмная
}
