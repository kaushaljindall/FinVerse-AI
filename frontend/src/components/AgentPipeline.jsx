/**
 * components/AgentPipeline.jsx  —  Phase 5
 *
 * Vertical pipeline showing each agent's live status.
 * Agents animate in as they become active.
 * Shows an execution timeline on the left.
 */

import React from 'react'
import { motion } from 'framer-motion'
import { useStreamStore, AGENT_META } from '../store/streamStore'

const ORDERED_STEPS = [
  'user_memory',
  'orchestrating',
  'searching',
  'budget',
  'fraud',
  'compliance',
  'behavior',
  'explanation',
  'final',
]

const STATUS_ICON = {
  idle:    '○',
  running: '◉',
  done:    '✓',
  error:   '✗',
}

export function AgentPipeline() {
  const agentStatuses = useStreamStore((s) => s.agentStatuses)
  const activeStep    = useStreamStore((s) => s.activeStep)
  const isRunning     = useStreamStore((s) => s.isRunning)

  return (
    <div className="agent-pipeline">
      <div className="pipeline-title">Agent Pipeline</div>

      {ORDERED_STEPS.map((step, idx) => {
        const meta   = AGENT_META[step] ?? { icon: '⚡', label: step, color: '#94a3b8' }
        const status = agentStatuses[step] ?? 'idle'
        const isActive = activeStep === step && status === 'running'

        return (
          <motion.div
            key={step}
            className={`pipeline-step ${status}`}
            initial={{ opacity: 0, x: -8 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: idx * 0.04, duration: 0.25 }}
            style={status !== 'idle' ? { '--step-color': meta.color } : {}}
          >
            {/* Timeline connector */}
            {idx < ORDERED_STEPS.length - 1 && (
              <span
                style={{
                  position: 'absolute',
                  left: '1.1rem',
                  bottom: '-0.37rem',
                  width: '1px',
                  height: '0.37rem',
                  background: status === 'done'
                    ? 'rgba(52,211,153,0.3)'
                    : 'rgba(255,255,255,0.07)',
                  zIndex: 0,
                }}
              />
            )}

            <span className="step-icon">{meta.icon}</span>
            <span className="step-label">{meta.label}</span>

            <motion.span
              className="step-status"
              style={{
                color: status === 'done'    ? '#34d399'
                     : status === 'running' ? meta.color
                     : status === 'error'   ? '#f87171'
                     : 'transparent',
              }}
              animate={isActive ? { opacity: [1, 0.4, 1] } : { opacity: 1 }}
              transition={isActive ? { duration: 1.2, repeat: Infinity } : {}}
            >
              {STATUS_ICON[status]}
            </motion.span>
          </motion.div>
        )
      })}

      {!isRunning && Object.keys(agentStatuses).length === 0 && (
        <div style={{ padding: '0.5rem', fontSize: '0.68rem', color: 'var(--color-text-muted)', textAlign: 'center', marginTop: '0.5rem' }}>
          Waiting for query…
        </div>
      )}
    </div>
  )
}
