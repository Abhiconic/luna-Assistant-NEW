import { create } from 'zustand'
import { persist } from 'zustand/middleware'

type UIStore = {
  sidebarOpen: boolean
  isListening: boolean
  isThinking: boolean
  backendStatus: 'starting' | 'ready' | 'error' | 'unknown'
  activeModal: string | null
  searchQuery: string

  // Actions
  toggleSidebar: () => void
  setSidebarOpen: (open: boolean) => void
  setIsListening: (v: boolean) => void
  setIsThinking: (v: boolean) => void
  setBackendStatus: (status: 'starting' | 'ready' | 'error') => void
  openModal: (name: string) => void
  closeModal: () => void
  setSearchQuery: (q: string) => void
}

export const useUIStore = create<UIStore>()(
  persist(
    (set) => ({
      sidebarOpen: true,
      isListening: false,
      isThinking: false,
      backendStatus: 'unknown',
      activeModal: null,
      searchQuery: '',

      toggleSidebar: () => set((s) => ({ sidebarOpen: !s.sidebarOpen })),
      setSidebarOpen: (open) => set({ sidebarOpen: open }),
      setIsListening: (v) => set({ isListening: v }),
      setIsThinking: (v) => set({ isThinking: v }),
      setBackendStatus: (status) => set({ backendStatus: status }),
      openModal: (name) => set({ activeModal: name }),
      closeModal: () => set({ activeModal: null }),
      setSearchQuery: (q) => set({ searchQuery: q }),
    }),
    {
      name: 'luna-ui-store',
      partialize: (s) => ({ sidebarOpen: s.sidebarOpen }),
    }
  )
)
