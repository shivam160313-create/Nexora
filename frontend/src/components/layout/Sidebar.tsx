import React from 'react'
import { NavLink } from 'react-router-dom'
import {
  LayoutDashboard,
  MessageSquare,
  Mic,
  Server,
  Map,
  Code2,
  Rocket,
  Shield,
  DollarSign,
  FileText,
  Settings,
  ChevronLeft,
  ChevronRight,
  Cpu,
  Cloud,
  Layers,
} from 'lucide-react'
import { useTranslation } from 'react-i18next'
import { cn } from '@/lib/utils'
import { useSettingsStore } from '@/store/settings'

export const Sidebar: React.FC = () => {
  const { t } = useTranslation()
  const { sidebarCollapsed, toggleSidebar, aiProvider, cloudProvider } = useSettingsStore()

  const navItems = [
    { to: '/dashboard', label: t('nav.dashboard'), icon: LayoutDashboard },
    { to: '/chat', label: t('nav.chat'), icon: MessageSquare },
    { to: '/voice', label: t('nav.voice'), icon: Mic },
    { to: '/resources', label: t('nav.resources'), icon: Server },
    { to: '/planner', label: t('nav.planner'), icon: Map },
    { to: '/terraform', label: t('nav.terraform'), icon: Code2 },
    { to: '/deployments', label: t('nav.deployments'), icon: Rocket },
    { to: '/security', label: t('nav.security'), icon: Shield },
    { to: '/costs', label: t('nav.costs'), icon: DollarSign },
    { to: '/logs', label: t('nav.logs'), icon: FileText },
    { to: '/settings', label: t('nav.settings'), icon: Settings },
  ]

  return (
    <aside
      className={cn(
        'relative flex flex-col border-r border-surface-200/80 bg-white dark:border-surface-800 dark:bg-slate-900/95 transition-all duration-300 ease-in-out z-30 select-none shrink-0',
        sidebarCollapsed ? 'w-16' : 'w-64'
      )}
    >
      {/* Brand Header */}
      <div className="flex h-16 items-center px-4 border-b border-surface-200/80 dark:border-surface-800 justify-between">
        <div className="flex items-center gap-3 overflow-hidden">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-gradient-to-tr from-primary-600 via-primary-500 to-violet-600 shadow-md shadow-primary-500/20 text-white">
            <Layers className="h-5 w-5" />
          </div>
          {!sidebarCollapsed && (
            <div className="flex flex-col">
              <span className="text-lg font-bold tracking-tight bg-gradient-to-r from-primary-600 to-violet-600 bg-clip-text text-transparent">
                NEXORA
              </span>
              <span className="text-[10px] font-medium tracking-wider text-surface-400 uppercase -mt-1">
                Zero-Touch Cloud
              </span>
            </div>
          )}
        </div>

        <button
          onClick={toggleSidebar}
          aria-label={sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          className="hidden md:flex h-7 w-7 items-center justify-center rounded-lg text-surface-400 hover:text-surface-700 hover:bg-surface-100 dark:hover:bg-surface-800 dark:hover:text-surface-200 transition-colors"
        >
          {sidebarCollapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
        </button>
      </div>

      {/* Navigation List */}
      <nav className="flex-1 overflow-y-auto px-2 py-4 space-y-1">
        {navItems.map((item) => {
          const Icon = item.icon
          return (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                cn(
                  'flex items-center gap-3 rounded-xl px-3 py-2 text-sm font-medium transition-colors group relative',
                  isActive
                    ? 'bg-primary-50 text-primary-600 dark:bg-primary-950/70 dark:text-primary-400 font-semibold'
                    : 'text-surface-600 hover:bg-surface-100 hover:text-surface-900 dark:text-surface-400 dark:hover:bg-surface-800/60 dark:hover:text-surface-200'
                )
              }
              title={sidebarCollapsed ? item.label : undefined}
            >
              <Icon className="h-5 w-5 shrink-0 transition-transform group-hover:scale-105" />
              {!sidebarCollapsed && <span className="truncate">{item.label}</span>}
            </NavLink>
          )
        })}
      </nav>

      {/* Engine & Status Badges */}
      <div className="p-3 border-t border-surface-200/80 dark:border-surface-800 space-y-2">
        <div
          className={cn(
            'flex items-center rounded-lg p-2 transition-colors bg-surface-50 dark:bg-surface-800/50',
            sidebarCollapsed ? 'justify-center' : 'justify-between'
          )}
          title={`AI Engine: ${aiProvider.toUpperCase()}`}
        >
          <div className="flex items-center gap-2 overflow-hidden">
            <Cpu className="h-4 w-4 text-primary-500 shrink-0" />
            {!sidebarCollapsed && (
              <span className="text-xs font-medium text-surface-700 dark:text-surface-300 truncate">
                AI: {aiProvider.toUpperCase()}
              </span>
            )}
          </div>
          {!sidebarCollapsed && (
            <span
              className={cn(
                'inline-block h-2 w-2 rounded-full',
                aiProvider === 'mock' ? 'bg-amber-400 ring-2 ring-amber-400/20' : 'bg-emerald-500 ring-2 ring-emerald-500/20'
              )}
            />
          )}
        </div>

        <div
          className={cn(
            'flex items-center rounded-lg p-2 transition-colors bg-surface-50 dark:bg-surface-800/50',
            sidebarCollapsed ? 'justify-center' : 'justify-between'
          )}
          title={`Cloud: ${cloudProvider.toUpperCase()}`}
        >
          <div className="flex items-center gap-2 overflow-hidden">
            <Cloud className="h-4 w-4 text-violet-500 shrink-0" />
            {!sidebarCollapsed && (
              <span className="text-xs font-medium text-surface-700 dark:text-surface-300 truncate">
                Cloud: {cloudProvider.toUpperCase()}
              </span>
            )}
          </div>
          {!sidebarCollapsed && (
            <span className="inline-block h-2 w-2 rounded-full bg-emerald-500 ring-2 ring-emerald-500/20" />
          )}
        </div>
      </div>
    </aside>
  )
}
