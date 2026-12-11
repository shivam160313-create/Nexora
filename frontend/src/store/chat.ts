import { create } from 'zustand'
import type { Conversation, PendingApproval } from '@/types'

interface ChatStore {
  conversations: Conversation[]
  activeConversationId: string | null
  isStreaming: boolean
  pendingApproval: PendingApproval | null

  setConversations: (conversations: Conversation[]) => void
  setActiveConversation: (id: string | null) => void
  setStreaming: (streaming: boolean) => void
  setPendingApproval: (approval: PendingApproval | null) => void
  addConversation: (conv: Conversation) => void
  updateConversation: (id: string, updates: Partial<Conversation>) => void
  removeConversation: (id: string) => void
}

export const useChatStore = create<ChatStore>((set) => ({
  conversations: [],
  activeConversationId: null,
  isStreaming: false,
  pendingApproval: null,

  setConversations: (conversations) => set({ conversations }),
  setActiveConversation: (id) => set({ activeConversationId: id }),
  setStreaming: (isStreaming) => set({ isStreaming }),
  setPendingApproval: (pendingApproval) => set({ pendingApproval }),

  addConversation: (conv) =>
    set((state) => ({ conversations: [conv, ...state.conversations] })),

  updateConversation: (id, updates) =>
    set((state) => ({
      conversations: state.conversations.map((c) =>
        c.id === id ? { ...c, ...updates } : c
      ),
    })),

  removeConversation: (id) =>
    set((state) => ({
      conversations: state.conversations.filter((c) => c.id !== id),
      activeConversationId:
        state.activeConversationId === id ? null : state.activeConversationId,
    })),
}))
