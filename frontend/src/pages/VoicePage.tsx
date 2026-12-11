import React, { useEffect, useRef, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Cpu, Send, Volume2, VolumeX } from 'lucide-react'
import { chatApi } from '@/api/chat'
import { voiceApi } from '@/api/voice'
import { useVoice } from '@/hooks/useVoice'
import { useSettingsStore } from '@/store/settings'
import { VoiceOrb } from '@/components/voice/VoiceOrb'
import { TranscriptPanel, type TranscriptExchange } from '@/components/voice/TranscriptPanel'
import { useToast } from '@/components/ui/Toast'
import { generateId } from '@/lib/utils'

const LANG_TO_BCP47: Record<string, string> = {
  en: 'en-US',
  hi: 'hi-IN',
  hinglish: 'en-IN',
}

export default function VoicePage() {
  const toast = useToast()
  const language = useSettingsStore((s) => s.language)
  const {
    transcript,
    isListening,
    isSpeaking,
    error,
    isSupported,
    startListening,
    stopListening,
    speak,
    stopSpeaking,
    clearTranscript,
  } = useVoice(LANG_TO_BCP47[language] || 'en-US')

  const [exchanges, setExchanges] = useState<TranscriptExchange[]>([])
  const [manualInput, setManualInput] = useState('')
  const [ttsEnabled, setTtsEnabled] = useState(true)
  const [processing, setProcessing] = useState(false)
  const conversationIdRef = useRef<string | null>(null)
  const lastSubmittedTranscript = useRef('')

  const configQuery = useQuery({
    queryKey: ['voice-config'],
    queryFn: () => voiceApi.getVoiceConfig(),
  })

  const providersQuery = useQuery({
    queryKey: ['voice-providers'],
    queryFn: () => voiceApi.getVoiceProviders(),
  })

  const ensureVoiceConversation = async (): Promise<string> => {
    if (conversationIdRef.current) return conversationIdRef.current
    const conv = await chatApi.createConversation({
      title: 'Voice Assistant Session',
      language,
    })
    await voiceApi.createSession(language).catch(() => {})
    conversationIdRef.current = conv.id
    return conv.id
  }

  const sendVoiceCommand = async (text: string) => {
    const clean = text.trim()
    if (!clean || processing) return

    setProcessing(true)
    setExchanges((prev) => [
      ...prev,
      {
        id: generateId(),
        role: 'user',
        text: clean,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      },
    ])

    try {
      const cid = await ensureVoiceConversation()
      let replyBuffer = ''

      await new Promise<void>((resolve) => {
        chatApi.streamChat(cid, clean, language, {
          onText: (chunk) => {
            replyBuffer += chunk
          },
          onToolStart: () => {},
          onToolResult: () => {},
          onPlan: (plan) => {
            replyBuffer += `\n${plan.description}`
          },
          onDone: () => resolve(),
          onError: (errMsg) => {
            replyBuffer = `Error: ${errMsg}`
            resolve()
          },
        })
      })

      const finalText = replyBuffer.trim() || 'Command processed.'
      setExchanges((prev) => [
        ...prev,
        {
          id: generateId(),
          role: 'assistant',
          text: finalText,
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        },
      ])

      if (ttsEnabled) {
        speak(finalText.replace(/[#`*|_]/g, ''))
      }
    } catch {
      toast.error('Voice command failed')
    } finally {
      setProcessing(false)
    }
  }

  useEffect(() => {
    if (transcript && transcript !== lastSubmittedTranscript.current && !isListening) {
      lastSubmittedTranscript.current = transcript
      sendVoiceCommand(transcript)
    }
  }, [transcript, isListening])

  const handleOrbClick = () => {
    if (isSpeaking) {
      stopSpeaking()
      return
    }
    if (isListening) {
      stopListening()
    } else {
      startListening()
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold text-surface-900 dark:text-white">Voice Assistant</h1>
            <span className="inline-flex items-center gap-1 rounded-full border border-primary-500/30 bg-primary-500/10 px-2.5 py-0.5 text-[11px] font-semibold text-primary-400">
              <Cpu className="h-3 w-3" /> {configQuery.data?.provider?.toUpperCase() || 'BROWSER'} WEB SPEECH
            </span>
          </div>
          <p className="mt-1 text-sm text-surface-500 dark:text-surface-400">
            Speak cloud commands using your browser microphone or test voice responses with text input.
          </p>
        </div>

        <button
          onClick={() => {
            if (isSpeaking) stopSpeaking()
            setTtsEnabled(!ttsEnabled)
          }}
          className="inline-flex items-center gap-2 rounded-xl border border-surface-300 dark:border-surface-700 bg-white dark:bg-slate-850 px-3.5 py-2 text-xs font-semibold"
        >
          {ttsEnabled ? <Volume2 className="h-4 w-4 text-emerald-500" /> : <VolumeX className="h-4 w-4 text-surface-400" />}
          {ttsEnabled ? 'Speech Output ON' : 'Speech Output OFF'}
        </button>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Left: Orb + Manual Voice Command Box */}
        <div className="rounded-2xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 p-6 flex flex-col justify-between space-y-6">
          <div className="text-center space-y-2">
            <VoiceOrb
              isListening={isListening}
              isSpeaking={isSpeaking}
              error={error}
              onClick={handleOrbClick}
            />
            {!isSupported && (
              <p className="text-xs text-amber-400">
                Web Speech API is not supported in this browser. Use Chrome/Edge or type a command below.
              </p>
            )}
            {error && <p className="text-xs text-rose-400">{error}</p>}
            {processing && <p className="text-xs text-primary-400 animate-pulse">Processing command...</p>}
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault()
              if (!manualInput.trim()) return
              const txt = manualInput
              setManualInput('')
              sendVoiceCommand(txt)
            }}
            className="flex gap-2"
          >
            <input
              type="text"
              value={manualInput}
              onChange={(e) => setManualInput(e.target.value)}
              placeholder="Or type a voice command (e.g., List running EC2 instances)..."
              className="flex-1 rounded-xl border border-surface-200 dark:border-surface-700 bg-surface-50 dark:bg-slate-900 px-3.5 py-2 text-sm"
            />
            <button
              type="submit"
              disabled={!manualInput.trim() || processing}
              className="inline-flex items-center gap-1.5 rounded-xl bg-primary-600 hover:bg-primary-700 px-4 py-2 text-xs font-semibold text-white disabled:opacity-50"
            >
              <Send className="h-3.5 w-3.5" />
              Send
            </button>
          </form>

          {/* Voice Providers Info */}
          <div className="grid gap-2 sm:grid-cols-3 text-[11px]">
            {(providersQuery.data || []).map((p) => (
              <div
                key={p.name}
                className="rounded-xl border border-surface-200 dark:border-surface-800 bg-surface-50/70 dark:bg-slate-900 p-2.5"
              >
                <div className="font-semibold text-surface-800 dark:text-surface-200">{p.displayName}</div>
                <div className={p.available ? 'text-emerald-400' : 'text-surface-400'}>
                  {p.available ? 'Available' : 'Requires API Keys'}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Right: Transcript Panel */}
        <div className="min-h-[460px]">
          <TranscriptPanel
            exchanges={exchanges}
            currentInterim={isListening ? transcript : undefined}
            onClear={() => {
              setExchanges([])
              clearTranscript()
            }}
          />
        </div>
      </div>
    </div>
  )
}
