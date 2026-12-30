import React from 'react'
import { t, translateServerLabel, useI18nTick } from '@/i18n/LanguageSelector'
import { Button } from '@/components/ui'

export interface AiAssistContextItem {
  label: string
  value: string
  tone?: 'neutral' | 'info' | 'ready' | 'attention'
}

export interface AiAssistFinding {
  title: string
  detail: string
  severity?: 'info' | 'low' | 'medium' | 'high'
  impact?: string
  actionLabel?: string
  onAction?: () => void
  actionDisabled?: boolean
}

export interface AiAssistAction {
  label: string
  onClick?: () => void
  disabled?: boolean
  variant?: 'default' | 'outline'
}

interface AiUserAssistPanelProps {
  eyebrow?: string
  title: string
  message: string
  suggestions: string[]
  statusLabel?: string
  contextItems?: AiAssistContextItem[]
  findings?: AiAssistFinding[]
  actions?: AiAssistAction[]
  emptyLabel?: string
}

function contextToneClasses(tone?: 'neutral' | 'info' | 'ready' | 'attention'): string {
  if (tone === 'ready') {
    return 'border-emerald-200 bg-emerald-50 text-emerald-900'
  }
  if (tone === 'attention') {
    return 'border-amber-200 bg-amber-50 text-amber-900'
  }
  if (tone === 'info') {
    return 'border-sky-200 bg-sky-50 text-sky-900'
  }
  return 'border-slate-200 bg-slate-50 text-slate-900'
}

function findingToneClasses(severity?: 'info' | 'low' | 'medium' | 'high'): string {
  if (severity === 'high') {
    return 'border-rose-200 bg-rose-50 text-rose-900'
  }
  if (severity === 'medium') {
    return 'border-amber-200 bg-amber-50 text-amber-900'
  }
  if (severity === 'low') {
    return 'border-sky-200 bg-sky-50 text-sky-900'
  }
  return 'border-slate-200 bg-slate-50 text-slate-900'
}

export const AiUserAssistPanel: React.FC<AiUserAssistPanelProps> = ({
  eyebrow,
  title,
  message,
  suggestions,
  statusLabel,
  contextItems = [],
  findings = [],
  actions = [],
  emptyLabel,
}) => {
  useI18nTick() // re-render ao trocar idioma/país
  const visibleContextItems = contextItems.filter(
    (item) => String(item.value || '').trim().length > 0
  )
  const visibleFindings = findings.filter(
    (item) =>
      String(item.title || '').trim().length > 0 &&
      String(item.detail || '').trim().length > 0
  )
  const visibleSuggestions = suggestions.filter((item) => String(item || '').trim().length > 0)
  const nextStep = visibleSuggestions[0] || visibleFindings[0]?.actionLabel || message

  return (
    <div className="rounded-2xl border border-slate-200 bg-[linear-gradient(180deg,rgba(255,255,255,0.98)_0%,rgba(248,250,252,0.98)_100%)] p-4 shadow-sm" data-testid="ai-user-assist-panel">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="text-[11px] font-semibold uppercase tracking-[0.18em] text-sky-700">
            {eyebrow ? translateServerLabel(eyebrow) : t('aurion.ai_eyebrow')}
          </div>
          <div className="mt-1 text-sm font-semibold text-slate-900">{translateServerLabel(title)}</div>
        </div>
        {statusLabel ? (
          <span className="rounded-full border border-sky-200 bg-sky-50 px-3 py-1 text-[11px] font-medium text-sky-700">
            {translateServerLabel(statusLabel)}
          </span>
        ) : null}
      </div>

      <div className="mt-3 rounded-xl border border-sky-100 bg-sky-50/70 px-3 py-3">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <div className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-500">
              {t('aurion.ai_next_step')}
            </div>
            <div className="mt-1 text-sm font-semibold text-slate-900">{translateServerLabel(nextStep)}</div>
          </div>
          {visibleSuggestions.length > 1 ? (
            <span className="rounded-full border border-sky-200 bg-white px-2 py-1 text-[11px] font-medium text-sky-700">
              {t('aurion.ai_suggestions_template', undefined, { count: visibleSuggestions.length - 1 })}
            </span>
          ) : null}
        </div>
        <p className="mt-2 text-sm text-slate-700">{translateServerLabel(message)}</p>
      </div>

      {visibleContextItems.length ? (
        <div className="mt-3 grid gap-2 sm:grid-cols-2 xl:grid-cols-3">
          {visibleContextItems.map((item) => (
            <div
              key={`${translateServerLabel(item.label)}-${translateServerLabel(item.value)}`}
              className={`rounded-lg border px-3 py-2 text-sm ${contextToneClasses(item.tone)}`}
            >
              <div className="text-[11px] font-medium uppercase tracking-[0.16em] opacity-70">
                {translateServerLabel(item.label)}
              </div>
              <div className="mt-1 font-semibold">{translateServerLabel(item.value)}</div>
            </div>
          ))}
        </div>
      ) : null}

      {visibleFindings.length ? (
        <div className="mt-3 grid gap-2">
          {visibleFindings.map((finding, index) => (
            <div
              key={`${translateServerLabel(finding.title)}-${index}`}
              className={`rounded-xl border px-3 py-3 text-sm ${findingToneClasses(finding.severity)}`}
            >
              <div className="font-semibold">{translateServerLabel(finding.title)}</div>
              <div className="mt-1">{translateServerLabel(finding.detail)}</div>
              {finding.impact ? (
                <div className="mt-2 rounded-md border border-white/70 bg-white/70 px-3 py-2 text-xs">
                  {t('aurion.ai_impact_template', undefined, { impact: translateServerLabel(finding.impact) })}
                </div>
              ) : null}
              {finding.actionLabel && finding.onAction ? (
                <div className="mt-3">
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    disabled={finding.actionDisabled}
                    onClick={finding.onAction}
                  >
                    {translateServerLabel(finding.actionLabel)}
                  </Button>
                </div>
              ) : null}
            </div>
          ))}
        </div>
      ) : (
        <div className="mt-3 rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm text-slate-600">
          {emptyLabel ? translateServerLabel(emptyLabel) : t('aurion.ai_empty')}
        </div>
      )}

      {visibleSuggestions.length ? (
        <div className="mt-3 flex flex-wrap gap-2">
          {visibleSuggestions.map((suggestion) => (
            <span
              key={translateServerLabel(suggestion)}
              className="rounded-full border border-sky-100 bg-sky-50 px-3 py-1.5 text-sm text-slate-700"
            >
              {translateServerLabel(suggestion)}
            </span>
          ))}
        </div>
      ) : null}

      {actions.length ? (
        <div className="mt-3 flex flex-wrap gap-2">
          {actions.map((action) => (
            <Button
              key={translateServerLabel(action.label)}
              type="button"
              size="sm"
              variant={action.variant ?? 'outline'}
              disabled={action.disabled}
              onClick={action.onClick}
            >
              {translateServerLabel(action.label)}
            </Button>
          ))}
        </div>
      ) : null}
    </div>
  )
}
