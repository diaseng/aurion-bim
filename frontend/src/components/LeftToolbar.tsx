import React from 'react'
import {
  Calculator,
  DoorOpen,
  Droplets,
  Flower2,
  Hammer,
  Home,
  Import,
  MapPinned,
  MousePointer2,
  Move,
  PencilLine,
  RectangleHorizontal,
  Ruler,
  Search,
  Sofa,
  SunMedium,
  Target,
  Waves,
  Zap,
} from 'lucide-react'
import { getModulePresentation } from '@/app/modulePresentation'
import { applyWorkspaceRibbonAction } from '@/app/workspaceCommands'
import { useAppStore } from '@/state/appStore'
import { useWorkspaceShellStore, type WorkspaceInteractionState } from '@/state/workspaceShellStore'
import type { ModuleType } from '@/types'
import { cn } from '@/utils/cn'
import { t, useI18nTick } from '@/i18n/LanguageSelector'

type ToolbarToolMode = 'select' | 'workspace' | 'move' | 'inspect' | 'measure'

interface ToolbarToolDefinition {
  id: string
  label: string
  shortLabel: string
  icon: React.ComponentType<{ className?: string }>
  mode: ToolbarToolMode
  actionLabel?: string
  sectionId?: string
  hint: string
  interactionState?: WorkspaceInteractionState
}

interface ToolbarPreset {
  primary: ToolbarToolDefinition
  secondary: ToolbarToolDefinition[]
}

