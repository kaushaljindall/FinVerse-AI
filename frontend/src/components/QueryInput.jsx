/**
 * components/QueryInput.jsx  —  Phase 5
 *
 * Multi-line query textarea with:
 *  - Hint chips for quick queries
 *  - Keyboard shortcut (Ctrl+Enter / Cmd+Enter)
 *  - Loading state with animated cancel
 */

import React, { useState, useRef, useCallback } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { useStreamStore } from '../store/streamStore'

const HINT_QUERIES = [
  'Should I buy an iPhone 16 Pro?',
  'Analyse RELIANCE stock for investment',
  'Is spending ₹15,000 on travel safe?',
  'Compare Budget headphones under ₹3000',
]

export function QueryInput({ sendQuery }) {
  const [query, setQuery] = useState('')
  const isRunning = useStreamStore((s) => s.isRunning)
  const textareaRef = useRef(null)

  const canSend = !isRunning && query.trim().length > 3

  const handleSubmit = useCallback(
    (e) => {
      e?.preventDefault()
      if (!canSend) return
      sendQuery(query.trim())
    },
    [canSend, query, sendQuery]
  )

  const handleKeyDown = useCallback(
    (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
        e.preventDefault()
        handleSubmit()
      }
    },
    [handleSubmit]
  )

  const applyHint = (hint) => {
    setQuery(hint)
    textareaRef.current?.focus()
  }

  return (
    <div className="query-form">
      <div className="query-input-row">
        <textarea
          ref={textareaRef}
          id="query-input"
          className="query-textarea"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask anything financial… e.g. 'Should I buy an iPhone 15 Pro?'"
          disabled={isRunning}
          rows={2}
          aria-label="Financial query"
        />
        <motion.button
          id="send-query-btn"
          className="send-btn"
          onClick={handleSubmit}
          disabled={!canSend}
          whileTap={{ scale: 0.96 }}
          title="Ctrl+Enter to submit"
        >
          {isRunning ? (
            <>
              <span style={{ fontSize: '0.75rem' }}>⏳</span>
              Running…
            </>
          ) : (
            <>
              <span style={{ fontSize: '0.85rem' }}>⚡</span>
              Analyse
            </>
          )}
        </motion.button>
      </div>

      {/* Hint chips */}
      <AnimatePresence>
        {!isRunning && (
          <motion.div
            className="query-hints"
            initial={{ opacity: 0, y: -4 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -4 }}
            transition={{ duration: 0.2 }}
          >
            {HINT_QUERIES.map((hint) => (
              <button
                key={hint}
                className="hint-chip"
                onClick={() => applyHint(hint)}
                tabIndex={-1}
              >
                {hint}
              </button>
            ))}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}
