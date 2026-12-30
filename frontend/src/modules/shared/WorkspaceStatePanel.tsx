import React from 'react'
import { t, translateServerLabel, useI18nTick } from '@/i18n/LanguageSelector'
import { Button } from '@/components/ui'

export type WorkspaceStateKind =
  | 'loading'
  | 'ready_to_author'
  | 'needs_publish_revision'
  | 'needs_catalog_selection'
  | 'no_selection'
  | 'backend_unavailable'
  | 'validation_warning'
  | 'real_error'

export interface WorkspaceStateAction {
  label: string
  onClick?: () => void
  variant?: 'default' | 'outline'
  disabled?: boolean
  testId?: string
}

export interface WorkspaceStateDescriptor {
  kind: WorkspaceStateKind
  title: string
  detail: string
  emphasis?: string
  actions?: WorkspaceStateAction[]
}

type WorkspaceStateSurface = 'workflow' | 'browser' | 'palette' | 'canvas'

const WORKSPACE_STATE_STYLES: Record<
  WorkspaceStateKind,
  {
    badge: string
    shell: string
    title: string
    detail: string
  }
> = {
  loading: {
    badge: 'border-sky-200 bg-sky-50 text-sky-700',
    shell: 'border-sky-200 bg-sky-50/80',
    title: 'text-sky-900',
    detail: 'text-sky-800',
  },
  ready_to_author: {
    badge: 'border-emerald-200 bg-emerald-50 text-emerald-700',
    shell: 'border-emerald-200 bg-emerald-50/80',
    title: 'text-emerald-950',
    detail: 'text-emerald-900',
  },
  needs_publish_revision: {
    badge: 'border-amber-200 bg-amber-50 text-amber-700',
    shell: 'border-amber-200 bg-amber-50/85',
    title: 'text-amber-950',
    detail: 'text-amber-900',
  },
  needs_catalog_selection: {
    badge: 'border-slate-200 bg-slate-100 text-slate-700',
    shell: 'border-slate-200 bg-white/95',
    title: 'text-slate-950',
    detail: 'text-slate-700',
  },
  no_selection: {
    badge: 'border-slate-200 bg-slate-100 text-slate-700',
    shell: 'border-slate-200 bg-white/95',
    title: 'text-slate-950',
    detail: 'text-slate-700',
  },
  backend_unavailable: {
    badge: 'border-rose-200 bg-rose-50 text-rose-700',
    shell: 'border-rose-200 bg-rose-50/90',
    title: 'text-rose-950',
    detail: 'text-rose-900',
  },
  validation_warning: {
    badge: 'border-amber-200 bg-amber-50 text-amber-700',
    shell: 'border-amber-200 bg-amber-50/85',
    title: 'text-amber-950',
    detail: 'text-amber-900',
  },
  real_error: {
    badge: 'border-rose-200 bg-rose-50 text-rose-700',
    shell: 'border-rose-200 bg-rose-50/90',
    title: 'text-rose-950',
    detail: 'text-rose-900',
  },
}

const WORKSPACE_STATE_LABEL_KEYS = {
  loading: 'aurion.ws_loading',
  ready_to_author: 'aurion.ws_ready',
  needs_publish_revision: 'aurion.ws_recovery',
  needs_catalog_selection: 'aurion.ws_catalog',
  no_selection: 'aurion.ws_selection',
  backend_unavailable: 'aurion.ws_unavailable',
  validation_warning: 'aurion.ws_review',
  real_error: 'aurion.ws_action_needed',
} as const

function surfacePadding(surface: WorkspaceStateSurface): string {
  if (surface === 'canvas') {
    return 'p-3 shadow-lg backdrop-blur'
  }
  if (surface === 'workflow') {
    return 'p-4'
  }
  return 'p-3'
}

export function isBackendUnavailableMessage(message: string | null | undefined): boolean {
  const normalized = String(message || '').toLowerCase()
  return (
    normalized.includes('upstream unavailable') ||
    normalized.includes('backend indisponivel') ||
    normalized.includes('backend unavailable') ||
    normalized.includes('servico indisponivel') ||
    normalized.includes('indisponivel no momento') ||
    normalized.includes('failed to fetch') ||
    normalized.includes('networkerror') ||
    normalized.includes('network error') ||
    normalized.includes('econnrefused') ||
    normalized.includes('proxy_mismatch')
  )
}

export function isProductSurfaceTechnicalErrorMessage(message: string | null | undefined): boolean {
  const normalized = String(message || '').toLowerCase()
  return (
    isBackendUnavailableMessage(normalized) ||
    normalized.includes('o item solicitado nao esta disponivel no momento') ||
    normalized.includes('nao foi possivel concluir a operacao agora') ||
    normalized.includes('proxy disabled') ||
    normalized.includes('module proxy disabled') ||
    normalized.includes('service unavailable') ||
    normalized.includes('status of 503') ||
    normalized.includes('status of 404')
  )
}

export function classifyWorkspaceError(title: string, message: string): WorkspaceStateDescriptor {
  if (isBackendUnavailableMessage(message)) {
    return {
      kind: 'backend_unavailable',
      title: t('aurion.ws_unavailable_title_template', undefined, { title }),
      detail: message,
      emphasis: t('aurion.ws_unavailable_emphasis'),
    }
  }

  return {
    kind: 'real_error',
    title: t('aurion.ws_attention_title_template', undefined, { title }),
    detail: message,
    emphasis: t('aurion.ws_attention_emphasis'),
  }
}

export interface WorkspaceStatePanelProps {
  state: WorkspaceStateDescriptor
  surface?: WorkspaceStateSurface
}

export const WorkspaceStatePanel: React.FC<WorkspaceStatePanelProps> = ({
  state,
  surface = 'workflow',
}) => {
  useI18nTick() // re-render ao trocar idioma/país
  const styles = WORKSPACE_STATE_STYLES[state.kind]
  const compact = surface === 'canvas'

  return (
    <div className={`rounded-xl border ${styles.shell} ${surfacePadding(surface)}`}>
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className={compact ? 'space-y-1' : 'space-y-2'}>
          <span className={`inline-flex rounded-full border px-2 py-1 text-[10px] font-semibold uppercase tracking-[0.16em] ${styles.badge}`}>
            {t(WORKSPACE_STATE_LABEL_KEYS[state.kind])}
          </span>
          <div className={`text-sm font-semibold ${styles.title}`}>{translateServerLabel(state.title)}</div>
          {!compact ? <div className={`text-sm ${styles.detail}`}>{translateServerLabel(state.detail)}</div> : null}
          {state.emphasis && !compact ? <div className={`text-xs ${styles.detail}`}>{translateServerLabel(state.emphasis)}</div> : null}
        </div>
        {state.actions?.length && !compact ? (
          <div className="flex flex-wrap gap-2">
            {state.actions.map((action) => (
              <Button
                key={translateServerLabel(action.label)}
                type="button"
                size="sm"
                variant={action.variant ?? 'outline'}
                disabled={action.disabled}
                data-testid={action.testId}
                onClick={action.onClick}
              >
                {translateServerLabel(action.label)}
              </Button>
            ))}
          </div>
        ) : null}
      </div>
    </div>
  )
}
