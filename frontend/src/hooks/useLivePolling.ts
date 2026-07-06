import { useEffect, useRef, useState } from "react"

export function useLivePolling<T>(
  fetcher: () => Promise<T>,
  intervalMs: number,
  active: boolean,
) {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState(false)
  const savedFetcher = useRef(fetcher)
  savedFetcher.current = fetcher

  useEffect(() => {
    if (!active) return
    let cancelled = false

    const tick = async () => {
      try {
        const res = await savedFetcher.current()
        if (!cancelled) {
          setData(res)
          setError(false)
        }
      } catch {
        if (!cancelled) setError(true)
      }
    }

    tick()
    const id = setInterval(tick, intervalMs)
    return () => {
      cancelled = true
      clearInterval(id)
    }
  }, [intervalMs, active])

  return { data, error }
}
