import React, { useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter'
import { vscDarkPlus } from 'react-syntax-highlighter/dist/esm/styles/prism'
import { Copy, Check, Bot, User, Cpu } from 'lucide-react'
import { Message } from '@/types'
import { Avatar, AvatarFallback } from '@/components/ui/Avatar'
import { ToolStatus } from './ToolStatus'
import { PlanPreview } from './PlanPreview'
import { formatDate, cn } from '@/lib/utils'

export interface MessageBubbleProps {
  message: Message
  onApprovePlan?: (token: string) => void
  onCancelPlan?: () => void
}

export const MessageBubble: React.FC<MessageBubbleProps> = ({
  message,
  onApprovePlan,
  onCancelPlan,
}) => {
  const [copied, setCopied] = useState(false)
  const isUser = message.role === 'user'
  const isSystem = message.role === 'system'

  const copyMessage = () => {
    navigator.clipboard.writeText(message.content)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  if (isSystem) {
    return (
      <div className="flex justify-center my-3">
        <div className="rounded-full bg-surface-100 dark:bg-surface-800 px-4 py-1.5 text-xs text-surface-600 dark:text-surface-300 border border-surface-200 dark:border-surface-700 shadow-sm max-w-xl text-center">
          {message.content}
        </div>
      </div>
    )
  }

  return (
    <div
      className={cn(
        'group flex gap-3 my-4 transition-all',
        isUser ? 'flex-row-reverse' : 'flex-row'
      )}
    >
      {/* Avatar */}
      <Avatar className={cn('h-8 w-8 mt-1 shrink-0', isUser ? 'ring-primary-500' : 'ring-violet-500')}>
        <AvatarFallback
          className={cn(
            'text-xs font-bold text-white',
            isUser ? 'bg-primary-600' : 'bg-gradient-to-tr from-violet-600 to-primary-600'
          )}
        >
          {isUser ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
        </AvatarFallback>
      </Avatar>

      {/* Bubble Container */}
      <div
        className={cn(
          'flex flex-col max-w-[85%] md:max-w-[75%]',
          isUser ? 'items-end' : 'items-start'
        )}
      >
        {/* Meta / Mock tag row */}
        <div className="flex items-center gap-2 mb-1 text-[11px] text-surface-400">
          <span className="font-semibold text-surface-700 dark:text-surface-300">
            {isUser ? 'You' : 'NEXORA Cloud Copilot'}
          </span>
          {!isUser && message.metadata?.isMockAi && (
            <span className="inline-flex items-center gap-1 bg-amber-50 dark:bg-amber-950/60 text-amber-600 dark:text-amber-400 border border-amber-200 dark:border-amber-800 rounded px-1.5 py-0.2 text-[10px] font-medium">
              <Cpu className="h-2.5 w-2.5" /> Mock AI
            </span>
          )}
          <span>{formatDate(message.createdAt)}</span>
        </div>

        {/* Bubble Box */}
        <div
          className={cn(
            'relative rounded-2xl px-4 py-3 text-sm leading-relaxed shadow-sm transition-all',
            isUser
              ? 'bg-primary-600 text-white rounded-tr-none'
              : 'bg-white text-surface-900 border border-surface-200/90 rounded-tl-none dark:bg-slate-850 dark:border-surface-800 dark:text-surface-100'
          )}
        >
          {/* Tool status if present */}
          {message.metadata?.toolName && message.metadata?.toolStatus && (
            <ToolStatus
              toolName={message.metadata.toolName}
              status={message.metadata.toolStatus}
              output={message.metadata.toolOutput}
            />
          )}

          {/* Markdown Content */}
          <div className={cn('prose max-w-none text-sm', isUser ? 'text-white prose-invert' : 'dark:prose-invert')}>
            <ReactMarkdown
              remarkPlugins={[remarkGfm]}
              components={{
                code({ inline, className, children, ...props }: any) {
                  const match = /language-(\w+)/.exec(className || '')
                  const codeString = String(children).replace(/\n$/, '')
                  return !inline && match ? (
                    <div className="relative my-2.5 rounded-lg overflow-hidden border border-surface-700 text-left">
                      <div className="flex items-center justify-between bg-surface-900 px-3 py-1.5 text-xs text-surface-300">
                        <span className="font-mono">{match[1]}</span>
                        <button
                          onClick={() => navigator.clipboard.writeText(codeString)}
                          className="flex items-center gap-1 hover:text-white transition-colors"
                          title="Copy Code"
                        >
                          <Copy className="h-3 w-3" />
                          <span className="text-[10px]">Copy</span>
                        </button>
                      </div>
                      <SyntaxHighlighter
                        style={vscDarkPlus as any}
                        language={match[1]}
                        PreTag="div"
                        customStyle={{ margin: 0, padding: '1rem', fontSize: '0.8rem' }}
                        {...props}
                      >
                        {codeString}
                      </SyntaxHighlighter>
                    </div>
                  ) : (
                    <code
                      className={cn(
                        'px-1.5 py-0.5 rounded font-mono text-xs',
                        isUser
                          ? 'bg-primary-700/60 text-white'
                          : 'bg-surface-100 text-primary-600 dark:bg-surface-800 dark:text-primary-300'
                      )}
                      {...props}
                    >
                      {children}
                    </code>
                  )
                },
              }}
            >
              {message.content}
            </ReactMarkdown>
          </div>

          {/* Infrastructure Plan preview card if present */}
          {message.metadata?.plan && (
            <PlanPreview
              plan={message.metadata.plan}
              approvalToken={message.metadata.approvalToken}
              onApprove={onApprovePlan}
              onCancel={onCancelPlan}
            />
          )}

          {/* Quick copy bubble button */}
          <button
            onClick={copyMessage}
            className={cn(
              'absolute top-2 right-2 opacity-0 group-hover:opacity-100 transition-opacity p-1 rounded-md text-xs',
              isUser
                ? 'text-white/80 hover:text-white hover:bg-primary-700'
                : 'text-surface-400 hover:text-surface-700 hover:bg-surface-100 dark:hover:bg-surface-800 dark:hover:text-surface-200'
            )}
            title="Copy message"
          >
            {copied ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
          </button>
        </div>
      </div>
    </div>
  )
}
