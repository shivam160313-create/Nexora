import apiClient from './client'
import type { CloudResource, ResourceSummary, MetricDataPoint } from '@/types'

export interface MetricPoint {
  timestamp: string
  cpu: number
  memory: number
}

export interface ResourceFilters {
  resourceType?: string
  status?: string
  region?: string
  search?: string
}

export interface CreateResourcePayload {
  name: string
  resource_type: string
  region: string
  status?: string
  cost_per_month?: number
}

export interface UpdateResourcePayload {
  name?: string
  status?: string
  region?: string
  cost_per_month?: number
}

function mapResource(raw: any): CloudResource {
  return {
    id: raw.id,
    provider: raw.provider || 'mock',
    resourceType: raw.resource_type ?? raw.resourceType ?? 'ec2',
    resourceId: raw.resource_id ?? raw.resourceId ?? raw.id,
    name: raw.name || 'Unnamed Resource',
    region: raw.region || 'us-east-1',
    status: raw.status || 'active',
    costPerMonth: raw.cost_per_month ?? raw.costPerMonth ?? 0,
    metadata: raw.metadata || {},
    lastSyncedAt: raw.last_synced_at ?? raw.lastSyncedAt ?? new Date().toISOString(),
  }
}

export const resourcesApi = {
  async listResources(filters?: ResourceFilters): Promise<CloudResource[]> {
    const params: Record<string, string> = {}
    if (filters?.resourceType && filters.resourceType !== 'all') {
      params.resource_type = filters.resourceType
    }
    if (filters?.status && filters.status !== 'all') {
      params.status = filters.status
    }
    if (filters?.region && filters.region !== 'all') {
      params.region = filters.region
    }
    const res = await apiClient.get('/resources', { params })
    const mapped = (Array.isArray(res.data) ? res.data : []).map(mapResource)
    if (filters?.search?.trim()) {
      const q = filters.search.toLowerCase()
      return mapped.filter(
        (r) =>
          r.name.toLowerCase().includes(q) ||
          r.resourceId.toLowerCase().includes(q) ||
          r.resourceType.toLowerCase().includes(q)
      )
    }
    return mapped
  },

  async getResource(id: string): Promise<CloudResource> {
    const res = await apiClient.get(`/resources/${id}`)
    return mapResource(res.data)
  },

  async createResource(payload: CreateResourcePayload): Promise<CloudResource> {
    const res = await apiClient.post('/resources', payload)
    return mapResource(res.data)
  },

  async updateResource(id: string, payload: UpdateResourcePayload): Promise<CloudResource> {
    const res = await apiClient.patch(`/resources/${id}`, payload)
    return mapResource(res.data)
  },

  async deleteResource(id: string): Promise<{ status: string; is_simulated: boolean }> {
    const res = await apiClient.delete(`/resources/${id}`)
    return res.data
  },

  async getResourceSummary(): Promise<ResourceSummary & { cloudProvider?: string }> {
    const res = await apiClient.get('/resources/summary')
    const d = res.data || {}
    return {
      totalResources: d.total_resources ?? d.totalResources ?? 0,
      byType: d.by_type ?? d.byType ?? {},
      byStatus: d.by_status ?? d.byStatus ?? {},
      totalMonthlyCost: d.total_monthly_cost ?? d.totalMonthlyCost ?? 0,
      cloudProvider: d.cloud_provider ?? 'mock',
    }
  },

  async syncResources(force = false): Promise<{ synced: number; lastSyncedAt: string; message?: string }> {
    const res = await apiClient.post('/resources/sync', { force })
    const d = res.data || {}
    return {
      synced: d.resources_synced ?? d.synced ?? 0,
      lastSyncedAt: d.synced_at ?? d.lastSyncedAt ?? new Date().toISOString(),
      message: d.message,
    }
  },

  async getResourceMetrics(
    resourceId: string,
    metricName = 'CPUUtilization',
    hours = 24
  ): Promise<MetricDataPoint[]> {
    const res = await apiClient.get(`/resources/${resourceId}/metrics`, {
      params: { metric_name: metricName, hours },
    })
    return (Array.isArray(res.data) ? res.data : []).map((p: any) => ({
      timestamp: p.timestamp,
      value: p.average ?? p.value ?? 0,
    }))
  },

  async getResourceMetricSeries(resourceId: string, hours = 24): Promise<MetricPoint[]> {
    const res = await apiClient.get(`/resources/${resourceId}/metrics`, {
      params: { metric_name: 'CPUUtilization', hours },
    })
    return (Array.isArray(res.data) ? res.data : []).map((p: any, idx: number) => {
      const cpu = Number(p.average ?? p.value ?? 20)
      const dt = p.timestamp ? new Date(p.timestamp) : new Date()
      const label = isNaN(dt.getTime())
        ? `${idx}h`
        : dt.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      return {
        timestamp: label,
        cpu: Math.round(cpu * 10) / 10,
        memory: Math.min(95, Math.round((cpu * 0.8 + 28) * 10) / 10),
      }
    })
  },
}
