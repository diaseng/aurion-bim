import React from 'react'
import { Crosshair, Layers3, PanelRightClose, PanelRightOpen } from 'lucide-react'
import { useAppStore } from '@/state/appStore'
import { useRuntimeFeedbackStore } from '@/state/runtimeFeedbackStore'
import { LeftToolbar } from '@/components/LeftToolbar'
import {
  getModulePresentation,
  LAYOUT_PRESETS,
  resolveModulePresentationId,
  type LayoutPresetId,
  type RibbonSection,
} from '@/app/modulePresentation'
import { prefersPixelLockedShell } from '@/app/workspaceExperience'
import { applyWorkspaceRibbonAction, normalizeActionTestId } from '@/app/workspaceCommands'
import { switchWorkspaceModule } from '@/app/workspaceModuleSwitch'
import type { ModuleType } from '@/types'
import { useWorkspaceShellStore } from '@/state/workspaceShellStore'
import { PipelineBar, type PipelineStage, type PipelineStageStatus } from './PipelineBar'

interface MainPanelProps {
  children: React.ReactNode
  layoutPreset: LayoutPresetId
  showSidebar: boolean
  showProperties: boolean
  immersive: boolean
  compactRibbon: boolean
  canvasDominant: boolean
  focusMode: boolean
  onToggleSidebar: () => void
  onToggleProperties: () => void
}

const PIPELINE_STAGES: Array<{
  id: string
  moduleId: ModuleType
  label: string
  aliases: string[]
  upstream: string[]
  downstream: string[]
  impact: string
}> = [
  {
    id: 'entry',
    moduleId: 'hub',
    label: 'Entry',
    aliases: ['hub', 'product hub', 'product-hub', 'novo projeto', 'abrir projeto', 'template', 'ifc import'],
    upstream: ['new project', 'template', 'ifc import', 'existing project'],
    downstream: ['Vesta'],
    impact: 'Entrada canonica do projeto antes do authoring, template ou federacao.',
  },
  {
    id: 'vesta',
    moduleId: 'vesta',
    label: 'Vesta',
    aliases: ['vesta', 'wall', 'scene loaded', 'project loaded'],
    upstream: ['Entry'],
    downstream: ['Vulcano', 'Jupiter', 'Netuno'],
    impact: 'Authoring arquitetonico real: paredes, aberturas, slabs, roofs, stairs e rooms.',
  },
  {
    id: 'vulcano',
    moduleId: 'vulcano',
    label: 'Vulcano',
    aliases: ['vulcano', 'structural', 'column', 'beam', 'foundation'],
    upstream: ['Vesta'],
    downstream: ['Jupiter'],
    impact: 'Estrutural sobre o modelo base com pilares, vigas e fundacoes compartilhando o modelo central.',
  },
  {
    id: 'jupiter',
    moduleId: 'jupiter',
    label: 'Jupiter',
    aliases: ['jupiter', 'electrical', 'panel', 'circuit', 'conduit'],
    upstream: ['Vulcano'],
    downstream: ['Netuno'],
    impact: 'Eletrica e SPDA com circuitos, condutos e quadros vinculados ao projeto.',
  },
  {
    id: 'netuno',
    moduleId: 'netuno',
    label: 'Netuno',
    aliases: ['netuno', 'hydraulic', 'pipe', 'reservoir', 'pump'],
    upstream: ['Jupiter'],
    downstream: ['Saturno'],
    impact: 'MEP hidraulico com tubos, reservatorios e conexoes antes do custo e documentacao.',
  },
  {
    id: 'saturno',
    moduleId: 'saturno',
    label: 'Saturno',
    aliases: ['saturno', 'budget', 'cost', 'orcamento'],
    upstream: ['Netuno'],
    downstream: ['Documentation'],
    impact: 'Quantitativos, custo e fechamento tecnico-comercial baseados no modelo compartilhado.',
  },
  {
    id: 'documentation',
    moduleId: 'core',
    label: 'Documentation',
    aliases: ['documentation', 'sheet', 'prancha', 'elevation', 'section', 'pdf'],
    upstream: ['Saturno'],
    downstream: ['Federation'],
    impact: 'Pranchas, cortes, fachadas e pacote tecnico antes do handoff interoperavel.',
  },
  {
    id: 'federation',
    moduleId: 'mercurio',
    label: 'Federation',
    aliases: ['mercurio', 'federation', 'clash', 'viewer federado', 'ifc export'],
    upstream: ['Documentation'],
    downstream: ['IFC / RVT workflow'],
    impact: 'Federacao, import/export IFC e handoff interoperavel para workflows Revit.',
  },
]

