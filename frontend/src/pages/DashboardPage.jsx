/**
 * pages/DashboardPage.jsx — Rebuilt for Phase 7
 *
 * Clean, decision-relevant dashboard:
 * 1. Monthly Spending Graph (AreaChart)
 * 2. Category-wise donut breakdown
 * 3. Overspend Indicator (yearly)
 * 4. Safe vs Risk Zone visual
 * 5. Recent Proactive Alerts
 */

import React, { useEffect } from 'react'
import { motion } from 'framer-motion'
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, PieChart, Pie, Cell, Legend,
} from 'recharts'
import { useAuthStore } from '../store/authStore'
import { useFinanceStore } from '../store/financeStore'
import { useStreamStore } from '../store/streamStore'

const COLORS = ['#10b981', '#16a34a', '#34d399', '#4ade80', '#059669', '#065f46', '#22c55e']

const fmt = (n) => `₹${Number(n || 0).toLocaleString('en-IN')}`

const FADE_UP = { initial: { opacity: 0, y: 20 }, animate: { opacity: 1, y: 0 } }

function SafeZoneIndicator({ health_score, is_overspending }) {
  const zones = [
    { label: 'Safe', min: 0, max: 33, color: '#34d399' },
    { label: 'Caution', min: 33, max: 66, color: '#fbbf24' },
    { label: 'Risk', min: 66, max: 100, color: '#f87171' },
  ]
  // Map health_score (0-100 good = high) to risk (0-100 risk = high)
  const riskPct = Math.max(0, Math.min(100, 100 - health_score))
  const activeZone = riskPct < 33 ? zones[0] : riskPct < 66 ? zones[1] : zones[2]

  return (
    <div style={{ padding: '1.25rem', border: `1px solid ${activeZone.color}30`, borderRadius: '12px', background: `${activeZone.color}08` }}>
      <div style={{ fontSize: '0.65rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.1em', color: 'var(--color-text-muted)', marginBottom: '0.75rem' }}>
        Safe vs Risk Zone
      </div>
      {/* Zone bar */}
      <div style={{ display: 'flex', height: '8px', borderRadius: '4px', overflow: 'hidden', marginBottom: '0.85rem' }}>
        {zones.map((z, i) => (
          <div key={i} style={{ flex: 1, background: z.color, opacity: 0.25 }} />
        ))}
        {/* Needle */}
      </div>
      <div style={{ position: 'relative', marginTop: '-20px', marginBottom: '0.5rem' }}>
        <div style={{
          position: 'absolute',
          left: `calc(${riskPct}% - 6px)`,
          width: '12px', height: '12px', borderRadius: '50%',
          background: activeZone.color,
          boxShadow: `0 0 10px ${activeZone.color}`,
          transition: 'left 0.8s cubic-bezier(0.4,0,0.2,1)',
        }} />
      </div>
      <div style={{ marginTop: '1.2rem', fontSize: '1rem', fontWeight: 800, color: activeZone.color }}>
        {activeZone.label} Zone
      </div>
      <div style={{ fontSize: '0.75rem', color: '#8899bb' }}>
        {is_overspending ? 'You are overspending. Review your budget.' : 'You are within healthy spending limits.'}
      </div>
    </div>
  )
}

