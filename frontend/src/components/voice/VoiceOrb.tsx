import React from 'react'
import { motion } from 'framer-motion'
import { Mic, Volume2, AlertCircle } from 'lucide-react'
import { cn } from '@/lib/utils'

export interface VoiceOrbProps {
  isListening: boolean
  isSpeaking: boolean
  error?: string | null
  onClick?: () => void
}

export const VoiceOrb: React.FC<VoiceOrbProps> = ({
  isListening,
  isSpeaking,
  error,
  onClick,
}) => {
  return (
    <div className="relative flex flex-col items-center justify-center py-8">
      {/* Outer Pulse Rings */}
      {isListening && (
        <>
          <motion.div
            initial={{ scale: 0.8, opacity: 0.8 }}
            animate={{ scale: 1.6, opacity: 0 }}
            transition={{ duration: 1.8, repeat: Infinity, ease: 'easeOut' }}
            className="absolute h-52 w-52 rounded-full bg-primary-500/30"
          />
          <motion.div
            initial={{ scale: 0.9, opacity: 0.6 }}
            animate={{ scale: 2.0, opacity: 0 }}
            transition={{ duration: 2.2, repeat: Infinity, ease: 'easeOut', delay: 0.4 }}
            className="absolute h-52 w-52 rounded-full bg-violet-500/20"
          />
        </>
      )}

      {isSpeaking && (
        <motion.div
          initial={{ scale: 0.95 }}
          animate={{ scale: [1, 1.15, 1] }}
          transition={{ duration: 1.2, repeat: Infinity, ease: 'easeInOut' }}
          className="absolute h-56 w-56 rounded-full bg-emerald-500/20 blur-xl"
        />
      )}

      {/* Main Interactive Orb */}
      <motion.button
        type="button"
        onClick={onClick}
        whileHover={{ scale: 1.05 }}
        whileTap={{ scale: 0.95 }}
        className={cn(
          'relative z-10 flex h-48 w-48 items-center justify-center rounded-full shadow-2xl transition-all duration-300 focus:outline-none cursor-pointer',
          error
            ? 'bg-gradient-to-tr from-rose-600 via-rose-500 to-amber-600 ring-8 ring-rose-500/20'
            : isListening
            ? 'bg-gradient-to-tr from-primary-600 via-violet-600 to-indigo-600 ring-8 ring-primary-500/30'
            : isSpeaking
            ? 'bg-gradient-to-tr from-emerald-600 via-teal-500 to-cyan-600 ring-8 ring-emerald-500/30'
            : 'bg-gradient-to-tr from-primary-600 via-blue-500 to-violet-600 ring-4 ring-primary-500/10 hover:ring-primary-500/20'
        )}
      >
        <div className="flex flex-col items-center justify-center text-white">
          {error ? (
            <AlertCircle className="h-14 w-14" />
          ) : isSpeaking ? (
            <Volume2 className="h-14 w-14 animate-bounce" />
          ) : (
            <Mic className={cn('h-14 w-14', isListening ? 'scale-110' : '')} />
          )}

          <span className="mt-2 text-xs font-bold uppercase tracking-wider">
            {error
              ? 'Error'
              : isListening
              ? 'Listening...'
              : isSpeaking
              ? 'Speaking'
              : 'Tap to Talk'}
          </span>
        </div>
      </motion.button>
    </div>
  )
}
