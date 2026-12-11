import React from 'react'
import { Wrench, CheckCircle2, AlertTriangle, XCircle, Loader2 } from 'lucide-react'
import { cn } from '@/lib/utils'

export interface ToolStatusProps {
  toolName: string
  status: 'running' | 'success' | 'error' | 'pending_approval'
  output?: string
  className?: string
}

export const ToolStatus: React.FC<ToolStatusProps> = ({
  toolName,
  status,
  output,
  className,
}) => {
  const statusConfig = {
    running: {
      icon: <Loader2 className="h-4 w-4 text-primary-500 animate-spin" />,
      text: `Executing tool: ${toolName}...`,
      bg: 'bg-primary-50/70 border-primary-200 text-primary-800 dark:bg-primary-950/40 dark:border-primary-800 dark:text-primary-300',
    },
    success: {
      icon: <CheckCircle2 className="h-4 w-4 text-emerald-500" />,
      text: output || `Executed ${toolName} successfully`,
      bg: 'bg-emerald-50/70 border-emerald-200 text-emerald-800 dark:bg-emerald-950/40 dark:border-emerald-800 dark:text-emerald-300',
    },
    error: {
      icon: <XCircle className="h-4 w-4 text-rose-500" />,
      text: output || `Failed to execute ${toolName}`,
      bg: 'bg-rose-50/70 border-rose-200 text-rose-800 dark:bg-rose-950/40 dark:border-rose-800 dark:text-rose-300',
    },
    pending_approval: {
      icon: <AlertTriangle className="h-4 w-4 text-amber-500" />,
      text: `Action requires administrator approval: ${toolName}`,
      bg: 'bg-amber-50/70 border-amber-200 text-amber-800 dark:bg-amber-950/40 dark:border-amber-800 dark:text-amber-300',
    },
  }

  const current = statusConfig[status] || statusConfig.running

  return (
    <div
      className={cn(
        'my-2 flex items-start gap-2.5 rounded-lg border px-3 py-2 text-xs transition-all',
        current.bg,
        className
      )}
    >
      <div className="mt-0.5 shrink-0">{current.icon}</div>
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-1.5 font-medium">
          <Wrench className="h-3 w-3 opacity-60" />
          <span className="font-mono text-[11px]">{toolName}</span>
        </div>
        <p className="mt-0.5 text-xs opacity-90 truncate">{current.text}</p>
      </div>
    </div>
  )
}