function buildModuleToolbarPresets(): Partial<Record<ModuleType, ToolbarPreset>> {
  return {
  vesta: {
    primary: {
      id: 'wall',
      label: t('aurion.wall'),
      shortLabel: 'P',
      icon: PencilLine,
      mode: 'workspace',
      actionLabel: 'Parede',
      sectionId: 'architecture',
      hint: t('aurion.toolbar_hint_wall'),
    },
    secondary: [
      {
        id: 'door',
        label: t('aurion.door'),
        shortLabel: 'D',
        icon: DoorOpen,
        mode: 'workspace',
        actionLabel: 'Porta',
        sectionId: 'architecture',
        hint: t('aurion.toolbar_hint_door'),
      },
      {
        id: 'window',
        label: t('aurion.window'),
        shortLabel: 'J',
        icon: RectangleHorizontal,
        mode: 'workspace',
        actionLabel: 'Janela',
        sectionId: 'architecture',
        hint: t('aurion.toolbar_hint_window'),
      },
    ],
  },
  vulcano: {
    primary: {
      id: 'column',
      label: t('aurion.toolbar_column'),
      shortLabel: 'C',
      icon: Hammer,
      mode: 'workspace',
      actionLabel: 'Pilar',
      sectionId: 'columns',
      hint: t('aurion.toolbar_hint_column'),
    },
    secondary: [
      {
        id: 'beam',
        label: t('aurion.toolbar_beam'),
        shortLabel: 'B',
        icon: PencilLine,
        mode: 'workspace',
        actionLabel: 'Viga',
        sectionId: 'beams',
        hint: t('aurion.toolbar_hint_beam'),
      },
      {
        id: 'foundation',
        label: t('aurion.toolbar_base'),
        shortLabel: 'F',
        icon: RectangleHorizontal,
        mode: 'workspace',
        actionLabel: 'Sapata',
        sectionId: 'foundations',
        hint: t('aurion.toolbar_hint_foundation'),
      },
    ],
  },
  structural: {
    primary: {
      id: 'column',
      label: t('aurion.toolbar_column'),
      shortLabel: 'C',
      icon: Hammer,
      mode: 'workspace',
      actionLabel: 'Pilar',
      sectionId: 'columns',
      hint: t('aurion.toolbar_hint_column'),
    },
    secondary: [
      {
        id: 'beam',
        label: t('aurion.toolbar_beam'),
        shortLabel: 'B',
        icon: PencilLine,
        mode: 'workspace',
        actionLabel: 'Viga',
        sectionId: 'beams',
        hint: t('aurion.toolbar_hint_beam'),
      },
      {
        id: 'foundation',
        label: t('aurion.toolbar_base'),
        shortLabel: 'F',
        icon: RectangleHorizontal,
        mode: 'workspace',
        actionLabel: 'Sapata',
        sectionId: 'foundations',
        hint: t('aurion.toolbar_hint_foundation'),
      },
    ],
  },
  jupiter: {
    primary: {
      id: 'point',
      label: t('aurion.toolbar_point'),
      shortLabel: 'P',
      icon: Zap,
      mode: 'workspace',
      actionLabel: 'Ponto',
      sectionId: 'electrical',
      hint: t('aurion.toolbar_hint_point'),
    },
    secondary: [
      {
        id: 'circuit',
        label: t('aurion.toolbar_circuit'),
        shortLabel: 'C',
        icon: PencilLine,
        mode: 'workspace',
        actionLabel: 'Circuito',
        sectionId: 'circuits',
        hint: t('aurion.toolbar_hint_circuit'),
      },
      {
        id: 'panel',
        label: t('aurion.toolbar_panel'),
        shortLabel: 'Q',
        icon: RectangleHorizontal,
        mode: 'workspace',
        actionLabel: 'Quadro',
        sectionId: 'panels',
        hint: t('aurion.toolbar_hint_electrical_panel'),
      },
    ],
  },
  electrical: {
    primary: {
      id: 'point',
      label: t('aurion.toolbar_point'),
      shortLabel: 'P',
      icon: Zap,
      mode: 'workspace',
      actionLabel: 'Ponto',
      sectionId: 'electrical',
      hint: t('aurion.toolbar_hint_point'),
    },
    secondary: [
      {
        id: 'circuit',
        label: t('aurion.toolbar_circuit'),
        shortLabel: 'C',
        icon: PencilLine,
        mode: 'workspace',
        actionLabel: 'Circuito',
        sectionId: 'circuits',
        hint: t('aurion.toolbar_hint_circuit'),
      },
      {
        id: 'panel',
        label: t('aurion.toolbar_panel'),
        shortLabel: 'Q',
        icon: RectangleHorizontal,
        mode: 'workspace',
        actionLabel: 'Quadro',
        sectionId: 'panels',
        hint: t('aurion.toolbar_hint_electrical_panel'),
      },
    ],
  },
  netuno: {
    primary: {
      id: 'pipe',
      label: t('aurion.toolbar_pipe'),
      shortLabel: 'P',
      icon: Droplets,
      mode: 'workspace',
      actionLabel: 'Tubo',
      sectionId: 'hydraulic',
      hint: t('aurion.toolbar_hint_pipe'),
    },
    secondary: [
      {
        id: 'network',
        label: t('aurion.toolbar_network'),
        shortLabel: 'R',
        icon: PencilLine,
        mode: 'workspace',
        actionLabel: 'Rede',
        sectionId: 'hydraulic',
        hint: t('aurion.toolbar_hint_network'),
      },
      {
        id: 'reservoir',
        label: t('aurion.toolbar_tank'),
        shortLabel: 'T',
        icon: RectangleHorizontal,
        mode: 'workspace',
        actionLabel: 'Reservatorio',
        sectionId: 'hydraulic',
        hint: t('aurion.toolbar_hint_tank'),
      },
    ],
  },
  hydraulic: {
    primary: {
      id: 'pipe',
      label: t('aurion.toolbar_pipe'),
      shortLabel: 'P',
      icon: Droplets,
      mode: 'workspace',
      actionLabel: 'Tubo',
      sectionId: 'hydraulic',
      hint: t('aurion.toolbar_hint_pipe'),
    },
    secondary: [
      {
        id: 'network',
        label: t('aurion.toolbar_network'),
        shortLabel: 'R',
        icon: PencilLine,
        mode: 'workspace',
        actionLabel: 'Rede',
        sectionId: 'hydraulic',
        hint: t('aurion.toolbar_hint_network'),
      },
      {
        id: 'reservoir',
        label: t('aurion.toolbar_tank'),
        shortLabel: 'T',
        icon: RectangleHorizontal,
        mode: 'workspace',
        actionLabel: 'Reservatorio',
        sectionId: 'hydraulic',
        hint: t('aurion.toolbar_hint_tank'),
      },
    ],
  },
  lares: {
    primary: {
      id: 'layout',
      label: t('aurion.toolbar_layout'),
      shortLabel: 'L',
      icon: Sofa,
      mode: 'workspace',
      actionLabel: 'Layout',
      sectionId: 'interiors',
      hint: t('aurion.toolbar_hint_layout'),
    },
    secondary: [
      {
        id: 'furniture',
        label: t('aurion.tree_furniture'),
        shortLabel: 'F',
        icon: Home,
        mode: 'workspace',
        actionLabel: 'Movel',
        sectionId: 'furniture',
        hint: t('aurion.toolbar_hint_furniture'),
      },
      {
        id: 'cabinetry',
        label: t('aurion.toolbar_cabinet'),
        shortLabel: 'C',
        icon: RectangleHorizontal,
        mode: 'workspace',
        actionLabel: 'Armario',
        sectionId: 'cabinetry',
        hint: t('aurion.toolbar_hint_cabinetry'),
      },
    ],
  },
  interior: {
    primary: {
      id: 'layout',
      label: t('aurion.toolbar_layout'),
      shortLabel: 'L',
      icon: Sofa,
      mode: 'workspace',
      actionLabel: 'Layout',
      sectionId: 'interiors',
      hint: t('aurion.toolbar_hint_layout'),
    },
    secondary: [
      {
        id: 'furniture',
        label: t('aurion.tree_furniture'),
        shortLabel: 'F',
        icon: Home,
        mode: 'workspace',
        actionLabel: 'Movel',
        sectionId: 'furniture',
        hint: t('aurion.toolbar_hint_furniture'),
      },
      {
        id: 'cabinetry',
        label: t('aurion.toolbar_cabinet'),
        shortLabel: 'C',
        icon: RectangleHorizontal,
        mode: 'workspace',
        actionLabel: 'Armario',
        sectionId: 'cabinetry',
        hint: t('aurion.toolbar_hint_cabinetry'),
      },
    ],
  },
  topos: {
    primary: {
      id: 'terrain',
      label: t('aurion.tree_terrain'),
      shortLabel: 'T',
      icon: MapPinned,
      mode: 'workspace',
      actionLabel: 'Terreno',
      sectionId: 'terrain',
      hint: t('aurion.toolbar_hint_terrain'),
    },
    secondary: [
      {
        id: 'bench',
        label: t('aurion.toolbar_bench'),
        shortLabel: 'B',
        icon: PencilLine,
        mode: 'workspace',
        actionLabel: 'Patamar',
        sectionId: 'terrain',
        hint: t('aurion.toolbar_hint_bench'),
      },
      {
        id: 'cutfill',
        label: t('aurion.toolbar_cutfill'),
        shortLabel: 'C',
        icon: RectangleHorizontal,
        mode: 'workspace',
        actionLabel: 'Cut/Fill',
        sectionId: 'cutfill',
        hint: t('aurion.toolbar_hint_cutfill'),
      },
    ],
  },
  flora: {
    primary: {
      id: 'planting',
      label: t('aurion.toolbar_plant'),
      shortLabel: 'P',
      icon: Flower2,
      mode: 'workspace',
      actionLabel: 'Plantio',
      sectionId: 'landscape',
      hint: t('aurion.toolbar_hint_planting'),
    },
    secondary: [
      {
        id: 'tree',
        label: t('aurion.toolbar_tree'),
        shortLabel: 'T',
        icon: Home,
        mode: 'workspace',
        actionLabel: 'Arvore',
        sectionId: 'plants',
        hint: t('aurion.toolbar_hint_tree'),
      },
      {
        id: 'path',
        label: t('aurion.toolbar_path'),
        shortLabel: 'C',
        icon: PencilLine,
        mode: 'workspace',
        actionLabel: 'Caminho',
        sectionId: 'hardscape',
        hint: t('aurion.toolbar_hint_path'),
      },
    ],
  },
  naiade: {
    primary: {
      id: 'pool',
      label: t('aurion.toolbar_pool'),
      shortLabel: 'P',
      icon: Waves,
      mode: 'workspace',
      actionLabel: 'Piscina',
      sectionId: 'pools',
      hint: t('aurion.toolbar_hint_pool'),
    },
    secondary: [
      {
        id: 'spa',
        label: t('aurion.toolbar_spa'),
        shortLabel: 'S',
        icon: RectangleHorizontal,
        mode: 'workspace',
        actionLabel: 'Spa',
        sectionId: 'spas',
        hint: t('aurion.toolbar_hint_spa'),
      },
      {
        id: 'water-systems',
        label: t('aurion.tree_systems'),
        shortLabel: 'B',
        icon: Droplets,
        mode: 'workspace',
        actionLabel: 'Bombas',
        sectionId: 'systems',
        hint: t('aurion.toolbar_hint_pumps'),
      },
    ],
  },
  stadium: {
    primary: {
      id: 'court',
      label: t('aurion.toolbar_court'),
      shortLabel: 'Q',
      icon: Target,
      mode: 'workspace',
      actionLabel: 'Quadra',
      sectionId: 'sports',
      hint: t('aurion.toolbar_hint_court'),
    },
    secondary: [
      {
        id: 'goal',
        label: t('aurion.toolbar_goal'),
        shortLabel: 'G',
        icon: RectangleHorizontal,
        mode: 'workspace',
        actionLabel: 'Trave',
        sectionId: 'equipment',
        hint: t('aurion.toolbar_hint_goal'),
      },
      {
        id: 'lighting',
        label: t('aurion.toolbar_light'),
        shortLabel: 'L',
        icon: SunMedium,
        mode: 'workspace',
        actionLabel: 'Poste',
        sectionId: 'lighting',
        hint: t('aurion.toolbar_hint_lighting'),
      },
    ],
  },
  apolo: {
    primary: {
      id: 'panel',
      label: t('aurion.toolbar_panel'),
      shortLabel: 'P',
      icon: SunMedium,
      mode: 'workspace',
      actionLabel: 'Painel',
      sectionId: 'panels',
      hint: t('aurion.toolbar_hint_solar_panel'),
    },
    secondary: [
      {
        id: 'system',
        label: t('aurion.toolbar_system'),
        shortLabel: 'S',
        icon: Home,
        mode: 'workspace',
        actionLabel: 'Sistema',
        sectionId: 'solar',
        hint: t('aurion.toolbar_hint_solar_system'),
      },
      {
        id: 'inverter',
        label: t('aurion.toolbar_inverter'),
        shortLabel: 'I',
        icon: RectangleHorizontal,
        mode: 'workspace',
        actionLabel: 'Inversor',
        sectionId: 'inverters',
        hint: t('aurion.toolbar_hint_inverter'),
      },
    ],
  },
  saturno: {
    primary: {
      id: 'budget',
      label: t('aurion.toolbar_budget'),
      shortLabel: 'B',
      icon: Calculator,
      mode: 'workspace',
      actionLabel: 'Budget',
      sectionId: 'cost',
      interactionState: 'inspecting',
      hint: t('aurion.toolbar_hint_budget'),
    },
    secondary: [
      {
        id: 'sinapi',
        label: t('aurion.sinapi'),
        shortLabel: 'S',
        icon: Search,
        mode: 'workspace',
        actionLabel: 'Composicao',
        sectionId: 'sinapi',
        interactionState: 'inspecting',
        hint: t('aurion.toolbar_hint_sinapi'),
      },
      {
        id: 'report',
        label: t('aurion.toolbar_report'),
        shortLabel: 'R',
        icon: RectangleHorizontal,
        mode: 'workspace',
        actionLabel: 'Resumo',
        sectionId: 'reports',
        interactionState: 'inspecting',
        hint: t('aurion.toolbar_hint_report'),
      },
    ],
  },
  mercurio: {
    primary: {
      id: 'import-ifc',
      label: t('aurion.toolbar_import'),
      shortLabel: 'I',
      icon: Import,
      mode: 'workspace',
      actionLabel: 'Import IFC',
      sectionId: 'import',
      interactionState: 'inspecting',
      hint: t('aurion.toolbar_hint_import'),
    },
    secondary: [
      {
        id: 'preview',
        label: t('aurion.toolbar_preview'),
        shortLabel: 'P',
        icon: Search,
        mode: 'workspace',
        actionLabel: 'Preview',
        sectionId: 'federation',
        interactionState: 'inspecting',
        hint: t('aurion.toolbar_hint_preview'),
      },
      {
        id: 'export-ifc',
        label: t('aurion.toolbar_export'),
        shortLabel: 'E',
        icon: RectangleHorizontal,
        mode: 'workspace',
        actionLabel: 'Export IFC',
        sectionId: 'export',
        interactionState: 'inspecting',
        hint: t('aurion.toolbar_hint_export'),
      },
    ],
  },
  }
}

