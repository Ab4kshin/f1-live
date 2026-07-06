import { useEffect, useState } from "react"

import type { RaceResults } from "../api/types"
import { api } from "../api/client"
import { DriverRow } from "../components/DriverRow"
import { EmptyState } from "../components/EmptyState"
import { Loader } from "../components/Loader"
import { teamColor } from "../lib/teamColors"
import { useI18n } from "../i18n"

export function Results() {
  const { t } = useI18n()
  const [race, setRace] = useState<RaceResults | null>(null)
  const [state, setState] = useState<"load" | "ok" | "empty" | "err">("load")

  useEffect(() => {
    api
      .lastResults()
      .then((r) => {
        if (r.race) {
          setRace(r.race)
          setState("ok")
        } else setState("empty")
      })
      .catch(() => setState("err"))
  }, [])

  if (state === "load") return <Loader />
  if (state === "err") return <EmptyState text={t.error} />
  if (state === "empty" || !race) return <EmptyState text={t.noData} />

  return (
    <div className="screen">
      <div className="muted">{t.lastResults}</div>
      <div className="title">{race.race_name}</div>
      {race.results.map((r) => (
        <DriverRow
          key={r.position}
          pos={r.position}
          color={teamColor(r.team)}
          name={r.driver}
          sub={r.team}
          right={`${r.time || r.status || ""}  ·  ${r.points} ${t.points}`}
        />
      ))}
    </div>
  )
}
