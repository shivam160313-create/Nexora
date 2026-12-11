import React, { useState } from 'react'
import {
  ShieldAlert,
  Layers,
  DollarSign,
  ChevronDown,
  ChevronUp,
  CheckCircle,
  XCircle,
  PlusCircle,
  RefreshCw,
  Trash2,
} from 'lucide-react'
import { InfrastructurePlan } from '@/types'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { cn } from '@/lib/utils'

export interface PlanPreviewProps {
  plan: InfrastructurePlan
  approvalToken?: string
  onApprove?: (token: string) => void
  onCancel?: () => void
  isApproved?: boolean
}

export const PlanPreview: React.FC<PlanPreviewProps> = ({
  plan,
  approvalToken,
  onApprove,
  onCancel,
  isApproved = false,
}) => {
  const [expanded, setExpanded] = useState(false)
  const isHighRisk = plan.riskLevel.toLowerCase() === 'high' || plan.riskLevel.toLowerCase() === 'critical'

  const actionIcons = {
    create: <PlusCircle className="h-3.5 w-3.5 text-emerald-500" />,
    modify: <RefreshCw className="h-3.5 w-3.5 text-amber-500" />,
    delete: <Trash2 className="h-3.5 w-3.5 text-red-500" />,
  }

  const actionBadges = {
    create: 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/60 dark:text-emerald-300',
    modify: 'bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-950/60 dark:text-amber-300',
    delete: 'bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-950/60 dark:text-rose-300',
  }

  return (
    <div
      className={cn(
        'my-3 overflow-hidden rounded-xl border bg-white shadow-sm transition-all dark:bg-slate-900',
        isHighRisk
          ? 'border-amber-300/80 dark:border-amber-800/80 ring-1 ring-amber-400/20'
          : 'border-surface-200 dark:border-surface-700'
      )}
    >
      {/* Top Banner */}
      <div className="flex items-center justify-between border-b border-surface-100 bg-surface-50/70 px-4 py-3 dark:border-surface-800 dark:bg-slate-850">
        <div className="flex items-center gap-2">
          <Layers className="h-4 w-4 text-primary-500" />
          <span className="text-xs font-bold uppercase tracking-wider text-surface-700 dark:text-surface-300">
            Infrastructure Execution Plan
          </span>
        </div>
        <div className="flex items-center gap-2">
          <Badge
            variant={
              plan.riskLevel.toLowerCase() === 'critical'
                ? 'error'
                : plan.riskLevel.toLowerCase() === 'high'
                ? 'warning'
                : 'success'
            }
            size="sm"
            dot
          >
            {plan.riskLevel.toUpperCase()} RISK
          </Badge>
        </div>
      </div>

      {/* Plan Summary */}
      <div className="p-4 space-y-3">
        <div>
          <h4 className="text-sm font-semibold text-surface-900 dark:text-white">
            {plan.title}
          </h4>
          <p className="mt-1 text-xs text-surface-600 dark:text-surface-300 leading-relaxed">
            {plan.description}
          </p>
        </div>

        {/* Quick stats row */}
        <div className="grid grid-cols-2 gap-2 pt-2 border-t border-surface-100 dark:border-surface-800">
          <div className="flex items-center gap-2 text-xs text-surface-600 dark:text-surface-400">
            <DollarSign className="h-3.5 w-3.5 text-emerald-500" />
            <span>Estimated Cost:</span>
            <strong className="text-surface-900 dark:text-surface-100">{plan.estimatedCost}</strong>
          </div>
          <div className="flex items-center gap-2 text-xs text-surface-600 dark:text-surface-400">
            <ShieldAlert className="h-3.5 w-3.5 text-amber-500" />
            <span>Affected Resources:</span>
            <strong className="text-surface-900 dark:text-surface-100">{plan.resources.length}</strong>
          </div>
        </div>

        {/* Resources preview */}
        <div className="space-y-1.5 pt-1">
          {plan.resources.slice(0, expanded ? undefined : 2).map((res, i) => (
            <div
              key={i}
              className="flex items-center justify-between rounded-lg border border-surface-100 bg-surface-50/50 p-2 text-xs dark:border-surface-800 dark:bg-surface-800/40"
            >
              <div className="flex items-center gap-2 truncate">
                {actionIcons[res.action]}
                <span className="font-mono text-[11px] font-medium text-surface-700 dark:text-surface-200 truncate">
                  {res.name}
                </span>
                <span className="text-[10px] text-surface-400 shrink-0">({res.type})</span>
              </div>
              <span
                className={cn(
                  'rounded px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider border',
                  actionBadges[res.action]
                )}
              >
                {res.action}
              </span>
            </div>
          ))}
        </div>

        {plan.resources.length > 2 && (
          <button
            onClick={() => setExpanded(!expanded)}
            className="flex items-center gap-1 text-xs font-medium text-primary-600 hover:text-primary-700 dark:text-primary-400"
          >
            {expanded ? (
              <>
                Show fewer resources <ChevronUp className="h-3 w-3" />
              </>
            ) : (
              <>
                Show all {plan.resources.length} resources <ChevronDown className="h-3 w-3" />
              </>
            )}
          </button>
        )}

        {/* Approval Action Bar */}
        {plan.requiresApproval && !isApproved && approvalToken && (
          <div className="mt-4 flex items-center justify-end gap-2 pt-3 border-t border-surface-100 dark:border-surface-800">
            <Button
              variant="outline"
              size="sm"
              onClick={onCancel}
              leftIcon={<XCircle className="h-3.5 w-3.5" />}
            >
              Cancel
            </Button>
            <Button
              variant={isHighRisk ? 'destructive' : 'success'}
              size="sm"
              onClick={() => onApprove?.(approvalToken)}
              leftIcon={<CheckCircle className="h-3.5 w-3.5" />}
            >
              Approve & Execute
            </Button>
          </div>
        )}

        {isApproved && (
          <div className="flex items-center gap-1.5 text-xs text-emerald-600 dark:text-emerald-400 pt-2 font-medium">
            <CheckCircle className="h-4 w-4" />
            <span>Plan was approved and executed.</span>
          </div>
        )}
      </div>
    </div>
  )
}
