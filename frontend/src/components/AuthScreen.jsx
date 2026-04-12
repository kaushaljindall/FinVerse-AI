import React, { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { useAuthStore } from '../store/authStore'

export function AuthScreen() {
  const [isLogin, setIsLogin] = useState(true)
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const { setToken, checkAuth } = useAuthStore()

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setIsLoading(true)

    const endpoint = isLogin ? '/auth/login' : '/auth/signup'
    try {
      const res = await fetch(`http://127.0.0.1:8000${endpoint}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, password })
      })
      
      const data = await res.json()
      if (!res.ok) throw new Error(data.detail || "Authentication Failed")

      setToken(data.access_token)
      await checkAuth()
    } catch (err) {
      setError(err.message)
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div style={{ 
      minHeight: '100vh', 
      width: '100%', 
      background: 'white',
      display: 'flex', 
      alignItems: 'center', 
      justifyContent: 'center',
      padding: '2rem',
      position: 'relative',
      overflow: 'hidden'
    }}>
      {/* ── Background Orbs ── */}
      <div className="floating-orb" style={{ width: '600px', height: '600px', background: 'rgba(52, 211, 153, 0.2)', top: '-10%', left: '-5%' }} />
      <div className="floating-orb" style={{ width: '500px', height: '500px', background: 'rgba(34, 197, 94, 0.15)', bottom: '-10%', right: '-5%', animationDelay: '-5s' }} />
      <div className="floating-orb" style={{ width: '300px', height: '300px', background: 'rgba(16, 185, 129, 0.1)', top: '40%', right: '10%', animationDelay: '-10s' }} />

      <motion.div 
        initial={{ opacity: 0, y: 20, scale: 0.98 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        transition={{ duration: 0.5, ease: [0.22, 1, 0.36, 1] }}
        style={{
          width: '100%',
          maxWidth: '440px',
          background: 'rgba(255, 255, 255, 0.8)',
          backdropFilter: 'blur(32px)',
          WebkitBackdropFilter: 'blur(32px)',
          border: '1px solid rgba(22, 163, 74, 0.12)',
          borderRadius: '32px',
          padding: '3rem',
          boxShadow: '0 25px 60px -15px rgba(0, 0, 0, 0.05), 0 0 1px rgba(22, 163, 74, 0.2)',
          position: 'relative',
          zIndex: 10
        }}
      >
        <div style={{ textAlign: 'center', marginBottom: '2.5rem' }}>
          <motion.img 
            initial={{ scale: 0.8, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            transition={{ delay: 0.2 }}
            src="/logo.png" 
            alt="Logo" 
            style={{ width: '64px', height: '64px', marginBottom: '1.25rem', borderRadius: '16px', boxShadow: '0 10px 20px rgba(34, 197, 94, 0.2)' }} 
          />
          <h1 style={{ 
            fontSize: '1.75rem', 
            fontWeight: 800, 
            letterSpacing: '-0.03em',
            background: 'var(--brand-gradient)',
            WebkitBackgroundClip: 'text',
            WebkitTextFillColor: 'transparent',
            marginBottom: '0.5rem'
          }}>
            {isLogin ? 'Welcome Back' : 'Join FinVerse'}
          </h1>
          <p style={{ color: 'var(--color-text-muted)', fontSize: '0.9rem' }}>
            {isLogin ? 'Enter your details to access your vault.' : 'Start your smart financial journey today.'}
          </p>
        </div>

        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
            <label style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--color-text-secondary)', marginLeft: '0.25rem', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
              Username
            </label>
            <input 
              type="text" 
              value={username}
              onChange={e => setUsername(e.target.value)}
              placeholder="e.g. Satoshi_99"
              required
              style={{
                width: '100%',
                padding: '1rem 1.25rem',
                background: 'white',
                border: '1px solid rgba(22, 163, 74, 0.15)',
                borderRadius: '14px',
                fontSize: '0.95rem',
                color: 'var(--color-text-primary)',
                outline: 'none',
                transition: 'all 0.2s',
                boxShadow: '0 2px 4px rgba(0,0,0,0.02)'
              }}
              onFocus={(e) => {
                e.target.style.borderColor = 'var(--color-accent)';
                e.target.style.boxShadow = '0 0 0 4px rgba(22, 163, 74, 0.1)';
              }}
              onBlur={(e) => {
                e.target.style.borderColor = 'rgba(22, 163, 74, 0.15)';
                e.target.style.boxShadow = '0 2px 4px rgba(0,0,0,0.02)';
              }}
            />
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
            <label style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--color-text-secondary)', marginLeft: '0.25rem', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
              Password
            </label>
            <input 
              type="password" 
              value={password}
              onChange={e => setPassword(e.target.value)}
              placeholder="••••••••"
              required
              style={{
                width: '100%',
                padding: '1rem 1.25rem',
                background: 'white',
                border: '1px solid rgba(22, 163, 74, 0.15)',
                borderRadius: '14px',
                fontSize: '0.95rem',
                color: 'var(--color-text-primary)',
                outline: 'none',
                transition: 'all 0.2s',
                boxShadow: '0 2px 4px rgba(0,0,0,0.02)'
              }}
              onFocus={(e) => {
                e.target.style.borderColor = 'var(--color-accent)';
                e.target.style.boxShadow = '0 0 0 4px rgba(22, 163, 74, 0.1)';
              }}
              onBlur={(e) => {
                e.target.style.borderColor = 'rgba(22, 163, 74, 0.15)';
                e.target.style.boxShadow = '0 2px 4px rgba(0,0,0,0.02)';
              }}
            />
          </div>

          <AnimatePresence>
            {error && (
              <motion.div 
                initial={{ opacity: 0, height: 0 }} 
                animate={{ opacity: 1, height: 'auto' }} 
                exit={{ opacity: 0, height: 0 }}
                style={{ 
                  color: '#ef4444', 
                  fontSize: '0.82rem', 
                  background: 'rgba(239, 68, 68, 0.05)', 
                  padding: '0.75rem', 
                  borderRadius: '10px',
                  border: '1px solid rgba(239, 68, 68, 0.1)'
                }}
              >
                ⚠️ {error}
              </motion.div>
            )}
          </AnimatePresence>

          <motion.button 
            type="submit" 
            disabled={isLoading}
            whileHover={{ scale: 1.02, translateY: -2 }}
            whileTap={{ scale: 0.98 }}
            style={{
              width: '100%',
              padding: '1.1rem',
              borderRadius: '16px',
              background: 'var(--brand-gradient)',
              color: 'white',
              border: 'none',
              fontSize: '1rem',
              fontWeight: 700,
              cursor: isLoading ? 'not-allowed' : 'pointer',
              boxShadow: '0 10px 25px -5px rgba(22, 163, 74, 0.3)',
              marginTop: '0.5rem',
              position: 'relative',
              overflow: 'hidden'
            }}
          >
            {isLoading ? 'Decrypting...' : (isLogin ? 'Sign In' : 'Create Account')}
            {isLoading && (
              <motion.div 
                style={{ position: 'absolute', bottom: 0, left: 0, height: '3px', background: 'rgba(255,255,255,0.4)' }}
                animate={{ width: ['0%', '100%'] }}
                transition={{ duration: 1.5, repeat: Infinity }}
              />
            )}
          </motion.button>
        </form>

        <div style={{ textAlign: 'center', marginTop: '2rem', fontSize: '0.88rem', color: 'var(--color-text-muted)' }}>
          {isLogin ? "New to FinVerse?" : "Already have an account?"}
          <button 
            type="button"
            onClick={() => { setIsLogin(!isLogin); setError(''); }}
            style={{ 
              background: 'none', 
              border: 'none', 
              color: 'var(--color-accent)', 
              cursor: 'pointer', 
              marginLeft: '0.5rem', 
              fontWeight: 800,
              textDecoration: 'underline'
            }}
          >
            {isLogin ? 'Sign Up' : 'Log In'}
          </button>
        </div>
      </motion.div>

      {/* ── Footer Link ── */}
      <div style={{ position: 'absolute', bottom: '2rem', color: 'var(--color-text-muted)', fontSize: '0.75rem', fontWeight: 600, letterSpacing: '0.05em' }}>
        SECURED BY FINVERSE INTELLIGENCE NETWORK
      </div>
    </div>
  )
}
