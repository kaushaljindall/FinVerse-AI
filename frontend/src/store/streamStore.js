/**
 * store/streamStore.js
 *
 * Zustand store — single source of truth for all streaming state.
 *
 * Slices:
 *   connection: WebSocket status
 *   events:     ordered list of StreamEvent objects
 *   run:        current agent run metadata
 */

import { create } from 'zustand'

const AGENT_STEPS = ['planning', 'searching', 'processing', 'final']

export const useStreamStore = create((set, get) => ({
  // ── Connection ────────────────────────────────────────────────────────
  status: 'disconnected',  // 'connecting' | 'connected' | 'disconnected'
  setStatus: (status) => set({ status }),

  // ── Events ────────────────────────────────────────────────────────────
  events: [],
  addEvent: (event) =>
    set((state) => ({
      events: [...state.events, { ...event, _id: crypto.randomUUID() }],
      // Track completed steps
      completedSteps: event.step
        ? [...new Set([...state.completedSteps, event.step])]
        : state.completedSteps,
      activeStep: event.step ?? state.activeStep,
    })),
  clearEvents: () =>
    set({ events: [], completedSteps: [], activeStep: null, totalEvents: 0 }),

  // ── Run metadata ──────────────────────────────────────────────────────
  isRunning: false,
  setRunning: (isRunning) => set({ isRunning }),

  completedSteps: [],
  activeStep: null,

  // Reset ephemeral run state (keep events for review)
  resetRun: () =>
    set({
      events: [],
      completedSteps: [],
      activeStep: null,
      isRunning: false,
    }),

  // ── Derived / selectors ───────────────────────────────────────────────
  steps: AGENT_STEPS,
  eventCount: () => get().events.length,
}))
