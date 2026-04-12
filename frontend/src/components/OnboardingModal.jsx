/**
 * components/OnboardingModal.jsx — Enhanced 3-Step Wizard
 *
 * Step 1: Income + Monthly Spend
 * Step 2: City selection
 * Step 3: Financial Baseline Results (WOW moment)
 */

import React, { useState, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { useAuthStore } from '../store/authStore'
import { useFinanceStore } from '../store/financeStore'

const CITY_LIST = [
  { key: 'mumbai', name: 'Mumbai' },
  { key: 'delhi', name: 'Delhi NCR' },
  { key: 'bengaluru', name: 'Bengaluru' },
  { key: 'hyderabad', name: 'Hyderabad' },
  { key: 'pune', name: 'Pune' },
  { key: 'chennai', name: 'Chennai' },
  { key: 'kolkata', name: 'Kolkata' },
  { key: 'ahmedabad', name: 'Ahmedabad' },
  { key: 'jaipur', name: 'Jaipur' },
  { key: 'indore', name: 'Indore' },
  { key: 'lucknow', name: 'Lucknow' },
  { key: 'chandigarh', name: 'Chandigarh' },
  { key: 'surat', name: 'Surat' },
  { key: 'kochi', name: 'Kochi' },
  { key: 'nagpur', name: 'Nagpur' },
  { key: 'bhopal', name: 'Bhopal' },
]

function ProgressBar({ step, total }) {
  return (
    <div style={{ display: 'flex', gap: '0.5rem', marginBottom: '2rem' }}>
      {Array.from({ length: total }).map((_, i) => (
        <div key={i} style={{
          flex: 1, height: '3px', borderRadius: '2px',
          background: i < step
            ? 'linear-gradient(90deg, var(--color-accent), var(--color-teal))'
            : 'rgba(255,255,255,0.08)',
          transition: 'background 0.4s ease',
        }} />
      ))}
    </div>
  )
}

function HealthBadge({ status }) {
  const map = {
    excellent: { label: '🟢 Excellent', color: 'var(--color-success)', bg: 'rgba(52,211,153,0.12)' },
    safe:      { label: '✅ Safe',      color: 'var(--color-success)', bg: 'rgba(52,211,153,0.08)' },
    caution:   { label: '⚠️ Caution',  color: 'var(--color-warning)', bg: 'rgba(251,191,36,0.12)' },
    at_risk:   { label: '🔴 At Risk',  color: 'var(--color-danger)',  bg: 'rgba(248,113,113,0.12)' },
  }
  const m = map[status] || map.safe
  return (
    <span style={{
      padding: '0.25rem 0.75rem', borderRadius: '999px',
      background: m.bg, color: m.color, fontSize: '0.8rem', fontWeight: 700,
    }}>{m.label}</span>
  )
}

export function OnboardingModal() {
  const { user, token, checkAuth } = useAuthStore()
  const { computeBaseline } = useFinanceStore()

  const [step, setStep] = useState(1)
  const [income, setIncome] = useState('')
  const [spend, setSpend] = useState('')
  const [city, setCity] = useState('bengaluru')
  const [baseline, setBaseline] = useState(null)
  const [isLoading, setIsLoading] = useState(false)
  const [isSubmitting, setIsSubmitting] = useState(false)

  const needsOnboarding = user && user.financial_profile && user.financial_profile.monthly_income === 0

  const handleStep1Next = async (e) => {
    e.preventDefault()
    if (!income || !spend) return
    setIsLoading(true)
    const result = await computeBaseline(parseFloat(income), parseFloat(spend), city)
    setBaseline(result)
    setIsLoading(false)
    setStep(2)
  }

  const handleStep2Next = async (e) => {
    e.preventDefault()
    setIsLoading(true)
    const result = await computeBaseline(parseFloat(income), parseFloat(spend), city)
    setBaseline(result)
    setIsLoading(false)
    setStep(3)
  }

  const handleFinish = async () => {
    setIsSubmitting(true)
    try {
      const res = await fetch('http://127.0.0.1:8000/auth/onboard', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({
          monthly_income: parseFloat(income),
          monthly_budget: parseFloat(spend),
          city,
          monthly_spend: parseFloat(spend),
        })
      })
      if (res.ok) {
        await checkAuth()
      }
    } catch (err) {
      console.error('Onboarding failed', err)
    } finally {
      setIsSubmitting(false)
    }
  }

  if (!needsOnboarding) return null

  const fmt = (n) => n ? `₹${Number(n).toLocaleString('en-IN')}` : '₹0'

  return (
    <div style={{
      position: 'fixed', inset: 0,
      background: 'rgba(0,0,0,0.75)', backdropFilter: 'blur(8px)',
      zIndex: 9999, display: 'flex', alignItems: 'center', justifyContent: 'center',
      padding: '1rem',
    }}>
      <AnimatePresence mode="wait">
        <motion.div
          key={step}
          initial={{ opacity: 0, x: 30 }}
          animate={{ opacity: 1, x: 0 }}
          exit={{ opacity: 0, x: -30 }}
          transition={{ duration: 0.25 }}
          style={{
            background: 'var(--color-surface)',
            border: '1px solid var(--color-border)',
            padding: '2.5rem',
            borderRadius: '20px',
            width: '100%',
            maxWidth: '480px',
            boxShadow: '0 0 80px rgba(22,163,74,0.15), 0 20px 40px rgba(0,0,0,0.1)',
          }}
        >
          <ProgressBar step={step} total={3} />

          {/* ── STEP 1: Income + Spend ── */}
          {step === 1 && (
            <form onSubmit={handleStep1Next}>
              <div style={{ marginBottom: '1.5rem' }}>
                <div style={{ fontSize: '0.7rem', color: 'var(--color-accent-2)', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: '0.5rem' }}>
                  STEP 1 OF 3 — FINANCIAL ANCHORS
                </div>
                <h2 style={{ fontSize: '1.4rem', fontWeight: 800, color: 'var(--color-text-primary)', marginBottom: '0.5rem' }}>
                  Tell me your finances 💰
                </h2>
                <p style={{ color: '#8899bb', fontSize: '0.87rem', lineHeight: 1.6 }}>
                  FinVerse AI builds your behavioral profile from these numbers. This powers every decision.
                </p>
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
                <div>
                  <label className="onboard-label">Monthly Salary (₹)</label>
                  <input
                    type="number" value={income} onChange={e => setIncome(e.target.value)}
                    className="onboard-input" placeholder="e.g. 80000" required min="1"
                  />
                </div>
                <div>
                  <label className="onboard-label">Avg Monthly Spend (₹)</label>
                  <input
                    type="number" value={spend} onChange={e => setSpend(e.target.value)}
                    className="onboard-input" placeholder="e.g. 45000" required min="1"
                  />
                  <div style={{ fontSize: '0.72rem', color: 'var(--color-text-muted)', marginTop: '0.35rem' }}>
                    Include rent, food, transport, shopping — everything
                  </div>
                </div>
                <button type="submit" className="onboard-btn" disabled={!income || !spend}>
                  Next: Set Your City →
                </button>
              </div>
            </form>
          )}

          {/* ── STEP 2: City ── */}
          {step === 2 && (
            <form onSubmit={handleStep2Next}>
              <div style={{ marginBottom: '1.5rem' }}>
                <div style={{ fontSize: '0.7rem', color: 'var(--color-accent-2)', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: '0.5rem' }}>
                  STEP 2 OF 3 — COST OF LIVING
                </div>
                <h2 style={{ fontSize: '1.4rem', fontWeight: 800, color: 'var(--color-text-primary)', marginBottom: '0.5rem' }}>
                  Where do you live? 🌍
                </h2>
                <p style={{ color: '#8899bb', fontSize: '0.87rem', lineHeight: 1.6 }}>
                  Cost of living varies massively by city. This calibrates your safe spending limits.
                </p>
              </div>

              <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
                <div>
                  <label className="onboard-label">Your City</label>
                  <select
                    value={city} onChange={e => setCity(e.target.value)}
                    className="onboard-input" style={{ cursor: 'pointer' }}
                  >
                    {CITY_LIST.map(c => (
                      <option key={c.key} value={c.key}>{c.name}</option>
                    ))}
                  </select>
                </div>

                <div style={{ display: 'flex', gap: '0.75rem' }}>
                  <button type="button" onClick={() => setStep(1)}
                    style={{ flex: 1, padding: '0.85rem', borderRadius: '10px', background: 'transparent', border: '1px solid rgba(255,255,255,0.1)', color: '#8899bb', cursor: 'pointer', fontWeight: 600 }}>
                    ← Back
                  </button>
                  <button type="submit" className="onboard-btn" disabled={isLoading} style={{ flex: 2 }}>
                    {isLoading ? 'Computing...' : 'Analyze My Finances →'}
                  </button>
                </div>
              </div>
            </form>
          )}

          {/* ── STEP 3: Baseline Results (WOW moment) ── */}
          {step === 3 && baseline && (
            <div>
              <div style={{ marginBottom: '1.5rem' }}>
                <div style={{ fontSize: '0.7rem', color: 'var(--color-accent-2)', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.1em', marginBottom: '0.5rem' }}>
                  STEP 3 OF 3 — YOUR FINANCIAL BASELINE
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', marginBottom: '0.5rem' }}>
                  <h2 style={{ fontSize: '1.3rem', fontWeight: 800, color: 'var(--color-text-primary)' }}>Here's your picture 🧠</h2>
                  <HealthBadge status={baseline.status} />
                </div>
              </div>

              {/* Key numbers */}
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.75rem', marginBottom: '1.25rem' }}>
                <div className="baseline-stat">
                  <div className="baseline-stat-label">Save monthly</div>
                  <div className="baseline-stat-value" style={{ color: 'var(--color-success)' }}>
                    {fmt(baseline.recommended_savings)}
                  </div>
                </div>
                <div className="baseline-stat">
                  <div className="baseline-stat-label">Safe spending</div>
                  <div className="baseline-stat-value" style={{ color: 'var(--color-info)' }}>
                    {fmt(baseline.safe_spending_limit)}
                  </div>
                </div>
                <div className="baseline-stat">
                  <div className="baseline-stat-label">City cost ({baseline.city_data?.city_name})</div>
                  <div className="baseline-stat-value" style={{ color: 'var(--color-warning)' }}>
                    {fmt(baseline.city_cost)}
                  </div>
                </div>
                <div className="baseline-stat">
                  <div className="baseline-stat-label">Health Score</div>
                  <div className="baseline-stat-value" style={{ color: baseline.health_score > 60 ? 'var(--color-success)' : 'var(--color-danger)' }}>
                    {baseline.health_score}/100
                  </div>
                </div>
              </div>

              {/* AI insight */}
              <div style={{
                padding: '0.85rem 1rem',
                background: baseline.is_overspending ? 'rgba(248,113,113,0.08)' : 'rgba(52,211,153,0.07)',
                border: `1px solid ${baseline.is_overspending ? 'rgba(248,113,113,0.25)' : 'rgba(52,211,153,0.2)'}`,
                borderRadius: '10px', marginBottom: '1.25rem',
                fontSize: '0.84rem', color: '#c0d0ef', lineHeight: 1.6,
              }}>
                {baseline.is_overspending
                  ? `⚠️ You're overspending by ${baseline.overspend_pct}% above your safe limit. Your AI agents will help you get back on track.`
                  : `✅ You're within a healthy range. FinVerse AI will optimize your savings and flag risky purchases.`
                }
              </div>

              <div style={{ display: 'flex', gap: '0.75rem' }}>
                <button type="button" onClick={() => setStep(2)}
                  style={{ flex: 1, padding: '0.85rem', borderRadius: '10px', background: 'transparent', border: '1px solid rgba(255,255,255,0.1)', color: '#8899bb', cursor: 'pointer', fontWeight: 600 }}>
                  ← Back
                </button>
                <button onClick={handleFinish} className="onboard-btn" disabled={isSubmitting} style={{ flex: 2 }}>
                  {isSubmitting ? 'Initializing AI...' : '🚀 Launch FinVerse AI'}
                </button>
              </div>
            </div>
          )}
        </motion.div>
      </AnimatePresence>
    </div>
  )
}
