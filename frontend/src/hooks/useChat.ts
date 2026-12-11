import { useState, useCallback, useRef } from 'react'
import type { Message, PendingApproval } from '@/types'
import { chatApi } from '@/api/chat'
import { generateId } from '@/lib/utils'
import { useSettingsStore } from '@/store/settings'

export function useChat(conversationId: string | null) {
  const [messages, setMessages] = useState<Message[]>([])
  const [isStreaming, setIsStreaming] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [pendingApproval, setPendingApproval] = useState<PendingApproval | null>(null)
  const abortRef = useRef<(() => void) | null>(null)
  const aiProvider = useSettingsStore((s) => s.aiProvider)

  const sendMessage = useCallback(
    async (
      content: string,
      language = 'en',
      overrideConversationId?: string,
      onComplete?: () => void
    ) => {
      const targetId = overrideConversationId || conversationId
      if (!targetId || isStreaming) return

      setError(null)
      setIsStreaming(true)

      const userMessage: Message = {
        id: generateId(),
        role: 'user',
        content,
        createdAt: new Date().toISOString(),
      }
      setMessages((prev) => [...prev, userMessage])

      const assistantId = generateId()
      const assistantMessage: Message = {
        id: assistantId,
        role: 'assistant',
        content: '',
        metadata: {
          isMock: aiProvider === 'mock',
          isMockAi: aiProvider === 'mock',
        },
        createdAt: new Date().toISOString(),
      }
      setMessages((prev) => [...prev, assistantMessage])

      const abort = chatApi.streamChat(targetId, content, language, {
        onText: (text) => {
          setMessages((prev) =>
            prev.map((m) =>
              m.id === assistantId ? { ...m, content: m.content + text } : m
            )
          )
        },
        onToolStart: (toolName) => {
          const toolMsg: Message = {
            id: generateId(),
            role: 'tool',
            content: `Executing ${toolName}...`,
            metadata: { toolName, toolStatus: 'running' },
            createdAt: new Date().toISOString(),
          }
          setMessages((prev) => [...prev, toolMsg])
        },
        onToolResult: (toolName, success, summary) => {
          setMessages((prev) =>
            prev.map((m) =>
              (m.metadata?.toolName === toolName || m.content.includes(toolName)) &&
              m.metadata?.toolStatus === 'running'
                ? {
                    ...m,
                    content: summary || (success ? 'Completed successfully' : 'Failed'),
                    metadata: { ...m.metadata, toolStatus: success ? 'success' : 'error' },
                  }
                : m
            )
          )
        },
        onPlan: (plan) => {
          setPendingApproval(plan)
          const planMsg: Message = {
            id: generateId(),
            role: 'tool',
            content: plan.description,
            metadata: {
              toolName: plan.toolName,
              toolStatus: 'pending_approval',
              riskLevel: plan.riskLevel as NonNullable<Message['metadata']>['riskLevel'],
              approvalToken: plan.approvalToken,
              plan: {
                title: plan.toolName,
                description: plan.description,
                resources: plan.affectedResources.map((r) => ({
                  type: 'aws_resource',
                  name: r,
                  action: 'create' as const,
                })),
                estimatedCost: plan.estimatedCost || 'Estimated on approval',
                riskLevel: plan.riskLevel,
                requiresApproval: true,
              },
            },
            createdAt: new Date().toISOString(),
          }
          setMessages((prev) => [...prev, planMsg])
        },
        onDone: () => {
          setIsStreaming(false)
          abortRef.current = null
          onComplete?.()
        },
        onError: (err) => {
          setError(err)
          setIsStreaming(false)
          abortRef.current = null
          setMessages((prev) =>
            prev.map((m) =>
              m.id === assistantId && m.content === ''
                ? { ...m, content: `Error: ${err}` }
                : m
            )
          )
        },
      })

      abortRef.current = abort
    },
    [conversationId, isStreaming, aiProvider]
  )

  const appendSystemNote = useCallback((content: string) => {
    setMessages((prev) => [
      ...prev,
      {
        id: generateId(),
        role: 'system',
        content,
        createdAt: new Date().toISOString(),
      },
    ])
  }, [])

  const markPlanResolved = useCallback((token: string, approved: boolean) => {
    setMessages((prev) =>
      prev.map((m) =>
        m.metadata?.approvalToken === token
          ? {
              ...m,
              metadata: {
                ...m.metadata,
                toolStatus: approved ? 'success' : 'error',
                plan: m.metadata.plan
                  ? { ...m.metadata.plan, requiresApproval: false }
                  : undefined,
              },
            }
          : m
      )
    )
  }, [])

  const stopStreaming = useCallback(() => {
    abortRef.current?.()
    setIsStreaming(false)
  }, [])

  const clearMessages = useCallback(() => {
    setMessages([])
    setError(null)
  }, [])

  const loadMessages = useCallback((msgs: Message[]) => {
    setMessages(msgs)
  }, [])

  return {
    messages,
    isStreaming,
    error,
    pendingApproval,
    setPendingApproval,
    sendMessage,
    stopStreaming,
    clearMessages,
    loadMessages,
    appendSystemNote,
    markPlanResolved,
  }
}
