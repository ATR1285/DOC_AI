import { create } from 'zustand'
import { persist } from 'zustand/middleware'

interface AuthUser {
  user_id: string
  email: string
  full_name: string
  role: string
}

interface AppState {
  // Auth
  token: string | null
  user: AuthUser | null
  isAuthenticated: boolean

  // Documents
  documents: any[]
  selectedDocId: string | null
  queueCount: number

  // UI
  sidebarOpen: boolean
  activeTab: string

  // Actions
  setAuth: (token: string, user: AuthUser) => void
  logout: () => void
  setDocuments: (docs: any[]) => void
  setSelectedDoc: (id: string | null) => void
  setQueueCount: (n: number) => void
  setSidebarOpen: (v: boolean) => void
  setActiveTab: (tab: string) => void
}

export const useAppStore = create<AppState>()(
  persist(
    (set) => ({
      token: null,
      user: null,
      isAuthenticated: false,
      documents: [],
      selectedDocId: null,
      queueCount: 0,
      sidebarOpen: true,
      activeTab: 'dashboard',

      setAuth: (token, user) =>
        set({ token, user, isAuthenticated: true }),

      logout: () =>
        set({ token: null, user: null, isAuthenticated: false, documents: [] }),

      setDocuments: (docs) => set({ documents: docs }),
      setSelectedDoc: (id) => set({ selectedDocId: id }),
      setQueueCount: (n) => set({ queueCount: n }),
      setSidebarOpen: (v) => set({ sidebarOpen: v }),
      setActiveTab: (tab) => set({ activeTab: tab }),
    }),
    {
      name: 'docai-store',
      partialize: (s) => ({ token: s.token, user: s.user, isAuthenticated: s.isAuthenticated }),
    }
  )
)
