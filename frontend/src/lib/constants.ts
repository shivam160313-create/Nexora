export const APP_NAME = 'NEXORA'
export const APP_VERSION = '1.0.0'
export const APP_TAGLINE = 'Zero-Touch Cloud Infrastructure'

export const API_BASE_URL = '/api/v1'
export const WS_BASE_URL =
  typeof window !== 'undefined'
    ? `${window.location.protocol === 'https:' ? 'wss' : 'ws'}://${window.location.host}`
    : 'ws://localhost:8000'

export type LanguageCode = 'en' | 'hi' | 'hinglish'

export const SUPPORTED_LANGUAGES: Array<{
  code: LanguageCode
  name: string
  label: string
  nativeName: string
  flag: string
}> = [
  { code: 'en', name: 'English', label: 'English', nativeName: 'English', flag: '🇺🇸' },
  { code: 'hi', name: 'Hindi', label: 'Hindi', nativeName: 'हिन्दी', flag: '🇮🇳' },
  { code: 'hinglish', name: 'Hinglish', label: 'Hinglish', nativeName: 'Hinglish', flag: '🇮🇳' },
]

export const SUGGESTED_PROMPTS = [
  'Show me all running EC2 instances',
  'Deploy a portfolio website on AWS',
  'Create a secure development environment',
  'Estimate the monthly cost of my infrastructure',
  'Check if my AWS infrastructure has security risks',
  'Create a Terraform configuration for my app',
  'Scale my application after explaining the expected cost',
  'Stop unnecessary development resources',
]

export const SAMPLE_PROMPTS = SUGGESTED_PROMPTS

export const MOCK_COST_TRENDS = [
  { month: 'Jun', amount: 178.42 },
  { month: 'Jul', amount: 192.15 },
  { month: 'Aug', amount: 185.63 },
  { month: 'Sep', amount: 201.87 },
  { month: 'Oct', amount: 198.34 },
  { month: 'Nov', amount: 206.41 },
]

export const RISK_COLORS = {
  low: 'text-green-600 bg-green-50 border-green-200',
  medium: 'text-yellow-600 bg-yellow-50 border-yellow-200',
  high: 'text-orange-600 bg-orange-50 border-orange-200',
  critical: 'text-red-600 bg-red-50 border-red-200',
} as const

export const SEVERITY_COLORS = {
  critical: 'text-red-600 bg-red-50',
  high: 'text-orange-600 bg-orange-50',
  medium: 'text-yellow-600 bg-yellow-50',
  low: 'text-blue-600 bg-blue-50',
  info: 'text-gray-600 bg-gray-50',
} as const
