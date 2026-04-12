/**
 * components/NavRail.jsx — Left navigation rail
 * Minimalist text-based navigation
 */

import React from 'react'
import { NavLink } from 'react-router-dom'
import { useStreamStore } from '../store/streamStore'

const NAV_ITEMS = [
  { to: '/',             label: 'INTEL',    id: 'nav-dashboard'   },
  { to: '/profile',      label: 'USER',     id: 'nav-profile'     },
  { to: '/transactions', label: 'HISTORY',  id: 'nav-transactions'},
  { to: '/wishlist',     label: 'FUTURE',   id: 'nav-wishlist'    },
]

export function NavRail() {
  const status = useStreamStore(s => s.status)

  return (
    <nav className="nav-rail" aria-label="Main navigation" style={{ width: '80px', paddingTop: '2rem' }}>
      {/* Brand */}
      <div className="nav-brand" style={{ marginBottom: '3rem' }}>
        <img src="/logo.png" alt="Logo" style={{ width: '32px', height: '32px', borderRadius: '8px', filter: 'grayscale(1) brightness(0.8)' }} />
      </div>

      {/* Nav items */}
      <div className="nav-items" style={{ gap: '2rem' }}>
        {NAV_ITEMS.map(item => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === '/'}
            id={item.id}
            className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
            style={{ 
              display: 'flex', 
              flexDirection: 'column', 
              alignItems: 'center', 
              textDecoration: 'none',
              height: 'auto',
              padding: '0'
            }}
          >
            <span style={{ 
              fontSize: '0.6rem', 
              fontWeight: 900, 
              letterSpacing: '0.15em', 
              writingMode: 'vertical-rl', 
              textTransform: 'uppercase',
              transform: 'rotate(180deg)',
              color: 'inherit',
              transition: 'all 0.2s'
            }}>
              {item.label}
            </span>
            <div className="active-dot" style={{ 
              width: '4px', height: '4px', borderRadius: '50%', background: 'currentColor', 
              marginTop: '0.75rem', opacity: 0, transition: 'all 0.2s' 
            }} />
          </NavLink>
        ))}
      </div>

      {/* Connection indicator */}
      <div style={{ marginTop: 'auto', paddingBottom: '2.5rem' }}>
        <div style={{
          width: '6px', height: '6px', borderRadius: '50%',
          background: status === 'connected' ? 'var(--color-success)' : status === 'connecting' ? 'var(--color-warning)' : 'var(--color-danger)',
          boxShadow: status === 'connected' ? '0 0 10px var(--color-success)' : 'none',
        }} />
      </div>
    </nav>
  )
}
