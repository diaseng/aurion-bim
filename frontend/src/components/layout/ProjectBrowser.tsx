import React from 'react'
import { Layers3 } from 'lucide-react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'

export interface ProjectBrowserAction {
  id: string
  label: string
  onClick: () => void
}

export interface ProjectBrowserItem {
  id: string
  label: string
  meta?: string
  detail?: string
  badge?: string
  iconSrc?: string
  indent?: number
  active?: boolean
  onClick?: () => void
}

export interface ProjectBrowserSection {
  id: string
  title: string
  items: ProjectBrowserItem[]
  emptyLabel?: string
  actions?: ProjectBrowserAction[]
}

interface ProjectBrowserProps {
  title: string
  subtitle?: string
  sections: ProjectBrowserSection[]
  className?: string
}

function TreeIndent(props: { level: number }) {
  if (props.level <= 0) {
    return null
  }

  return (
    <div className="mt-0.5 flex shrink-0 items-start">
      {Array.from({ length: props.level }).map((_, index) => (
        <span
          key={`branch-${index}`}
          className="flex h-10 w-4 items-start justify-center"
        >
          <span className="h-full w-px border-l border-dashed border-slate-200" />
        </span>
      ))}
      <span className="mt-4 h-px w-3 bg-slate-300" />
    </div>
  )
}

export const ProjectBrowser: React.FC<ProjectBrowserProps> = ({
  title,
  subtitle,
  sections,
  className = '',
}) => {
  useI18nTick() // re-render ao trocar idioma/país
  return (
    <div className={`rounded-2xl border border-slate-200 bg-white/95 p-4 shadow-sm ${className}`} data-testid="project-browser">
      <div className="flex items-center gap-2">
        <Layers3 className="h-4 w-4 text-slate-500" />
        <div>
          <div className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-500">{t('aurion.browser_navigation_tree')}</div>
          <div className="text-sm font-semibold text-slate-900">{title}</div>
        </div>
      </div>
      {subtitle ? <div className="mt-1 text-xs text-slate-500">{subtitle}</div> : null}

      <div className="mt-3 space-y-3">
        {sections.map((section) => (
          <div key={section.id} className="rounded-xl border border-slate-200 bg-slate-50/70 p-3">
            <div className="flex items-center justify-between gap-2">
              <div className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-500">
                {section.title}
              </div>
              {section.actions?.length ? (
                <div className="flex flex-wrap gap-1">
                  {section.actions.map((action) => (
                    <button
                      key={action.id}
                      type="button"
                      className="rounded-full border border-slate-200 bg-white px-2 py-1 text-[11px] font-medium text-slate-600"
                      onClick={action.onClick}
                    >
                      {action.label}
                    </button>
                  ))}
                </div>
              ) : null}
            </div>

            <div className="mt-3 space-y-2">
              {section.items.length ? (
                section.items.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    className={`block w-full rounded-xl border px-3 py-2 text-left text-xs transition ${
                      item.active
                        ? 'border-slate-900 bg-slate-900 text-white shadow-sm'
                        : 'border-slate-200 bg-white text-slate-700 hover:border-slate-300 hover:bg-slate-50'
                    } ${item.onClick ? '' : 'cursor-default'}`}
                    onClick={() => item.onClick?.()}
                    disabled={!item.onClick}
                    data-testid={`project-browser-item-${item.id}`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex min-w-0 items-start gap-2">
                        <TreeIndent level={item.indent ?? 0} />
                        {item.iconSrc ? (
                          <img
                            src={item.iconSrc}
                            alt=""
                            className={`mt-0.5 h-4 w-4 shrink-0 object-contain ${item.active ? 'rounded bg-white/10 p-0.5' : ''}`}
                          />
                        ) : (
                          <span className={`mt-1 h-2.5 w-2.5 shrink-0 rounded-full ${item.active ? 'bg-white/80' : 'bg-slate-300'}`} />
                        )}
                        <div className="min-w-0">
                          <div className="truncate font-semibold">{item.label}</div>
                          {item.meta ? (
                            <div className={item.active ? 'truncate text-slate-300' : 'truncate text-slate-500'}>
                              {item.meta}
                            </div>
                          ) : null}
                          {item.detail ? (
                            <div className={item.active ? 'mt-1 text-slate-300/90' : 'mt-1 text-slate-500'}>
                              {item.detail}
                            </div>
                          ) : null}
                        </div>
                      </div>
                      {item.badge ? (
                        <span
                          className={`shrink-0 rounded-full border px-2 py-1 text-[10px] font-semibold uppercase tracking-[0.12em] ${
                            item.active
                              ? 'border-white/20 bg-white/10 text-white'
                              : 'border-slate-200 bg-slate-50 text-slate-500'
                          }`}
                        >
                          {item.badge}
                        </span>
                      ) : null}
                    </div>
                  </button>
                ))
              ) : (
                <div className="rounded-xl border border-dashed border-slate-200 bg-white px-3 py-3 text-xs text-slate-500">
                  {section.emptyLabel || t('aurion.browser_no_items')}
                </div>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
