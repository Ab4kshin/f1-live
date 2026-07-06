import { useEffect, useRef } from "react"

import type { LivePoint } from "../api/types"

type XY = { x: number; y: number }
type SState = { baseS: number; baseTime: number }

const DEFAULT_LAP_MS = 14000

// Track map.
// - Draws the real track outline from `track`.
// - Cars move with DEAD RECKONING instead of chasing a target every poll:
//   each update we know the driver's fraction-of-lap `s` and the known lap
//   duration (`lapSeconds`), so between server updates we simply keep
//   advancing `s` forward at that constant real-world speed every animation
//   frame. When a fresh update arrives we nudge our estimate gently toward
//   the server's value (small correction, not a snap), so the car always
//   looks like it is continuously driving along the line -- never teleporting,
//   never stuttering -- regardless of the polling interval.
// - Falls back to a soft x/y lerp when there is no track/s (real telemetry).
export function TrackMap({
  points,
  track,
  lapSeconds,
}: {
  points: LivePoint[]
  track?: number[][]
  lapSeconds?: number
}) {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const targetRef = useRef<Map<number, LivePoint>>(new Map())
  const sStateRef = useRef<Map<number, SState>>(new Map())
  const curXYRef = useRef<Map<number, XY>>(new Map())
  const lapMsRef = useRef<number>(DEFAULT_LAP_MS)
  // track outline + cumulative lengths, used to place cars by fraction `s`
  const trackRef = useRef<{ pts: XY[]; cum: number[]; len: number }>({
    pts: [],
    cum: [],
    len: 0,
  })

  useEffect(() => {
    if (lapSeconds && lapSeconds > 0) lapMsRef.current = lapSeconds * 1000
  }, [lapSeconds])

  useEffect(() => {
    const now = performance.now()
    const v = 1 / lapMsRef.current // fraction of lap per ms, constant real-world pace
    const map = new Map<number, LivePoint>()
    for (const p of points) {
      map.set(p.driver_number, p)
      if (typeof p.s === "number") {
        const target = ((p.s % 1) + 1) % 1
        const prev = sStateRef.current.get(p.driver_number)
        // where dead-reckoning alone would have placed us right now
        let predictedNow = target
        if (prev) {
          const elapsed = Math.max(0, now - prev.baseTime)
          predictedNow = (((prev.baseS + v * elapsed) % 1) + 1) % 1
        }
        // shortest signed distance from our own prediction to the real value
        let diff = target - predictedNow
        diff = ((diff % 1) + 1) % 1
        if (diff > 0.5) diff -= 1
        // Only correct a small fraction of the gap so the car keeps flowing
        // forward smoothly instead of snapping to the authoritative value.
        // A bigger unexplained gap (e.g. an overtake changed the running
        // order) is corrected a bit faster so it doesn't lag behind forever.
        const correction = Math.abs(diff) > 0.2 ? 0.5 : 0.18
        const corrected = (((predictedNow + diff * correction) % 1) + 1) % 1
        sStateRef.current.set(p.driver_number, { baseS: corrected, baseTime: now })
      }
    }
    // drop state for drivers no longer present (retired / out of view)
    for (const key of Array.from(sStateRef.current.keys())) {
      if (!map.has(key)) sStateRef.current.delete(key)
    }
    targetRef.current = map
  }, [points])

  useEffect(() => {
    const pts: XY[] = (track || []).map(([x, y]) => ({ x, y }))
    const cum: number[] = [0]
    for (let i = 1; i < pts.length; i++) {
      const dx = pts[i].x - pts[i - 1].x
      const dy = pts[i].y - pts[i - 1].y
      cum.push(cum[i - 1] + Math.hypot(dx, dy))
    }
    trackRef.current = { pts, cum, len: cum[cum.length - 1] || 0 }
  }, [track])

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext("2d")
    if (!ctx) return
    let raf = 0
    let prev = performance.now()

    // point on the outline at fraction-of-length `s`
    const pointAt = (s: number): XY | null => {
      const { pts, cum, len } = trackRef.current
      if (pts.length < 2 || len <= 0) return null
      const d = (((s % 1) + 1) % 1) * len
      let lo = 0
      let hi = cum.length - 1
      while (lo < hi) {
        const mid = (lo + hi) >> 1
        if (cum[mid] < d) lo = mid + 1
        else hi = mid
      }
      const idx = Math.max(0, lo - 1)
      const seg = cum[idx + 1] - cum[idx]
      const f = seg > 0 ? (d - cum[idx]) / seg : 0
      return {
        x: pts[idx].x + (pts[idx + 1].x - pts[idx].x) * f,
        y: pts[idx].y + (pts[idx + 1].y - pts[idx].y) * f,
      }
    }

    const resizeCanvas = () => {
      const dpr = window.devicePixelRatio || 1
      const w = canvas.clientWidth
      const h = canvas.clientHeight
      if (canvas.width !== w * dpr || canvas.height !== h * dpr) {
        canvas.width = w * dpr
        canvas.height = h * dpr
      }
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
      ctx.clearRect(0, 0, w, h)
      return { w, h }
    }

    // screen-space scalers that fit `basis` points into the canvas with padding
    const makeScalers = (basis: XY[], w: number, h: number) => {
      let minX = Infinity
      let maxX = -Infinity
      let minY = Infinity
      let maxY = -Infinity
      for (const p of basis) {
        if (p.x < minX) minX = p.x
        if (p.x > maxX) maxX = p.x
        if (p.y < minY) minY = p.y
        if (p.y > maxY) maxY = p.y
      }
      const pad = 26
      const sx = (v: number) =>
        pad + ((v - minX) / (maxX - minX || 1)) * (w - pad * 2)
      const sy = (v: number) =>
        pad + ((v - minY) / (maxY - minY || 1)) * (h - pad * 2)
      return { sx, sy }
    }

    const drawOutline = (
      outline: XY[],
      sx: (v: number) => number,
      sy: (v: number) => number,
    ) => {
      ctx.beginPath()
      ctx.moveTo(sx(outline[0].x), sy(outline[0].y))
      for (let k = 1; k < outline.length; k++) {
        ctx.lineTo(sx(outline[k].x), sy(outline[k].y))
      }
      ctx.closePath()
      ctx.lineJoin = "round"
      ctx.lineCap = "round"
      ctx.strokeStyle = "rgba(255,255,255,0.13)"
      ctx.lineWidth = 16
      ctx.stroke()
      ctx.strokeStyle = "rgba(255,255,255,0.55)"
      ctx.lineWidth = 2
      ctx.stroke()
    }

    // dead-reckon along the track outline when we have lap-fraction `s`,
    // otherwise fall back to a soft x/y lerp (real telemetry has no `s`)
    const resolveCarXY = (
      p: LivePoint,
      hasTrack: boolean,
      sx: (v: number) => number,
      sy: (v: number) => number,
      now: number,
      v: number,
      alpha: number,
    ): XY | null => {
      if (hasTrack && typeof p.s === "number") {
        const st = sStateRef.current.get(p.driver_number)
        const s = st
          ? (((st.baseS + v * (now - st.baseTime)) % 1) + 1) % 1
          : ((p.s % 1) + 1) % 1
        const xy = pointAt(s)
        if (!xy) return null
        return { x: sx(xy.x), y: sy(xy.y) }
      }
      const cur = curXYRef.current.get(p.driver_number) || { x: p.x, y: p.y }
      cur.x += (p.x - cur.x) * alpha
      cur.y += (p.y - cur.y) * alpha
      curXYRef.current.set(p.driver_number, cur)
      return { x: sx(cur.x), y: sy(cur.y) }
    }

    const drawCar = (p: LivePoint, px: number, py: number) => {
      ctx.beginPath()
      ctx.arc(px, py, 6, 0, Math.PI * 2)
      ctx.fillStyle = p.team_color || "#fff"
      ctx.fill()
      ctx.fillStyle = "#fff"
      ctx.font = "9px sans-serif"
      ctx.fillText(p.code || String(p.driver_number), px + 8, py + 3)
    }

    const render = (nowT: number) => {
      const dt = Math.min(0.05, (nowT - prev) / 1000)
      prev = nowT
      const { w, h } = resizeCanvas()

      const outline = trackRef.current.pts
      const targets = Array.from(targetRef.current.values())
      const hasTrack = outline.length > 2

      const basis: XY[] = hasTrack ? outline : targets
      if (basis.length === 0) {
        raf = requestAnimationFrame(render)
        return
      }
      const { sx, sy } = makeScalers(basis, w, h)

      if (hasTrack) drawOutline(outline, sx, sy)

      const now = performance.now()
      const v = 1 / lapMsRef.current
      const alpha = 1 - Math.exp(-6 * dt) // fallback lerp smoothing (real telemetry only)
      for (const p of targets) {
        const xy = resolveCarXY(p, hasTrack, sx, sy, now, v, alpha)
        if (!xy) continue
        drawCar(p, xy.x, xy.y)
      }
      raf = requestAnimationFrame(render)
    }

    raf = requestAnimationFrame(render)
    return () => cancelAnimationFrame(raf)
  }, [])

  return <canvas ref={canvasRef} className="track" />
}
