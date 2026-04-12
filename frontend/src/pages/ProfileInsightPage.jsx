/**
 * pages/ProfileInsightPage.jsx
 *
 * First "WOW moment" page — Income vs Expenses, City cost comparison,
 * Overspend indicator, savings goal, health gauge.
 */

import React, { useEffect } from 'react'
import { motion } from 'framer-motion'
import {
  PieChart, Pie, Cell, Tooltip, ResponsiveContainer,
  RadialBarChart, RadialBar, Legend,
} from 'recharts'
import { useAuthStore } from '../store/authStore'
import { useFinanceStore } from '../store/financeStore'

const COLORS = ['#16a34a', '#10b981', '#fbbf24', '#f87171', '#3b82f6', '#059669', '#047857', '#eab308']

function HealthGauge({ score }) {
  const color = score > 70 ? '#34d399' : score > 40 ? '#fbbf24' : '#f87171'
  const circumference = 2 * Math.PI * 45
  const offset = circumference - (score / 100) * circumference

  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '0.5rem' }}>
      <svg width="110" height="110" viewBox="0 0 110 110">
        <circle cx="55" cy="55" r="45" fill="none" stroke="rgba(255,255,255,0.06)" strokeWidth="10" />
        <circle
          cx="55" cy="55" r="45" fill="none"
          stroke={color} strokeWidth="10"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          strokeLinecap="round"
          transform="rotate(-90 55 55)"
          style={{ transition: 'stroke-dashoffset 1.2s cubic-bezier(0.4,0,0.2,1)' }}
        />
        <text x="55" y="55" textAnchor="middle" dominantBaseline="auto" fill={color} fontSize="20" fontWeight="800" dy="5">{score}</text>
        <text x="55" y="72" textAnchor="middle" fill="#8899bb" fontSize="9" fontWeight="600">HEALTH</text>
      </svg>
    </div>
  )
}

