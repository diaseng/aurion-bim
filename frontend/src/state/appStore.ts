import { create } from 'zustand'
import { subscribeWithSelector } from 'zustand/middleware'
import { isPublicDemoMode } from '@/app/publicDemoMode'
import { DEFAULT_BIM_VIEWS, ISO_DEFAULT_CAMERA } from '@/state/viewportStore'
import type {
  AppState,
  Project,
  User,
  Tenant,
  BIMElement,
  ViewMode,
  EditMode,
  CameraState,
  ModuleType,
  WorkspaceViewDescriptor,
  WorkspaceViewKind,
  CatalogAuthoringSelection,
} from '@/types'

interface AppStore extends AppState {
  // Actions
  setProject: (project: Project | undefined) => void
  setUser: (user: User | undefined) => void
  setTenant: (tenant: Tenant | undefined) => void

  // Selection
  selectElements: (elementIds: string[]) => void
  addToSelection: (elementId: string) => void
  removeFromSelection: (elementId: string) => void
  clearSelection: () => void

  // View/Edit modes
  setViewMode: (mode: ViewMode) => void
  setEditMode: (mode: EditMode) => void
  setWorkspaceViews: (views: WorkspaceViewDescriptor[]) => void
  setActiveWorkspaceView: (payload: {
    id: string
    kind: WorkspaceViewKind
    name?: string
    levelId?: string | null
    source?: WorkspaceViewDescriptor['source']
    sectionBox?: boolean
    scaleLabel?: string
  }) => void
  setActiveWorkspaceViewKind: (kind: WorkspaceViewKind) => void
  setWorkspaceScale: (label: string, ratio: number) => void
  setCatalogAuthoringSelection: (selection: CatalogAuthoringSelection | null) => void

  // Camera
  setCamera: (camera: Partial<CameraState>) => void
  fitToView: (elements?: BIMElement[]) => void

  // Settings
  toggleGrid: () => void
  toggleSnapToGrid: () => void
  toggleSnapToVertices: () => void

  // Modules
  setActiveModule: (module: ModuleType) => void
  resetForPublicDemo: () => void
}

const DEFAULT_WORKSPACE_VIEWS: WorkspaceViewDescriptor[] = [
  ...DEFAULT_BIM_VIEWS.map((view) => ({
    id: view.id,
    name: view.name,
    kind: view.kind,
    levelId: view.levelId,
    source: 'default' as const,
    sectionBox: Boolean(view.sectionBox),
    scaleLabel: view.scaleLabel,
  })),
]

function normalizedViewMode(kind: WorkspaceViewKind): ViewMode {
  return kind === '3d' ? '3d' : '2d'
}

function dedupeWorkspaceViews(
  views: WorkspaceViewDescriptor[],
  activeView: {
    id: string
    kind: WorkspaceViewKind
    name?: string
    levelId?: string | null
    source?: WorkspaceViewDescriptor['source']
    sectionBox?: boolean
    scaleLabel?: string
  }
): WorkspaceViewDescriptor[] {
  const next = [...views]
  const existingIndex = next.findIndex((item) => item.id === activeView.id)
  const normalizedActiveView: WorkspaceViewDescriptor = {
    id: activeView.id,
    name: activeView.name || next[existingIndex]?.name || 'View',
    kind: activeView.kind,
    levelId: activeView.levelId ?? next[existingIndex]?.levelId ?? null,
    source: activeView.source ?? next[existingIndex]?.source ?? 'module',
    sectionBox: activeView.sectionBox ?? next[existingIndex]?.sectionBox ?? false,
    scaleLabel: activeView.scaleLabel ?? next[existingIndex]?.scaleLabel,
  }
  if (existingIndex >= 0) {
    next[existingIndex] = normalizedActiveView
    return next
  }
  return [...next, normalizedActiveView]
}

const publicDemoInitial = isPublicDemoMode()

const initialState: AppState = {
  activeModule: publicDemoInitial ? 'vesta' : 'hub',
  selectedElements: [],
  viewMode: '2d',
  editMode: 'select',
  camera: {
    position: ISO_DEFAULT_CAMERA.position,
    target: ISO_DEFAULT_CAMERA.target,
    zoom: 1
  },
  showGrid: true,
  snapToGrid: true,
  snapToVertices: true,
  workspaceViews: DEFAULT_WORKSPACE_VIEWS,
  activeWorkspaceViewId: 'view_plan_level_0',
  activeWorkspaceViewKind: 'floor_plan',
  activeScaleLabel: '1:100',
  activeScaleRatio: 100,
  catalogAuthoringSelection: null,
}

const publicDemoCleanState: AppState = {
  activeModule: 'vesta',
  currentProject: undefined,
  currentUser: undefined,
  currentTenant: undefined,
  selectedElements: [],
  viewMode: '2d',
  editMode: 'select',
  camera: {
    position: ISO_DEFAULT_CAMERA.position,
    target: ISO_DEFAULT_CAMERA.target,
    zoom: 1,
  },
  showGrid: true,
  snapToGrid: true,
  snapToVertices: true,
  workspaceViews: DEFAULT_WORKSPACE_VIEWS,
  activeWorkspaceViewId: 'view_plan_level_0',
  activeWorkspaceViewKind: 'floor_plan',
  activeScaleLabel: '1:100',
  activeScaleRatio: 100,
  catalogAuthoringSelection: null,
}

