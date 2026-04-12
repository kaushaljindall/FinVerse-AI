/**
 * App.jsx  —  Phase 5 root component
 * Clean shell: header + workspace layout
 */

import React from 'react'
import { useWebSocket } from './hooks/useWebSocket'
import { useStreamStore } from './store/streamStore'
import { DashboardPage } from './pages/DashboardPage'

function ConnectionBadge() {
  const status = useStreamStore((s) => s.status)
  return (
    <div className={`connection-badge ${status}`} role="status" aria-label={`WebSocket: ${status}`}>
      <span className={`badge-indicator ${status === 'connecting' ? 'pulsing' : ''}`} />
      {status === 'connected'    && 'Live'}
      {status === 'connecting'   && 'Connecting…'}
      {status === 'disconnected' && 'Offline'}
    </div>
  )
}

export default function App() {
  const { sendQuery } = useWebSocket()

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="header-brand">
          <div className="brand-logo">🧠</div>
          <span className="brand-name">FinVerse AI</span>
          <span className="brand-version">Phase 5</span>
        </div>
        <div className="header-controls">
          <ConnectionBadge />
        </div>
      </header>
      <DashboardPage sendQuery={sendQuery} />
    </div>
  )
}
