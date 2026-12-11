import React, { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link, useNavigate } from 'react-router-dom'
import {
  Activity,
  ArrowRight,
  CheckCircle2,
  Code2,
  Cpu,
  DollarSign,
  Layers,
  MessageSquare,
  Mic,
  RefreshCw,
  Send,
  Server,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
} from 'lucide-react'
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { auditApi } from '@/api/audit'
import { chatApi } from '@/api/chat'
import { costsApi } from '@/api/costs'
import { resourcesApi } from '@/api/resources'
import { securityApi } from '@/api/security'
import { settingsApi } from '@/api/settings'
import { useChatStore } from '@/store/chat'
import { SUGGESTED_PROMPTS } from '@/lib/constants'
import { formatCurrency, formatDate } from '@/lib/utils'

export default function DashboardPage() {
  const navigate = useNavigate()
  const [quickPrompt, setQuickPrompt] = useState('')
  const [creatingChat, setCreatingChat] = useState(false)
  const setActiveConversation = useChatStore((s) => s.setActiveConversation)

  const healthQuery = useQuery({
    queryKey: ['health'],
    queryFn: () => settingsApi.getDetailedHealth(),
  })

  const resourcesSummaryQuery = useQuery({
    queryKey: ['resources-summary'],
    queryFn: () => resourcesApi.getResourceSummary(),
  })

  const securityScoreQuery = useQuery({
    queryKey: ['security-score'],
    queryFn: () => securityApi.getScore(),
  })

  const securitySummaryQuery = useQuery({
    queryKey: ['security-summary'],
    queryFn: () => securityApi.getSummary(),
  })

  const costSummaryQuery = useQuery({
    queryKey: ['costs-summary'],
    queryFn: () => costsApi.getSummary(),
  })

  const costTrendsQuery = useQuery({
    queryKey: ['costs-trends'],
    queryFn: () => costsApi.getTrends(),
  })

  const conversationsQuery = useQuery({
    queryKey: ['recent-conversations'],
    queryFn: () => chatApi.listConversations({ limit: 4 }),
  })

  const auditQuery = useQuery({
    queryKey: ['recent-audit'],
    queryFn: () => auditApi.listLogs({ limit: 5 }),
  })

  const handleQuickPrompt = async (promptText: string) => {
    const text = promptText.trim()
    if (!text || creatingChat) return
    setCreatingChat(true)
    try {
      const conv = await chatApi.createConversation({
        title: text.split(' ').slice(0, 5).join(' '),
        language: localStorage.getItem('nexora-language') || 'en',
      })
      setActiveConversation(conv.id)
      navigate(`/chat/${conv.id}`)
    } finally {
      setCreatingChat(false)
    }
  }

  const refreshAll = () => {
    healthQuery.refetch()
    resourcesSummaryQuery.refetch()
    securityScoreQuery.refetch()
    securitySummaryQuery.refetch()
    costSummaryQuery.refetch()
    costTrendsQuery.refetch()
    conversationsQuery.refetch()
    auditQuery.refetch()
  }

  const isMock =
    healthQuery.data?.ai_provider === 'mock' ||
    healthQuery.data?.cloud_provider === 'mock'

  const modules = [
    {
      title: 'AI Copilot',
      path: '/chat',
      icon: MessageSquare,
      description: 'Natural language AWS ops, tool execution, and risk approvals.',
      accent: 'text-blue-400 bg-blue-500/10',
    },
    {
      title: 'Cloud Resources',
      path: '/resources',
      icon: Server,
      description: 'Inspect inventory, 24h CloudWatch metrics, and demo simulations.',
      accent: 'text-emerald-400 bg-emerald-500/10',
    },
    {
      title: 'Terraform Studio',
      path: '/terraform',
      icon: Code2,
      description: 'Generate HCL, validate syntax, preview plans, and simulate apply.',
      accent: 'text-violet-400 bg-violet-500/10',
    },
    {
      title: 'Security Center',
      path: '/security',
      icon: ShieldCheck,
      description: 'Review CIS & Checkov findings, posture score, and remediations.',
      accent: 'text-amber-400 bg-amber-500/10',
    },
    {
      title: 'Cost Intelligence',
      path: '/costs',
      icon: DollarSign,
      description: 'Analyze spend trends, resource breakdown, and FinOps savings.',
      accent: 'text-cyan-400 bg-cyan-500/10',
    },
    {
      title: 'Voice Assistant',
      path: '/voice',
      icon: Mic,
      description: 'Hands-free Web Speech voice commands and spoken responses.',
      accent: 'text-rose-400 bg-rose-500/10',
    },
  ]

  return (
    <div className="space-y-6">
      {/* Hero Command Center */}
      <section className="relative overflow-hidden rounded-2xl border border-indigo-500/20 bg-gradient-to-br from-slate-900 via-indigo-950/90 to-slate-900 p-6 md:p-8 text-white shadow-xl">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-2">
            <div className="inline-flex items-center gap-2 rounded-full border border-indigo-400/30 bg-indigo-500/15 px-3 py-1 text-xs font-medium text-indigo-200">
              <Layers className="h-3.5 w-3.5" />
              <span>ZERO-TOUCH CLOUD CONTROL PLANE</span>
            </div>
            <h1 className="text-2xl md:text-3xl font-bold tracking-tight">
              NEXORA Infrastructure Command Center
            </h1>
            <p className="max-w-2xl text-sm text-slate-300">
              Manage cloud resources, generate validated Terraform, monitor security posture, and optimize spend from one unified workspace.
            </p>
          </div>

          <div className="flex items-center gap-2">
            {isMock && (
              <span className="inline-flex items-center gap-1.5 rounded-full border border-amber-400/40 bg-amber-500/15 px-3 py-1 text-xs font-semibold text-amber-300">
                <Cpu className="h-3.5 w-3.5" /> LOCAL DEMO / MOCK MODE
              </span>
            )}
            <button
              onClick={refreshAll}
              className="inline-flex items-center gap-1.5 rounded-xl border border-white/15 bg-white/10 px-3 py-1.5 text-xs font-medium text-white hover:bg-white/20 transition-colors"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Refresh
            </button>
          </div>
        </div>

        {/* Quick AI Prompt Bar */}
        <form
          onSubmit={(e) => {
            e.preventDefault()
            handleQuickPrompt(quickPrompt)
          }}
          className="mt-6 flex flex-col sm:flex-row gap-2"
        >
          <div className="relative flex-1">
            <Sparkles className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-indigo-300" />
            <input
              type="text"
              value={quickPrompt}
              onChange={(e) => setQuickPrompt(e.target.value)}
              placeholder="Ask NEXORA to inspect EC2 instances, generate Terraform, or run a security scan..."
              className="w-full rounded-xl border border-white/15 bg-slate-950/60 py-2.5 pl-10 pr-4 text-sm text-white placeholder-slate-400 focus:border-indigo-400 focus:outline-none"
            />
          </div>
          <button
            type="submit"
            disabled={creatingChat}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-primary-600 hover:bg-primary-500 px-5 py-2.5 text-sm font-semibold text-white transition-colors disabled:opacity-50"
          >
            <Send className="h-4 w-4" />
            Open in Chat
          </button>
        </form>

        <div className="mt-3 flex flex-wrap gap-2">
          {SUGGESTED_PROMPTS.slice(0, 4).map((p) => (
            <button
              key={p}
              onClick={() => handleQuickPrompt(p)}
              className="rounded-lg border border-white/10 bg-white/5 px-2.5 py-1 text-xs text-slate-300 hover:bg-white/15 hover:text-white transition-colors"
            >
              {p}
            </button>
          ))}
        </div>
      </section>

      {/* Live KPI Cards */}
      <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Link
          to="/resources"
          className="rounded-2xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 p-5 hover:border-primary-500/50 transition-colors"
        >
          <div className="flex items-center justify-between text-xs font-medium text-surface-500 dark:text-surface-400">
            <span>Tracked Resources</span>
            <Server className="h-4 w-4 text-primary-500" />
          </div>
          <div className="mt-2 text-2xl font-bold text-surface-900 dark:text-white">
            {resourcesSummaryQuery.isLoading ? '—' : resourcesSummaryQuery.data?.totalResources ?? 0}
          </div>
          <div className="mt-1 text-xs text-surface-500 dark:text-surface-400">
            {Object.entries(resourcesSummaryQuery.data?.byType || {})
              .map(([k, v]) => `${v} ${k.toUpperCase()}`)
              .join(' · ') || 'Loading inventory...'}
          </div>
        </Link>

        <Link
          to="/security"
          className="rounded-2xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 p-5 hover:border-primary-500/50 transition-colors"
        >
          <div className="flex items-center justify-between text-xs font-medium text-surface-500 dark:text-surface-400">
            <span>Security Score</span>
            <ShieldAlert className="h-4 w-4 text-amber-500" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-2xl font-bold text-surface-900 dark:text-white">
              {securityScoreQuery.isLoading ? '—' : `${securityScoreQuery.data?.overallScore ?? 0}%`}
            </span>
            {securityScoreQuery.data?.grade && (
              <span className="rounded-md bg-amber-500/15 px-2 py-0.5 text-xs font-bold text-amber-400">
                Grade {securityScoreQuery.data.grade}
              </span>
            )}
          </div>
          <div className="mt-1 text-xs text-surface-500 dark:text-surface-400">
            {securitySummaryQuery.data?.totalOpenFindings ?? 0} open findings (simulated)
          </div>
        </Link>

        <Link
          to="/costs"
          className="rounded-2xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 p-5 hover:border-primary-500/50 transition-colors"
        >
          <div className="flex items-center justify-between text-xs font-medium text-surface-500 dark:text-surface-400">
            <span>Monthly Cloud Spend</span>
            <DollarSign className="h-4 w-4 text-emerald-500" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-2xl font-bold text-surface-900 dark:text-white">
              {costSummaryQuery.isLoading
                ? '—'
                : formatCurrency(costSummaryQuery.data?.totalCost ?? 0)}
            </span>
            <span className="text-xs font-semibold text-emerald-400">
              {costSummaryQuery.data?.changePercentage ?? 0}% MoM
            </span>
          </div>
          <div className="mt-1 text-xs text-surface-500 dark:text-surface-400">
            Sample billing data · EOM est.{' '}
            {formatCurrency(costSummaryQuery.data?.projectedEomTotal ?? 0)}
          </div>
        </Link>

        <Link
          to="/settings"
          className="rounded-2xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 p-5 hover:border-primary-500/50 transition-colors"
        >
          <div className="flex items-center justify-between text-xs font-medium text-surface-500 dark:text-surface-400">
            <span>Backend &amp; Database</span>
            <Activity className="h-4 w-4 text-emerald-500" />
          </div>
          <div className="mt-2 flex items-center gap-2 text-2xl font-bold text-surface-900 dark:text-white">
            <CheckCircle2 className="h-5 w-5 text-emerald-500" />
            <span>{healthQuery.data?.status === 'ok' ? 'Healthy' : 'Checking'}</span>
          </div>
          <div className="mt-1 text-xs text-surface-500 dark:text-surface-400">
            SQLite: {healthQuery.data?.database ?? '...'} · v{healthQuery.data?.version ?? '1.0.0'}
          </div>
        </Link>
      </section>

      {/* Charts + Recent Activity */}
      <section className="grid gap-6 lg:grid-cols-3">
        <div className="lg:col-span-2 rounded-2xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 p-5">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="text-sm font-semibold text-surface-900 dark:text-white">
                6-Month Spend Trajectory
              </h2>
              <p className="text-xs text-surface-500 dark:text-surface-400">
                Sample historical cost overview (USD)
              </p>
            </div>
            <Link
              to="/costs"
              className="text-xs font-medium text-primary-500 hover:text-primary-400 inline-flex items-center gap-1"
            >
              Full Breakdown <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </div>
          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={costTrendsQuery.data || []}>
                <defs>
                  <linearGradient id="dashCostGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.35} />
                    <stop offset="95%" stopColor="#3b82f6" stopOpacity={0.0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" opacity={0.12} vertical={false} />
                <XAxis dataKey="month" tick={{ fontSize: 11, fill: '#94a3b8' }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fontSize: 11, fill: '#94a3b8' }} axisLine={false} tickLine={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    border: '1px solid #334155',
                    borderRadius: '10px',
                    fontSize: '12px',
                    color: '#f8fafc',
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="amount"
                  stroke="#3b82f6"
                  strokeWidth={2}
                  fill="url(#dashCostGrad)"
                  name="Monthly Cost ($)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-2xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 p-5 flex flex-col">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-semibold text-surface-900 dark:text-white">
              Recent Audit Activity
            </h2>
            <Link to="/logs" className="text-xs font-medium text-primary-500 hover:text-primary-400">
              View All
            </Link>
          </div>
          <div className="flex-1 space-y-2.5 overflow-y-auto">
            {(auditQuery.data?.items || []).length === 0 ? (
              <p className="text-xs text-surface-400 py-8 text-center">
                No audit events recorded yet. Interact with Chat, Resources, or Terraform to see logs.
              </p>
            ) : (
              auditQuery.data?.items.map((log) => (
                <div
                  key={log.id}
                  className="rounded-xl border border-surface-200/70 dark:border-surface-800 bg-surface-50/60 dark:bg-slate-900/60 p-2.5 text-xs"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-surface-800 dark:text-surface-200 uppercase text-[10px]">
                      {log.actionType} {log.toolName ? `· ${log.toolName}` : ''}
                    </span>
                    <span className="text-[10px] text-surface-400">{formatDate(log.createdAt)}</span>
                  </div>
                  <p className="mt-1 text-surface-600 dark:text-surface-400 line-clamp-1">
                    {log.inputSummary}
                  </p>
                </div>
              ))
            )}
          </div>
        </div>
      </section>

      {/* Modules Grid */}
      <section>
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wider text-surface-500 dark:text-surface-400">
          Workspace Modules
        </h2>
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {modules.map((m) => {
            const Icon = m.icon
            return (
              <Link
                key={m.path}
                to={m.path}
                className="group rounded-2xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 p-5 transition-all hover:-translate-y-0.5 hover:border-primary-500/50 hover:shadow-md"
              >
                <div className={`mb-3 flex h-10 w-10 items-center justify-center rounded-xl ${m.accent}`}>
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="text-sm font-semibold text-surface-900 dark:text-white">{m.title}</h3>
                <p className="mt-1 text-xs text-surface-500 dark:text-surface-400">{m.description}</p>
                <div className="mt-3 inline-flex items-center gap-1 text-xs font-medium text-primary-500">
                  Open <ArrowRight className="h-3.5 w-3.5 transition-transform group-hover:translate-x-1" />
                </div>
              </Link>
            )
          })}
        </div>
      </section>
    </div>
  )
}
