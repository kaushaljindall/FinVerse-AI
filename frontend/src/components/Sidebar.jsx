/**
 * components/Sidebar.jsx
 *
 * Phase 2 — Live multi-agent execution panel.
 *
 * Shows:
 *  - Connection status
 *  - Live per-agent status with animated indicators
 *  - Event type breakdown
 *  - Clear button
 */

import React from 'react'
import { useStreamStore, AGENT_META } from '../store/streamStore'

// Agents displayed in the sidebar (execution order)
const AGENT_ORDER = [
  'orchestrating',
  'searching',
  'budget',
  'fraud',
  'explanation',
  'final',
]

function AgentStatusIcon({ status }) {
  if (status === 'done')    return <span style={{ color: '#34d399', fontSize: '.9rem' }}>✓</span>
  if (status === 'error')   return <span style={{ color: '#f87171', fontSize: '.9rem' }}>✗</span>
  if (status === 'running') return (
    <span style={{
      display: 'inline-block', width: '10px', height: '10px',
      borderRadius: '50%', background: '#60a5fa',
      animation: 'pulse 1s ease-in-out infinite',
    }} />
  )
  return <span style={{ opacity: .25, fontSize: '.85rem' }}>○</span>
}

function AgentRow({ stepKey, status }) {
  const meta = AGENT_META[stepKey] ?? { icon: '·', label: stepKey, color: '#94a3b8' }
  const isActive = status === 'running'
  const isDone   = status === 'done'
  const isError  = status === 'error'

  const rowBg = isActive ? 'rgba(96,165,250,.07)' : isDone ? 'rgba(52,211,153,.05)' : 'transparent'
  const borderColor = isActive ? 'rgba(96,165,250,.3)' : isDone ? 'rgba(52,211,153,.2)' : 'rgba(255,255,255,.05)'

  return (
    <div style={{
      display: 'flex', alignItems: 'center', gap: '.5rem',
      padding: '.4rem .6rem', borderRadius: '7px',
      background: rowBg, border: `1px solid ${borderColor}`,
      transition: 'background .3s, border-color .3s',
    }}>
      <span style={{ fontSize: '.9rem' }}>{meta.icon}</span>
      <span style={{
        flex: 1, fontSize: '.78rem',
        color: isDone ? '#34d399' : isActive ? meta.color : isError ? '#f87171' : 'var(--color-text-muted)',
        fontWeight: isActive || isDone ? 600 : 400,
      }}>
        {meta.label}
      </span>
      <AgentStatusIcon status={status} />
    </div>
  )
}

export function Sidebar() {
  const events         = useStreamStore((s) => s.events)
  const status         = useStreamStore((s) => s.status)
  const isRunning      = useStreamStore((s) => s.isRunning)
  const agentStatuses  = useStreamStore((s) => s.agentStatuses)
  const completedSteps = useStreamStore((s) => s.completedSteps)
  const activeStep     = useStreamStore((s) => s.activeStep)
  const clearEvents    = useStreamStore((s) => s.clearEvents)

  const statusColor = {
    connected:    '#34d399',
    connecting:   '#fbbf24',
    disconnected: '#f87171',
  }[status] ?? '#94a3b8'

  const eventsByType = events.reduce((acc, e) => {
    acc[e.event] = (acc[e.event] ?? 0) + 1
    return acc
  }, {})

  // Compute per-agent status for display
  function getAgentStatus(key) {
    if (agentStatuses[key]) return agentStatuses[key]
    if (completedSteps.includes(key)) return 'done'
    if (activeStep === key && isRunning) return 'running'
    return 'pending'
  }

  const doneCount  = AGENT_ORDER.filter(k => getAgentStatus(k) === 'done').length
  const errorCount = AGENT_ORDER.filter(k => getAgentStatus(k) === 'error').length

  return (
    <aside className="sidebar">
      {/* ── Connection ───────────────────────────────────────────────── */}
      <div className="sidebar-section">
        <span className="panel-title">System</span>
        <div className="stat-card">
          <span className="stat-label">WebSocket</span>
          <span className="stat-value" style={{ color: statusColor, fontSize: '.9rem', fontWeight: 700 }}>
            <span style={{
              display: 'inline-block', width: '7px', height: '7px',
              borderRadius: '50%', background: statusColor,
              marginRight: '.35rem', verticalAlign: 'middle',
            }} />
            {status.toUpperCase()}
          </span>
        </div>
        <div className="stat-card">
          <span className="stat-label">Events received</span>
          <span className="stat-value">{events.length}</span>
          <span className="stat-sub">
            {Object.entries(eventsByType)
              .filter(([t]) => t !== 'ping')
              .map(([t, n]) => `${t}: ${n}`)
              .join(' · ')}
          </span>
        </div>
      </div>

      {/* ── Live agent pipeline ─────────────────────────────────────── */}
      <div className="sidebar-section">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', marginBottom: '.5rem' }}>
          <span className="panel-title">Agent Pipeline</span>
          {isRunning && (
            <span style={{ fontSize: '.65rem', color: '#60a5fa', animation: 'pulse 1.5s infinite' }}>
              ● RUNNING
            </span>
          )}
          {!isRunning && doneCount > 0 && (
            <span style={{ fontSize: '.65rem', color: '#34d399' }}>
              {doneCount - errorCount}/{AGENT_ORDER.length} done{errorCount > 0 ? `, ${errorCount} err` : ''}
            </span>
          )}
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '.3rem' }}>
          {AGENT_ORDER.map((key) => (
            <AgentRow key={key} stepKey={key} status={getAgentStatus(key)} />
          ))}
        </div>
      </div>

      {/* ── Actions ─────────────────────────────────────────────────── */}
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
