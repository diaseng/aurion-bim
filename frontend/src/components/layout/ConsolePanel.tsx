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
    { id: 'hub', moduleId: 'hub', label: 'Hub', detail: 'entrada comercial' },
    { id: 'vesta', moduleId: 'vesta', label: 'Vesta', detail: 'authoring base' },
    { id: 'technical', moduleId: 'jupiter', label: 'Técnicas', detail: 'Jupiter | Netuno | Vulcano | Lares | Apolo' },
    { id: 'atlas', moduleId: 'atlas', label: 'Atlas', detail: 'job dispatch' },
    { id: 'chronos', moduleId: 'chronos', label: 'Chronos', detail: 'schedule' },
    { id: 'hermes', moduleId: 'hermes', label: 'Hermes', detail: 'sync e eventos' },
    { id: 'gaia', moduleId: 'gaia', label: 'Gaia', detail: 'contexto geográfico' },
    { id: 'hephaestus', moduleId: 'hephaestus', label: 'Hephaestus', detail: 'processamento pesado' },
    { id: 'closeout', moduleId: 'saturno', label: 'Saturno', detail: 'custos e package' },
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
  const pipeline = React.useMemo(() => buildPipeline(activeModule), [activeModule])

  return (
    <div className={`border-t border-slate-200 bg-white transition-all ${immersive ? 'shadow-[0_-8px_24px_rgba(15,23,42,0.08)]' : ''}`}>
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 px-4 py-3">
        <div>
          <div className="text-sm font-semibold text-slate-900">
            Status dock | {presentation.publicName}
          </div>
          <div className="text-xs text-slate-500">
            layout {preset.label} | implementation {presentation.implementationName}
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <DockTab
            label="Workspace"
            active={activeTab === 'workspace'}
            onClick={() => setActiveTab('workspace')}
            icon={<FileText className="h-4 w-4" />}
          />
          <DockTab
            label="Pipeline"
            active={activeTab === 'pipeline'}
            onClick={() => setActiveTab('pipeline')}
            icon={<Workflow className="h-4 w-4" />}
          />
          <DockTab
            label="Logs"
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
            Session summary
          </div>
          <div className="space-y-2">
            <div>
              Produto: <span className="font-semibold text-slate-900">{presentation.publicName}</span>
            </div>
            <div>
              Workflow: <span className="font-semibold text-slate-900">{workflowMode}</span>
            </div>
            <div>
              Elementos selecionados: <span className="font-semibold text-slate-900">{selectedElements.length}</span>
            </div>
            <div>
              Preset: <span className="font-semibold text-slate-900">{preset.label}</span>
            </div>
            <div>
              Foco: <span className="font-semibold text-slate-900">{presentation.publicSubtitle}</span>
            </div>
            <div>
              Ferramenta: <span className="font-semibold text-slate-900">{hud.toolLabel}</span>
            </div>
            <div>
              Snap: <span className="font-semibold text-slate-900">{hud.snap || 'contextual'}</span>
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
  return (
    <div className="space-y-3">
      <h3 className="text-sm font-semibold text-slate-900">Workspace status</h3>
      <div className="grid gap-2 md:grid-cols-3">
        <MetricCard label="Ferramenta" value={hud.toolLabel} />
        <MetricCard label="Modo" value={hud.modeLabel} />
        <MetricCard label="Seleção" value={selectionSummary?.title || `${selectedCount} item(ns)`} />
      </div>
      <div className="grid gap-2 md:grid-cols-2">
        <MetricCard label="Medida" value={hud.measurement || 'sem cota ativa'} />
        <MetricCard label="Constraint" value={hud.constraint || 'livre'} />
      </div>
      <div className="grid gap-2 md:grid-cols-2">
        <MetricCard label="Snap" value={hud.snap || 'contextual'} />
        <MetricCard label="Hint" value={hud.hint || 'Sem dica contextual'} />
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
  return (
    <div className="space-y-3">
      <h3 className="text-sm font-semibold text-slate-900">Handoff pipeline</h3>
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
  if (!logs.length) {
    return (
      <div className="space-y-1 font-mono text-xs">
        <div className="text-emerald-700">[OK] shell ribbon carregada</div>
        <div className="text-sky-700">[INFO] aguardando eventos do workspace</div>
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
