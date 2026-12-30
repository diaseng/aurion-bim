import React from 'react'
import { t, translateServerLabel, useI18nTick } from '@/i18n/LanguageSelector'
import { Button } from '@/components/ui'
import type { FederationSurface } from '@/types'

interface FederationVisibilityPanelProps {
  federation: FederationSurface | null
  disciplineFilter: string
  onDisciplineChange: (discipline: string) => void
}

const ISOLATION_PRESETS = [
  { label: 'Arquitetura', candidates: ['vesta', 'architecture'] },
  { label: 'Estrutura', candidates: ['structural', 'vulcano'] },
  { label: 'Elétrica', candidates: ['electrical', 'jupiter'] },
  { label: 'Hidráulica', candidates: ['hydraulic', 'netuno'] },
] as const

function resolveVisibleDiscipline(federation: FederationSurface | null, candidates: readonly string[]): string | null {
  if (!federation) {
    return null
  }
  const available = federation.disciplines.map((item) => String(item).toLowerCase())
  const match = candidates.find((candidate) => available.includes(candidate))
  return match ?? null
}

function resolveColorToken(input: string | null | undefined): string {
  const normalized = String(input || '').trim()
  if (normalized.startsWith('#')) {
    return normalized
  }
  if (normalized.includes('amber')) return '#d97706'
  if (normalized.includes('emerald')) return '#059669'
  if (normalized.includes('sky')) return '#0284c7'
  if (normalized.includes('violet')) return '#7c3aed'
  if (normalized.includes('rose')) return '#e11d48'
  return '#475569'
}

