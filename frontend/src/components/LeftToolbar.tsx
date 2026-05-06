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

const MODULE_TOOLBAR_PRESETS: Partial<Record<ModuleType, ToolbarPreset>> = {
  vesta: {
    primary: {
      id: 'wall',
      label: 'Parede',
      shortLabel: 'P',
      icon: PencilLine,
      mode: 'workspace',
      actionLabel: 'Parede',
      sectionId: 'architecture',
      hint: 'Arme paredes, portas e janelas direto no canvas com preview e snap visual.',
    },
    secondary: [
      {
        id: 'door',
        label: 'Porta',
        shortLabel: 'D',
        icon: DoorOpen,
        mode: 'workspace',
        actionLabel: 'Porta',
        sectionId: 'architecture',
        hint: 'Posicione aberturas com preview contextual na parede hospedeira.',
      },
      {
        id: 'window',
        label: 'Janela',
        shortLabel: 'J',
        icon: RectangleHorizontal,
        mode: 'workspace',
        actionLabel: 'Janela',
        sectionId: 'architecture',
        hint: 'Use o canvas para distribuir janelas com leitura imediata de vao e alinhamento.',
      },
    ],
  },
  vulcano: {
    primary: {
      id: 'column',
      label: 'Column',
      shortLabel: 'C',
      icon: Hammer,
      mode: 'workspace',
      actionLabel: 'Pilar',
      sectionId: 'columns',
      hint: 'Lance pilares e apoios sem voltar para um ribbon horizontal.',
    },
    secondary: [
      {
        id: 'beam',
        label: 'Beam',
        shortLabel: 'B',
        icon: PencilLine,
        mode: 'workspace',
        actionLabel: 'Viga',
        sectionId: 'beams',
        hint: 'Conecte eixos e vigas usando o canvas como superficie principal.',
      },
      {
        id: 'foundation',
        label: 'Base',
        shortLabel: 'F',
        icon: RectangleHorizontal,
        mode: 'workspace',
        actionLabel: 'Sapata',
        sectionId: 'foundations',
        hint: 'Posicione fundacoes com previsualizacao segura para o fluxo estrutural.',
      },
    ],
  },
  structural: {
    primary: {
      id: 'column',
      label: 'Column',
      shortLabel: 'C',
      icon: Hammer,
      mode: 'workspace',
      actionLabel: 'Pilar',
      sectionId: 'columns',
      hint: 'Lance pilares e apoios sem voltar para um ribbon horizontal.',
    },
    secondary: [
      {
        id: 'beam',
        label: 'Beam',
        shortLabel: 'B',
        icon: PencilLine,
        mode: 'workspace',
        actionLabel: 'Viga',
        sectionId: 'beams',
        hint: 'Conecte eixos e vigas usando o canvas como superficie principal.',
      },
      {
        id: 'foundation',
        label: 'Base',
        shortLabel: 'F',
        icon: RectangleHorizontal,
        mode: 'workspace',
        actionLabel: 'Sapata',
        sectionId: 'foundations',
        hint: 'Posicione fundacoes com previsualizacao segura para o fluxo estrutural.',
      },
    ],
  },
  jupiter: {
    primary: {
      id: 'point',
      label: 'Point',
      shortLabel: 'P',
      icon: Zap,
      mode: 'workspace',
      actionLabel: 'Ponto',
      sectionId: 'electrical',
      hint: 'Lance pontos e componentes eletricos diretamente sobre o canvas.',
    },
    secondary: [
      {
        id: 'circuit',
        label: 'Circuit',
        shortLabel: 'C',
        icon: PencilLine,
        mode: 'workspace',
        actionLabel: 'Circuito',
        sectionId: 'circuits',
        hint: 'Monte circuitos e trajetos com o canvas dominando a interacao.',
      },
      {
        id: 'panel',
        label: 'Panel',
        shortLabel: 'Q',
        icon: RectangleHorizontal,
        mode: 'workspace',
        actionLabel: 'Quadro',
        sectionId: 'panels',
        hint: 'Posicione quadros e pontos de distribuicao sem abrir paines desnecessarios.',
      },
    ],
  },
  electrical: {
    primary: {
      id: 'point',
      label: 'Point',
      shortLabel: 'P',
      icon: Zap,
      mode: 'workspace',
      actionLabel: 'Ponto',
      sectionId: 'electrical',
      hint: 'Lance pontos e componentes eletricos diretamente sobre o canvas.',
    },
    secondary: [
      {
        id: 'circuit',
        label: 'Circuit',
        shortLabel: 'C',
        icon: PencilLine,
        mode: 'workspace',
        actionLabel: 'Circuito',
        sectionId: 'circuits',
        hint: 'Monte circuitos e trajetos com o canvas dominando a interacao.',
      },
      {
        id: 'panel',
        label: 'Panel',
        shortLabel: 'Q',
        icon: RectangleHorizontal,
        mode: 'workspace',
        actionLabel: 'Quadro',
        sectionId: 'panels',
        hint: 'Posicione quadros e pontos de distribuicao sem abrir paines desnecessarios.',
      },
    ],
  },
  netuno: {
    primary: {
      id: 'pipe',
      label: 'Pipe',
      shortLabel: 'P',
      icon: Droplets,
      mode: 'workspace',
      actionLabel: 'Tubo',
      sectionId: 'hydraulic',
      hint: 'Arme tubos e redes com foco total em rota e snap contextual.',
    },
    secondary: [
      {
        id: 'network',
        label: 'Network',
        shortLabel: 'R',
        icon: PencilLine,
        mode: 'workspace',
        actionLabel: 'Rede',
        sectionId: 'hydraulic',
        hint: 'Estruture a rede hidraulica no canvas antes de aprofundar parametros.',
      },
      {
        id: 'reservoir',
        label: 'Tank',
        shortLabel: 'T',
        icon: RectangleHorizontal,
        mode: 'workspace',
        actionLabel: 'Reservatorio',
        sectionId: 'hydraulic',
        hint: 'Posicione reservatorios e equipamentos sem sair do fluxo principal.',
      },
    ],
  },
  hydraulic: {
    primary: {
      id: 'pipe',
      label: 'Pipe',
      shortLabel: 'P',
      icon: Droplets,
      mode: 'workspace',
      actionLabel: 'Tubo',
      sectionId: 'hydraulic',
      hint: 'Arme tubos e redes com foco total em rota e snap contextual.',
    },
    secondary: [
      {
        id: 'network',
        label: 'Network',
        shortLabel: 'R',
        icon: PencilLine,
        mode: 'workspace',
        actionLabel: 'Rede',
        sectionId: 'hydraulic',
        hint: 'Estruture a rede hidraulica no canvas antes de aprofundar parametros.',
      },
      {
        id: 'reservoir',
        label: 'Tank',
        shortLabel: 'T',
        icon: RectangleHorizontal,
        mode: 'workspace',
        actionLabel: 'Reservatorio',
        sectionId: 'hydraulic',
        hint: 'Posicione reservatorios e equipamentos sem sair do fluxo principal.',
      },
    ],
  },
  lares: {
    primary: {
      id: 'layout',
      label: 'Layout',
      shortLabel: 'L',
      icon: Sofa,
      mode: 'workspace',
      actionLabel: 'Layout',
      sectionId: 'interiors',
      hint: 'Troque a leitura de formulario por um fluxo espacial de layout e ambiente.',
    },
    secondary: [
      {
        id: 'furniture',
        label: 'Furniture',
        shortLabel: 'F',
        icon: Home,
        mode: 'workspace',
        actionLabel: 'Movel',
        sectionId: 'furniture',
        hint: 'Posicione mobiliario no canvas com feedback de selecao e encaixe.',
      },
      {
        id: 'cabinetry',
        label: 'Cabinet',
        shortLabel: 'C',
        icon: RectangleHorizontal,
        mode: 'workspace',
        actionLabel: 'Armario',
        sectionId: 'cabinetry',
        hint: 'Continue a montagem por marcenaria sem perder o contexto do ambiente.',
      },
    ],
  },
  interior: {
    primary: {
      id: 'layout',
      label: 'Layout',
      shortLabel: 'L',
      icon: Sofa,
      mode: 'workspace',
      actionLabel: 'Layout',
      sectionId: 'interiors',
      hint: 'Troque a leitura de formulario por um fluxo espacial de layout e ambiente.',
    },
    secondary: [
      {
        id: 'furniture',
        label: 'Furniture',
        shortLabel: 'F',
        icon: Home,
        mode: 'workspace',
        actionLabel: 'Movel',
        sectionId: 'furniture',
        hint: 'Posicione mobiliario no canvas com feedback de selecao e encaixe.',
      },
      {
        id: 'cabinetry',
        label: 'Cabinet',
        shortLabel: 'C',
        icon: RectangleHorizontal,
        mode: 'workspace',
        actionLabel: 'Armario',
        sectionId: 'cabinetry',
        hint: 'Continue a montagem por marcenaria sem perder o contexto do ambiente.',
      },
    ],
  },
  topos: {
    primary: {
      id: 'terrain',
      label: 'Terrain',
      shortLabel: 'T',
      icon: MapPinned,
      mode: 'workspace',
      actionLabel: 'Terreno',
      sectionId: 'terrain',
      hint: 'Mantenha terreno, implantacao e leitura solar presos ao canvas.',
    },
    secondary: [
      {
        id: 'bench',
        label: 'Bench',
        shortLabel: 'B',
        icon: PencilLine,
        mode: 'workspace',
        actionLabel: 'Patamar',
        sectionId: 'terrain',
        hint: 'Modele platôs e ajustes topograficos com preview posicional.',
      },
      {
        id: 'cutfill',
        label: 'Cut/Fill',
        shortLabel: 'C',
        icon: RectangleHorizontal,
        mode: 'workspace',
        actionLabel: 'Cut/Fill',
        sectionId: 'cutfill',
        hint: 'Leia corte e aterro em contexto, sem perder o foco do terreno.',
      },
    ],
  },
  flora: {
    primary: {
      id: 'planting',
      label: 'Plant',
      shortLabel: 'P',
      icon: Flower2,
      mode: 'workspace',
      actionLabel: 'Plantio',
      sectionId: 'landscape',
      hint: 'Traga vegetacao e hardscape para um fluxo de implantacao guiado pelo canvas.',
    },
    secondary: [
      {
        id: 'tree',
        label: 'Tree',
        shortLabel: 'T',
        icon: Home,
        mode: 'workspace',
        actionLabel: 'Arvore',
        sectionId: 'plants',
        hint: 'Posicione especies e massa verde com preview e leitura imediata.',
      },
      {
        id: 'path',
        label: 'Path',
        shortLabel: 'C',
        icon: PencilLine,
        mode: 'workspace',
        actionLabel: 'Caminho',
        sectionId: 'hardscape',
        hint: 'Ajuste caminhos e hardscape sem afogar a area util com paineis.',
      },
    ],
  },
  naiade: {
    primary: {
      id: 'pool',
      label: 'Pool',
      shortLabel: 'P',
      icon: Waves,
      mode: 'workspace',
      actionLabel: 'Piscina',
      sectionId: 'pools',
      hint: 'Arme piscinas e elementos de agua com foco em implantacao e infra.',
    },
    secondary: [
      {
        id: 'spa',
        label: 'Spa',
        shortLabel: 'S',
        icon: RectangleHorizontal,
        mode: 'workspace',
        actionLabel: 'Spa',
        sectionId: 'spas',
        hint: 'Posicione spas com leitura rapida de volume, deck e integracoes.',
      },
      {
        id: 'water-systems',
        label: 'Systems',
        shortLabel: 'B',
        icon: Droplets,
        mode: 'workspace',
        actionLabel: 'Bombas',
        sectionId: 'systems',
        hint: 'Mantenha o fluxo de bombas e infraestrutura contextual ao canvas.',
      },
    ],
  },
  stadium: {
    primary: {
      id: 'court',
      label: 'Court',
      shortLabel: 'Q',
      icon: Target,
      mode: 'workspace',
      actionLabel: 'Quadra',
      sectionId: 'sports',
      hint: 'Organize quadras, marcações e entorno esportivo num canvas dominante.',
    },
    secondary: [
      {
        id: 'goal',
        label: 'Goal',
        shortLabel: 'G',
        icon: RectangleHorizontal,
        mode: 'workspace',
        actionLabel: 'Trave',
        sectionId: 'equipment',
        hint: 'Posicione equipamentos esportivos com preview espacial imediato.',
      },
      {
        id: 'lighting',
        label: 'Light',
        shortLabel: 'L',
        icon: SunMedium,
        mode: 'workspace',
        actionLabel: 'Poste',
        sectionId: 'lighting',
        hint: 'Ligue iluminacao e night study sem sair da superficie principal.',
      },
    ],
  },
  apolo: {
    primary: {
      id: 'panel',
      label: 'Panel',
      shortLabel: 'P',
      icon: SunMedium,
      mode: 'workspace',
      actionLabel: 'Painel',
      sectionId: 'panels',
      hint: 'Ajuste paineis e arrays fotovoltaicos com leitura visual continua.',
    },
    secondary: [
      {
        id: 'system',
        label: 'System',
        shortLabel: 'S',
        icon: Home,
        mode: 'workspace',
        actionLabel: 'Sistema',
        sectionId: 'solar',
        hint: 'Mantenha sistema, cobertura e strings num unico fluxo de canvas.',
      },
      {
        id: 'inverter',
        label: 'Inverter',
        shortLabel: 'I',
        icon: RectangleHorizontal,
        mode: 'workspace',
        actionLabel: 'Inversor',
        sectionId: 'inverters',
        hint: 'Posicione inversores e topologia sem quebrar a narrativa do layout solar.',
      },
    ],
  },
  saturno: {
    primary: {
      id: 'budget',
      label: 'Budget',
      shortLabel: 'B',
      icon: Calculator,
      mode: 'workspace',
      actionLabel: 'Budget',
      sectionId: 'cost',
      interactionState: 'inspecting',
      hint: 'Leia custo, composicao e quantidade em modo canvas-first para demo comercial.',
    },
    secondary: [
      {
        id: 'sinapi',
        label: 'SINAPI',
        shortLabel: 'S',
        icon: Search,
        mode: 'workspace',
        actionLabel: 'Composicao',
        sectionId: 'sinapi',
        interactionState: 'inspecting',
        hint: 'Troque busca e composicao sem perder o contexto do modelo proxy.',
      },
      {
        id: 'report',
        label: 'Report',
        shortLabel: 'R',
        icon: RectangleHorizontal,
        mode: 'workspace',
        actionLabel: 'Resumo',
        sectionId: 'reports',
        interactionState: 'inspecting',
        hint: 'Mantenha resumos e handoff em leitura direta para onboarding e demo.',
      },
    ],
  },
  mercurio: {
    primary: {
      id: 'import-ifc',
      label: 'Import',
      shortLabel: 'I',
      icon: Import,
      mode: 'workspace',
      actionLabel: 'Import IFC',
      sectionId: 'import',
      interactionState: 'inspecting',
      hint: 'Mostre import, preview e interoperabilidade com HUD e canvas limpos.',
    },
    secondary: [
      {
        id: 'preview',
        label: 'Preview',
        shortLabel: 'P',
        icon: Search,
        mode: 'workspace',
        actionLabel: 'Preview',
        sectionId: 'federation',
        interactionState: 'inspecting',
        hint: 'Use o viewer federado como superficie principal do fluxo Mercurio.',
      },
      {
        id: 'export-ifc',
        label: 'Export',
        shortLabel: 'E',
        icon: RectangleHorizontal,
        mode: 'workspace',
        actionLabel: 'Export IFC',
        sectionId: 'export',
        interactionState: 'inspecting',
        hint: 'Deixe importacao e exportacao no mesmo padrao visual do suite.',
      },
    ],
  },
}

