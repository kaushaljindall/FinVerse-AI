/**
 * components/StructuredResult.jsx
 *
 * Phase 2 — Multi-agent structured result renderer.
 *
 * Renders the final_decision from the Explanation Agent, including:
 *  - Product options (from Search Agent)
 *  - Budget status (from Budget Agent)
 *  - Fraud risk (from Fraud Detection Agent)
 *  - AI explanation (from Explanation Agent)
 *  - Data quality / agent coverage
 */

import React, { useState } from 'react'

// ── Sub-components ──────────────────────────────────────────────────────────

function SectionLabel({ children }) {
  return (
    <div style={{
      fontSize: '.68rem', fontWeight: 700, textTransform: 'uppercase',
      letterSpacing: '.09em', color: 'var(--color-text-muted)',
      marginBottom: '.45rem',
    }}>
      {children}
    </div>
  )
}

function SentimentBadge({ value }) {
  const MAP = {
    bullish: '#34d399', bearish: '#f87171', neutral: '#94a3b8',
    low: '#34d399', medium: '#fbbf24', high: '#f87171', unknown: '#94a3b8',
    SAFE: '#34d399', CAUTION: '#fbbf24', 'NOT RECOMMENDED': '#f87171', UNKNOWN: '#94a3b8',
  }
  const color = MAP[value] ?? '#94a3b8'
  return (
    <span style={{
      padding: '.18rem .55rem', borderRadius: '999px',
      fontSize: '.68rem', fontWeight: 700, textTransform: 'uppercase',
      letterSpacing: '.07em',
      background: `${color}18`, border: `1px solid ${color}44`, color,
    }}>
      {value}
    </span>
  )
}

function ScoreBar({ value, max = 100, color }) {
  const pct = Math.round((value / max) * 100)
  const barColor = color ?? (pct > 60 ? '#f87171' : pct > 30 ? '#fbbf24' : '#34d399')
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: '.5rem' }}>
      <div style={{
        flex: 1, height: '5px', background: 'rgba(255,255,255,.08)',
        borderRadius: '3px', overflow: 'hidden',
      }}>
        <div style={{
          width: `${pct}%`, height: '100%',
          background: barColor, borderRadius: '3px',
          transition: 'width .7s ease',
        }} />
      </div>
      <span style={{ fontSize: '.75rem', fontFamily: 'var(--font-mono)', color: barColor, minWidth: '3ch' }}>
        {value}{max !== 100 ? `/${max}` : ''}
      </span>
    </div>
  )
}

// ── Budget Panel ─────────────────────────────────────────────────────────────

function BudgetPanel({ budget }) {
  if (!budget) return null
  const {
    can_afford, recommendation, recommendation_reason,
    account_balance, purchase_amount, remaining_balance,
    monthly_budget, monthly_spent_so_far, remaining_monthly_budget,
    budget_health_score, currency = 'INR', item_description, user_name,
  } = budget

  const recColor = recommendation === 'SAFE' ? '#34d399'
    : recommendation === 'CAUTION' ? '#fbbf24' : '#f87171'

  return (
    <div style={{
      padding: '1rem', borderRadius: '10px',
      background: 'rgba(52,211,153,.05)',
      border: `1px solid ${recColor}33`,
    }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '.75rem' }}>
        <SectionLabel>💰 Budget Analysis</SectionLabel>
        {recommendation && <SentimentBadge value={recommendation} />}
      </div>

      {recommendation_reason && (
        <p style={{ fontSize: '.82rem', color: 'var(--color-text-secondary)', lineHeight: 1.5, marginBottom: '.75rem' }}>
          {recommendation_reason}
        </p>
      )}

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '.4rem .75rem', fontSize: '.78rem' }}>
        {account_balance != null && (
          <Stat label="Account Balance" value={`₹${Number(account_balance).toLocaleString('en-IN')}`} />
        )}
        {purchase_amount != null && purchase_amount > 0 && (
          <Stat label="Purchase Amount" value={`₹${Number(purchase_amount).toLocaleString('en-IN')}`} />
        )}
        {remaining_balance != null && (
          <Stat label="After Purchase" value={`₹${Number(remaining_balance).toLocaleString('en-IN')}`}
            color={remaining_balance >= 0 ? '#34d399' : '#f87171'} />
        )}
        {monthly_budget != null && (
          <Stat label="Monthly Budget" value={`₹${Number(monthly_budget).toLocaleString('en-IN')}`} />
        )}
        {monthly_spent_so_far != null && (
          <Stat label="Spent This Month" value={`₹${Number(monthly_spent_so_far).toLocaleString('en-IN')}`} />
        )}
        {remaining_monthly_budget != null && (
          <Stat label="Budget Remaining" value={`₹${Number(remaining_monthly_budget).toLocaleString('en-IN')}`}
            color={remaining_monthly_budget > 0 ? '#34d399' : '#f87171'} />
        )}
      </div>

      {budget_health_score != null && (
        <div style={{ marginTop: '.6rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '.2rem' }}>
            <span style={{ fontSize: '.68rem', color: 'var(--color-text-muted)' }}>Budget Health</span>
          </div>
          <ScoreBar value={budget_health_score} color={budget_health_score > 60 ? '#34d399' : budget_health_score > 30 ? '#fbbf24' : '#f87171'} />
        </div>
      )}
    </div>
  )
}

