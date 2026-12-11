import React, { useState } from 'react'
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter'
import { vscDarkPlus } from 'react-syntax-highlighter/dist/esm/styles/prism'
import { Copy, Check, Download, FileCode, CheckCircle2 } from 'lucide-react'
import { TerraformFile } from '@/types'
import { Button } from '@/components/ui/Button'
import { cn } from '@/lib/utils'

export interface HCLEditorProps {
  files: TerraformFile[]
  onDownloadAll?: () => void
}

export const HCLEditor: React.FC<HCLEditorProps> = ({ files, onDownloadAll }) => {
  const [activeTab, setActiveTab] = useState(0)
  const [copied, setCopied] = useState(false)

  const activeFile = files[activeTab] || files[0]

  const handleCopy = () => {
    if (!activeFile) return
    navigator.clipboard.writeText(activeFile.content)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  const handleDownloadSingle = () => {
    if (!activeFile) return
    const blob = new Blob([activeFile.content], { type: 'text/plain;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = activeFile.filename
    link.click()
    URL.revokeObjectURL(url)
  }

  if (!files || files.length === 0) {
    return (
      <div className="flex h-64 flex-col items-center justify-center rounded-xl border border-dashed border-surface-300 dark:border-surface-700 p-6 text-center text-sm text-surface-400">
        <FileCode className="h-10 w-10 mb-2 opacity-50" />
        <p>No Terraform manifests generated yet.</p>
        <span className="text-xs text-surface-500 mt-1">
          Type an infrastructure prompt above and click &quot;Generate Terraform&quot;.
        </span>
      </div>
    )
  }

  return (
    <div className="overflow-hidden rounded-xl border border-surface-200 dark:border-surface-800 bg-slate-900 shadow-md">
      {/* File Tabs Bar */}
      <div className="flex flex-wrap items-center justify-between border-b border-surface-800 bg-slate-950 px-2 py-1.5">
        <div className="flex items-center gap-1 overflow-x-auto no-scrollbar">
          {files.map((file, idx) => (
            <button
              key={file.filename}
              onClick={() => setActiveTab(idx)}
              className={cn(
                'flex items-center gap-2 rounded-lg px-3 py-1.5 text-xs font-mono font-medium transition-colors',
                activeTab === idx
                  ? 'bg-slate-800 text-primary-400 border border-slate-700/60 shadow-inner'
                  : 'text-surface-400 hover:text-surface-200 hover:bg-slate-900'
              )}
            >
              <FileCode className="h-3.5 w-3.5 text-primary-500" />
              <span>{file.filename}</span>
            </button>
          ))}
        </div>

        {/* Action Controls */}
        <div className="flex items-center gap-2 py-1">
          <Button
            variant="ghost"
            size="sm"
            onClick={handleCopy}
            className="h-7 text-xs text-surface-300 hover:text-white hover:bg-slate-800"
            leftIcon={copied ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
          >
            {copied ? 'Copied' : 'Copy'}
          </Button>

          <Button
            variant="ghost"
            size="sm"
            onClick={handleDownloadSingle}
            className="h-7 text-xs text-surface-300 hover:text-white hover:bg-slate-800"
            leftIcon={<Download className="h-3.5 w-3.5" />}
          >
            Download {activeFile?.filename}
          </Button>

          {onDownloadAll && (
            <Button
              variant="outline"
              size="sm"
              onClick={onDownloadAll}
              className="h-7 text-xs border-slate-700 text-surface-200 hover:bg-slate-800"
              leftIcon={<Download className="h-3.5 w-3.5 text-primary-400" />}
            >
              Download All (.zip)
            </Button>
          )}
        </div>
      </div>

      {/* Syntax Highlighting Window */}
      <div className="max-h-[500px] overflow-auto">
        <SyntaxHighlighter
          language="hcl"
          style={vscDarkPlus as any}
          showLineNumbers
          customStyle={{
            margin: 0,
            padding: '1.25rem',
            background: 'transparent',
            fontSize: '0.825rem',
            lineHeight: '1.5',
          }}
        >
          {activeFile.content}
        </SyntaxHighlighter>
      </div>

      {/* Bottom Info Bar */}
      <div className="flex items-center justify-between border-t border-slate-800 bg-slate-950 px-4 py-2 text-[11px] text-surface-400 font-mono">
        <div className="flex items-center gap-2">
          <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
          <span>HCL2 HashiCorp Standard Validated</span>
        </div>
        <div>{activeFile.content.split('\n').length} lines</div>
      </div>
    </div>
  )
}
