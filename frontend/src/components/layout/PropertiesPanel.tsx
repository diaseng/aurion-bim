import React from 'react'
import { Sparkles } from 'lucide-react'
import { useAppStore } from '@/state/appStore'
import { Button, Input } from '@/components/ui'
import {
  getModulePresentation,
  LAYOUT_PRESETS,
  type LayoutPresetId,
} from '@/app/modulePresentation'
import { resolveWorkspaceActionIntent } from '@/app/workspaceTooling'
import { applyWorkspaceRibbonAction, normalizeActionTestId } from '@/app/workspaceCommands'
import { useWorkspaceShellStore } from '@/state/workspaceShellStore'
import { t, translateServerLabel, useI18nTick } from '@/i18n/LanguageSelector'

interface PropertiesPanelProps {
  layoutPreset: LayoutPresetId
  immersive: boolean
}

const VIEW_CHOICES = [
  { kind: 'floor_plan', labelKey: 'aurion.floor_plan' },
  { kind: '3d', labelKey: null },
  { kind: 'section', labelKey: 'aurion.section' },
  { kind: 'elevation', labelKey: 'aurion.elevation' },
] as const

const SCALE_PRESETS = [
  { label: '1:25', ratio: 25 },
  { label: '1:50', ratio: 50 },
  { label: '1:75', ratio: 75 },
  { label: '1:100', ratio: 100 },
  { label: '1:200', ratio: 200 },
] as const

function fieldToneClasses(tone?: 'neutral' | 'info' | 'ready' | 'attention'): string {
  if (tone === 'ready') return 'border-emerald-200 bg-emerald-50 text-emerald-900'
  if (tone === 'attention') return 'border-amber-200 bg-amber-50 text-amber-900'
  if (tone === 'info') return 'border-sky-200 bg-sky-50 text-sky-900'
  return 'border-slate-200 bg-slate-50 text-slate-900'
}

function InspectorGroup(props: {
  label: string
  description: string
  children: React.ReactNode
}) {
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-4">
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-500">
            {props.label}
          </div>
          <div className="mt-1 text-xs text-slate-500">{props.description}</div>
        </div>
      </div>
      <div className="mt-3">{props.children}</div>
    </section>
  )
}

function InspectorField(props: {
  label: string
  value: string
  tone?: 'neutral' | 'info' | 'ready' | 'attention'
}) {
  return (
    <div className={`rounded-xl border px-3 py-3 ${fieldToneClasses(props.tone)}`}>
      <div className="text-[11px] uppercase tracking-[0.18em] opacity-70">{props.label}</div>
      <div className="mt-1 text-sm font-semibold">{props.value}</div>
    </div>
  )
}

function displayViewLabel(kind: string): string {
  const choice = VIEW_CHOICES.find((item) => item.kind === kind)
  return choice ? (choice.labelKey ? t(choice.labelKey) : '3D') : kind
}

function recordValue(value: unknown): Record<string, unknown> | null {
  return value && typeof value === 'object' && !Array.isArray(value) ? (value as Record<string, unknown>) : null
}

function stringList(value: unknown): string[] {
  if (!Array.isArray(value)) {
    return []
  }
  return value.map((entry) => String(entry ?? '').trim()).filter(Boolean)
}

function firstTextValue(...values: unknown[]): string {
  for (const value of values) {
    if (typeof value === 'string' && value.trim()) {
      return value.trim()
    }
    if (typeof value === 'number' && Number.isFinite(value)) {
      return String(value)
    }
  }
  return ''
}

function toolRequiresConfiguration(action: string, interactionState: string): boolean {
  if (interactionState === 'tool_selected' || interactionState === 'drawing') {
    return true
  }
  const intent = resolveWorkspaceActionIntent(action)
  return intent === 'draw' || intent === 'measure' || intent === 'edit'
}

const QUICK_ACTION_SECTION_PRIORITY = ['architecture', 'create', 'modify', 'insert', 'view']

function resolveQuickActions(presentation: ReturnType<typeof getModulePresentation>) {
  const sections = [...presentation.ribbonSections].sort((left, right) => {
    const leftIndex = QUICK_ACTION_SECTION_PRIORITY.indexOf(left.id)
    const rightIndex = QUICK_ACTION_SECTION_PRIORITY.indexOf(right.id)
    const normalizedLeft = leftIndex === -1 ? Number.MAX_SAFE_INTEGER : leftIndex
    const normalizedRight = rightIndex === -1 ? Number.MAX_SAFE_INTEGER : rightIndex
    return normalizedLeft - normalizedRight
  })
  const seen = new Set<string>()
  return sections
    .flatMap((section) =>
      section.actions.slice(0, 2).map((action) => ({
        action,
        section,
      }))
    )
    .filter(({ action, section }) => {
      const key = `${section.id}:${action}`
      if (seen.has(key)) return false
      seen.add(key)
      return true
    })
    .slice(0, 8)
}

