import React from 'react'
import { Server, Database, HardDrive, Key, Zap, Globe, ArrowUpRight } from 'lucide-react'
import { CloudResource } from '@/types'
import { StatusBadge } from './StatusBadge'
import { formatCurrency, cn } from '@/lib/utils'

export interface ResourceCardProps {
  resource: CloudResource
  onClick?: () => void
  isSelected?: boolean
}

export const ResourceCard: React.FC<ResourceCardProps> = ({
  resource,
  onClick,
  isSelected = false,
}) => {
  const getTypeIcon = (type: string) => {
    const t = type.toLowerCase()
    if (t.includes('ec2') || t.includes('instance') || t.includes('server')) {
      return <Server className="h-4 w-4 text-primary-500" />
    }
    if (t.includes('rds') || t.includes('database') || t.includes('db')) {
      return <Database className="h-4 w-4 text-violet-500" />
    }
    if (t.includes('s3') || t.includes('bucket') || t.includes('storage')) {
      return <HardDrive className="h-4 w-4 text-emerald-500" />
    }
    if (t.includes('iam') || t.includes('role') || t.includes('policy')) {
      return <Key className="h-4 w-4 text-amber-500" />
    }
    if (t.includes('lambda') || t.includes('function')) {
      return <Zap className="h-4 w-4 text-orange-500" />
    }
    return <Globe className="h-4 w-4 text-sky-500" />
  }

  return (
    <div
      onClick={onClick}
      className={cn(
        'group cursor-pointer rounded-xl border bg-white p-4 shadow-sm transition-all hover:shadow-md dark:bg-slate-850',
        isSelected
          ? 'border-primary-500 ring-2 ring-primary-500/20'
          : 'border-surface-200/90 dark:border-surface-800 hover:border-surface-300 dark:hover:border-surface-700'
      )}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-surface-100 dark:bg-surface-800">
            {getTypeIcon(resource.resourceType)}
          </div>
          <div className="truncate">
            <h4 className="text-sm font-semibold text-surface-900 group-hover:text-primary-600 dark:text-surface-100 dark:group-hover:text-primary-400 truncate">
              {resource.name}
            </h4>
            <span className="font-mono text-[11px] text-surface-400 truncate block">
              {resource.resourceId}
            </span>
          </div>
        </div>
        <StatusBadge status={resource.status} />
      </div>

      <div className="mt-4 flex items-center justify-between border-t border-surface-100 dark:border-surface-800 pt-3 text-xs text-surface-500 dark:text-surface-400">
        <div className="flex items-center gap-1.5">
          <span className="rounded bg-surface-100 dark:bg-surface-800 px-1.5 py-0.5 text-[10px] font-mono text-surface-600 dark:text-surface-300">
            {resource.region}
          </span>
          <span className="text-[11px]">{resource.resourceType}</span>
        </div>

        <div className="flex items-center gap-1 font-semibold text-surface-800 dark:text-surface-200">
          <span>{formatCurrency(resource.costPerMonth || 0)}</span>
          <span className="text-[10px] text-surface-400 font-normal">/mo</span>
          <ArrowUpRight className="h-3 w-3 opacity-0 group-hover:opacity-100 transition-opacity ml-1" />
        </div>
      </div>
    </div>
  )
}
