import React from 'react'
import { motion } from 'framer-motion'

export function LandingPage({ onGetStarted }) {
  const FADE_UP = {
    initial: { opacity: 0, y: 30 },
    whileInView: { opacity: 1, y: 0 },
    viewport: { once: true }
  }

  return (
    <div style={{ background: '#ffffff', minHeight: '100vh', width: '100%', fontFamily: 'var(--font-sans)', overflowX: 'hidden' }}>
      {/* ── Background Decoration ── */}
      <div className="floating-orb" style={{ width: '800px', height: '800px', background: 'rgba(52, 211, 153, 0.12)', top: '-20%', left: '-10%' }} />
      <div className="floating-orb" style={{ width: '600px', height: '600px', background: 'rgba(34, 197, 94, 0.08)', bottom: '-10%', right: '-10%', animationDelay: '-5s' }} />

      {/* ── Nav ── */}
      <nav style={{ 
        position: 'fixed', top: 0, left: 0, right: 0, height: '80px', 
        display: 'flex', alignItems: 'center', justifyContent: 'space-between', 
        padding: '0 10%', zIndex: 100, backdropFilter: 'blur(20px)', borderBottom: '1px solid rgba(22, 163, 74, 0.05)'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
          <img src="/logo.png" alt="Logo" style={{ width: '40px', height: '40px', borderRadius: '10px' }} />
          <span style={{ fontWeight: 800, fontSize: '1.25rem', background: 'var(--brand-gradient)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent', letterSpacing: '-0.02em' }}>FinVerse AI</span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '2.5rem' }}>
          {['Features', 'Intelligence', 'Security'].map(item => (
            <a key={item} href={`#${item.toLowerCase()}`} style={{ fontSize: '0.9rem', fontWeight: 600, color: 'var(--color-text-muted)', textDecoration: 'none', transition: '0.2s' }}>{item}</a>
          ))}
          <button 
            onClick={onGetStarted}
            style={{ 
              padding: '0.65rem 1.5rem', borderRadius: '12px', background: 'var(--brand-gradient)', 
              color: 'white', border: 'none', fontWeight: 700, cursor: 'pointer',
              boxShadow: '0 8px 20px rgba(22, 163, 74, 0.2)'
            }}
          >
            Sign In
          </button>
        </div>
      </nav>

      {/* ── Hero Section ── */}
      <section style={{ position: 'relative', paddingTop: '160px', paddingBottom: '100px', textAlign: 'center', px: '10%' }}>
        <motion.div 
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.8 }}
        >
          <span style={{ 
            display: 'inline-block', padding: '0.5rem 1.25rem', borderRadius: '999px', 
            background: 'rgba(22, 163, 74, 0.08)', color: 'var(--color-accent)', 
            fontSize: '0.75rem', fontWeight: 800, textTransform: 'uppercase', letterSpacing: '0.1em',
            marginBottom: '1.5rem', border: '1px solid rgba(22, 163, 74, 0.15)'
          }}>
            Financial Reasoning Powered by AI
          </span>
          <h1 style={{ 
            fontSize: 'clamp(3rem, 6vw, 5rem)', fontWeight: 900, lineHeight: 1.1, 
            letterSpacing: '-0.04em', color: 'var(--color-text-primary)', maxWidth: '900px', margin: '0 auto 2rem'
          }}>
            Master your wealth <br/>with <span style={{ background: 'var(--brand-gradient)', WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent' }}>Multi-Agent Intelligence</span>
          </h1>
          <p style={{ fontSize: '1.2rem', color: 'var(--color-text-muted)', maxWidth: '600px', margin: '0 auto 2.5rem', lineHeight: 1.6 }}>
            The world's first proactive financial assistant that doesn't just track your money—it thinks, plans, and negotiates for you.
          </p>
          <div style={{ display: 'flex', gap: '1rem', justifyContent: 'center' }}>
            <motion.button 
              whileHover={{ scale: 1.05, translateY: -3 }}
              whileTap={{ scale: 0.95 }}
              onClick={onGetStarted}
              style={{ padding: '1.25rem 3rem', borderRadius: '18px', background: 'var(--brand-gradient)', color: 'white', border: 'none', fontSize: '1.1rem', fontWeight: 700, cursor: 'pointer', boxShadow: '0 20px 40px rgba(22, 163, 74, 0.25)' }}
            >
              Get Started for Free
            </motion.button>
            <button style={{ padding: '1.25rem 2.5rem', borderRadius: '18px', background: 'white', color: 'var(--color-text-primary)', border: '1px solid rgba(0,0,0,0.08)', fontSize: '1.1rem', fontWeight: 700, cursor: 'pointer' }}>
              Watch Demo
            </button>
          </div>
        </motion.div>

        {/* ── Mock Dashboard Preview ── */}
        <motion.div 
          id="intelligence"
          initial={{ opacity: 0, y: 100 }}
          whileInView={{ opacity: 1, y: 0 }}
          transition={{ duration: 1, delay: 0.2 }}
          viewport={{ once: true }}
          style={{ 
            marginTop: '100px', maxWidth: '1200px', margin: '100px auto 0',
            padding: '1.5rem', background: 'rgba(255,255,255,0.6)', backdropFilter: 'blur(20px)',
            borderRadius: '40px', border: '1px solid rgba(22, 163, 74, 0.1)',
            boxShadow: '0 50px 100px -20px rgba(0,0,0,0.1)'
          }}
        >
          <img 
            src="https://images.unsplash.com/photo-1611974717514-998df961958b?auto=format&fit=crop&q=80&w=2400" 
            alt="Dashboard Preview" 
            style={{ width: '100%', borderRadius: '28px', display: 'block', filter: 'hue-rotate(60deg) saturate(1.2)' }} 
          />
        </motion.div>
      </section>

      {/* ── Features Section ── */}
      <section id="features" style={{ padding: '100px 10%', position: 'relative' }}>
        <div style={{ textAlign: 'center', marginBottom: '80px' }}>
          <h2 style={{ fontSize: '2.5rem', fontWeight: 900, letterSpacing: '-0.02em', color: 'var(--color-text-primary)' }}>Engineered for Total Control</h2>
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '2rem' }}>
          {[
            { title: 'Multi-Agent Pipeline', desc: 'Specialized AI agents collabrate to audit your transactions against RAG-sourced market data.', icon: '🤖' },
            { title: 'Global RAG Engine', desc: 'Real-time retrieval of financial compliance and price data to ground every AI decision.', icon: '⚡' },
            { title: 'Proactive Alerts', desc: 'Predictive analytics that warn you about overspending BEFORE you swipe your card.', icon: '🔔' },
            { title: 'Bento Intelligence', desc: 'A clean, floating modular interface that highlights only what matters for your net worth.', icon: '🧩' },
          ].map((f, i) => (
            <motion.div 
              key={i} {...FADE_UP} transition={{ delay: i * 0.1 }}
              style={{ padding: '2.5rem', borderRadius: '32px', background: 'white', border: '1px solid rgba(22, 163, 74, 0.08)', boxShadow: '0 10px 30px rgba(0,0,0,0.02)' }}
            >
              <div style={{ fontSize: '2.5rem', marginBottom: '1.5rem' }}>{f.icon}</div>
              <h3 style={{ fontSize: '1.25rem', fontWeight: 800, marginBottom: '1rem', color: 'var(--color-text-primary)' }}>{f.title}</h3>
              <p style={{ color: 'var(--color-text-muted)', lineHeight: 1.6 }}>{f.desc}</p>
            </motion.div>
          ))}
        </div>
      </section>

      {/* ── Security Banner ── */}
      <section id="security" style={{ padding: '80px 10%' }}>
        <div style={{ 
          background: 'var(--brand-gradient)', borderRadius: '40px', padding: '5rem', textAlign: 'center', 
          boxShadow: '0 30px 60px rgba(34, 197, 94, 0.3)', position: 'relative', overflow: 'hidden'
        }}>
          <div className="floating-orb" style={{ width: '400px', height: '400px', background: 'rgba(255,255,255,0.15)', top: '-50%', left: '-20%' }} />
          <h2 style={{ color: 'white', fontSize: '3rem', fontWeight: 900, marginBottom: '1.5rem', position: 'relative' }}>Bank-Grade Security. <br/>AI-Grade Privacy.</h2>
          <p style={{ color: 'rgba(255,255,255,0.8)', fontSize: '1.1rem', maxWidth: '600px', margin: '0 auto 2.5rem', position: 'relative' }}>
            Your data is encrypted end-to-end and never sold. Our agents work exclusively for you, ensuring your wealth stays private.
          </p>
          <motion.button 
            whileHover={{ scale: 1.05 }}
            onClick={onGetStarted}
            style={{ 
              padding: '1.25rem 3.5rem', borderRadius: '20px', background: 'white', 
              color: 'var(--color-accent)', border: 'none', fontSize: '1.1rem', 
              fontWeight: 800, cursor: 'pointer', position: 'relative'
            }}
          >
            Start Your Journey
          </motion.button>
        </div>
      </section>

      {/* ── Footer ── */}
      <footer style={{ padding: '100px 10% 50px', borderTop: '1px solid rgba(22, 163, 74, 0.05)', color: 'var(--color-text-muted)' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', flexWrap: 'wrap', gap: '3rem' }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '1.5rem' }}>
              <img src="/logo.png" alt="Logo" style={{ width: '32px', height: '32px' }} />
              <span style={{ fontWeight: 800, color: 'var(--color-text-primary)' }}>FinVerse AI</span>
            </div>
            <p style={{ maxWidth: '300px', fontSize: '0.85rem' }}>Evolving personal finance through decentralized multi-agent reasoning systems.</p>
          </div>
          <div style={{ display: 'flex', gap: '5rem' }}>
            {['Product', 'Company', 'Legal'].map(col => (
              <div key={col}>
                <h4 style={{ fontWeight: 700, color: 'var(--color-text-primary)', marginBottom: '1.5rem', fontSize: '0.9rem' }}>{col}</h4>
                <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem', fontSize: '0.85rem' }}>
                  <span>{col} Link 1</span>
                  <span>{col} Link 2</span>
                  <span>{col} Link 3</span>
                </div>
              </div>
            ))}
          </div>
        </div>
        <div style={{ marginTop: '80px', textAlign: 'center', fontSize: '0.75rem', opacity: 0.6 }}>
          © 2026 FinVerse Systems Corp. Built for the future of wealth.
        </div>
      </footer>
    </div>
  )
}
