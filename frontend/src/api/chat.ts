
import apiClient from './client'
import type { Conversation, Message, StreamChunk, PendingApproval } from '@/types'

export interface CreateConversationData {
  title?: string
  language?: string
}

export interface UpdateConversationData {
  title?: string
  language?: string
  isArchived?: boolean
}

export interface SendMessageData {
  content: string
  language?: string
}

export interface StreamCallbacks {
  onText: (text: string) => void
  onToolStart: (toolName: string) => void
  onToolResult: (toolName: string, success: boolean, summary: string) => void
  onPlan: (plan: PendingApproval) => void
  onDone: () => void
  onError: (error: string) => void
}

export const chatApi = {
  async createConversation(data: CreateConversationData = {}): Promise<Conversation> {
    const res = await apiClient.post('/conversations', {
      title: data.title || 'New Conversation',
      language: data.language || 'en',
    })
    return res.data
  },

  async listConversations(params?: {
    search?: string
    page?: number
    limit?: number
  }): Promise<{ conversations: Conversation[]; total: number }> {
    const res = await apiClient.get('/conversations', { params })
    return res.data
  },

  async getConversation(id: string): Promise<Conversation & { messages: Message[] }> {
    const res = await apiClient.get(`/conversations/${id}`)
    return res.data
  },

  async updateConversation(id: string, data: UpdateConversationData): Promise<Conversation> {
    const res = await apiClient.patch(`/conversations/${id}`, data)
    return res.data
  },

  async deleteConversation(id: string): Promise<void> {
    await apiClient.delete(`/conversations/${id}`)
  },

  async clearAllConversations(): Promise<void> {
    await apiClient.delete('/conversations')
  },

  async getMessages(conversationId: string): Promise<Message[]> {
    const res = await apiClient.get(`/conversations/${conversationId}/messages`)
    return res.data
  },

  async approveToolAction(
    approvalToken: string,
    approved: boolean
  ): Promise<{
    success: boolean
    tool_name: string
    data?: unknown
    result?: unknown
    error?: string
    is_simulated?: boolean
  }> {
    const res = await apiClient.post('/tools/approve', {
      approval_token: approvalToken,
      approved,
    })
    return res.data
  },

  streamChat(
    conversationId: string,
    content: string,
    language: string,
    callbacks: StreamCallbacks
  ): () => void {
    const controller = new AbortController()

    ;(async () => {
      try {
        const response = await fetch(
          `/api/v1/conversations/${conversationId}/messages`,
          {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
              Accept: 'text/event-stream',
              'Accept-Language': language,
            },
            body: JSON.stringify({ content, language }),
            signal: controller.signal,
          }
        )

        if (!response.ok) {
          callbacks.onError(`HTTP ${response.status}: ${response.statusText}`)
          return
        }

        const reader = response.body?.getReader()

        if (!reader) {
          callbacks.onError('No response body')
          return
        }

        const decoder = new TextDecoder()
        let buffer = ''

        while (true) {
          const { done, value } = await reader.read()

          if (done) break

          buffer += decoder.decode(value, { stream: true })

          const lines = buffer.split('\n')
          buffer = lines.pop() || ''

          for (const line of lines) {
            if (!line.startsWith('data: ')) continue

            const data = line.slice(6).trim()

            if (data === '[DONE]') {
              callbacks.onDone()
              return
            }

            try {
              const chunk: StreamChunk = JSON.parse(data)

              switch (chunk.type) {
                case 'text':
                  callbacks.onText(chunk.content)
                  break

                case 'tool_start':
                  callbacks.onToolStart(chunk.content)
                  break

                case 'tool_result': {
                  const meta = chunk.metadata as Record<string, unknown> | undefined

                  callbacks.onToolResult(
                    chunk.content,
                    (meta?.success as boolean) ?? true,
                    (meta?.summary as string) ?? ''
                  )
                  break
                }

                case 'plan': {
                  const planMeta = chunk.metadata as Record<string, unknown> | undefined

                  callbacks.onPlan({
                    approvalToken: (planMeta?.approval_token as string) ?? '',
                    toolName: (planMeta?.tool_name as string) ?? '',
                    riskLevel: (planMeta?.risk_level as string) ?? 'high',
                    description: chunk.content,
                    estimatedCost: planMeta?.estimated_cost as string | undefined,
                    affectedResources: (planMeta?.affected_resources as string[]) ?? [],
                  })
                  break
                }

                case 'done':
                  callbacks.onDone()
                  return

                case 'error':
                  callbacks.onError(chunk.content)
                  return
              }
            } catch {
              // Ignore non-JSON SSE lines
            }
          }
        }

        callbacks.onDone()
      } catch (err: unknown) {
        if ((err as { name?: string }).name !== 'AbortError') {
          callbacks.onError('Connection failed. Please try again.')
        }
      }
    })()

    return () => controller.abort()
  },
}
