import { create } from 'zustand'
import { persist } from 'zustand/middleware'

type Theme = 'light' | 'dark' | 'system'
type Language = 'en' | 'hi' | 'hinglish'

interface SettingsStore {
  theme: Theme
  language: Language
  hasCompletedOnboarding: boolean
  sidebarCollapsed: boolean
  aiProvider: string
  cloudProvider: string

  setTheme: (theme: Theme) => void
  setLanguage: (lang: Language) => void
  setSidebarCollapsed: (collapsed: boolean) => void
  toggleSidebar: () => void
  toggleTheme: () => void
  completeOnboarding: () => void
  setAiProvider: (provider: string) => void
  setCloudProvider: (provider: string) => void
  resetSettings: () => void
}

const defaultState = {
  theme: 'dark' as Theme,
  language: 'en' as Language,
  hasCompletedOnboarding: true,
  sidebarCollapsed: false,
  aiProvider: 'mock',
  cloudProvider: 'mock',
}

export const useSettingsStore = create<SettingsStore>()(
  persist(
    (set) => ({
      ...defaultState,

      setTheme: (theme) => set({ theme }),
      setLanguage: (language) => {
        set({ language })
        localStorage.setItem('nexora-language', language)
      },
      setSidebarCollapsed: (sidebarCollapsed) => set({ sidebarCollapsed }),
      toggleSidebar: () => set((state) => ({ sidebarCollapsed: !state.sidebarCollapsed })),
      toggleTheme: () => set((state) => ({ theme: state.theme === 'dark' ? 'light' : 'dark' })),
      completeOnboarding: () => set({ hasCompletedOnboarding: true }),
      setAiProvider: (aiProvider) => set({ aiProvider }),
      setCloudProvider: (cloudProvider) => set({ cloudProvider }),
      resetSettings: () => set(defaultState),
    }),
    {
      name: 'nexora-settings',
    }
  )
)
