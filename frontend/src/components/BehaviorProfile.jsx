/**
 * components/BehaviorProfile.jsx — Phase 5
 *
 * Displays the user's spending profile, proactive alerts,
 * and real-time behavioral insights dynamically.
 */

import React from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { useStreamStore } from '../store/streamStore'

export function BehaviorProfile() {
  const userMemory = useStreamStore((s) => s.userMemory)
  const proactiveAlerts = useStreamStore((s) => s.proactiveAlerts)
  const behaviorData = useStreamStore((s) => s.behaviorData)

  const isLoading = !userMemory && useStreamStore((s) => s.isRunning)

  if (isLoading) {
    return (
      <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
        <div className="shimmer" style={{ height: '80px', width: '100%' }} />
        <div className="shimmer" style={{ height: '120px', width: '100%' }} />
      </div>
    )
  }

  if (!userMemory) {
    return (
      <div style={{ textAlign: 'center', color: 'var(--color-text-muted)', paddingTop: '2rem', fontSize: '0.8rem' }}>
        Profile context is loaded automatically before analysis.
      </div>
    )
  }

  const bp = userMemory.behavior_patterns || {}
  const summary = userMemory.monthly_summary || {}

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
      
      {/* ── Proactive Alerts ──────────────────────────────────────────────── */}
      <AnimatePresence>
        {proactiveAlerts.length > 0 && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}
          >
            <div className="card-title">⚡ Proactive Intelligence</div>
            {proactiveAlerts.map((alert, idx) => (
              <div key={idx} className="proactive-banner">
                {alert.message}
              </div>
            ))}
          </motion.div>
        )}
      </AnimatePresence>

      {/* ── Spending Profile ──────────────────────────────────────────────── */}
      <div className="card">
        <div className="card-header">
          <div className="card-title">📊 Monthly Snapshot</div>
        </div>
        <div className="stat-grid">
          <div className="stat-item">
            <span className="stat-label">Income</span>
            <span className="stat-value" style={{ color: 'var(--color-success)' }}>
              ₹{Number(summary.income || 0).toLocaleString('en-IN')}
            </span>
          </div>
          <div className="stat-item">
            <span className="stat-label">Expenses</span>
            <span className="stat-value" style={{ color: 'var(--color-danger)' }}>
              ₹{Number(summary.expenses || 0).toLocaleString('en-IN')}
            </span>
          </div>
          <div className="stat-item">
            <span className="stat-label">Average Spend</span>
            <span className="stat-value">
              ₹{Number(bp.avg_transaction || 0).toLocaleString('en-IN')}
            </span>
          </div>
          <div className="stat-item">
            <span className="stat-label">Trend</span>
            <div>
              <span className={`trend-pill trend-${bp.spending_trend || 'stable'}`}>
                {bp.spending_trend || 'stable'}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* ── Contextual Behavior (from current run) ────────────────────────── */}
      {behaviorData && (
        <motion.div
          className="card"
          initial={{ opacity: 0, scale: 0.98 }}
          animate={{ opacity: 1, scale: 1 }}
        >
          <div className="card-header">
            <div className="card-title">🧠 Contextual Behavior</div>
          </div>
          
          {behaviorData.anomalies?.length > 0 && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem', marginTop: '0.5rem' }}>
              <div className="stat-label">Detected Patterns:</div>
              {behaviorData.anomalies.map((an, idx) => (
                <div key={idx} className={`anomaly-chip anomaly-${an.severity}`}>
                  {an.reason}
                </div>
              ))}
            </div>
          )}

          {behaviorData.insights?.length > 0 && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem', marginTop: '0.75rem' }}>
              <div className="stat-label">AI Insights:</div>
              <ul style={{ paddingLeft: '1.2rem', fontSize: '0.78rem', color: 'var(--color-text-secondary)', margin: 0 }}>
                {behaviorData.insights.map((ins, idx) => (
                  <li key={idx} style={{ marginBottom: '0.2rem' }}>{ins}</li>
                ))}
              </ul>
            </div>
          )}
        </motion.div>
      )}

      {/* ── Frequent Categories ────────────────────────────────────────────── */}
      {bp.frequent_categories?.length > 0 && (
        <div className="card">
          <div className="card-header">
            <div className="card-title">🛍️ Frequent Categories</div>
          </div>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.4rem' }}>
            {bp.frequent_categories.map((cat, idx) => (
              <span key={idx} style={{
                fontSize: '0.65rem', padding: '0.2rem 0.5rem',
                borderRadius: '4px', background: 'rgba(255,255,255,0.05)',
                color: 'var(--color-text-secondary)'
              }}>
                {cat.toUpperCase()}
              </span>
            ))}
          </div>
        </div>
      )}

    </div>
  )
}