function StatCard({ label, value, sub, color, icon }) {
  return (
    <motion.div
      className="insight-stat-card"
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      style={{ borderColor: color ? `${color}33` : undefined }}
    >
      <div style={{ fontSize: '1.4rem', marginBottom: '0.3rem' }}>{icon}</div>
      <div style={{ fontSize: '1.3rem', fontWeight: 800, color: color || 'var(--color-text-primary)' }}>{value}</div>
      <div style={{ fontSize: '0.7rem', color: 'var(--color-text-muted)', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em' }}>{label}</div>
      {sub && <div style={{ fontSize: '0.75rem', color: '#8899bb', marginTop: '0.2rem' }}>{sub}</div>}
    </motion.div>
  )
}

const fmt = (n) => `₹${Number(n || 0).toLocaleString('en-IN')}`

const FADE_UP = { initial: { opacity: 0, y: 24 }, animate: { opacity: 1, y: 0 } }

export function ProfileInsightPage() {
  const { token, user } = useAuthStore()
  const { profileInsights, isLoadingInsights, fetchProfileInsights } = useFinanceStore()

  useEffect(() => {
    fetchProfileInsights(token)
  }, [token])

  if (isLoadingInsights || !profileInsights) {
    return (
      <div className="page-content" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        <div style={{ textAlign: 'center', color: 'var(--color-text-muted)' }}>
          <div style={{ fontSize: '2rem', marginBottom: '1rem', animation: 'pulse 1.5s infinite' }}>🧠</div>
          <div>Analyzing your financial profile...</div>
        </div>
      </div>
    )
  }

  const {
    monthly_income, monthly_expenses, baseline,
    category_spending, is_overspending, overspend_pct,
    health_score, status: healthStatus,
  } = profileInsights

  const cityData = baseline?.city_data
  const savings = baseline?.recommended_savings || 0
  const safeLimit = baseline?.safe_spending_limit || 0
  const disposable = monthly_income - monthly_expenses

  // Pie data: income breakdown
  const incomePie = [
    { name: 'Spent', value: monthly_expenses || 0 },
    { name: 'Saved', value: Math.max(0, disposable) },
  ]

  // Category pie from category_spending
  const catPie = Object.entries(category_spending || {})
    .filter(([, v]) => v > 0)
    .map(([k, v]) => ({ name: k, value: Math.round(v) }))
    .sort((a, b) => b.value - a.value)
    .slice(0, 6)

  // City cost comparison
  const cityCats = cityData?.categories || {}
  const cityCompare = [
    { cat: '🏠 Rent', city: cityCats.rent, user: (category_spending?.food || 0) * 0 + (cityCats.rent || 0) },
    { cat: '🍔 Food', city: cityCats.food, user: category_spending?.food || 0 },
    { cat: '🚗 Transport', city: cityCats.transport, user: category_spending?.travel || 0 },
  ]

  const statusMap = {
    excellent: { label: 'Excellent shape', color: '#34d399' },
    safe:      { label: 'Safe zone', color: '#34d399' },
    caution:   { label: 'Be careful', color: '#fbbf24' },
    at_risk:   { label: 'Risk zone', color: '#f87171' },
  }
  const statusInfo = statusMap[healthStatus] || statusMap.safe

  return (
    <div className="page-content" style={{ overflowY: 'auto', padding: '2rem' }}>
      {/* Header */}
      <motion.div {...FADE_UP} transition={{ duration: 0.3 }} style={{ marginBottom: '2rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '1rem', flexWrap: 'wrap' }}>
          <div>
            <h1 style={{ fontSize: '1.5rem', fontWeight: 800, color: 'var(--color-text-primary)', marginBottom: '0.25rem' }}>
              Financial Profile 🎯
            </h1>
            <p style={{ color: '#8899bb', fontSize: '0.87rem' }}>
              {cityData?.city_name} · {user?.username} · Live analysis
            </p>
          </div>
          <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
            <span style={{
              padding: '0.3rem 1rem', borderRadius: '999px', fontWeight: 700, fontSize: '0.8rem',
              background: `${statusInfo.color}18`, color: statusInfo.color,
              border: `1px solid ${statusInfo.color}40`,
            }}>{statusInfo.label}</span>
          </div>
        </div>
      </motion.div>

      {/* Stat Cards Row */}
      <div className="insight-stats-row" style={{ marginBottom: '2rem' }}>
        <StatCard icon="💰" label="Monthly Income" value={fmt(monthly_income)} color="#16a34a" />
        <StatCard icon="💸" label="Monthly Expenses" value={fmt(monthly_expenses)} color={is_overspending ? '#f87171' : '#22d3ee'} sub={is_overspending ? `⚠️ ${overspend_pct}% over limit` : '✅ Within budget'} />
        <StatCard icon="🏦" label="Recommended Savings" value={fmt(savings)} color="#34d399" sub="~20% of income" />
        <StatCard icon="🛡️" label="Safe Spend Limit" value={fmt(safeLimit)} color="#fbbf24" sub={`After city costs + savings`} />
      </div>

      {/* Main Charts Row */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 220px', gap: '1.25rem', marginBottom: '1.5rem' }}>

        {/* Income vs Expense Pie */}
        <motion.div {...FADE_UP} transition={{ delay: 0.1 }} className="insight-card">
          <div className="insight-card-title">💰 Income Breakdown</div>
          <ResponsiveContainer width="100%" height={200}>
            <PieChart>
              <Pie data={incomePie} cx="50%" cy="50%" outerRadius={75} innerRadius={45} paddingAngle={4} dataKey="value">
                <Cell fill="#f87171" />
                <Cell fill="#34d399" />
              </Pie>
              <Tooltip
                contentStyle={{ background: 'var(--color-surface-2)', border: '1px solid var(--color-border)', borderRadius: '8px', fontSize: '0.78rem' }}
                formatter={(v) => fmt(v)}
              />
              <Legend iconType="circle" iconSize={8} formatter={(v) => <span style={{ fontSize: '0.72rem', color: '#8899bb' }}>{v}</span>} />
            </PieChart>
          </ResponsiveContainer>
        </motion.div>

        {/* Category Spending Pie */}
        <motion.div {...FADE_UP} transition={{ delay: 0.15 }} className="insight-card">
          <div className="insight-card-title">🛍️ Spending by Category</div>
          {catPie.length > 0 ? (
            <ResponsiveContainer width="100%" height={200}>
              <PieChart>
                <Pie data={catPie} cx="50%" cy="50%" outerRadius={75} innerRadius={35} paddingAngle={3} dataKey="value">
                  {catPie.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
                </Pie>
                <Tooltip
                  contentStyle={{ background: 'var(--color-surface-2)', border: '1px solid var(--color-border)', borderRadius: '8px', fontSize: '0.78rem' }}
                  formatter={(v) => fmt(v)}
                />
                <Legend iconType="circle" iconSize={8} formatter={(v) => <span style={{ fontSize: '0.7rem', color: '#8899bb', textTransform: 'capitalize' }}>{v}</span>} />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <div style={{ height: '200px', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--color-text-muted)', fontSize: '0.82rem' }}>
              No transactions yet
            </div>
          )}
        </motion.div>

        {/* Health Gauge */}
        <motion.div {...FADE_UP} transition={{ delay: 0.2 }} className="insight-card" style={{ alignItems: 'center', justifyContent: 'center', display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          <div className="insight-card-title">🏥 Budget Health</div>
          <HealthGauge score={health_score} />
          <div style={{ textAlign: 'center' }}>
            <div style={{ fontSize: '0.8rem', color: statusInfo.color, fontWeight: 700 }}>{statusInfo.label}</div>
            <div style={{ fontSize: '0.72rem', color: '#8899bb', marginTop: '0.25rem' }}>
              {cityData?.city_name} · Tier {cityData?.tier}
            </div>
          </div>
        </motion.div>
      </div>

      {/* City Cost Comparison */}
      <motion.div {...FADE_UP} transition={{ delay: 0.25 }} className="insight-card" style={{ marginBottom: '1.5rem' }}>
        <div className="insight-card-title">🏙️ {cityData?.city_name} — Cost of Living Benchmarks</div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: '0.75rem', marginTop: '0.75rem' }}>
          {Object.entries(cityCats).map(([key, cityAvg], i) => {
            const userSpend = category_spending?.[key === 'misc' ? 'shopping' : key === 'transport' ? 'travel' : key] || 0
            const isOver = userSpend > cityAvg
            return (
              <div key={key} style={{
                padding: '0.85rem', borderRadius: '10px',
                background: 'rgba(255,255,255,0.03)',
                border: '1px solid rgba(255,255,255,0.07)',
              }}>
                <div style={{ fontSize: '0.65rem', textTransform: 'uppercase', letterSpacing: '0.07em', color: 'var(--color-text-muted)', marginBottom: '0.5rem' }}>
                  {key.toUpperCase()}
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end' }}>
                  <div>
                    <div style={{ fontSize: '0.68rem', color: '#8899bb' }}>City avg</div>
                    <div style={{ fontSize: '1rem', fontWeight: 700, color: '#16a34a' }}>{fmt(cityAvg)}</div>
                  </div>
                  {userSpend > 0 && (
                    <div style={{ textAlign: 'right' }}>
                      <div style={{ fontSize: '0.68rem', color: '#8899bb' }}>You spend</div>
                      <div style={{ fontSize: '1rem', fontWeight: 700, color: isOver ? '#f87171' : '#34d399' }}>{fmt(userSpend)}</div>
                    </div>
                  )}
                </div>
                {/* Mini bar */}
                <div style={{ marginTop: '0.6rem', height: '3px', background: 'rgba(255,255,255,0.07)', borderRadius: '2px' }}>
                  <div style={{
                    height: '100%', borderRadius: '2px',
                    width: `${Math.min(100, (cityAvg / (cityAvg * 1.5)) * 100)}%`,
                    background: COLORS[i % COLORS.length],
                  }} />
                </div>
              </div>
            )
          })}
        </div>
      </motion.div>

      {/* Savings Goal */}
      <motion.div {...FADE_UP} transition={{ delay: 0.3 }} className="insight-card">
        <div className="insight-card-title">🎯 Emergency Fund Progress</div>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.75rem', marginTop: '0.5rem' }}>
          {[
            { label: '3-Month Buffer', target: (baseline?.savings_target_months?.['3_months_emergency'] || 0) },
            { label: '6-Month Buffer', target: (baseline?.savings_target_months?.['6_months_emergency'] || 0) },
          ].map(({ label, target }) => (
            <div key={label} style={{ padding: '0.85rem', borderRadius: '10px', background: 'rgba(22,163,74,0.05)', border: '1px solid rgba(22,163,74,0.12)' }}>
              <div style={{ fontSize: '0.68rem', color: 'var(--color-text-muted)', marginBottom: '0.4rem', textTransform: 'uppercase', letterSpacing: '0.06em' }}>{label}</div>
              <div style={{ fontSize: '1.1rem', fontWeight: 800, color: 'var(--color-accent-2)' }}>{fmt(target)}</div>
              <div style={{ fontSize: '0.72rem', color: '#8899bb', marginTop: '0.2rem' }}>
                ≈ {Math.ceil(target / (savings || 1))} months of saving
              </div>
            </div>
          ))}
        </div>
      </motion.div>
    </div>
  )
}
