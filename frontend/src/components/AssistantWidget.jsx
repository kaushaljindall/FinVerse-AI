/**
 * pages/AssistantPage.jsx — Smart Buying Assistant
 *
 * User types: "I want to buy iPhone 15"
 * System runs agents → YES / NO / MAYBE decision + price comparison + wishlist CTA
 */

import React, { useState, useRef, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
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

export function AssistantWidget({ sendQuery }) {
  const { token } = useAuthStore()
  const structuredResult = useStreamStore(s => s.structuredResult)
  const isRunning = useStreamStore(s => s.isRunning)
  const resetRun = useStreamStore(s => s.resetRun)
  const events = useStreamStore(s => s.events)

  const [query, setQuery] = useState('')
  const [lastQuery, setLastQuery] = useState('')
  const textareaRef = useRef(null)

  const [isOpen, setIsOpen] = useState(false)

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
    if (!isOpen) setIsOpen(true)
  }

  return (
    <div style={{ position: 'fixed', bottom: '2rem', right: '2rem', zIndex: 9999 }}>
      {/* ── Chat Window ── */}
      <AnimatePresence>
        {isOpen && (
          <motion.div
            initial={{ opacity: 0, scale: 0.9, y: 20 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.9, y: 20 }}
            transition={{ type: 'spring', damping: 25, stiffness: 200 }}
            style={{
              position: 'absolute',
              bottom: '5rem',
              right: 0,
              width: '440px',
              height: '700px',
              maxHeight: '85vh',
              background: 'var(--color-bg)',
              borderRadius: '24px',
              boxShadow: '0 15px 50px rgba(0,0,0,0.1), 0 0 0 1px var(--color-border)',
              display: 'flex',
              flexDirection: 'column',
              overflow: 'hidden'
            }}
          >
            {/* Header */}
            <div style={{ padding: '0.9rem 1.25rem', background: 'var(--color-surface)', borderBottom: '1px solid var(--color-border)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <span style={{ fontSize: '1.25rem' }}>🤖</span>
                <span style={{ fontWeight: 800, color: 'var(--color-text-primary)' }}>FinVerse AI Assistant</span>
              </div>
              <div style={{ display: 'flex', gap: '0.75rem' }}>
                {events.length > 0 && (
                  <button onClick={resetRun} style={{ background: 'transparent', border: 'none', color: 'var(--color-text-muted)', cursor: 'pointer', fontSize: '0.75rem', fontWeight: 600 }}>CLEAR</button>
                )}
                <button onClick={() => setIsOpen(false)} style={{ background: 'transparent', border: 'none', color: 'var(--color-text-muted)', cursor: 'pointer', fontSize: '1.25rem' }}>✕</button>
              </div>
            </div>

            {/* Scrollable Response Area */}
            <div style={{ flex: 1, overflowY: 'auto', padding: '1rem', display: 'flex', flexDirection: 'column', gap: '1rem', background: 'var(--color-bg)' }}>
              
              {/* Agent Streams */}
              {isRunning && (
                <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} style={{ padding: '1rem', background: 'var(--color-surface)', borderRadius: '12px', border: '1px solid var(--color-border)' }}>
                  <AgentPipeline />
                  <div style={{ marginTop: '1rem', height: '120px' }}>
                    <StreamLog />
                  </div>
                </motion.div>
              )}

              {/* Main Result */}
              <AnimatePresence mode="wait">
                {!isRunning && structuredResult ? (
                  <motion.div key="result" initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
                    <DecisionBanner data={structuredResult} />
                    {lastQuery && <AddToWishlistBtn data={structuredResult} query={lastQuery} />}
                    <div style={{ marginTop: '1rem' }}>
                      <StructuredResult data={structuredResult} />
                    </div>
                  </motion.div>
                ) : !isRunning && !structuredResult ? (
                  <motion.div key="empty" style={{ margin: 'auto', textAlign: 'center', color: 'var(--color-text-muted)', paddingTop: '3rem' }}>
                    <div style={{ fontSize: '3rem', marginBottom: '1rem', opacity: 0.4 }}>👋</div>
                    <div style={{ fontSize: '1.1rem', fontWeight: 700, color: 'var(--color-text-primary)' }}>How can I help?</div>
                    <div style={{ fontSize: '0.82rem', marginTop: '0.5rem', lineHeight: 1.5 }}>
                      Ask me about a purchase. I will run background checks on your budget, search deals, and analyze fraud risks.
                    </div>
                  </motion.div>
                ) : null}
              </AnimatePresence>
            </div>

            {/* Input Area */}
            <div style={{ padding: '1.25rem', borderTop: '1px solid var(--color-border)', background: 'var(--color-surface)', position: 'relative' }}>
              {isRunning && <div className="running-strip" style={{ position: 'absolute', top: 0, left: 0, right: 0 }} />}
              
              {/* Suggestions */}
              {!isRunning && !structuredResult && (
                <div style={{ display: 'flex', gap: '0.5rem', overflowX: 'auto', paddingBottom: '0.75rem', marginBottom: '0.25rem' }} className="hide-scrollbar">
                  {SUGGESTIONS.map(s => (
                    <button key={s} onClick={() => handleSuggestion(s)} style={{
                      whiteSpace: 'nowrap', padding: '0.35rem 0.75rem', borderRadius: '999px',
                      background: 'rgba(22,163,74,0.08)', border: '1px solid rgba(22,163,74,0.15)',
                      color: 'var(--color-accent)', fontSize: '0.75rem', fontWeight: 600, cursor: 'pointer'
                    }}>{s}</button>
                  ))}
                </div>
              )}

              <div style={{ position: 'relative' }}>
                <textarea
                  ref={textareaRef}
                  value={query}
                  onChange={e => setQuery(e.target.value)}
                  onKeyDown={handleKeyDown}
                  placeholder='Ask: "Should I buy an iPhone 15?"'
                  rows={1}
                  disabled={isRunning}
                  style={{
                    width: '100%', padding: '0.85rem 3.5rem 0.85rem 1rem', borderRadius: '999px',
                    border: '1px solid var(--color-border)', background: 'var(--color-bg)',
                    color: 'var(--color-text-primary)', fontSize: '0.88rem', fontFamily: 'inherit',
                    resize: 'none', outline: 'none', lineHeight: '1.5'
                  }}
                />
                <button
                  onClick={handleSend}
                  disabled={isRunning || !query.trim()}
                  style={{
                    position: 'absolute', right: '0.35rem', top: '50%', transform: 'translateY(-50%)',
                    width: '36px', height: '36px', borderRadius: '50%',
                    background: isRunning || !query.trim() ? '#e2e8f0' : 'var(--color-accent)',
                    color: 'white', border: 'none', cursor: isRunning || !query.trim() ? 'not-allowed' : 'pointer',
                    display: 'flex', alignItems: 'center', justifyContent: 'center', transition: 'background 0.2s'
                  }}
                >
                  {isRunning ? '⏳' : '↑'}
                </button>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* ── Floating Action Button ── */}
      <motion.button
        whileHover={{ scale: 1.05 }}
        whileTap={{ scale: 0.95 }}
        onClick={() => setIsOpen(!isOpen)}
        style={{
          width: '68px', height: '68px', borderRadius: '50%',
          background: 'linear-gradient(135deg, var(--color-accent), var(--color-accent-2))',
          color: 'white', border: 'none', cursor: 'pointer',
          boxShadow: '0 8px 24px var(--color-accent-glow)',
          fontSize: '2rem', display: 'flex', alignItems: 'center', justifyContent: 'center',
          position: 'relative', zIndex: 10
        }}
      >
        {isOpen ? <span style={{ fontSize: '1.5rem' }}>✕</span> : '🤖'}
      </motion.button>
    </div>
  )
}
