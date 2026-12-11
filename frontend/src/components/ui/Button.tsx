import { forwardRef } from 'react'
import { cn } from '@/lib/utils'
import { Spinner } from './Spinner'

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'default' | 'outline' | 'ghost' | 'destructive' | 'success' | 'link'
  size?: 'sm' | 'md' | 'lg' | 'icon'
  loading?: boolean
  leftIcon?: React.ReactNode
}

const variantClasses = {
  default: 'bg-primary-600 hover:bg-primary-700 text-white border-transparent shadow-sm',
  outline: 'border-surface-200 dark:border-surface-600 bg-transparent hover:bg-surface-50 dark:hover:bg-surface-800 text-surface-900 dark:text-surface-100',
  ghost: 'border-transparent bg-transparent hover:bg-surface-100 dark:hover:bg-surface-800 text-surface-700 dark:text-surface-300',
  destructive: 'bg-red-600 hover:bg-red-700 text-white border-transparent shadow-sm',
  success: 'bg-emerald-600 hover:bg-emerald-700 text-white border-transparent shadow-sm',
  link: 'border-transparent bg-transparent text-primary-600 hover:text-primary-700 underline-offset-4 hover:underline p-0 h-auto',
}

const sizeClasses = {
  sm: 'h-8 px-3 text-xs rounded-md gap-1.5',
  md: 'h-9 px-4 text-sm rounded-lg gap-2',
  lg: 'h-11 px-6 text-base rounded-lg gap-2',
  icon: 'h-9 w-9 rounded-lg p-0',
}

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant = 'default', size = 'md', loading, disabled, children, leftIcon, ...props }, ref) => {
    return (
      <button
        ref={ref}
        className={cn(
          'inline-flex items-center justify-center font-medium border transition-all duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary-500 focus-visible:ring-offset-2 disabled:opacity-50 disabled:pointer-events-none',
          variantClasses[variant],
          sizeClasses[size],
          className
        )}
        disabled={disabled || loading}
        {...props}
      >
        {loading && <Spinner size="sm" className="text-current" />}
        {!loading && leftIcon}
        {children}
      </button>
    )
  }
)
Button.displayName = 'Button'
