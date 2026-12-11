import React, { useState } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { Calculator, Cpu, DollarSign, Lightbulb, Loader2, TrendingDown } from 'lucide-react'
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { costsApi, type CostEstimateResult } from '@/api/costs'
import { useToast } from '@/components/ui/Toast'
import { formatCurrency } from '@/lib/utils'

const BAR_COLORS = ['#3b82f6', '#8b5cf6', '#10b981', '#f59e0b', '#06b6d4']

export default function CostsPage() {
  const toast = useToast()
  const [estimatePrompt, setEstimatePrompt] = useState(
    '2 EC2 t3.medium web servers with RDS PostgreSQL and S3 storage'
  )
  const [estimateResult, setEstimateResult] = useState<CostEstimateResult | null>(null)

  const summaryQuery = useQuery({
    queryKey: ['costs-summary'],
    queryFn: () => costsApi.getSummary(),
  })

  const breakdownQuery = useQuery({
    queryKey: ['costs-breakdown'],
    queryFn: () => costsApi.getBreakdown(),
  })

  const trendsQuery = useQuery({
    queryKey: ['costs-trends'],
    queryFn: () => costsApi.getTrends(),
  })

  const recommendationsQuery = useQuery({
    queryKey: ['costs-recommendations'],
    queryFn: () => costsApi.getRecommendations(),
  })

  const estimateMutation = useMutation({
    mutationFn: () => costsApi.estimateCost(estimatePrompt),
    onSuccess: (res) => {
      setEstimateResult(res)
      toast.success('Cost Estimate Calculated', `${formatCurrency(res.totalMonthly)}/month`)
    },
    onError: () => toast.error('Cost estimation failed'),
  })

  const summary = summaryQuery.data
  const breakdown = breakdownQuery.data

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold text-surface-900 dark:text-white">Cost Intelligence</h1>
            <span className="inline-flex items-center gap-1 rounded-full border border-amber-500/30 bg-amber-500/10 px-2.5 py-0.5 text-[11px] font-semibold text-amber-400">
              <Cpu className="h-3 w-3" /> SAMPLE BILLING DATA
            </span>
          </div>
          <p className="mt-1 text-sm text-surface-500 dark:text-surface-400">
            Track spending trends, inspect resource-wise breakdowns, and model architecture costs.
          </p>
        </div>
      </div>

      {/* Top KPI Row */}
      <div className="grid gap-4 sm:grid-cols-3">
        <div className="rounded-2xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 p-5">
          <div className="flex items-center justify-between text-xs text-surface-400">
            <span>Current Cycle Spend</span>
            <DollarSign className="h-4 w-4 text-primary-500" />
          </div>
          <div className="mt-2 text-2xl font-bold text-surface-900 dark:text-white">
            {formatCurrency(summary?.totalCost ?? 0)}
          </div>
          <div className="mt-1 text-xs text-surface-400">{summary?.billingPeriod || 'Last 30 Days'}</div>
        </div>

        <div className="rounded-2xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 p-5">
          <div className="flex items-center justify-between text-xs text-surface-400">
            <span>Month-over-Month</span>
            <TrendingDown className="h-4 w-4 text-emerald-500" />
          </div>
          <div className="mt-2 text-2xl font-bold text-emerald-400">
            {summary?.changePercentage ?? 0}%
          </div>
          <div className="mt-1 text-xs text-surface-400">
            Prev. month: {formatCurrency(summary?.previousMonthTotal ?? 0)}
          </div>
        </div>

        <div className="rounded-2xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 p-5">
          <div className="flex items-center justify-between text-xs text-surface-400">
            <span>Projected End-of-Month</span>
            <Lightbulb className="h-4 w-4 text-amber-400" />
          </div>
          <div className="mt-2 text-2xl font-bold text-surface-900 dark:text-white">
            {formatCurrency(summary?.projectedEomTotal ?? 0)}
          </div>
          <div className="mt-1 text-xs text-surface-400">
            Est. potential savings: $43.45/mo
          </div>
        </div>
      </div>

      {/* Charts */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-2xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 p-5">
          <h2 className="text-sm font-semibold text-surface-900 dark:text-white mb-4">
            6-Month Spend History
          </h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={trendsQuery.data || []}>
                <defs>
                  <linearGradient id="costAreaGrad" x1="0" y1="0" x2="0" y2="1">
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
                <Area type="monotone" dataKey="amount" stroke="#3b82f6" strokeWidth={2} fill="url(#costAreaGrad)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-2xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 p-5">
          <h2 className="text-sm font-semibold text-surface-900 dark:text-white mb-4">
            Spend by AWS Service
          </h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={breakdown?.services || []} layout="vertical" margin={{ left: 20 }}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.12} horizontal={false} />
                <XAxis type="number" tick={{ fontSize: 11, fill: '#94a3b8' }} axisLine={false} tickLine={false} />
                <YAxis
                  type="category"
                  dataKey="service"
                  width={95}
                  tick={{ fontSize: 11, fill: '#94a3b8' }}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0f172a',
                    border: '1px solid #334155',
                    borderRadius: '10px',
                    fontSize: '12px',
                    color: '#f8fafc',
                  }}
                />
                <Bar dataKey="cost" radius={[0, 6, 6, 0]}>
                  {(breakdown?.services || []).map((_, idx) => (
                    <Cell key={idx} fill={BAR_COLORS[idx % BAR_COLORS.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Resource-wise Breakdown + Recommendations */}
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-2xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 p-5">
          <h2 className="text-sm font-semibold text-surface-900 dark:text-white mb-3">
            Resource-Wise Cost Breakdown
          </h2>
          {(breakdown?.resources || []).length === 0 ? (
            <p className="text-xs text-surface-400 py-6 text-center">
              Visit Cloud Resources to sync demo inventory into SQLite.
            </p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-surface-200 dark:border-surface-800 text-[11px] uppercase text-surface-400">
                  <tr>
                    <th className="py-2">Resource</th>
                    <th className="py-2">Type</th>
                    <th className="py-2">Status</th>
                    <th className="py-2 text-right">Monthly</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-surface-100 dark:divide-surface-800">
                  {breakdown!.resources.map((r) => (
                    <tr key={r.id}>
                      <td className="py-2.5 font-medium text-surface-900 dark:text-surface-100">{r.name}</td>
                      <td className="py-2.5 font-mono text-surface-400">{r.resourceType}</td>
                      <td className="py-2.5 text-surface-500">{r.status}</td>
                      <td className="py-2.5 text-right font-semibold text-surface-900 dark:text-white">
                        {formatCurrency(r.monthlyCost)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <div className="rounded-2xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 p-5 space-y-3">
          <h2 className="text-sm font-semibold text-surface-900 dark:text-white">
            FinOps Optimization Recommendations
          </h2>
          {(recommendationsQuery.data || []).map((rec) => (
            <div
              key={rec.id}
              className="rounded-xl border border-surface-200 dark:border-surface-800 bg-surface-50/70 dark:bg-slate-900/70 p-3.5 space-y-1"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-semibold text-surface-900 dark:text-white">{rec.title}</span>
                <span className="rounded-full bg-emerald-500/15 px-2.5 py-0.5 text-[11px] font-bold text-emerald-400 shrink-0">
                  Save {formatCurrency(rec.estimatedMonthlySavings)}/mo
                </span>
              </div>
              <p className="text-xs text-surface-500 dark:text-surface-400">{rec.impact}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Interactive Cost Estimator */}
      <div className="rounded-2xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 p-5 space-y-4">
        <div className="flex items-center gap-2">
          <Calculator className="h-4 w-4 text-primary-500" />
          <h2 className="text-sm font-semibold text-surface-900 dark:text-white">
            Interactive Workload Cost Estimator
          </h2>
        </div>

        <div className="flex flex-col sm:flex-row gap-3">
          <input
            type="text"
            value={estimatePrompt}
            onChange={(e) => setEstimatePrompt(e.target.value)}
            placeholder="Describe your proposed AWS resources..."
            className="flex-1 rounded-xl border border-surface-200 dark:border-surface-700 bg-surface-50 dark:bg-slate-900 px-3.5 py-2 text-sm"
          />
          <button
            onClick={() => estimateMutation.mutate()}
            disabled={estimatePrompt.trim().length < 3 || estimateMutation.isPending}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-primary-600 hover:bg-primary-700 px-5 py-2 text-xs font-semibold text-white disabled:opacity-50"
          >
            {estimateMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Calculate Estimate'}
          </button>
        </div>

        {estimateResult && (
          <div className="rounded-xl border border-surface-200 dark:border-surface-800 bg-surface-50 dark:bg-slate-900 p-4 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="text-sm font-bold text-surface-900 dark:text-white">
                Estimated Monthly: {formatCurrency(estimateResult.totalMonthly)} · Annual:{' '}
                {formatCurrency(estimateResult.totalAnnual)}
              </div>
            </div>
            <div className="grid gap-2 sm:grid-cols-2">
              {estimateResult.items.map((item, i) => (
                <div key={i} className="rounded-lg border border-surface-200 dark:border-surface-800 p-3 text-xs">
                  <div className="flex justify-between font-semibold">
                    <span>{item.service}</span>
                    <span className="text-primary-400">{formatCurrency(item.monthlyCost)}/mo</span>
                  </div>
                  <p className="mt-1 text-surface-500 dark:text-surface-400">{item.description}</p>
                </div>
              ))}
            </div>
            <p className="text-[11px] text-surface-400">{estimateResult.disclaimer}</p>
          </div>
        )}
      </div>
    </div>
  )
}
