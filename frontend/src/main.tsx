import { AppRoot } from "@telegram-apps/telegram-ui"
import "@telegram-apps/telegram-ui/dist/styles.css"
import React from "react"
import ReactDOM from "react-dom/client"

import { App } from "./App"
import "./index.css"
import { I18nProvider } from "./i18n"
import { getTelegramLang, initTelegram } from "./telegram/sdk"
import { currentColorScheme } from "./telegram/theme"

initTelegram()

const lang = getTelegramLang() as "en" | "ru"
const scheme = currentColorScheme()

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <AppRoot appearance={scheme}>
      <I18nProvider initialLang={lang}>
        <App />
      </I18nProvider>
    </AppRoot>
  </React.StrictMode>,
)
