import React, { useState } from 'react'
import {
  ShieldAlert,
  ShieldCheck,
  ChevronDown,
  ChevronUp,
  AlertOctagon,
  AlertTriangle,
  Info,
  CheckCircle2,
} from 'lucide-react'
import { SecurityFinding } from '@/types'
import { Badge } from '@/components/ui/Badge'
import { cn } from '@/lib/utils'

export interface SecurityScanResultProps {
  findings: SecurityFinding[]
  isLoading?: boolean
}

export const SecurityScanResult: React.FC<SecurityScanResultProps> = ({
  findings,
  isLoading = false,
}) => {
  const [expandedId, setExpandedId] = useState<string | null>(null)
  const [filterSeverity, setFilterSeverity] = useState<string>('all')

  if (isLoading) {
    return (
      <div className="flex h-64 flex-col items-center justify-center rounded-xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-900 p-6 text-center">
        <div className="h-8 w-8 animate-spin rounded-full border-2 border-primary-500 border-t-transparent mb-3" />
        <p className="text-sm font-medium text-surface-700 dark:text-surface-300">
          Running Checkov security & CIS benchmark scan...
        </p>
        <span className="text-xs text-surface-400 mt-1">
          Evaluating 120+ static analysis rules against Terraform files.
        </span>
      </div>
    )
  }

  if (!findings || findings.length === 0) {
    return (
      <div className="flex h-64 flex-col items-center justify-center rounded-xl border border-dashed border-surface-300 dark:border-surface-700 p-6 text-center text-sm text-surface-400">
        <ShieldAlert className="h-10 w-10 mb-2 opacity-50 text-primary-500" />
        <p>No security scans conducted yet.</p>
        <span className="text-xs text-surface-500 mt-1">
          Click &quot;Run Checkov Scan&quot; to inspect IAC templates for compliance.
        </span>
      </div>
    )
  }

  const passedCount = findings.filter((f) => f.passed).length
  const failedCount = findings.filter((f) => !f.passed).length
  const score = Math.round((passedCount / findings.length) * 100)

  const filtered = findings.filter((f) => {
    if (filterSeverity === 'all') return true
    if (filterSeverity === 'failed') return !f.passed
    if (filterSeverity === 'passed') return f.passed
    return f.severity === filterSeverity
  })

  const getSeverityBadge = (severity: SecurityFinding['severity']) => {
    switch (severity) {
      case 'critical':
        return <Badge variant="error" size="sm" dot>CRITICAL</Badge>
      case 'high':
        return <Badge variant="error" size="sm" dot>HIGH</Badge>
      case 'medium':
        return <Badge variant="warning" size="sm" dot>MEDIUM</Badge>
      case 'low':
        return <Badge variant="info" size="sm">LOW</Badge>
      default:
        return <Badge variant="outline" size="sm">INFO</Badge>
    }
  }

  return (
    <div className="space-y-4">
      {/* Overview Score Box */}
      <div className="grid grid-cols-1 sm:grid-cols-4 gap-3">
        <div className="flex items-center gap-3 rounded-xl border border-surface-200 bg-white p-3 dark:border-surface-800 dark:bg-slate-900">
          <div
            className={cn(
              'flex h-11 w-11 items-center justify-center rounded-xl text-lg font-extrabold',
              score >= 80
                ? 'bg-emerald-50 text-emerald-600 dark:bg-emerald-950/60 dark:text-emerald-400'
                : score >= 60
                ? 'bg-amber-50 text-amber-600 dark:bg-amber-950/60 dark:text-amber-400'
                : 'bg-rose-50 text-rose-600 dark:bg-rose-950/60 dark:text-rose-400'
            )}
          >
            {score}%
          </div>
          <div>
            <div className="text-sm font-bold text-surface-900 dark:text-surface-100">
              Security Score
            </div>
            <div className="text-xs text-surface-400">Checkov Benchmark</div>
          </div>
        </div>

        <div className="flex items-center gap-3 rounded-xl border border-emerald-200 bg-emerald-50/70 p-3 dark:border-emerald-900/60 dark:bg-emerald-950/30">
          <ShieldCheck className="h-6 w-6 text-emerald-500 shrink-0" />
          <div>
            <div className="text-lg font-bold text-emerald-700 dark:text-emerald-400">
              {passedCount}
            </div>
            <div className="text-xs text-emerald-600/80 dark:text-emerald-300 font-medium">
              Passed Checks
            </div>
          </div>
        </div>

        <div className="flex items-center gap-3 rounded-xl border border-rose-200 bg-rose-50/70 p-3 dark:border-rose-900/60 dark:bg-rose-950/30">
          <AlertOctagon className="h-6 w-6 text-rose-500 shrink-0" />
          <div>
            <div className="text-lg font-bold text-rose-700 dark:text-rose-400">
              {failedCount}
            </div>
            <div className="text-xs text-rose-600/80 dark:text-rose-300 font-medium">
              Vulnerabilities
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2 rounded-xl border border-surface-200 bg-white p-2 dark:border-surface-800 dark:bg-slate-900">
          <div className="w-full">
            <span className="text-[10px] font-semibold uppercase text-surface-400 block px-1">
              Filter By
            </span>
            <select
              value={filterSeverity}
              onChange={(e) => setFilterSeverity(e.target.value)}
              className="mt-1 w-full rounded-lg border border-surface-200 bg-surface-50 p-1.5 text-xs text-surface-800 outline-none dark:border-surface-700 dark:bg-slate-800 dark:text-surface-200"
            >
              <option value="all">All Findings ({findings.length})</option>
              <option value="failed">Failed Only ({failedCount})</option>
              <option value="passed">Passed Only ({passedCount})</option>
              <option value="high">High Severity</option>
              <option value="medium">Medium Severity</option>
              <option value="low">Low Severity</option>
            </select>
          </div>
        </div>
      </div>

      {/* Findings List */}
      <div className="space-y-2">
        {filtered.map((finding) => {
          const isExpanded = expandedId === finding.id

          return (
            <div
              key={finding.id}
              className={cn(
                'rounded-xl border bg-white transition-all overflow-hidden dark:bg-slate-850',
                finding.passed
                  ? 'border-surface-200/80 dark:border-surface-800'
                  : 'border-amber-200/90 dark:border-amber-900/60'
              )}
            >
              <div
                onClick={() => setExpandedId(isExpanded ? null : finding.id)}
                className="flex items-center justify-between p-3.5 cursor-pointer hover:bg-surface-50 dark:hover:bg-surface-800/50"
              >
                <div className="flex items-center gap-3 min-w-0">
                  {finding.passed ? (
                    <CheckCircle2 className="h-4 w-4 text-emerald-500 shrink-0" />
                  ) : (
                    <AlertTriangle className="h-4 w-4 text-amber-500 shrink-0" />
                  )}

                  <div className="truncate">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs font-semibold text-surface-800 dark:text-surface-200">
                        {finding.checkId}
                      </span>
                      <span className="text-xs text-surface-500 dark:text-surface-400 truncate">
                        {finding.description}
                      </span>
                    </div>
                    <span className="font-mono text-[10px] text-surface-400 block mt-0.5">
                      Resource: {finding.resourceName}
                    </span>
                  </div>
                </div>

                <div className="flex items-center gap-2 shrink-0 ml-3">
                  {getSeverityBadge(finding.severity)}
                  {isExpanded ? (
                    <ChevronUp className="h-4 w-4 text-surface-400" />
                  ) : (
                    <ChevronDown className="h-4 w-4 text-surface-400" />
                  )}
                </div>
              </div>

              {isExpanded && (
                <div className="border-t border-surface-100 bg-surface-50/70 p-4 text-xs dark:border-surface-800 dark:bg-slate-900/80 space-y-2">
                  <div>
                    <span className="font-semibold text-surface-700 dark:text-surface-300">
                      Recommendation & Fix:
                    </span>
                    <p className="mt-1 text-surface-600 dark:text-surface-400 leading-relaxed">
                      {finding.recommendation}
                    </p>
                  </div>
                  <div className="flex items-center gap-2 pt-1 font-mono text-[11px] text-surface-400">
                    <Info className="h-3.5 w-3.5" />
                    <span>Resource Type: {finding.resourceType}</span>
                  </div>
                </div>
              )}
            </div>
          )
        })}
      </div>
    </div>
  )
}
