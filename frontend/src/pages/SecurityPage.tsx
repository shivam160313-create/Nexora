import React, { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  AlertTriangle,
  CheckCircle2,
  Cpu,
  Loader2,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  Wrench,
} from 'lucide-react'
import { securityApi } from '@/api/security'
import { useToast } from '@/components/ui/Toast'
import { Badge } from '@/components/ui/Badge'

export default function SecurityPage() {
  const toast = useToast()
  const queryClient = useQueryClient()
  const [severityFilter, setSeverityFilter] = useState<string>('all')
  const [statusFilter, setStatusFilter] = useState<'all' | 'failed' | 'passed'>('all')

  const scoreQuery = useQuery({
    queryKey: ['security-score'],
    queryFn: () => securityApi.getScore(),
  })

  const summaryQuery = useQuery({
    queryKey: ['security-summary'],
    queryFn: () => securityApi.getSummary(),
  })

  const findingsQuery = useQuery({
    queryKey: ['security-findings', severityFilter, statusFilter],
    queryFn: () =>
      securityApi.getFindings({
        severity: severityFilter === 'all' ? undefined : severityFilter,
        passed: statusFilter === 'all' ? undefined : statusFilter === 'passed',
        limit: 50,
      }),
  })

  const scanMutation = useMutation({
    mutationFn: () => securityApi.runScan(),
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ['security-score'] })
      queryClient.invalidateQueries({ queryKey: ['security-summary'] })
      queryClient.invalidateQueries({ queryKey: ['security-findings'] })
      toast.success('Simulated Scan Complete', `Score: ${res.overallScore}% (${res.passed}/${res.totalChecks} passed)`)
    },
    onError: () => toast.error('Security scan failed'),
  })

  const remediateMutation = useMutation({
    mutationFn: (id: string) => securityApi.remediateFinding(id),
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ['security-score'] })
      queryClient.invalidateQueries({ queryKey: ['security-summary'] })
      queryClient.invalidateQueries({ queryKey: ['security-findings'] })
      toast.success('Simulated Remediation Applied', res.message)
    },
    onError: () => toast.error('Remediation failed'),
  })

  const score = scoreQuery.data
  const summary = summaryQuery.data
  const findings = findingsQuery.data?.findings || []

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold text-surface-900 dark:text-white">Security Center</h1>
            <span className="inline-flex items-center gap-1 rounded-full border border-amber-500/30 bg-amber-500/10 px-2.5 py-0.5 text-[11px] font-semibold text-amber-400">
              <Cpu className="h-3 w-3" /> SIMULATED CIS &amp; CHECKOV SCAN
            </span>
          </div>
          <p className="mt-1 text-sm text-surface-500 dark:text-surface-400">
            Evaluate cloud compliance posture, review severity findings, and simulate remediations.
          </p>
        </div>

        <button
          onClick={() => scanMutation.mutate()}
          disabled={scanMutation.isPending}
          className="inline-flex items-center gap-2 rounded-xl bg-primary-600 hover:bg-primary-700 px-4 py-2 text-xs font-semibold text-white transition-colors disabled:opacity-50"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${scanMutation.isPending ? 'animate-spin' : ''}`} />
          {scanMutation.isPending ? 'Scanning...' : 'Run Security Scan'}
        </button>
      </div>

      {/* Score & Benchmarks */}
      <div className="grid gap-4 lg:grid-cols-3">
        <div className="rounded-2xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 p-5 flex items-center gap-4">
          <div className="flex h-20 w-20 shrink-0 flex-col items-center justify-center rounded-2xl bg-gradient-to-br from-primary-600/20 to-violet-600/20 border border-primary-500/30">
            <span className="text-2xl font-extrabold text-primary-400">
              {score?.overallScore ?? 0}%
            </span>
            <span className="text-[10px] font-bold uppercase text-surface-400">
              Grade {score?.grade ?? '—'}
            </span>
          </div>
          <div className="space-y-1">
            <div className="text-sm font-semibold text-surface-900 dark:text-white">Overall Posture</div>
            <p className="text-xs text-surface-500 dark:text-surface-400">
              {score?.assessment || 'Evaluating compliance benchmarks...'}
            </p>
          </div>
        </div>

        <div className="rounded-2xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 p-5 grid grid-cols-2 gap-3">
          <div>
            <span className="text-xs text-surface-400">Open Findings</span>
            <div className="mt-1 text-2xl font-bold text-amber-400">{summary?.totalOpenFindings ?? 0}</div>
          </div>
          <div>
            <span className="text-xs text-surface-400">Passed Checks</span>
            <div className="mt-1 text-2xl font-bold text-emerald-400">{summary?.passedChecks ?? 0}</div>
          </div>
          <div className="col-span-2 flex flex-wrap gap-2 text-[11px]">
            <span className="rounded bg-rose-500/15 px-2 py-0.5 font-semibold text-rose-400">
              Critical: {summary?.severityCounts.critical ?? 0}
            </span>
            <span className="rounded bg-orange-500/15 px-2 py-0.5 font-semibold text-orange-400">
              High: {summary?.severityCounts.high ?? 0}
            </span>
            <span className="rounded bg-amber-500/15 px-2 py-0.5 font-semibold text-amber-400">
              Medium: {summary?.severityCounts.medium ?? 0}
            </span>
            <span className="rounded bg-sky-500/15 px-2 py-0.5 font-semibold text-sky-400">
              Low: {summary?.severityCounts.low ?? 0}
            </span>
          </div>
        </div>

        <div className="rounded-2xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 p-5 space-y-2.5">
          <div className="text-xs font-semibold uppercase tracking-wider text-surface-400">
            Compliance Benchmarks (Demo)
          </div>
          {Object.entries(score?.benchmarks || {}).map(([name, val]) => (
            <div key={name} className="space-y-1">
              <div className="flex justify-between text-xs">
                <span className="text-surface-700 dark:text-surface-300">{name.replace(/_/g, ' ')}</span>
                <span className="font-mono font-semibold text-surface-900 dark:text-white">{val}%</span>
              </div>
              <div className="h-1.5 w-full rounded-full bg-surface-200 dark:bg-slate-800 overflow-hidden">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-primary-500 to-emerald-500"
                  style={{ width: `${val}%` }}
                />
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Filter Bar */}
      <div className="flex flex-wrap items-center gap-3 rounded-xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 p-3">
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value as any)}
          className="rounded-lg border border-surface-200 dark:border-surface-700 bg-surface-50 dark:bg-slate-900 px-3 py-1.5 text-xs"
        >
          <option value="all">All Checks</option>
          <option value="failed">Open / Failed Only</option>
          <option value="passed">Compliant / Passed Only</option>
        </select>

        <select
          value={severityFilter}
          onChange={(e) => setSeverityFilter(e.target.value)}
          className="rounded-lg border border-surface-200 dark:border-surface-700 bg-surface-50 dark:bg-slate-900 px-3 py-1.5 text-xs"
        >
          <option value="all">All Severities</option>
          <option value="critical">Critical</option>
          <option value="high">High</option>
          <option value="medium">Medium</option>
          <option value="low">Low</option>
        </select>
      </div>

      {/* Findings List */}
      {findingsQuery.isLoading ? (
        <div className="flex justify-center py-12">
          <Loader2 className="h-6 w-6 animate-spin text-primary-500" />
        </div>
      ) : findings.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-surface-300 dark:border-surface-700 p-10 text-center text-xs text-surface-400">
          <ShieldCheck className="mx-auto h-9 w-9 text-emerald-500 mb-2" />
          No findings match the selected filter.
        </div>
      ) : (
        <div className="space-y-3">
          {findings.map((f) => (
            <div
              key={f.id}
              className={`rounded-2xl border bg-white dark:bg-slate-850 p-4 space-y-2.5 ${
                f.passed
                  ? 'border-surface-200 dark:border-surface-800'
                  : 'border-amber-500/30'
              }`}
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="flex items-start gap-3">
                  {f.passed ? (
                    <CheckCircle2 className="h-5 w-5 text-emerald-500 shrink-0 mt-0.5" />
                  ) : (
                    <AlertTriangle className="h-5 w-5 text-amber-500 shrink-0 mt-0.5" />
                  )}
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-xs font-bold text-primary-400">{f.checkId}</span>
                      <span className="text-sm font-semibold text-surface-900 dark:text-white">
                        {f.description}
                      </span>
                    </div>
                    <div className="mt-1 flex flex-wrap items-center gap-2 text-[11px] text-surface-400 font-mono">
                      <span>Resource: {f.resourceName}</span>
                      <span>·</span>
                      <span>Type: {f.resourceType}</span>
                    </div>
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  <Badge
                    variant={
                      f.severity === 'critical' || f.severity === 'high'
                        ? 'error'
                        : f.severity === 'medium'
                        ? 'warning'
                        : 'info'
                    }
                    size="sm"
                  >
                    {f.severity.toUpperCase()}
                  </Badge>
                  {!f.passed ? (
                    <button
                      onClick={() => remediateMutation.mutate(f.id)}
                      disabled={remediateMutation.isPending}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 px-3 py-1.5 text-xs font-semibold text-white transition-colors"
                    >
                      <Wrench className="h-3 w-3" />
                      Simulate Fix
                    </button>
                  ) : (
                    <span className="inline-flex items-center gap-1 rounded-lg bg-emerald-500/10 px-2.5 py-1 text-[11px] font-semibold text-emerald-400">
                      <ShieldAlert className="h-3 w-3" /> Compliant
                    </span>
                  )}
                </div>
              </div>

              <div className="rounded-xl bg-surface-50 dark:bg-slate-900/70 px-3.5 py-2.5 text-xs text-surface-600 dark:text-surface-300">
                <strong className="text-surface-800 dark:text-surface-200">Recommendation: </strong>
                {f.recommendation}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
