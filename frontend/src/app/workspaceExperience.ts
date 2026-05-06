import type { ModuleType } from '@/types'
import type {
  WorkspaceInteractionState,
  WorkspaceWorkflowMode,
} from '@/state/workspaceShellStore'
import { resolveWorkspaceActionIntent } from './workspaceTooling'

export interface WorkspaceChromeProfile {
  immersive: boolean
  showSidebar: boolean
  showProperties: boolean
  showConsole: boolean
  compactRibbon: boolean
  canvasDominant: boolean
}

const PIXEL_LOCKED_SHELL_MODULES = new Set<ModuleType>([
  'vesta',
  'vulcano',
  'structural',
  'jupiter',
  'electrical',
  'netuno',
  'hydraulic',
  'lares',
  'interior',
  'naiade',
  'stadium',
  'flora',
  'topos',
  'urban',
  'saturno',
  'mercurio',
  'apolo',
  'apollo',
  'ai',
  'minerva',
])

function normalizeToolLabel(value?: string | null): string {
  return String(value || '').trim().toLowerCase()
}

export function resolveWorkflowMode(moduleId: ModuleType): WorkspaceWorkflowMode {
  if (moduleId === 'vulcano' || moduleId === 'structural') {
    return 'structural'
  }
  if (moduleId === 'jupiter' || moduleId === 'electrical' || moduleId === 'apolo' || moduleId === 'apollo') {
    return 'electrical'
  }
  if (moduleId === 'netuno' || moduleId === 'hydraulic') {
    return 'hydraulic'
  }
  if (moduleId === 'saturno') {
    return 'budget'
  }
  if (moduleId === 'mercurio' || moduleId === 'catalog') {
    return 'documentation'
  }
  if (['vesta', 'lares', 'naiade', 'stadium', 'topos', 'urban', 'flora'].includes(moduleId)) {
    return 'modeling'
  }
  return 'project'
}

export function prefersPixelLockedShell(moduleId: ModuleType): boolean {
  return PIXEL_LOCKED_SHELL_MODULES.has(moduleId)
}

export function isDrawingState(interactionState: WorkspaceInteractionState): boolean {
  return interactionState === 'drawing'
}

export function toolRequiresConfiguration(params: {
  activeModule: ModuleType
  activeRibbonAction?: string
  interactionState: WorkspaceInteractionState
  editMode?: string
}): boolean {
  if (params.interactionState === 'tool_selected' || params.interactionState === 'drawing') {
    return true
  }

  const intent = resolveWorkspaceActionIntent(params.activeRibbonAction)
  if (intent === 'draw' || intent === 'measure' || intent === 'edit') {
    return true
  }

  const normalizedEditMode = normalizeToolLabel(params.editMode)
  if (normalizedEditMode === 'wall') {
    return true
  }

  return false
}

export function resolveChromeProfile(params: {
  activeModule: ModuleType
  showSidebar: boolean
  showProperties: boolean
  showConsole: boolean
  focusMode: boolean
  interactionState: WorkspaceInteractionState
  hasSelectionContext: boolean
  activeRibbonAction?: string
  editMode?: string
}): WorkspaceChromeProfile {
  if (params.activeModule === 'hub') {
    return {
      immersive: false,
      showSidebar: params.showSidebar,
      showProperties: false,
      showConsole: false,
      compactRibbon: true,
      canvasDominant: false,
    }
  }

  if (params.focusMode) {
    return {
      immersive: true,
      showSidebar: false,
      showProperties: false,
      showConsole: false,
      compactRibbon: true,
      canvasDominant: true,
    }
  }

  const drawing = isDrawingState(params.interactionState)
  const editing = params.interactionState === 'editing'
  const activeInteraction = params.interactionState !== 'idle'
  const contextualProperties =
    params.hasSelectionContext ||
    toolRequiresConfiguration({
      activeModule: params.activeModule,
      activeRibbonAction: params.activeRibbonAction,
      interactionState: params.interactionState,
      editMode: params.editMode,
    })
  const immersive = activeInteraction

  return {
    immersive,
    showSidebar: activeInteraction ? false : params.showSidebar,
    showProperties: drawing || editing ? false : params.showProperties && contextualProperties,
    showConsole: params.showConsole && !activeInteraction && !drawing,
    compactRibbon: true,
    canvasDominant: true,
  }
}
