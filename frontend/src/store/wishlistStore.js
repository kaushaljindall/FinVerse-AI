import { create } from 'zustand'

const API = 'http://127.0.0.1:8000'

export const useWishlistStore = create((set, get) => ({
  items: [],
  isLoading: false,

  fetchWishlist: async (token) => {
    if (!token) return
    set({ isLoading: true })
    try {
      const res = await fetch(`${API}/wishlist/`, {
        headers: { 'Authorization': `Bearer ${token}` }
      })
      const data = await res.json()
      set({ items: data.items || [], isLoading: false })
    } catch (e) {
      console.error('Wishlist fetch failed:', e)
      set({ isLoading: false })
    }
  },

  addItem: async (token, itemData) => {
    try {
      const res = await fetch(`${API}/wishlist/add`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify(itemData)
      })
      const data = await res.json()
      if (data.success) {
        set(state => ({ items: [data.item, ...state.items] }))
        return data.item
      }
      return null
    } catch (e) {
      console.error('Add wishlist item failed:', e)
      return null
    }
  },

  updateItem: async (token, itemId, updates) => {
    try {
      const res = await fetch(`${API}/wishlist/${itemId}`, {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify(updates)
      })
      const data = await res.json()
      if (data.success) {
        set(state => ({
          items: state.items.map(i => i.id === itemId ? data.item : i)
        }))
      }
    } catch (e) {
      console.error('Update wishlist item failed:', e)
    }
  },

  deleteItem: async (token, itemId) => {
    try {
      await fetch(`${API}/wishlist/${itemId}`, {
        method: 'DELETE',
        headers: { 'Authorization': `Bearer ${token}` }
      })
      set(state => ({ items: state.items.filter(i => i.id !== itemId) }))
    } catch (e) {
      console.error('Delete wishlist item failed:', e)
    }
  },
}))
