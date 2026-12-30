import React from 'react'
import { FileText, Terminal, Workflow } from 'lucide-react'
import { useAppStore } from '@/state/appStore'
import { useRuntimeFeedbackStore } from '@/state/runtimeFeedbackStore'
import {
  getModulePresentation,
  LAYOUT_PRESETS,
  resolveModulePresentationId,
  type LayoutPresetId,
} from '@/app/modulePresentation'
import type { ModuleType } from '@/types'
import { useWorkspaceShellStore } from '@/state/workspaceShellStore'
import { t, useI18nTick } from '@/i18n/LanguageSelector'

type ConsoleTab = 'workspace' | 'pipeline' | 'logs'

interface ConsolePanelProps {
  layoutPreset: LayoutPresetId
  immersive: boolean
}

function buildPipeline(moduleId: string) {
  const normalized = resolveModulePresentationId(moduleId as ModuleType)
  const technicalIds = new Set(['vulcano', 'jupiter', 'netuno', 'lares', 'apolo', 'naiade', 'stadium'])
  const executionIds = ['atlas', 'chronos', 'hermes', 'gaia', 'hephaestus'] as const

  const activeStep =
    normalized === 'hub'
      ? 'hub'
      : normalized === 'vesta'
        ? 'vesta'
        : technicalIds.has(normalized)
          ? 'technical'
          : executionIds.includes(normalized as (typeof executionIds)[number])
            ? normalized
            : normalized === 'saturno' || normalized === 'mercurio' || normalized === 'catalog'
              ? 'closeout'
              : 'hub'

  const stages = [
    { id: 'hub', moduleId: 'hub', label: 'Hub', detail: t('aurion.console_stage_hub_detail') },
    { id: 'vesta', moduleId: 'vesta', label: 'Vesta', detail: t('aurion.console_stage_vesta_detail') },
    { id: 'technical', moduleId: 'jupiter', label: t('aurion.console_stage_technical_label'), detail: 'Jupiter | Netuno | Vulcano | Lares | Apolo' },
    { id: 'atlas', moduleId: 'atlas', label: 'Atlas', detail: t('aurion.console_stage_atlas_detail') },
    { id: 'chronos', moduleId: 'chronos', label: 'Chronos', detail: t('aurion.console_stage_chronos_detail') },
    { id: 'hermes', moduleId: 'hermes', label: 'Hermes', detail: t('aurion.console_stage_hermes_detail') },
    { id: 'gaia', moduleId: 'gaia', label: 'Gaia', detail: t('aurion.console_stage_gaia_detail') },
    { id: 'hephaestus', moduleId: 'hephaestus', label: 'Hephaestus', detail: t('aurion.console_stage_hephaestus_detail') },
    { id: 'closeout', moduleId: 'saturno', label: 'Saturno', detail: t('aurion.console_stage_closeout_detail') },
  ] as const

  const activeIndex = stages.findIndex((stage) => stage.id === activeStep)

  return stages.map((stage, index) => {
    const presentation = getModulePresentation(stage.moduleId)
    return {
      id: stage.id,
      label: stage.label,
      detail: stage.detail,
      icon: presentation.brandIconPath,
      status: index === activeIndex ? 'active' : index < activeIndex ? 'ready' : 'next',
    }
  })
}

