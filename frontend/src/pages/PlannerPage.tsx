import React, { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { ArrowRight, Code2, DollarSign, Loader2, Map, Sparkles } from 'lucide-react'
import { costsApi, type CostEstimateResult } from '@/api/costs'
import { terraformApi } from '@/api/terraform'
import { HCLEditor } from '@/components/terraform/HCLEditor'
import { useToast } from '@/components/ui/Toast'
import { formatCurrency } from '@/lib/utils'
import type { TerraformGenerateResponse } from '@/types'

export default function PlannerPage() {
  const navigate = useNavigate()
  const toast = useToast()
  const [workload, setWorkload] = useState(
    'Highly available Node.js API on EC2 with RDS PostgreSQL database and encrypted S3 asset bucket'
  )
  const [region, setRegion] = useState('us-east-1')
  const [tfResult, setTfResult] = useState<TerraformGenerateResponse | null>(null)
  const [costResult, setCostResult] = useState<CostEstimateResult | null>(null)

  const planMutation = useMutation({
    mutationFn: async () => {
      const [tf, cost] = await Promise.all([
        terraformApi.generateTerraform({ description: workload, provider: 'aws', region, language: 'en' }),
        costsApi.estimateCost(workload),
      ])
      return { tf, cost }
    },
    onSuccess: ({ tf, cost }) => {
      setTfResult(tf)
      setCostResult(cost)
      toast.success('Architecture Plan Ready', `Estimated ${formatCurrency(cost.totalMonthly)}/month`)
    },
    onError: () => toast.error('Failed to generate architecture plan'),
  })

  return (
    <div className="space-y-6">
      <div>
        <div className="flex items-center gap-2">
          <Map className="h-6 w-6 text-primary-500" />
          <h1 className="text-2xl font-bold text-surface-900 dark:text-white">Infrastructure Planner</h1>
        </div>
        <p className="mt-1 text-sm text-surface-500 dark:text-surface-400">
          Design a cloud architecture blueprint combining Terraform HCL generation and monthly cost estimation.
        </p>
      </div>

      <div className="rounded-2xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 p-5 space-y-4">
        <textarea
          rows={3}
          value={workload}
          onChange={(e) => setWorkload(e.target.value)}
          placeholder="Describe your target cloud architecture..."
          className="w-full rounded-xl border border-surface-200 dark:border-surface-700 bg-surface-50 dark:bg-slate-900 p-3.5 text-sm focus:outline-none focus:ring-2 focus:ring-primary-500"
        />

        <div className="flex flex-wrap items-center justify-between gap-3">
          <select
            value={region}
            onChange={(e) => setRegion(e.target.value)}
            className="rounded-xl border border-surface-200 dark:border-surface-700 bg-surface-50 dark:bg-slate-900 px-3 py-2 text-xs"
          >
            <option value="us-east-1">US East (us-east-1)</option>
            <option value="us-west-2">US West (us-west-2)</option>
            <option value="ap-south-1">Asia Pacific (ap-south-1)</option>
            <option value="eu-west-1">Europe (eu-west-1)</option>
          </select>

          <button
            onClick={() => planMutation.mutate()}
            disabled={workload.trim().length < 5 || planMutation.isPending}
            className="inline-flex items-center gap-2 rounded-xl bg-primary-600 hover:bg-primary-700 px-5 py-2.5 text-xs font-semibold text-white disabled:opacity-50"
          >
            {planMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
            Generate Blueprint &amp; Cost Estimate
          </button>
        </div>
      </div>

      {(tfResult || costResult) && (
        <div className="grid gap-6 lg:grid-cols-3">
          <div className="lg:col-span-2 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold flex items-center gap-2">
                <Code2 className="h-4 w-4 text-primary-500" />
                Generated Terraform Blueprint
              </h2>
              <button
                onClick={() => navigate('/terraform')}
                className="inline-flex items-center gap-1 text-xs font-semibold text-primary-500 hover:text-primary-400"
              >
                Open Terraform Workspace <ArrowRight className="h-3.5 w-3.5" />
              </button>
            </div>
            <HCLEditor files={tfResult?.files || []} />
          </div>

          <div className="rounded-2xl border border-surface-200 dark:border-surface-800 bg-white dark:bg-slate-850 p-5 space-y-4 h-fit">
            <div className="flex items-center gap-2">
              <DollarSign className="h-4 w-4 text-emerald-500" />
              <h2 className="text-sm font-semibold">Cost Projection</h2>
            </div>

            {costResult && (
              <>
                <div className="rounded-xl bg-surface-50 dark:bg-slate-900 p-4">
                  <div className="text-xs text-surface-400">Estimated Monthly</div>
                  <div className="text-2xl font-bold text-emerald-400">
                    {formatCurrency(costResult.totalMonthly)}
                  </div>
                  <div className="text-xs text-surface-400 mt-1">
                    Annualized: {formatCurrency(costResult.totalAnnual)}
                  </div>
                </div>

                <div className="space-y-2">
                  {costResult.items.map((item, i) => (
                    <div key={i} className="rounded-lg border border-surface-200 dark:border-surface-800 p-2.5 text-xs">
                      <div className="flex justify-between font-semibold">
                        <span>{item.service}</span>
                        <span>{formatCurrency(item.monthlyCost)}</span>
                      </div>
                      <p className="mt-1 text-surface-400">{item.description}</p>
                    </div>
                  ))}
                </div>
                <p className="text-[11px] text-surface-400">{costResult.disclaimer}</p>
              </>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
