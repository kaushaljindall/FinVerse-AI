/**
 * App.jsx
 *
 * Root application component.
 * Responsible for:
 *  - Mounting the WebSocket hook (once)
 *  - Rendering the global header
 *  - Rendering the current page (DashboardPage for Phase 0)
 */

import React from 'react'
import { useWebSocket } from './hooks/useWebSocket'
import { useStreamStore } from './store/streamStore'
import { DashboardPage } from './pages/DashboardPage'

function ConnectionBadge() {
  const status = useStreamStore((s) => s.status)
  const isConnecting = status === 'connecting'

  return (
    <div
      className={`connection-badge ${status}`}
      role="status"
      aria-label={`WebSocket: ${status}`}
    >
      <span className={`badge-indicator ${isConnecting ? 'pulsing' : ''}`} />
      {status === 'connected'    && 'Connected'}
      {status === 'connecting'   && 'Connecting…'}
      {status === 'disconnected' && 'Disconnected'}
    </div>
  )
}

export default function App() {
  const { sendQuery } = useWebSocket()

  return (
    <div className="app-shell">
      {/* ── Header ───────────────────────────────────────────────── */}
      <header className="app-header">
        <div className="header-brand">
          <span className="brand-dot" />
          FinVerse AI
        </div>
        <ConnectionBadge />
      </header>

      {/* ── Page ─────────────────────────────────────────────────── */}
      <DashboardPage sendQuery={sendQuery} />
    </div>
  )
}
