/**
 * components/StreamEvent.jsx
 *
 * Phase 2 — Renders a single streaming event with agent-specific step colours.
 */

import React, { useState } from 'react'
import { AGENT_META } from '../store/streamStore'

const EVENT_META = {
  thinking: { icon: '🧠', label: 'Thinking', cls: 'thinking' },
  action:   { icon: '⚡', label: 'Action',   cls: 'action'   },
  result:   { icon: '✅', label: 'Result',   cls: 'result'   },
  error:    { icon: '❌', label: 'Error',    cls: 'error'    },
  complete: { icon: '🎯', label: 'Complete', cls: 'complete' },
  ping:     { icon: '·',  label: 'Ping',     cls: 'ping'     },
}

function formatTs(ts) {
  if (!ts) return ''
  const d = new Date(ts * 1000)
  return d.toLocaleTimeString('en-IN', { hour12: false })
}

export function StreamEvent({ event }) {
  const [expanded, setExpanded] = useState(false)
  const meta    = EVENT_META[event.event] ?? { icon: '·', label: event.event, cls: '' }
  const agentM  = event.step ? (AGENT_META[event.step] ?? null) : null
  const hasData = event.data != null && event.event !== 'complete'  // hide raw complete data

  return (
    <div className={`stream-event ${meta.cls}`}>
      <span className="event-icon" aria-hidden="true">{meta.icon}</span>

      <div style={{ display: 'flex', alignItems: 'center', gap: '.4rem', flexWrap: 'wrap' }}>
        <span className="event-type-label">{meta.label}</span>

        {event.step && (
          <span
            className="event-step-badge"
            style={agentM ? {
              background: `${agentM.color}18`,
              border: `1px solid ${agentM.color}44`,
              color: agentM.color,
            } : {}}
          >
            {agentM ? `${agentM.icon} ${agentM.label}` : event.step}
          </span>
        )}

        <span className="event-timestamp">{formatTs(event.timestamp)}</span>

        {hasData && (
          <button
            onClick={() => setExpanded(p => !p)}
            style={{
              marginLeft: 'auto', fontSize: '.62rem', background: 'transparent',
              border: '1px solid rgba(255,255,255,.1)', borderRadius: '4px',
              color: 'var(--color-text-muted)', padding: '.1rem .35rem',
              cursor: 'pointer',
            }}
          >
            {expanded ? 'hide data' : 'show data'}
          </button>
        )}
      </div>

      <p className="event-message">{event.message}</p>

      {hasData && expanded && (
        <pre className="event-data">
          {JSON.stringify(event.data, null, 2)}
        </pre>
      )}
    </div>
  )
}
