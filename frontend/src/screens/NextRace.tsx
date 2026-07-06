import { useEffect, useState, type CSSProperties } from "react"

import type { Race } from "../api/types"
import { api } from "../api/client"
import { EmptyState } from "../components/EmptyState"
import { Loader } from "../components/Loader"
import { useCountdown } from "../hooks/useCountdown"
import { useI18n } from "../i18n"

const dateStyle: CSSProperties = { marginTop: 8 }

function toIso(date?: string, time?: string) {
  if (!date) return null
  return `${date}T${time || "00:00:00Z"}`.replace("Z", "+00:00")
}

export function NextRace() {
  const { t, lang } = useI18n()
  const [race, setRace] = useState<Race | null>(null)
  const [state, setState] = useState<"load" | "ok" | "empty" | "err">("load")

  useEffect(() => {
    api
      .nextRace()
      .then((r) => {
        if (r.race) {
          setRace(r.race)
          setState("ok")
        } else setState("empty")
      })
      .catch(() => setState("err"))
  }, [])

  const iso = race ? toIso(race.date, race.time) : null
  const cd = useCountdown(iso)

  if (state === "load") return <Loader />
  if (state === "err") return <EmptyState text={t.error} />
  if (state === "empty" || !race) return <EmptyState text={t.noData} />

  const when = iso
    ? new Date(iso).toLocaleString(lang === "ru" ? "ru-RU" : "en-US", {
        weekday: "short",
        day: "numeric",
        month: "short",
        hour: "2-digit",
        minute: "2-digit",
      })
    : "TBA"

  return (
    <div className="screen">
      <div className="muted">{t.nextRace}</div>
      <div className="title">{race.race_name}</div>
      <div className="card">
        <div className="name">{race.circuit}</div>
        <div className="sub">
          {[race.locality, race.country].filter(Boolean).join(", ")}
        </div>
        <div className="muted" style={dateStyle}>
          {when}
        </div>
        <div className="muted">{t.countdownTo}:</div>
        <div className="countdown">{cd.text}</div>
      </div>
    </div>
  )
}
