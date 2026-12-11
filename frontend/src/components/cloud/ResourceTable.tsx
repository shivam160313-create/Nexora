import React, { useState, useMemo } from 'react'
import { ArrowUpDown, ChevronRight, Server, Database, HardDrive, Key, Zap, Globe } from 'lucide-react'
import { CloudResource } from '@/types'
import { StatusBadge } from './StatusBadge'
import { formatCurrency, cn } from '@/lib/utils'

export interface ResourceTableProps {
  resources: CloudResource[]
  onSelectResource: (resource: CloudResource) => void
  selectedId?: string | null
}

type SortField = 'name' | 'resourceType' | 'region' | 'status' | 'costPerMonth'

export const ResourceTable: React.FC<ResourceTableProps> = ({
  resources,
  onSelectResource,
  selectedId,
}) => {
  const [sortField, setSortField] = useState<SortField>('costPerMonth')
  const [sortAsc, setSortAsc] = useState(false)

  const handleSort = (field: SortField) => {
    if (sortField === field) {
      setSortAsc(!sortAsc)
    } else {
      setSortField(field)
      setSortAsc(true)
    }
  }

  const sortedResources = useMemo(() => {
    return [...resources].sort((a, b) => {
      let aVal = a[sortField] ?? ''
      let bVal = b[sortField] ?? ''

      if (typeof aVal === 'string') {
        aVal = (aVal as string).toLowerCase()
        bVal = (bVal as string).toLowerCase()
      }

      if (aVal < bVal) return sortAsc ? -1 : 1
      if (aVal > bVal) return sortAsc ? 1 : -1
      return 0
    })
  }, [resources, sortField, sortAsc])

  const getSmallIcon = (type: string) => {
    const t = type.toLowerCase()
    if (t.includes('ec2')) return <Server className="h-3.5 w-3.5 text-primary-500" />
    if (t.includes('rds')) return <Database className="h-3.5 w-3.5 text-violet-500" />
    if (t.includes('s3')) return <HardDrive className="h-3.5 w-3.5 text-emerald-500" />
    if (t.includes('iam')) return <Key className="h-3.5 w-3.5 text-amber-500" />
    if (t.includes('lambda')) return <Zap className="h-3.5 w-3.5 text-orange-500" />
    return <Globe className="h-3.5 w-3.5 text-sky-500" />
  }

  return (
    <div className="overflow-x-auto rounded-xl border border-surface-200/90 bg-white shadow-sm dark:border-surface-800 dark:bg-slate-850">
      <table className="w-full text-left text-xs">
        <thead className="border-b border-surface-200/80 bg-surface-50 text-[11px] font-semibold uppercase tracking-wider text-surface-500 dark:border-surface-800 dark:bg-slate-900/80 dark:text-surface-400">
          <tr>
            <th
              onClick={() => handleSort('name')}
              className="py-3 pl-4 pr-3 cursor-pointer hover:text-surface-900 dark:hover:text-surface-100"
            >
              <div className="flex items-center gap-1.5">
                <span>Resource Name</span>
                <ArrowUpDown className="h-3 w-3" />
              </div>
            </th>
            <th
              onClick={() => handleSort('resourceType')}
              className="px-3 py-3 cursor-pointer hover:text-surface-900 dark:hover:text-surface-100"
            >
              <div className="flex items-center gap-1.5">
                <span>Type</span>
                <ArrowUpDown className="h-3 w-3" />
              </div>
            </th>
            <th
              onClick={() => handleSort('region')}
              className="px-3 py-3 cursor-pointer hover:text-surface-900 dark:hover:text-surface-100"
            >
              <div className="flex items-center gap-1.5">
                <span>Region</span>
                <ArrowUpDown className="h-3 w-3" />
              </div>
            </th>
            <th
              onClick={() => handleSort('status')}
              className="px-3 py-3 cursor-pointer hover:text-surface-900 dark:hover:text-surface-100"
            >
              <div className="flex items-center gap-1.5">
                <span>Status</span>
                <ArrowUpDown className="h-3 w-3" />
              </div>
            </th>
            <th
              onClick={() => handleSort('costPerMonth')}
              className="px-3 py-3 text-right cursor-pointer hover:text-surface-900 dark:hover:text-surface-100"
            >
              <div className="flex items-center justify-end gap-1.5">
                <span>Est. Cost</span>
                <ArrowUpDown className="h-3 w-3" />
              </div>
            </th>
            <th className="py-3 pl-3 pr-4 text-right">Action</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-surface-100 dark:divide-surface-800">
          {sortedResources.map((res) => {
            const isSelected = res.id === selectedId
            return (
              <tr
                key={res.id}
                onClick={() => onSelectResource(res)}
                className={cn(
                  'cursor-pointer transition-colors hover:bg-surface-50 dark:hover:bg-surface-800/50',
                  isSelected && 'bg-primary-50/60 dark:bg-primary-950/40'
                )}
              >
                <td className="py-3 pl-4 pr-3">
                  <div className="flex items-center gap-2">
                    {getSmallIcon(res.resourceType)}
                    <div>
                      <div className="font-semibold text-surface-900 dark:text-surface-100">
                        {res.name}
                      </div>
                      <div className="font-mono text-[10px] text-surface-400">
                        {res.resourceId}
                      </div>
                    </div>
                  </div>
                </td>
                <td className="px-3 py-3 text-surface-600 dark:text-surface-300">
                  {res.resourceType}
                </td>
                <td className="px-3 py-3">
                  <span className="rounded bg-surface-100 px-1.5 py-0.5 font-mono text-[10px] text-surface-600 dark:bg-surface-800 dark:text-surface-300">
                    {res.region}
                  </span>
                </td>
                <td className="px-3 py-3">
                  <StatusBadge status={res.status} />
                </td>
                <td className="px-3 py-3 text-right font-medium text-surface-900 dark:text-surface-100">
                  {formatCurrency(res.costPerMonth || 0)}
                  <span className="text-[10px] text-surface-400 font-normal">/mo</span>
                </td>
                <td className="py-3 pl-3 pr-4 text-right">
                  <button className="rounded p-1 text-surface-400 hover:text-primary-600 dark:hover:text-primary-400">
                    <ChevronRight className="h-4 w-4" />
                  </button>
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}
