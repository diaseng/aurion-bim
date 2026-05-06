import type { ModulePresentation, RibbonSection } from '@/app/modulePresentation'
import type { WorkspaceInteractionState } from '@/state/workspaceShellStore'
import type { EditMode, ViewMode, WorkspaceViewKind } from '@/types'
import {
  resolveWorkspaceActionIntent,
  type WorkspaceActionIntent,
} from './workspaceTooling'

interface WorkspaceActionMode {
  view?: ViewMode
  edit?: EditMode
  intent?: WorkspaceActionIntent
}

interface WorkspaceActionAppliers {
  setRibbonState: (payload: {
    activeRibbonAction?: string
    activeRibbonSection?: string
  }) => void
  setViewMode: (mode: ViewMode) => void
  setActiveWorkspaceViewKind: (kind: WorkspaceViewKind) => void
  setEditMode: (mode: EditMode) => void
  setHud: (payload: {
    toolLabel?: string
    modeLabel?: string
    hint?: string | null
    constraint?: string | null
  }) => void
  setInteractionState: (state: WorkspaceInteractionState) => void
}

export function actionToUiMode(action: string): WorkspaceActionMode {
  const normalized = action.toLowerCase()
  if (normalized === 'select' || normalized === 'selecionar') {
    return { edit: 'select', intent: 'idle' }
  }
  if (normalized === '2d' || normalized.includes('2d')) {
    return { view: '2d', intent: 'idle' }
  }
  if (normalized === '3d' || normalized.includes('3d')) {
    return { view: '3d', intent: 'idle' }
  }
  if (normalized.includes('plan') || normalized.includes('planta')) {
    return { view: '2d', intent: 'idle' }
  }
  if (normalized.includes('section') || normalized.includes('corte')) {
    return { view: '2d', intent: 'idle' }
  }
  if (normalized.includes('elevation') || normalized.includes('fachada')) {
    return { view: '2d', intent: 'idle' }
  }
  if (normalized.includes('parede') || normalized.includes('wall') || normalized.includes('porta') || normalized.includes('door') || normalized.includes('janela') || normalized.includes('window')) {
    return {
      edit: normalized.includes('parede') || normalized.includes('wall') ? 'wall' : 'select',
      intent: 'draw',
    }
  }
  if (normalized.includes('piso') || normalized.includes('floor')) {
    return { edit: 'floor', intent: 'draw' }
  }
  if (normalized.includes('laje') || normalized.includes('slab')) {
    return { edit: 'slab', intent: 'draw' }
  }
  if (normalized.includes('forro') || normalized.includes('ceiling')) {
    return { edit: 'ceiling', intent: 'draw' }
  }
  if (normalized.includes('escada') || normalized.includes('stair')) {
    return { edit: 'stair', intent: 'draw' }
  }
  if (normalized.includes('telhado') || normalized.includes('roof') || normalized.includes('cobertura')) {
    return { edit: 'select', intent: 'draw' }
  }
  if (normalized.includes('cota') || normalized.includes('measure') || normalized.includes('ruler')) {
    return { edit: 'select', intent: 'measure' }
  }
  if (normalized.includes('mover') || normalized.includes('move')) {
    return { edit: 'move', intent: 'edit' }
  }
  if (normalized.includes('rotacionar') || normalized.includes('rotate') || normalized.startsWith('rot')) {
    return { edit: 'rotate', intent: 'edit' }
  }
  if (normalized.includes('scale')) {
    return { edit: 'scale', intent: 'edit' }
  }
  const inferredIntent = resolveWorkspaceActionIntent(normalized)
  if (inferredIntent === 'draw') {
    return { edit: 'select', intent: 'draw' }
  }
  if (inferredIntent === 'measure') {
    return { edit: 'select', intent: 'measure' }
  }
  if (inferredIntent === 'edit') {
    return { edit: 'move', intent: 'edit' }
  }
  if (inferredIntent === 'inspect') {
    return { edit: 'select', intent: 'inspect' }
  }
  return { edit: 'select', intent: 'idle' }
}

export function actionToWorkspaceViewKind(action: string): WorkspaceViewKind | null {
  const normalized = action.toLowerCase()
  if (normalized === '3d' || normalized.includes('3d')) return '3d'
  if (normalized.includes('section') || normalized.includes('corte')) return 'section'
  if (normalized.includes('elevation') || normalized.includes('fachada')) return 'elevation'
  if (normalized.includes('plan') || normalized.includes('planta') || normalized === '2d' || normalized.includes('2d')) {
    return 'floor_plan'
  }
  return null
}

export function normalizeActionTestId(action: string): string {
  return action.toLowerCase().replace(/\s+/g, '-')
}

function resolveInteractionState(mode: WorkspaceActionMode): WorkspaceInteractionState {
  if (mode.intent === 'draw' || mode.intent === 'measure') {
    return 'tool_selected'
  }
  if (mode.intent === 'edit') {
    return 'editing'
  }
  if (mode.intent === 'inspect') {
    return 'inspecting'
  }
  return 'idle'
}

export function applyWorkspaceRibbonAction(
  action: string,
  section: RibbonSection,
  presentation: ModulePresentation,
  appliers: WorkspaceActionAppliers
): void {
  const nextMode = actionToUiMode(action)
  const nextWorkspaceViewKind = actionToWorkspaceViewKind(action)
  appliers.setRibbonState({
    activeRibbonAction: action,
    activeRibbonSection: section.id,
  })
  if (nextMode.view) {
    appliers.setViewMode(nextMode.view)
  }
  if (nextWorkspaceViewKind) {
    appliers.setActiveWorkspaceViewKind(nextWorkspaceViewKind)
  }
  if (nextMode.edit) {
    appliers.setEditMode(nextMode.edit)
  }
  appliers.setHud({
    toolLabel: action,
    modeLabel: `${presentation.publicName} / ${section.label}`,
    hint: `${presentation.publicSubtitle}: ${action}`,
    constraint: null,
  })
  appliers.setInteractionState(resolveInteractionState(nextMode))
}
