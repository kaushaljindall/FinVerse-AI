/**
 * pages/WishlistPage.jsx — Future Purchases
 *
 * Shows deferred purchases with countdown, budget, status management.
 */

import React, { useEffect, useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { useAuthStore } from '../store/authStore'
import { useWishlistStore } from '../store/wishlistStore'

const STATUS_MAP = {
  pending:   { label: 'Pending',       color: '#8899bb', bg: 'rgba(148,163,184,0.1)'  },
  ready:     { label: '✅ Ready to Buy', color: '#34d399', bg: 'rgba(52,211,153,0.1)' },
  purchased: { label: '🎉 Purchased',   color: '#a78bfa', bg: 'rgba(167,139,250,0.1)' },
}

function CountdownTag({ targetDate }) {
  if (!targetDate) return null
  const target = new Date(targetDate)
  const now = new Date()
  const diffDays = Math.ceil((target - now) / (1000 * 60 * 60 * 24))

  if (diffDays < 0) return <span style={{ color: '#34d399', fontSize: '0.72rem', fontWeight: 700 }}>⭐ Buy now!</span>
  if (diffDays === 0) return <span style={{ color: '#fbbf24', fontSize: '0.72rem', fontWeight: 700 }}>⏰ Today!</span>
  return <span style={{ color: '#8899bb', fontSize: '0.72rem' }}>⏳ {diffDays}d remaining</span>
}

function WishlistItem({ item, onDelete, onStatusChange }) {
  const [menuOpen, setMenuOpen] = useState(false)
  const sm = STATUS_MAP[item.status] || STATUS_MAP.pending

  return (
    <motion.div
      layout
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, x: -16 }}
      style={{
        padding: '1.1rem 1.25rem',
        borderRadius: '14px',
        background: 'var(--color-surface-2)',
        border: '1px solid var(--color-border)',
        display: 'flex',
        alignItems: 'flex-start',
        gap: '1rem',
      }}
    >
      {/* Icon */}
      <div style={{ fontSize: '1.5rem', width: '44px', height: '44px', borderRadius: '10px', background: 'rgba(22,163,74,0.1)', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0 }}>
        ⭐
      </div>

      {/* Content */}
      <div style={{ flex: 1, minWidth: 0 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', flexWrap: 'wrap' }}>
          <div style={{ fontWeight: 700, fontSize: '0.95rem', color: 'var(--color-text-primary)' }}>{item.item_name}</div>
          <span style={{ padding: '0.12rem 0.5rem', borderRadius: '999px', fontSize: '0.63rem', fontWeight: 700, background: sm.bg, color: sm.color }}>
            {sm.label}
          </span>
        </div>

        {item.reason && (
          <div style={{ fontSize: '0.78rem', color: '#8899bb', marginTop: '0.2rem', lineHeight: 1.5 }}>
            {item.reason}
          </div>
        )}

        <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', marginTop: '0.5rem', flexWrap: 'wrap' }}>
          <span style={{ fontSize: '1rem', fontWeight: 800, color: 'var(--color-accent-2)' }}>
            ₹{Number(item.expected_price || 0).toLocaleString('en-IN')}
          </span>
          {item.platform && (
            <span style={{ fontSize: '0.72rem', color: '#8899bb' }}>via {item.platform}</span>
          )}
          <CountdownTag targetDate={item.target_date} />
          <span style={{ fontSize: '0.65rem', color: 'var(--color-text-muted)', marginLeft: 'auto' }}>
            Added {new Date(item.created_at).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' })}
          </span>
        </div>
      </div>

      {/* Actions */}
      <div style={{ display: 'flex', gap: '0.4rem', flexShrink: 0 }}>
        {item.status !== 'purchased' && (
          <button
            onClick={() => onStatusChange(item.id, item.status === 'pending' ? 'ready' : 'purchased')}
            title="Mark next status"
            style={{
              padding: '0.35rem 0.65rem', borderRadius: '6px', border: '1px solid rgba(52,211,153,0.25)',
              background: 'rgba(52,211,153,0.07)', color: '#34d399', fontSize: '0.75rem',
              cursor: 'pointer', fontWeight: 600, whiteSpace: 'nowrap',
            }}
          >
            {item.status === 'pending' ? '✓ Ready' : '🎉 Bought'}
          </button>
        )}
        <button
          onClick={() => onDelete(item.id)}
          title="Remove"
          style={{
            padding: '0.35rem 0.6rem', borderRadius: '6px', border: '1px solid rgba(248,113,113,0.2)',
            background: 'rgba(248,113,113,0.06)', color: '#f87171', fontSize: '0.75rem',
            cursor: 'pointer',
          }}
        >✕</button>
      </div>
    </motion.div>
  )
}

export function WishlistPage() {
  const { token } = useAuthStore()
  const { items, isLoading, fetchWishlist, deleteItem, updateItem } = useWishlistStore()
  const [filterStatus, setFilterStatus] = useState('all')

  useEffect(() => {
    fetchWishlist(token)
  }, [token])

  const handleDelete = (id) => deleteItem(token, id)
  const handleStatusChange = (id, newStatus) => updateItem(token, id, { status: newStatus })

  const filtered = filterStatus === 'all' ? items : items.filter(i => i.status === filterStatus)

  const totalBudget = items.filter(i => i.status !== 'purchased').reduce((s, i) => s + (i.expected_price || 0), 0)

  return (
    <div className="page-content" style={{ overflowY: 'auto', padding: '2rem' }}>
      {/* Header */}
      <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} style={{ marginBottom: '2rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: '1rem' }}>
          <div>
            <h1 style={{ fontSize: '1.5rem', fontWeight: 800, color: 'var(--color-text-primary)', marginBottom: '0.25rem' }}>
              Future Buys ⭐
            </h1>
            <p style={{ color: '#8899bb', fontSize: '0.87rem' }}>
              Smart deferred purchases — buy when the timing is right.
            </p>
          </div>
          {items.length > 0 && (
            <div style={{ padding: '0.6rem 1.2rem', borderRadius: '10px', background: 'rgba(22,163,74,0.1)', border: '1px solid rgba(22,163,74,0.2)' }}>
              <div style={{ fontSize: '0.62rem', color: 'var(--color-text-muted)', textTransform: 'uppercase', letterSpacing: '0.07em' }}>Total Budget Planned</div>
              <div style={{ fontSize: '1.1rem', fontWeight: 800, color: 'var(--color-accent-2)' }}>₹{Number(totalBudget).toLocaleString('en-IN')}</div>
            </div>
          )}
        </div>
      </motion.div>

      {/* Filter tabs */}
      <div style={{ display: 'flex', gap: '0.5rem', marginBottom: '1.25rem' }}>
        {['all', 'pending', 'ready', 'purchased'].map(s => (
          <button
            key={s}
            onClick={() => setFilterStatus(s)}
            style={{
              padding: '0.3rem 0.9rem', borderRadius: '999px', border: 'none', cursor: 'pointer',
              background: filterStatus === s ? 'var(--color-accent)' : 'rgba(255,255,255,0.05)',
              color: filterStatus === s ? 'var(--color-bg)' : '#8899bb',
              fontSize: '0.75rem', fontWeight: 600, textTransform: 'capitalize',
            }}
          >{s}</button>
        ))}
      </div>

      {/* List */}
      {isLoading ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
          {[1, 2, 3].map(i => <div key={i} className="shimmer" style={{ height: '80px', borderRadius: '14px' }} />)}
        </div>
      ) : filtered.length === 0 ? (
        <div style={{ textAlign: 'center', padding: '4rem 2rem', color: 'var(--color-text-muted)' }}>
          <div style={{ fontSize: '3rem', marginBottom: '1rem', opacity: 0.35 }}>⭐</div>
          <div style={{ fontWeight: 700, fontSize: '1rem', color: '#8899bb', marginBottom: '0.5rem' }}>No future buys yet</div>
          <div style={{ fontSize: '0.82rem', lineHeight: 1.6, maxWidth: '300px', margin: '0 auto' }}>
            When the Assistant says "NO" to a purchase, you can defer it here to track when you'll be ready.
          </div>
        </div>
      ) : (
        <AnimatePresence>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
            {filtered.map(item => (
              <WishlistItem
                key={item.id}
                item={item}
                onDelete={handleDelete}
                onStatusChange={handleStatusChange}
              />
            ))}
          </div>
        </AnimatePresence>
      )}

      {/* Stats summary */}
      {items.length > 0 && (
        <motion.div
          initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.3 }}
          style={{ marginTop: '2rem', display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '0.75rem' }}
        >
          {[
            { label: 'Pending', count: items.filter(i => i.status === 'pending').length, color: '#8899bb' },
            { label: 'Ready to Buy', count: items.filter(i => i.status === 'ready').length, color: '#34d399' },
            { label: 'Purchased', count: items.filter(i => i.status === 'purchased').length, color: '#a78bfa' },
          ].map(({ label, count, color }) => (
            <div key={label} style={{ padding: '0.85rem', borderRadius: '10px', background: 'var(--color-surface-2)', border: '1px solid var(--color-border)', textAlign: 'center' }}>
              <div style={{ fontSize: '1.5rem', fontWeight: 900, color }}>{count}</div>
              <div style={{ fontSize: '0.65rem', color: 'var(--color-text-muted)', textTransform: 'uppercase', letterSpacing: '0.06em', marginTop: '0.2rem' }}>{label}</div>
            </div>
          ))}
        </motion.div>
      )}
    </div>
  )
}
