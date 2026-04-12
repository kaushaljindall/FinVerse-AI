/**
 * pages/TransactionPage.jsx — Real-Time Transaction Manager
 *
 * - Manual add transaction form
 * - Transaction list with category badges
 * - Spike detection highlights
 */

import React, { useState, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { useAuthStore } from '../store/authStore'
import { useStreamStore } from '../store/streamStore'

const CATEGORIES = ['food', 'travel', 'shopping', 'entertainment', 'healthcare', 'utilities', 'subscriptions', 'electronics', 'luxury', 'stocks', 'crypto', 'misc']

const CAT_COLORS = {
  food: '#22d3ee', travel: '#a78bfa', shopping: '#6366f1',
  entertainment: '#e879f9', healthcare: '#34d399', utilities: '#8899bb',
  subscriptions: '#f97316', electronics: '#fbbf24', luxury: '#ec4899',
  stocks: '#10b981', crypto: '#f59e0b', misc: '#94a3b8',
}

function CategoryBadge({ cat }) {
  const color = CAT_COLORS[cat] || '#94a3b8'
  return (
    <span style={{
      padding: '0.15rem 0.5rem', borderRadius: '4px', fontSize: '0.65rem', fontWeight: 700,
      background: `${color}15`, color, border: `1px solid ${color}30`,
      textTransform: 'uppercase', letterSpacing: '0.05em',
    }}>{cat}</span>
  )
}

function AddTxForm({ onAdd, isAdding }) {
  const [form, setForm] = useState({ merchant: '', category: 'food', amount: '', description: '' })

  const handleSubmit = (e) => {
    e.preventDefault()
    if (!form.merchant || !form.amount) return
    onAdd({ ...form, amount: parseFloat(form.amount) })
    setForm({ merchant: '', category: 'food', amount: '', description: '' })
  }

  const set = (k, v) => setForm(f => ({ ...f, [k]: v }))

  return (
    <form onSubmit={handleSubmit} className="insight-card" style={{ marginBottom: '1.5rem' }}>
      <div style={{ fontSize: '0.65rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.1em', color: 'var(--color-text-muted)', marginBottom: '1rem' }}>
        + Log Transaction
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr 1fr auto', gap: '0.75rem', alignItems: 'end' }}>
        <div>
          <label className="onboard-label">Merchant / Store</label>
          <input
            type="text" value={form.merchant} onChange={e => set('merchant', e.target.value)}
            className="onboard-input" placeholder="e.g. Swiggy, Amazon..." required
          />
        </div>
        <div>
          <label className="onboard-label">Category</label>
          <select value={form.category} onChange={e => set('category', e.target.value)} className="onboard-input" style={{ cursor: 'pointer' }}>
            {CATEGORIES.map(c => <option key={c} value={c}>{c}</option>)}
          </select>
        </div>
        <div>
          <label className="onboard-label">Amount (₹)</label>
          <input
            type="number" value={form.amount} onChange={e => set('amount', e.target.value)}
            className="onboard-input" placeholder="e.g. 1200" required min="1"
          />
        </div>
        <button type="submit" disabled={isAdding} className="onboard-btn" style={{ whiteSpace: 'nowrap', marginTop: '0' }}>
          {isAdding ? '...' : 'Add →'}
        </button>
      </div>
    </form>
  )
}

export function TransactionPage() {
  const { user, token } = useAuthStore()
  const [transactions, setTransactions] = useState([])
  const [isLoading, setIsLoading] = useState(false)
  const [isAdding, setIsAdding] = useState(false)
  const [filter, setFilter] = useState('all')

  const loadTransactions = async () => {
    if (!user?.id) return
    setIsLoading(true)
    try {
      const res = await fetch(`http://127.0.0.1:8000/transactions/memory/${user.id}`)
      const data = await res.json()
      // Memory returns behavior but we need raw txs - we'll simulate from memory
      const txs = data.category_spending
        ? Object.entries(data.category_spending)
            .filter(([, v]) => v > 0)
            .flatMap(([cat, total]) => [{
              id: cat,
              merchant: `${cat} spending`,
              category: cat,
              amount: total,
              timestamp: new Date().toISOString(),
              type: 'purchase',
            }])
        : []
      setTransactions(txs)
    } catch (e) {
      console.error('Failed to load txs:', e)
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    loadTransactions()
  }, [user?.id])

  const handleAdd = async (txData) => {
    setIsAdding(true)
    try {
      const res = await fetch('http://127.0.0.1:8000/transactions/add', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_id: user.id,
          merchant: txData.merchant,
          category: txData.category,
          amount: txData.amount,
          description: txData.description,
          type: 'purchase',
          currency: 'INR',
        })
      })
      const data = await res.json()
      if (data.success) {
        const newTx = data.transaction
        setTransactions(prev => [newTx, ...prev])
      }
    } catch (e) {
      console.error('Add tx failed:', e)
    } finally {
      setIsAdding(false)
    }
  }

  // Detect spikes: amount > 2x median
  const amounts = transactions.map(t => t.amount).sort((a, b) => a - b)
  const median = amounts[Math.floor(amounts.length / 2)] || 0
  const isSpike = (tx) => tx.amount > median * 2.5 && tx.amount > 5000

  const filtered = filter === 'all' ? transactions : transactions.filter(t => t.category === filter)

  return (
    <div className="page-content" style={{ overflowY: 'auto', padding: '2rem' }}>
      <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} style={{ marginBottom: '2rem' }}>
        <h1 style={{ fontSize: '1.5rem', fontWeight: 800, color: 'var(--color-text-primary)', marginBottom: '0.25rem' }}>
          Transactions 📡
        </h1>
        <p style={{ color: '#8899bb', fontSize: '0.87rem' }}>Log and track your spending. AI detects patterns and spikes automatically.</p>
      </motion.div>

      {/* Add form */}
      <AddTxForm onAdd={handleAdd} isAdding={isAdding} />

      {/* Filter pills */}
      <div style={{ display: 'flex', gap: '0.4rem', flexWrap: 'wrap', marginBottom: '1.25rem' }}>
        {['all', ...CATEGORIES].map(cat => (
          <button
            key={cat}
            onClick={() => setFilter(cat)}
            style={{
              padding: '0.25rem 0.75rem', borderRadius: '999px', border: 'none',
              background: filter === cat ? 'var(--color-accent)' : 'rgba(255,255,255,0.05)',
              color: filter === cat ? 'white' : '#8899bb',
              fontSize: '0.72rem', fontWeight: 600, cursor: 'pointer',
              textTransform: 'capitalize',
            }}
          >{cat}</button>
        ))}
      </div>

      {/* Transaction list */}
      {isLoading ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
          {[1, 2, 3].map(i => <div key={i} className="shimmer" style={{ height: '60px', borderRadius: '10px' }} />)}
        </div>
      ) : filtered.length === 0 ? (
        <div style={{ textAlign: 'center', padding: '3rem', color: 'var(--color-text-muted)' }}>
          <div style={{ fontSize: '2.5rem', marginBottom: '0.75rem', opacity: 0.4 }}>📡</div>
          <div style={{ fontWeight: 600, color: '#8899bb' }}>No transactions yet</div>
          <div style={{ fontSize: '0.8rem', marginTop: '0.35rem' }}>Add one above to start tracking your spending.</div>
        </div>
      ) : (
        <AnimatePresence>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.6rem' }}>
            {filtered.map((tx, i) => (
              <motion.div
                key={tx.id || i}
                initial={{ opacity: 0, x: -16 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: i * 0.04 }}
                style={{
                  padding: '0.85rem 1.1rem',
                  borderRadius: '10px',
                  background: isSpike(tx) ? 'rgba(248,113,113,0.06)' : 'var(--color-surface-2)',
                  border: isSpike(tx) ? '1px solid rgba(248,113,113,0.25)' : '1px solid var(--color-border)',
                  display: 'flex', alignItems: 'center', gap: '1rem',
                }}
              >
                {/* Icon */}
                <div style={{
                  width: '36px', height: '36px', borderRadius: '8px', flexShrink: 0,
                  background: `${CAT_COLORS[tx.category] || '#94a3b8'}15`,
                  display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: '1rem',
                }}>
                  {{
                    food: '🍔', travel: '🚗', shopping: '🛍️', entertainment: '🎮',
                    healthcare: '💊', electronics: '📱', luxury: '💎', stocks: '📈',
                    crypto: '🪙', subscriptions: '📺', utilities: '⚡', misc: '📦',
                  }[tx.category] || '💳'}
                </div>

                {/* Details */}
                <div style={{ flex: 1 }}>
                  <div style={{ fontWeight: 600, fontSize: '0.88rem', color: 'var(--color-text-primary)' }}>
                    {tx.merchant}
                    {isSpike(tx) && (
                      <span style={{ marginLeft: '0.5rem', fontSize: '0.65rem', fontWeight: 700, color: '#f87171', background: 'rgba(248,113,113,0.12)', padding: '0.15rem 0.4rem', borderRadius: '4px' }}>
                        ⚡ SPIKE
                      </span>
                    )}
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginTop: '0.2rem' }}>
                    <CategoryBadge cat={tx.category} />
                    {tx.timestamp && (
                      <span style={{ fontSize: '0.65rem', color: 'var(--color-text-muted)' }}>
                        {new Date(tx.timestamp).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' })}
                      </span>
                    )}
                  </div>
                </div>

                {/* Amount */}
                <div style={{ fontWeight: 800, fontSize: '1rem', color: isSpike(tx) ? '#f87171' : 'var(--color-text-primary)' }}>
                  ₹{Number(tx.amount).toLocaleString('en-IN')}
                </div>
              </motion.div>
            ))}
          </div>
        </AnimatePresence>
      )}
    </div>
  )
}
