/**
 * components/NavRail.jsx — Left navigation rail
 *
 * Icon-based navigation with active route highlighting.
 */

import React from 'react'
import { NavLink } from 'react-router-dom'
import { useStreamStore } from '../store/streamStore'

const NAV_ITEMS = [
  { to: '/',             icon: '📊', label: 'Dashboard',   id: 'nav-dashboard'   },
  { to: '/profile',      icon: '🧠', label: 'Profile',     id: 'nav-profile'     },
  { to: '/assistant',    icon: '🤖', label: 'Assistant',   id: 'nav-assistant'   },
  { to: '/transactions', icon: '📡', label: 'Transactions',id: 'nav-transactions'},
  { to: '/wishlist',     icon: '⭐', label: 'Future Buys', id: 'nav-wishlist'    },
]

export function NavRail() {
  const status = useStreamStore(s => s.status)

  return (
    <nav className="nav-rail" aria-label="Main navigation">
      {/* Brand */}
      <div className="nav-brand">
        <div className="brand-logo">🧠</div>
      </div>

      {/* Nav items */}
      <div className="nav-items">
        {NAV_ITEMS.map(item => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === '/'}
            id={item.id}
            title={item.label}
            className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
          >
            <span className="nav-icon">{item.icon}</span>
            <span className="nav-label">{item.label}</span>
          </NavLink>
        ))}
      </div>

      {/* Connection dot at bottom */}
      <div style={{ marginTop: 'auto', paddingBottom: '1rem', display: 'flex', justifyContent: 'center' }}>
        <div title={`WebSocket: ${status}`} style={{
          width: '8px', height: '8px', borderRadius: '50%',
          background: status === 'connected' ? 'var(--color-success)' : status === 'connecting' ? 'var(--color-warning)' : 'var(--color-danger)',
          boxShadow: status === 'connected' ? '0 0 8px var(--color-success)' : 'none',
        }} />
      </div>
    </nav>
  )
}
