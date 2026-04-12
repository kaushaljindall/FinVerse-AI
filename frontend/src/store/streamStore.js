/**
 * store/streamStore.js  —  Phase 5 Zustand store
 *
 * New in Phase 5:
 *  - behavior agent step + metadata
 *  - proactiveAlerts  (from pre-run memory load)
 *  - userMemory       (profile/pattern snapshot)
 *  - personalized_explanation  (separate from generic explanation)
 */

import { create } from 'zustand'

const AGENT_STEPS = [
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

export const AGENT_META = {
  user_memory:  { icon: '🧠', label: 'Memory Load',    color: '#c084fc' },
  orchestrating:{ icon: '🎯', label: 'Orchestrator',   color: '#a78bfa' },
  searching:    { icon: '🔎', label: 'Search Agent',   color: '#60a5fa' },
  budget:       { icon: '💰', label: 'Budget Agent',   color: '#34d399' },
  fraud:        { icon: '🚨', label: 'Fraud Agent',    color: '#f87171' },
  compliance:   { icon: '🛡️', label: 'Compliance',     color: '#fb923c' },
  behavior:     { icon: '📊', label: 'Behavior Agent', color: '#e879f9' },
  explanation:  { icon: '✍️', label: 'Explanation',    color: '#fbbf24' },
  final:        { icon: '✅', label: 'Final',          color: '#34d399' },
  planning:     { icon: '📋', label: 'Planning',       color: '#94a3b8' },
  processing:   { icon: '⚙️', label: 'Processing',     color: '#94a3b8' },
  parallel:     { icon: '⚡', label: 'Parallel Run',   color: '#c084fc' },
  proactive_alert: { icon: '⚡', label: 'Proactive',  color: '#fbbf24' },
}

export const useStreamStore = create((set, get) => ({
  // ── Connection ─────────────────────────────────────────────────────────────
  status: 'disconnected',
  setStatus: (status) => set({ status }),

  // ── Events ─────────────────────────────────────────────────────────────────
  events: [],
  addEvent: (event) =>
    set((state) => {
      const step = event.step ?? null

      // Per-agent status tracking
      const agentStatuses = { ...state.agentStatuses }
      if (step && AGENT_META[step]) {
        if (event.event === 'thinking') agentStatuses[step] = 'running'
        else if (event.event === 'result') agentStatuses[step] = 'done'
        else if (event.event === 'error') agentStatuses[step] = 'error'
        else if (event.event === 'action') {
          if (!agentStatuses[step]) agentStatuses[step] = 'running'
        }
      }

      // Extract structured result
      let structuredResult = state.structuredResult
      if (event.event === 'complete' && event.data?.structured_output) {
        structuredResult = event.data.structured_output
      }
      if (event.event === 'result' && event.step === 'final' && event.data) {
        structuredResult = event.data
      }

      // Extract proactive alerts from user_memory step
      let proactiveAlerts = state.proactiveAlerts
      if (event.step === 'proactive_alert' && event.data) {
        proactiveAlerts = [...proactiveAlerts, event.data]
      }
      if (
        event.step === 'user_memory' &&
        event.event === 'action' &&
        event.data?.proactive_alerts
      ) {
        proactiveAlerts = event.data.proactive_alerts
      }

      // Extract user memory behavior patterns
      let userMemory = state.userMemory
      if (event.step === 'user_memory' && event.data?.behavior_patterns) {
        userMemory = event.data
      }

      // Extract behavior output
      let behaviorData = state.behaviorData
      if (event.step === 'behavior' && event.event === 'result' && event.data) {
        behaviorData = event.data
      }

      return {
        events: [...state.events, { ...event, _id: crypto.randomUUID() }],
        completedSteps: step
          ? [...new Set([...state.completedSteps, step])]
          : state.completedSteps,
        activeStep: step ?? state.activeStep,
        agentStatuses,
        structuredResult,
        proactiveAlerts,
        userMemory,
        behaviorData,
      }
    }),

  clearEvents: () =>
    set({
      events: [],
      completedSteps: [],
      activeStep: null,
      agentStatuses: {},
      structuredResult: null,
      proactiveAlerts: [],
      userMemory: null,
      behaviorData: null,
    }),

  // ── Run metadata ───────────────────────────────────────────────────────────
  isRunning: false,
  setRunning: (isRunning) => set({ isRunning }),
  completedSteps: [],
  activeStep: null,
  agentStatuses: {},

  // ── Results ────────────────────────────────────────────────────────────────
  structuredResult: null,
  proactiveAlerts: [],
  userMemory: null,
  behaviorData: null,

  resetRun: () =>
    set({
      events: [],
      completedSteps: [],
      activeStep: null,
      isRunning: false,
      agentStatuses: {},
      structuredResult: null,
      proactiveAlerts: [],
      userMemory: null,
      behaviorData: null,
    }),

  // ── Derived ────────────────────────────────────────────────────────────────
  steps: AGENT_STEPS,
  eventCount: () => get().events.length,
}))
