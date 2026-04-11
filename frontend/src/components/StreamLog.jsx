/**
 * components/StreamLog.jsx
 *
 * Phase 2 — Scrollable agent execution log with multi-agent result panel.
 *
 * - Renders all streaming events in order
 * - Shows StructuredResult from Zustand store (populated by addEvent)
 * - Auto-scrolls to bottom on new events
 * - Hides ping events to keep log clean
 */

import React, { useEffect, useRef } from 'react'
import { useStreamStore } from '../store/streamStore'
import { StreamEvent } from './StreamEvent'
import { StructuredResult } from './StructuredResult'

export function StreamLog() {
  const events         = useStreamStore((s) => s.events)
  const isRunning      = useStreamStore((s) => s.isRunning)
  const structuredResult = useStreamStore((s) => s.structuredResult)
  const bottomRef      = useRef(null)

  // Auto-scroll to bottom on new events
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [events.length])

  // Filter out ping events from the visible log
  const visibleEvents = events.filter((e) => e.event !== 'ping')

  if (visibleEvents.length === 0 && !isRunning) {
    return (
      <div className="stream-log">
        <div className="stream-empty">
          <span className="stream-empty-icon">🔮</span>
          <p>Submit a query to watch FinVerse AI coordinate multiple agents in real-time.</p>
          <p style={{ fontSize: '.78rem', opacity: .6, marginTop: '.3rem' }}>
            Search Intelligence · Budget Analysis · Fraud Detection · AI Explanation
          </p>
        </div>
      </div>
    )
  }

  return (
    <div className="stream-log">
      {visibleEvents.map((evt) => (
        <StreamEvent key={evt._id} event={evt} />
      ))}

      {/* Structured result panel — rendered from store, appears after COMPLETE */}
      {structuredResult && !isRunning && (
        <StructuredResult data={structuredResult} />
      )}

      {/* Thinking indicator while agents are running */}
      {isRunning && (
        <div className="thinking-indicator" role="status" aria-live="polite">
          <div className="thinking-dots">
            <span /><span /><span />
          </div>
          Agents are running…
        </div>
      )}

      <div ref={bottomRef} />
    </div>
  )
}
