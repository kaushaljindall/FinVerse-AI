/**
 * components/QueryInput.jsx
 *
 * Query input form. Sends the query via the WebSocket hook.
 * Disabled while agent is running or not connected.
 */

import React, { useCallback, useRef, useState } from 'react'
import { useStreamStore } from '../store/streamStore'

const SUGGESTED_QUERIES = [
  'Analyse RELIANCE portfolio risk for Q1 2025',
  'What are the top bearish signals in NIFTY50 this week?',
  'Summarise TCS earnings and analyst sentiment',
]

export function QueryInput({ sendQuery }) {
  const [query, setQuery] = useState('')
  const status = useStreamStore((s) => s.status)
  const isRunning = useStreamStore((s) => s.isRunning)
  const textareaRef = useRef(null)

  const isConnected = status === 'connected'
  const canSend = isConnected && !isRunning && query.trim().length > 0

  const handleSubmit = useCallback((e) => {
    e.preventDefault()
    if (!canSend) return
    const sent = sendQuery(query.trim())
    if (sent) setQuery('')
  }, [canSend, query, sendQuery])

  const handleKeyDown = useCallback((e) => {
    if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) handleSubmit(e)
  }, [handleSubmit])

  const usesuggestion = (q) => {
    setQuery(q)
    textareaRef.current?.focus()
  }

  return (
    <form className="query-form" onSubmit={handleSubmit}>
      <div className="query-input-wrapper">
        <textarea
          ref={textareaRef}
          id="query-textarea"
          className="query-textarea"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder={
            isConnected
              ? 'Ask FinVerse AI anything about your portfolio… (Ctrl+Enter to send)'
              : 'Connecting to FinVerse AI…'
          }
          disabled={!isConnected || isRunning}
          rows={3}
          aria-label="Query input"
        />
      </div>

      {/* Suggested queries */}
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '.4rem' }}>
        {SUGGESTED_QUERIES.map((q) => (
          <button
            key={q}
            type="button"
            onClick={() => usesuggestion(q)}
            disabled={!isConnected || isRunning}
            style={{
              padding: '.3rem .65rem',
              fontSize: '.73rem',
              background: 'rgba(99,102,241,.08)',
              border: '1px solid rgba(99,102,241,.2)',
              borderRadius: '999px',
              color: 'var(--color-accent-2)',
              cursor: 'pointer',
              transition: 'all .15s ease',
            }}
          >
            {q.length > 35 ? q.slice(0, 35) + '…' : q}
          </button>
        ))}
      </div>

      <button
        id="send-query-btn"
        type="submit"
        className="send-btn"
        disabled={!canSend}
      >
        {isRunning ? 'Running…' : 'Analyse →'}
      </button>
    </form>
  )
}
