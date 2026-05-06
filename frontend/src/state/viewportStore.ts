import { create } from 'zustand'
import type { WorkspaceViewKind } from '@/types'

export type ProjectViewType = 'plan' | '3d'
export type Vector3Tuple = [number, number, number]

export interface ViewState {
  viewType: ProjectViewType
  levelId: string
  zoom: number
  panX: number
  panY: number
}

export interface BimLevel {
  id: string
  name: string
  elevation: number
  elevation_m: number
}

export interface BimView {
  id: string
  name: string
  kind: WorkspaceViewKind
  viewType: 'floor_plan' | '3d' | 'section' | 'elevation'
  levelId: string | null
  sectionBox?: boolean
  scaleLabel?: string
  marker?: {
    kind: 'section' | 'elevation'
    axis?: 'horizontal' | 'vertical'
    direction?: 'north' | 'south' | 'east' | 'west'
    label: string
  }
}

export interface ViewportCameraState {
  position: Vector3Tuple
  target: Vector3Tuple
}

export interface ViewportState {
  zoom: number
  panX: number
  panY: number
  viewType: ProjectViewType
  levelId: string
  hasPlanTransform: boolean
  hasCameraTransform: boolean
  camera: ViewportCameraState
  setViewport: (viewport: Partial<Pick<ViewportState, 'zoom' | 'panX' | 'panY' | 'viewType' | 'levelId'>>) => void
  setPlanTransform: (transform: { scale: number; translateX: number; translateY: number }) => void
  setViewType: (viewType: ProjectViewType) => void
  setLevelId: (levelId: string) => void
  setCamera: (camera: Partial<ViewportCameraState>) => void
  setIsoCameraForElements: (elements: any[]) => void
  resetViewport: () => void
}

export const DEFAULT_BIM_LEVELS: BimLevel[] = [
  { id: 'level_-1', name: 'Fundacao', elevation: -0.3, elevation_m: -0.3 },
  { id: 'level_0', name: 'Terreo', elevation: 0, elevation_m: 0 },
  { id: 'level_1', name: 'Pavimento Superior', elevation: 3, elevation_m: 3 },
]

export const DEFAULT_BIM_VIEWS: BimView[] = [
  {
    id: 'view_plan_level_0',
    name: 'Planta Terreo',
    kind: 'floor_plan',
    viewType: 'floor_plan',
    levelId: 'level_0',
    scaleLabel: '1:100',
  },
  {
    id: 'view_plan_level_1',
    name: 'Planta Pav Superior',
    kind: 'floor_plan',
    viewType: 'floor_plan',
    levelId: 'level_1',
    scaleLabel: '1:100',
  },
  {
    id: 'view_section_AA',
    name: 'Corte A-A',
    kind: 'section',
    viewType: 'section',
    levelId: 'level_0',
    sectionBox: true,
    scaleLabel: '1:50',
    marker: { kind: 'section', axis: 'horizontal', label: 'A-A' },
  },
  {
    id: 'view_section_BB',
    name: 'Corte B-B',
    kind: 'section',
    viewType: 'section',
    levelId: 'level_0',
    sectionBox: true,
    scaleLabel: '1:50',
    marker: { kind: 'section', axis: 'vertical', label: 'B-B' },
  },
  {
    id: 'view_elevation_north',
    name: 'Fachada Norte',
    kind: 'elevation',
    viewType: 'elevation',
    levelId: 'level_0',
    scaleLabel: '1:50',
    marker: { kind: 'elevation', direction: 'north', label: 'N' },
  },
  {
    id: 'view_elevation_south',
    name: 'Fachada Sul',
    kind: 'elevation',
    viewType: 'elevation',
    levelId: 'level_0',
    scaleLabel: '1:50',
    marker: { kind: 'elevation', direction: 'south', label: 'S' },
  },
  {
    id: 'view_elevation_east',
    name: 'Fachada Leste',
    kind: 'elevation',
    viewType: 'elevation',
    levelId: 'level_0',
    scaleLabel: '1:50',
    marker: { kind: 'elevation', direction: 'east', label: 'L' },
  },
  {
    id: 'view_elevation_west',
    name: 'Fachada Oeste',
    kind: 'elevation',
    viewType: 'elevation',
    levelId: 'level_0',
    scaleLabel: '1:50',
    marker: { kind: 'elevation', direction: 'west', label: 'O' },
  },
  {
    id: 'view_3d_iso',
    name: 'Vista 3D',
    kind: '3d',
    viewType: '3d',
    levelId: null,
    scaleLabel: '1:100',
  },
]

