import apiClient from './client'
import type {
  DeploymentRecord,
  SecurityFinding,
  SecurityScanResponse,
  TerraformFile,
  TerraformGenerateRequest,
  TerraformGenerateResponse,
  TerraformPlanResponse,
  TerraformValidateResponse,
} from '@/types'

export interface TerraformTemplate {
  id: string
  name: string
  description: string
  tags: string[]
}

export interface TerraformApplyPayload {
  files: TerraformFile[]
  name: string
  description?: string
  provider?: string
  region?: string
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

export function mapDeployment(raw: any): DeploymentRecord {
  return {
    id: raw.id,
    name: raw.name,
    description: raw.description || '',
    provider: raw.provider || 'aws',
    region: raw.region || 'us-east-1',
    status: raw.status || 'pending',
    createdAt: raw.created_at ?? raw.createdAt ?? new Date().toISOString(),
    completedAt: raw.completed_at ?? raw.completedAt,
    errorMessage: raw.error_message ?? raw.errorMessage,
    terraformConfig: raw.terraform_config ?? raw.terraformConfig,
    terraformPlan: raw.terraform_plan ?? raw.terraformPlan,
    isSimulated: raw.is_simulated ?? true,
  } as DeploymentRecord & { terraformPlan?: string; isSimulated?: boolean }
}

export const terraformApi = {
  async generateTerraform(req: TerraformGenerateRequest): Promise<TerraformGenerateResponse> {
    const res = await apiClient.post('/terraform/generate', req)
    const d = res.data || {}
    return {
      files: d.files || [],
      description: d.description || '',
      estimatedCost: d.estimated_cost ?? d.estimatedCost,
      riskLevel: d.risk_level ?? d.riskLevel ?? 'low',
    }
  },

  async validateTerraform(files: TerraformFile[]): Promise<TerraformValidateResponse> {
    const res = await apiClient.post('/terraform/validate', { files })
    const d = res.data || {}
    return {
      valid: Boolean(d.valid),
      errors: d.errors || [],
      warnings: d.warnings || [],
      formattedFiles: d.formatted_files ?? d.formattedFiles,
    }
  },

  async planTerraform(files: TerraformFile[]): Promise<TerraformPlanResponse> {
    const res = await apiClient.post('/terraform/plan', { files })
    const d = res.data || {}
    return {
      planOutput: d.plan_output ?? d.planOutput ?? '',
      resourcesToAdd: d.resources_to_add ?? d.resourcesToAdd ?? 0,
      resourcesToChange: d.resources_to_change ?? d.resourcesToChange ?? 0,
      resourcesToDestroy: d.resources_to_destroy ?? d.resourcesToDestroy ?? 0,
      estimatedCost: d.estimated_cost ?? d.estimatedCost,
      isSimulated: d.is_simulated ?? true,
    }
  },

  async applyTerraform(payload: TerraformApplyPayload): Promise<DeploymentRecord & { terraformPlan?: string; isSimulated?: boolean }> {
    const res = await apiClient.post('/terraform/apply', payload)
    return mapDeployment(res.data)
  },

  async getDeployments(): Promise<Array<DeploymentRecord & { terraformPlan?: string; isSimulated?: boolean }>> {
    const res = await apiClient.get('/terraform/deployments')
    return (Array.isArray(res.data) ? res.data : []).map(mapDeployment)
  },

  async rollbackDeployment(deploymentId: string): Promise<DeploymentRecord & { terraformPlan?: string; isSimulated?: boolean }> {
    const res = await apiClient.post(`/terraform/deployments/${deploymentId}/rollback`)
    return mapDeployment(res.data)
  },

  async scanTerraform(files: TerraformFile[]): Promise<SecurityScanResponse> {
    const res = await apiClient.post('/terraform/scan', { files })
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

  async getTemplates(): Promise<TerraformTemplate[]> {
    const res = await apiClient.get('/terraform/templates')
    return Array.isArray(res.data) ? res.data : []
  },
}
