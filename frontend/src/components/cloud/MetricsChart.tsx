import React from 'react'
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from 'recharts'
import { MetricPoint } from '@/api/resources'

export interface MetricsChartProps {
  data: MetricPoint[]
  resourceName?: string
}

export const MetricsChart: React.FC<MetricsChartProps> = ({ data, resourceName }) => {
  return (
    <div className="w-full space-y-2">
      <div className="flex items-center justify-between text-xs">
        <span className="font-semibold text-surface-700 dark:text-surface-300">
          Telemetry & Utilization (24h): {resourceName || 'Resource'}
        </span>
        <div className="flex items-center gap-3 text-[11px]">
          <span className="flex items-center gap-1 text-primary-500">
            <span className="h-2 w-2 rounded-full bg-primary-500" /> CPU (%)
          </span>
          <span className="flex items-center gap-1 text-violet-500">
            <span className="h-2 w-2 rounded-full bg-violet-500" /> Memory (%)
          </span>
        </div>
      </div>

      <div className="h-60 w-full pt-2">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data} margin={{ top: 5, right: 10, left: -20, bottom: 0 }}>
            <defs>
              <linearGradient id="cpuGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#2563EB" stopOpacity={0.3} />
                <stop offset="95%" stopColor="#2563EB" stopOpacity={0.0} />
              </linearGradient>
              <linearGradient id="memGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#7C3AED" stopOpacity={0.25} />
                <stop offset="95%" stopColor="#7C3AED" stopOpacity={0.0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" opacity={0.15} vertical={false} />
            <XAxis
              dataKey="timestamp"
              tick={{ fontSize: 10, fill: '#94A3B8' }}
              axisLine={false}
              tickLine={false}
            />
            <YAxis
              domain={[0, 100]}
              tick={{ fontSize: 10, fill: '#94A3B8' }}
              axisLine={false}
              tickLine={false}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: '#0F172A',
                border: '1px solid #334155',
                borderRadius: '8px',
                fontSize: '12px',
                color: '#F8FAFC',
              }}
            />
            <Area
              type="monotone"
              dataKey="cpu"
              stroke="#2563EB"
              strokeWidth={2}
              fillOpacity={1}
              fill="url(#cpuGradient)"
              name="CPU Utilization %"
            />
            <Area
              type="monotone"
              dataKey="memory"
              stroke="#7C3AED"
              strokeWidth={2}
              fillOpacity={1}
              fill="url(#memGradient)"
              name="Memory Used %"
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}
