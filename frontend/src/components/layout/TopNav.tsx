import React, { useEffect, useState } from 'react'
import {
  Menu,
  Search,
  Bell,
  Sun,
  Moon,
  Globe,
  Command as CommandIcon,
  Check,
  ShieldAlert,
  Cpu,
} from 'lucide-react'
import { useLocation, useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { useTheme } from '@/hooks/useTheme'
import { useSettingsStore } from '@/store/settings'
import { SUPPORTED_LANGUAGES, LanguageCode } from '@/lib/constants'
import { Avatar, AvatarFallback } from '@/components/ui/Avatar'
import { CommandPalette } from './CommandPalette'
import { securityApi } from '@/api/security'
import { settingsApi } from '@/api/settings'

export interface TopNavProps {
  onMobileMenuToggle: () => void
}

export const TopNav: React.FC<TopNavProps> = ({ onMobileMenuToggle }) => {
  const { t, i18n } = useTranslation()
  const { theme, toggleTheme } = useTheme()
  const { language, setLanguage, aiProvider, cloudProvider, setAiProvider, setCloudProvider } =
    useSettingsStore()
  const location = useLocation()
  const navigate = useNavigate()

  const [commandPaletteOpen, setCommandPaletteOpen] = useState(false)
  const [langDropdownOpen, setLangDropdownOpen] = useState(false)
  const [notificationsOpen, setNotificationsOpen] = useState(false)
  const [openFindingsCount, setOpenFindingsCount] = useState<number>(0)

  useEffect(() => {
    let active = true
    settingsApi
      .getHealth()
      .then((h) => {
        if (!active) return
        if (h.ai_provider) setAiProvider(h.ai_provider)
        if (h.cloud_provider) setCloudProvider(h.cloud_provider)
      })
      .catch(() => {})
    securityApi
      .getSummary()
      .then((s) => {
        if (active) setOpenFindingsCount(s.totalOpenFindings)
      })
      .catch(() => {})
    return () => {
      active = false
    }
  }, [setAiProvider, setCloudProvider])

  // Determine current page title
  const getPageTitle = () => {
    const path = location.pathname.split('/')[1] || 'dashboard'
    return t(`nav.${path}`, path.charAt(0).toUpperCase() + path.slice(1))
  }

  const handleLanguageChange = (code: LanguageCode) => {
    setLanguage(code)
    i18n.changeLanguage(code)
    setLangDropdownOpen(false)
  }

  return (
    <>
      <header className="sticky top-0 z-20 flex h-16 w-full items-center justify-between border-b border-surface-200/80 bg-white/90 px-4 md:px-6 backdrop-blur-md dark:border-surface-800 dark:bg-slate-900/90 transition-colors">
        {/* Left: Mobile hamburger & Breadcrumb */}
        <div className="flex items-center gap-3">
          <button
            onClick={onMobileMenuToggle}
            className="md:hidden flex h-9 w-9 items-center justify-center rounded-lg text-surface-500 hover:bg-surface-100 dark:hover:bg-surface-800"
            aria-label="Toggle mobile menu"
          >
            <Menu className="h-5 w-5" />
          </button>
          <div className="flex items-center gap-2">
            <span className="text-sm font-semibold tracking-tight text-surface-800 dark:text-surface-100">
              {getPageTitle()}
            </span>
          </div>
        </div>

        {/* Center: Global Search Bar triggering CommandPalette */}
        <div className="flex-1 max-w-md mx-4 hidden sm:block">
          <button
            onClick={() => setCommandPaletteOpen(true)}
            className="flex h-9 w-full items-center justify-between rounded-xl border border-surface-200 bg-surface-50/80 px-3 text-xs text-surface-400 hover:border-surface-300 hover:bg-surface-100/80 dark:border-surface-800 dark:bg-surface-800/60 dark:hover:border-surface-700 transition-colors"
          >
            <div className="flex items-center gap-2">
              <Search className="h-3.5 w-3.5" />
              <span>Search commands, resources, chats...</span>
            </div>
            <kbd className="hidden sm:inline-flex items-center gap-1 rounded bg-surface-200/60 px-1.5 py-0.5 font-mono text-[10px] text-surface-600 dark:bg-surface-700 dark:text-surface-300">
              <CommandIcon className="h-3 w-3" />K
            </kbd>
          </button>
        </div>

        {/* Right: Actions */}
        <div className="flex items-center gap-2">
          {/* Mobile search trigger */}
          <button
            onClick={() => setCommandPaletteOpen(true)}
            className="sm:hidden flex h-9 w-9 items-center justify-center rounded-lg text-surface-500 hover:bg-surface-100 dark:hover:bg-surface-800"
            aria-label="Search"
          >
            <Search className="h-4 w-4" />
          </button>

          {/* Language Selector Dropdown */}
          <div className="relative">
            <button
              onClick={() => setLangDropdownOpen(!langDropdownOpen)}
              className="flex h-9 items-center gap-1.5 rounded-lg px-2.5 text-xs font-medium text-surface-600 hover:bg-surface-100 dark:text-surface-300 dark:hover:bg-surface-800 transition-colors"
              title="Change Language"
            >
              <Globe className="h-4 w-4 text-surface-500" />
              <span className="uppercase">{language}</span>
            </button>

            {langDropdownOpen && (
              <>
                <div
                  className="fixed inset-0 z-40"
                  onClick={() => setLangDropdownOpen(false)}
                />
                <div className="absolute right-0 top-11 z-50 w-40 overflow-hidden rounded-xl border border-surface-200 bg-white p-1 shadow-lg dark:border-surface-700 dark:bg-slate-900">
                  {SUPPORTED_LANGUAGES.map((lang) => (
                    <button
                      key={lang.code}
                      onClick={() => handleLanguageChange(lang.code)}
                      className="flex w-full items-center justify-between rounded-lg px-3 py-2 text-xs text-surface-700 hover:bg-surface-100 dark:text-surface-200 dark:hover:bg-surface-800"
                    >
                      <div className="flex flex-col text-left">
                        <span className="font-medium">{lang.name}</span>
                        <span className="text-[10px] text-surface-400">{lang.nativeName}</span>
                      </div>
                      {language === lang.code && <Check className="h-4 w-4 text-primary-600" />}
                    </button>
                  ))}
                </div>
              </>
            )}
          </div>

          {/* Theme Toggle */}
          <button
            onClick={toggleTheme}
            className="flex h-9 w-9 items-center justify-center rounded-lg text-surface-500 hover:bg-surface-100 dark:hover:bg-surface-800 dark:text-surface-400 transition-colors"
            title={`Switch to ${theme === 'dark' ? 'Light' : 'Dark'} mode`}
          >
            {theme === 'dark' ? <Sun className="h-4 w-4 text-amber-400" /> : <Moon className="h-4 w-4 text-surface-600" />}
          </button>

          {/* Notifications Bell */}
          <div className="relative">
            <button
              onClick={() => setNotificationsOpen(!notificationsOpen)}
              className="relative flex h-9 w-9 items-center justify-center rounded-lg text-surface-500 hover:bg-surface-100 dark:hover:bg-surface-800 dark:text-surface-400 transition-colors"
              title="Notifications"
            >
              <Bell className="h-4 w-4" />
              <span className="absolute top-2 right-2 h-2 w-2 rounded-full bg-primary-600 ring-2 ring-white dark:ring-slate-900" />
            </button>

            {notificationsOpen && (
              <>
                <div
                  className="fixed inset-0 z-40"
                  onClick={() => setNotificationsOpen(false)}
                />
                <div className="absolute right-0 top-11 z-50 w-80 overflow-hidden rounded-xl border border-surface-200 bg-white p-3 shadow-xl dark:border-surface-700 dark:bg-slate-900">
                  <div className="flex items-center justify-between pb-2 border-b border-surface-100 dark:border-surface-800">
                    <span className="text-xs font-semibold text-surface-900 dark:text-surface-100">
                      Workspace Status & Alerts
                    </span>
                    <span className="text-[10px] bg-primary-500/10 text-primary-400 px-2 py-0.5 rounded-full font-medium">
                      {openFindingsCount} Open
                    </span>
                  </div>
                  <div className="py-2 space-y-2">
                    <button
                      onClick={() => {
                        setNotificationsOpen(false)
                        navigate('/security')
                      }}
                      className="w-full text-left p-2.5 rounded-lg bg-surface-50 hover:bg-surface-100 dark:bg-surface-800/60 dark:hover:bg-surface-800 text-xs transition-colors"
                    >
                      <div className="flex items-center gap-1.5 font-semibold text-amber-500">
                        <ShieldAlert className="h-3.5 w-3.5" />
                        <span>{openFindingsCount} Security Findings Detected</span>
                      </div>
                      <p className="text-[11px] text-surface-500 dark:text-surface-400 mt-0.5">
                        Click to inspect CIS &amp; Checkov posture findings.
                      </p>
                    </button>
                    <button
                      onClick={() => {
                        setNotificationsOpen(false)
                        navigate('/settings')
                      }}
                      className="w-full text-left p-2.5 rounded-lg bg-surface-50 hover:bg-surface-100 dark:bg-surface-800/60 dark:hover:bg-surface-800 text-xs transition-colors"
                    >
                      <div className="flex items-center gap-1.5 font-semibold text-emerald-500">
                        <Cpu className="h-3.5 w-3.5" />
                        <span>
                          Providers: AI={aiProvider.toUpperCase()} / Cloud={cloudProvider.toUpperCase()}
                        </span>
                      </div>
                      <p className="text-[11px] text-surface-500 dark:text-surface-400 mt-0.5">
                        Local demonstration environment active.
                      </p>
                    </button>
                  </div>
                </div>
              </>
            )}
          </div>

          {/* User Profile Avatar */}
          <div className="pl-1">
            <Avatar className="h-8 w-8 ring-1 ring-surface-200 dark:ring-surface-700">
              <AvatarFallback className="bg-gradient-to-tr from-primary-600 to-violet-600 text-white font-bold text-xs">
                NX
              </AvatarFallback>
            </Avatar>
          </div>
        </div>
      </header>

      {/* Global Command Palette */}
      <CommandPalette open={commandPaletteOpen} onOpenChange={setCommandPaletteOpen} />
    </>
  )
}
