import { useEffect, useState } from "react"

import { api } from "./api/client"
import { TabBar, type Tab } from "./components/TabBar"
import { Layout } from "./components/Layout"
import { Live } from "./screens/Live"
import { NextRace } from "./screens/NextRace"
import { Results } from "./screens/Results"
import { Standings } from "./screens/Standings"
import { getDeviceTimezone } from "./telegram/sdk"
import { useI18n } from "./i18n"

export function App() {
  const [tab, setTab] = useState<Tab>("next")
  const [isLive, setIsLive] = useState(false)
  const { setLang } = useI18n()

  // При входе: берём язык из СОХРАНЁННЫХ настроек (выбран в боте),
  // а не из языка Telegram-клиента. И отдельно шлём текущий часовой пояс.
  useEffect(() => {
    api
      .getPrefs()
      .then((p) => {
        if (p.lang === "en" || p.lang === "ru") setLang(p.lang)
      })
      .catch(() => {
        /* нет сохранённых настроек — остаёмся на языке по умолчанию */
      })
    api.setTimezone(getDeviceTimezone()).catch(() => {
      /* тихо игнорируем — не критично для UI */
    })
  }, [setLang])

  // Периодически проверяем live-статус (для подсветки таба)
  useEffect(() => {
    let active = true
    const check = () =>
      api
        .liveStatus()
        .then((s) => active && setIsLive(!!s.is_live))
        .catch(() => {})
    check()
    const id = setInterval(check, 30000)
    return () => {
      active = false
      clearInterval(id)
    }
  }, [])

  return (
    <Layout>
      {tab === "next" && <NextRace />}
      {tab === "results" && <Results />}
      {tab === "standings" && <Standings />}
      {tab === "live" && <Live />}
      <TabBar active={tab} onChange={setTab} isLive={isLive} />
    </Layout>
  )
}
