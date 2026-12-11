import { useEffect, useRef, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { MessageSquare, Plus, Loader2, PanelLeft, Sparkles, X, Cpu } from 'lucide-react'
import { chatApi } from '@/api/chat'
import { useChat } from '@/hooks/useChat'
import { useChatStore } from '@/store/chat'
import { useSettingsStore } from '@/store/settings'
import { ChatInput } from '@/components/chat/ChatInput'
import { ConversationList } from '@/components/chat/ConversationList'
import { MessageBubble } from '@/components/chat/MessageBubble'
import { useToast } from '@/components/ui/Toast'
import { SUGGESTED_PROMPTS, type LanguageCode } from '@/lib/constants'
import type { Conversation, Message } from '@/types'

export default function ChatPage() {
  const { conversationId: routeConvId } = useParams<{ conversationId?: string }>()
  const navigate = useNavigate()
  const toast = useToast()

  const conversations = useChatStore((s) => s.conversations)
  const activeId = useChatStore((s) => s.activeConversationId)
  const setConversations = useChatStore((s) => s.setConversations)
  const setActiveConversation = useChatStore((s) => s.setActiveConversation)
  const addConversation = useChatStore((s) => s.addConversation)
  const removeConversation = useChatStore((s) => s.removeConversation)
  const updateConversation = useChatStore((s) => s.updateConversation)

  const globalLanguage = useSettingsStore((s) => s.language)
  const setGlobalLanguage = useSettingsStore((s) => s.setLanguage)
  const aiProvider = useSettingsStore((s) => s.aiProvider)

  const {
    messages,
    isStreaming,
    error,
    sendMessage,
    stopStreaming,
    clearMessages,
    loadMessages,
    pendingApproval,
    setPendingApproval,
    appendSystemNote,
    markPlanResolved,
  } = useChat(activeId)

  const [loading, setLoading] = useState(false)
  const [mobileDrawerOpen, setMobileDrawerOpen] = useState(false)
  const bottomRef = useRef<HTMLDivElement | null>(null)

  const mapConversation = (raw: any): Conversation => ({
    id: raw.id,
    title: raw.title || 'New Conversation',
    language: raw.language || 'en',
    createdAt: raw.created_at || raw.createdAt || new Date().toISOString(),
    updatedAt: raw.updated_at || raw.updatedAt || new Date().toISOString(),
    isArchived: raw.is_archived ?? raw.isArchived ?? false,
    messageCount: raw.message_count ?? raw.messages?.length ?? 0,
  })

  const mapMessage = (raw: any): Message => ({
    id: raw.id,
    role: raw.role,
    content: raw.content || '',
    metadata: raw.metadata || {},
    createdAt: raw.created_at || raw.createdAt || new Date().toISOString(),
  })

  const refreshConversations = async (selectIfNone = false) => {
    try {
      const response = await chatApi.listConversations({ limit: 50 })
      const items = (response.conversations || []).map(mapConversation)
      setConversations(items)

      if (routeConvId && items.some((c) => c.id === routeConvId)) {
        setActiveConversation(routeConvId)
      } else if (selectIfNone && !activeId && items.length > 0) {
        setActiveConversation(items[0].id)
      }
    } catch (err) {
      console.error('Unable to load conversations:', err)
    }
  }

  useEffect(() => {
    refreshConversations(true)
  }, [])

  useEffect(() => {
    if (routeConvId && routeConvId !== activeId) {
      setActiveConversation(routeConvId)
    }
  }, [routeConvId])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages.length, isStreaming])

  useEffect(() => {
    if (!activeId) {
      clearMessages()
      return
    }

    const loadConversationMessages = async () => {
      setLoading(true)
      try {
        const response: any = await chatApi.getMessages(activeId)
        const items = Array.isArray(response) ? response : response?.messages || []
        loadMessages(items.map(mapMessage))
      } catch (err) {
        console.error('Unable to load messages:', err)
        toast.error('Failed to load conversation messages')
      } finally {
        setLoading(false)
      }
    }

    loadConversationMessages()
  }, [activeId])

  const handleNewConversation = async (): Promise<Conversation | null> => {
    try {
      const response = await chatApi.createConversation({ language: globalLanguage })
      const conversation = mapConversation(response)
      addConversation(conversation)
      setActiveConversation(conversation.id)
      clearMessages()
      navigate(`/chat/${conversation.id}`, { replace: true })
      setMobileDrawerOpen(false)
      return conversation
    } catch (err) {
      console.error('Unable to create conversation:', err)
      toast.error('Could not create a new conversation')
      return null
    }
  }

  const handleSelectConversation = (id: string) => {
    setActiveConversation(id)
    navigate(`/chat/${id}`, { replace: true })
    setMobileDrawerOpen(false)
  }

  const handleDeleteConversation = async (id: string) => {
    try {
      await chatApi.deleteConversation(id)
      removeConversation(id)

      if (activeId === id) {
        const remaining = conversations.filter((c) => c.id !== id)
        if (remaining.length > 0) {
          setActiveConversation(remaining[0].id)
          navigate(`/chat/${remaining[0].id}`, { replace: true })
        } else {
          setActiveConversation(null)
          clearMessages()
          navigate('/chat', { replace: true })
        }
      }
      toast.success('Conversation deleted')
    } catch (err) {
      console.error('Unable to delete conversation:', err)
      toast.error('Failed to delete conversation')
    }
  }

  const handleRenameConversation = async (id: string, title: string) => {
    try {
      await chatApi.updateConversation(id, { title })
      updateConversation(id, { title })
    } catch (err) {
      console.error('Unable to rename conversation:', err)
      toast.error('Failed to rename conversation')
    }
  }

  const handleSend = async (content: string) => {
    const trimmed = content.trim()
    if (!trimmed) return

    let targetId = activeId
    if (!targetId) {
      const created = await handleNewConversation()
      if (!created) return
      targetId = created.id
    }

    await sendMessage(trimmed, globalLanguage, targetId, () => {
      refreshConversations(false)
    })
  }

  const handleApprove = async (token: string) => {
    try {
      const res = await chatApi.approveToolAction(token, true)
      markPlanResolved(token, res.success)
      setPendingApproval(null)
      if (res.success) {
        const msgText =
          typeof (res.result as any)?.message === 'string'
            ? (res.result as any).message
            : `Approved & simulated execution of ${res.tool_name} completed.`
        appendSystemNote(`✅ ${msgText} (Simulated Demo Mode)`)
        toast.success('Action approved & executed (Simulated)')
      } else {
        appendSystemNote(`⚠️ Execution failed: ${res.error || 'Unknown error'}`)
        toast.error(res.error || 'Tool execution failed')
      }
    } catch (err) {
      console.error('Approval failed:', err)
      toast.error('Failed to submit approval')
    }
  }

  const handleCancelApproval = async () => {
    if (!pendingApproval) return
    const approval = pendingApproval as any
    const token = approval.approvalToken || approval.token || approval.approval_token
    if (!token) return

    try {
      await chatApi.approveToolAction(token, false)
      markPlanResolved(token, false)
      setPendingApproval(null)
      appendSystemNote('🛑 Operation rejected by user. No changes were made.')
      toast.info('Operation cancelled')
    } catch (err) {
      console.error('Cancellation failed:', err)
    }
  }

  return (
    <div className="relative flex h-[calc(100vh-8.5rem)] min-h-[540px] overflow-hidden rounded-2xl border border-surface-200 bg-white shadow-sm dark:border-surface-800 dark:bg-slate-900">
      {/* Desktop Conversation Sidebar */}
      <aside className="hidden w-72 shrink-0 border-r border-surface-200 dark:border-surface-800 md:block">
        <ConversationList
          conversations={conversations}
          activeId={activeId}
          onSelect={handleSelectConversation}
          onNew={handleNewConversation}
          onDelete={handleDeleteConversation}
          onRename={handleRenameConversation}
        />
      </aside>

      {/* Mobile Conversation Drawer */}
      {mobileDrawerOpen && (
        <div className="fixed inset-0 z-50 flex md:hidden">
          <div
            className="fixed inset-0 bg-black/60 backdrop-blur-sm"
            onClick={() => setMobileDrawerOpen(false)}
          />
          <div className="relative z-10 flex w-72 flex-col bg-white dark:bg-slate-900 shadow-2xl">
            <div className="flex items-center justify-between border-b border-surface-200 dark:border-surface-800 px-3 py-2">
              <span className="text-xs font-semibold uppercase tracking-wider text-surface-500">
                Conversations
              </span>
              <button
                onClick={() => setMobileDrawerOpen(false)}
                className="rounded-lg p-1 text-surface-400 hover:bg-surface-100 dark:hover:bg-surface-800"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="flex-1 overflow-hidden">
              <ConversationList
                conversations={conversations}
                activeId={activeId}
                onSelect={handleSelectConversation}
                onNew={handleNewConversation}
                onDelete={handleDeleteConversation}
                onRename={handleRenameConversation}
              />
            </div>
          </div>
        </div>
      )}

      {/* Main Chat Panel */}
      <main className="flex min-w-0 flex-1 flex-col">
        <header className="flex items-center justify-between border-b border-surface-200 dark:border-surface-800 px-4 py-3 bg-surface-50/70 dark:bg-slate-900/80">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileDrawerOpen(true)}
              className="md:hidden rounded-lg p-1.5 text-surface-500 hover:bg-surface-100 dark:hover:bg-surface-800"
              aria-label="Open conversations"
            >
              <PanelLeft className="h-4 w-4" />
            </button>
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-tr from-primary-600 to-violet-600 text-white shadow-sm">
              <MessageSquare className="h-4 w-4" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-sm font-semibold text-surface-900 dark:text-white">
                  NEXORA Cloud Copilot
                </h1>
                {aiProvider === 'mock' && (
                  <span className="inline-flex items-center gap-1 rounded-full bg-amber-500/10 border border-amber-500/30 px-2 py-0.5 text-[10px] font-semibold text-amber-400">
                    <Cpu className="h-2.5 w-2.5" /> MOCK AI DEMO
                  </span>
                )}
              </div>
              <p className="text-xs text-surface-500 dark:text-surface-400">
                Natural language infrastructure operations &amp; risk-gated execution
              </p>
            </div>
          </div>

          <select
            value={globalLanguage}
            onChange={(e) => setGlobalLanguage(e.target.value as LanguageCode)}
            className="rounded-lg border border-surface-200 bg-white px-2.5 py-1.5 text-xs font-medium text-surface-700 dark:border-surface-700 dark:bg-slate-800 dark:text-surface-200"
          >
            <option value="en">English</option>
            <option value="hi">Hindi</option>
            <option value="hinglish">Hinglish</option>
          </select>
        </header>

        <div className="flex-1 overflow-y-auto p-4 md:p-6">
          {!activeId && (
            <div className="flex h-full flex-col items-center justify-center text-center max-w-xl mx-auto">
              <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-tr from-primary-600 to-violet-600 text-white shadow-lg shadow-primary-500/20">
                <Sparkles className="h-7 w-7" />
              </div>
              <h2 className="text-xl font-bold text-surface-900 dark:text-white">
                Welcome to NEXORA AI
              </h2>
              <p className="mt-2 text-sm text-surface-500 dark:text-surface-400">
                Start a conversation or click a prompt below. Conversations are persisted in SQLite.
              </p>

              <button
                onClick={() => handleNewConversation()}
                className="mt-5 inline-flex items-center gap-2 rounded-xl bg-primary-600 hover:bg-primary-700 px-4 py-2.5 text-sm font-semibold text-white transition-colors"
              >
                <Plus className="h-4 w-4" />
                New Conversation
              </button>

              <div className="mt-6 grid w-full gap-2 sm:grid-cols-2 text-left">
                {SUGGESTED_PROMPTS.slice(0, 4).map((prompt) => (
                  <button
                    key={prompt}
                    onClick={() => handleSend(prompt)}
                    className="rounded-xl border border-surface-200 dark:border-surface-800 bg-surface-50/70 dark:bg-slate-850 p-3 text-xs text-surface-700 dark:text-surface-300 hover:border-primary-500/60 hover:bg-primary-500/5 transition-colors"
                  >
                    {prompt}
                  </button>
                ))}
              </div>
            </div>
          )}

          {loading && (
            <div className="flex justify-center py-8">
              <Loader2 className="h-6 w-6 animate-spin text-primary-500" />
            </div>
          )}

          {activeId && messages.length === 0 && !loading && (
            <div className="mx-auto mt-10 max-w-lg text-center">
              <h2 className="text-lg font-semibold text-surface-900 dark:text-white">
                What can I help you manage?
              </h2>
              <p className="mt-1.5 text-sm text-surface-500 dark:text-surface-400">
                Ask NEXORA to inspect EC2/S3, generate Terraform, run security scans, or estimate costs.
              </p>
              <div className="mt-5 grid gap-2 sm:grid-cols-2 text-left">
                {SUGGESTED_PROMPTS.slice(0, 4).map((prompt) => (
                  <button
                    key={prompt}
                    onClick={() => handleSend(prompt)}
                    className="rounded-xl border border-surface-200 dark:border-surface-800 bg-surface-50/70 dark:bg-slate-850 p-3 text-xs text-surface-700 dark:text-surface-300 hover:border-primary-500/60 transition-colors"
                  >
                    {prompt}
                  </button>
                ))}
              </div>
            </div>
          )}

          <div className="mx-auto max-w-4xl space-y-2">
            {messages.map((message) => (
              <MessageBubble
                key={message.id}
                message={message}
                onApprovePlan={handleApprove}
                onCancelPlan={handleCancelApproval}
              />
            ))}
            <div ref={bottomRef} />
          </div>

          {error && (
            <div className="mx-auto mt-4 max-w-md rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-2.5 text-center text-xs text-rose-400">
              {String(error)}
            </div>
          )}
        </div>

        <footer className="border-t border-surface-200 dark:border-surface-800 p-4 bg-surface-50/50 dark:bg-slate-900/70">
          {isStreaming && (
            <div className="mb-2 flex justify-end">
              <button
                onClick={stopStreaming}
                className="rounded-lg border border-surface-300 dark:border-surface-700 px-2.5 py-1 text-xs font-medium text-surface-600 dark:text-surface-300 hover:bg-surface-100 dark:hover:bg-surface-800"
              >
                Stop generating
              </button>
            </div>
          )}

          <ChatInput
            onSendMessage={handleSend}
            disabled={isStreaming}
            placeholder="Ask NEXORA anything about cloud..."
          />
        </footer>
      </main>
    </div>
  )
}
