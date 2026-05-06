import { create } from 'zustand'

export type WorkspaceFieldTone = 'neutral' | 'info' | 'ready' | 'attention'
export type WorkspaceWorkflowMode =
  | 'project'
  | 'modeling'
  | 'structural'
  | 'electrical'
  | 'hydraulic'
  | 'budget'
  | 'documentation'
export type WorkspaceInteractionState = 'idle' | 'tool_selected' | 'drawing' | 'editing' | 'inspecting'

export interface WorkspaceSelectionField {
  label: string
  value: string
  tone?: WorkspaceFieldTone
}

export interface WorkspaceSelectionSummary {
  title: string
  subtitle?: string
  badges?: string[]
  fields: WorkspaceSelectionField[]
}

export interface WorkspaceHudState {
  toolLabel: string
  modeLabel: string
  measurement: string | null
  constraint: string | null
  snap: string | null
  hint: string | null
}

export interface WorkspaceEntryTransition {
  active: boolean
  label: string
  detail: string
  targetModule?: string
}

function sameHud(left: WorkspaceHudState, right: WorkspaceHudState): boolean {
  return (
    left.toolLabel === right.toolLabel &&
    left.modeLabel === right.modeLabel &&
    left.measurement === right.measurement &&
    left.constraint === right.constraint &&
    left.snap === right.snap &&
    left.hint === right.hint
  )
}

function sameSelectionSummary(left: WorkspaceSelectionSummary | null, right: WorkspaceSelectionSummary | null): boolean {
  if (left === right) {
    return true
  }
  if (!left || !right) {
    return false
  }
  if (left.title !== right.title || left.subtitle !== right.subtitle) {
    return false
  }
  const leftBadges = left.badges ?? []
  const rightBadges = right.badges ?? []
  if (leftBadges.length !== rightBadges.length || leftBadges.some((badge, index) => badge !== rightBadges[index])) {
    return false
  }
  if (left.fields.length !== right.fields.length) {
    return false
  }
  return left.fields.every((field, index) => {
    const other = right.fields[index]
    return field.label === other.label && field.value === other.value && field.tone === other.tone
  })
}

interface WorkspaceShellState {
  activeRibbonAction: string
  activeRibbonSection: string
  workflowMode: WorkspaceWorkflowMode
  interactionState: WorkspaceInteractionState
  focusMode: boolean
  hud: WorkspaceHudState
  entryTransition: WorkspaceEntryTransition
  selectionSummary: WorkspaceSelectionSummary | null
  setRibbonState: (payload: Partial<Pick<WorkspaceShellState, 'activeRibbonAction' | 'activeRibbonSection'>>) => void
  setWorkflowMode: (workflowMode: WorkspaceWorkflowMode) => void
  setInteractionState: (interactionState: WorkspaceInteractionState) => void
  setFocusMode: (focusMode: boolean) => void
  setHud: (payload: Partial<WorkspaceHudState>) => void
  startEntryTransition: (payload: Omit<WorkspaceEntryTransition, 'active'>) => void
  completeEntryTransition: () => void
  setSelectionSummary: (summary: WorkspaceSelectionSummary | null) => void
  resetModuleContext: (defaults?: {
    action?: string
    section?: string
    tool?: string
    mode?: string
    hint?: string
  }) => void
}

const DEFAULT_HUD: WorkspaceHudState = {
  toolLabel: 'Selecionar',
  modeLabel: 'idle',
  measurement: null,
  constraint: null,
  snap: null,
  hint: 'Selecione uma ferramenta para iniciar.',
}

export const useWorkspaceShellStore = create<WorkspaceShellState>((set, get) => ({
  activeRibbonAction: 'Selecionar',
  activeRibbonSection: 'create',
  workflowMode: 'project',
  interactionState: 'idle',
  focusMode: false,
  hud: DEFAULT_HUD,
  entryTransition: {
    active: false,
    label: '',
    detail: '',
  },
  selectionSummary: null,
  setRibbonState: (payload) =>
    set((state) => ({
      activeRibbonAction: payload.activeRibbonAction ?? state.activeRibbonAction,
      activeRibbonSection: payload.activeRibbonSection ?? state.activeRibbonSection,
    })),
  setWorkflowMode: (workflowMode) => {
    if (get().workflowMode !== workflowMode) {
      set({ workflowMode })
    }
  },
  setInteractionState: (interactionState) => {
    if (get().interactionState !== interactionState) {
      set({ interactionState })
    }
  },
  setFocusMode: (focusMode) => {
    if (get().focusMode !== focusMode) {
      set({ focusMode })
    }
  },
  setHud: (payload) => {
    const current = get().hud
    const hud = {
      ...current,
        ...payload,
    }
    if (!sameHud(current, hud)) {
      set({ hud })
    }
  },
  startEntryTransition: (payload) =>
    set({
      entryTransition: {
        active: true,
        label: payload.label,
        detail: payload.detail,
        targetModule: payload.targetModule,
      },
    }),
  completeEntryTransition: () =>
    set({
      entryTransition: {
        active: false,
        label: '',
        detail: '',
      },
    }),
  setSelectionSummary: (selectionSummary) => {
    if (!sameSelectionSummary(get().selectionSummary, selectionSummary)) {
      set({ selectionSummary })
    }
  },
  resetModuleContext: (defaults) =>
    set({
      activeRibbonAction: defaults?.action ?? 'Selecionar',
      activeRibbonSection: defaults?.section ?? 'create',
      interactionState: 'idle',
      hud: {
        toolLabel: defaults?.tool ?? 'Selecionar',
        modeLabel: defaults?.mode ?? 'idle',
        measurement: null,
        constraint: null,
        snap: null,
        hint: defaults?.hint ?? 'Selecione uma ferramenta para iniciar.',
      },
      selectionSummary: null,
    }),
}))
