import { useEffect, useState } from "react"

export function useCountdown(targetIso?: string | null) {
  const [now, setNow] = useState(() => Date.now())

  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(id)
  }, [])

  if (!targetIso) return { text: "--", done: false }
  const target = new Date(targetIso).getTime()
  if (isNaN(target)) return { text: "--", done: false }
  const diff = Math.floor((target - now) / 1000)
  if (diff <= 0) return { text: "LIVE / soon", done: true }
  const d = Math.floor(diff / 86400)
  const h = Math.floor((diff % 86400) / 3600)
  const m = Math.floor((diff % 3600) / 60)
  const s = diff % 60
  const pad = (n: number) => String(n).padStart(2, "0")
  const text = d > 0 ? `${d}d ${pad(h)}:${pad(m)}:${pad(s)}` : `${pad(h)}:${pad(m)}:${pad(s)}`
  return { text, done: false }
}
