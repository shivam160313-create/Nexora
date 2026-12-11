import axios from 'axios'
import { API_BASE_URL } from '@/lib/constants'

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Request interceptor: add language header
apiClient.interceptors.request.use((config) => {
  const language = localStorage.getItem('nexora-language') || 'en'
  config.headers['Accept-Language'] = language
  return config
})

// Response interceptor: handle errors gracefully
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 429) {
      console.warn('Rate limit reached. Please slow down.')
    } else if (error.response?.status >= 500) {
      console.error('Server error:', error.response?.status)
    }
    return Promise.reject(error)
  }
)

export default apiClient
