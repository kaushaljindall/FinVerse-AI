/**
 * pages/AssistantPage.jsx — Smart Buying Assistant
 *
 * User types: "I want to buy iPhone 15"
 * System runs agents → YES / NO / MAYBE decision + price comparison + wishlist CTA
 */

import React, { useState, useRef, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { useWebSocket } from '../hooks/useWebSocket'
import { useStreamStore } from '../store/streamStore'
import { useAuthStore } from '../store/authStore'
import { useWishlistStore } from '../store/wishlistStore'
import { AgentPipeline } from '../components/AgentPipeline'
import { StreamLog } from '../components/StreamLog'
import { StructuredResult } from '../components/StructuredResult'

const SUGGESTIONS = [
  'Should I buy iPhone 15 Pro?',
  'Can I afford a MacBook Air M3?',
  'Is it good time to buy a PS5?',
  'Should I get a Samsung S24?',
  'Can I buy Nike Air Max shoes?',
]

function DecisionBanner({ data }) {
  if (!data) return null

  const { budget } = data
  const rec = budget?.recommendation
  if (!rec) return null

  const map = {
    SAFE: { label: '✅ YES — You can buy this', color: '#34d399', bg: 'rgba(52,211,153,0.08)', borderColor: 'rgba(52,211,153,0.3)' },
    CAUTION: { label: '⚠️ MAYBE — Proceed with caution', color: '#fbbf24', bg: 'rgba(251,191,36,0.08)', borderColor: 'rgba(251,191,36,0.3)' },
    'NOT RECOMMENDED': { label: '❌ NO — Not yet', color: '#f87171', bg: 'rgba(248,113,113,0.08)', borderColor: 'rgba(248,113,113,0.3)' },
  }
  const style = map[rec]
  if (!style) return null

  const reason = budget?.recommendation_reason || ''
  const waitDays = data.wait_days

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.95, y: -10 }}
      animate={{ opacity: 1, scale: 1, y: 0 }}
      style={{
        padding: '1.25rem 1.5rem',
        borderRadius: '14px',
        background: style.bg,
        border: `1px solid ${style.borderColor}`,
        marginBottom: '1.25rem',
      }}
    >
      <div style={{ fontSize: '1.1rem', fontWeight: 800, color: style.color, marginBottom: '0.4rem' }}>
        {style.label}
      </div>
      {reason && <div style={{ fontSize: '0.85rem', color: '#c0d0ef', lineHeight: 1.6 }}>{reason}</div>}
      {waitDays && rec === 'NOT RECOMMENDED' && (
        <div style={{ marginTop: '0.5rem', fontSize: '0.8rem', color: '#fbbf24' }}>
          ⏳ Suggested wait: {waitDays} days
        </div>
      )}
    </motion.div>
  )
}

function AddToWishlistBtn({ data, query }) {
  const { token } = useAuthStore()
  const { addItem } = useWishlistStore()
  const [added, setAdded] = useState(false)

  const { budget } = data || {}
  const rec = budget?.recommendation
  if (!rec || rec === 'SAFE') return null

  const price = budget?.purchase_amount || 0

  const handleAdd = async () => {
    const item = await addItem(token, {
      item_name: query || 'Purchase',
      expected_price: price,
      reason: budget?.recommendation_reason || '',
      query,
    })
    if (item) setAdded(true)
  }

  if (added) {
    return (
      <div style={{ padding: '0.75rem 1rem', background: 'rgba(52,211,153,0.08)', border: '1px solid rgba(52,211,153,0.2)', borderRadius: '10px', color: '#34d399', fontSize: '0.85rem', fontWeight: 600 }}>
        ⭐ Added to Future Buys! You can track it in the Wishlist tab.
      </div>
    )
  }

  return (
    <motion.button
      onClick={handleAdd}
      whileHover={{ scale: 1.02 }}
      whileTap={{ scale: 0.98 }}
      style={{
        width: '100%',
        padding: '0.85rem',
        borderRadius: '10px',
        border: '1px solid rgba(251,191,36,0.3)',
        background: 'rgba(251,191,36,0.07)',
        color: '#fbbf24',
        fontSize: '0.88rem',
        fontWeight: 700,
        cursor: 'pointer',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        gap: '0.5rem',
      }}
    >
      ⭐ Save to Future Buys
    </motion.button>
  )
}

