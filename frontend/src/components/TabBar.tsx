import { useI18n } from "../i18n"

export type Tab = "next" | "results" | "standings" | "live"

export function TabBar({
  active,
  onChange,
  isLive,
}: {
  active: Tab
  onChange: (t: Tab) => void
  isLive: boolean
}) {
  const { t } = useI18n()
  const tabs: { key: Tab; ic: string; label: string; live?: boolean }[] = [
    { key: "next", ic: "🏁", label: t.next },
    { key: "results", ic: "🏆", label: t.results },
    { key: "standings", ic: "📊", label: t.standings },
    { key: "live", ic: isLive ? "🔴" : "⚪", label: t.live, live: true },
  ]
  return (
    <nav className="tabbar">
      {tabs.map((tab) => (
        <button
          key={tab.key}
          className={`tab ${active === tab.key ? "active" : ""} ${
            tab.live && isLive ? "live-on" : ""
          }`}
          onClick={() => onChange(tab.key)}
        >
          <span className="ic">{tab.ic}</span>
          {tab.label}
        </button>
      ))}
    </nav>
  )
}
