import React, { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Download, FileText, Loader2, RefreshCw, Search } from 'lucide-react'
import { auditApi } from '@/api/audit'
import { Badge } from '@/components/ui/Badge'
import { formatDate } from '@/lib/utils'

export default function AuditLogsPage() {
  const [actionType, setActionType] = useState('')
  const [riskLevel, setRiskLevel] = useState('')
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)

  const logsQuery = useQuery({
    queryKey: ['audit-logs', page, actionType, riskLevel],
    queryFn: () =>
      auditApi.listLogs({
        page,
        limit: 20,
        action_type: actionType || undefined,
        risk_level: riskLevel || undefined,
      }),
  })

  const items = (logsQuery.data?.items || []).filter((item) => {
    if (!search.trim()) return true
    const q = search.toLowerCase()
    return (
      item.inputSummary.toLowerCase().includes(q) ||
      (item.toolName || '').toLowerCase().includes(q) ||
      item.actionType.toLowerCase().includes(q)
    )
  })

  const handleExport = () => {
    const blob = new Blob([JSON.stringify(items, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `nexora-audit-logs-${new Date().toISOString().slice(0, 10)}.json`
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-surface-900 dark:text-white">Audit Logs</h1>
          <p className="mt-1 text-sm text-surface-500 dark:text-surface-400">
            Persistent SQLite audit trail of AI requests, approvals, Terraform runs, and resource actions.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => logsQuery.refetch()}
            className="inline-flex items-center gap-1.5 rounded-xl border border-surface-300 dark:border-surface-700 bg-white dark:bg-slate-850 px-3.5 py-2 text-xs font-semibold"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${logsQuery.isFetching ? 'animate-spin' : ''}`} />
            Refresh
          </button>
          <button
            onClick={handleExport}
            disabled={items.length === 0}
            className="inline-flex items-center gap-1.5 rounded-xl bg-primary-600 hover:bg-primary-700 px-3.5 py-2 text-xs font-semibold text-white disabled:opacity-40"
          >
            <Download className="h-3.5 w-3.5" />
            Export JSON
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap items-center gap-3 rounded-xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 p-3">
        <div className="relative min-w-[200px] flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-surface-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter logs by tool or summary..."
            className="w-full rounded-lg border border-surface-200 dark:border-surface-700 bg-surface-50 dark:bg-slate-900 py-1.5 pl-9 pr-3 text-xs"
          />
        </div>

        <select
          value={actionType}
          onChange={(e) => {
            setPage(1)
            setActionType(e.target.value)
          }}
          className="rounded-lg border border-surface-200 dark:border-surface-700 bg-surface-50 dark:bg-slate-900 px-3 py-1.5 text-xs"
        >
          <option value="">All Action Types</option>
          <option value="chat">Chat</option>
          <option value="tool_call">Tool Call / Approval</option>
          <option value="cloud_op">Cloud Operation</option>
          <option value="terraform">Terraform</option>
          <option value="security_scan">Security Scan</option>
          <option value="settings">Settings</option>
        </select>

        <select
          value={riskLevel}
          onChange={(e) => {
            setPage(1)
            setRiskLevel(e.target.value)
          }}
          className="rounded-lg border border-surface-200 dark:border-surface-700 bg-surface-50 dark:bg-slate-900 px-3 py-1.5 text-xs"
        >
          <option value="">All Risk Levels</option>
          <option value="low">Low</option>
          <option value="medium">Medium</option>
          <option value="high">High</option>
          <option value="critical">Critical</option>
        </select>
      </div>

      {/* Table */}
      <div className="overflow-x-auto rounded-2xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850">
        {logsQuery.isLoading ? (
          <div className="flex justify-center py-12">
            <Loader2 className="h-6 w-6 animate-spin text-primary-500" />
          </div>
        ) : items.length === 0 ? (
          <div className="p-12 text-center text-xs text-surface-400">
            <FileText className="mx-auto h-9 w-9 mb-2 opacity-40" />
            No audit log entries recorded yet.
          </div>
        ) : (
          <table className="w-full text-left text-xs">
            <thead className="border-b border-surface-200 dark:border-surface-800 bg-surface-50 dark:bg-slate-900/70 text-[11px] uppercase text-surface-400">
              <tr>
                <th className="py-3 pl-4 pr-3">Time</th>
                <th className="px-3 py-3">Action</th>
                <th className="px-3 py-3">Risk</th>
                <th className="px-3 py-3">Summary</th>
                <th className="px-3 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-surface-100 dark:divide-surface-800">
              {items.map((log) => (
                <tr key={log.id} className="hover:bg-surface-50/60 dark:hover:bg-slate-900/40">
                  <td className="py-3 pl-4 pr-3 whitespace-nowrap text-surface-400">
                    {formatDate(log.createdAt)}
                  </td>
                  <td className="px-3 py-3">
                    <div className="font-semibold text-surface-800 dark:text-surface-200 uppercase text-[11px]">
                      {log.actionType}
                    </div>
                    {log.toolName && (
                      <div className="font-mono text-[10px] text-primary-400">{log.toolName}</div>
                    )}
                  </td>
                  <td className="px-3 py-3">
                    <Badge
                      variant={
                        log.riskLevel === 'critical' || log.riskLevel === 'high'
                          ? 'error'
                          : log.riskLevel === 'medium'
                          ? 'warning'
                          : 'success'
                      }
                      size="sm"
                    >
                      {log.riskLevel.toUpperCase()}
                    </Badge>
                  </td>
                  <td className="px-3 py-3 max-w-md">
                    <div className="text-surface-800 dark:text-surface-200">{log.inputSummary}</div>
                    {log.resultSummary && (
                      <div className="text-[11px] text-surface-400 mt-0.5">{log.resultSummary}</div>
                    )}
                  </td>
                  <td className="px-3 py-3">
                    <span
                      className={`rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase ${
                        log.resultStatus === 'success'
                          ? 'bg-emerald-500/15 text-emerald-400'
                          : log.resultStatus === 'pending_approval'
                          ? 'bg-amber-500/15 text-amber-400'
                          : 'bg-rose-500/15 text-rose-400'
                      }`}
                    >
                      {log.resultStatus}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Pagination */}
      {(logsQuery.data?.total || 0) > 20 && (
        <div className="flex items-center justify-between text-xs text-surface-400">
          <span>
            Page {page} · Total {logsQuery.data?.total} entries
          </span>
          <div className="flex gap-2">
            <button
              disabled={page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="rounded-lg border border-surface-300 dark:border-surface-700 px-3 py-1 disabled:opacity-40"
            >
              Previous
            </button>
            <button
              disabled={page * 20 >= (logsQuery.data?.total || 0)}
              onClick={() => setPage((p) => p + 1)}
              className="rounded-lg border border-surface-300 dark:border-surface-700 px-3 py-1 disabled:opacity-40"
            >
              Next
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