export const PropertiesPanel: React.FC<PropertiesPanelProps> = ({ layoutPreset, immersive }) => {
  useI18nTick() // re-render ao trocar idioma/país
  const {
    selectedElements,
    activeModule,
    currentProject,
    viewMode,
    editMode,
    showGrid,
    snapToGrid,
    snapToVertices,
    workspaceViews,
    activeWorkspaceViewId,
    activeWorkspaceViewKind,
    activeScaleLabel,
    activeScaleRatio,
    catalogAuthoringSelection,
    setViewMode,
    setEditMode,
    setActiveWorkspaceViewKind,
    setWorkspaceScale,
  } = useAppStore()
  const presentation = getModulePresentation(activeModule)
  const preset = LAYOUT_PRESETS.find((item) => item.id === layoutPreset) || LAYOUT_PRESETS[0]
  const quickActions = resolveQuickActions(presentation)
  const shellSelection = useWorkspaceShellStore((state) => state.selectionSummary)
  const hud = useWorkspaceShellStore((state) => state.hud)
  const workflowMode = useWorkspaceShellStore((state) => state.workflowMode)
  const interactionState = useWorkspaceShellStore((state) => state.interactionState)
  const activeRibbonAction = useWorkspaceShellStore((state) => state.activeRibbonAction)
  const activeRibbonSection = useWorkspaceShellStore((state) => state.activeRibbonSection)
  const setRibbonState = useWorkspaceShellStore((state) => state.setRibbonState)
  const setHud = useWorkspaceShellStore((state) => state.setHud)
  const setInteractionState = useWorkspaceShellStore((state) => state.setInteractionState)
  const hasSelectionContext = Boolean(shellSelection)
  const showToolConfiguration = toolRequiresConfiguration(activeRibbonAction, interactionState)
  const showElementSections = hasSelectionContext
  const activeWorkspaceView =
    workspaceViews.find((item) => item.id === activeWorkspaceViewId) ||
    workspaceViews.find((item) => item.kind === activeWorkspaceViewKind) ||
    workspaceViews[0]
  const selectionFieldValue = (label: string, fallback = 'n/a') =>
    shellSelection?.fields.find((field) => field.label === label)?.value || fallback

  const selectionFieldTone = (label: string) =>
    shellSelection?.fields.find((field) => field.label === label)?.tone
  const catalogSnapshot = recordValue(catalogAuthoringSelection?.catalogSnapshot)
  const snapshotCost = recordValue(catalogSnapshot?.cost_composition)
  const snapshotMaintenance = recordValue(catalogSnapshot?.maintenance_data)
  const snapshotMaterial = recordValue(catalogSnapshot?.material_profile)
  const snapshotAbntRules = stringList(catalogSnapshot?.abnt_norms_applicable)
  const abntLabel =
    selectionFieldValue('ABNT', '') ||
    snapshotAbntRules.slice(0, 2).join(' | ') ||
    'n/a'
  const costHookLabel =
    selectionFieldValue('Custo', '') ||
    firstTextValue(snapshotCost?.code, snapshotCost?.composition_code, catalogAuthoringSelection?.sinapiCode) ||
    'n/a'
  const maintenanceLabel =
    selectionFieldValue('Manutencao', '') ||
    firstTextValue(snapshotMaintenance?.plan, snapshotMaintenance?.interval, snapshotMaintenance?.strategy) ||
    'n/a'
  const [customScaleValue, setCustomScaleValue] = React.useState(() =>
    activeScaleRatio > 0 ? String(activeScaleRatio) : '150'
  )

  React.useEffect(() => {
    setCustomScaleValue(String(activeScaleRatio))
  }, [activeScaleRatio])

  const geometryFields = [
    {
      label: t('aurion.type'),
      value: selectionFieldValue('Tipo', t('aurion.props_free_element')),
      tone: 'neutral' as const,
    },
    {
      label: t('aurion.view'),
      value: displayViewLabel(activeWorkspaceViewKind),
      tone: 'info' as const,
    },
    {
      label: t('aurion.scale'),
      value: activeScaleLabel,
      tone: 'info' as const,
    },
    {
      label: t('aurion.tool'),
      value: hud.toolLabel,
      tone: 'info' as const,
    },
    {
      label: t('aurion.console_measure'),
      value: hud.measurement || t('aurion.console_no_active_dimension'),
      tone: hud.measurement ? ('ready' as const) : ('neutral' as const),
    },
    {
      label: t('aurion.props_revision'),
      value: currentProject?.revisionId || t('aurion.badge_draft'),
      tone: currentProject?.revisionId ? ('ready' as const) : ('attention' as const),
    },
  ]

  const materialFields = [
    {
      label: t('aurion.material'),
      value: selectionFieldValue('Material', firstTextValue(snapshotMaterial?.label, snapshotMaterial?.material_id, catalogAuthoringSelection?.materialLabel) || 'n/a'),
      tone: 'neutral' as const,
    },
    {
      label: t('aurion.preset'),
      value: preset.label,
      tone: 'neutral' as const,
    },
    {
      label: t('aurion.family'),
      value: selectionFieldValue('Familia', catalogAuthoringSelection?.familyLabel || 'n/a'),
      tone: selectionFieldValue('Familia', '') !== 'n/a' ? ('ready' as const) : ('neutral' as const),
    },
    {
      label: t('aurion.type'),
      value: catalogAuthoringSelection?.typeLabel || selectionFieldValue('Tipo', 'n/a'),
      tone: catalogAuthoringSelection?.typeLabel ? ('info' as const) : ('neutral' as const),
    },
    {
      label: t('aurion.category'),
      value: catalogAuthoringSelection?.categoryLabel || 'n/a',
      tone: catalogAuthoringSelection?.categoryLabel ? ('info' as const) : ('neutral' as const),
    },
    {
      label: t('aurion.origin'),
      value: catalogAuthoringSelection?.sourceLabel || t('aurion.workspace_lower'),
      tone: 'neutral' as const,
    },
  ]

  const standardsFields = [
    {
      label: t('aurion.ifc'),
      value: selectionFieldValue('IFC', catalogAuthoringSelection?.ifcClass || 'n/a'),
      tone: selectionFieldValue('IFC', catalogAuthoringSelection?.ifcClass || '') !== 'n/a' ? ('info' as const) : ('neutral' as const),
    },
    {
      label: t('aurion.sinapi'),
      value: selectionFieldValue('SINAPI', catalogAuthoringSelection?.sinapiCode || 'n/a'),
      tone: selectionFieldValue('SINAPI', catalogAuthoringSelection?.sinapiCode || '') !== 'n/a' ? ('ready' as const) : ('neutral' as const),
    },
    {
      label: t('aurion.lod'),
      value: selectionFieldValue('LOD', catalogAuthoringSelection?.lodLabel || 'n/a'),
      tone: selectionFieldValue('LOD', catalogAuthoringSelection?.lodLabel || '') !== 'n/a' ? ('info' as const) : ('neutral' as const),
    },
    {
      label: t('aurion.abnt'),
      value: abntLabel,
      tone: abntLabel !== 'n/a' ? ('info' as const) : ('neutral' as const),
    },
    {
      label: t('aurion.cost'),
      value: costHookLabel,
      tone: costHookLabel !== 'n/a' ? ('ready' as const) : ('neutral' as const),
    },
    {
      label: t('aurion.maintenance'),
      value: maintenanceLabel,
      tone: maintenanceLabel !== 'n/a' ? ('info' as const) : ('neutral' as const),
    },
  ]

  const constraintFields = [
    {
      label: t('aurion.console_constraint'),
      value: selectionFieldValue('Constraint', hud.constraint || t('aurion.console_free')),
      tone: selectionFieldTone('Constraint') || 'neutral',
    },
    {
      label: t('aurion.props_compliance'),
      value: selectionFieldValue('Compliance', t('aurion.props_guarded')),
      tone: selectionFieldTone('Compliance') || 'attention',
    },
    {
      label: t('aurion.console_snap'),
      value: hud.snap || t('aurion.console_contextual'),
      tone: 'info' as const,
    },
    {
      label: t('aurion.shell'),
      value: immersive ? interactionState : t('aurion.props_full'),
      tone: immersive ? ('info' as const) : ('neutral' as const),
    },
  ]

  const publicationFields = [
    {
      label: t('aurion.discipline'),
      value: selectionFieldValue('Disciplina', workflowMode),
      tone: 'info' as const,
    },
    {
      label: t('app.project'),
      value: currentProject?.name || t('aurion.props_no_active_project'),
      tone: currentProject?.id ? ('ready' as const) : ('neutral' as const),
    },
    {
      label: t('aurion.props_revision'),
      value: currentProject?.revisionId || t('aurion.badge_draft'),
      tone: currentProject?.revisionId ? ('ready' as const) : ('attention' as const),
    },
    {
      label: t('aurion.publish'),
      value: t('aurion.badge_manual'),
      tone: 'attention' as const,
    },
    {
      label: t('aurion.federation'),
      value: activeModule === 'mercurio' ? t('aurion.props_mercurio_active') : t('aurion.props_via_mercurio'),
      tone: activeModule === 'mercurio' ? ('ready' as const) : ('info' as const),
    },
    {
      label: t('aurion.sidebar_selection'),
      value: shellSelection?.title || t('aurion.console_selected_items_template', undefined, { count: selectedElements.length }),
      tone: hasSelectionContext ? ('ready' as const) : ('neutral' as const),
    },
  ]

  const handleCustomScaleApply = () => {
    const numeric = Number(customScaleValue)
    if (!Number.isFinite(numeric) || numeric <= 0) {
      return
    }
    setWorkspaceScale(`1:${numeric}`, numeric)
  }

  const handleQuickAction = React.useCallback(
    (action: string, section: (typeof quickActions)[number]['section']) => {
      applyWorkspaceRibbonAction(action, section, presentation, {
        setRibbonState,
        setViewMode,
        setActiveWorkspaceViewKind,
        setEditMode,
        setHud,
        setInteractionState,
      })
    },
    [presentation, setActiveWorkspaceViewKind, setEditMode, setHud, setInteractionState, setRibbonState, setViewMode]
  )

  return (
    <aside
      className={`flex w-[320px] flex-col border-l border-slate-200 bg-[linear-gradient(180deg,#ffffff_0%,#f8fafc_100%)] xl:w-[332px] ${
        immersive ? 'shadow-[-10px_0_30px_rgba(15,23,42,0.08)]' : ''
      }`}
      data-testid="workspace-inspector"
    >
      <div className="border-b border-slate-200 px-4 py-4">
        <div className="flex items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <img
              src={presentation.brandIconPath}
              alt=""
              className="h-10 w-10 rounded-xl border border-slate-200 bg-slate-50 p-1 object-contain"
            />
            <div>
              <h2 className="text-sm font-semibold text-slate-950">{t('aurion.props_title')}</h2>
              <p className="text-xs text-slate-500">
                {hasSelectionContext
                  ? shellSelection?.subtitle || t('aurion.props_synced_edit')
                  : showToolConfiguration
                    ? t('aurion.props_tool_ready_template', undefined, { action: translateServerLabel(activeRibbonAction) })
                    : t('aurion.props_panel_hint')}
              </p>
            </div>
          </div>
          <span className="rounded-full border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] text-slate-600">
            {presentation.publicName}
          </span>
        </div>
      </div>

      <div className="flex-1 space-y-4 overflow-y-auto p-4">
        {(hasSelectionContext || showToolConfiguration) ? (
          <InspectorGroup
            label={hasSelectionContext ? t('aurion.props_selection') : t('aurion.props_tool_state')}
            description={hasSelectionContext ? t('aurion.props_selection_desc') : t('aurion.props_tool_armed_desc')}
          >
            <div className="grid gap-3">
              <InspectorField
                label={hasSelectionContext ? t('aurion.element') : t('aurion.tool')}
                value={hasSelectionContext ? shellSelection?.title || t('aurion.props_no_element_selected') : activeRibbonAction}
                tone={hasSelectionContext ? 'ready' : 'info'}
              />
              <div className="rounded-xl border border-dashed border-slate-200 bg-slate-50 px-3 py-3 text-xs text-slate-600">
                {hud.hint || t('aurion.props_select_hint')}
              </div>
            </div>
          </InspectorGroup>
        ) : null}

        {(catalogAuthoringSelection || showToolConfiguration) ? (
          <InspectorGroup
            label={t('aurion.props_type_selector')}
            description={t('aurion.props_type_selector_desc')}
          >
            {catalogAuthoringSelection ? (
              <div className="space-y-3">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="rounded-full border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] text-slate-600">
                    {t('aurion.props_item_template', undefined, { label: catalogAuthoringSelection.itemLabel })}
                  </span>
                  <span
                    className={`rounded-full border px-2 py-1 text-[11px] ${
                      catalogAuthoringSelection.readyToDraw
                        ? 'border-emerald-200 bg-emerald-50 text-emerald-700'
                        : 'border-amber-200 bg-amber-50 text-amber-700'
                    }`}
                  >
                    {catalogAuthoringSelection.readyToDraw ? t('aurion.props_ready_to_draw') : t('aurion.props_selection_only')}
                  </span>
                </div>
                <div className="grid gap-3 sm:grid-cols-2">
                  <InspectorField label={t('aurion.family')} value={catalogAuthoringSelection.familyLabel} tone="ready" />
                  <InspectorField label={t('aurion.type')} value={catalogAuthoringSelection.typeLabel} tone="info" />
                  <InspectorField label={t('aurion.category')} value={catalogAuthoringSelection.categoryLabel || t('aurion.pipeline_na')} />
                  <InspectorField label={t('aurion.origin')} value={catalogAuthoringSelection.sourceLabel || t('aurion.badge_catalog')} />
                </div>
                <div className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-3 text-xs text-slate-600">
                  {catalogAuthoringSelection.placementHint || t('aurion.props_choose_type_hint')}
                </div>
              </div>
            ) : (
              <div className="rounded-xl border border-dashed border-slate-200 bg-slate-50 px-3 py-3 text-xs text-slate-600">
                {t('aurion.props_tool_params_hint')}
              </div>
            )}
          </InspectorGroup>
        ) : null}

        <InspectorGroup
          label={t('aurion.props_view_properties')}
          description={t('aurion.props_view_desc')}
        >
          <div className="grid gap-3">
            <div className="grid gap-2 sm:grid-cols-2">
              {VIEW_CHOICES.map((choice) => (
                <Button
                  key={choice.kind}
                  type="button"
                  size="sm"
                  variant={activeWorkspaceViewKind === choice.kind ? 'default' : 'outline'}
                  data-testid={`inspector-view-${choice.kind}`}
                  onClick={() => setActiveWorkspaceViewKind(choice.kind)}
                >
                  {choice.labelKey ? t(choice.labelKey) : '3D'}
                </Button>
              ))}
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-3 text-xs text-slate-600">
              {t('aurion.props_active_view')} <span className="font-semibold text-slate-900">{activeWorkspaceView?.name || displayViewLabel(activeWorkspaceViewKind)}</span>
              {' | '}{t('aurion.props_source')} {activeWorkspaceView?.source || t('aurion.props_default')}
              {' | '}{t('aurion.scale_lower')} {activeScaleLabel}
            </div>
            <div className="flex flex-wrap gap-2">
              {SCALE_PRESETS.map((presetScale) => (
                <Button
                  key={presetScale.label}
                  type="button"
                  size="sm"
                  variant={activeScaleLabel === presetScale.label ? 'default' : 'outline'}
                  data-testid={`inspector-scale-${presetScale.label.replace(':', '_')}`}
                  onClick={() => setWorkspaceScale(presetScale.label, presetScale.ratio)}
                >
                  {presetScale.label}
                </Button>
              ))}
            </div>
            <div className="flex items-center gap-2">
              <Input
                value={customScaleValue}
                onChange={(event) => setCustomScaleValue(event.target.value)}
                placeholder="125"
                data-testid="inspector-custom-scale-input"
              />
              <Button
                type="button"
                size="sm"
                variant="outline"
                data-testid="inspector-custom-scale-apply"
                onClick={handleCustomScaleApply}
              >
                {t('aurion.props_custom')}
              </Button>
            </div>
          </div>
        </InspectorGroup>

        {showElementSections ? (
          <>
            <InspectorGroup
              label={t('aurion.geometry')}
              description={t('aurion.props_geometry_desc')}
            >
              <div className="grid gap-3 sm:grid-cols-2">
                {geometryFields.map((field) => (
                  <InspectorField key={field.label} label={field.label} value={field.value} tone={field.tone} />
                ))}
              </div>
            </InspectorGroup>

            <InspectorGroup
              label={t('aurion.props_bim_metadata')}
              description={t('aurion.props_bim_metadata_desc')}
            >
              <div className="grid gap-3 sm:grid-cols-2">
                {materialFields.map((field) => (
                  <InspectorField key={field.label} label={field.label} value={field.value} tone={field.tone} />
                ))}
              </div>
            </InspectorGroup>

            <InspectorGroup
              label={t('aurion.props_standards_cost')}
              description={t('aurion.props_standards_cost_desc')}
            >
              <div className="grid gap-3 sm:grid-cols-2">
                {standardsFields.map((field) => (
                  <InspectorField key={field.label} label={field.label} value={field.value} tone={field.tone} />
                ))}
              </div>
            </InspectorGroup>

            <InspectorGroup
              label={t('aurion.props_constraints')}
              description={t('aurion.props_constraints_desc')}
            >
              <div className="grid gap-3 sm:grid-cols-2">
                {constraintFields.map((field) => (
                  <InspectorField key={field.label} label={field.label} value={field.value} tone={field.tone} />
                ))}
              </div>
            </InspectorGroup>

            <InspectorGroup
              label={t('aurion.sidebar_publish_federation')}
              description={t('aurion.props_publish_desc')}
            >
              <div className="grid gap-3 sm:grid-cols-2">
                {publicationFields.map((field) => (
                  <InspectorField key={field.label} label={field.label} value={field.value} tone={field.tone} />
                ))}
              </div>
              <div className="mt-3 rounded-xl border border-slate-200 bg-slate-50 px-3 py-3 text-xs text-slate-600">
                {t('aurion.props_federation_note')}
              </div>
            </InspectorGroup>
          </>
        ) : null}

        <InspectorGroup
          label={t('aurion.workspace')}
          description={t('aurion.props_workspace_desc')}
        >
          <div className="flex flex-wrap gap-2">
            <Button
              type="button"
              size="sm"
              variant={viewMode === '2d' ? 'default' : 'outline'}
              onClick={() => setViewMode('2d')}
            >
              2D
            </Button>
            <Button
              type="button"
              size="sm"
              variant={viewMode === '3d' ? 'default' : 'outline'}
              onClick={() => setViewMode('3d')}
            >
              3D
            </Button>
            <Button
              type="button"
              size="sm"
              variant={editMode === 'select' ? 'default' : 'outline'}
              onClick={() => setEditMode('select')}
            >
              {t('aurion.props_select')}
            </Button>
            <Button
              type="button"
              size="sm"
              variant={editMode === 'move' ? 'default' : 'outline'}
              onClick={() => setEditMode('move')}
            >
              {t('aurion.props_move')}
            </Button>
          </div>
          <div className="mt-3 rounded-xl border border-slate-200 bg-slate-50 px-3 py-3 text-xs text-slate-600">
            {t('aurion.grid')} {showGrid ? t('aurion.on') : t('aurion.off')} | {t('aurion.props_snap_grid')} {snapToGrid ? t('aurion.on') : t('aurion.off')} | {t('aurion.props_snap_vertices')} {snapToVertices ? t('aurion.on') : t('aurion.off')}
          </div>
        </InspectorGroup>

        <InspectorGroup
          label={t('aurion.props_quick_actions')}
          description={t('aurion.props_quick_actions_desc')}
        >
          <div className="mb-3 flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-slate-600" />
            <div className="text-sm font-semibold text-slate-900">{t('aurion.props_quick_actions_title')}</div>
          </div>
          <div className="flex flex-wrap gap-2">
            {quickActions.map(({ action, section }) => {
              const active = activeRibbonAction === action && activeRibbonSection === section.id
              return (
                <button
                  key={`${section.id}:${action}`}
                  type="button"
                  className={`rounded-xl border px-3 py-2 text-xs font-medium transition ${
                    active
                      ? 'border-slate-900 bg-slate-900 text-white shadow-sm'
                      : 'border-slate-200 bg-slate-50 text-slate-700 hover:border-slate-300 hover:bg-white'
                  }`}
                  onClick={() => handleQuickAction(action, section)}
                  data-testid={`inspector-quick-action-${normalizeActionTestId(action)}`}
                >
                  <span className="mr-2 rounded-full border border-current/20 px-1.5 py-0.5 text-[10px] uppercase tracking-[0.18em]">
                    {translateServerLabel(section.label)}
                  </span>
                  {translateServerLabel(action)}
                </button>
              )
            })}
          </div>
          <div className="mt-3 rounded-xl border border-slate-200 bg-slate-50 px-3 py-3 text-xs text-slate-600">
            {t('aurion.props_shared_action_pre')} <span className="font-semibold text-slate-900">{translateServerLabel(activeRibbonAction)}</span> {t('aurion.in_preposition')} <span className="font-semibold text-slate-900">{presentation.publicName}</span>.
          </div>
        </InspectorGroup>
      </div>
    </aside>
  )
}
