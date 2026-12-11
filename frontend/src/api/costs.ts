import apiClient from './client'
import type { CostItem, CostTrend } from '@/types'

export interface CostSummaryResponse {
  billingPeriod: string
  currency: string
  totalCost: number
  previousMonthTotal: number
  changePercentage: number
  projectedEomTotal: number
  serviceBreakdown: Record<string, number>
  isSampleData: boolean
}

export interface CostBreakdownResponse {
  currency: string
  total: number
  services: Array<{ service: string; cost: number; percentage: number }>
  resources: Array<{
    id: string
    name: string
    resourceId: string
    resourceType: string
    region: string
    status: string
    monthlyCost: number
  }>
  isSampleData: boolean
}

export interface CostRecommendation {
  id: string
  title: string
  category: string
  priority: 'high' | 'medium' | 'low'
  estimatedMonthlySavings: number
  impact: string
  isSampleData: boolean
}

export interface CostEstimateResult {
  totalMonthly: number
  totalAnnual: number
  currency: string
  items: CostItem[]
  disclaimer: string
  generatedAt: string
}

export const costsApi = {
  async getSummary(): Promise<CostSummaryResponse> {
    const res = await apiClient.get('/costs/summary')
    const d = res.data || {}
    return {
      billingPeriod: d.billing_period ?? 'Last 30 Days',
      currency: d.currency ?? 'USD',
      totalCost: d.total_cost ?? 0,
      previousMonthTotal: d.previous_month_total ?? 0,
      changePercentage: d.change_percentage ?? 0,
      projectedEomTotal: d.projected_eom_total ?? 0,
      serviceBreakdown: d.service_breakdown ?? {},
      isSampleData: d.is_sample_data ?? true,
    }
  },

  async getBreakdown(): Promise<CostBreakdownResponse> {
    const res = await apiClient.get('/costs/breakdown')
    const d = res.data || {}
    return {
      currency: d.currency ?? 'USD',
      total: d.total ?? 0,
      services: d.services ?? [],
      resources: (d.resources || []).map((r: any) => ({
        id: r.id,
        name: r.name,
        resourceId: r.resource_id ?? r.resourceId,
        resourceType: r.resource_type ?? r.resourceType,
        region: r.region,
        status: r.status,
        monthlyCost: r.monthly_cost ?? r.monthlyCost ?? 0,
      })),
      isSampleData: d.is_sample_data ?? true,
    }
  },

  async getTrends(): Promise<CostTrend[]> {
    const res = await apiClient.get('/costs/trends')
    return Array.isArray(res.data) ? res.data : []
  },

  async getRecommendations(): Promise<CostRecommendation[]> {
    const res = await apiClient.get('/costs/recommendations')
    return (Array.isArray(res.data) ? res.data : []).map((r: any) => ({
      id: r.id,
      title: r.title,
      category: r.category,
      priority: r.priority || 'medium',
      estimatedMonthlySavings: r.estimated_monthly_savings ?? 0,
      impact: r.impact,
      isSampleData: r.is_sample_data ?? true,
    }))
  },

  async estimateCost(description: string): Promise<CostEstimateResult> {
    const res = await apiClient.post('/costs/estimate', { description })
    const d = res.data || {}
    return {
      totalMonthly: d.total_monthly ?? 0,
      totalAnnual: d.total_annual ?? 0,
      currency: d.currency ?? 'USD',
      items: (d.items || []).map((it: any) => ({
        service: it.service,
        resourceId: it.resource_id ?? it.resourceId,
        monthlyCost: it.monthly_cost ?? it.monthlyCost ?? 0,
        description: it.description ?? '',
      })),
      disclaimer: d.disclaimer ?? '',
      generatedAt: d.generated_at ?? new Date().toISOString(),
    }
  },
}