function resolvePipelineStageId(moduleId: string): string {
  const normalized = resolveModulePresentationId(moduleId as ModuleType)
  const documentationIds = new Set([
    'core',
    'editor',
    'catalog',
    'atlas',
    'chronos',
    'hermes',
    'gaia',
    'hephaestus',
    'ai',
    'minerva',
    'athena',
    'plugins',
    'marketplace',
    'admin',
  ])

  if (normalized === 'hub' || normalized === 'onboarding') return 'entry'
  if (normalized === 'vesta') return 'vesta'
  if (normalized === 'vulcano' || normalized === 'structural') return 'vulcano'
  if (normalized === 'jupiter' || normalized === 'electrical' || normalized === 'apolo' || normalized === 'apollo') return 'jupiter'
  if (normalized === 'netuno' || normalized === 'hydraulic') return 'netuno'
  if (normalized === 'mercurio' || normalized === 'catalog') return 'federation'
  if (documentationIds.has(normalized)) return 'documentation'
  if (normalized === 'saturno') return 'saturno'
  if (['lares', 'naiade', 'stadium', 'flora', 'topos', 'urban'].includes(normalized)) return 'vesta'
  return 'entry'
}

function matchesStageSignal(stage: (typeof PIPELINE_STAGES)[number], value: string): boolean {
  const normalizedValue = value.toLowerCase()
  return stage.aliases.some((alias) => normalizedValue.includes(alias))
}

function deriveStageStatus(
  stage: (typeof PIPELINE_STAGES)[number],
  stageIndex: number,
  activeStageIndex: number,
  hasProject: boolean,
  logs: Array<{ source: string; message: string; level: string }>
): PipelineStageStatus {
  const relatedLogs = logs.filter(
    (entry) =>
      matchesStageSignal(stage, entry.source || '') ||
      matchesStageSignal(stage, entry.message || '')
  )
  const hasError = relatedLogs.some((entry) => entry.level === 'error')
  const hasSuccess = relatedLogs.some((entry) => entry.level === 'success')

  if (hasError) {
    return 'error'
  }
  if (stageIndex === activeStageIndex) {
    return 'running'
  }
  if (stageIndex < activeStageIndex) {
    return hasProject || hasSuccess ? 'success' : 'idle'
  }
  if (hasSuccess) {
    return 'success'
  }
  return 'idle'
}

function actionClasses(active: boolean): string {
  return active
    ? 'border-transparent text-white shadow-sm'
    : 'border-slate-200 bg-white text-slate-700 hover:border-slate-300 hover:bg-slate-50'
}

function workflowStepLabel(section: RibbonSection, index: number): string {
  const orderedLabels: Record<string, string> = {
    create: 'Modelar',
    modify: 'Ajustar',
    analyze: 'Validar',
    annotate: 'Documentar',
    view: 'Revisar',
  }
  return `${index + 1}. ${orderedLabels[section.id] || section.label}`
}

