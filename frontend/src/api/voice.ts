import apiClient from './client'
import type { VoiceConfig } from '@/types'

export interface VoiceProviderInfo {
  name: string
  displayName: string
  requiresCredentials: boolean
  available: boolean
  capabilities: Record<string, unknown>
}

export interface VoiceSessionResult {
  session_id: string
  provider: string
  status: string
  prompt: string
}

export const voiceApi = {
  async getVoiceConfig(): Promise<VoiceConfig> {
    const res = await apiClient.get('/voice/config')
    const d = res.data || {}
    return {
      provider: d.provider ?? 'browser',
      mode: d.mode ?? 'web_speech_api',
      supportedLanguages: d.supported_languages ?? d.supportedLanguages ?? [],
      browserCompatibility: d.browser_compatibility ?? d.browserCompatibility,
      instructions: d.instructions,
      limitations: d.limitations,
    }
  },

  async getVoiceProviders(): Promise<VoiceProviderInfo[]> {
    const res = await apiClient.get('/voice/providers')
    return (Array.isArray(res.data) ? res.data : []).map((p: any) => ({
      name: p.name,
      displayName: p.display_name ?? p.displayName ?? p.name,
      requiresCredentials: Boolean(p.requires_credentials ?? p.requiresCredentials),
      available: Boolean(p.available),
      capabilities: p.capabilities ?? {},
    }))
  },

  async createSession(language = 'en'): Promise<VoiceSessionResult> {
    const res = await apiClient.post('/voice/session', { language })
    return res.data
  },
}
