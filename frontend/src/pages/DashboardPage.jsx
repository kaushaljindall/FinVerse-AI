/**
 * pages/DashboardPage.jsx  —  Phase 5
 *
 * 3-panel layout:
 *   LEFT:  query input + agent pipeline steps + live stream log
 *   RIGHT: tabbed sidebar — Decision / Behavior / Proactive
 */

import React from 'react'
import { QueryInput } from '../components/QueryInput'
import { AgentPipeline } from '../components/AgentPipeline'
import { StreamLog } from '../components/StreamLog'
import { DecisionSidebar } from '../components/DecisionSidebar'
import { useStreamStore } from '../store/streamStore'

export function DashboardPage({ sendQuery }) {
  const isRunning = useStreamStore((s) => s.isRunning)

  return (
    <div className="workspace">
      {/* ── LEFT PANEL ─────────────────────────────────────────────── */}
      <div className="query-panel">
        {/* Running bar at top */}
        {isRunning && <div className="running-strip" role="progressbar" aria-label="Agents running" />}

        {/* Query input */}
        <div className="query-area">
          <QueryInput sendQuery={sendQuery} />
        </div>

        {/* Stream area: agent pipeline + log */}
        <div className="stream-area">
          <AgentPipeline />
          <div className="stream-log-area">
            <div className="stream-log-header">
              <span className="panel-label">Live Agent Stream</span>
              <ClearButton />
            </div>
            <StreamLog />
          </div>
        </div>
      </div>

      {/* ── RIGHT PANEL ────────────────────────────────────────────── */}
      <DecisionSidebar />
    </div>
  )
}

function ClearButton() {
  const resetRun = useStreamStore((s) => s.resetRun)
  const events = useStreamStore((s) => s.events)
  if (events.length === 0) return null
  return (
    <button className="clear-btn" onClick={resetRun} title="Clear session">
      Clear
    </button>
  )
}
