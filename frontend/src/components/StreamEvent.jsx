/**
 * components/StreamEvent.jsx
 *
 * Renders a single streaming event with type-specific styling.
 * Receives a plain event object (from the store) and is fully stateless.
 */

import React from 'react'

const EVENT_META = {
  thinking: { icon: '🧠', label: 'Thinking' },
  action:   { icon: '⚡', label: 'Action'   },
  result:   { icon: '✅', label: 'Result'   },
  error:    { icon: '❌', label: 'Error'    },
  complete: { icon: '🎯', label: 'Complete' },
  ping:     { icon: '·',  label: 'Ping'    },
}

function formatTs(ts) {
  if (!ts) return ''
  const d = new Date(ts * 1000)
  return d.toLocaleTimeString('en-IN', { hour12: false })
}

export function StreamEvent({ event }) {
  const meta = EVENT_META[event.event] ?? { icon: '·', label: event.event }
  const hasData = event.data != null

  return (
    <div className={`stream-event ${event.event}`}>
      <span className="event-icon" aria-hidden="true">{meta.icon}</span>

      <div style={{ display: 'flex', alignItems: 'center', gap: '.4rem', flexWrap: 'wrap' }}>
        <span className="event-type-label">{meta.label}</span>
        {event.step && (
          <span className="event-step-badge">{event.step}</span>
        )}
        <span className="event-timestamp">{formatTs(event.timestamp)}</span>
      </div>

      <p className="event-message">{event.message}</p>

      {hasData && (
        <pre className="event-data">
          {JSON.stringify(event.data, null, 2)}
        </pre>
      )}
    </div>
  )
}
