/**
 * components/StreamLog.jsx
 *
 * Scrollable, auto-scroll-to-bottom event log.
 * Observes the events array from the Zustand store.
 */

import React, { useEffect, useRef } from 'react'
import { useStreamStore } from '../store/streamStore'
import { StreamEvent } from './StreamEvent'

export function StreamLog() {
  const events = useStreamStore((s) => s.events)
  const isRunning = useStreamStore((s) => s.isRunning)
  const bottomRef = useRef(null)

  // Auto-scroll to bottom on new events
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [events.length])

  if (events.length === 0) {
    return (
      <div className="stream-log">
        <div className="stream-empty">
          <span className="stream-empty-icon">🔮</span>
          <p>Submit a query to watch FinVerse AI think in real-time.</p>
        </div>
      </div>
    )
  }

  return (
    <div className="stream-log">
      {events.map((evt) => (
        <StreamEvent key={evt._id} event={evt} />
      ))}

      {isRunning && (
        <div className="thinking-indicator" role="status" aria-live="polite">
          <div className="thinking-dots">
            <span /><span /><span />
          </div>
          Agent is reasoning…
        </div>
      )}

      <div ref={bottomRef} />
    </div>
  )
}
