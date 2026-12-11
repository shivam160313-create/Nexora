import React, { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { CheckCircle2, Code2, Cpu, Loader2, Rocket, RotateCcw, ChevronDown, ChevronUp } from 'lucide-react'
import { terraformApi } from '@/api/terraform'
import { useToast } from '@/components/ui/Toast'
import { formatDate } from '@/lib/utils'

export default function DeploymentsPage() {
  const toast = useToast()
  const queryClient = useQueryClient()
  const [expandedId, setExpandedId] = useState<string | null>(null)

  const deploymentsQuery = useQuery({
    queryKey: ['terraform-deployments'],
    queryFn: () => terraformApi.getDeployments(),
  })

  const rollbackMutation = useMutation({
    mutationFn: (id: string) => terraformApi.rollbackDeployment(id),
    onSuccess: (dep) => {
      queryClient.invalidateQueries({ queryKey: ['terraform-deployments'] })
      toast.info('Simulated Rollback Applied', `Deployment "${dep.name}" marked rolled_back`)
    },
    onError: () => toast.error('Rollback failed'),
  })

  const deployments = deploymentsQuery.data || []

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold text-surface-900 dark:text-white">Deployments</h1>
            <span className="inline-flex items-center gap-1 rounded-full border border-amber-500/30 bg-amber-500/10 px-2.5 py-0.5 text-[11px] font-semibold text-amber-400">
              <Cpu className="h-3 w-3" /> SIMULATED EXECUTION HISTORY
            </span>
          </div>
          <p className="mt-1 text-sm text-surface-500 dark:text-surface-400">
            Track simulated Terraform applies persisted in SQLite and test safe rollbacks.
          </p>
        </div>

        <Link
          to="/terraform"
          className="inline-flex items-center gap-2 rounded-xl bg-primary-600 hover:bg-primary-700 px-4 py-2 text-xs font-semibold text-white transition-colors"
        >
          <Code2 className="h-4 w-4" />
          New Terraform Deployment
        </Link>
      </div>

      {deploymentsQuery.isLoading ? (
        <div className="flex justify-center py-16">
          <Loader2 className="h-7 w-7 animate-spin text-primary-500" />
        </div>
      ) : deployments.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-surface-300 dark:border-surface-700 p-12 text-center space-y-3">
          <Rocket className="mx-auto h-10 w-10 text-surface-400" />
          <h2 className="text-base font-semibold text-surface-800 dark:text-surface-200">
            No Simulated Deployments Recorded
          </h2>
          <p className="text-xs text-surface-500 max-w-md mx-auto">
            Open Terraform Workspace, generate HCL, and click &quot;Simulate Apply&quot; to create a tracked deployment record.
          </p>
          <Link
            to="/terraform"
            className="inline-flex items-center gap-2 rounded-xl bg-primary-600 hover:bg-primary-700 px-4 py-2 text-xs font-semibold text-white"
          >
            Go to Terraform Workspace
          </Link>
        </div>
      ) : (
        <div className="space-y-3">
          {deployments.map((dep) => {
            const isExpanded = expandedId === dep.id
            return (
              <div
                key={dep.id}
                className="rounded-2xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 overflow-hidden"
              >
                <div className="flex flex-wrap items-center justify-between gap-3 p-4">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <CheckCircle2
                        className={`h-4 w-4 ${
                          dep.status === 'success' ? 'text-emerald-500' : 'text-amber-500'
                        }`}
                      />
                      <span className="font-semibold text-sm text-surface-900 dark:text-white">
                        {dep.name}
                      </span>
                      <span className="rounded bg-surface-100 dark:bg-slate-800 px-2 py-0.5 font-mono text-[10px] text-surface-500 dark:text-surface-300">
                        {dep.provider}/{dep.region}
                      </span>
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase ${
                          dep.status === 'success'
                            ? 'bg-emerald-500/15 text-emerald-400'
                            : 'bg-amber-500/15 text-amber-400'
                        }`}
                      >
                        {dep.status}
                      </span>
                    </div>
                    <p className="text-xs text-surface-500 dark:text-surface-400">{dep.description}</p>
                  </div>

                  <div className="flex items-center gap-2">
                    <span className="text-xs text-surface-400">{formatDate(dep.createdAt)}</span>
                    {dep.status === 'success' && (
                      <button
                        onClick={() => rollbackMutation.mutate(dep.id)}
                        disabled={rollbackMutation.isPending}
                        className="inline-flex items-center gap-1 rounded-lg border border-amber-500/30 bg-amber-500/10 px-2.5 py-1.5 text-xs font-semibold text-amber-400 hover:bg-amber-500/20"
                      >
                        <RotateCcw className="h-3.5 w-3.5" />
                        Simulate Rollback
                      </button>
                    )}
                    <button
                      onClick={() => setExpandedId(isExpanded ? null : dep.id)}
                      className="rounded-lg border border-surface-200 dark:border-surface-700 p-1.5 text-surface-400 hover:text-surface-200"
                    >
                      {isExpanded ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
                    </button>
                  </div>
                </div>

                {isExpanded && (
                  <div className="border-t border-surface-200 dark:border-surface-800 bg-slate-950 p-4 space-y-3">
                    {dep.terraformPlan && (
                      <div>
                        <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-1">
                          Execution Output
                        </div>
                        <pre className="text-xs font-mono text-emerald-300 overflow-x-auto">
                          {dep.terraformPlan}
                        </pre>
                      </div>
                    )}
                    {dep.terraformConfig && (
                      <div>
                        <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 mb-1">
                          Applied HCL Snapshot
                        </div>
                        <pre className="max-h-64 overflow-auto text-xs font-mono text-slate-300">
                          {dep.terraformConfig}
                        </pre>
                      </div>
                    )}
                  </div>
                )}
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
