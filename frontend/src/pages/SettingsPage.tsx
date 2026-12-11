import React, { useEffect, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import {
  Activity,
  CheckCircle2,
  Cpu,
  Download,
  Loader2,
  RotateCcw,
  Save,
  Shield,
  Trash2,
} from 'lucide-react'
import { auditApi } from '@/api/audit'
import { chatApi } from '@/api/chat'
import { settingsApi } from '@/api/settings'
import { useChatStore } from '@/store/chat'
import { useSettingsStore } from '@/store/settings'
import { useToast } from '@/components/ui/Toast'
import type { LanguageCode } from '@/lib/constants'

export default function SettingsPage() {
  const { i18n } = useTranslation()
  const toast = useToast()
  const queryClient = useQueryClient()

  const { theme, language, setTheme, setLanguage, setAiProvider, setCloudProvider, resetSettings } =
    useSettingsStore()
  const setConversations = useChatStore((s) => s.setConversations)
  const setActiveConversation = useChatStore((s) => s.setActiveConversation)

  const [selectedTheme, setSelectedTheme] = useState(theme)
  const [selectedLang, setSelectedLang] = useState<LanguageCode>(language)

  const configQuery = useQuery({
    queryKey: ['settings-config'],
    queryFn: () => settingsApi.getConfig(),
  })

  const healthQuery = useQuery({
    queryKey: ['health-detailed'],
    queryFn: () => settingsApi.getDetailedHealth(),
  })

  useEffect(() => {
    if (configQuery.data) {
      setAiProvider(configQuery.data.aiProvider)
      setCloudProvider(configQuery.data.cloudProvider)
    }
  }, [configQuery.data, setAiProvider, setCloudProvider])

  const saveMutation = useMutation({
    mutationFn: () => settingsApi.updateConfig({ language: selectedLang, theme: selectedTheme }),
    onSuccess: () => {
      setTheme(selectedTheme)
      setLanguage(selectedLang)
      i18n.changeLanguage(selectedLang)
      queryClient.invalidateQueries({ queryKey: ['settings-config'] })
      toast.success('Preferences Saved', 'Theme and language updated in SQLite')
    },
    onError: () => toast.error('Failed to save settings'),
  })

  const clearChatsMutation = useMutation({
    mutationFn: () => chatApi.clearAllConversations(),
    onSuccess: () => {
      setConversations([])
      setActiveConversation(null)
      queryClient.invalidateQueries({ queryKey: ['recent-conversations'] })
      toast.success('Conversation History Cleared')
    },
    onError: () => toast.error('Failed to clear conversations'),
  })

  const handleTestConnection = async () => {
    try {
      const h = await settingsApi.getDetailedHealth()
      healthQuery.refetch()
      toast.success('Backend Connected', `Status: ${h.status}, DB: ${h.database}`)
    } catch {
      toast.error('Backend unreachable')
    }
  }

  const handleExportLogs = async () => {
    try {
      const data = await auditApi.listLogs({ limit: 100 })
      const blob = new Blob([JSON.stringify(data.items, null, 2)], { type: 'application/json' })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `nexora-audit-export.json`
      a.click()
      URL.revokeObjectURL(url)
      toast.success('Audit Logs Exported')
    } catch {
      toast.error('Failed to export logs')
    }
  }

  const cfg = configQuery.data

  return (
    <div className="space-y-6 max-w-4xl">
      <div>
        <h1 className="text-2xl font-bold text-surface-900 dark:text-white">Settings</h1>
        <p className="mt-1 text-sm text-surface-500 dark:text-surface-400">
          Manage appearance, language, runtime providers, and local workspace data.
        </p>
      </div>

      {/* Preferences Card */}
      <div className="rounded-2xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 p-6 space-y-5">
        <h2 className="text-base font-semibold text-surface-900 dark:text-white">
          Interface Preferences
        </h2>

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="text-xs font-medium text-surface-500 dark:text-surface-400">Theme</label>
            <select
              value={selectedTheme}
              onChange={(e) => setSelectedTheme(e.target.value as any)}
              className="mt-1.5 w-full rounded-xl border border-surface-200 dark:border-surface-700 bg-surface-50 dark:bg-slate-900 px-3 py-2 text-sm"
            >
              <option value="dark">Dark (Default SaaS)</option>
              <option value="light">Light</option>
              <option value="system">System Preference</option>
            </select>
          </div>

          <div>
            <label className="text-xs font-medium text-surface-500 dark:text-surface-400">
              Assistant Language
            </label>
            <select
              value={selectedLang}
              onChange={(e) => setSelectedLang(e.target.value as LanguageCode)}
              className="mt-1.5 w-full rounded-xl border border-surface-200 dark:border-surface-700 bg-surface-50 dark:bg-slate-900 px-3 py-2 text-sm"
            >
              <option value="en">English</option>
              <option value="hi">Hindi (हिन्दी)</option>
              <option value="hinglish">Hinglish</option>
            </select>
          </div>
        </div>

        <div className="flex justify-end">
          <button
            onClick={() => saveMutation.mutate()}
            disabled={saveMutation.isPending}
            className="inline-flex items-center gap-2 rounded-xl bg-primary-600 hover:bg-primary-700 px-4 py-2 text-xs font-semibold text-white"
          >
            {saveMutation.isPending ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Save className="h-3.5 w-3.5" />}
            Save Preferences
          </button>
        </div>
      </div>

      {/* Runtime Providers & Health */}
      <div className="rounded-2xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Cpu className="h-5 w-5 text-primary-500" />
            <h2 className="text-base font-semibold text-surface-900 dark:text-white">
              Active Providers &amp; Connectivity
            </h2>
          </div>

          <button
            onClick={handleTestConnection}
            className="inline-flex items-center gap-1.5 rounded-xl border border-surface-300 dark:border-surface-700 px-3 py-1.5 text-xs font-semibold hover:bg-surface-50 dark:hover:bg-surface-800"
          >
            <Activity className="h-3.5 w-3.5 text-emerald-500" />
            Test Connection
          </button>
        </div>

        <div className="grid gap-3 sm:grid-cols-3 text-xs">
          <div className="rounded-xl border border-surface-200 dark:border-surface-800 bg-surface-50/70 dark:bg-slate-900 p-3.5">
            <span className="text-surface-400 block">AI Provider</span>
            <span className="mt-1 inline-flex items-center gap-1.5 text-sm font-bold text-surface-900 dark:text-white uppercase">
              <CheckCircle2 className="h-4 w-4 text-emerald-500" />
              {cfg?.aiProvider || 'mock'}
            </span>
          </div>
          <div className="rounded-xl border border-surface-200 dark:border-surface-800 bg-surface-50/70 dark:bg-slate-900 p-3.5">
            <span className="text-surface-400 block">Cloud Provider</span>
            <span className="mt-1 inline-flex items-center gap-1.5 text-sm font-bold text-surface-900 dark:text-white uppercase">
              <CheckCircle2 className="h-4 w-4 text-emerald-500" />
              {cfg?.cloudProvider || 'mock'}
            </span>
          </div>
          <div className="rounded-xl border border-surface-200 dark:border-surface-800 bg-surface-50/70 dark:bg-slate-900 p-3.5">
            <span className="text-surface-400 block">Voice Engine</span>
            <span className="mt-1 inline-flex items-center gap-1.5 text-sm font-bold text-surface-900 dark:text-white uppercase">
              <CheckCircle2 className="h-4 w-4 text-emerald-500" />
              {cfg?.voiceProvider || 'browser'}
            </span>
          </div>
        </div>

        <div className="flex items-start gap-2 rounded-xl border border-primary-500/20 bg-primary-500/5 p-3 text-xs text-surface-500 dark:text-surface-300">
          <Shield className="h-4 w-4 text-primary-400 shrink-0 mt-0.5" />
          <span>
            API keys and cloud credentials remain strictly server-side in <code className="font-mono">.env</code> and are never exposed to the browser. SQLite status: <strong>{healthQuery.data?.database || 'checking'}</strong>.
          </span>
        </div>
      </div>

      {/* Data & Maintenance */}
      <div className="rounded-2xl border border-rose-500/30 bg-white dark:bg-slate-850 p-6 space-y-4">
        <h2 className="text-base font-semibold text-surface-900 dark:text-white">
          Workspace Data &amp; Exports
        </h2>
        <div className="flex flex-wrap gap-3">
          <button
            onClick={handleExportLogs}
            className="inline-flex items-center gap-2 rounded-xl border border-surface-300 dark:border-surface-700 px-4 py-2 text-xs font-semibold hover:bg-surface-50 dark:hover:bg-surface-800"
          >
            <Download className="h-3.5 w-3.5" />
            Export Audit Logs
          </button>

          <button
            onClick={() => clearChatsMutation.mutate()}
            disabled={clearChatsMutation.isPending}
            className="inline-flex items-center gap-2 rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-2 text-xs font-semibold text-rose-400 hover:bg-rose-500/20"
          >
            <Trash2 className="h-3.5 w-3.5" />
            Clear Conversation History
          </button>

          <button
            onClick={() => {
              resetSettings()
              setSelectedTheme('dark')
              setSelectedLang('en')
              i18n.changeLanguage('en')
              toast.info('Local preferences reset to defaults')
            }}
            className="inline-flex items-center gap-2 rounded-xl border border-surface-300 dark:border-surface-700 px-4 py-2 text-xs font-semibold hover:bg-surface-50 dark:hover:bg-surface-800"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Reset Local Preferences
          </button>
        </div>
      </div>
    </div>
  )
}