export function AssistantPage() {
  const { sendQuery } = useWebSocket()
  const { token } = useAuthStore()
  const structuredResult = useStreamStore(s => s.structuredResult)
  const isRunning = useStreamStore(s => s.isRunning)
  const resetRun = useStreamStore(s => s.resetRun)
  const events = useStreamStore(s => s.events)

  const [query, setQuery] = useState('')
  const [lastQuery, setLastQuery] = useState('')
  const textareaRef = useRef(null)

  const handleSend = () => {
    if (!query.trim() || isRunning) return
    setLastQuery(query.trim())
    sendQuery(query.trim())
    setQuery('')
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  const handleSuggestion = (s) => {
    setQuery(s)
    textareaRef.current?.focus()
  }

  return (
    <div className="page-content" style={{ display: 'grid', gridTemplateColumns: '1fr 400px', overflow: 'hidden' }}>

      {/* ── LEFT: Input + Stream ── */}
      <div style={{ display: 'flex', flexDirection: 'column', overflow: 'hidden', borderRight: '1px solid var(--color-border)' }}>
        {/* Running indicator */}
        {isRunning && <div className="running-strip" />}

        {/* Query area */}
        <div style={{ padding: '1.5rem', borderBottom: '1px solid var(--color-border)', background: 'var(--color-glass)', backdropFilter: 'blur(12px)' }}>
          <h2 style={{ fontSize: '0.95rem', fontWeight: 800, color: 'white', marginBottom: '1rem' }}>
            🤖 Smart Buying Assistant
          </h2>
          <div style={{ position: 'relative' }}>
            <textarea
              ref={textareaRef}
              value={query}
              onChange={e => setQuery(e.target.value)}
              onKeyDown={handleKeyDown}
              className="query-textarea"
              placeholder='Ask: "Should I buy iPhone 15?" or "Can I afford a PS5?"'
              rows={2}
              disabled={isRunning}
              style={{ width: '100%', paddingRight: '7rem' }}
            />
            <button
              onClick={handleSend}
              disabled={isRunning || !query.trim()}
              className="send-btn"
              style={{ position: 'absolute', right: '0.5rem', bottom: '0.5rem', height: '40px', fontSize: '0.82rem', padding: '0 1rem' }}
            >
              {isRunning ? '⏳' : '→ Analyze'}
            </button>
          </div>
          <div className="query-hints" style={{ marginTop: '0.65rem' }}>
            {SUGGESTIONS.map(s => (
              <button key={s} className="hint-chip" onClick={() => handleSuggestion(s)}>{s}</button>
            ))}
          </div>
        </div>

        {/* Stream log */}
        <div style={{ flex: 1, overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
          <div style={{ padding: '0.75rem 1rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexShrink: 0 }}>
            <span className="panel-label">Live Agent Stream</span>
            {events.length > 0 && (
              <button className="clear-btn" onClick={resetRun}>Clear</button>
            )}
          </div>
          <div style={{ flex: 1, overflow: 'hidden', display: 'grid', gridTemplateColumns: '200px 1fr' }}>
            <AgentPipeline />
            <StreamLog />
          </div>
        </div>
      </div>

      {/* ── RIGHT: Decision Panel ── */}
      <div style={{ display: 'flex', flexDirection: 'column', overflow: 'hidden', background: 'var(--color-surface)' }}>
        <div style={{ padding: '1rem', borderBottom: '1px solid var(--color-border)', flexShrink: 0 }}>
          <div className="panel-label">Decision & Analysis</div>
        </div>
        <div style={{ flex: 1, overflowY: 'auto', padding: '1rem', display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          <AnimatePresence mode="wait">
            {isRunning && !structuredResult ? (
              <motion.div key="loading" initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
                <div className="shimmer" style={{ height: '80px', width: '100%', borderRadius: '12px' }} />
                <div className="shimmer" style={{ height: '140px', width: '100%', borderRadius: '12px', marginTop: '1rem' }} />
              </motion.div>
            ) : structuredResult ? (
              <motion.div key="result" initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
                <DecisionBanner data={structuredResult} />
                {lastQuery && <AddToWishlistBtn data={structuredResult} query={lastQuery} />}
                <div style={{ marginTop: '1rem' }}>
                  <StructuredResult data={structuredResult} />
                </div>
              </motion.div>
            ) : (
              <motion.div key="empty" style={{ textAlign: 'center', color: 'var(--color-text-muted)', paddingTop: '3rem' }}>
                <div style={{ fontSize: '3rem', marginBottom: '1rem', opacity: 0.4 }}>🤖</div>
                <div style={{ fontSize: '0.9rem', fontWeight: 600, color: '#8899bb' }}>Ask me anything</div>
                <div style={{ fontSize: '0.78rem', marginTop: '0.4rem' }}>I'll run 4 AI agents to check budget, fraud risk, and find the best deal.</div>
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      </div>
    </div>
  )
}
