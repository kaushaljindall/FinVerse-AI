/**
 * components/DecisionSidebar.jsx — Phase 5
 *
 * Tabbed right-hand sidebar displaying:
 *  - Decision (StructuredResult: Budget, Fraud, Compliance, Best Choice)
 *  - Profile & Behavior (User memory, spending trends, alerts)
 */

import React, { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { useStreamStore } from '../store/streamStore'
import { StructuredResult } from './StructuredResult'
import { BehaviorProfile } from './BehaviorProfile'

export function DecisionSidebar() {
  const [activeTab, setActiveTab] = useState('decision')
  
  const structuredResult = useStreamStore((s) => s.structuredResult)
  const isRunning = useStreamStore((s) => s.isRunning)
  
  return (
    <div className="sidebar">
      <div className="sidebar-tabs">
        <button
          className={`sidebar-tab ${activeTab === 'decision' ? 'active' : ''}`}
          onClick={() => setActiveTab('decision')}
        >
          Decision & Analysis
        </button>
        <button
          className={`sidebar-tab ${activeTab === 'profile' ? 'active' : ''}`}
          onClick={() => setActiveTab('profile')}
        >
          Profile & Behavior
        </button>
      </div>

      <div className="sidebar-content">
        <AnimatePresence mode="wait">
          {activeTab === 'decision' && (
            <motion.div
              key="decision"
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -10 }}
              transition={{ duration: 0.2 }}
              style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}
            >
              {isRunning && !structuredResult ? (
                <div className="shimmer" style={{ height: '300px', width: '100%' }} />
              ) : structuredResult ? (
                <StructuredResult data={structuredResult} />
              ) : (
                <div style={{ textAlign: 'center', color: 'var(--color-text-muted)', paddingTop: '2rem', fontSize: '0.8rem' }}>
                  Awaiting analysis...
                </div>
              )}
            </motion.div>
          )}

          {activeTab === 'profile' && (
            <motion.div
              key="profile"
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -10 }}
              transition={{ duration: 0.2 }}
            >
              <BehaviorProfile />
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  )
}
