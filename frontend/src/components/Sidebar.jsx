/**
 * components/Sidebar.jsx
 *
 * Right sidebar showing:
 *  - Live stats (event count, status)
 *  - Agent step progress tracker
 *  - Clear button
 */

import React from 'react'
import { useStreamStore } from '../store/streamStore'

const STEP_LABELS = {
  planning:   'Planning',
  searching:  'Searching',
  processing: 'Processing',
  final:      'Final Answer',
}

const STEP_ORDER = ['planning', 'searching', 'processing', 'final']

function StepIcon({ status }) {
  if (status === 'done')   return <span className="step-check">✓</span>
  if (status === 'active') return <span className="step-check">⟳</span>
  return <span className="step-check" style={{ opacity: .3 }}>○</span>
}

export function Sidebar() {
  const events       = useStreamStore((s) => s.events)
  const status       = useStreamStore((s) => s.status)
  const isRunning    = useStreamStore((s) => s.isRunning)
  const completedSteps = useStreamStore((s) => s.completedSteps)
  const activeStep   = useStreamStore((s) => s.activeStep)
  const clearEvents  = useStreamStore((s) => s.clearEvents)

  const statusColor = {
    connected:    'var(--color-result)',
    connecting:   'var(--color-complete)',
    disconnected: 'var(--color-error)',
  }[status] ?? 'var(--color-text-muted)'

  const eventsByType = events.reduce((acc, e) => {
    acc[e.event] = (acc[e.event] ?? 0) + 1
    return acc
  }, {})

  return (
    <aside className="sidebar">
      {/* Stats */}
      <div className="sidebar-section">
        <span className="panel-title">Live Stats</span>

        <div className="stat-card">
          <span className="stat-label">Connection</span>
          <span className="stat-value" style={{ color: statusColor, fontSize: '1rem', fontWeight: 600 }}>
            {status.toUpperCase()}
          </span>
        </div>

        <div className="stat-card">
          <span className="stat-label">Events Received</span>
          <span className="stat-value">{events.length}</span>
          <span className="stat-sub">
            {Object.entries(eventsByType).map(([type, n]) => `${type}: ${n}`).join(' · ')}
          </span>
        </div>
      </div>

      {/* Step progress */}
      <div className="sidebar-section">
        <span className="panel-title">Agent Steps</span>
        <div className="steps-list">
          {STEP_ORDER.map((step) => {
            const isDone   = completedSteps.includes(step)
            const isActive = !isDone && activeStep === step && isRunning
            const cls      = isDone ? 'done' : isActive ? 'active' : ''
            return (
              <div key={step} className={`step-item ${cls}`}>
                <StepIcon status={isDone ? 'done' : isActive ? 'active' : 'pending'} />
                {STEP_LABELS[step]}
              </div>
            )
          })}
        </div>
      </div>

      {/* Actions */}
      <div className="sidebar-section">
        <button
          id="clear-log-btn"
          className="clear-btn"
          onClick={clearEvents}
          disabled={events.length === 0}
        >
          Clear Log
        </button>
      </div>
    </aside>
  )
}
