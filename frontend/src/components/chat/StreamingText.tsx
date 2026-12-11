import React from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter'
import { vscDarkPlus } from 'react-syntax-highlighter/dist/esm/styles/prism'
import { cn } from '@/lib/utils'

export interface StreamingTextProps {
  content: string
  className?: string
}

export const StreamingText: React.FC<StreamingTextProps> = ({ content, className }) => {
  return (
    <div className={cn('relative prose dark:prose-invert max-w-none text-sm leading-relaxed', className)}>
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          code({ inline, className: codeClass, children, ...props }: any) {
            const match = /language-(\w+)/.exec(codeClass || '')
            return !inline && match ? (
              <div className="relative my-2 rounded-lg overflow-hidden border border-surface-700">
                <div className="bg-surface-800 px-3 py-1 text-xs font-mono text-surface-300">
                  {match[1]}
                </div>
                <SyntaxHighlighter
                  style={vscDarkPlus as any}
                  language={match[1]}
                  PreTag="div"
                  customStyle={{ margin: 0, borderRadius: 0, fontSize: '0.825rem' }}
                  {...props}
                >
                  {String(children).replace(/\n$/, '')}
                </SyntaxHighlighter>
              </div>
            ) : (
              <code
                className="bg-surface-100 dark:bg-surface-800 text-primary-600 dark:text-primary-400 px-1.5 py-0.5 rounded font-mono text-xs"
                {...props}
              >
                {children}
              </code>
            )
          },
        }}
      >
        {content}
      </ReactMarkdown>
      {/* Blinking cursor */}
      <span className="inline-block w-2 h-4 ml-1 bg-primary-500 animate-pulse align-middle" />
    </div>
  )
}
