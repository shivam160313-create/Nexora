// ============================================================
// Core message and conversation types
// ============================================================

export interface Message {
  id: string
  role: 'user' | 'assistant' | 'system' | 'tool'
  content: string
  metadata?: MessageMetadata
  createdAt: string
}

export interface MessageMetadata {
  toolName?: string
  toolStatus?: 'running' | 'success' | 'error' | 'pending_approval'
  plan?: InfrastructurePlan
  riskLevel?: 'low' | 'medium' | 'high' | 'critical'
  approvalToken?: string
  isMock?: boolean
  isMockAi?: boolean
  toolOutput?: string
  errorMessage?: string
}

export interface InfrastructurePlan {
  title: string
  description: string
  resources: PlanResource[]
  estimatedCost: string
  riskLevel: string
  requiresApproval: boolean
}

export interface PlanResource {
  type: string
  name: string
  action: 'create' | 'modify' | 'delete'
}

export interface Conversation {
  id: string
  title: string
  language: string
  createdAt: string
  updatedAt: string
  messageCount: number
  isArchived: boolean
}

export interface StreamChunk {
  type: 'text' | 'tool_start' | 'tool_result' | 'plan' | 'done' | 'error'
  content: string
  metadata?: Record<string, unknown>
}

export interface PendingApproval {
  approvalToken: string
  toolName: string
  riskLevel: string
  description: string
  estimatedCost?: string
  affectedResources: string[]
}

// ============================================================
// Cloud resource types
// ============================================================

export interface CloudResource {
  id: string
  provider: string
  resourceType: string
  resourceId: string
  name: string
  region: string
  status: string
  costPerMonth?: number
  metadata: Record<string, unknown>
  lastSyncedAt: string
}

export interface ResourceSummary {
  totalResources: number
  byType: Record<string, number>
  byStatus: Record<string, number>
  totalMonthlyCost: number
}

export interface MetricDataPoint {
  timestamp: string
  value: number
}

// ============================================================
// Terraform types
// ============================================================

export interface TerraformFile {
  filename: string
  content: string
}

export interface TerraformGenerateRequest {
  description: string
  provider?: string
  region?: string
  language?: string
}

export interface TerraformGenerateResponse {
  files: TerraformFile[]
  description: string
  estimatedCost?: string
  riskLevel: string
}

export interface TerraformValidateResponse {
  valid: boolean
  errors: string[]
  warnings: string[]
  formattedFiles?: TerraformFile[]
}

export interface TerraformPlanResponse {
  planOutput: string
  resourcesToAdd: number
  resourcesToChange: number
  resourcesToDestroy: number
  estimatedCost?: string
  isSimulated?: boolean
}

// ============================================================
// Security types
// ============================================================

export interface SecurityFinding {
  id: string
  severity: 'critical' | 'high' | 'medium' | 'low' | 'info'
  checkId: string
  resourceType: string
  resourceName: string
  description: string
  recommendation: string
  passed: boolean
}

export interface SecurityScanResponse {
  scanId: string
  scannedAt: string
  totalChecks: number
  passed: number
  failed: number
  findings: SecurityFinding[]
  overallScore: number
}

// ============================================================
// Cost types
// ============================================================

export interface CostItem {
  service: string
  resourceId?: string
  monthlyCost: number
  description: string
}

export interface CostSummary {
  total: number
  currency: string
  periodDays: number
  breakdown: Array<{
    service: string
    amount: number
    percentage: number
  }>
  monthOverMonthChange: number
}

export interface CostTrend {
  month: string
  amount: number
}

// ============================================================
// Deployment types
// ============================================================

export interface DeploymentRecord {
  id: string
  name: string
  description: string
  provider: string
  region: string
  status: 'pending' | 'running' | 'success' | 'failed' | 'rolled_back'
  createdAt: string
  completedAt?: string
  errorMessage?: string
  terraformConfig?: string
}

// ============================================================
// Audit log types
// ============================================================

export interface AuditLogEntry {
  id: string
  correlationId: string
  actionType: string
  toolName?: string
  riskLevel: string
  inputSummary: string
  resultStatus: string
  resultSummary?: string
  userApproved?: boolean
  executionTimeMs?: number
  createdAt: string
}

// ============================================================
// Voice types
// ============================================================

export interface VoiceConfig {
  provider: string
  mode: string
  supportedLanguages: Array<{ code: string; name: string }>
  browserCompatibility?: Record<string, boolean | string>
  instructions?: string
  limitations?: string[]
}

export interface VoiceCapabilities {
  pushToTalk: boolean
  continuousListening: boolean
  voiceActivityDetection: boolean
  streamingTts: boolean
  voiceSelection: boolean
  interruptWhileSpeaking: boolean
}

// UI/API compatibility types used by the existing frontend components.
export type ConversationSummary = Conversation
export interface TerraformPlanResult {
  rawOutput: string
  summary: { add: number; change: number; destroy: number }
}
