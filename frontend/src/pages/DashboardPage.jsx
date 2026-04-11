/**
 * pages/DashboardPage.jsx
 *
 * Main dashboard page. Composes the query input and stream log panels.
 * This exists as a separate page so routing can be added cleanly in Phase 1.
 */

import React from 'react'
import { QueryInput } from '../components/QueryInput'
import { StreamLog } from '../components/StreamLog'
import { Sidebar } from '../components/Sidebar'
import { useStreamStore } from '../store/streamStore'

export function DashboardPage({ sendQuery }) {
  const isRunning = useStreamStore((s) => s.isRunning)

  return (
    <div className="workspace">
      {/* ── Left: Query + Log ─────────────────────────────────────── */}
      <main className="query-panel">
        {isRunning && <div className="running-strip" role="progressbar" aria-label="Agent running" />}

        <span className="panel-title">Query</span>
        <QueryInput sendQuery={sendQuery} />

        <div className="stream-log-container">
          <span className="panel-title" style={{ marginBottom: '.5rem' }}>
            Live Agent Stream
          </span>
          <StreamLog />
        </div>
      </main>

      {/* ── Right: Sidebar ────────────────────────────────────────── */}
      <Sidebar />
    </div>
  )
}
