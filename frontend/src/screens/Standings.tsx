import { useEffect, useState } from "react"

import type { ConstructorStanding, DriverStanding } from "../api/types"
import { api } from "../api/client"
import { DriverRow } from "../components/DriverRow"
import { EmptyState } from "../components/EmptyState"
import { Loader } from "../components/Loader"
import { teamColor } from "../lib/teamColors"
import { useI18n } from "../i18n"

type SubTab = "drivers" | "constructors"

export function Standings() {
  const { t } = useI18n()
  const [tab, setTab] = useState<SubTab>("drivers")
  const [drivers, setDrivers] = useState<DriverStanding[] | null>(null)
  const [teams, setTeams] = useState<ConstructorStanding[] | null>(null)
  const [err, setErr] = useState(false)

  useEffect(() => {
    api.driverStandings().then((r) => setDrivers(r.standings)).catch(() => setErr(true))
    api
      .constructorStandings()
      .then((r) => setTeams(r.standings))
      .catch(() => setErr(true))
  }, [])

  const loading = drivers === null && teams === null

  return (
    <div className="screen">
      <div className="tabs-toggle">
        <button
          className={tab === "drivers" ? "active" : ""}
          onClick={() => setTab("drivers")}
        >
          {t.drivers}
        </button>
        <button
          className={tab === "constructors" ? "active" : ""}
          onClick={() => setTab("constructors")}
        >
          {t.constructors}
        </button>
      </div>

      {err && <EmptyState text={t.error} />}
      {!err && loading && <Loader />}

      {!err && tab === "drivers" &&
        drivers?.map((s) => (
          <DriverRow
            key={s.position}
            pos={s.position}
            color={teamColor(s.team)}
            name={s.driver}
            sub={s.team}
            right={`${s.points} ${t.points}`}
          />
        ))}

      {!err && tab === "constructors" &&
        teams?.map((s) => (
          <DriverRow
            key={s.position}
            pos={s.position}
            color={teamColor(s.team)}
            name={s.team}
            sub={s.nationality}
            right={`${s.points} ${t.points}`}
          />
        ))}
    </div>
  )
}
