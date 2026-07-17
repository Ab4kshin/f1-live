import type { CSSProperties } from "react"

import type { LivePoint, LivePosition, LiveStatus } from "../api/types"
import { api } from "../api/client"
import { DriverRow } from "../components/DriverRow"
import { EmptyState } from "../components/EmptyState"
import { Loader } from "../components/Loader"
import { TrackMap } from "../components/TrackMap"
import { useLivePolling } from "../hooks/useLivePolling"
import { useI18n } from "../i18n"

const mapCardStyle: CSSProperties = { padding: 0, overflow: "hidden" }

export function Live() {
  const { t, lang } = useI18n()

  const status = useLivePolling<LiveStatus>(() => api.liveStatus(), 15000, true)
  const isLive = !!status.data?.is_live

  const positions = useLivePolling<{ positions: LivePosition[] }>(
    () => api.livePositions(),
    2000,
    isLive,
  )
  const map = useLivePolling<{
    points: LivePoint[]
    track?: number[][]
    lap_seconds?: number
  }>(() => api.liveMap(), 1000, isLive)

  if (status.data === null) return <Loader />

  if (!isLive) {
    const sess = status.data?.session
    const next = sess?.date_start
      ? new Date(sess.date_start).toLocaleString(lang === "ru" ? "ru-RU" : "en-US", {
          weekday: "short",
          day: "numeric",
          month: "short",
          hour: "2-digit",
          minute: "2-digit",
        })
      : null
    return (
      <div className="screen">
        <EmptyState text={t.noLive} />
        {next && (
          <div className="center">
            {t.nextSession}: {next}
          </div>
        )}
      </div>
    )
  }

  const sess = status.data?.session
  const pts = map.data?.points || []
  const track = map.data?.track
  const finished = !!status.data?.race_finished

  if (finished) {
    return (
      <div className="screen">
        <div className="title">{t.raceFinished}</div>
        <div className="muted">
          {sess?.country_name ? `${sess.country_name} · ` : ""}
          {t.finalResults}
        </div>
        {positions.data?.positions?.length ? (
          positions.data.positions.map((p) => (
            <DriverRow
              key={p.driver_number}
              pos={p.position}
              color={p.team_color}
              name={p.name || p.code || `#${p.driver_number}`}
              sub={p.team}
              right={p.status === "DNF" ? "DNF" : String(p.gap)}
            />
          ))
        ) : (
          <Loader />
        )}
      </div>
    )
  }

  return (
    <div className="screen">
      <div className="title">
        🔴 {sess?.country_name || sess?.session_name || "Live"}
      </div>
      {sess?.lap != null && sess?.total_laps != null && (
        <div className="muted">
          {t.lap} {sess.lap} / {sess.total_laps}
        </div>
      )}

      <div className="muted">{t.trackMap}</div>
      <div className="card" style={mapCardStyle}>
        <TrackMap points={pts} track={track} lapSeconds={map.data?.lap_seconds} />
      </div>

      <div className="muted">{t.positions}</div>
      {positions.data?.positions?.length ? (
        positions.data.positions.map((p) => (
          <DriverRow
            key={p.driver_number}
            pos={p.position}
            color={p.team_color}
            name={p.name || p.code || `#${p.driver_number}`}
            sub={p.team}
            right={
              p.status === "PIT" ? "PIT" : p.status === "OUT" ? "OUT" : String(p.gap)
            }
          />
        ))
      ) : (
        <EmptyState text={t.noData} />
      )}
    </div>
  )
}
