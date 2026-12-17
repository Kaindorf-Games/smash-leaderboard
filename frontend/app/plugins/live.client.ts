// One shared WebSocket per browser tab. The backend sends
// {"type":"changed","tournament_id":<id|null>} after every admin change;
// pages subscribe with useLive() and reload what they show.

export type LiveStatus = 'connecting' | 'live' | 'offline'
/** A tournament id, null for list-level changes, or 'all' after a reconnect (events may have been missed). */
export type LiveEvent = number | null | 'all'
type Listener = (e: LiveEvent) => void

export default defineNuxtPlugin(() => {
  const config = useRuntimeConfig()
  const status = useState<LiveStatus>('live-status', () => 'connecting')
  const listeners = new Set<Listener>()

  let ws: WebSocket | null = null
  let retries = 0
  let everConnected = false
  let pingTimer: ReturnType<typeof setInterval> | undefined
  let retryTimer: ReturnType<typeof setTimeout> | undefined

  const emit = (e: LiveEvent) => listeners.forEach((fn) => fn(e))

  function url() {
    if (config.public.wsUrl) return config.public.wsUrl as string
    const proto = location.protocol === 'https:' ? 'wss' : 'ws'
    return `${proto}://${location.host}/api/ws`
  }

  function connect() {
    clearTimeout(retryTimer)
    if (ws && (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING)) return
    status.value = 'connecting'
    ws = new WebSocket(url())

    ws.onopen = () => {
      status.value = 'live'
      retries = 0
      // After a drop we may have missed changes: reload everything once.
      if (everConnected) emit('all')
      everConnected = true
      clearInterval(pingTimer)
      pingTimer = setInterval(() => ws?.readyState === WebSocket.OPEN && ws.send('ping'), 25_000)
    }
    ws.onmessage = (msg) => {
      try {
        const data = JSON.parse(msg.data)
        if (data.type === 'changed') emit(data.tournament_id ?? null)
      } catch {
        // ignore malformed messages
      }
    }
    ws.onclose = () => {
      clearInterval(pingTimer)
      status.value = 'offline'
      const delay = Math.min(1000 * 2 ** retries, 15_000)
      retries++
      retryTimer = setTimeout(connect, delay)
    }
    ws.onerror = () => ws?.close()
  }

  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'visible') connect()
  })
  connect()

  return {
    provide: {
      live: {
        on(fn: Listener) {
          listeners.add(fn)
          return () => listeners.delete(fn)
        },
      },
    },
  }
})