function resolveToolbarPreset(moduleId: ModuleType): ToolbarPreset | null {
  return MODULE_TOOLBAR_PRESETS[moduleId] ?? null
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
      label: 'Selecionar',
      shortLabel: 'S',
      icon: MousePointer2,
      mode: 'select',
      hint: 'Selecione um elemento para inspecionar, editar ou seguir para a proxima acao.',
    },
    preset.primary,
    ...preset.secondary,
    {
      id: 'move',
      label: 'Mover',
      shortLabel: 'M',
      icon: Move,
      mode: 'move',
      actionLabel: 'Mover',
      sectionId: 'modify',
      hint: 'Entre em ajuste fino com transform seguro e foco no canvas.',
    },
    {
      id: 'inspect',
      label: 'Inspecionar',
      shortLabel: 'I',
      icon: Search,
      mode: 'inspect',
      sectionId: 'view',
      hint: 'Abra um estado de leitura contextual para revisar elemento, snap e proximos passos.',
    },
    {
      id: 'measure',
      label: 'Medir',
      shortLabel: 'R',
      icon: Ruler,
      mode: 'measure',
      actionLabel: 'Cotas',
      sectionId: 'annotate',
      hint: 'Meca distancias e offsets com feedback visual direto no viewer.',
    },
  ]

  const handleSelectTool = React.useCallback(() => {
    setEditMode('select')
    setRibbonState({
      activeRibbonAction: 'Selecionar',
      activeRibbonSection: preset.primary.sectionId || presentation.ribbonSections[0]?.id || 'create',
    })
    setHud({
      toolLabel: 'Selecionar',
      modeLabel: `${presentation.publicName} / Canvas`,
      hint: 'Selecione um elemento para editar ou abra uma ferramenta da barra lateral.',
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
        Ferr.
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
        <div className="mt-1 text-[9px] uppercase tracking-[0.18em] text-slate-400">hybrid ux</div>
      </div>
    </div>
  )
}
