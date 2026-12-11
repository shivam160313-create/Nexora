import React, { useEffect, useState } from 'react'
import { Command } from 'cmdk'
import { useNavigate } from 'react-router-dom'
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
  Search,
} from 'lucide-react'
import { useChatStore } from '@/store/chat'
import { useCloudStore } from '@/store/cloud'

export interface CommandPaletteProps {
  open: boolean
  onOpenChange: (open: boolean) => void
}

export const CommandPalette: React.FC<CommandPaletteProps> = ({ open, onOpenChange }) => {
  const navigate = useNavigate()
  const { conversations, setActiveConversation } = useChatStore()
  const { resources, setSelectedResourceId } = useCloudStore()
  const [query, setQuery] = useState('')

  useEffect(() => {
    const down = (e: KeyboardEvent) => {
      if ((e.key === 'k' || e.key === 'K') && (e.metaKey || e.ctrlKey)) {
        e.preventDefault()
        onOpenChange(!open)
      }
    }
    document.addEventListener('keydown', down)
    return () => document.removeEventListener('keydown', down)
  }, [open, onOpenChange])

  if (!open) return null

  const handleSelectNav = (path: string) => {
    navigate(path)
    onOpenChange(false)
  }

  const handleSelectConversation = (id: string) => {
    setActiveConversation(id)
    navigate(`/chat/${id}`)
    onOpenChange(false)
  }

  const handleSelectResource = (id: string) => {
    setSelectedResourceId(id)
    navigate('/resources')
    onOpenChange(false)
  }

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center pt-24 bg-black/60 backdrop-blur-sm p-4 animate-in fade-in-50">
      <div
        className="w-full max-w-xl overflow-hidden rounded-2xl border border-surface-200 bg-white shadow-2xl dark:border-surface-700 dark:bg-slate-900"
        onClick={(e) => e.stopPropagation()}
      >
        <Command
          value={query}
          onValueChange={setQuery}
          className="w-full bg-transparent text-surface-900 dark:text-surface-100"
        >
          <div className="flex items-center border-b border-surface-200 px-4 dark:border-surface-700">
            <Search className="mr-3 h-5 w-5 text-surface-400" />
            <Command.Input
              placeholder="Search pages, resources, or discussions... (ESC to close)"
              className="h-14 w-full bg-transparent text-sm outline-none placeholder:text-surface-400"
              autoFocus
            />
          </div>

          <Command.List className="max-h-80 overflow-y-auto p-2">
            <Command.Empty className="py-6 text-center text-sm text-surface-400">
              No results found for &ldquo;{query}&rdquo;
            </Command.Empty>

            <Command.Group heading="Navigation" className="text-xs font-semibold uppercase text-surface-400 px-2 py-1.5">
              <Command.Item
                onSelect={() => handleSelectNav('/dashboard')}
                className="flex items-center gap-3 rounded-lg px-3 py-2 text-sm cursor-pointer hover:bg-surface-100 dark:hover:bg-surface-800"
              >
                <LayoutDashboard className="h-4 w-4 text-primary-500" />
                <span>Dashboard</span>
              </Command.Item>
              <Command.Item
                onSelect={() => handleSelectNav('/chat')}
                className="flex items-center gap-3 rounded-lg px-3 py-2 text-sm cursor-pointer hover:bg-surface-100 dark:hover:bg-surface-800"
              >
                <MessageSquare className="h-4 w-4 text-primary-500" />
                <span>Chat Assistant</span>
              </Command.Item>
              <Command.Item
                onSelect={() => handleSelectNav('/voice')}
                className="flex items-center gap-3 rounded-lg px-3 py-2 text-sm cursor-pointer hover:bg-surface-100 dark:hover:bg-surface-800"
              >
                <Mic className="h-4 w-4 text-primary-500" />
                <span>Voice Assistant</span>
              </Command.Item>
              <Command.Item
                onSelect={() => handleSelectNav('/resources')}
                className="flex items-center gap-3 rounded-lg px-3 py-2 text-sm cursor-pointer hover:bg-surface-100 dark:hover:bg-surface-800"
              >
                <Server className="h-4 w-4 text-primary-500" />
                <span>Cloud Resources</span>
              </Command.Item>
              <Command.Item
                onSelect={() => handleSelectNav('/planner')}
                className="flex items-center gap-3 rounded-lg px-3 py-2 text-sm cursor-pointer hover:bg-surface-100 dark:hover:bg-surface-800"
              >
                <Map className="h-4 w-4 text-primary-500" />
                <span>Architecture Planner</span>
              </Command.Item>
              <Command.Item
                onSelect={() => handleSelectNav('/terraform')}
                className="flex items-center gap-3 rounded-lg px-3 py-2 text-sm cursor-pointer hover:bg-surface-100 dark:hover:bg-surface-800"
              >
                <Code2 className="h-4 w-4 text-primary-500" />
                <span>Terraform Studio</span>
              </Command.Item>
              <Command.Item
                onSelect={() => handleSelectNav('/deployments')}
                className="flex items-center gap-3 rounded-lg px-3 py-2 text-sm cursor-pointer hover:bg-surface-100 dark:hover:bg-surface-800"
              >
                <Rocket className="h-4 w-4 text-primary-500" />
                <span>Deployments</span>
              </Command.Item>
              <Command.Item
                onSelect={() => handleSelectNav('/security')}
                className="flex items-center gap-3 rounded-lg px-3 py-2 text-sm cursor-pointer hover:bg-surface-100 dark:hover:bg-surface-800"
              >
                <Shield className="h-4 w-4 text-primary-500" />
                <span>Security & Compliance</span>
              </Command.Item>
              <Command.Item
                onSelect={() => handleSelectNav('/costs')}
                className="flex items-center gap-3 rounded-lg px-3 py-2 text-sm cursor-pointer hover:bg-surface-100 dark:hover:bg-surface-800"
              >
                <DollarSign className="h-4 w-4 text-primary-500" />
                <span>Cost Optimizer</span>
              </Command.Item>
              <Command.Item
                onSelect={() => handleSelectNav('/logs')}
                className="flex items-center gap-3 rounded-lg px-3 py-2 text-sm cursor-pointer hover:bg-surface-100 dark:hover:bg-surface-800"
              >
                <FileText className="h-4 w-4 text-primary-500" />
                <span>Logs & Audits</span>
              </Command.Item>
              <Command.Item
                onSelect={() => handleSelectNav('/settings')}
                className="flex items-center gap-3 rounded-lg px-3 py-2 text-sm cursor-pointer hover:bg-surface-100 dark:hover:bg-surface-800"
              >
                <Settings className="h-4 w-4 text-primary-500" />
                <span>Settings</span>
              </Command.Item>
            </Command.Group>

            {conversations.length > 0 && (
              <Command.Group heading="Recent Conversations" className="text-xs font-semibold uppercase text-surface-400 px-2 py-1.5 mt-2">
                {conversations.slice(0, 4).map((c) => (
                  <Command.Item
                    key={c.id}
                    onSelect={() => handleSelectConversation(c.id)}
                    className="flex items-center gap-3 rounded-lg px-3 py-2 text-sm cursor-pointer hover:bg-surface-100 dark:hover:bg-surface-800"
                  >
                    <MessageSquare className="h-4 w-4 text-violet-500" />
                    <span className="truncate">{c.title}</span>
                  </Command.Item>
                ))}
              </Command.Group>
            )}

            {resources.length > 0 && (
              <Command.Group heading="Cloud Resources" className="text-xs font-semibold uppercase text-surface-400 px-2 py-1.5 mt-2">
                {resources.slice(0, 5).map((r) => (
                  <Command.Item
                    key={r.id}
                    onSelect={() => handleSelectResource(r.id)}
                    className="flex items-center justify-between rounded-lg px-3 py-2 text-sm cursor-pointer hover:bg-surface-100 dark:hover:bg-surface-800"
                  >
                    <div className="flex items-center gap-3 truncate">
                      <Server className="h-4 w-4 text-emerald-500" />
                      <span className="truncate font-medium">{r.name}</span>
                    </div>
                    <span className="text-xs text-surface-400 shrink-0">{r.resourceType}</span>
                  </Command.Item>
                ))}
              </Command.Group>
            )}
          </Command.List>
        </Command>
      </div>
      <div className="fixed inset-0 -z-10" onClick={() => onOpenChange(false)} />
    </div>
  )
}
