import React, { useEffect, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  Cpu,
  LayoutGrid,
  List,
  Loader2,
  Play,
  Plus,
  RefreshCw,
  Search,
  Server,
  Square,
  Trash2,
  X,
} from 'lucide-react'
import { resourcesApi } from '@/api/resources'
import { useCloudStore } from '@/store/cloud'
import { ResourceCard } from '@/components/cloud/ResourceCard'
import { ResourceTable } from '@/components/cloud/ResourceTable'
import { MetricsChart } from '@/components/cloud/MetricsChart'
import { StatusBadge } from '@/components/cloud/StatusBadge'
import { useToast } from '@/components/ui/Toast'
import { formatCurrency, formatDate } from '@/lib/utils'
import type { CloudResource } from '@/types'

export default function ResourcesPage() {
  const queryClient = useQueryClient()
  const toast = useToast()

  const { setResources, selectedResourceId, setSelectedResourceId } = useCloudStore()

  const [viewMode, setViewMode] = useState<'table' | 'grid'>('table')
  const [search, setSearch] = useState('')
  const [typeFilter, setTypeFilter] = useState('all')
  const [statusFilter, setStatusFilter] = useState('all')
  const [createOpen, setCreateOpen] = useState(false)
  const [newName, setNewName] = useState('')
  const [newType, setNewType] = useState('ec2')
  const [newRegion, setNewRegion] = useState('us-east-1')

  const resourcesQuery = useQuery({
    queryKey: ['resources', typeFilter, statusFilter, search],
    queryFn: () =>
      resourcesApi.listResources({
        resourceType: typeFilter,
        status: statusFilter,
        search,
      }),
  })

  const summaryQuery = useQuery({
    queryKey: ['resources-summary'],
    queryFn: () => resourcesApi.getResourceSummary(),
  })

  useEffect(() => {
    if (resourcesQuery.data) {
      setResources(resourcesQuery.data)
    }
  }, [resourcesQuery.data, setResources])

  const selectedResource: CloudResource | null =
    (resourcesQuery.data || []).find((r) => r.id === selectedResourceId) ||
    (resourcesQuery.data || [])[0] ||
    null

  const metricsQuery = useQuery({
    queryKey: ['resource-metrics', selectedResource?.resourceId],
    queryFn: () => resourcesApi.getResourceMetricSeries(selectedResource!.resourceId, 24),
    enabled: Boolean(selectedResource?.resourceId),
  })

  const syncMutation = useMutation({
    mutationFn: () => resourcesApi.syncResources(true),
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ['resources'] })
      queryClient.invalidateQueries({ queryKey: ['resources-summary'] })
      toast.success('Inventory Synced', res.message || `${res.synced} resources synchronized`)
    },
    onError: () => toast.error('Failed to sync resources'),
  })

  const createMutation = useMutation({
    mutationFn: () =>
      resourcesApi.createResource({
        name: newName.trim(),
        resource_type: newType,
        region: newRegion,
        status: newType === 's3' || newType === 'iam_role' ? 'active' : 'running',
      }),
    onSuccess: (created) => {
      queryClient.invalidateQueries({ queryKey: ['resources'] })
      queryClient.invalidateQueries({ queryKey: ['resources-summary'] })
      setSelectedResourceId(created.id)
      setCreateOpen(false)
      setNewName('')
      toast.success('Simulated Resource Created', `${created.name} added to local demo inventory`)
    },
    onError: () => toast.error('Failed to create simulated resource'),
  })

  const toggleStatusMutation = useMutation({
    mutationFn: ({ id, nextStatus }: { id: string; nextStatus: string }) =>
      resourcesApi.updateResource(id, { status: nextStatus }),
    onSuccess: (updated) => {
      queryClient.invalidateQueries({ queryKey: ['resources'] })
      queryClient.invalidateQueries({ queryKey: ['resources-summary'] })
      toast.success('Simulated Status Updated', `${updated.name} is now ${updated.status}`)
    },
    onError: () => toast.error('Failed to update resource status'),
  })

  const deleteMutation = useMutation({
    mutationFn: (id: string) => resourcesApi.deleteResource(id),
    onSuccess: () => {
      setSelectedResourceId(null)
      queryClient.invalidateQueries({ queryKey: ['resources'] })
      queryClient.invalidateQueries({ queryKey: ['resources-summary'] })
      toast.success('Simulated Resource Deleted')
    },
    onError: () => toast.error('Failed to delete resource'),
  })

  const resources = resourcesQuery.data || []

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold text-surface-900 dark:text-white">Cloud Resources</h1>
            <span className="inline-flex items-center gap-1 rounded-full border border-amber-500/30 bg-amber-500/10 px-2.5 py-0.5 text-[11px] font-semibold text-amber-400">
              <Cpu className="h-3 w-3" /> DEMO INVENTORY
            </span>
          </div>
          <p className="mt-1 text-sm text-surface-500 dark:text-surface-400">
            Inspect tracked AWS infrastructure, 24h metrics, and safe local provisioning simulations.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => syncMutation.mutate()}
            disabled={syncMutation.isPending}
            className="inline-flex items-center gap-2 rounded-xl border border-surface-300 dark:border-surface-700 bg-white dark:bg-slate-850 px-3.5 py-2 text-xs font-semibold text-surface-700 dark:text-surface-200 hover:bg-surface-50 dark:hover:bg-surface-800 transition-colors disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${syncMutation.isPending ? 'animate-spin' : ''}`} />
            Sync Inventory
          </button>
          <button
            onClick={() => setCreateOpen(true)}
            className="inline-flex items-center gap-2 rounded-xl bg-primary-600 hover:bg-primary-700 px-3.5 py-2 text-xs font-semibold text-white transition-colors"
          >
            <Plus className="h-3.5 w-3.5" />
            Simulate Resource
          </button>
        </div>
      </div>

      {/* Summary Strip */}
      <div className="grid gap-3 sm:grid-cols-4">
        <div className="rounded-xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 p-4">
          <div className="text-xs text-surface-500 dark:text-surface-400">Total Resources</div>
          <div className="mt-1 text-xl font-bold text-surface-900 dark:text-white">
            {summaryQuery.data?.totalResources ?? resources.length}
          </div>
        </div>
        <div className="rounded-xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 p-4">
          <div className="text-xs text-surface-500 dark:text-surface-400">Running / Active</div>
          <div className="mt-1 text-xl font-bold text-emerald-500">
            {(summaryQuery.data?.byStatus?.running || 0) + (summaryQuery.data?.byStatus?.active || 0)}
          </div>
        </div>
        <div className="rounded-xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 p-4">
          <div className="text-xs text-surface-500 dark:text-surface-400">Stopped</div>
          <div className="mt-1 text-xl font-bold text-amber-500">
            {summaryQuery.data?.byStatus?.stopped || 0}
          </div>
        </div>
        <div className="rounded-xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 p-4">
          <div className="text-xs text-surface-500 dark:text-surface-400">Est. Monthly Cost</div>
          <div className="mt-1 text-xl font-bold text-surface-900 dark:text-white">
            {formatCurrency(summaryQuery.data?.totalMonthlyCost ?? 0)}
          </div>
        </div>
      </div>

      {/* Filter Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 p-3">
        <div className="flex flex-wrap items-center gap-2 flex-1">
          <div className="relative min-w-[220px] flex-1 max-w-sm">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-surface-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search name, ID, or type..."
              className="w-full rounded-lg border border-surface-200 dark:border-surface-700 bg-surface-50 dark:bg-slate-900 py-1.5 pl-9 pr-3 text-xs text-surface-900 dark:text-surface-100 focus:outline-none focus:ring-2 focus:ring-primary-500"
            />
          </div>

          <select
            value={typeFilter}
            onChange={(e) => setTypeFilter(e.target.value)}
            className="rounded-lg border border-surface-200 dark:border-surface-700 bg-surface-50 dark:bg-slate-900 px-2.5 py-1.5 text-xs text-surface-800 dark:text-surface-200"
          >
            <option value="all">All Types</option>
            <option value="ec2">EC2 Instances</option>
            <option value="s3">S3 Buckets</option>
            <option value="iam_role">IAM Roles</option>
            <option value="rds">RDS Databases</option>
          </select>

          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-lg border border-surface-200 dark:border-surface-700 bg-surface-50 dark:bg-slate-900 px-2.5 py-1.5 text-xs text-surface-800 dark:text-surface-200"
          >
            <option value="all">All Statuses</option>
            <option value="running">Running</option>
            <option value="active">Active</option>
            <option value="stopped">Stopped</option>
          </select>
        </div>

        <div className="flex items-center gap-1 rounded-lg border border-surface-200 dark:border-surface-700 p-0.5">
          <button
            onClick={() => setViewMode('table')}
            className={`rounded-md p-1.5 ${viewMode === 'table' ? 'bg-primary-600 text-white' : 'text-surface-400 hover:text-surface-200'}`}
            title="Table view"
          >
            <List className="h-3.5 w-3.5" />
          </button>
          <button
            onClick={() => setViewMode('grid')}
            className={`rounded-md p-1.5 ${viewMode === 'grid' ? 'bg-primary-600 text-white' : 'text-surface-400 hover:text-surface-200'}`}
            title="Grid view"
          >
            <LayoutGrid className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      {/* Main Split: Inventory + Details */}
      {resourcesQuery.isLoading ? (
        <div className="flex justify-center py-16">
          <Loader2 className="h-7 w-7 animate-spin text-primary-500" />
        </div>
      ) : resources.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-surface-300 dark:border-surface-700 p-12 text-center">
          <Server className="mx-auto h-10 w-10 text-surface-400 mb-3" />
          <p className="text-sm font-medium text-surface-700 dark:text-surface-300">No matching resources</p>
          <p className="mt-1 text-xs text-surface-500">Click Sync Inventory or Simulate Resource to populate demo infrastructure.</p>
        </div>
      ) : (
        <div className="grid gap-6 xl:grid-cols-3">
          <div className="xl:col-span-2">
            {viewMode === 'table' ? (
              <ResourceTable
                resources={resources}
                selectedId={selectedResource?.id}
                onSelectResource={(r) => setSelectedResourceId(r.id)}
              />
            ) : (
              <div className="grid gap-4 sm:grid-cols-2">
                {resources.map((r) => (
                  <ResourceCard
                    key={r.id}
                    resource={r}
                    isSelected={r.id === selectedResource?.id}
                    onClick={() => setSelectedResourceId(r.id)}
                  />
                ))}
              </div>
            )}
          </div>

          {/* Resource Inspector Panel */}
          {selectedResource && (
            <div className="rounded-2xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 p-5 space-y-4 h-fit">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h2 className="text-base font-bold text-surface-900 dark:text-white">
                    {selectedResource.name}
                  </h2>
                  <p className="font-mono text-[11px] text-surface-400">{selectedResource.resourceId}</p>
                </div>
                <StatusBadge status={selectedResource.status} />
              </div>

              <div className="grid grid-cols-2 gap-3 rounded-xl bg-surface-50 dark:bg-slate-900 p-3 text-xs">
                <div>
                  <span className="text-surface-400 block">Type</span>
                  <span className="font-semibold uppercase text-surface-800 dark:text-surface-200">
                    {selectedResource.resourceType}
                  </span>
                </div>
                <div>
                  <span className="text-surface-400 block">Region</span>
                  <span className="font-mono text-surface-800 dark:text-surface-200">{selectedResource.region}</span>
                </div>
                <div>
                  <span className="text-surface-400 block">Est. Cost</span>
                  <span className="font-semibold text-surface-800 dark:text-surface-200">
                    {formatCurrency(selectedResource.costPerMonth || 0)}/mo
                  </span>
                </div>
                <div>
                  <span className="text-surface-400 block">Last Synced</span>
                  <span className="text-surface-800 dark:text-surface-200">
                    {formatDate(selectedResource.lastSyncedAt)}
                  </span>
                </div>
              </div>

              {/* Demo Actions */}
              <div className="flex flex-wrap gap-2">
                {selectedResource.resourceType === 'ec2' && (
                  <button
                    onClick={() =>
                      toggleStatusMutation.mutate({
                        id: selectedResource.id,
                        nextStatus: selectedResource.status === 'running' ? 'stopped' : 'running',
                      })
                    }
                    disabled={toggleStatusMutation.isPending}
                    className="flex-1 inline-flex items-center justify-center gap-1.5 rounded-xl border border-surface-300 dark:border-surface-700 px-3 py-2 text-xs font-semibold hover:bg-surface-100 dark:hover:bg-surface-800 transition-colors"
                  >
                    {selectedResource.status === 'running' ? (
                      <>
                        <Square className="h-3.5 w-3.5 text-amber-500" /> Simulate Stop
                      </>
                    ) : (
                      <>
                        <Play className="h-3.5 w-3.5 text-emerald-500" /> Simulate Start
                      </>
                    )}
                  </button>
                )}
                <button
                  onClick={() => deleteMutation.mutate(selectedResource.id)}
                  disabled={deleteMutation.isPending}
                  className="inline-flex items-center justify-center gap-1.5 rounded-xl border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs font-semibold text-rose-400 hover:bg-rose-500/20 transition-colors"
                >
                  <Trash2 className="h-3.5 w-3.5" /> Remove (Demo)
                </button>
              </div>

              {/* Metrics Chart */}
              <div className="pt-2 border-t border-surface-200 dark:border-surface-800">
                {metricsQuery.isLoading ? (
                  <div className="flex h-48 items-center justify-center">
                    <Loader2 className="h-5 w-5 animate-spin text-primary-500" />
                  </div>
                ) : (
                  <MetricsChart
                    data={metricsQuery.data || []}
                    resourceName={selectedResource.name}
                  />
                )}
              </div>

              {/* Metadata JSON */}
              <div>
                <span className="text-[11px] font-semibold uppercase tracking-wider text-surface-400">
                  Resource Attributes
                </span>
                <pre className="mt-1.5 max-h-40 overflow-auto rounded-xl bg-slate-950 p-3 text-[11px] font-mono text-slate-300">
                  {JSON.stringify(selectedResource.metadata, null, 2)}
                </pre>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Simulate Resource Modal */}
      {createOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-2xl border border-surface-200 dark:border-surface-700 bg-white dark:bg-slate-900 p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-bold text-surface-900 dark:text-white">
                Simulate Cloud Resource
              </h3>
              <button onClick={() => setCreateOpen(false)} className="text-surface-400 hover:text-surface-200">
                <X className="h-4 w-4" />
              </button>
            </div>
            <p className="text-xs text-surface-500 dark:text-surface-400">
              Creates a simulated resource entry in your local SQLite demo inventory (no real AWS billing).
            </p>
            <div className="space-y-3">
              <div>
                <label className="text-xs font-medium text-surface-600 dark:text-surface-300">Resource Name</label>
                <input
                  type="text"
                  value={newName}
                  onChange={(e) => setNewName(e.target.value)}
                  placeholder="e.g., analytics-worker-01"
                  className="mt-1 w-full rounded-xl border border-surface-200 dark:border-surface-700 bg-surface-50 dark:bg-slate-800 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="text-xs font-medium text-surface-600 dark:text-surface-300">Type</label>
                  <select
                    value={newType}
                    onChange={(e) => setNewType(e.target.value)}
                    className="mt-1 w-full rounded-xl border border-surface-200 dark:border-surface-700 bg-surface-50 dark:bg-slate-800 px-3 py-2 text-sm"
                  >
                    <option value="ec2">EC2 Instance</option>
                    <option value="s3">S3 Bucket</option>
                    <option value="rds">RDS Database</option>
                    <option value="lambda">Lambda Function</option>
                  </select>
                </div>
                <div>
                  <label className="text-xs font-medium text-surface-600 dark:text-surface-300">Region</label>
                  <select
                    value={newRegion}
                    onChange={(e) => setNewRegion(e.target.value)}
                    className="mt-1 w-full rounded-xl border border-surface-200 dark:border-surface-700 bg-surface-50 dark:bg-slate-800 px-3 py-2 text-sm"
                  >
                    <option value="us-east-1">us-east-1</option>
                    <option value="us-west-2">us-west-2</option>
                    <option value="ap-south-1">ap-south-1</option>
                    <option value="eu-west-1">eu-west-1</option>
                  </select>
                </div>
              </div>
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button
                onClick={() => setCreateOpen(false)}
                className="rounded-xl border border-surface-300 dark:border-surface-700 px-4 py-2 text-xs font-semibold"
              >
                Cancel
              </button>
              <button
                onClick={() => createMutation.mutate()}
                disabled={newName.trim().length < 2 || createMutation.isPending}
                className="rounded-xl bg-primary-600 hover:bg-primary-700 px-4 py-2 text-xs font-semibold text-white disabled:opacity-50"
              >
                {createMutation.isPending ? 'Creating...' : 'Create Simulated Resource'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