function resolveToolbarPreset(moduleId: ModuleType): ToolbarPreset | null {
  return buildModuleToolbarPresets()[moduleId] ?? null
}

export function supportsGlobalLeftToolbar(moduleId: ModuleType): boolean {
  return Boolean(resolveToolbarPreset(moduleId))
}

function findPresentationSection(
  sectionId: string | undefined,
  actionLabel: string | undefined,
  presentation: ReturnType<typeof getModulePresentation>
) {
  return (
    presentation.ribbonSections.find((entry) => entry.id === sectionId) ||
    presentation.ribbonSections.find((entry) => (actionLabel ? entry.actions.includes(actionLabel) : false)) ||
    presentation.ribbonSections[0]
  )
}

export const LeftToolbar: React.FC<{ className?: string }> = ({ className }) => {
  useI18nTick() // re-render ao trocar idioma/país
  const activeModule = useAppStore((state) => state.activeModule)
  const setViewMode = useAppStore((state) => state.setViewMode)
  const setEditMode = useAppStore((state) => state.setEditMode)
  const setActiveWorkspaceViewKind = useAppStore((state) => state.setActiveWorkspaceViewKind)
  const presentation = getModulePresentation(activeModule)
  const preset = resolveToolbarPreset(presentation.moduleId)
  const activeRibbonAction = useWorkspaceShellStore((state) => state.activeRibbonAction)
  const interactionState = useWorkspaceShellStore((state) => state.interactionState)
  const activeRibbonSection = useWorkspaceShellStore((state) => state.activeRibbonSection)
  const setRibbonState = useWorkspaceShellStore((state) => state.setRibbonState)
  const setHud = useWorkspaceShellStore((state) => state.setHud)
  const setInteractionState = useWorkspaceShellStore((state) => state.setInteractionState)

  const applyStandaloneShellState = React.useCallback(
    (tool: ToolbarToolDefinition, interaction: WorkspaceInteractionState, sectionId?: string) => {
      setRibbonState({
        activeRibbonAction: tool.actionLabel || tool.label,
        activeRibbonSection: sectionId || tool.sectionId || activeRibbonSection || 'view',
      })
      setHud({
        toolLabel: tool.actionLabel || tool.label,
        modeLabel: `${presentation.publicName} / ${tool.label}`,
        hint: tool.hint,
        constraint: null,
      })
      setInteractionState(interaction)
    },
    [activeRibbonSection, presentation.publicName, setHud, setInteractionState, setRibbonState]
  )

  if (!preset) {
    return null
  }

  const tools: ToolbarToolDefinition[] = [
    {
      id: 'select',
      label: t('aurion.select'),
      shortLabel: 'S',
      icon: MousePointer2,
      mode: 'select',
      hint: t('aurion.toolbar_hint_select'),
    },
    preset.primary,
    ...preset.secondary,
    {
      id: 'move',
      label: t('aurion.cmd_mod_mover'),
      shortLabel: 'M',
      icon: Move,
      mode: 'move',
      actionLabel: 'Mover',
      sectionId: 'modify',
      hint: t('aurion.toolbar_hint_move'),
    },
    {
      id: 'inspect',
      label: t('aurion.toolbar_inspect'),
      shortLabel: 'I',
      icon: Search,
      mode: 'inspect',
      sectionId: 'view',
      hint: t('aurion.toolbar_hint_inspect'),
    },
    {
      id: 'measure',
      label: t('aurion.cmd_anot_medir'),
      shortLabel: 'R',
      icon: Ruler,
      mode: 'measure',
      actionLabel: 'Cotas',
      sectionId: 'annotate',
      hint: t('aurion.toolbar_hint_measure'),
    },
  ]

  const handleSelectTool = React.useCallback(() => {
    setEditMode('select')
    setRibbonState({
      activeRibbonAction: 'Selecionar',
      activeRibbonSection: preset.primary.sectionId || presentation.ribbonSections[0]?.id || 'create',
    })
    setHud({
      toolLabel: t('aurion.select'),
      modeLabel: `${presentation.publicName} / Canvas`,
      hint: t('aurion.toolbar_hint_select_edit'),
      constraint: null,
    })
    setInteractionState('idle')
  }, [presentation.publicName, presentation.ribbonSections, preset.primary.sectionId, setEditMode, setHud, setInteractionState, setRibbonState])

  const handleWorkspaceTool = React.useCallback(
    (tool: ToolbarToolDefinition) => {
      if (tool.mode === 'select') {
        handleSelectTool()
        return
      }

      if (tool.mode === 'inspect') {
        setEditMode('select')
        applyStandaloneShellState(tool, 'inspecting', tool.sectionId || 'view')
        return
      }

      if (tool.mode === 'move') {
        const section = findPresentationSection(tool.sectionId, tool.actionLabel, presentation)
        if (section && tool.actionLabel && section.actions.includes(tool.actionLabel)) {
          applyWorkspaceRibbonAction(tool.actionLabel, section, presentation, {
            setRibbonState,
            setViewMode,
            setActiveWorkspaceViewKind,
            setEditMode,
            setHud,
            setInteractionState,
          })
          return
        }
        setEditMode('move')
        applyStandaloneShellState(tool, 'editing', section?.id || 'modify')
        return
      }

      if (tool.mode === 'measure') {
        const section = findPresentationSection(tool.sectionId, tool.actionLabel, presentation)
        if (section && tool.actionLabel && section.actions.includes(tool.actionLabel)) {
          applyWorkspaceRibbonAction(tool.actionLabel, section, presentation, {
            setRibbonState,
            setViewMode,
            setActiveWorkspaceViewKind,
            setEditMode,
            setHud,
            setInteractionState,
          })
          return
        }
        setEditMode('select')
        applyStandaloneShellState(tool, 'tool_selected', section?.id || 'view')
        return
      }

      const section = findPresentationSection(tool.sectionId, tool.actionLabel, presentation)
      if (section && tool.actionLabel && section.actions.includes(tool.actionLabel)) {
        applyWorkspaceRibbonAction(tool.actionLabel, section, presentation, {
          setRibbonState,
          setViewMode,
          setActiveWorkspaceViewKind,
          setEditMode,
          setHud,
          setInteractionState,
        })
        if (tool.interactionState) {
          setInteractionState(tool.interactionState)
          setHud({
            toolLabel: tool.actionLabel,
            modeLabel: `${presentation.publicName} / ${section.label}`,
            hint: tool.hint,
          })
        }
        return
      }

      setEditMode('select')
      applyStandaloneShellState(tool, tool.interactionState || 'tool_selected', section?.id)
    },
    [
      applyStandaloneShellState,
      handleSelectTool,
      presentation,
      setActiveWorkspaceViewKind,
      setEditMode,
      setHud,
      setInteractionState,
      setRibbonState,
      setViewMode,
    ]
  )

  return (
    <div
      className={cn(
        'flex h-full w-[72px] flex-col items-center gap-2 rounded-[24px] border border-slate-200/80 bg-white/92 px-2 py-3 shadow-[0_18px_48px_rgba(15,23,42,0.12)] backdrop-blur',
        className
      )}
      data-testid="left-toolbar"
    >
      <div className="mb-1 text-[10px] font-semibold uppercase tracking-[0.28em] text-slate-400">
        {t('aurion.toolbar_tools_short')}
      </div>

      {tools.map((tool) => {
        const Icon = tool.icon
        const normalizedActiveAction = activeRibbonAction.toLowerCase()
        const active =
          tool.mode === 'select'
            ? normalizedActiveAction === 'select' || normalizedActiveAction === 'selecionar'
            : tool.mode === 'inspect'
              ? interactionState === 'inspecting'
              : normalizedActiveAction === String(tool.actionLabel || tool.label).toLowerCase()

        return (
          <button
            key={tool.id}
            type="button"
            title={tool.label}
            className={cn(
              'group flex w-full flex-col items-center gap-1 rounded-2xl border px-2 py-2 text-[10px] font-semibold uppercase tracking-[0.18em] transition',
              active
                ? 'text-white shadow-sm'
                : 'border-transparent bg-slate-100 text-slate-600 hover:border-slate-200 hover:bg-white hover:text-slate-900'
            )}
            style={
              active
                ? {
                    backgroundColor: presentation.accentHex,
                    borderColor: presentation.accentHex,
                  }
                : undefined
            }
            data-testid={`left-toolbar-${tool.id}`}
            onClick={() => handleWorkspaceTool(tool)}
          >
            <Icon className="h-4 w-4" />
            <span>{tool.shortLabel}</span>
          </button>
        )
      })}

      <div className="mt-auto rounded-2xl border border-slate-200 bg-slate-50 px-2 py-2 text-center text-[10px] text-slate-500">
        {presentation.publicName}
        <div className="mt-1 text-[9px] uppercase tracking-[0.18em] text-slate-400">{t('aurion.toolbar_hybrid_ux')}</div>
      </div>
    </div>
  )
}
