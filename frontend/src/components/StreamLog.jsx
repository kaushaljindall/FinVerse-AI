/**
 * components/StreamLog.jsx  —  Phase 5
 *
 * Live scrolling log of all agent events.
 * - Auto-scrolls to bottom on new events
 * - Most-recent 8 events are "fresh"; older ones fade
 * - Pings are filtered out
 * - Shows "thinking" indicator while running
 */

import React, { useEffect, useRef } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import { useStreamStore } from '../store/streamStore'
import { StreamEvent } from './StreamEvent'

const FRESH_COUNT = 8

export function StreamLog() {
  const events         = useStreamStore((s) => s.events)
  const isRunning      = useStreamStore((s) => s.isRunning)
  const activeStep     = useStreamStore((s) => s.activeStep)
  const bottomRef      = useRef(null)

  // Auto-scroll
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [events.length])

  const visibleEvents = events.filter((e) => e.event !== 'ping')

  if (visibleEvents.length === 0 && !isRunning) {
    return (
      <div className="stream-log">
        <div className="stream-empty">
          <div className="stream-empty-icon">🔮</div>
          <h3>Ready to Analyse</h3>
          <p>
            Submit a financial query to watch FinVerse AI coordinate 6 specialist
            agents in real time — search, budget, fraud, compliance, behavior, and explanation.
          </p>
        </div>
      </div>
    )
  }

  const total = visibleEvents.length

  return (
    <div className="stream-log" role="log" aria-live="polite" aria-label="Agent execution log">
      
      {/* ── Search & Browser Panel ─────────────────────────────────────────── */}
      <AnimatePresence>
        {activeStep === 'searching' && (
          <motion.div
            initial={{ opacity: 0, height: 0, y: -10 }}
            animate={{ opacity: 1, height: 'auto', y: 0 }}
            exit={{ opacity: 0, height: 0, y: -10 }}
            style={{ 
              marginBottom: '0.75rem', padding: '0.85rem', 
              background: 'rgba(96,165,250,0.06)', border: '1px solid rgba(96,165,250,0.2)',
              borderRadius: '8px', overflow: 'hidden'
            }}
          >
            <div style={{ fontSize: '0.65rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.1em', color: '#60a5fa', marginBottom: '0.4rem' }}>
              🔎 SEARCH & BROWSER ENGINE
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem', fontSize: '0.8rem', color: 'var(--color-text-primary)' }}>
              <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.1 }}>
                <span style={{ opacity: 0.7, marginRight: '0.4rem' }}>🌐</span> Opening browser session...
              </motion.div>
              <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.8 }}>
                <span style={{ opacity: 0.7, marginRight: '0.4rem' }}>📄</span> Extracting search results...
              </motion.div>
              <div className="thinking-dots" style={{ marginTop: '0.2rem' }}>
                <span style={{ background: '#60a5fa' }} /><span style={{ background: '#60a5fa' }} /><span style={{ background: '#60a5fa' }} />
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      <AnimatePresence initial={false}>
        {visibleEvents.map((evt, idx) => (
          <StreamEvent
            key={evt._id}
            event={evt}
            isStale={total - idx > FRESH_COUNT}
          />
        ))}
      </AnimatePresence>

      {/* Thinking indicator */}
      {isRunning && (
        <motion.div
          className="thinking-indicator"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
        >
          <div className="thinking-dots">
            <span /><span /><span />
          </div>
          Agents processing…
        </motion.div>
      )}

      <div ref={bottomRef} />
    </div>
  )
}