export const ISO_DEFAULT_CAMERA: ViewportCameraState = {
  position: [10, 10, 10],
  target: [0, 0, 0],
}

function sceneElementBounds(elements: any[]) {
  const points: Vector3Tuple[] = []
  elements.forEach((element) => {
    const position = Array.isArray(element?.geometry?.position) ? element.geometry.position : [0, 0, 0]
    const scale = Array.isArray(element?.geometry?.scale) ? element.geometry.scale : [1, 1, 1]
    const x = Number(position[0] ?? 0)
    const y = Number(position[1] ?? 0)
    const z = Number(position[2] ?? 0)
    const sx = Math.max(0.1, Math.abs(Number(scale[0] ?? 1)))
    const sy = Math.max(0.1, Math.abs(Number(scale[1] ?? 1)))
    const sz = Math.max(0.1, Math.abs(Number(scale[2] ?? 1)))
    points.push([x - sx * 0.5, y - sy * 0.5, z - sz * 0.5])
    points.push([x + sx * 0.5, y + sy * 0.5, z + sz * 0.5])
  })
  if (!points.length) {
    return {
      center: ISO_DEFAULT_CAMERA.target,
      span: 8,
    }
  }
  const xs = points.map((point) => point[0])
  const ys = points.map((point) => point[1])
  const zs = points.map((point) => point[2])
  const minX = Math.min(...xs)
  const maxX = Math.max(...xs)
  const minY = Math.min(...ys)
  const maxY = Math.max(...ys)
  const minZ = Math.min(...zs)
  const maxZ = Math.max(...zs)
  return {
    center: [
      (minX + maxX) * 0.5,
      (minY + maxY) * 0.5,
      (minZ + maxZ) * 0.5,
    ] as Vector3Tuple,
    span: Math.max(maxX - minX, maxY - minY, maxZ - minZ, 6),
  }
}

export function buildIsoCameraForElements(elements: any[]): ViewportCameraState {
  const { center, span } = sceneElementBounds(elements)
  const distance = Math.max(8, span * 1.35)
  return {
    position: [
      Number((center[0] + distance).toFixed(3)),
      Number((center[1] + distance).toFixed(3)),
      Number((center[2] + distance * 0.85).toFixed(3)),
    ],
    target: [
      Number(center[0].toFixed(3)),
      Number(center[1].toFixed(3)),
      Number(center[2].toFixed(3)),
    ],
  }
}

export function normalizeBimLevelId(levelId?: unknown): string {
  const value = String(levelId || '').trim()
  if (!value) return 'level_0'
  const normalized = value
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
  if (normalized === 'l-1' || normalized === 'level-1' || normalized === 'level_-1' || normalized === 'fundacao' || normalized === 'foundation') {
    return 'level_-1'
  }
  if (normalized === 'l0' || normalized === 'level0' || normalized === 'terreo' || normalized === 'pavimento terreo') {
    return 'level_0'
  }
  if (normalized === 'l1' || normalized === 'level1' || normalized === 'superior' || normalized === 'pavimento superior' || normalized === 'pav 1') {
    return 'level_1'
  }
  return value
}

export const useViewportStore = create<ViewportState>()((set) => ({
  zoom: 72,
  panX: 540,
  panY: 360,
  viewType: 'plan',
  levelId: 'level_0',
  hasPlanTransform: false,
  hasCameraTransform: false,
  camera: ISO_DEFAULT_CAMERA,
  setViewport: (viewport) =>
    set((state) => ({
      ...viewport,
      levelId: viewport.levelId ? normalizeBimLevelId(viewport.levelId) : state.levelId,
    })),
  setPlanTransform: (transform) =>
    set({
      zoom: Number(transform.scale || 72),
      panX: Number(transform.translateX || 540),
      panY: Number(transform.translateY || 360),
      hasPlanTransform: true,
    }),
  setViewType: (viewType) => set({ viewType }),
  setLevelId: (levelId) => set({ levelId: normalizeBimLevelId(levelId) }),
  setCamera: (camera) =>
    set((state) => ({
      hasCameraTransform: true,
      camera: {
        position: camera.position ?? state.camera.position,
        target: camera.target ?? state.camera.target,
      },
    })),
  setIsoCameraForElements: (elements) => set({ camera: buildIsoCameraForElements(elements), hasCameraTransform: true }),
  resetViewport: () =>
    set({
      zoom: 72,
      panX: 540,
      panY: 360,
      viewType: 'plan',
      levelId: 'level_0',
      hasPlanTransform: false,
      hasCameraTransform: false,
      camera: ISO_DEFAULT_CAMERA,
    }),
}))