export function DashboardPage() {
  const { token } = useAuthStore()
  const {
    profileInsights, spendingGraph,
    fetchProfileInsights, fetchSpendingGraph,
    isLoadingGraph,
  } = useFinanceStore()
  const proactiveAlerts = useStreamStore(s => s.proactiveAlerts)

  useEffect(() => {
    fetchProfileInsights(token)
    fetchSpendingGraph(token)
  }, [token])

  const { monthly_income = 0, monthly_expenses = 0, health_score = 0, is_overspending = false, category_spending = {} } = profileInsights || {}

  // Build monthly chart data
  const chartData = (spendingGraph?.months || []).map((month, i) => ({
    month: month.slice(5), // "04" from "2025-04"
    total: spendingGraph.totals[i] || 0,
    ...Object.fromEntries(
      (spendingGraph.categories || []).map(cat => [cat, (spendingGraph.series?.[cat]?.[i] || 0)])
    ),
  }))

  // Yearly overspend calculation
  const annualIncome = monthly_income * 12
  const annualExpenses = monthly_expenses * 12
  const yearlyOverspendPct = annualIncome > 0 ? ((annualExpenses - annualIncome) / annualIncome * 100).toFixed(1) : 0
  const isYearlyOver = annualExpenses > annualIncome

  // Category pie
  const catPie = Object.entries(category_spending)
    .filter(([, v]) => v > 10)
    .map(([k, v]) => ({ name: k, value: Math.round(v) }))
    .sort((a, b) => b.value - a.value)
    .slice(0, 6)

  return (
    <div className="page-content" style={{ overflowY: 'auto', padding: '2rem' }}>
      {/* Header */}
      <motion.div {...FADE_UP} transition={{ duration: 0.3 }} style={{ marginBottom: '2rem' }}>
        <h1 style={{ fontSize: '1.85rem', fontWeight: 900, color: 'var(--color-text-primary)', marginBottom: '0.25rem', letterSpacing: '-0.04em' }}>
          Account Intelligence
        </h1>
        <p style={{ color: '#8899bb', fontSize: '0.87rem' }}>
          Your financial overview — only what matters for decisions.
        </p>
      </motion.div>

      {/* Top KPI row */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '1rem', marginBottom: '1.5rem' }}>
        {[
          { label: 'Income', value: fmt(monthly_income), color: 'var(--color-accent)' },
          { label: 'Expenses', value: fmt(monthly_expenses), color: is_overspending ? 'var(--color-danger)' : 'var(--color-teal)' },
          { label: 'Savings', value: fmt(Math.max(0, monthly_income - monthly_expenses)), color: 'var(--color-success)' },
          { label: 'Health', value: `${health_score}/100`, color: health_score > 60 ? 'var(--color-success)' : health_score > 30 ? 'var(--color-warning)' : 'var(--color-danger)' },
        ].map((kpi, i) => (
          <motion.div key={i} {...FADE_UP} transition={{ delay: i * 0.05 }} className="kpi-card" style={{ padding: '1.5rem', position: 'relative', overflow: 'hidden' }}>
            <div style={{ position: 'absolute', top: 0, left: 0, width: '4px', height: '100%', background: kpi.color, opacity: 0.6 }} />
            <div style={{ fontSize: '1.35rem', fontWeight: 900, color: kpi.color, marginBottom: '0.25rem' }}>{kpi.value}</div>
            <div style={{ fontSize: '0.7rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.12em', color: 'var(--color-text-muted)' }}>{kpi.label}</div>
          </motion.div>
        ))}
      </div>

      {/* Monthly Spending Graph */}
      <motion.div {...FADE_UP} transition={{ delay: 0.1 }} className="insight-card" style={{ marginBottom: '1.5rem', padding: '2rem' }}>
        <div style={{ fontSize: '0.85rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.1em', color: 'var(--color-text-muted)', marginBottom: '1.5rem' }}>Spending Trajectory</div>
        {chartData.length > 0 ? (
          <ResponsiveContainer width="100%" height={220}>
            <AreaChart data={chartData} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
              <defs>
                <linearGradient id="totalGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="var(--color-accent)" stopOpacity={0.25} />
                  <stop offset="95%" stopColor="var(--color-accent)" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.04)" />
              <XAxis dataKey="month" tick={{ fill: '#8899bb', fontSize: 11 }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fill: '#8899bb', fontSize: 11 }} axisLine={false} tickLine={false} tickFormatter={v => `₹${(v/1000).toFixed(0)}k`} />
              <Tooltip
                contentStyle={{ background: 'var(--color-surface-2)', border: '1px solid var(--color-border)', borderRadius: '8px', fontSize: '0.78rem' }}
                formatter={(v) => fmt(v)}
              />
              <Area type="monotone" dataKey="total" stroke="var(--color-accent)" strokeWidth={3} fill="url(#totalGrad)" dot={false} activeDot={{ r: 6, fill: 'var(--color-accent)', stroke: 'white', strokeWidth: 2 }} />
            </AreaChart>
          </ResponsiveContainer>
        ) : (
          <div style={{ height: '220px', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--color-text-muted)', fontSize: '0.85rem' }}>
            Add transactions to see spending trends
          </div>
        )}
      </motion.div>

      {/* Three columns: Overspend / Category Pie / Safe Zone */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1.6fr 1fr', gap: '1.25rem', marginBottom: '1.5rem' }}>

        {/* Yearly Overspend */}
        <motion.div {...FADE_UP} transition={{ delay: 0.15 }} className="insight-card" style={{ padding: '1.5rem' }}>
          <div style={{ fontSize: '0.7rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.1em', color: 'var(--color-text-muted)', marginBottom: '1rem' }}>Annual Ratio</div>
          <div style={{ textAlign: 'center', padding: '1rem 0' }}>
            <div style={{
              fontSize: '2.5rem', fontWeight: 900,
              color: isYearlyOver ? '#f87171' : '#34d399',
              lineHeight: 1,
            }}>
              {isYearlyOver ? '+' : ''}{yearlyOverspendPct}%
            </div>
            <div style={{ fontSize: '0.75rem', color: '#8899bb', marginTop: '0.5rem' }}>
              {isYearlyOver ? 'overspent vs income' : 'under budget vs income'}
            </div>
            <div style={{ marginTop: '1.25rem', display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.75rem' }}>
                <span style={{ color: '#8899bb' }}>Annual Income</span>
                <span style={{ color: 'var(--color-text-primary)', fontWeight: 700 }}>{fmt(annualIncome)}</span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.75rem' }}>
                <span style={{ color: '#8899bb' }}>Annual Expenses</span>
                <span style={{ color: isYearlyOver ? 'var(--color-danger)' : 'var(--color-success)', fontWeight: 700 }}>{fmt(annualExpenses)}</span>
              </div>
            </div>
          </div>
        </motion.div>

        {/* Category breakdown pie */}
        <motion.div {...FADE_UP} transition={{ delay: 0.2 }} className="insight-card" style={{ padding: '1.5rem' }}>
          <div style={{ fontSize: '0.7rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.1em', color: 'var(--color-text-muted)', marginBottom: '1rem' }}>Category Distribution</div>
          {catPie.length > 0 ? (
            <ResponsiveContainer width="100%" height={200}>
              <PieChart>
                <Pie data={catPie} cx="50%" cy="50%" outerRadius={70} innerRadius={30} paddingAngle={3} dataKey="value">
                  {catPie.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
                </Pie>
                <Tooltip contentStyle={{ background: 'var(--color-surface-2)', border: '1px solid var(--color-border)', borderRadius: '8px', fontSize: '0.78rem' }} formatter={v => fmt(v)} />
                <Legend iconType="circle" iconSize={7} formatter={v => <span style={{ fontSize: '0.68rem', color: '#8899bb', textTransform: 'capitalize' }}>{v}</span>} />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <div style={{ height: '200px', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--color-text-muted)', fontSize: '0.82rem' }}>
              No spending data yet
            </div>
          )}
        </motion.div>

        {/* Safe/Risk Zone */}
        <motion.div {...FADE_UP} transition={{ delay: 0.25 }}>
          <SafeZoneIndicator health_score={health_score} is_overspending={is_overspending} />
        </motion.div>
      </div>

      {/* Recent Alerts */}
      {proactiveAlerts.length > 0 && (
        <motion.div {...FADE_UP} transition={{ delay: 0.3 }} className="insight-card" style={{ padding: '1.5rem' }}>
          <div style={{ fontSize: '0.7rem', fontWeight: 700, textTransform: 'uppercase', letterSpacing: '0.1em', color: 'var(--color-text-muted)', marginBottom: '1rem' }}>Intelligence Feed</div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', marginTop: '0.5rem' }}>
            {proactiveAlerts.slice(0, 5).map((alert, i) => (
              <div key={i} className={`alert-item ${alert.severity === 'critical' ? 'alert-critical' : alert.severity === 'warning' ? 'alert-warning' : 'alert-info'}`}>
                {alert.message}
              </div>
            ))}
          </div>
        </motion.div>
      )}
      <div className="floating-orb" style={{ width: '400px', height: '400px', background: 'rgba(52, 211, 153, 0.08)', top: '10%', right: '5%', pointerEvents: 'none' }} />
      <div className="floating-orb" style={{ width: '300px', height: '300px', background: 'rgba(22, 163, 74, 0.05)', bottom: '10%', left: '5%', pointerEvents: 'none', animationDelay: '-10s' }} />
    </div>
  )
}
