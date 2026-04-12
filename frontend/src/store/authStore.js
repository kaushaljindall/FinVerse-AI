import { create } from 'zustand'

export const useAuthStore = create((set, get) => ({
  token: localStorage.getItem('finverse_token') || null,
  user: null,
  isAuthenticated: !!localStorage.getItem('finverse_token'),
  isChecking: true,

  setToken: (token) => {
    localStorage.setItem('finverse_token', token)
    set({ token, isAuthenticated: true })
  },

  setUser: (user) => {
    set({ user, isChecking: false })
  },

  logout: () => {
    localStorage.removeItem('finverse_token')
    set({ token: null, user: null, isAuthenticated: false, isChecking: false })
  },

  checkAuth: async () => {
    const { token, logout, setUser } = get()
    if (!token) {
      set({ isChecking: false })
      return
    }

    try {
      const res = await fetch('http://127.0.0.1:8000/auth/me', {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      })
      if (!res.ok) throw new Error("Invalid token")
      const data = await res.json()
      setUser(data)
    } catch (err) {
      console.warn("Auth check failed:", err)
      logout()
    }
  }
}))
