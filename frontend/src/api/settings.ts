import apiClient from './client'

export interface SettingsConfig {
  appName: string
  appVersion: string
  aiProvider: string
  cloudProvider: string
  voiceProvider: string
  debug: boolean
  corsOrigins: string[]
  rateLimit: string
  supportedLanguages: string[]
  currentLanguage: string
  theme: string
  awsRegion: string
  isMockMode: boolean
}

export interface HealthInfo {
  status: string
  version: string
  ai_provider: string
  cloud_provider: string
  voice_provider?: string
  database?: string
  timestamp: string
}

function mapConfig(raw: any): SettingsConfig {
  return {
    appName: raw.app_name ?? 'NEXORA',
    appVersion: raw.app_version ?? '1.0.0',
    aiProvider: raw.ai_provider ?? 'mock',
    cloudProvider: raw.cloud_provider ?? 'mock',
    voiceProvider: raw.voice_provider ?? 'browser',
    debug: Boolean(raw.debug),
    corsOrigins: raw.cors_origins ?? [],
    rateLimit: raw.rate_limit ?? '60/minute',
    supportedLanguages: raw.supported_languages ?? ['en', 'hi', 'hinglish'],
    currentLanguage: raw.current_language ?? 'en',
    theme: raw.theme ?? 'dark',
    awsRegion: raw.aws_region ?? 'us-east-1',
    isMockMode: raw.is_mock_mode ?? true,
  }
}

export const settingsApi = {
  async getConfig(): Promise<SettingsConfig> {
    const res = await apiClient.get('/settings/config')
    return mapConfig(res.data)
  },

  async updateConfig(payload: { language?: string; theme?: string }): Promise<SettingsConfig> {
    const res = await apiClient.put('/settings/config', payload)
    return mapConfig(res.data)
  },

  async getHealth(): Promise<HealthInfo> {
    const res = await apiClient.get('/health')
    return res.data
  },

  async getDetailedHealth(): Promise<HealthInfo> {
    const res = await apiClient.get('/health/detailed')
    return res.data
  },
}