export const FederationVisibilityPanel: React.FC<FederationVisibilityPanelProps> = ({
  federation,
  disciplineFilter,
  onDisciplineChange,
}) => {
  useI18nTick() // re-render ao trocar idioma/país
  const complianceEntries = React.useMemo(
    () => Object.entries(federation?.compliance_by_module ?? {}).slice(0, 4),
    [federation]
  )

  return (
    <div className="space-y-3">
      <div className="rounded-lg border border-slate-200 bg-white p-3">
        <div className="flex flex-col gap-2 lg:flex-row lg:items-start lg:justify-between">
          <div>
            <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">{t('aurion.fed_title')}</div>
            <div className="mt-1 text-sm text-slate-700">
              {t('aurion.fed_desc')}
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button
              type="button"
              size="sm"
              variant={disciplineFilter === 'all' ? 'default' : 'outline'}
              onClick={() => onDisciplineChange('all')}
            >
              {t('aurion.fed_all_fem')}
            </Button>
            {ISOLATION_PRESETS.map((preset) => {
              const discipline = resolveVisibleDiscipline(federation, preset.candidates)
              return (
                <Button
                  key={translateServerLabel(preset.label)}
                  type="button"
                  size="sm"
                  variant={disciplineFilter === discipline && discipline ? 'default' : 'outline'}
                  disabled={!discipline}
                  onClick={() => discipline && onDisciplineChange(discipline)}
                >
                  {translateServerLabel(preset.label)}
                </Button>
              )
            })}
          </div>
        </div>
      </div>

      <div className="grid gap-3 xl:grid-cols-[minmax(0,1.35fr)_minmax(280px,0.95fr)]">
        <div className="space-y-3">
          <div className="rounded-lg border border-slate-200 bg-white p-3">
            <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">{t('aurion.fed_disciplines')}</div>
            <div className="mt-3 grid gap-2 md:grid-cols-2">
              {(federation?.discipline_states ?? []).map((state) => {
                const layer = (federation?.layers ?? []).find(
                  (item) => String(item.discipline).toLowerCase() === String(state.discipline).toLowerCase()
                )
                const active = disciplineFilter === 'all' || disciplineFilter === state.discipline
                return (
                  <button
                    key={`${state.discipline}:${state.revision_id}`}
                    type="button"
                    className={`rounded-lg border px-3 py-3 text-left transition ${
                      active ? 'border-slate-900 bg-slate-950 text-white' : 'border-slate-200 bg-slate-50 text-slate-800'
                    }`}
                    onClick={() => onDisciplineChange(state.discipline)}
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <div className="text-sm font-semibold capitalize">{state.discipline}</div>
                        <div className={`mt-1 text-xs ${active ? 'text-slate-300' : 'text-slate-500'}`}>
                          {t('aurion.fed_rev_template', undefined, { layer: state.layer_name || layer?.layer_name || t('aurion.fed_unnamed_layer'), revision: state.revision_id })}
                        </div>
                      </div>
                      <span
                        className="mt-0.5 h-3 w-3 rounded-full border border-white/20"
                        style={{ backgroundColor: resolveColorToken(layer?.color_token) }}
                      />
                    </div>
                    <div className={`mt-3 flex flex-wrap gap-2 text-xs ${active ? 'text-slate-200' : 'text-slate-600'}`}>
                      <span className={`rounded-full px-2 py-1 ${active ? 'bg-white/10' : 'bg-white'}`}>
                        {t('aurion.fed_elements_template', undefined, { count: state.element_count })}
                      </span>
                      <span className={`rounded-full px-2 py-1 ${active ? 'bg-white/10' : 'bg-white'}`}>
                        {t('aurion.fed_compliance_template', undefined, { status: state.compliance_status || 'pending' })}
                      </span>
                      <span className={`rounded-full px-2 py-1 ${active ? 'bg-white/10' : 'bg-white'}`}>
                        {t('aurion.fed_shared_coords_template', undefined, { status: state.shared_coordinates_ready ? 'ready' : 'pending' })}
                      </span>
                    </div>
                  </button>
                )
              })}
              {!federation?.discipline_states?.length ? (
                <div className="rounded-lg border border-dashed border-slate-300 bg-slate-50 px-3 py-4 text-sm text-slate-500">
                  {t('aurion.fed_empty')}
                </div>
              ) : null}
            </div>
          </div>

          {Array.isArray(federation?.linked_models) && federation.linked_models.length ? (
            <div className="rounded-lg border border-slate-200 bg-white p-3">
              <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">{t('aurion.fed_linked_models')}</div>
              <div className="mt-3 grid gap-2 md:grid-cols-2">
                {federation.linked_models.slice(0, 4).map((model) => (
                  <div key={model.import_id} className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-3 text-sm text-slate-700">
                    <div className="font-semibold text-slate-900">{model.model_name || model.filename || model.import_id}</div>
                    <div className="mt-1 text-xs text-slate-500">
                      {model.discipline_hint || model.dominant_discipline || 'mixed'} | {model.coordinate_system || 'shared_project_base'}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ) : null}
        </div>

        <div className="space-y-3">
          <div className="rounded-lg border border-slate-200 bg-white p-3">
            <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">{t('aurion.fed_clash')}</div>
            <div className="mt-3 grid grid-cols-3 gap-2">
              <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-3 text-center">
                <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.fed_total')}</div>
                <div className="mt-1 text-lg font-semibold text-slate-900">
                  {Number(federation?.clash_detection?.total_clashes ?? 0)}
                </div>
              </div>
              <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-3 text-center">
                <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.fed_open')}</div>
                <div className="mt-1 text-lg font-semibold text-rose-700">
                  {Number(federation?.clash_detection?.open_clashes ?? 0)}
                </div>
              </div>
              <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-3 text-center">
                <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.fed_resolved')}</div>
                <div className="mt-1 text-lg font-semibold text-emerald-700">
                  {Number(federation?.clash_detection?.resolved_clashes ?? 0)}
                </div>
              </div>
            </div>
            {federation?.clash_detection?.warnings?.length ? (
              <div className="mt-3 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-sm text-amber-900">
                {String(federation.clash_detection.warnings[0])}
              </div>
            ) : null}
          </div>

          <div className="rounded-lg border border-slate-200 bg-white p-3">
            <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">{t('aurion.fed_compliance_module')}</div>
            <div className="mt-3 space-y-2">
              {complianceEntries.map(([moduleId, payload]) => (
                <div key={moduleId} className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-3 text-sm text-slate-700">
                  <div className="flex items-center justify-between gap-3">
                    <span className="font-semibold capitalize text-slate-900">{moduleId}</span>
                    <span className="rounded-full border border-slate-200 bg-white px-2 py-1 text-xs font-medium text-slate-600">
                      {payload.compliance_status || 'pending'}
                    </span>
                  </div>
                  <div className="mt-2 text-xs text-slate-500">
                    {t('aurion.fed_rules_template', undefined, { abnt: payload.abnt_rules_applied?.length ?? 0, iso: payload.iso_rules_applied?.length ?? 0 })}
                  </div>
                </div>
              ))}
              {!complianceEntries.length ? (
                <div className="rounded-lg border border-dashed border-slate-300 bg-slate-50 px-3 py-4 text-sm text-slate-500">
                  {t('aurion.fed_compliance_empty_plain')}
                </div>
              ) : null}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
