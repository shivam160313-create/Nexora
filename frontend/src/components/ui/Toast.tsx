import * as ToastPrimitive from '@radix-ui/react-toast'
import { X, CheckCircle, AlertCircle, AlertTriangle, Info } from 'lucide-react'
import { cn } from '@/lib/utils'
import { create } from 'zustand'

export type ToastVariant = 'default' | 'success' | 'error' | 'warning' | 'info'

export interface ToastMessage {
  id: string
  title?: string
  description?: string
  variant?: ToastVariant
  duration?: number
}

interface ToastStore {
  toasts: ToastMessage[]
  addToast: (toast: Omit<ToastMessage, 'id'>) => void
  removeToast: (id: string) => void
}

export const useToastStore = create<ToastStore>((set) => ({
  toasts: [],
  addToast: (toast) =>
    set((state) => ({
      toasts: [...state.toasts, { ...toast, id: Math.random().toString(36).slice(2) }],
    })),
  removeToast: (id) =>
    set((state) => ({ toasts: state.toasts.filter((t) => t.id !== id) })),
}))

export function useToast() {
  const { addToast } = useToastStore()
  return {
    toast: addToast,
    success: (title: string, description?: string) =>
      addToast({ title, description, variant: 'success' }),
    error: (title: string, description?: string) =>
      addToast({ title, description, variant: 'error' }),
    warning: (title: string, description?: string) =>
      addToast({ title, description, variant: 'warning' }),
    info: (title: string, description?: string) =>
      addToast({ title, description, variant: 'info' }),
  }
}

const variantConfig: Record<ToastVariant, { icon: React.ReactNode; classes: string }> = {
  default: { icon: null, classes: 'bg-white dark:bg-surface-800 border-surface-200 dark:border-surface-700' },
  success: { icon: <CheckCircle className="h-4 w-4 text-emerald-500" />, classes: 'bg-white dark:bg-surface-800 border-emerald-200 dark:border-emerald-800' },
  error: { icon: <AlertCircle className="h-4 w-4 text-red-500" />, classes: 'bg-white dark:bg-surface-800 border-red-200 dark:border-red-800' },
  warning: { icon: <AlertTriangle className="h-4 w-4 text-yellow-500" />, classes: 'bg-white dark:bg-surface-800 border-yellow-200 dark:border-yellow-800' },
  info: { icon: <Info className="h-4 w-4 text-blue-500" />, classes: 'bg-white dark:bg-surface-800 border-blue-200 dark:border-blue-800' },
}

export function Toaster() {
  const { toasts, removeToast } = useToastStore()

  return (
    <ToastPrimitive.Provider swipeDirection="right">
      {toasts.map((toast) => {
        const config = variantConfig[toast.variant || 'default']
        return (
          <ToastPrimitive.Root
            key={toast.id}
            duration={toast.duration || 4000}
            onOpenChange={(open) => !open && removeToast(toast.id)}
            className={cn(
              'group pointer-events-auto relative flex items-start gap-3 w-full max-w-sm rounded-xl border p-4 shadow-lg transition-all',
              'data-[swipe=cancel]:translate-x-0 data-[swipe=end]:translate-x-[var(--radix-toast-swipe-end-x)] data-[swipe=move]:translate-x-[var(--radix-toast-swipe-move-x)] data-[swipe=move]:transition-none data-[state=open]:animate-in data-[state=closed]:animate-out data-[state=closed]:fade-out-80 data-[state=closed]:slide-out-to-right-full data-[state=open]:slide-in-from-top-full',
              config.classes
            )}
          >
            {config.icon && <div className="mt-0.5 shrink-0">{config.icon}</div>}
            <div className="flex-1">
              {toast.title && (
                <ToastPrimitive.Title className="text-sm font-semibold text-surface-900 dark:text-surface-100">
                  {toast.title}
                </ToastPrimitive.Title>
              )}
              {toast.description && (
                <ToastPrimitive.Description className="text-sm text-surface-500 dark:text-surface-400 mt-0.5">
                  {toast.description}
                </ToastPrimitive.Description>
              )}
            </div>
            <ToastPrimitive.Close
              onClick={() => removeToast(toast.id)}
              className="shrink-0 text-surface-400 hover:text-surface-600 dark:hover:text-surface-300 transition-colors"
            >
              <X className="h-4 w-4" />
            </ToastPrimitive.Close>
          </ToastPrimitive.Root>
        )
      })}
      <ToastPrimitive.Viewport className="fixed bottom-0 right-0 z-[100] flex max-h-screen flex-col-reverse gap-2 p-4 sm:max-w-sm" />
    </ToastPrimitive.Provider>
  )
}
