import { create } from 'zustand'

const API = 'http://localhost:8000'

export const useFinanceStore = create((set, get) => ({
  baseline: null,
  profileInsights: null,
  spendingGraph: null,
  cities: [],
  isLoadingBaseline: false,
  isLoadingInsights: false,
  isLoadingGraph: false,

  fetchCities: async () => {
    try {
      const res = await fetch(`${API}/finance/cities`)
      const data = await res.json()
      set({ cities: data.cities || [] })
    } catch (e) {
      console.warn('Failed to fetch cities:', e)
    }
  },

  computeBaseline: async (monthly_income, monthly_spend, city) => {
    set({ isLoadingBaseline: true })
    try {
      const res = await fetch(`${API}/finance/baseline`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ monthly_income, monthly_spend, city })
      })
      const data = await res.json()
      set({ baseline: data, isLoadingBaseline: false })
      return data
    } catch (e) {
      console.error('Baseline compute failed:', e)
      set({ isLoadingBaseline: false })
      return null
    }
  },

  fetchProfileInsights: async (token) => {
    if (!token) return
    set({ isLoadingInsights: true })
    try {
      const res = await fetch(`${API}/finance/profile-insights`, {
        headers: { 'Authorization': `Bearer ${token}` }
      })
      const data = await res.json()
      set({ profileInsights: data, isLoadingInsights: false })
      return data
    } catch (e) {
      console.error('Profile insights failed:', e)
      set({ isLoadingInsights: false })
      return null
    }
  },

  fetchSpendingGraph: async (token) => {
    if (!token) return
    set({ isLoadingGraph: true })
    try {
      const res = await fetch(`${API}/finance/spending-graph`, {
        headers: { 'Authorization': `Bearer ${token}` }
      })
      const data = await res.json()
      set({ spendingGraph: data, isLoadingGraph: false })
      return data
    } catch (e) {
      console.error('Spending graph failed:', e)
      set({ isLoadingGraph: false })
      return null
    }
  },
}))
