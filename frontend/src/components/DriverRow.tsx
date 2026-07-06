import type { CSSProperties } from "react"

export function DriverRow({
  pos,
  color,
  name,
  sub,
  right,
}: {
  pos: string | number
  color?: string
  name: string
  sub?: string
  right?: string
}) {
  const barStyle: CSSProperties = { background: color || "#888" }
  return (
    <div className="row">
      <div className="pos">{pos}</div>
      <div className="team-bar" style={barStyle} />
      <div className="grow">
        <div className="name">{name}</div>
        {sub && <div className="sub">{sub}</div>}
      </div>
      {right && <div className="gap">{right}</div>}
    </div>
  )
}
