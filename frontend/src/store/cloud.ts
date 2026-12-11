import { create } from 'zustand'
import type { CloudResource } from '@/types'

interface CloudStore {
  resources: CloudResource[]
  lastSynced: string | null
  isLoading: boolean
  selectedResourceId: string | null
  setSelectedResourceId: (id: string | null) => void

  setResources: (resources: CloudResource[]) => void
  setLastSynced: (time: string) => void
  setLoading: (loading: boolean) => void
  updateResource: (id: string, updates: Partial<CloudResource>) => void
}

export const useCloudStore = create<CloudStore>((set) => ({
  resources: [],
  lastSynced: null,
  isLoading: false,
  selectedResourceId: null,
  setSelectedResourceId: (selectedResourceId) => set({ selectedResourceId }),

  setResources: (resources) => set({ resources }),
  setLastSynced: (lastSynced) => set({ lastSynced }),
  setLoading: (isLoading) => set({ isLoading }),

  updateResource: (id, updates) =>
    set((state) => ({
      resources: state.resources.map((r) => (r.id === id ? { ...r, ...updates } : r)),
    })),
}))
