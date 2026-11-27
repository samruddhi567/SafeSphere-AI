import { useEffect, useRef, useState, useCallback } from 'react'

const WS_URL = `${window.location.protocol === 'https:' ? 'wss' : 'ws'}://${window.location.host}/ws/events`

/**
 * useWebSocket – connects to the SafeSphere AI WebSocket event stream.
 *
 * @returns {{ events: Array, status: string, lastEvent: object|null }}
 */
export function useWebSocket(maxEvents = 100) {
  const [events,    setEvents]    = useState([])
  const [status,    setStatus]    = useState('connecting')  // connecting | open | closed | error
  const [lastEvent, setLastEvent] = useState(null)
  const wsRef    = useRef(null)
  const pingRef  = useRef(null)

  const connect = useCallback(() => {
    try {
      const ws = new WebSocket(WS_URL)
      wsRef.current = ws

      ws.onopen = () => {
        setStatus('open')
        // Send keep-alive pings every 20s
        pingRef.current = setInterval(() => {
          if (ws.readyState === WebSocket.OPEN) ws.send('ping')
        }, 20_000)
      }

      ws.onmessage = (e) => {
        try {
          const event = JSON.parse(e.data)
          if (event === 'pong') return
          setLastEvent(event)
          setEvents(prev => [event, ...prev].slice(0, maxEvents))
        } catch { /* ignore malformed */ }
      }

      ws.onerror = () => setStatus('error')

      ws.onclose = () => {
        setStatus('closed')
        clearInterval(pingRef.current)
        // Auto-reconnect after 3s
        setTimeout(connect, 3_000)
      }
    } catch {
      setStatus('error')
    }
  }, [maxEvents])

  useEffect(() => {
    connect()
    return () => {
      clearInterval(pingRef.current)
      wsRef.current?.close()
    }
  }, [connect])

  return { events, status, lastEvent }
}
