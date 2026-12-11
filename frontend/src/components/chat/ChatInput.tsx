import React, { useState, useRef, useEffect } from 'react'
import { Send, Mic, MicOff, Sparkles, CornerDownLeft } from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { SAMPLE_PROMPTS } from '@/lib/constants'
import { useSettingsStore } from '@/store/settings'
import { useVoice } from '@/hooks/useVoice'
import { cn } from '@/lib/utils'

export interface ChatInputProps {
  onSendMessage: (content: string) => void
  disabled?: boolean
  placeholder?: string
}

export const ChatInput: React.FC<ChatInputProps> = ({
  onSendMessage,
  disabled = false,
  placeholder,
}) => {
  const { t } = useTranslation()
  const { language } = useSettingsStore()
  const [input, setInput] = useState('')
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  const {
    transcript,
    isListening,
    startListening,
    stopListening,
    isSupported,
  } = useVoice()

  // Update input text when voice transcript arrives
  useEffect(() => {
    if (transcript) {
      setInput(transcript)
    }
  }, [transcript])

  // Auto-resize textarea
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto'
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 180)}px`
    }
  }, [input])

  const handleSubmit = (e?: React.FormEvent) => {
    e?.preventDefault()
    if (!input.trim() || disabled) return
    onSendMessage(input.trim())
    setInput('')
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto'
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSubmit()
    }
  }

  const toggleVoice = () => {
    if (isListening) {
      stopListening()
    } else {
      startListening()
    }
  }

  return (
    <div className="w-full space-y-2">
      {/* Sample Quick Prompt Chips (visible when input is empty) */}
      {!input && (
        <div className="flex items-center gap-1.5 overflow-x-auto pb-1 text-xs no-scrollbar">
          <Sparkles className="h-3.5 w-3.5 text-primary-500 shrink-0 ml-1" />
          <span className="text-[11px] font-semibold text-surface-400 shrink-0 mr-1">Suggestions:</span>
          {SAMPLE_PROMPTS.slice(0, 3).map((prompt, idx) => (
            <button
              key={idx}
              onClick={() => {
                setInput(prompt)
                textareaRef.current?.focus()
              }}
              className="shrink-0 rounded-full border border-surface-200 bg-white px-2.5 py-1 text-[11px] text-surface-600 hover:border-primary-300 hover:bg-primary-50 hover:text-primary-600 dark:border-surface-700 dark:bg-slate-850 dark:text-surface-300 dark:hover:border-primary-700 transition-colors"
            >
              {prompt}
            </button>
          ))}
        </div>
      )}

      {/* Main Input Box */}
      <div className="relative rounded-2xl border border-surface-200 bg-white p-2 shadow-sm focus-within:border-primary-500 focus-within:ring-2 focus-within:ring-primary-500/20 dark:border-surface-700 dark:bg-slate-850 transition-all">
        <textarea
          ref={textareaRef}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          disabled={disabled}
          placeholder={placeholder || t('chat.placeholder')}
          rows={1}
          className="w-full resize-none bg-transparent px-3 py-1.5 text-sm outline-none placeholder:text-surface-400 disabled:opacity-50 dark:text-surface-100 max-h-44"
        />

        <div className="flex items-center justify-between border-t border-surface-100 dark:border-surface-800 pt-2 px-2">
          {/* Left status icons */}
          <div className="flex items-center gap-2 text-xs text-surface-400">
            <span className="uppercase font-mono text-[10px] bg-surface-100 dark:bg-surface-800 px-1.5 py-0.5 rounded">
              {language}
            </span>
            <span className="text-[11px]">{input.length} / 2000</span>
          </div>

          {/* Right Action buttons */}
          <div className="flex items-center gap-2">
            {isSupported && (
              <button
                type="button"
                onClick={toggleVoice}
                className={cn(
                  'flex h-8 w-8 items-center justify-center rounded-lg transition-colors',
                  isListening
                    ? 'bg-rose-500 text-white animate-pulse'
                    : 'text-surface-500 hover:bg-surface-100 dark:hover:bg-surface-800 dark:text-surface-400'
                )}
                title={isListening ? 'Stop recording' : 'Voice input'}
              >
                {isListening ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
              </button>
            )}

            <button
              type="button"
              onClick={() => handleSubmit()}
              disabled={disabled || !input.trim()}
              className={cn(
                'flex h-8 items-center gap-1.5 rounded-lg px-3 text-xs font-semibold text-white transition-all shadow-sm',
                input.trim() && !disabled
                  ? 'bg-primary-600 hover:bg-primary-700 active:scale-95'
                  : 'bg-surface-300 dark:bg-surface-700 cursor-not-allowed opacity-60'
              )}
            >
              <span>{t('chat.send')}</span>
              <Send className="h-3 w-3" />
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
