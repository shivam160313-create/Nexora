import React from 'react'
import { Badge } from '@/components/ui/Badge'

export interface StatusBadgeProps {
  status: string
  className?: string
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status, className }) => {
  const normalized = status.toLowerCase()

  let variant: 'success' | 'warning' | 'error' | 'info' | 'outline' = 'outline'

  if (['running', 'active', 'healthy', 'available', 'success'].includes(normalized)) {
    variant = 'success'
  } else if (['pending', 'in-progress', 'modifying', 'provisioning'].includes(normalized)) {
    variant = 'warning'
  } else if (['stopped', 'failed', 'terminated', 'error', 'degraded'].includes(normalized)) {
    variant = 'error'
  } else if (['info', 'plan', 'evaluating'].includes(normalized)) {
    variant = 'info'
  }

  return (
    <Badge variant={variant} size="sm" dot className={className}>
      {status.toUpperCase()}
    </Badge>
  )
}
