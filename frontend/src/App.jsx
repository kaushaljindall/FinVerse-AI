/**
 * App.jsx — Phase 7 Root Component
 * Full multi-page router with NavRail
 */

import React, { useEffect } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { useWebSocket } from './hooks/useWebSocket'
import { useStreamStore } from './store/streamStore'
import { useAuthStore } from './store/authStore'
import { AuthScreen } from './components/AuthScreen'
import { OnboardingModal } from './components/OnboardingModal'
import { NavRail } from './components/NavRail'
import { DashboardPage } from './pages/DashboardPage'
import { ProfileInsightPage } from './pages/ProfileInsightPage'
import { TransactionPage } from './pages/TransactionPage'
import { WishlistPage } from './pages/WishlistPage'
import { AssistantWidget } from './components/AssistantWidget'
import { motion, AnimatePresence } from 'framer-motion'
import { LandingPage } from './pages/LandingPage'

function ConnectionBadge() {
  const status = useStreamStore((s) => s.status)
  return (
    <div className={`connection-badge ${status}`} role="status" aria-label={`WebSocket: ${status}`}>
      <span className={`badge-indicator ${status === 'connecting' ? 'pulsing' : ''}`} />
      {status === 'connected'    && 'Live'}
      {status === 'connecting'   && 'Connecting…'}
      {status === 'disconnected' && 'Offline'}
    </div>
  )
}

function AppShell() {
  const { sendQuery, connect } = useWebSocket()
  const { isAuthenticated, user, logout } = useAuthStore()

  useEffect(() => {
    if (isAuthenticated) connect()
  }, [isAuthenticated, connect])

  return (
    <div className="app-shell">
      <OnboardingModal />
      <AssistantWidget sendQuery={sendQuery} />

      <NavRail />
      
      <main className="main-content">
        <header className="app-header">
          <div className="header-brand">
            <img src="/logo.png" alt="FinVerse Logo" className="brand-logo" />
            <span className="brand-name">FinVerse AI</span>
            <span className="brand-version">v7</span>
          </div>
          <div className="header-controls">
            {user && <span style={{ color: '#94a3b8', fontSize: '0.82rem', fontWeight: 600 }}>{user.username}</span>}
            <ConnectionBadge />
            <button
              onClick={logout}
              style={{
                background: 'rgba(239,68,68,0.08)', color: '#ef4444',
                border: '1px solid rgba(239,68,68,0.2)', padding: '0.35rem 0.85rem',
                borderRadius: '8px', cursor: 'pointer', fontSize: '0.78rem', fontWeight: 700,
              }}
            >Logout</button>
          </div>
        </header>

        <div className="page-wrapper">
          <Routes>
            <Route path="/"             element={<DashboardPage    sendQuery={sendQuery} />} />
            <Route path="/profile"      element={<ProfileInsightPage />} />
            <Route path="/transactions" element={<TransactionPage />} />
            <Route path="/wishlist"     element={<WishlistPage />} />
            <Route path="*"             element={<Navigate to="/" replace />} />
          </Routes>
        </div>
      </main>
    </div>
  )
}

export default function App() {
  const { isAuthenticated, isChecking, checkAuth } = useAuthStore()
  const [showAuth, setShowAuth] = React.useState(false)

  useEffect(() => {
    checkAuth()
  }, [checkAuth])

  if (isChecking) {
    return (
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100vh', background: 'var(--color-bg)' }}>
        <div className="thinking-dots"><span /><span /><span /></div>
      </div>
    )
  }

  if (!isAuthenticated) {
    return (
      <AnimatePresence mode="wait">
        {!showAuth ? (
          <motion.div key="landing" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
            <LandingPage onGetStarted={() => setShowAuth(true)} />
          </motion.div>
        ) : (
          <motion.div key="auth" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
            <AuthScreen />
          </motion.div>
        )}
      </AnimatePresence>
    )
  }

  return (
    <BrowserRouter>
      <AppShell />
    </BrowserRouter>
  )
}