export const ConsolePanel: React.FC<ConsolePanelProps> = ({ layoutPreset, immersive }) => {
  const activeModule = useAppStore((state) => state.activeModule)
  const selectedElements = useAppStore((state) => state.selectedElements)
  const logs = useRuntimeFeedbackStore((state) => state.logs)
  const presentation = getModulePresentation(activeModule)
  const preset = LAYOUT_PRESETS.find((item) => item.id === layoutPreset) || LAYOUT_PRESETS[0]
  const hud = useWorkspaceShellStore((state) => state.hud)
  const selectionSummary = useWorkspaceShellStore((state) => state.selectionSummary)
  const workflowMode = useWorkspaceShellStore((state) => state.workflowMode)
  const [activeTab, setActiveTab] = React.useState<ConsoleTab>('workspace')
  const i18nTick = useI18nTick() // re-render/rebuild ao trocar idioma/país
  const pipeline = React.useMemo(() => buildPipeline(activeModule), [activeModule, i18nTick])

  return (
    <div className={`border-t border-slate-200 bg-white transition-all ${immersive ? 'shadow-[0_-8px_24px_rgba(15,23,42,0.08)]' : ''}`}>
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 px-4 py-3">
        <div>
          <div className="text-sm font-semibold text-slate-900">
            {t('aurion.console_status_dock_template', undefined, { name: presentation.publicName })}
          </div>
          <div className="text-xs text-slate-500">
            {t('aurion.console_layout_template', undefined, { preset: preset.label, implementation: presentation.implementationName })}
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <DockTab
            label={t('aurion.workspace')}
            active={activeTab === 'workspace'}
            onClick={() => setActiveTab('workspace')}
            icon={<FileText className="h-4 w-4" />}
          />
          <DockTab
            label={t('aurion.console_pipeline')}
            active={activeTab === 'pipeline'}
            onClick={() => setActiveTab('pipeline')}
            icon={<Workflow className="h-4 w-4" />}
          />
          <DockTab
            label={t('aurion.console_logs')}
            active={activeTab === 'logs'}
            onClick={() => setActiveTab('logs')}
            icon={<Terminal className="h-4 w-4" />}
          />
        </div>
      </div>

      <div className="grid gap-4 px-4 py-4 lg:grid-cols-[minmax(0,1.3fr)_320px]">
        <div className="min-h-[120px] rounded-2xl border border-slate-200 bg-slate-50 p-4">
          {activeTab === 'workspace' ? (
            <WorkspaceTab
              hud={hud}
              selectionSummary={selectionSummary}
              selectedCount={selectedElements.length}
            />
          ) : null}
          {activeTab === 'pipeline' ? <PipelineTab pipeline={pipeline} /> : null}
          {activeTab === 'logs' ? <LogsTab logs={logs} /> : null}
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-4 text-sm text-slate-600">
          <div className="mb-2 text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-500">
            {t('aurion.console_session_summary')}
          </div>
          <div className="space-y-2">
            <div>
              {t('aurion.console_product_label')} <span className="font-semibold text-slate-900">{presentation.publicName}</span>
            </div>
            <div>
              {t('aurion.console_workflow_label')} <span className="font-semibold text-slate-900">{workflowMode}</span>
            </div>
            <div>
              {t('aurion.console_selected_elements_label')} <span className="font-semibold text-slate-900">{selectedElements.length}</span>
            </div>
            <div>
              {t('aurion.console_preset_label')} <span className="font-semibold text-slate-900">{preset.label}</span>
            </div>
            <div>
              {t('aurion.console_focus_label')} <span className="font-semibold text-slate-900">{presentation.publicSubtitle}</span>
            </div>
            <div>
              {t('aurion.tool')}: <span className="font-semibold text-slate-900">{hud.toolLabel}</span>
            </div>
            <div>
              {t('aurion.console_snap')}: <span className="font-semibold text-slate-900">{hud.snap || t('aurion.console_contextual')}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

function DockTab(props: {
  label: string
  active: boolean
  onClick: () => void
  icon: React.ReactNode
}) {
  return (
    <button
      type="button"
      onClick={props.onClick}
      className={`inline-flex items-center gap-2 rounded-xl border px-3 py-2 text-sm font-medium ${
        props.active
          ? 'border-slate-900 bg-slate-900 text-white'
          : 'border-slate-200 bg-white text-slate-700'
      }`}
    >
      {props.icon}
      {props.label}
    </button>
  )
}

const WorkspaceTab: React.FC<{
  hud: {
    toolLabel: string
    modeLabel: string
    measurement: string | null
    constraint: string | null
    snap?: string | null
    hint: string | null
  }
  selectionSummary: {
    title: string
    subtitle?: string
    fields: Array<{ label: string; value: string }>
  } | null
  selectedCount: number
}> = ({ hud, selectionSummary, selectedCount }) => {
  useI18nTick()
  return (
    <div className="space-y-3">
      <h3 className="text-sm font-semibold text-slate-900">{t('aurion.console_workspace_status')}</h3>
      <div className="grid gap-2 md:grid-cols-3">
        <MetricCard label={t('aurion.tool')} value={hud.toolLabel} />
        <MetricCard label={t('verilastro.mode')} value={hud.modeLabel} />
        <MetricCard label={t('aurion.selection')} value={selectionSummary?.title || t('aurion.console_selected_items_template', undefined, { count: selectedCount })} />
      </div>
      <div className="grid gap-2 md:grid-cols-2">
        <MetricCard label={t('aurion.console_measure')} value={hud.measurement || t('aurion.console_no_active_dimension')} />
        <MetricCard label={t('aurion.console_constraint')} value={hud.constraint || t('aurion.console_free')} />
      </div>
      <div className="grid gap-2 md:grid-cols-2">
        <MetricCard label={t('aurion.console_snap')} value={hud.snap || t('aurion.console_contextual')} />
        <MetricCard label={t('aurion.console_hint')} value={hud.hint || t('aurion.console_no_context_hint')} />
      </div>
      {selectionSummary?.fields?.length ? (
        <div className="grid gap-2 md:grid-cols-3">
          {selectionSummary.fields.slice(0, 6).map((field) => (
            <MetricCard key={`${field.label}-${field.value}`} label={field.label} value={field.value} />
          ))}
        </div>
      ) : null}
    </div>
  )
}

const PipelineTab: React.FC<{
  pipeline: Array<{ id: string; label: string; detail: string; icon: string; status: string }>
}> = ({ pipeline }) => {
  useI18nTick()
  return (
    <div className="space-y-3">
      <h3 className="text-sm font-semibold text-slate-900">{t('aurion.console_handoff_pipeline')}</h3>
      <div className="grid gap-2">
        {pipeline.map((stage) => (
          <div
            key={stage.id}
            className={`flex items-center gap-3 rounded-xl border px-3 py-3 text-sm ${
              stage.status === 'active'
                ? 'border-slate-900 bg-slate-900 text-white'
                : stage.status === 'ready'
                  ? 'border-emerald-200 bg-emerald-50 text-emerald-900'
                  : 'border-slate-200 bg-white text-slate-700'
            }`}
          >
            <img src={stage.icon} alt="" className="h-5 w-5 object-contain" />
            <div>
              <div className="font-semibold">{stage.label}</div>
              <div className={stage.status === 'active' ? 'text-slate-300' : 'text-slate-500'}>
                {stage.detail}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

const LogsTab: React.FC<{
  logs: Array<{
    id: string
    source: string
    message: string
    level: string
    createdAt: string
  }>
}> = ({ logs }) => {
  useI18nTick()
  if (!logs.length) {
    return (
      <div className="space-y-1 font-mono text-xs">
        <div className="text-emerald-700">{t('aurion.console_shell_ribbon_loaded_log')}</div>
        <div className="text-sky-700">{t('aurion.console_waiting_workspace_events_log')}</div>
      </div>
    )
  }
  return (
    <div className="space-y-1 font-mono text-xs">
      {logs.slice(0, 8).map((entry) => (
        <div
          key={entry.id}
          className={
            entry.level === 'error'
              ? 'text-rose-700'
              : entry.level === 'warning'
                ? 'text-amber-700'
                : entry.level === 'success'
                  ? 'text-emerald-700'
                  : 'text-sky-700'
          }
        >
          [{entry.level.toUpperCase()}] {entry.source} | {entry.message}
        </div>
      ))}
    </div>
  )
}

function MetricCard(props: { label: string; value: string }) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white px-3 py-3">
      <div className="text-xs text-slate-500">{props.label}</div>
      <div className="mt-1 text-sm font-semibold text-slate-900">{props.value}</div>
    </div>
  )
}
