import React from 'react'
import { PlusCircle, RefreshCw, Trash2, AlertTriangle, ShieldCheck } from 'lucide-react'
import { TerraformPlanResult } from '@/types'
import { Button } from '@/components/ui/Button'
import { Tooltip, TooltipTrigger, TooltipContent, TooltipProvider } from '@/components/ui/Tooltip'

export interface PlanViewerProps {
  planResult: TerraformPlanResult | null
  isLoading?: boolean
}

export const PlanViewer: React.FC<PlanViewerProps> = ({ planResult, isLoading = false }) => {
  if (isLoading) {
    return (
      <div className="flex h-64 flex-col items-center justify-center rounded-xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-900 p-6 text-center">
        <div className="h-8 w-8 animate-spin rounded-full border-2 border-primary-500 border-t-transparent mb-3" />
        <p className="text-sm font-medium text-surface-700 dark:text-surface-300">
          Calculating Terraform execution plan...
        </p>
        <span className="text-xs text-surface-400 mt-1">
          Simulating AWS API calls and resolving dependency graph.
        </span>
      </div>
    )
  }

  if (!planResult) {
    return (
      <div className="flex h-64 flex-col items-center justify-center rounded-xl border border-dashed border-surface-300 dark:border-surface-700 p-6 text-center text-sm text-surface-400">
        <AlertTriangle className="h-10 w-10 mb-2 opacity-50 text-amber-500" />
        <p>No execution plan calculated yet.</p>
        <span className="text-xs text-surface-500 mt-1">
          Click &quot;Calculate Plan&quot; to dry-run changes against the target state.
        </span>
      </div>
    )
  }

  // Format lines with colors
  const formattedLines = planResult.rawOutput.split('\n').map((line, idx) => {
    let colorClass = 'text-surface-300'
    if (line.trim().startsWith('+')) {
      colorClass = 'text-emerald-400 bg-emerald-950/20'
    } else if (line.trim().startsWith('~')) {
      colorClass = 'text-amber-400 bg-amber-950/20'
    } else if (line.trim().startsWith('-')) {
      colorClass = 'text-rose-400 bg-rose-950/20'
    } else if (line.includes('Plan:')) {
      colorClass = 'text-primary-400 font-bold'
    }

    return (
      <div key={idx} className={`px-4 py-0.5 font-mono text-xs ${colorClass}`}>
        {line || ' '}
      </div>
    )
  })

  return (
    <div className="space-y-4">
      {/* Plan Stat Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-4 gap-3">
        <div className="flex items-center gap-3 rounded-xl border border-emerald-200 bg-emerald-50/70 p-3 dark:border-emerald-900/60 dark:bg-emerald-950/30">
          <PlusCircle className="h-6 w-6 text-emerald-500 shrink-0" />
          <div>
            <div className="text-lg font-bold text-emerald-700 dark:text-emerald-400">
              +{planResult.summary.add}
            </div>
            <div className="text-xs text-emerald-600/80 dark:text-emerald-300 font-medium">To Add</div>
          </div>
        </div>

        <div className="flex items-center gap-3 rounded-xl border border-amber-200 bg-amber-50/70 p-3 dark:border-amber-900/60 dark:bg-amber-950/30">
          <RefreshCw className="h-6 w-6 text-amber-500 shrink-0" />
          <div>
            <div className="text-lg font-bold text-amber-700 dark:text-amber-400">
              ~{planResult.summary.change}
            </div>
            <div className="text-xs text-amber-600/80 dark:text-amber-300 font-medium">To Modify</div>
          </div>
        </div>

        <div className="flex items-center gap-3 rounded-xl border border-rose-200 bg-rose-50/70 p-3 dark:border-rose-900/60 dark:bg-rose-950/30">
          <Trash2 className="h-6 w-6 text-rose-500 shrink-0" />
          <div>
            <div className="text-lg font-bold text-rose-700 dark:text-rose-400">
              -{planResult.summary.destroy}
            </div>
            <div className="text-xs text-rose-600/80 dark:text-rose-300 font-medium">To Destroy</div>
          </div>
        </div>

        <div className="flex items-center justify-between rounded-xl border border-surface-200 bg-white p-3 dark:border-surface-800 dark:bg-slate-900">
          <div>
            <div className="text-xs font-semibold text-surface-800 dark:text-surface-200">
              Apply Plan
            </div>
            <div className="text-[10px] text-surface-400">Zero-Touch Guardrail</div>
          </div>

          <TooltipProvider>
            <Tooltip>
              <TooltipTrigger asChild>
                <span>
                  <Button
                    size="sm"
                    disabled
                    variant="default"
                    className="cursor-not-allowed opacity-60 text-xs"
                  >
                    Apply
                  </Button>
                </span>
              </TooltipTrigger>
              <TooltipContent>
                <p>Requires manual deployment pipeline approval</p>
              </TooltipContent>
            </Tooltip>
          </TooltipProvider>
        </div>
      </div>

      {/* Terminal View Output */}
      <div className="overflow-hidden rounded-xl border border-surface-800 bg-slate-950 shadow-md">
        <div className="flex items-center justify-between border-b border-surface-800 bg-slate-900 px-4 py-2 text-xs font-mono text-surface-300">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-primary-400" />
            <span>terraform plan (stdout)</span>
          </div>
          <span className="text-[11px] text-surface-400">Exit code: 0 (No Errors)</span>
        </div>
        <div className="max-h-96 overflow-y-auto py-2 font-mono leading-relaxed">
          {formattedLines}
        </div>
      </div>
    </div>
  )
}