function Stat({ label, value, color }) {
  return (
    <div>
      <div style={{ color: 'var(--color-text-muted)', fontSize: '.65rem', marginBottom: '.1rem' }}>{label}</div>
      <div style={{ fontWeight: 600, color: color ?? 'var(--color-text-primary)', fontSize: '.82rem' }}>{value}</div>
    </div>
  )
}

// ── Fraud Panel ──────────────────────────────────────────────────────────────

function FraudPanel({ fraud }) {
  if (!fraud) return null
  const { risk_level, risk_score, reason, flags = [], z_score, stats } = fraud

  const riskColor = risk_level === 'low' ? '#34d399'
    : risk_level === 'medium' ? '#fbbf24'
    : risk_level === 'high' ? '#f87171' : '#94a3b8'

  return (
    <div style={{
      padding: '1rem', borderRadius: '10px',
      background: 'rgba(248,113,113,.04)',
      border: `1px solid ${riskColor}33`,
    }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '.75rem' }}>
        <SectionLabel>🚨 Fraud Risk Analysis</SectionLabel>
        {risk_level && <SentimentBadge value={risk_level} />}
      </div>

      {risk_score != null && risk_score >= 0 && (
        <div style={{ marginBottom: '.6rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '.2rem' }}>
            <span style={{ fontSize: '.68rem', color: 'var(--color-text-muted)' }}>Risk Score</span>
            <span style={{ fontSize: '.68rem', color: riskColor }}>{risk_score}/100</span>
          </div>
          <ScoreBar value={risk_score} color={riskColor} />
        </div>
      )}

      {reason && (
        <p style={{ fontSize: '.8rem', color: 'var(--color-text-secondary)', lineHeight: 1.5, marginBottom: '.5rem' }}>
          {reason}
        </p>
      )}

      {flags.length > 0 && (
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '.3rem', marginTop: '.3rem' }}>
          {flags.map((f, i) => (
            <span key={i} style={{
              fontSize: '.65rem', padding: '.15rem .45rem', borderRadius: '4px',
              background: 'rgba(248,113,113,.12)', border: '1px solid rgba(248,113,113,.25)',
              color: '#f87171',
            }}>
              {f.replace(/_/g, ' ')}
            </span>
          ))}
        </div>
      )}

      {z_score != null && z_score > 0 && (
        <div style={{ marginTop: '.5rem', fontSize: '.72rem', color: 'var(--color-text-muted)' }}>
          Z-Score: <span style={{ color: riskColor, fontFamily: 'var(--font-mono)' }}>{z_score}</span>
          {stats && (
            <> | Hist. Avg: ₹{Number(stats.historical_mean ?? 0).toLocaleString('en-IN')}</>
          )}
        </div>
      )}
    </div>
  )
}

// ── Compliance Panel ─────────────────────────────────────────────────────────

