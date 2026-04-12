/**
 * hooks/useWebSocket.js
 *
 * Custom hook that manages the lifecycle of a WebSocket connection to the
 * FinVerse AI backend. Designed to be the ONLY place that touches the raw
 * WebSocket API — all other components interact via the Zustand store.
 *
 * Features:
 *  - Automatic reconnection with exponential backoff
 *  - Heartbeat ping every 30 seconds
 *  - Decoupled message dispatch (events → Zustand)
 *  - Clean teardown on unmount
 */

import { useCallback, useEffect, useRef } from 'react'
import { useStreamStore } from '../store/streamStore'

const WS_URL = 'ws://127.0.0.1:8000/ws/stream'
const MAX_RETRIES = 5
const BASE_DELAY_MS = 1000
const HEARTBEAT_INTERVAL_MS = 30_000

export function useWebSocket() {
  const wsRef = useRef(null)
  const retriesRef = useRef(0)
  const heartbeatRef = useRef(null)
  const reconnectTimerRef = useRef(null)
  const mountedRef = useRef(true)

  const {
    setStatus,
    addEvent,
    setRunning,
    resetRun,
  } = useStreamStore()

  // ─── Heartbeat ──────────────────────────────────────────────────────────
  const startHeartbeat = useCallback(() => {
    heartbeatRef.current = setInterval(() => {
      if (wsRef.current?.readyState === WebSocket.OPEN) {
        wsRef.current.send(JSON.stringify({ type: 'ping' }))
      }
    }, HEARTBEAT_INTERVAL_MS)
  }, [])

  const stopHeartbeat = useCallback(() => {
    if (heartbeatRef.current) {
      clearInterval(heartbeatRef.current)
      heartbeatRef.current = null
    }
  }, [])

  // ─── Connect ────────────────────────────────────────────────────────────
  const connect = useCallback(() => {
    if (!mountedRef.current) return
    if (wsRef.current?.readyState === WebSocket.OPEN || wsRef.current?.readyState === WebSocket.CONNECTING) return

    const finverseToken = localStorage.getItem('finverse_token')
    if (!finverseToken) {
      console.warn('[WS] Skipping connection until authenticated.')
      return
    }

    setStatus('connecting')
    const ws = new WebSocket(WS_URL)
    wsRef.current = ws

    ws.onopen = () => {
      if (!mountedRef.current) return
      retriesRef.current = 0
      setStatus('connected')
      
      // Inject auth/user_id right after connecting
      if (finverseToken) {
         try {
             const base64Url = finverseToken.split('.')[1];
             const base64 = base64Url.replace(/-/g, '+').replace(/_/g, '/');
             const pad = base64.length % 4;
             const paddedBase64 = pad ? base64 + '='.repeat(4 - pad) : base64;
             const payload = JSON.parse(atob(paddedBase64));
             if (payload.user_id) {
                 ws.send(JSON.stringify({ user_id: payload.user_id }));
             }
         } catch(e) {
             console.error("[WS] Auth parse error:", e);
         }
      }

      startHeartbeat()
    }

    ws.onmessage = (e) => {
      if (!mountedRef.current) return
      try {
        const event = JSON.parse(e.data)
        addEvent(event)

        // Mark run complete
        if (event.event === 'complete') setRunning(false)
        // Mark run start on first non-ping event of a new query
        if (['thinking', 'action'].includes(event.event)) setRunning(true)
      } catch {
        console.warn('[WS] Failed to parse message:', e.data)
      }
    }

    ws.onerror = (err) => {
      console.error('[WS] Error:', err)
    }

    ws.onclose = () => {
      if (!mountedRef.current) return
      stopHeartbeat()
      setStatus('disconnected')
      setRunning(false)

      const hasNextToken = !!localStorage.getItem('finverse_token')
      if (hasNextToken && retriesRef.current < MAX_RETRIES) {
        const delay = BASE_DELAY_MS * Math.pow(2, retriesRef.current)
        retriesRef.current += 1
        console.info(`[WS] Reconnecting in ${delay}ms (attempt ${retriesRef.current})…`)
        reconnectTimerRef.current = setTimeout(connect, delay)
      }
    }
  }, [setStatus, addEvent, setRunning, startHeartbeat, stopHeartbeat])

  // ─── Send query ─────────────────────────────────────────────────────────
  const sendQuery = useCallback((query) => {
    if (wsRef.current?.readyState !== WebSocket.OPEN) {
      console.warn('[WS] Cannot send — not connected.')
      return false
    }
    resetRun()
    wsRef.current.send(JSON.stringify({ query }))
    return true
  }, [resetRun])

  // ─── Lifecycle ───────────────────────────────────────────────────────────
  useEffect(() => {
    mountedRef.current = true
    return () => {
      mountedRef.current = false
      clearTimeout(reconnectTimerRef.current)
      stopHeartbeat()
      wsRef.current?.close(1000, 'Component unmounted')
    }
  }, [stopHeartbeat])

  return { sendQuery, connect }
}
