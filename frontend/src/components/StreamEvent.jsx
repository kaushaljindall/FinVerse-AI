/**
 * components/StreamEvent.jsx  —  Phase 5
 *
 * Individual streaming event card with Framer Motion entry animation.
 * Stale events (older than the last 8) fade to 45% opacity.
 */

import React from 'react'
import { motion } from 'framer-motion'
import { AGENT_META } from '../store/streamStore'

import { TypingEffect } from './TypingEffect'

const EVENT_ICONS = {
  thinking: '🧠',
  action:   '⚡',
  result:   '✅',
  error:    '❌',
  complete: '🎯',
  ping:     '·',
}

function formatTime(ts) {
  if (!ts) return ''
  const d = new Date(ts)
  return d.toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false })
}

export function StreamEvent({ event, isStale }) {
  const { event: type, message, step, timestamp } = event
  const meta = step ? AGENT_META[step] : null
  const icon = EVENT_ICONS[type] ?? '•'

  if (type === 'ping') return null

  return (
    <motion.div
      className={`stream-event ${type} ${isStale ? 'stale' : ''}`}
      initial={{ opacity: 0, y: 6, scale: 0.98 }}
      animate={{ opacity: isStale ? 0.45 : 1, y: 0, scale: 1 }}
      transition={{ duration: 0.22, ease: 'easeOut' }}
      layout
    >
      <span className="event-icon">{meta?.icon ?? icon}</span>

      <div className="event-header">
        <span
          className="event-type-label"
          style={{ color: getEventColor(type) }}
        >
          {type}
        </span>
        {step && (
          <span className="event-step-badge" style={{ color: meta?.color }}>
            {step}
          </span>
        )}
        <span className="event-timestamp">{formatTime(timestamp)}</span>
      </div>

      <div className="event-message">
        {/* Only type out fresh streaming events, otherwise display immediately */}
        {isStale ? message : <TypingEffect text={message} speed={8} />}
      </div>
    </motion.div>
  )
}

function getEventColor(type) {
  const map = {
    thinking: 'var(--color-thinking)',
    action:   'var(--color-action)',
    result:   'var(--color-result)',
    error:    'var(--color-error)',
    complete: 'var(--color-complete)',
  }
  return map[type] ?? 'var(--color-text-muted)'
}
