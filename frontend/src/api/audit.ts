import apiClient from './client'
import type { AuditLogEntry } from '@/types'

function mapAuditLog(raw: any): AuditLogEntry {
  return {
    id: raw.id,
    correlationId: raw.correlation_id ?? raw.correlationId ?? '',
    actionType: raw.action_type ?? raw.actionType ?? '',
    toolName: raw.tool_name ?? raw.toolName,
    riskLevel: raw.risk_level ?? raw.riskLevel ?? 'low',
    inputSummary: raw.input_summary ?? raw.inputSummary ?? '',
    resultStatus: raw.result_status ?? raw.resultStatus ?? 'success',
    resultSummary: raw.result_summary ?? raw.resultSummary,
    userApproved: raw.user_approved ?? raw.userApproved,
    executionTimeMs: raw.execution_time_ms ?? raw.executionTimeMs,
    createdAt: raw.created_at ?? raw.createdAt ?? new Date().toISOString(),
  }
}

export const auditApi = {
  async listLogs(params?: {
    page?: number
    limit?: number
    action_type?: string
    risk_level?: string
  }): Promise<{ items: AuditLogEntry[]; total: number; page: number; limit: number }> {
    const res = await apiClient.get('/audit/logs', { params })
    const d = res.data || {}
    return {
      items: (d.items || []).map(mapAuditLog),
      total: d.total ?? 0,
      page: d.page ?? 1,
      limit: d.limit ?? 20,
    }
  },

  async getLog(id: string): Promise<AuditLogEntry> {
    const res = await apiClient.get(`/audit/logs/${id}`)
    return mapAuditLog(res.data)
  },
}