export const useAppStore = create<AppStore>()(
  subscribeWithSelector((set, get) => ({
    ...initialState,

    setProject: (project) => set({ currentProject: project }),
    setUser: (user) => set({ currentUser: user }),
    setTenant: (tenant) => set({ currentTenant: tenant }),

    selectElements: (elementIds) => set({ selectedElements: elementIds }),
    addToSelection: (elementId) => {
      const { selectedElements } = get()
      if (!selectedElements.includes(elementId)) {
        set({ selectedElements: [...selectedElements, elementId] })
      }
    },
    removeFromSelection: (elementId) => {
      const { selectedElements } = get()
      set({ selectedElements: selectedElements.filter(id => id !== elementId) })
    },
    clearSelection: () => set({ selectedElements: [] }),

    setViewMode: (viewMode) =>
      set((state) => ({
        viewMode,
        activeWorkspaceViewKind: viewMode === '3d' ? '3d' : state.activeWorkspaceViewKind === '3d' ? 'floor_plan' : state.activeWorkspaceViewKind,
      })),
    setEditMode: (editMode) => set({ editMode }),
    setWorkspaceViews: (views) =>
      set((state) => {
        const nextViews = views.length ? views : DEFAULT_WORKSPACE_VIEWS
        const activeView =
          nextViews.find((item) => item.id === state.activeWorkspaceViewId) ||
          nextViews.find((item) => item.kind === state.activeWorkspaceViewKind) ||
          nextViews[0]

        return {
          workspaceViews: nextViews,
          activeWorkspaceViewId: activeView?.id || state.activeWorkspaceViewId,
          activeWorkspaceViewKind: activeView?.kind || state.activeWorkspaceViewKind,
          viewMode: activeView ? normalizedViewMode(activeView.kind) : state.viewMode,
        }
      }),
    setActiveWorkspaceView: (payload) =>
      set((state) => ({
        workspaceViews: dedupeWorkspaceViews(state.workspaceViews, payload),
        activeWorkspaceViewId: payload.id,
        activeWorkspaceViewKind: payload.kind,
        viewMode: normalizedViewMode(payload.kind),
      })),
    setActiveWorkspaceViewKind: (kind) =>
      set((state) => {
        const nextView =
          state.workspaceViews.find((item) => item.kind === kind) ||
          state.workspaceViews.find((item) => item.kind === (kind === '3d' ? '3d' : 'floor_plan')) ||
          state.workspaceViews[0]

        return {
          activeWorkspaceViewId: nextView?.id || state.activeWorkspaceViewId,
          activeWorkspaceViewKind: nextView?.kind || kind,
          viewMode: normalizedViewMode(kind),
        }
      }),
    setWorkspaceScale: (label, ratio) =>
      set({
        activeScaleLabel: label,
        activeScaleRatio: ratio,
      }),
    setCatalogAuthoringSelection: (catalogAuthoringSelection) => set({ catalogAuthoringSelection }),

    setCamera: (camera) => {
      const currentCamera = get().camera
      set({ camera: { ...currentCamera, ...camera } })
    },

    fitToView: (elements) => {
      // Calculate bounding box and fit camera
      if (!elements || elements.length === 0) {
        set({
          camera: {
            position: [10, 10, 10],
            target: [0, 0, 0],
            zoom: 1
          }
        })
        return
      }

      // Simple bounding box calculation
      let minX = Infinity, minY = Infinity, minZ = Infinity
      let maxX = -Infinity, maxY = -Infinity, maxZ = -Infinity

      elements.forEach(element => {
        const [x, y, z] = element.geometry.position
        minX = Math.min(minX, x)
        minY = Math.min(minY, y)
        minZ = Math.min(minZ, z)
        maxX = Math.max(maxX, x)
        maxY = Math.max(maxY, y)
        maxZ = Math.max(maxZ, z)
      })

      const centerX = (minX + maxX) / 2
      const centerY = (minY + maxY) / 2
      const centerZ = (minZ + maxZ) / 2

      const distance = Math.max(maxX - minX, maxY - minY, maxZ - minZ) * 1.5

      set({
        camera: {
          position: [centerX + distance, centerY + distance, centerZ + distance],
          target: [centerX, centerY, centerZ],
          zoom: 1
        }
      })
    },

    toggleGrid: () => set((state) => ({ showGrid: !state.showGrid })),
    toggleSnapToGrid: () => set((state) => ({ snapToGrid: !state.snapToGrid })),
    toggleSnapToVertices: () => set((state) => ({ snapToVertices: !state.snapToVertices })),

    setActiveModule: (module) =>
      set((state) => {
        return {
          activeModule: module,
          selectedElements: [],
          viewMode: state.viewMode,
          activeWorkspaceViewId: state.activeWorkspaceViewId,
          activeWorkspaceViewKind: state.activeWorkspaceViewKind,
          editMode: 'select',
          catalogAuthoringSelection:
            state.catalogAuthoringSelection?.moduleId === module
              ? state.catalogAuthoringSelection
              : null,
        }
      }),
    resetForPublicDemo: () => set({ ...publicDemoCleanState })
  }))
)