export const MainPanel: React.FC<MainPanelProps> = ({
  children,
  layoutPreset,
  showSidebar,
  showProperties,
  immersive,
  compactRibbon,
  canvasDominant,
  focusMode,
  onToggleSidebar,
  onToggleProperties,
}) => {
  const {
    activeModule,
    currentProject,
    editMode,
    selectedElements,
    showGrid,
    snapToGrid,
    snapToVertices,
    viewMode,
    activeScaleLabel,
    activeWorkspaceViewKind,
    setEditMode,
    setActiveWorkspaceViewKind,
    setViewMode,
  } = useAppStore()
  const logs = useRuntimeFeedbackStore((state) => state.logs)
  const presentation = getModulePresentation(activeModule)
  const isHubSurface = presentation.moduleId === 'hub'
  const pixelLockedShell = prefersPixelLockedShell(presentation.moduleId)
  const showLeftToolbar = false
  const preset = LAYOUT_PRESETS.find((item) => item.id === layoutPreset) || LAYOUT_PRESETS[0]
  const {
    activeRibbonAction,
    activeRibbonSection,
    workflowMode,
    interactionState,
    hud,
    selectionSummary,
    setFocusMode,
    setRibbonState,
    setInteractionState,
    setHud,
    resetModuleContext,
  } = useWorkspaceShellStore()

  const activePipelineStageId = React.useMemo(() => resolvePipelineStageId(activeModule), [activeModule])
  const activePipelineStageIndex = React.useMemo(
    () => PIPELINE_STAGES.findIndex((stage) => stage.id === activePipelineStageId),
    [activePipelineStageId]
  )
  const ribbonSections = React.useMemo(() => presentation.ribbonSections, [presentation.ribbonSections])
  const primaryRibbonSections =
    presentation.moduleId === 'vesta'
      ? ribbonSections.filter((section) => ['architecture', 'structure', 'insert', 'annotate', 'view'].includes(section.id))
      : ribbonSections
  const activeSection =
    ribbonSections.find((section) => section.id === activeRibbonSection) ||
    ribbonSections[0]
  const compactCanvasChrome = pixelLockedShell && canvasDominant
  const quietInitialChrome =
    compactCanvasChrome &&
    (interactionState === 'idle' || interactionState === 'tool_selected') &&
    !selectedElements.length &&
    !selectionSummary?.title
  const showLeftToolbarRail = showLeftToolbar && (!canvasDominant || interactionState !== 'idle')

  const pipeline = React.useMemo<PipelineStage[]>(
    () =>
      PIPELINE_STAGES.map((stage, index) => {
        const stagePresentation = getModulePresentation(stage.moduleId)
        return {
          id: stage.id,
          label: stage.label,
          icon: stagePresentation.brandIconPath,
          status: deriveStageStatus(stage, index, activePipelineStageIndex, Boolean(currentProject?.id), logs),
          upstream: stage.upstream,
          downstream: stage.downstream,
          impact: stage.impact,
          onClick: () => {
            setHud({
              hint:
                stage.id === 'saturno' && selectionSummary?.title
                  ? `Saturno aberto para leitura de custo do contexto ${selectionSummary.title}.`
                  : `${stage.label} aberto a partir do pipeline principal.`,
            })
            setInteractionState('idle')
            switchWorkspaceModule(stage.moduleId)
          },
        }
      }),
    [activePipelineStageIndex, currentProject?.id, logs, selectionSummary?.title, setHud, setInteractionState]
  )

  const applyRibbonAction = React.useCallback(
    (action: string, section: RibbonSection) => {
      applyWorkspaceRibbonAction(action, section, presentation, {
        setRibbonState,
        setViewMode,
        setActiveWorkspaceViewKind,
        setEditMode,
        setHud,
        setInteractionState,
      })
    },
    [presentation.publicName, presentation.publicSubtitle, setActiveWorkspaceViewKind, setEditMode, setHud, setInteractionState, setRibbonState, setViewMode]
  )

  React.useEffect(() => {
    const defaultSection = ribbonSections[0] || presentation.ribbonSections[0]
    const defaultAction = showLeftToolbar ? 'Selecionar' : defaultSection?.actions[0] || 'Selecionar'
    resetModuleContext({
      action: defaultAction,
      section: defaultSection?.id ?? 'create',
      tool: showLeftToolbar ? 'Selecionar' : defaultAction,
      mode: `${presentation.publicName} pronto`,
      hint: presentation.description,
    })
  }, [presentation.description, presentation.moduleId, presentation.publicName, presentation.ribbonSections, resetModuleContext, ribbonSections, showLeftToolbar])

  return (
    <main className="flex min-w-0 flex-1 flex-col bg-[linear-gradient(180deg,#f4f6f8_0%,#eef2f6_100%)]">
      {pixelLockedShell ? (
        <div
          className={`border-b border-slate-800/80 bg-[linear-gradient(180deg,rgba(16,27,56,0.88)_0%,rgba(19,37,75,0.88)_100%)] px-3 shadow-[inset_0_-1px_0_rgba(255,255,255,0.04)] ${
            compactCanvasChrome ? 'py-px' : 'py-2'
          }`}
        >
          <div className={`flex flex-col xl:flex-row xl:items-center xl:justify-between ${compactCanvasChrome ? 'gap-0.5' : 'gap-2'}`}>
            <div className="flex min-w-0 flex-wrap items-center gap-1.5">
              {compactCanvasChrome ? (
                <div className="flex min-w-0 items-center gap-1.5">
                  <img
                    src={presentation.brandIconPath}
                    alt=""
                    className="h-4 w-4 rounded-md border border-white/10 bg-white/10 p-0.5 object-contain"
                  />
                  <div className="min-w-0">
                    <div className="truncate text-[8px] font-semibold uppercase tracking-[0.16em] text-slate-300">
                      {presentation.publicName}
                    </div>
                    {!quietInitialChrome ? (
                      <div className="hidden truncate text-[9px] text-slate-100 sm:block">
                        {activeSection?.label || workflowMode}
                      </div>
                    ) : null}
                  </div>
                </div>
              ) : (
                primaryRibbonSections.map((section) => {
                  const sectionActive = activeRibbonSection === section.id
                  return (
                    <button
                      key={section.id}
                      type="button"
                      className={`rounded-full border px-3 py-1.5 text-[10px] font-semibold uppercase tracking-[0.16em] transition ${
                        sectionActive
                          ? 'text-white shadow-[0_14px_34px_rgba(15,23,42,0.28)]'
                          : 'border-white/10 bg-white/6 text-slate-200 hover:border-white/20 hover:bg-white/12'
                      }`}
                      style={
                        sectionActive
                          ? {
                              backgroundColor: presentation.accentHex,
                              borderColor: presentation.accentHex,
                            }
                          : undefined
                      }
                      onClick={() =>
                        setRibbonState({
                          activeRibbonSection: section.id,
                          activeRibbonAction: showLeftToolbar ? activeRibbonAction : section.actions[0] || activeRibbonAction,
                        })
                      }
                      data-testid={`ribbon-section-${section.id}`}
                    >
                      {section.label}
                    </button>
                  )
                })
              )}
            </div>

            <div className={`flex flex-wrap items-center ${quietInitialChrome ? 'gap-1' : 'gap-2'}`}>
              {!quietInitialChrome ? (
                <span className="rounded-full border border-white/10 bg-white/8 px-2 py-0.5 text-[10px] text-slate-200">
                  <span className="font-semibold text-white">{workflowMode}</span>
                </span>
              ) : null}
              {quietInitialChrome ? (
                <span className="text-[9px] font-medium text-slate-300">
                  {activeScaleLabel}
                </span>
              ) : (
                <span className="rounded-full border border-white/10 bg-white/8 px-2 py-0.5 text-[10px] text-slate-200">
                  escala <span className="font-semibold text-white">{activeScaleLabel}</span>
                </span>
              )}
              {!quietInitialChrome ? (
                <span className="rounded-full border border-white/10 bg-white/8 px-2 py-0.5 text-[10px] text-slate-200">
                  snap {hud.snap || (snapToGrid || snapToVertices ? 'safe' : 'manual')}
                </span>
              ) : null}
              {!compactCanvasChrome ? (
                <>
              <button
                type="button"
                className={`rounded-full border px-2.5 py-1.5 text-xs font-medium transition ${
                  showSidebar
                    ? 'border-slate-100 bg-slate-100 text-slate-950'
                    : 'border-white/10 bg-white/8 text-slate-100 hover:border-white/20 hover:bg-white/12'
                }`}
                onClick={onToggleSidebar}
                data-testid="workspace-toggle-browser"
              >
                <Layers3 className="mr-2 inline h-3.5 w-3.5" />
                Catálogo
              </button>
              <button
                type="button"
                className={`rounded-full border px-2.5 py-1.5 text-xs font-medium transition ${
                  showProperties
                    ? 'border-slate-100 bg-slate-100 text-slate-950'
                    : 'border-white/10 bg-white/8 text-slate-100 hover:border-white/20 hover:bg-white/12'
                }`}
                onClick={onToggleProperties}
                data-testid="workspace-toggle-inspector"
              >
                {showProperties ? (
                  <PanelRightClose className="mr-2 inline h-3.5 w-3.5" />
                ) : (
                  <PanelRightOpen className="mr-2 inline h-3.5 w-3.5" />
                )}
                Info
              </button>
              <button
                type="button"
                className={`rounded-full border px-2.5 py-1.5 text-xs font-medium transition ${
                  focusMode
                    ? 'border-slate-100 bg-slate-100 text-slate-950'
                    : 'border-white/10 bg-white/8 text-slate-100 hover:border-white/20 hover:bg-white/12'
                }`}
                onClick={() => setFocusMode(!focusMode)}
                data-testid="workspace-focus-toggle"
              >
                <Crosshair className="mr-2 inline h-3.5 w-3.5" />
                {focusMode ? 'Canvas' : 'Tela cheia'}
              </button>
                </>
              ) : null}
            </div>
          </div>

          {showLeftToolbar && !compactCanvasChrome ? (
            <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-slate-300">
              {activeSection?.actions.slice(0, 4).map((action) => (
                <span
                  key={action}
                  className="rounded-full border border-white/10 bg-white/6 px-2.5 py-1"
                >
                  {action}
                </span>
              ))}
            </div>
          ) : !focusMode && !compactCanvasChrome ? (
            <div className="mt-2 flex flex-wrap items-center gap-2">
              {activeSection?.actions.map((action) => {
                const active = activeRibbonAction === action
                return (
                  <button
                    key={action}
                    type="button"
                    className={`rounded-full border px-2.5 py-1 text-xs font-medium transition ${
                      active
                        ? 'text-white shadow-[0_14px_34px_rgba(15,23,42,0.28)]'
                        : 'border-white/10 bg-white/6 text-slate-200 hover:border-white/20 hover:bg-white/12'
                    }`}
                    style={
                      active
                        ? {
                            backgroundColor: presentation.accentHex,
                            borderColor: presentation.accentHex,
                          }
                        : undefined
                    }
                    onClick={() => applyRibbonAction(action, activeSection)}
                    data-testid={`ribbon-action-${normalizeActionTestId(action)}`}
                  >
                    {action}
                  </button>
                )
              })}
            </div>
          ) : compactCanvasChrome ? null : null}
        </div>
      ) : (
        <div className={`border-b border-slate-200/80 bg-white/92 px-3 shadow-sm backdrop-blur transition-all ${compactRibbon ? 'py-1.5' : 'py-2'}`}>
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-center gap-3">
                <div className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 shadow-sm">
                  <img
                    src={presentation.brandIconPath}
                    alt=""
                    className="h-8 w-8 rounded-lg border border-slate-200 bg-slate-50 p-1 object-contain"
                  />
                  <div className="min-w-0">
                    <div className="text-[10px] font-semibold uppercase tracking-[0.24em] text-slate-400">
                      {focusMode ? 'Canvas Mode' : 'Workspace'}
                    </div>
                    <div className="truncate text-sm font-semibold text-slate-950">
                      {presentation.publicName} | {presentation.publicSubtitle}
                    </div>
                    <div className="hidden truncate text-xs text-slate-500 xl:block">
                      {isHubSurface ? 'entrada comercial' : canvasDominant ? 'canvas dominante em safe mode' : preset.description}
                    </div>
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <span className="rounded-full border border-slate-200 bg-slate-50 px-2.5 py-1 text-[11px] text-slate-600">
                    projeto: {currentProject?.id || 'local'}
                  </span>
                  <span className="rounded-full border border-slate-200 bg-slate-50 px-2.5 py-1 text-[11px] text-slate-600">
                    revisao: {currentProject?.revisionId || 'draft'}
                  </span>
                  <span className="rounded-full border border-sky-200 bg-sky-50 px-2.5 py-1 text-[11px] text-sky-700">
                    ferramenta: {activeRibbonAction}
                  </span>
                  <span className="rounded-full border border-cyan-200 bg-cyan-50 px-2.5 py-1 text-[11px] text-cyan-700">
                    vista: {activeWorkspaceViewKind}
                  </span>
                  {selectionSummary?.title ? (
                    <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-1 text-[11px] text-emerald-700">
                      selecao: {selectionSummary.title}
                    </span>
                  ) : null}
                </div>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                className={`rounded-full border px-2.5 py-1.5 text-xs font-medium transition ${
                  showSidebar
                    ? 'border-slate-900 bg-slate-900 text-white'
                    : 'border-slate-200 bg-white text-slate-700'
                }`}
                onClick={onToggleSidebar}
                data-testid="workspace-toggle-browser"
              >
                <Layers3 className="mr-2 inline h-3.5 w-3.5" />
                Catálogo
              </button>
              <button
                type="button"
                className={`rounded-full border px-2.5 py-1.5 text-xs font-medium transition ${
                  showProperties
                    ? 'border-slate-900 bg-slate-900 text-white'
                    : 'border-slate-200 bg-white text-slate-700'
                }`}
                onClick={onToggleProperties}
                data-testid="workspace-toggle-inspector"
              >
                {showProperties ? (
                  <PanelRightClose className="mr-2 inline h-3.5 w-3.5" />
                ) : (
                  <PanelRightOpen className="mr-2 inline h-3.5 w-3.5" />
                )}
                Info
              </button>
              <button
                type="button"
                className={`rounded-full border px-2.5 py-1.5 text-xs font-medium transition ${
                  focusMode
                    ? 'border-slate-900 bg-slate-900 text-white'
                    : 'border-slate-200 bg-white text-slate-700'
                }`}
                onClick={() => setFocusMode(!focusMode)}
                data-testid="workspace-focus-toggle"
              >
                <Crosshair className="mr-2 inline h-3.5 w-3.5" />
                {focusMode ? 'Canvas' : 'Tela cheia'}
              </button>
            </div>
          </div>

          <div className="mt-3 rounded-2xl border border-slate-200 bg-white px-3 py-3 shadow-sm">
            {isHubSurface ? (
              <div className="flex flex-col gap-2 lg:flex-row lg:items-center lg:justify-between">
                <div>
                  <div className="text-[11px] font-semibold uppercase tracking-[0.22em] text-slate-500">
                    Launch surface
                  </div>
                  <div className="mt-1 text-sm font-semibold text-slate-900">
                    Entrada clara para criar projeto, importar ou abrir um workspace real
                  </div>
                  <div className="mt-1 text-xs text-slate-500">
                    O hub continua comercial; o shell authoring fica mais limpo assim que o usuario entra em trabalho real.
                  </div>
                </div>
                <div className="flex flex-wrap gap-2 text-xs">
                  <span className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1.5 text-slate-600">
                    onboarding
                  </span>
                  <span className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1.5 text-slate-600">
                    demo guiada
                  </span>
                  <span className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1.5 text-slate-600">
                    canvas-first na entrada Vesta
                  </span>
                </div>
              </div>
            ) : (
              <div className="flex flex-col gap-3">
                <div className="flex flex-col gap-2 xl:flex-row xl:items-center xl:justify-between">
                  <div className="flex min-w-0 flex-wrap items-center gap-2">
                    {primaryRibbonSections.map((section) => {
                      const sectionActive = activeRibbonSection === section.id
                      return (
                        <button
                          key={section.id}
                          type="button"
                          className={`rounded-full border px-3 py-1.5 text-[11px] font-semibold uppercase tracking-[0.18em] transition ${
                            sectionActive
                              ? 'text-white shadow-sm'
                              : 'border-slate-200 bg-slate-50 text-slate-600 hover:border-slate-300 hover:bg-white'
                          }`}
                          style={
                            sectionActive
                              ? {
                                  backgroundColor: presentation.accentHex,
                                  borderColor: presentation.accentHex,
                                }
                              : undefined
                          }
                          onClick={() =>
                            setRibbonState({
                              activeRibbonSection: section.id,
                              activeRibbonAction: showLeftToolbar ? activeRibbonAction : section.actions[0] || activeRibbonAction,
                            })
                          }
                          data-testid={`ribbon-section-${section.id}`}
                        >
                          {section.label}
                        </button>
                      )
                    })}
                  </div>

                  <div className="flex flex-wrap items-center gap-2 text-xs text-slate-600">
                    <span className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1.5">
                      modo: <span className="font-semibold text-slate-900">{workflowMode}</span>
                    </span>
                    <span className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1.5">
                      escala: <span className="font-semibold text-slate-900">{activeScaleLabel}</span>
                    </span>
                    <span className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1.5">
                      grid {showGrid ? 'on' : 'off'} | snap {hud.snap || (snapToGrid || snapToVertices ? 'safe' : 'manual')}
                    </span>
                  </div>
                </div>

                {showLeftToolbar ? (
                  <div className="rounded-xl border border-dashed border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-600">
                    Toolbar lateral ativa: a ferramenta principal do modulo, acoes secundarias e gestos globais agora controlam o fluxo principal do canvas.
                  </div>
                ) : !focusMode ? (
                  <div className="flex flex-wrap items-center gap-2">
                    {activeSection?.actions.map((action) => {
                      const active = activeRibbonAction === action
                      return (
                        <button
                          key={action}
                          type="button"
                          className={`rounded-xl border px-3 py-1.5 text-xs font-medium transition ${actionClasses(active)}`}
                          style={
                            active
                              ? {
                                  backgroundColor: presentation.accentHex,
                                  borderColor: presentation.accentHex,
                                }
                              : undefined
                          }
                          onClick={() => applyRibbonAction(action, activeSection)}
                          data-testid={`ribbon-action-${normalizeActionTestId(action)}`}
                        >
                          {action}
                        </button>
                      )
                    })}
                  </div>
                ) : (
                  <div className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-600">
                    Shell simplificado para priorizar o canvas. Ferramenta ativa: <span className="font-semibold text-slate-900">{activeRibbonAction}</span>.
                  </div>
                )}
              </div>
            )}
          </div>

          {!isHubSurface && !focusMode && !canvasDominant ? (
            <PipelineBar stages={pipeline} activeStageId={activePipelineStageId} className="mt-3" />
          ) : null}
        </div>
      )}

      <div className="relative min-h-0 flex-1 overflow-hidden">
        {showLeftToolbarRail ? (
          <div className="pointer-events-none absolute inset-y-0 left-0 z-30 hidden p-3 md:flex">
            <div className="pointer-events-auto">
              <LeftToolbar />
            </div>
          </div>
        ) : null}

        <div className={`h-full overflow-hidden ${showLeftToolbarRail ? 'md:pl-[84px]' : ''}`}>
          {children}
        </div>
      </div>
    </main>
  )
}
