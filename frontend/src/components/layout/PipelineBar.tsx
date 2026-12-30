import React from 'react'
import { AlertCircle, ArrowRight, CheckCircle2, LoaderCircle, MousePointerClick } from 'lucide-react'
import { cn } from '@/utils/cn'
import { t, useI18nTick } from '@/i18n/LanguageSelector'

export type PipelineStageStatus = 'idle' | 'running' | 'success' | 'error'

export interface PipelineStage {
  id: string
  label: string
  icon: string
  status: PipelineStageStatus
  upstream: string[]
  downstream: string[]
  impact: string
  onClick?: () => void
}

interface PipelineBarProps {
  stages: PipelineStage[]
  activeStageId?: string | null
  className?: string
}

function statusClasses(status: PipelineStageStatus): string {
  if (status === 'running') {
    return 'border-sky-300 bg-sky-50 text-sky-800 shadow-[0_10px_28px_rgba(14,165,233,0.16)]'
  }
  if (status === 'success') {
    return 'border-emerald-200 bg-emerald-50 text-emerald-800'
  }
  if (status === 'error') {
    return 'border-rose-200 bg-rose-50 text-rose-800'
  }
  return 'border-slate-200 bg-white text-slate-600'
}

function statusLabel(status: PipelineStageStatus): string {
  if (status === 'running') return t('aurion.pipeline_status_running')
  if (status === 'success') return t('aurion.pipeline_status_success')
  if (status === 'error') return t('aurion.pipeline_status_error')
  return t('aurion.pipeline_status_idle')
}

function statusIcon(status: PipelineStageStatus) {
  if (status === 'running') {
    return <LoaderCircle className="h-3.5 w-3.5 animate-spin" />
  }
  if (status === 'success') {
    return <CheckCircle2 className="h-3.5 w-3.5" />
  }
  if (status === 'error') {
    return <AlertCircle className="h-3.5 w-3.5" />
  }
  return <div className="h-2.5 w-2.5 rounded-full bg-current/60" />
}

export const PipelineBar: React.FC<PipelineBarProps> = ({
  stages,
  activeStageId,
  className,
}) => {
  useI18nTick() // re-render ao trocar idioma/país
  const [hoveredStageId, setHoveredStageId] = React.useState<string | null>(null)
  const activeStage = stages.find((stage) => stage.id === (hoveredStageId || activeStageId)) || stages[0]

  if (!stages.length) {
    return null
  }

  return (
    <div className={cn('rounded-lg border border-slate-200 bg-white p-3 shadow-sm', className)}>
      <div className="flex flex-col gap-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <div className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-500">{t('aurion.pipeline_workflow')}</div>
            <div className="mt-1 text-sm font-semibold text-slate-900">{t('aurion.pipeline_workflow_desc')}</div>
          </div>
          <div className="rounded-full border border-slate-200 bg-slate-50 px-2.5 py-1 text-[11px] font-medium text-slate-600">
            {t('aurion.pipeline_stage_template', undefined, { label: activeStage?.label || t('aurion.pipeline_na') })}
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {stages.map((stage, index) => {
            const interactive = Boolean(stage.onClick)
            const selected = activeStage?.id === stage.id
            const stageClasses = statusClasses(stage.status)

            return (
              <React.Fragment key={stage.id}>
                {interactive ? (
                  <button
                    type="button"
                    data-testid={`pipeline-stage-${stage.id}`}
                    className={cn(
                      'group inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-medium transition duration-150 hover:scale-[1.02] hover:shadow-sm active:scale-[0.99]',
                      stageClasses,
                      selected ? 'ring-2 ring-slate-900/10' : ''
                    )}
                    onClick={stage.onClick}
                    onMouseEnter={() => setHoveredStageId(stage.id)}
                    onMouseLeave={() => setHoveredStageId(null)}
                  >
                    <img src={stage.icon} alt="" className="h-4 w-4 rounded-full bg-white/70 p-0.5 object-contain" />
                    {statusIcon(stage.status)}
                    <span>{stage.label}</span>
                    <span className="rounded-full border border-current/10 bg-white/60 px-2 py-0.5 text-[10px] uppercase tracking-[0.14em]">
                      {statusLabel(stage.status)}
                    </span>
                  </button>
                ) : (
                  <div
                    data-testid={`pipeline-stage-${stage.id}`}
                    className={cn(
                      'inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-medium',
                      stageClasses,
                      selected ? 'ring-2 ring-slate-900/10' : ''
                    )}
                    onMouseEnter={() => setHoveredStageId(stage.id)}
                    onMouseLeave={() => setHoveredStageId(null)}
                  >
                    <img src={stage.icon} alt="" className="h-4 w-4 rounded-full bg-white/70 p-0.5 object-contain" />
                    {statusIcon(stage.status)}
                    <span>{stage.label}</span>
                    <span className="rounded-full border border-current/10 bg-white/60 px-2 py-0.5 text-[10px] uppercase tracking-[0.14em]">
                      {statusLabel(stage.status)}
                    </span>
                  </div>
                )}
                {index < stages.length - 1 ? <ArrowRight className="h-3.5 w-3.5 text-slate-300" /> : null}
              </React.Fragment>
            )
          })}
        </div>

        {activeStage ? (
          <div className="grid gap-3 rounded-xl border border-slate-200 bg-slate-50/90 p-3 lg:grid-cols-[1.1fr_1fr_1.2fr_auto]">
            <div>
              <div className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-500">{t('aurion.pipeline_upstream')}</div>
              <div className="mt-1 text-sm text-slate-700">{activeStage.upstream.join(' -> ') || t('aurion.pipeline_direct_entry')}</div>
            </div>
            <div>
              <div className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-500">{t('aurion.pipeline_downstream')}</div>
              <div className="mt-1 text-sm text-slate-700">{activeStage.downstream.join(' -> ') || t('aurion.pipeline_current_closeout')}</div>
            </div>
            <div>
              <div className="text-[11px] font-semibold uppercase tracking-[0.16em] text-slate-500">{t('aurion.pipeline_impact')}</div>
              <div className="mt-1 text-sm text-slate-700">{activeStage.impact}</div>
            </div>
            <div className="flex items-start lg:justify-end">
              <div className="inline-flex items-center gap-2 rounded-full border border-slate-200 bg-white px-3 py-1.5 text-[11px] font-medium text-slate-600">
                <MousePointerClick className="h-3.5 w-3.5" />
                {t('aurion.pipeline_click_opens_context')}
              </div>
            </div>
          </div>
        ) : null}
      </div>
    </div>
  )
}
