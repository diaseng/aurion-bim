import React from 'react'

export interface DisciplineBrowserItem {
  id: string
  label: string
  meta?: string
  detail?: string
  badge?: string
  tone?: 'neutral' | 'ready' | 'attention' | 'info'
  resourceKey?: string
  elementId?: string
}

export interface DisciplineBrowserSection {
  id: string
  label: string
  description?: string
  items: DisciplineBrowserItem[]
}

interface DisciplineBrowserPanelProps {
  title?: string
  subtitle?: string
  sections: DisciplineBrowserSection[]
  selectedItemId?: string | null
  onSelectItem?: (item: DisciplineBrowserItem) => void
  emptyMessage?: string
}

function itemToneClasses(tone?: DisciplineBrowserItem['tone'], selected = false): string {
  if (selected) {
    return 'border-slate-400 bg-slate-100 text-slate-900 shadow-sm'
  }
  if (tone === 'ready') {
    return 'border-emerald-200 bg-emerald-50 text-emerald-900'
  }
  if (tone === 'attention') {
    return 'border-amber-200 bg-amber-50 text-amber-900'
  }
  if (tone === 'info') {
    return 'border-sky-200 bg-sky-50 text-sky-900'
  }
  return 'border-slate-200 bg-white text-slate-900'
}

function badgeClasses(tone?: DisciplineBrowserItem['tone']): string {
  if (tone === 'ready') return 'border-emerald-200 bg-emerald-100 text-emerald-700'
  if (tone === 'attention') return 'border-amber-200 bg-amber-100 text-amber-700'
  if (tone === 'info') return 'border-sky-200 bg-sky-100 text-sky-700'
  return 'border-slate-200 bg-slate-100 text-slate-600'
}

export function buildDefaultBrowserSections(options: {
  title: string
  resources: Array<{ key: string; label: string }>
  itemsByResource: Record<string, any[]>
  activeResourceKey: string
  selectedViewerElement: any | null
}): DisciplineBrowserSection[] {
  const resourceSection: DisciplineBrowserSection = {
    id: 'resources',
    label: 'Recursos',
    description: 'Colecoes reais do modulo no contexto atual.',
    items: options.resources.map((resource) => ({
      id: `resource:${resource.key}`,
      label: resource.label,
      meta: `${(options.itemsByResource[resource.key] ?? []).length} itens`,
      badge: resource.key === options.activeResourceKey ? 'ativo' : undefined,
      tone: resource.key === options.activeResourceKey ? 'info' : 'neutral',
      resourceKey: resource.key,
    })),
  }

  const selectedSection: DisciplineBrowserSection = {
    id: 'selection',
    label: 'Selecao',
    description: 'Elemento atualmente em foco no viewer.',
    items: options.selectedViewerElement?.id
      ? [
          {
            id: `selected:${String(options.selectedViewerElement.id)}`,
            label: String(options.selectedViewerElement.type || options.title),
            meta: String(options.selectedViewerElement.id),
            detail: 'Elemento sincronizado com inspector e formulario.',
            badge: 'viewer',
            tone: 'ready',
            elementId: String(options.selectedViewerElement.id),
          },
        ]
      : [
          {
            id: 'selected:none',
            label: 'Nenhum elemento selecionado',
            detail: 'Clique em um item do viewer ou da lista para abrir o inspector.',
            tone: 'neutral',
          },
        ],
  }

  return [resourceSection, selectedSection]
}

export const DisciplineBrowserPanel: React.FC<DisciplineBrowserPanelProps> = ({
  title = 'Browser',
  subtitle = 'Estrutura contextual unificada para navegar por recurso, elemento e readiness.',
  sections,
  selectedItemId,
  onSelectItem,
  emptyMessage = 'Nenhum contexto de browser disponivel.',
}) => {
  const nonEmptySections = sections.filter((section) => section.items.length > 0)

  if (!nonEmptySections.length) {
    return (
      <div className="rounded-xl border border-slate-200 bg-white p-4 text-sm text-slate-500">
        {emptyMessage}
      </div>
    )
  }

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="text-sm font-semibold text-slate-900">{title}</div>
          <div className="mt-1 text-xs text-slate-500">{subtitle}</div>
        </div>
        <div className="rounded-full border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] uppercase tracking-wide text-slate-500">
          {nonEmptySections.length} secoes
        </div>
      </div>

      <div className="mt-4 grid gap-3">
        {nonEmptySections.map((section) => (
          <div key={section.id} className="rounded-xl border border-slate-200 bg-slate-50/70 p-3">
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">{section.label}</div>
                {section.description ? (
                  <div className="mt-1 text-xs text-slate-500">{section.description}</div>
                ) : null}
              </div>
              <div className="rounded-full border border-slate-200 bg-white px-2 py-1 text-[11px] text-slate-500">
                {section.items.length} itens
              </div>
            </div>

            <div className="mt-3 grid gap-2">
              {section.items.map((item) => {
                const interactive = Boolean(onSelectItem && (item.elementId || item.resourceKey))
                const selected = selectedItemId === item.id || selectedItemId === item.elementId
                const content = (
                  <>
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <div className="text-sm font-medium">{item.label}</div>
                        {item.meta ? <div className="mt-1 text-xs opacity-80">{item.meta}</div> : null}
                      </div>
                      {item.badge ? (
                        <span className={`rounded-full border px-2 py-1 text-[11px] font-medium ${badgeClasses(item.tone)}`}>
                          {item.badge}
                        </span>
                      ) : null}
                    </div>
                    {item.detail ? <div className="mt-2 text-xs opacity-80">{item.detail}</div> : null}
                  </>
                )

                if (!interactive) {
                  return (
                    <div key={item.id} className={`rounded-lg border px-3 py-3 ${itemToneClasses(item.tone, selected)}`}>
                      {content}
                    </div>
                  )
                }

                return (
                  <button
                    key={item.id}
                    type="button"
                    className={`w-full rounded-lg border px-3 py-3 text-left transition hover:border-slate-300 hover:bg-white ${itemToneClasses(item.tone, selected)}`}
                    onClick={() => onSelectItem?.(item)}
                  >
                    {content}
                  </button>
                )
              })}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
