/**
 * components/StructuredResult.jsx — Phase 5
 *
 * Rendered in the right sidebar. Displays clean cards for:
 *  - Best Choice highlighting
 *  - Budget Analysis
 *  - Fraud Risk
 *  - Compliance Checks
 *  - Personalized Explanations
 *  - Data Quality
 */

import React, { useState } from 'react'

// ── Shared UI ────────────────────────────────────────────────────────────────

function ScoreBar({ value, max = 100, color }) {
  const pct = Math.round((value / max) * 100)
  const barColor = color ?? (pct > 60 ? 'var(--color-danger)' : pct > 30 ? 'var(--color-warning)' : 'var(--color-success)')
  return (
    <div className="score-bar-wrap">
      <div className="score-bar-track">
        <div className="score-bar-fill" style={{ width: `${pct}%`, background: barColor }} />
      </div>
      <span className="score-bar-label" style={{ color: barColor }}>
        {value}{max !== 100 ? `/${max}` : ''}
      </span>
    </div>
  )
}

function SentimentBadge({ value }) {
  const MAP = {
    bullish: 'success', bearish: 'danger', neutral: 'muted',
    low: 'success', medium: 'warning', high: 'danger', unknown: 'muted',
    SAFE: 'success', CAUTION: 'warning', 'NOT RECOMMENDED': 'danger', UNKNOWN: 'muted',
  }
  const type = MAP[value] ?? 'muted'
  return <span className={`badge badge-${type}`}>{value}</span>
}

// ── Budget Panel ─────────────────────────────────────────────────────────────

function BudgetPanel({ budget }) {
  if (!budget) return null
  const {
    recommendation, recommendation_reason,
    account_balance, purchase_amount, remaining_balance,
    monthly_budget, monthly_spent_so_far, remaining_monthly_budget,
    budget_health_score
  } = budget

  return (
    <div className="card">
      <div className="card-header">
        <div className="card-title">💰 Budget Analysis</div>
        {recommendation && <SentimentBadge value={recommendation} />}
      </div>

      {recommendation_reason && (
        <p className="alert-item alert-info" style={{ margin: '0' }}>
          {recommendation_reason}
        </p>
      )}

      <div className="stat-grid">
        {account_balance != null && (
          <div className="stat-item">
            <span className="stat-label">Balance</span>
            <span className="stat-value">₹{Number(account_balance).toLocaleString('en-IN')}</span>
          </div>
        )}
        {purchase_amount != null && purchase_amount > 0 && (
          <div className="stat-item">
            <span className="stat-label">Item Cost</span>
            <span className="stat-value">₹{Number(purchase_amount).toLocaleString('en-IN')}</span>
          </div>
        )}
        {monthly_budget != null && (
          <div className="stat-item">
            <span className="stat-label">Mo. Budget</span>
            <span className="stat-value">₹{Number(monthly_budget).toLocaleString('en-IN')}</span>
          </div>
        )}
        {remaining_monthly_budget != null && (
          <div className="stat-item">
            <span className="stat-label">Remaining</span>
            <span className="stat-value" style={{ color: remaining_monthly_budget > 0 ? 'var(--color-success)' : 'var(--color-danger)' }}>
              ₹{Number(remaining_monthly_budget).toLocaleString('en-IN')}
            </span>
          </div>
        )}
      </div>

      {budget_health_score != null && (
        <div style={{ marginTop: '0.25rem' }}>
          <div className="stat-label" style={{ marginBottom: '0.25rem' }}>Health Score</div>
          <ScoreBar value={budget_health_score} color={budget_health_score > 60 ? 'var(--color-success)' : budget_health_score > 30 ? 'var(--color-warning)' : 'var(--color-danger)'} />
        </div>
      )}
    </div>
  )
}

// ── Fraud Panel ──────────────────────────────────────────────────────────────

function FraudPanel({ fraud }) {
  if (!fraud) return null
  const { risk_level, risk_score, reason, flags = [] } = fraud

  const riskColor = risk_level === 'low' ? 'var(--color-success)'
    : risk_level === 'medium' ? 'var(--color-warning)'
    : risk_level === 'high' ? 'var(--color-danger)' : 'var(--color-text-muted)'

  return (
    <div className="card" style={{ borderColor: risk_level === 'high' ? 'rgba(248,113,113,0.3)' : undefined }}>
      <div className="card-header">
        <div className="card-title">🚨 Fraud Risk</div>
        {risk_level && <SentimentBadge value={risk_level} />}
      </div>

      {risk_score != null && risk_score >= 0 && (
        <div>
          <div className="stat-label" style={{ marginBottom: '0.25rem', display: 'flex', justifyContent: 'space-between' }}>
            <span>Risk Score</span>
            <span style={{ color: riskColor }}>{risk_score}/100</span>
          </div>
          <ScoreBar value={risk_score} color={riskColor} />
        </div>
      )}

      {reason && (
        <p className={`alert-item ${risk_level === 'high' ? 'alert-critical' : 'alert-warning'}`} style={{ margin: '0' }}>
          {reason}
        </p>
      )}

      {flags.length > 0 && (
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.4rem' }}>
          {flags.map((f, i) => (
            <span key={i} className="badge badge-danger" style={{ fontSize: '0.6rem' }}>
              {f.replace(/_/g, ' ')}
            </span>
          ))}
        </div>
      )}
    </div>
  )
}