function CompliancePanel({ compliance }) {
  if (!compliance) return null
  const { is_allowed, violations = [], references = [] } = compliance

  const riskColor = is_allowed ? '#34d399' : '#f87171'

  return (
    <div style={{
      padding: '1rem', borderRadius: '10px',
      background: is_allowed ? 'rgba(52,211,153,.04)' : 'rgba(248,113,113,.04)',
      border: `1px solid ${riskColor}33`,
      gridColumn: '1 / -1'
    }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '.75rem' }}>
        <SectionLabel>🛡️ Compliance & Safety</SectionLabel>
        <span style={{ fontSize: '.7rem', fontWeight: 600, color: riskColor, padding: '.15rem .45rem', borderRadius: '4px', background: `${riskColor}15` }}>
          {is_allowed ? '✅ ALLOWED' : '❌ POLICY VIOLATION'}
        </span>
      </div>

      {!is_allowed && violations.length > 0 && (
        <ul style={{ fontSize: '.8rem', color: '#f87171', paddingLeft: '1.2rem', marginBottom: '1rem' }}>
          {violations.map((v, i) => <li key={i}>{v}</li>)}
        </ul>
      )}

      {references.length > 0 && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '.4rem' }}>
          <div style={{ fontSize: '.68rem', color: 'var(--color-text-muted)' }}>Citations</div>
          {references.map((ref, i) => (
            <div key={i} style={{ padding: '.5rem', background: 'rgba(255,255,255,.03)', borderRadius: '6px', border: '1px solid rgba(255,255,255,.05)' }}>
              <div style={{ fontSize: '.68rem', fontWeight: 600, color: 'var(--color-accent-1)', marginBottom: '.2rem' }}>
                📄 {ref.source}
              </div>
              <div style={{ fontSize: '.75rem', fontStyle: 'italic', color: 'var(--color-text-secondary)', lineHeight: 1.4 }}>
                "{ref.excerpt}"
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

// ── Product Card ─────────────────────────────────────────────────────────────

function ProductCard({ item, index }) {
  const ratingColor = item.rating?.toUpperCase().includes('BUY') ? '#34d399'
    : item.rating?.toUpperCase().includes('SELL') ? '#f87171' : '#fbbf24'
  return (
    <div style={{
      padding: '.65rem .85rem',
      background: 'rgba(99,102,241,.06)',
      border: '1px solid rgba(99,102,241,.15)',
      borderRadius: '8px',
      display: 'grid', gridTemplateColumns: '1fr auto', gap: '.25rem .5rem',
    }}>
      <span style={{ fontWeight: 600, fontSize: '.85rem', color: 'var(--color-text-primary)' }}>
        {index + 1}. {item.name}
      </span>
      {item.rating && (
        <span style={{ fontSize: '.72rem', fontWeight: 700, color: ratingColor }}>{item.rating}</span>
      )}
      {item.price && item.price !== 'N/A' && (
        <span style={{ fontSize: '.78rem', color: 'var(--color-text-secondary)', gridColumn: '1' }}>
          {item.price}
        </span>
      )}
      {item.source && (
        <a href={item.source} target="_blank" rel="noopener noreferrer"
          style={{
            fontSize: '.68rem', color: 'var(--color-accent-2)',
            textDecoration: 'none', gridColumn: '1 / -1',
            overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap',
          }}>
          {item.source}
        </a>
      )}
    </div>
  )
}

// ── Data Quality Badge ───────────────────────────────────────────────────────

function DataQualityBar({ quality }) {
  if (!quality) return null
  const { agents_succeeded = [], agents_failed = [], confidence } = quality
  const pct = Math.round((confidence ?? 0) * 100)
  const color = pct >= 80 ? '#34d399' : pct >= 50 ? '#fbbf24' : '#f87171'

  return (
    <div style={{
      padding: '.6rem .85rem', borderRadius: '8px',
      background: 'rgba(255,255,255,.03)', border: '1px solid rgba(255,255,255,.08)',
      display: 'flex', alignItems: 'center', gap: '.75rem', flexWrap: 'wrap',
    }}>
      <span style={{ fontSize: '.68rem', color: 'var(--color-text-muted)' }}>Data confidence:</span>
      <span style={{ fontFamily: 'var(--font-mono)', fontSize: '.78rem', color, fontWeight: 700 }}>{pct}%</span>
      <div style={{ flex: 1, minWidth: '80px' }}>
        <ScoreBar value={pct} color={color} />
      </div>
      {agents_succeeded.length > 0 && (
        <span style={{ fontSize: '.65rem', color: '#34d399' }}>
          ✓ {agents_succeeded.join(', ')}
        </span>
      )}
      {agents_failed.length > 0 && (
        <span style={{ fontSize: '.65rem', color: '#f87171' }}>
          ✗ {agents_failed.join(', ')}
        </span>
      )}
    </div>
  )
}

// ── Main component ────────────────────────────────────────────────────────────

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
    data_quality,
    method_used,
    // Legacy fields from Phase 1 (still work)
    products,
    reason,
    sentiment,
    confidence,
    sources_used = [],
  } = data

  // Normalise: prefer Phase 2 fields, fall back to Phase 1
  const productList = options.length > 0 ? options : (products ?? [])
  const summaryText = explanation || reason

  return (
    <div style={{
      marginTop: '1.25rem',
      display: 'flex', flexDirection: 'column', gap: '.85rem',
      animation: 'fadeUp .35s ease',
    }}>
      {/* ── Header ─────────────────────────────────────────────────────── */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '.75rem', flexWrap: 'wrap' }}>
        <span style={{ fontWeight: 700, fontSize: '.95rem', color: '#34d399' }}>
          📊 FinVerse Analysis
        </span>
        {method_used && (
          <span style={{ 
            fontSize: '.65rem', fontWeight: 600, padding: '.15rem .45rem', 
            borderRadius: '4px', background: 'rgba(99,102,241,.15)', 
            color: '#a5b4fc', textTransform: 'uppercase', letterSpacing: '.05em' 
          }}>
            {method_used === 'tavily' ? '⚡ Tavily API' : '🌐 Deep Browser'}
          </span>
        )}
        {sentiment && <SentimentBadge value={sentiment} />}
        {(fraud?.risk_level) && (
          <span style={{ fontSize: '.72rem', color: 'var(--color-text-muted)' }}>
            Fraud: <span style={{
              color: fraud.risk_level === 'low' ? '#34d399'
                : fraud.risk_level === 'high' ? '#f87171' : '#fbbf24',
              fontWeight: 600,
            }}>
              {fraud.risk_level?.toUpperCase()}
            </span>
          </span>
        )}
      </div>

      {/* ── Data quality ───────────────────────────────────────────────── */}
      {data_quality && <DataQualityBar quality={data_quality} />}

      {/* ── Best choice highlight ──────────────────────────────────────── */}
      {best_choice && (
        <div style={{
          padding: '.75rem 1rem',
          background: 'rgba(251,191,36,.06)',
          border: '1px solid rgba(251,191,36,.2)',
          borderRadius: '8px',
        }}>
          <SectionLabel>⭐ Top Recommendation</SectionLabel>
          <div style={{ fontWeight: 600, color: 'var(--color-text-primary)', fontSize: '.9rem' }}>
            {best_choice}
          </div>
        </div>
      )}

      {/* ── Budget + Fraud + Compliance Grid ───────────────────────────── */}
      {(budget || fraud || compliance) && (
        <div style={{
          display: 'grid',
          gridTemplateColumns: budget && fraud ? '1fr 1fr' : '1fr',
          gap: '.75rem',
        }}>
          {budget && <BudgetPanel budget={budget} />}
          {fraud && <FraudPanel fraud={fraud} />}
          {compliance && <CompliancePanel compliance={compliance} />}
        </div>
      )}

      {/* ── AI Explanation ─────────────────────────────────────────────── */}
      {summaryText && (
        <div>
          <SectionLabel>🧠 AI Explanation</SectionLabel>
          <p style={{
            fontSize: '.87rem', color: 'var(--color-text-secondary)',
            lineHeight: 1.65, margin: 0,
          }}>
            {summaryText}
          </p>
        </div>
      )}

      {/* ── Product options ────────────────────────────────────────────── */}
      {productList.length > 0 && (
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '.5rem', marginBottom: '.5rem' }}>
            <SectionLabel>📦 Options Found ({productList.length})</SectionLabel>
            <button
              onClick={() => setShowProducts(p => !p)}
              style={{
                marginLeft: 'auto', fontSize: '.65rem', background: 'transparent',
                border: '1px solid rgba(255,255,255,.12)', borderRadius: '4px',
                color: 'var(--color-text-muted)', padding: '.1rem .4rem',
                cursor: 'pointer',
              }}
            >
              {showProducts ? 'Hide' : 'Show'}
            </button>
          </div>
          {showProducts && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '.35rem' }}>
              {productList.map((item, i) => (
                <ProductCard key={i} item={item} index={i} />
              ))}
            </div>
          )}
        </div>
      )}

      {/* ── Sources (legacy Phase 1 support) ───────────────────────────── */}
      {sources_used.length > 0 && (
        <div>
          <SectionLabel>🔗 Sources</SectionLabel>
          <ul style={{ listStyle: 'none', margin: 0, padding: 0, display: 'flex', flexDirection: 'column', gap: '.2rem' }}>
            {sources_used.slice(0, 5).map((url, i) => (
              <li key={i}>
                <a href={url} target="_blank" rel="noopener noreferrer"
                  style={{
                    fontSize: '.72rem', color: 'var(--color-accent-2)',
                    textDecoration: 'none', display: 'block',
                    overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap',
                  }}>
                  {url}
                </a>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}
