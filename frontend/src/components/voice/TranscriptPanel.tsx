import React from 'react'
import { Trash2, Mic, Bot, Sparkles } from 'lucide-react'
import { Button } from '@/components/ui/Button'
import { cn } from '@/lib/utils'

export interface TranscriptExchange {
  id: string
  role: 'user' | 'assistant'
  text: string
  timestamp: string
}

export interface TranscriptPanelProps {
  exchanges: TranscriptExchange[]
  currentInterim?: string
  onClear: () => void
}

export const TranscriptPanel: React.FC<TranscriptPanelProps> = ({
  exchanges,
  currentInterim,
  onClear,
}) => {
  return (
    <div className="flex h-full flex-col rounded-2xl border border-surface-200/90 bg-white shadow-sm dark:border-surface-800 dark:bg-slate-850 overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-surface-100 bg-surface-50/70 px-4 py-3 dark:border-surface-800 dark:bg-slate-900">
        <div className="flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-primary-500" />
          <span className="text-xs font-bold uppercase tracking-wider text-surface-800 dark:text-surface-200">
            Realtime Voice Log
          </span>
        </div>
        {exchanges.length > 0 && (
          <Button
            variant="ghost"
            size="sm"
            onClick={onClear}
            className="h-7 text-xs text-surface-400 hover:text-red-500"
            leftIcon={<Trash2 className="h-3.5 w-3.5" />}
          >
            Clear
          </Button>
        )}
      </div>

      {/* Transcript Scroll Area */}
      <div className="flex-1 overflow-y-auto p-4 space-y-3">
        {exchanges.length === 0 && !currentInterim ? (
          <div className="flex h-48 flex-col items-center justify-center text-center text-xs text-surface-400">
            <Mic className="h-8 w-8 mb-2 opacity-40 text-primary-500" />
            <p>Your spoken instructions and NEXORA voice replies will appear here.</p>
          </div>
        ) : (
          exchanges.map((item) => (
            <div
              key={item.id}
              className={cn(
                'flex gap-2.5 rounded-xl p-3 text-xs leading-relaxed',
                item.role === 'user'
                  ? 'bg-primary-50 text-primary-900 border border-primary-100 dark:bg-primary-950/40 dark:text-primary-200 dark:border-primary-900'
                  : 'bg-surface-50 text-surface-800 border border-surface-200 dark:bg-slate-800 dark:text-surface-200 dark:border-surface-700'
              )}
            >
              <div className="mt-0.5 shrink-0">
                {item.role === 'user' ? (
                  <Mic className="h-4 w-4 text-primary-500" />
                ) : (
                  <Bot className="h-4 w-4 text-violet-500" />
                )}
              </div>
              <div className="flex-1">
                <div className="flex items-center justify-between text-[10px] text-surface-400 mb-1">
                  <span className="font-semibold uppercase tracking-wider">
                    {item.role === 'user' ? 'You Spoke' : 'NEXORA'}
                  </span>
                  <span>{item.timestamp}</span>
                </div>
                <p>{item.text}</p>
              </div>
            </div>
          ))
        )}

        {/* Current Interim Speech */}
        {currentInterim && (
          <div className="flex gap-2.5 rounded-xl border border-dashed border-primary-300 bg-primary-50/50 p-3 text-xs text-primary-700 dark:border-primary-800 dark:bg-primary-950/20 dark:text-primary-300 animate-pulse">
            <Mic className="h-4 w-4 text-primary-500 shrink-0 mt-0.5" />
            <div>
              <span className="text-[10px] uppercase font-semibold text-primary-500 block">
                Transcribing...
              </span>
              <p>{currentInterim}</p>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
