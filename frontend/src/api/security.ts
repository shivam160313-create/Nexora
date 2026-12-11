import apiClient from './client'
import type { SecurityFinding, SecurityScanResponse } from '@/types'

export interface SecuritySummary {
  totalOpenFindings: number
  severityCounts: {
    critical: number
    high: number
    medium: number
    low: number
  }
  passedChecks: number
  totalChecks: number
  complianceRate: string
  isSimulated: boolean
}

export interface SecurityScore {
  overallScore: number
  grade: string
  assessment: string
  benchmarks: Record<string, number>
  lastEvaluated: string
}

function mapFinding(raw: any): SecurityFinding {
  return {
    id: raw.id,
    severity: (raw.severity || 'medium').toLowerCase(),
    checkId: raw.check_id ?? raw.checkId ?? '',
    resourceType: raw.resource_type ?? raw.resourceType ?? '',
    resourceName: raw.resource_name ?? raw.resourceName ?? '',
    description: raw.description ?? '',
    recommendation: raw.recommendation ?? '',
    passed: Boolean(raw.passed),
  }
}

export const securityApi = {
  async runScan(): Promise<SecurityScanResponse> {
    const res = await apiClient.get('/security/scan')
    const d = res.data || {}
    return {
      scanId: d.scan_id ?? d.scanId ?? 'scan',
      scannedAt: d.scanned_at ?? d.scannedAt ?? new Date().toISOString(),
      totalChecks: d.total_checks ?? d.totalChecks ?? 0,
      passed: d.passed ?? 0,
      failed: d.failed ?? 0,
      findings: (d.findings || []).map(mapFinding),
      overallScore: d.overall_score ?? d.overallScore ?? 0,
    }
  },

  async getFindings(params?: {
    severity?: string
    passed?: boolean
    page?: number
    limit?: number
  }): Promise<{ findings: SecurityFinding[]; totalItems: number; isSimulated: boolean }> {
    const res = await apiClient.get('/security/findings', { params })
    const d = res.data || {}
    return {
      findings: (d.findings || []).map(mapFinding),
      totalItems: d.total_items ?? 0,
      isSimulated: d.is_simulated ?? true,
    }
  },

  async getSummary(): Promise<SecuritySummary> {
    const res = await apiClient.get('/security/summary')
    const d = res.data || {}
    return {
      totalOpenFindings: d.total_open_findings ?? 0,
      severityCounts: d.severity_counts ?? { critical: 0, high: 0, medium: 0, low: 0 },
      passedChecks: d.passed_checks ?? 0,
      totalChecks: d.total_checks ?? 0,
      complianceRate: d.compliance_rate ?? '0%',
      isSimulated: d.is_simulated ?? true,
    }
  },

  async getScore(): Promise<SecurityScore> {
    const res = await apiClient.get('/security/score')
    const d = res.data || {}
    return {
      overallScore: d.overall_score ?? 0,
      grade: d.grade ?? 'C',
      assessment: d.assessment ?? '',
      benchmarks: d.benchmarks ?? {},
      lastEvaluated: d.last_evaluated ?? new Date().toISOString(),
    }
  },

  async remediateFinding(findingId: string): Promise<{ status: string; message: string; isSimulated: boolean }> {
    const res = await apiClient.post(`/security/findings/${findingId}/remediate`)
    return {
      status: res.data?.status ?? 'remediated',
      message: res.data?.message ?? 'Simulated remediation applied.',
      isSimulated: res.data?.is_simulated ?? true,
    }
  },
}
