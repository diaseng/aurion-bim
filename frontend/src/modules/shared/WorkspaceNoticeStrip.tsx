import React from 'react'

type WorkspaceNoticeTone = 'success' | 'warning' | 'error' | 'info'

export interface WorkspaceNoticeItem {
  tone: WorkspaceNoticeTone
  message: string
}

interface WorkspaceNoticeStripProps {
  items: WorkspaceNoticeItem[]
  className?: string
}

function toneClasses(tone: WorkspaceNoticeTone): string {
  if (tone === 'success') {
    return 'border-emerald-200 bg-emerald-50 text-emerald-900'
  }
  if (tone === 'warning') {
    return 'border-amber-200 bg-amber-50 text-amber-900'
  }
  if (tone === 'error') {
    return 'border-rose-200 bg-rose-50 text-rose-900'
  }
  return 'border-sky-200 bg-sky-50 text-sky-900'
}

export const WorkspaceNoticeStrip: React.FC<WorkspaceNoticeStripProps> = ({
  items,
  className = '',
}) => {
  const visibleItems = items.filter((item) => String(item.message || '').trim().length > 0)

  if (!visibleItems.length) {
    return null
  }

  return (
    <div className={`grid gap-2 ${className}`.trim()}>
      {visibleItems.map((item, index) => (
        <div
          key={`${item.tone}-${index}-${item.message}`}
          className={`rounded-lg border px-3 py-2 text-sm ${toneClasses(item.tone)}`}
        >
          {item.message}
        </div>
      ))}
    </div>
  )
}