// ── Compliance Panel ─────────────────────────────────────────────────────────

function CompliancePanel({ compliance }) {
  if (!compliance) return null
  const { is_allowed, violations = [], references = [] } = compliance

  return (
    <div className="card" style={{
      borderColor: is_allowed ? 'rgba(52,211,153,0.2)' : 'rgba(248,113,113,0.3)',
      background: is_allowed ? 'rgba(52,211,153,0.02)' : 'rgba(248,113,113,0.04)'
    }}>
      <div className="card-header">
        <div className="card-title">🛡️ Compliance Check</div>
        <span className={`badge ${is_allowed ? 'badge-success' : 'badge-danger'}`}>
          {is_allowed ? '✅ PASS' : '❌ FAIL'}
        </span>
      </div>

      {!is_allowed && violations.length > 0 && (
        <ul style={{ fontSize: '0.78rem', color: 'var(--color-danger)', paddingLeft: '1.2rem', margin: 0 }}>
          {violations.map((v, i) => <li key={i} style={{ marginBottom: '0.2rem' }}>{v}</li>)}
        </ul>
      )}

      {references.length > 0 && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', marginTop: '0.25rem' }}>
          {references.map((ref, i) => (
            <div key={i} style={{ padding: '0.6rem', background: 'rgba(255,255,255,0.03)', borderRadius: '6px', border: '1px solid rgba(255,255,255,0.05)' }}>
              <div style={{ fontSize: '0.65rem', fontWeight: 600, color: 'var(--color-info)', marginBottom: '0.25rem' }}>
                📄 {ref.source}
              </div>
              <div style={{ fontSize: '0.75rem', fontStyle: 'italic', color: 'var(--color-text-secondary)', lineHeight: 1.4 }}>
                "{ref.excerpt}"
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

// ── Main UI Export ───────────────────────────────────────────────────────────

export function StructuredResult({ data }) {
  const [showProducts, setShowProducts] = useState(true)
  if (!data) return null

  const {
    options = [],
    best_choice,
    budget,
    fraud,
    compliance,
    explanation,
    personalized_explanation,
    products,
    reason
  } = data

  const productList = options.length > 0 ? options : (products ?? [])
  const genericText = explanation || reason

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem', paddingBottom: '2rem' }}>
      
      {/* ── Best Choice ──────────────────────────────────────────────────── */}
      {best_choice && (
        <div className="best-choice-card">
          <div className="card-title" style={{ color: 'var(--color-warning)' }}>Top Recommendation</div>
          <div style={{ fontWeight: 600, color: 'var(--color-text-primary)', fontSize: '0.95rem', marginTop: '0.2rem' }}>
            {best_choice}
          </div>
        </div>
      )}

      {/* ── Explanations ─────────────────────────────────────────────────── */}
      {personalized_explanation && (
        <div className="personalized-card">
          <div className="personalized-label">✨ Personalized Advice</div>
          <div className="explanation-text">{personalized_explanation}</div>
        </div>
      )}

      {!personalized_explanation && genericText && (
        <div className="explanation-card">
          <div className="card-title" style={{ marginBottom: '0.5rem' }}>AI Explanation</div>
          <div className="explanation-text">{genericText}</div>
        </div>
      )}

      {/* ── Sub-panels ───────────────────────────────────────────────────── */}
      {budget && <BudgetPanel budget={budget} />}
      {fraud && <FraudPanel fraud={fraud} />}
      {compliance && <CompliancePanel compliance={compliance} />}

      {/* ── Options / Products ───────────────────────────────────────────── */}
      {productList.length > 0 && (
        <div className="card" style={{ padding: '0.75rem' }}>
          <div className="card-header" style={{ marginBottom: showProducts ? '0.5rem' : '0' }}>
            <div className="card-title">📦 Options Found ({productList.length})</div>
            <button className="clear-btn" onClick={() => setShowProducts(!showProducts)} style={{ padding: '0.15rem 0.4rem', fontSize: '0.6rem' }}>
              {showProducts ? 'Hide' : 'Show'}
            </button>
          </div>
          
          {showProducts && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.4rem' }}>
              {productList.map((item, i) => (
                <div key={i} className="product-item">
                  <span style={{ fontWeight: 600, fontSize: '0.82rem', color: 'var(--color-text-primary)' }}>
                    {i + 1}. {item.name}
                  </span>
                  {item.price && item.price !== 'N/A' && (
                    <span style={{ fontSize: '0.78rem', color: 'var(--color-text-secondary)' }}>
                      {item.price}
                    </span>
                  )}
                  {item.source && (
                    <a href={item.source} target="_blank" rel="noopener noreferrer"
                      style={{
                        fontSize: '0.65rem', color: 'var(--color-accent-2)',
                        textDecoration: 'none', gridColumn: '1 / -1',
                        overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap',
                      }}>
                      {item.source}
                    </a>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
