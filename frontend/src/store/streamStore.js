/**
 * store/streamStore.js
 *
 * Phase 2 — Zustand store updated for multi-agent system.
 *
 * New additions:
 *  - Phase 2 agent steps: orchestrating, budget, fraud, explanation
 *  - structuredResult: final multi-agent decision payload
 *  - agentStatuses: live per-agent status tracking
 */

import { create } from 'zustand'

// All Phase 2 agent steps (in execution order)
const AGENT_STEPS = [
  'orchestrating',
  'searching',
  'budget',
  'fraud',
  'explanation',
  'final',
]

// Agent metadata for display
export const AGENT_META = {
  orchestrating: { icon: '🧠', label: 'Orchestrator',  color: '#a78bfa' },
  searching:     { icon: '🔎', label: 'Search Agent',  color: '#60a5fa' },
  budget:        { icon: '💰', label: 'Budget Agent',  color: '#34d399' },
  fraud:         { icon: '🚨', label: 'Fraud Agent',   color: '#f87171' },
  explanation:   { icon: '✍️', label: 'Explanation',   color: '#fbbf24' },
  final:         { icon: '✅', label: 'Final',         color: '#34d399' },
  planning:      { icon: '📋', label: 'Planning',      color: '#94a3b8' },
  processing:    { icon: '⚙️', label: 'Processing',    color: '#94a3b8' },
  parallel:      { icon: '⚡', label: 'Parallel Run',  color: '#c084fc' },
}

export const useStreamStore = create((set, get) => ({
  // ── Connection ──────────────────────────────────────────────────────────
  status: 'disconnected',  // 'connecting' | 'connected' | 'disconnected'
  setStatus: (status) => set({ status }),

  // ── Events ──────────────────────────────────────────────────────────────
  events: [],
  addEvent: (event) =>
    set((state) => {
      const step = event.step ?? null

      // Track per-agent status
      const agentStatuses = { ...state.agentStatuses }
      if (step && AGENT_META[step]) {
        if (event.event === 'thinking') agentStatuses[step] = 'running'
        else if (event.event === 'result') agentStatuses[step] = 'done'
        else if (event.event === 'error') agentStatuses[step] = 'error'
      }

      // Extract structuredResult from COMPLETE event
      let structuredResult = state.structuredResult
      if (event.event === 'complete' && event.data?.structured_output) {
        structuredResult = event.data.structured_output
      }
      // Also capture from result events that carry the final decision
      if (event.event === 'result' && event.step === 'final' && event.data) {
        structuredResult = event.data
      }

      return {
        events: [...state.events, { ...event, _id: crypto.randomUUID() }],
        completedSteps: step
          ? [...new Set([...state.completedSteps, step])]
          : state.completedSteps,
        activeStep: step ?? state.activeStep,
        agentStatuses,
        structuredResult,
      }
    }),
  clearEvents: () =>
    set({
      events: [],
      completedSteps: [],
      activeStep: null,
      agentStatuses: {},
      structuredResult: null,
    }),

  // ── Run metadata ─────────────────────────────────────────────────────────
  isRunning: false,
  setRunning: (isRunning) => set({ isRunning }),

  completedSteps: [],
  activeStep: null,

  // Per-agent status: { orchestrating: 'running'|'done'|'error', ... }
  agentStatuses: {},

  // Final structured output from Explanation Agent
  structuredResult: null,

  // Reset ephemeral run state (keep nothing between queries)
  resetRun: () =>
    set({
      events: [],
      completedSteps: [],
      activeStep: null,
      isRunning: false,
      agentStatuses: {},
      structuredResult: null,
    }),

  // ── Derived ──────────────────────────────────────────────────────────────
  steps: AGENT_STEPS,
  eventCount: () => get().events.length,
}))
