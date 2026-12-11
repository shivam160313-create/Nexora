import React, { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  CheckCircle2,
  Code2,
  Cpu,
  History,
  Loader2,
  Play,
  Rocket,
  ShieldCheck,
  Sparkles,
  Terminal,
  AlertTriangle,
} from 'lucide-react'
import { terraformApi } from '@/api/terraform'
import { HCLEditor } from '@/components/terraform/HCLEditor'
import { PlanViewer } from '@/components/terraform/PlanViewer'
import { SecurityScanResult } from '@/components/terraform/SecurityScanResult'
import { useToast } from '@/components/ui/Toast'
import { formatDate } from '@/lib/utils'
import type { SecurityFinding, TerraformFile, TerraformPlanResult } from '@/types'

export default function TerraformPage() {
  const toast = useToast()
  const queryClient = useQueryClient()

  const [prompt, setPrompt] = useState('Create a production-hardened EC2 web server with an encrypted S3 bucket')
  const [region, setRegion] = useState('us-east-1')
  const [files, setFiles] = useState<TerraformFile[]>([])
  const [activeTab, setActiveTab] = useState<'editor' | 'plan' | 'security' | 'history'>('editor')
  const [validationMsg, setValidationMsg] = useState<{ valid: boolean; errors: string[]; warnings: string[] } | null>(null)
  const [planResult, setPlanResult] = useState<TerraformPlanResult | null>(null)
  const [scanFindings, setScanFindings] = useState<SecurityFinding[]>([])

  const templatesQuery = useQuery({
    queryKey: ['terraform-templates'],
    queryFn: () => terraformApi.getTemplates(),
  })

  const deploymentsQuery = useQuery({
    queryKey: ['terraform-deployments'],
    queryFn: () => terraformApi.getDeployments(),
  })

  const generateMutation = useMutation({
    mutationFn: (desc: string) =>
      terraformApi.generateTerraform({ description: desc, provider: 'aws', region, language: 'en' }),
    onSuccess: (res) => {
      setFiles(res.files)
      setPlanResult(null)
      setValidationMsg(null)
      setScanFindings([])
      setActiveTab('editor')
      toast.success('Terraform HCL Generated', `${res.files.length} file(s) ready`)
    },
    onError: () => toast.error('Failed to generate Terraform'),
  })

  const validateMutation = useMutation({
    mutationFn: () => terraformApi.validateTerraform(files),
    onSuccess: (res) => {
      setValidationMsg({ valid: res.valid, errors: res.errors, warnings: res.warnings })
      if (res.valid) toast.success('Validation Passed', 'HCL syntax verified')
      else toast.error('Validation Failed', res.errors[0] || 'Syntax errors detected')
    },
    onError: () => toast.error('Validation request failed'),
  })

  const planMutation = useMutation({
    mutationFn: () => terraformApi.planTerraform(files),
    onSuccess: (res) => {
      setPlanResult({
        rawOutput: res.planOutput,
        summary: {
          add: res.resourcesToAdd,
          change: res.resourcesToChange,
          destroy: res.resourcesToDestroy,
        },
      })
      setActiveTab('plan')
      toast.success('Dry-Run Plan Ready', `+${res.resourcesToAdd} to add (simulated)`)
    },
    onError: () => toast.error('Plan calculation failed'),
  })

  const scanMutation = useMutation({
    mutationFn: () => terraformApi.scanTerraform(files),
    onSuccess: (res) => {
      setScanFindings(res.findings)
      setActiveTab('security')
      toast.success('Security Scan Complete', `Score: ${res.overallScore}%`)
    },
    onError: () => toast.error('Security scan failed'),
  })

  const applyMutation = useMutation({
    mutationFn: () =>
      terraformApi.applyTerraform({
        files,
        name: prompt.split(' ').slice(0, 4).join('-').toLowerCase().replace(/[^a-z0-9-]/g, '') || 'nexora-stack',
        description: prompt,
        provider: 'aws',
        region,
      }),
    onSuccess: (dep) => {
      queryClient.invalidateQueries({ queryKey: ['terraform-deployments'] })
      setActiveTab('history')
      toast.success('Simulated Apply Complete', `Deployment "${dep.name}" recorded in SQLite`)
    },
    onError: () => toast.error('Simulated apply failed'),
  })

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold text-surface-900 dark:text-white">Terraform Workspace</h1>
            <span className="inline-flex items-center gap-1 rounded-full border border-amber-500/30 bg-amber-500/10 px-2.5 py-0.5 text-[11px] font-semibold text-amber-400">
              <Cpu className="h-3 w-3" /> DRY-RUN &amp; SIMULATED APPLY
            </span>
          </div>
          <p className="mt-1 text-sm text-surface-500 dark:text-surface-400">
            Generate HCL modules, validate syntax, preview execution plans, run CIS scans, and simulate deployments.
          </p>
        </div>
      </div>

      {/* Prompt Generator Box */}
      <div className="rounded-2xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 p-5 space-y-4">
        <div className="flex flex-col md:flex-row gap-3">
          <input
            type="text"
            value={prompt}
            onChange={(e) => setPrompt(e.target.value)}
            placeholder="Describe the AWS infrastructure you want in Terraform..."
            className="flex-1 rounded-xl border border-surface-200 dark:border-surface-700 bg-surface-50 dark:bg-slate-900 px-4 py-2.5 text-sm text-surface-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-primary-500"
          />
          <select
            value={region}
            onChange={(e) => setRegion(e.target.value)}
            className="rounded-xl border border-surface-200 dark:border-surface-700 bg-surface-50 dark:bg-slate-900 px-3 py-2.5 text-sm text-surface-800 dark:text-surface-200"
          >
            <option value="us-east-1">us-east-1</option>
            <option value="us-west-2">us-west-2</option>
            <option value="ap-south-1">ap-south-1</option>
            <option value="eu-west-1">eu-west-1</option>
          </select>
          <button
            onClick={() => generateMutation.mutate(prompt)}
            disabled={prompt.trim().length < 3 || generateMutation.isPending}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-primary-600 hover:bg-primary-700 px-5 py-2.5 text-sm font-semibold text-white transition-colors disabled:opacity-50"
          >
            {generateMutation.isPending ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Sparkles className="h-4 w-4" />
            )}
            Generate HCL
          </button>
        </div>

        {/* Curated Templates */}
        {(templatesQuery.data || []).length > 0 && (
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs font-medium text-surface-400">Templates:</span>
            {templatesQuery.data!.map((tpl) => (
              <button
                key={tpl.id}
                onClick={() => {
                  setPrompt(tpl.description)
                  generateMutation.mutate(tpl.description)
                }}
                className="rounded-lg border border-surface-200 dark:border-surface-700 bg-surface-50 dark:bg-slate-900 px-2.5 py-1 text-xs text-surface-700 dark:text-surface-300 hover:border-primary-500/60 transition-colors"
              >
                {tpl.name}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Action Bar & Tabs */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-1 rounded-xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 p-1">
          {[
            { id: 'editor', label: 'HCL Editor', icon: Code2 },
            { id: 'plan', label: 'Execution Plan', icon: Terminal },
            { id: 'security', label: 'Security Scan', icon: ShieldCheck },
            { id: 'history', label: `History (${deploymentsQuery.data?.length || 0})`, icon: History },
          ].map((tab) => {
            const Icon = tab.icon
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id as any)}
                className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors ${
                  activeTab === tab.id
                    ? 'bg-primary-600 text-white'
                    : 'text-surface-500 hover:text-surface-800 dark:text-surface-400 dark:hover:text-white'
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                {tab.label}
              </button>
            )
          })}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={() => validateMutation.mutate()}
            disabled={files.length === 0 || validateMutation.isPending}
            className="inline-flex items-center gap-1.5 rounded-xl border border-surface-300 dark:border-surface-700 bg-white dark:bg-slate-850 px-3 py-2 text-xs font-semibold hover:bg-surface-50 dark:hover:bg-surface-800 disabled:opacity-40"
          >
            <CheckCircle2 className="h-3.5 w-3.5 text-emerald-500" />
            Validate
          </button>
          <button
            onClick={() => planMutation.mutate()}
            disabled={files.length === 0 || planMutation.isPending}
            className="inline-flex items-center gap-1.5 rounded-xl border border-surface-300 dark:border-surface-700 bg-white dark:bg-slate-850 px-3 py-2 text-xs font-semibold hover:bg-surface-50 dark:hover:bg-surface-800 disabled:opacity-40"
          >
            <Play className="h-3.5 w-3.5 text-primary-500" />
            Run Plan
          </button>
          <button
            onClick={() => scanMutation.mutate()}
            disabled={files.length === 0 || scanMutation.isPending}
            className="inline-flex items-center gap-1.5 rounded-xl border border-surface-300 dark:border-surface-700 bg-white dark:bg-slate-850 px-3 py-2 text-xs font-semibold hover:bg-surface-50 dark:hover:bg-surface-800 disabled:opacity-40"
          >
            <ShieldCheck className="h-3.5 w-3.5 text-amber-500" />
            Scan Security
          </button>
          <button
            onClick={() => applyMutation.mutate()}
            disabled={files.length === 0 || applyMutation.isPending}
            className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 px-3.5 py-2 text-xs font-semibold text-white disabled:opacity-40"
          >
            <Rocket className="h-3.5 w-3.5" />
            {applyMutation.isPending ? 'Simulating...' : 'Simulate Apply'}
          </button>
        </div>
      </div>

      {/* Validation Banner */}
      {validationMsg && (
        <div
          className={`rounded-xl border p-3 text-xs flex items-start gap-2.5 ${
            validationMsg.valid
              ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300'
              : 'border-rose-500/30 bg-rose-500/10 text-rose-300'
          }`}
        >
          {validationMsg.valid ? (
            <CheckCircle2 className="h-4 w-4 shrink-0 mt-0.5" />
          ) : (
            <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" />
          )}
          <div className="space-y-1">
            <div className="font-semibold">
              {validationMsg.valid ? 'Terraform validation passed' : 'Terraform validation failed'}
            </div>
            {validationMsg.errors.map((e, i) => (
              <div key={i}>{e}</div>
            ))}
            {validationMsg.warnings.map((w, i) => (
              <div key={i} className="text-amber-300">
                {w}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab Content */}
      {activeTab === 'editor' && <HCLEditor files={files} />}
      {activeTab === 'plan' && <PlanViewer planResult={planResult} isLoading={planMutation.isPending} />}
      {activeTab === 'security' && (
        <SecurityScanResult findings={scanFindings} isLoading={scanMutation.isPending} />
      )}
      {activeTab === 'history' && (
        <div className="rounded-2xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 overflow-hidden">
          {(deploymentsQuery.data || []).length === 0 ? (
            <div className="p-10 text-center text-xs text-surface-400">
              No simulated Terraform deployments yet. Generate HCL and click &quot;Simulate Apply&quot;.
            </div>
          ) : (
            <div className="divide-y divide-surface-200 dark:divide-surface-800">
              {deploymentsQuery.data!.map((dep) => (
                <div key={dep.id} className="p-4 space-y-2">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <span className="font-semibold text-sm text-surface-900 dark:text-white">{dep.name}</span>
                      <span className="ml-2 font-mono text-[11px] text-surface-400">
                        {dep.provider}/{dep.region}
                      </span>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="rounded-full bg-amber-500/10 px-2 py-0.5 text-[10px] font-semibold text-amber-400">
                        SIMULATED
                      </span>
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold uppercase ${
                          dep.status === 'success'
                            ? 'bg-emerald-500/15 text-emerald-400'
                            : 'bg-amber-500/15 text-amber-400'
                        }`}
                      >
                        {dep.status}
                      </span>
                      <span className="text-xs text-surface-400">{formatDate(dep.createdAt)}</span>
                    </div>
                  </div>
                  {dep.terraformPlan && (
                    <pre className="rounded-xl bg-slate-950 p-3 text-[11px] font-mono text-slate-300 overflow-x-auto">
                      {dep.terraformPlan}
                    </pre>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
