import React, { useState, useMemo } from 'react'
import { Plus, MessageSquare, Trash2, Edit2, Search, Check, X } from 'lucide-react'
import { isToday, isYesterday, subDays, isAfter } from 'date-fns'
import { ConversationSummary } from '@/types'
import { Button } from '@/components/ui/Button'
import { cn } from '@/lib/utils'

export interface ConversationListProps {
  conversations: ConversationSummary[]
  activeId: string | null
  onSelect: (id: string) => void
  onNew: () => void
  onDelete: (id: string) => void
  onRename: (id: string, newTitle: string) => void
}

export const ConversationList: React.FC<ConversationListProps> = ({
  conversations,
  activeId,
  onSelect,
  onNew,
  onDelete,
  onRename,
}) => {
  const [search, setSearch] = useState('')
  const [editingId, setEditingId] = useState<string | null>(null)
  const [editTitle, setEditTitle] = useState('')

  // Filter conversations
  const filtered = useMemo(() => {
    if (!search.trim()) return conversations
    return conversations.filter((c) =>
      c.title.toLowerCase().includes(search.toLowerCase())
    )
  }, [conversations, search])

  // Group by date
  const groups = useMemo(() => {
    const today: ConversationSummary[] = []
    const yesterday: ConversationSummary[] = []
    const last7Days: ConversationSummary[] = []
    const older: ConversationSummary[] = []

    const sevenDaysAgo = subDays(new Date(), 7)

    filtered.forEach((conv) => {
      const d = new Date(conv.updatedAt || conv.createdAt)
      if (isToday(d)) {
        today.push(conv)
      } else if (isYesterday(d)) {
        yesterday.push(conv)
      } else if (isAfter(d, sevenDaysAgo)) {
        last7Days.push(conv)
      } else {
        older.push(conv)
      }
    })

    return [
      { label: 'Today', items: today },
      { label: 'Yesterday', items: yesterday },
      { label: 'Previous 7 Days', items: last7Days },
      { label: 'Older', items: older },
    ].filter((g) => g.items.length > 0)
  }, [filtered])

  const startRename = (conv: ConversationSummary, e: React.MouseEvent) => {
    e.stopPropagation()
    setEditingId(conv.id)
    setEditTitle(conv.title)
  }

  const saveRename = (id: string, e?: React.FormEvent) => {
    e?.preventDefault()
    if (editTitle.trim()) {
      onRename(id, editTitle.trim())
    }
    setEditingId(null)
  }

  return (
    <div className="flex h-full flex-col border-r border-surface-200/80 bg-surface-50/60 dark:border-surface-800 dark:bg-slate-900/60">
      {/* Header with New Chat button */}
      <div className="p-3 border-b border-surface-200/80 dark:border-surface-800 space-y-2">
        <Button
          onClick={onNew}
          className="w-full justify-center shadow-sm"
          size="sm"
          leftIcon={<Plus className="h-4 w-4" />}
        >
          New Chat
        </Button>

        {/* Search */}
        <div className="relative">
          <Search className="absolute left-2.5 top-2.5 h-3.5 w-3.5 text-surface-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search conversations..."
            className="h-8 w-full rounded-lg border border-surface-200 bg-white pl-8 pr-3 text-xs outline-none placeholder:text-surface-400 focus:border-primary-500 dark:border-surface-700 dark:bg-slate-800 dark:text-surface-100"
          />
        </div>
      </div>

      {/* List */}
      <div className="flex-1 overflow-y-auto p-2 space-y-4">
        {groups.length === 0 ? (
          <div className="py-8 text-center text-xs text-surface-400">
            No conversations found
          </div>
        ) : (
          groups.map((group) => (
            <div key={group.label} className="space-y-1">
              <div className="px-2 text-[10px] font-bold uppercase tracking-wider text-surface-400">
                {group.label}
              </div>
              {group.items.map((conv) => {
                const isActive = conv.id === activeId
                const isEditing = conv.id === editingId

                return (
                  <div
                    key={conv.id}
                    onClick={() => !isEditing && onSelect(conv.id)}
                    onDoubleClick={(e) => startRename(conv, e)}
                    className={cn(
                      'group flex items-center justify-between rounded-xl px-2.5 py-2 text-xs font-medium cursor-pointer transition-colors',
                      isActive
                        ? 'bg-white text-primary-600 shadow-sm dark:bg-slate-800 dark:text-primary-400 font-semibold'
                        : 'text-surface-700 hover:bg-surface-100 dark:text-surface-300 dark:hover:bg-surface-800/60'
                    )}
                  >
                    <div className="flex items-center gap-2 truncate flex-1 min-w-0 mr-1">
                      <MessageSquare className="h-3.5 w-3.5 shrink-0 opacity-70" />
                      {isEditing ? (
                        <form
                          onSubmit={(e) => saveRename(conv.id, e)}
                          className="flex items-center gap-1 w-full"
                          onClick={(e) => e.stopPropagation()}
                        >
                          <input
                            type="text"
                            value={editTitle}
                            onChange={(e) => setEditTitle(e.target.value)}
                            autoFocus
                            className="h-6 w-full rounded border border-primary-500 bg-white px-1.5 text-xs text-surface-900 outline-none dark:bg-slate-900 dark:text-surface-100"
                          />
                          <button
                            type="submit"
                            className="p-1 hover:text-emerald-500"
                            title="Save"
                          >
                            <Check className="h-3 w-3" />
                          </button>
                          <button
                            type="button"
                            onClick={() => setEditingId(null)}
                            className="p-1 hover:text-red-500"
                            title="Cancel"
                          >
                            <X className="h-3 w-3" />
                          </button>
                        </form>
                      ) : (
                        <span className="truncate">{conv.title}</span>
                      )}
                    </div>

                    {!isEditing && (
                      <div className="hidden group-hover:flex items-center gap-1 shrink-0">
                        <button
                          onClick={(e) => startRename(conv, e)}
                          className="p-1 text-surface-400 hover:text-surface-700 dark:hover:text-surface-200"
                          title="Rename"
                        >
                          <Edit2 className="h-3 w-3" />
                        </button>
                        <button
                          onClick={(e) => {
                            e.stopPropagation()
                            if (window.confirm('Delete this conversation?')) {
                              onDelete(conv.id)
                            }
                          }}
                          className="p-1 text-surface-400 hover:text-red-500"
                          title="Delete"
                        >
                          <Trash2 className="h-3 w-3" />
                        </button>
                      </div>
                    )}
                  </div>
                )
              })}
            </div>
          ))
        )}
      </div>
    </div>
  )
}
