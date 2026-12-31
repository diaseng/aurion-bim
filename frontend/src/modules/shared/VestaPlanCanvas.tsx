import React from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'
import {
  Copy,
  Crosshair,
  DoorOpen,
  Grid3X3,
  House,
  Layers,
  LocateFixed,
  Lock,
  MousePointer2,
  Move,
  PanelTop,
  Redo2,
  RotateCw,
  Ruler,
  ScanSearch,
  Scissors,
  Square,
  Trash2,
  Undo2,
} from 'lucide-react'
import { apiClient } from '@/api/client'
import { ProjectBrowser, type ProjectBrowserSection } from '@/components/layout/ProjectBrowser'
import type { CatalogAuthoringSelection } from '@/types'
import { generateCatalogPlaceholderDataUri, resolveCatalogPreviewImageSrc } from '@/modules/catalog/catalogAssetFallback'
import { useAppStore } from '@/state/appStore'
import { getProjectDocumentationPackage, useProjectStore } from '@/state/projectStore'
import { DEFAULT_BIM_LEVELS, DEFAULT_BIM_VIEWS, normalizeBimLevelId, useViewportStore } from '@/state/viewportStore'
import { useWorkspaceShellStore } from '@/state/workspaceShellStore'
import { isWorkspaceEditingAction } from '@/app/workspaceTooling'
import { isPublicDemoMode } from '@/app/publicDemoMode'
import { type ViewportBounds, type ViewportTransform, useViewportManager, viewportBoundsFromCorners } from './viewportManager'
import { resolveAbntPlanWallStrokeStyle } from './abntPlanRenderer'
import { generateFloorFromWalls, generateRoofFromWalls, snapVestaPoint } from './vestaParametricCore'

type CanvasTool = 'wall' | 'floor' | 'slab' | 'ceiling' | 'stair' | 'roof' | 'door' | 'window' | 'select' | 'move'
type HorizontalTool = 'floor' | 'slab' | 'ceiling' | 'roof'

interface WallLike {
  id: string
  x1: number
  y1: number
  x2: number
  y2: number
  level_id?: string
  height_m?: number
  thickness_m?: number
  base_offset_m?: number
  offset_m?: number
  material?: string
  family_id?: string
  family_type?: string
  family_name?: string
  display_name?: string
  ifc_class?: string
  sinapi_code?: string
  catalog?: Record<string, unknown> | null
}

interface PlanSurface {
  id: string
  type: 'floor' | 'slab' | 'ceiling'
  level_id?: string
  base_level_id?: string
  top_level_id?: string
  associated_level_id?: string
  polygon: Array<{ x: number; y: number }>
  thickness_m?: number
  height_m?: number
  properties: Record<string, any>
}

interface StairLike {
  id: string
  base_level_id?: string
  top_level_id?: string
  location: { x: number; y: number }
  width_m: number
  tread_m: number
  riser_m: number
  steps: number
  rotation_deg: number
  properties: Record<string, any>
}

interface RoofLike {
  id: string
  level_id?: string
  top_level_id?: string
  footprint: Array<{ x: number; y: number }>
  slope_ratio: number
  height_m: number
  material?: string
  properties: Record<string, any>
}

interface SnapPreview {
  screen: { x: number; y: number }
  world: { x: number; y: number }
  label: string
}

type CanvasHistoryResource = 'walls' | 'doors' | 'windows' | 'floors' | 'slabs' | 'ceilings' | 'stairs' | 'roofs'

type CanvasHistoryChange =
  | { kind: 'create'; resource: CanvasHistoryResource; item: Record<string, any> }
  | { kind: 'update'; resource: CanvasHistoryResource; before: Record<string, any>; after: Record<string, any> }
  | { kind: 'delete'; resource: CanvasHistoryResource; item: Record<string, any> }

interface CanvasHistoryEntry {
  id: string
  label: string
  changes: CanvasHistoryChange[]
}

interface PlanOpening {
  id: string
  type: 'door' | 'window'
  wall: WallLike
  width: number
  offset: number
  start: { x: number; y: number }
  end: { x: number; y: number }
  hinge: { x: number; y: number }
  swing: { x: number; y: number }
  properties: Record<string, unknown>
}

interface SelectionBoxState {
  startScreen: { x: number; y: number }
  currentScreen: { x: number; y: number }
  startWorld: { x: number; y: number }
  currentWorld: { x: number; y: number }
  additive: boolean
}

type DirectDragState =
  | {
      kind: 'wall-move' | 'wall-start' | 'wall-end'
      wallId: string
      origin: { x: number; y: number }
      snapped: { x: number; y: number }
      wall: WallLike
    }
  | {
      kind: 'opening'
      openingId: string
      openingType: 'door' | 'window'
      origin: { x: number; y: number }
      snapped: { x: number; y: number }
      opening: PlanOpening
    }

interface SolverRelationship {
  id: string
  type: string
  affected_elements: string[]
  satisfied: boolean
  priority?: number
  solve_order?: number
}

interface SolverConflict {
  kind: string
  elements: string[]
  constraint_ids: string[]
  message: string
}

interface SolverVisualizationLine {
  constraint_id: string
  type: string
  x1: number
  y1: number
  x2: number
  y2: number
}

interface SolverVisualizationAnchor {
  constraint_id: string
  element_id: string
  role: string
  x: number
  y: number
}

interface SolverVisualizationState {
  lines: SolverVisualizationLine[]
  anchors: SolverVisualizationAnchor[]
  dependency_edges: Array<{ source: string; target: string }>
}

interface SolverSuggestion {
  message: string
  preferred_action?: string
}

interface ViewItem {
  id: string
  name: string
  view_type: string
  level_id?: string | null
  isolate_element_ids?: string[]
  section_box?: boolean
  marker?: {
    kind: 'section' | 'elevation'
    axis?: 'horizontal' | 'vertical'
    direction?: 'north' | 'south' | 'east' | 'west'
    label: string
  } | null
}

interface SolverState {
  relationship_count: number
  relationships: SolverRelationship[]
  all_satisfied: boolean
  conflicts: SolverConflict[]
  unsatisfied_constraints: SolverRelationship[]
  confidence_score: number
  stability: 'stable' | 'unstable'
  applied_constraints: Array<{
    id: string
    type: string
    solve_order?: number
    affected_elements?: string[]
  }>
  suggested_resolution: SolverSuggestion[]
  visualization: SolverVisualizationState
  solve_order: string[]
  deterministic: boolean
  oscillation_detected: boolean
  active_view?: ViewItem | null
  active_view_id?: string | null
}

type ConstraintAction = 'horizontal' | 'vertical' | 'parallel' | 'perpendicular' | 'aligned' | 'offset' | 'lock' | 'equal' | 'coincident'

interface ConstraintPreviewState {
  relationship: ConstraintAction
  label: string
  lines: SolverVisualizationLine[]
  anchors: SolverVisualizationAnchor[]
}

interface VestaPlanCanvasProps {
  projectId?: string
  walls: any[]
  slabs?: any[]
  ceilings?: any[]
  stairs?: any[]
  roofs?: any[]
  levels?: any[]
  selectedElementId?: string | null
  activeHostWallId?: string | null
  sceneElements?: any[]
  clarityLockInitial?: boolean
  onArmCatalogWallSelection?: () => boolean
  onReload: () => Promise<void>
  onSelectElement: (element: any | null) => void
  onStatus: (message: string) => void
  onError: (message: string) => void
  onDebugLog?: (message: string, level?: 'info' | 'success' | 'warning' | 'error') => void
}

const GRID_STEP_M = 1
const HISTORY_LIMIT = 24
const SNAP_THRESHOLD_PX = 10
const MIN_WALL_SEGMENT_M = 0.05
const DEFAULT_VIEWPORT_BOUNDS: ViewportBounds = {
  minX: -6,
  minY: -4,
  maxX: 6,
  maxY: 4,
}

const DEFAULT_VESTA_VIEWS: ViewItem[] = DEFAULT_BIM_VIEWS.map((view) => ({
  id: view.id,
  name: view.name,
  view_type: view.viewType,
  level_id: view.levelId,
  section_box: Boolean(view.sectionBox),
  marker: view.marker ? { ...view.marker } : null,
}))

function mergeDefaultViews(views: ViewItem[]): ViewItem[] {
  const merged = new Map<string, ViewItem>()
  DEFAULT_VESTA_VIEWS.forEach((view) => merged.set(view.id, { ...view, marker: view.marker ? { ...view.marker } : null }))
  views.forEach((view) => {
    const id = String(view?.id || '').trim()
    if (id) {
      const current = merged.get(id)
      merged.set(id, { ...(current ?? {}), ...view, marker: view.marker ?? current?.marker ?? null })
    }
  })
  return Array.from(merged.values())
}

function normalizeWalls(walls: any[]): WallLike[] {
  return walls.map((wall) => {
    const start = Array.isArray(wall?.start)
      ? { x: wall.start[0], y: wall.start[1] }
      : wall?.start && typeof wall.start === 'object'
        ? wall.start
        : null
    const end = Array.isArray(wall?.end)
      ? { x: wall.end[0], y: wall.end[1] }
      : wall?.end && typeof wall.end === 'object'
        ? wall.end
        : null
    return {
      id: String(wall?.id || ''),
      x1: Number(wall?.x1 ?? start?.x ?? 0),
      y1: Number(wall?.y1 ?? start?.y ?? 0),
      x2: Number(wall?.x2 ?? end?.x ?? 0),
      y2: Number(wall?.y2 ?? end?.y ?? 0),
      level_id: normalizeBimLevelId(wall?.level_id ?? wall?.base_level_id ?? 'level_0'),
      height_m: Number(wall?.height_m ?? 2.8),
      thickness_m: Number(wall?.thickness_m ?? wall?.thickness ?? 0.15),
      base_offset_m: Number(wall?.base_offset_m ?? 0),
      offset_m: Number(wall?.offset_m ?? wall?.base_offset_m ?? 0),
      material: String(wall?.material || 'Concrete Block'),
      family_id: wall?.family_id ? String(wall.family_id) : undefined,
      family_type: wall?.family_type ? String(wall.family_type) : undefined,
      family_name: wall?.family_name ? String(wall.family_name) : undefined,
      display_name: wall?.display_name ? String(wall.display_name) : undefined,
      ifc_class: wall?.ifc_class ? String(wall.ifc_class) : undefined,
      sinapi_code: wall?.sinapi_code ? String(wall.sinapi_code) : undefined,
      catalog:
        wall?.catalog && typeof wall.catalog === 'object' && !Array.isArray(wall.catalog)
          ? (wall.catalog as Record<string, unknown>)
          : null,
    }
  })
}

function normalizeSurfaceItems(items: any[], fallbackType: 'floor' | 'slab' | 'ceiling'): PlanSurface[] {
  return items
    .map((item) => {
      const polygonSource = Array.isArray(item?.polygon) ? item.polygon : []
      const polygon = polygonSource
        .map((point: any) => ({
          x: Number(point?.[0] ?? point?.x ?? 0),
          y: Number(point?.[1] ?? point?.y ?? 0),
        }))
        .filter((point: { x: number; y: number }) => Number.isFinite(point.x) && Number.isFinite(point.y))
      if (polygon.length < 3) {
        return null
      }
      const kind = String(item?.element_kind || item?.predefined_type || fallbackType).toLowerCase()
      const type = fallbackType === 'ceiling' ? 'ceiling' : kind === 'floor' ? 'floor' : 'slab'
      return {
        id: String(item?.id || ''),
        type,
        level_id: String(item?.level_id || item?.base_level_id || 'level_0'),
        base_level_id: item?.base_level_id ? String(item.base_level_id) : undefined,
        top_level_id: item?.top_level_id ? String(item.top_level_id) : undefined,
        associated_level_id: item?.associated_level_id ? String(item.associated_level_id) : undefined,
        polygon,
        thickness_m: Number(item?.thickness_m ?? (type === 'ceiling' ? 0.04 : 0.12)),
        height_m: Number(item?.height_m ?? 0),
        properties: item,
      } satisfies PlanSurface
    })
    .filter(Boolean) as PlanSurface[]
}

function normalizeStairs(items: any[]): StairLike[] {
  return items.map((item) => {
    const location = Array.isArray(item?.location_xy) ? item.location_xy : [0, 0]
    return {
      id: String(item?.id || ''),
      base_level_id: String(item?.base_level_id || 'level_0'),
      top_level_id: item?.top_level_id ? String(item.top_level_id) : undefined,
      location: {
        x: Number(location[0] ?? 0),
        y: Number(location[1] ?? 0),
      },
      width_m: Number(item?.width_m ?? 1.2),
      tread_m: Number(item?.tread_m ?? 0.28),
      riser_m: Number(item?.riser_m ?? 0.175),
      steps: Number(item?.steps ?? 16),
      rotation_deg: Number(item?.rotation_deg ?? 0),
      properties: item,
    }
  })
}

function normalizeRoofs(items: any[]): RoofLike[] {
  return items
    .map((item) => {
      const footprintSource = Array.isArray(item?.footprint) ? item.footprint : Array.isArray(item?.polygon) ? item.polygon : []
      const footprint = footprintSource
        .map((point: any) => ({
          x: Number(point?.[0] ?? point?.x ?? 0),
          y: Number(point?.[1] ?? point?.y ?? 0),
        }))
        .filter((point: { x: number; y: number }) => Number.isFinite(point.x) && Number.isFinite(point.y))
      if (footprint.length < 3) {
        return null
      }
      return {
        id: String(item?.id || ''),
        level_id: normalizeBimLevelId(item?.level_id ?? item?.top_level_id ?? 'level_1'),
        top_level_id: normalizeBimLevelId(item?.top_level_id ?? item?.level_id ?? 'level_1'),
        footprint,
        slope_ratio: Number(item?.slope_ratio ?? item?.slope ?? 0.18),
        height_m: Number(item?.height_m ?? 1.2),
        material: item?.material ? String(item.material) : 'Clay Tile',
        properties: item,
      } satisfies RoofLike
    })
    .filter(Boolean) as RoofLike[]
}

function mergeRawItemsById(primary: any[] = [], fallback: any[] = []): any[] {
  const merged = new Map<string, any>()
  fallback.forEach((item) => {
    const id = String(item?.id || '')
    if (id) merged.set(id, item)
  })
  primary.forEach((item) => {
    const id = String(item?.id || '')
    if (id) merged.set(id, item)
  })
  return Array.from(merged.values())
}

function projectItemAsSceneElement(item: any, type: string) {
  return {
    ...item,
    id: String(item?.id || ''),
    type,
    name: String(item?.name || item?.display_name || item?.id || type),
    properties: item,
  }
}

function toRecord(value: unknown): Record<string, unknown> | null {
  if (!value || typeof value !== 'object' || Array.isArray(value)) {
    return null
  }
  return value as Record<string, unknown>
}

function firstTextValue(...values: unknown[]): string | null {
  for (const value of values) {
    if (typeof value === 'string' && value.trim()) {
      return value.trim()
    }
    if (typeof value === 'number' && Number.isFinite(value)) {
      return String(value)
    }
  }
  return null
}

function parseMetersInput(value: string): number {
  const normalized = String(value || '')
    .trim()
    .toLowerCase()
    .replace(/\s*m$/, '')
    .replace(',', '.')
  return Number(normalized)
}

function cloneHistoryItem<T extends Record<string, any>>(item: T): T {
  return JSON.parse(JSON.stringify(item)) as T
}

function itemId(item: Record<string, any>): string {
  return String(item?.id || '').trim()
}

function historyEndpoint(resource: CanvasHistoryResource): string {
  return `/vesta/${resource}`
}

function historyResourceLabel(resource: CanvasHistoryResource): string {
  if (resource === 'walls') return t('aurion.vplan_parede')
  if (resource === 'doors') return t('aurion.vplan_porta')
  if (resource === 'windows') return t('aurion.vplan_janela')
  if (resource === 'floors') return t('aurion.vplan_piso')
  if (resource === 'slabs') return t('aurion.vplan_laje')
  if (resource === 'ceilings') return t('aurion.vplan_forro')
  if (resource === 'roofs') return t('aurion.vplan_telhado')
  return t('aurion.vplan_escada')
}

function isWallCatalogSelection(selection: CatalogAuthoringSelection | null): boolean {
  if (!selection || selection.moduleId !== 'vesta') {
    return false
  }
  const category = String(selection.categoryLabel || '').toLowerCase()
  if (['wall', 'walls', 'parede', 'paredes'].includes(category)) {
    return true
  }
  const hint = `${selection.itemLabel} ${selection.familyLabel} ${selection.typeLabel}`.toLowerCase()
  return hint.includes('wall') || hint.includes('parede')
}

function catalogWallDefaults(selection: CatalogAuthoringSelection | null) {
  const catalog = toRecord(selection?.catalogSnapshot)
  return {
    heightM: typeof selection?.heightM === 'number' && Number.isFinite(selection.heightM) ? selection.heightM : 2.8,
    thicknessM:
      typeof selection?.thicknessM === 'number' && Number.isFinite(selection.thicknessM)
        ? selection.thicknessM
        : 0.15,
    material: firstTextValue(selection?.materialLabel, 'Concrete Block') || 'Concrete Block',
    familyId: firstTextValue(selection?.familyLabel, 'AURION_DEFAULT_WALL') || 'AURION_DEFAULT_WALL',
    familyType: firstTextValue(selection?.typeLabel, 'Parede Padrao 15cm') || 'Parede Padrao 15cm',
    displayName: firstTextValue(selection?.itemLabel, 'Parede padrao') || 'Parede padrao',
    ifcClass: firstTextValue(selection?.ifcClass, 'IfcWall') || 'IfcWall',
    sinapiCode: firstTextValue(selection?.sinapiCode) || '',
    catalog,
    lodLabel: firstTextValue(selection?.lodLabel, catalog?.lod, '300') || '300',
  }
}

function snapWorldPoint(
  point: { x: number; y: number },
  walls: WallLike[],
  gridStep = GRID_STEP_M,
  options: {
    contextPoint?: { x: number; y: number } | null
    alignmentPoints?: Array<{ x: number; y: number }>
    extraEndpoints?: Array<{ x: number; y: number }>
    tolerance?: number
  } = {}
) {
  return snapVestaPoint(point, walls, {
    gridStep,
    tolerance: options.tolerance ?? 0.42,
    contextPoint: options.contextPoint ?? null,
    alignmentPoints: options.alignmentPoints ?? [],
    extraEndpoints: options.extraEndpoints ?? [],
  })
}

function wallLength(wall: WallLike): number {
  return Math.hypot(wall.x2 - wall.x1, wall.y2 - wall.y1)
}

function wallBounds(wall: WallLike | null, padding = 0.8): ViewportBounds | null {
  if (!wall) {
    return null
  }
  return {
    minX: Math.min(wall.x1, wall.x2) - padding,
    maxX: Math.max(wall.x1, wall.x2) + padding,
    minY: Math.min(wall.y1, wall.y2) - padding,
    maxY: Math.max(wall.y1, wall.y2) + padding,
  }
}

function polygonBounds(points: Array<{ x: number; y: number }>, padding = 0.4): ViewportBounds | null {
  if (!points.length) {
    return null
  }
  const xs = points.map((point) => point.x)
  const ys = points.map((point) => point.y)
  return {
    minX: Math.min(...xs) - padding,
    maxX: Math.max(...xs) + padding,
    minY: Math.min(...ys) - padding,
    maxY: Math.max(...ys) + padding,
  }
}

function pointInPolygon(point: { x: number; y: number }, polygon: Array<{ x: number; y: number }>): boolean {
  let inside = false
  for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
    const xi = polygon[i].x
    const yi = polygon[i].y
    const xj = polygon[j].x
    const yj = polygon[j].y
    const intersects = yi > point.y !== yj > point.y && point.x < ((xj - xi) * (point.y - yi)) / ((yj - yi) || 1) + xi
    if (intersects) inside = !inside
  }
  return inside
}

function convexHull(points: Array<{ x: number; y: number }>): Array<{ x: number; y: number }> {
  const sorted = Array.from(
    new Map(points.map((point) => [`${point.x.toFixed(3)}:${point.y.toFixed(3)}`, point])).values()
  ).sort((left, right) => (left.x === right.x ? left.y - right.y : left.x - right.x))
  if (sorted.length <= 2) {
    return sorted
  }
  const cross = (origin: { x: number; y: number }, a: { x: number; y: number }, b: { x: number; y: number }) =>
    (a.x - origin.x) * (b.y - origin.y) - (a.y - origin.y) * (b.x - origin.x)
  const lower: Array<{ x: number; y: number }> = []
  sorted.forEach((point) => {
    while (lower.length >= 2 && cross(lower[lower.length - 2], lower[lower.length - 1], point) <= 0) {
      lower.pop()
    }
    lower.push(point)
  })
  const upper: Array<{ x: number; y: number }> = []
  ;[...sorted].reverse().forEach((point) => {
    while (upper.length >= 2 && cross(upper[upper.length - 2], upper[upper.length - 1], point) <= 0) {
      upper.pop()
    }
    upper.push(point)
  })
  return [...lower.slice(0, -1), ...upper.slice(0, -1)]
}

function footprintFromWallsOrPoint(walls: WallLike[], point: { x: number; y: number }): number[][] {
  const points = walls.flatMap((wall) => [
    { x: wall.x1, y: wall.y1 },
    { x: wall.x2, y: wall.y2 },
  ])
  const hull = convexHull(points)
  if (hull.length >= 3) {
    return hull.map((item) => [Number(item.x.toFixed(3)), Number(item.y.toFixed(3))])
  }
  const halfWidth = 2
  const halfDepth = 1.5
  return [
    [Number((point.x - halfWidth).toFixed(3)), Number((point.y - halfDepth).toFixed(3))],
    [Number((point.x + halfWidth).toFixed(3)), Number((point.y - halfDepth).toFixed(3))],
    [Number((point.x + halfWidth).toFixed(3)), Number((point.y + halfDepth).toFixed(3))],
    [Number((point.x - halfWidth).toFixed(3)), Number((point.y + halfDepth).toFixed(3))],
  ]
}

function stairPlanPolygon(stair: StairLike): Array<{ x: number; y: number }> {
  const run = Math.max(0.5, stair.tread_m * stair.steps)
  const halfWidth = Math.max(0.2, stair.width_m * 0.5)
  const angle = (stair.rotation_deg * Math.PI) / 180
  const cos = Math.cos(angle)
  const sin = Math.sin(angle)
  const transform = (x: number, y: number) => ({
    x: stair.location.x + x * cos - y * sin,
    y: stair.location.y + x * sin + y * cos,
  })
  return [transform(0, -halfWidth), transform(run, -halfWidth), transform(run, halfWidth), transform(0, halfWidth)]
}

function projectPointToSegment(point: { x: number; y: number }, wall: WallLike): { x: number; y: number; t: number; distance: number } {
  const vx = wall.x2 - wall.x1
  const vy = wall.y2 - wall.y1
  const wx = point.x - wall.x1
  const wy = point.y - wall.y1
  const segmentLengthSq = vx * vx + vy * vy || 1
  const t = Math.max(0, Math.min(1, (wx * vx + wy * vy) / segmentLengthSq))
  const px = wall.x1 + t * vx
  const py = wall.y1 + t * vy
  return { x: px, y: py, t, distance: Math.hypot(point.x - px, point.y - py) }
}

function distancePointToSegment(point: { x: number; y: number }, wall: WallLike): number {
  return projectPointToSegment(point, wall).distance
}

function findNearestWall(point: { x: number; y: number }, walls: WallLike[], maxDistance = 0.35): WallLike | null {
  let best: { wall: WallLike; distance: number } | null = null
  walls.forEach((wall) => {
    const distance = distancePointToSegment(point, wall)
    if (distance <= maxDistance && (!best || distance < best.distance)) {
      best = { wall, distance }
    }
  })
  return best?.wall ?? null
}

function findNearestWallEndpoint(point: { x: number; y: number }, walls: WallLike[], maxDistance: number): { x: number; y: number } | null {
  let best: { point: { x: number; y: number }; distance: number } | null = null
  walls.forEach((wall) => {
    ;[
      { x: wall.x1, y: wall.y1 },
      { x: wall.x2, y: wall.y2 },
    ].forEach((endpoint) => {
      const distance = Math.hypot(point.x - endpoint.x, point.y - endpoint.y)
      if (distance <= maxDistance && (!best || distance < best.distance)) {
        best = { point: endpoint, distance }
      }
    })
  })
  return best?.point ?? null
}

function canonicalizeWallPoint(point: { x: number; y: number }, walls: WallLike[], maxDistance: number): { x: number; y: number } {
  const endpoint = findNearestWallEndpoint(point, walls, maxDistance)
  if (endpoint) {
    return { x: endpoint.x, y: endpoint.y }
  }
  return {
    x: Number(point.x.toFixed(3)),
    y: Number(point.y.toFixed(3)),
  }
}

function valueBetween(value: number, first: number, second: number, tolerance: number): boolean {
  return value >= Math.min(first, second) - tolerance && value <= Math.max(first, second) + tolerance
}

function shouldCloseWallPath(path: Array<{ x: number; y: number }>, point: { x: number; y: number }, tolerance: number): boolean {
  if (path.length < 3) {
    return false
  }
  const first = path[0]
  const last = path[path.length - 1]
  if (Math.hypot(point.x - first.x, point.y - first.y) <= tolerance) {
    return true
  }
  const closesVerticalLeg =
    Math.abs(last.x - first.x) <= tolerance &&
    Math.abs(point.x - first.x) <= tolerance &&
    valueBetween(point.y, first.y, last.y, tolerance)
  const closesHorizontalLeg =
    Math.abs(last.y - first.y) <= tolerance &&
    Math.abs(point.y - first.y) <= tolerance &&
    valueBetween(point.x, first.x, last.x, tolerance)
  return closesVerticalLeg || closesHorizontalLeg
}

function distancePointToOpening(point: { x: number; y: number }, opening: PlanOpening): number {
  return distancePointToSegment(point, {
    id: opening.id,
    x1: opening.start.x,
    y1: opening.start.y,
    x2: opening.end.x,
    y2: opening.end.y,
  })
}

function findNearestOpening(point: { x: number; y: number }, openings: PlanOpening[]): PlanOpening | null {
  let best: { opening: PlanOpening; distance: number } | null = null
  openings.forEach((opening) => {
    const distance = distancePointToOpening(point, opening)
    if (distance <= 0.32 && (!best || distance < best.distance)) {
      best = { opening, distance }
    }
  })
  return best?.opening ?? null
}

function wallAlignmentPoints(walls: WallLike[]): Array<{ x: number; y: number }> {
  return walls.flatMap((wall) => [
    { x: wall.x1, y: wall.y1 },
    { x: wall.x2, y: wall.y2 },
    { x: (wall.x1 + wall.x2) * 0.5, y: (wall.y1 + wall.y2) * 0.5 },
  ])
}

function pointInBounds(point: { x: number; y: number }, bounds: ViewportBounds): boolean {
  return point.x >= bounds.minX && point.x <= bounds.maxX && point.y >= bounds.minY && point.y <= bounds.maxY
}

function segmentIntersectsBounds(start: { x: number; y: number }, end: { x: number; y: number }, bounds: ViewportBounds): boolean {
  if (pointInBounds(start, bounds) || pointInBounds(end, bounds)) {
    return true
  }
  const minX = Math.min(start.x, end.x)
  const maxX = Math.max(start.x, end.x)
  const minY = Math.min(start.y, end.y)
  const maxY = Math.max(start.y, end.y)
  return maxX >= bounds.minX && minX <= bounds.maxX && maxY >= bounds.minY && minY <= bounds.maxY
}

function selectionBoundsFromBox(box: SelectionBoxState): ViewportBounds {
  return {
    minX: Math.min(box.startWorld.x, box.currentWorld.x),
    maxX: Math.max(box.startWorld.x, box.currentWorld.x),
    minY: Math.min(box.startWorld.y, box.currentWorld.y),
    maxY: Math.max(box.startWorld.y, box.currentWorld.y),
  }
}

function screenRectFromSelectionBox(box: SelectionBoxState) {
  const x = Math.min(box.startScreen.x, box.currentScreen.x)
  const y = Math.min(box.startScreen.y, box.currentScreen.y)
  return {
    x,
    y,
    width: Math.abs(box.currentScreen.x - box.startScreen.x),
    height: Math.abs(box.currentScreen.y - box.startScreen.y),
  }
}

function selectionBoxDistance(box: SelectionBoxState): number {
  return Math.hypot(box.currentScreen.x - box.startScreen.x, box.currentScreen.y - box.startScreen.y)
}

function snapLabel(label: string): string {
  if (label === 'endpoint') return t('aurion.vplan_ponto')
  if (label === 'midpoint') return t('aurion.vplan_meio')
  if (label === 'intersection') return t('aurion.vplan_cruz')
  if (label === 'perpendicular') return t('aurion.vplan_perp')
  if (label === 'orthogonal') return t('aurion.vplan_orto')
  if (label === 'alignment') return t('aurion.vplan_alin')
  return t('aurion.grid_lower')
}

function snapFullLabel(label: string): string {
  if (label === 'endpoint') return 'endpoint'
  if (label === 'midpoint') return 'midpoint'
  if (label === 'intersection') return 'intersection'
  if (label === 'perpendicular') return 'perpendicular'
  if (label === 'orthogonal') return 'orthogonal'
  if (label === 'alignment') return 'alignment'
  return 'grid'
}

function snapPriority(label: string): string {
  if (label === 'endpoint') return 'P1'
  if (label === 'intersection') return 'P2'
  if (label === 'midpoint') return 'P3'
  if (label === 'perpendicular') return 'P4'
  if (label === 'orthogonal') return 'P5'
  if (label === 'alignment') return 'P6'
  return 'P7'
}

function wallPointAtOffset(wall: WallLike, offset: number): { x: number; y: number } {
  const length = wallLength(wall) || 1
  const ratio = Math.max(0, Math.min(1, offset / length))
  return {
    x: wall.x1 + (wall.x2 - wall.x1) * ratio,
    y: wall.y1 + (wall.y2 - wall.y1) * ratio,
  }
}

function resizedWallFromStart(wall: WallLike, lengthM: number): WallLike {
  const direction = wallDirection(wall)
  return {
    ...wall,
    x2: Number((wall.x1 + direction.dx * lengthM).toFixed(3)),
    y2: Number((wall.y1 + direction.dy * lengthM).toFixed(3)),
  }
}

function wallDirection(wall: WallLike): { dx: number; dy: number; length: number } {
  const dx = wall.x2 - wall.x1
  const dy = wall.y2 - wall.y1
  const length = Math.hypot(dx, dy) || 1
  return { dx: dx / length, dy: dy / length, length }
}

function openingRecord(element: any): Record<string, unknown> | null {
  if (element?.properties && typeof element.properties === 'object' && !Array.isArray(element.properties)) {
    return element.properties as Record<string, unknown>
  }
  return null
}

function buildPlanOpenings(sceneElements: any[], walls: WallLike[]) {
  const wallById = new Map(walls.map((wall) => [wall.id, wall]))
  return sceneElements
    .map((element) => {
      const type = String(element?.type || '').toLowerCase()
      if (type !== 'door' && type !== 'window') {
        return null
      }
      const properties = openingRecord(element)
      const wall = wallById.get(String(properties?.wall_id || ''))
      if (!wall) {
        return null
      }
      const width = Math.max(0.2, Number(properties?.width_m ?? (type === 'door' ? 0.9 : 1.2)))
      const offset = Math.max(width * 0.5, Number(properties?.offset_m ?? 1))
      const direction = wallDirection(wall)
      const start = wallPointAtOffset(wall, offset - width * 0.5)
      const end = wallPointAtOffset(wall, offset + width * 0.5)
      const hinge = start
      const side = String(properties?.swing_side ?? properties?.side ?? 'left')
      const sideFactor = side === 'right' ? -1 : 1
      const swing = {
        x: hinge.x - direction.dy * width * sideFactor,
        y: hinge.y + direction.dx * width * sideFactor,
      }
      return {
        id: String(element?.id || `${type}_${offset}`),
        type,
        wall,
        width,
        offset,
        start,
        end,
        hinge,
        swing,
        properties: properties ?? {},
      }
    })
    .filter(Boolean) as PlanOpening[]
}

function openingGeometryForPoint(type: 'door' | 'window', wall: WallLike, point: { x: number; y: number }) {
  const defaultWidth = type === 'door' ? 0.9 : 1.2
  const direction = wallDirection(wall)
  const wx = point.x - wall.x1
  const wy = point.y - wall.y1
  const rawOffset = wx * direction.dx + wy * direction.dy
  const offset = Math.max(
    defaultWidth * 0.5,
    Math.min(rawOffset, Math.max(defaultWidth * 0.5, direction.length - defaultWidth * 0.5))
  )
  const start = wallPointAtOffset(wall, offset - defaultWidth * 0.5)
  const end = wallPointAtOffset(wall, offset + defaultWidth * 0.5)
  const hinge = start
  return {
    wall,
    width: defaultWidth,
    offset,
    start,
    end,
    hinge,
    swing: {
      x: hinge.x - direction.dy * defaultWidth,
      y: hinge.y + direction.dx * defaultWidth,
    },
  }
}

function translatedWall(wall: WallLike, deltaX: number, deltaY: number): WallLike {
  return {
    ...wall,
    x1: Number((wall.x1 + deltaX).toFixed(3)),
    y1: Number((wall.y1 + deltaY).toFixed(3)),
    x2: Number((wall.x2 + deltaX).toFixed(3)),
    y2: Number((wall.y2 + deltaY).toFixed(3)),
  }
}

function referenceWallForSelection(selectedWallId: string | null, walls: WallLike[]): WallLike | null {
  const selected = walls.find((wall) => wall.id === selectedWallId)
  if (!selected) {
    return null
  }
  const selectedMidX = (selected.x1 + selected.x2) * 0.5
  const selectedMidY = (selected.y1 + selected.y2) * 0.5
  return (
    walls
      .filter((wall) => wall.id !== selectedWallId)
      .map((wall) => ({
        wall,
        distance: Math.hypot((wall.x1 + wall.x2) * 0.5 - selectedMidX, (wall.y1 + wall.y2) * 0.5 - selectedMidY),
      }))
      .sort((left, right) => left.distance - right.distance)[0]?.wall ?? null
  )
}

function relationshipColor(type: string): string {
  if (type === 'fixed' || type === 'lock' || type === 'horizontal' || type === 'vertical') {
    return '#0f766e'
  }
  if (type === 'aligned' || type === 'align' || type === 'coincident') {
    return '#1d4ed8'
  }
  if (type === 'parallel' || type === 'perpendicular' || type === 'offset') {
    return '#7c3aed'
  }
  if (type === 'equal') {
    return '#ea580c'
  }
  return '#475569'
}

function relationshipBadge(type: string): string {
  if (type === 'horizontal') return 'H'
  if (type === 'vertical') return 'V'
  if (type === 'lock') return 'L'
  if (type === 'offset') return 'O'
  if (type === 'parallel') return '||'
  if (type === 'perpendicular') return '90'
  if (type === 'aligned' || type === 'align') return 'A'
  if (type === 'equal') return '='
  if (type === 'coincident') return 'C'
  if (type === 'fixed') return 'Fx'
  return type.slice(0, 1).toUpperCase()
}

function buildWallDimensionGeometry(wall: WallLike, offset = 0.42) {
  const dx = wall.x2 - wall.x1
  const dy = wall.y2 - wall.y1
  const length = Math.hypot(dx, dy)
  if (length < 1e-6) {
    return null
  }
  const nx = (-dy / length) * offset
  const ny = (dx / length) * offset
  return {
    start: { x: wall.x1, y: wall.y1 },
    end: { x: wall.x2, y: wall.y2 },
    dimStart: { x: wall.x1 + nx, y: wall.y1 + ny },
    dimEnd: { x: wall.x2 + nx, y: wall.y2 + ny },
    label: { x: (wall.x1 + wall.x2) * 0.5 + nx, y: (wall.y1 + wall.y2) * 0.5 + ny },
    value: wallLength(wall),
  }
}

function buildPointDimensionGeometry(
  start: { x: number; y: number },
  end: { x: number; y: number },
  offset = 0.32
) {
  const dx = end.x - start.x
  const dy = end.y - start.y
  const length = Math.hypot(dx, dy)
  if (length < 1e-6) {
    return null
  }
  const nx = (-dy / length) * offset
  const ny = (dx / length) * offset
  return {
    start,
    end,
    dimStart: { x: start.x + nx, y: start.y + ny },
    dimEnd: { x: end.x + nx, y: end.y + ny },
    label: { x: (start.x + end.x) * 0.5 + nx, y: (start.y + end.y) * 0.5 + ny },
    value: length,
  }
}

function buildWallToWallDimensionGeometry(source: WallLike, target: WallLike) {
  const sourceMid = { x: (source.x1 + source.x2) * 0.5, y: (source.y1 + source.y2) * 0.5 }
  const targetMid = { x: (target.x1 + target.x2) * 0.5, y: (target.y1 + target.y2) * 0.5 }
  return buildPointDimensionGeometry(sourceMid, targetMid, 0.28)
}

function dimensionLabelWidth(value: number): number {
  return Math.max(58, `${value.toFixed(2)} m`.length * 7 + 18)
}

function buildConstraintPreview(
  relationship: ConstraintAction,
  selectedWall: WallLike | null,
  referenceWall: WallLike | null
): ConstraintPreviewState | null {
  if (!selectedWall) {
    return null
  }
  const selectedMid = { x: (selectedWall.x1 + selectedWall.x2) * 0.5, y: (selectedWall.y1 + selectedWall.y2) * 0.5 }

  if (relationship === 'horizontal' || relationship === 'vertical' || relationship === 'lock') {
    return {
      relationship,
      label: t('aurion.vplan_relationship_preview', undefined, { relationship }),
      lines: [
        {
          constraint_id: `preview_${relationship}`,
          type: relationship,
          x1: selectedWall.x1,
          y1: selectedWall.y1,
          x2: selectedWall.x2,
          y2: selectedWall.y2,
        },
      ],
      anchors: [
        { constraint_id: `preview_${relationship}`, element_id: selectedWall.id, role: 'start', x: selectedWall.x1, y: selectedWall.y1 },
        { constraint_id: `preview_${relationship}`, element_id: selectedWall.id, role: 'end', x: selectedWall.x2, y: selectedWall.y2 },
      ],
    }
  }

  if (!referenceWall) {
    return null
  }

  const referenceMid = { x: (referenceWall.x1 + referenceWall.x2) * 0.5, y: (referenceWall.y1 + referenceWall.y2) * 0.5 }
  const anchors =
    relationship === 'coincident'
      ? [
          { constraint_id: `preview_${relationship}`, element_id: referenceWall.id, role: 'primary', x: referenceWall.x2, y: referenceWall.y2 },
          { constraint_id: `preview_${relationship}`, element_id: selectedWall.id, role: 'secondary', x: selectedWall.x1, y: selectedWall.y1 },
        ]
      : relationship === 'offset'
        ? [
            { constraint_id: `preview_${relationship}`, element_id: referenceWall.id, role: 'primary', x: referenceMid.x, y: referenceMid.y },
            { constraint_id: `preview_${relationship}`, element_id: selectedWall.id, role: 'offset', x: selectedMid.x, y: selectedMid.y },
          ]
      : [
          { constraint_id: `preview_${relationship}`, element_id: referenceWall.id, role: 'primary', x: referenceMid.x, y: referenceMid.y },
          { constraint_id: `preview_${relationship}`, element_id: selectedWall.id, role: 'secondary', x: selectedMid.x, y: selectedMid.y },
        ]

  const startAnchor = anchors[0]
  const endAnchor = anchors[1]
  return {
    relationship,
    label: t('aurion.vplan_relationship_preview', undefined, { relationship }),
    lines: [
      {
        constraint_id: `preview_${relationship}`,
        type: relationship,
        x1: startAnchor.x,
        y1: startAnchor.y,
        x2: endAnchor.x,
        y2: endAnchor.y,
      },
    ],
    anchors,
  }
}

function isEditableTarget(target: EventTarget | null): boolean {
  if (!(target instanceof HTMLElement)) {
    return false
  }
  const tagName = target.tagName.toLowerCase()
  return target.isContentEditable || tagName === 'input' || tagName === 'textarea' || tagName === 'select'
}

function toolFromShellIntent(activeRibbonAction: string, editMode: string): CanvasTool {
  const action = String(activeRibbonAction || '').toLowerCase()
  if (action.includes('porta') || action.includes('door')) return 'door'
  if (action.includes('janela') || action.includes('window')) return 'window'
  if (action.includes('piso') || action.includes('floor')) return 'floor'
  if (action.includes('laje') || action.includes('slab')) return 'slab'
  if (action.includes('forro') || action.includes('ceiling')) return 'ceiling'
  if (action.includes('escada') || action.includes('stair')) return 'stair'
  if (action.includes('telhado') || action.includes('roof') || action.includes('cobertura')) return 'roof'
  if (action.includes('parede') || action.includes('wall')) return 'wall'
  if (action.includes('mover') || action.includes('move') || editMode === 'move') return 'move'
  if (editMode === 'wall') return 'wall'
  if (editMode === 'floor') return 'floor'
  if (editMode === 'slab') return 'slab'
  if (editMode === 'ceiling') return 'ceiling'
  if (editMode === 'stair') return 'stair'
  if (editMode === 'roof') return 'roof'
  return 'select'
}

export const VestaPlanCanvas: React.FC<VestaPlanCanvasProps> = ({
  projectId,
  walls,
  slabs = [],
  ceilings = [],
  stairs = [],
  roofs = [],
  levels = [],
  selectedElementId,
  activeHostWallId,
  sceneElements = [],
  clarityLockInitial = false,
  onArmCatalogWallSelection,
  onReload,
  onSelectElement,
  onStatus,
  onError,
  onDebugLog,
}) => {
  useI18nTick() // re-render ao trocar idioma/país
  const publicDemo = isPublicDemoMode()
  const canvasInputLocked = clarityLockInitial && !publicDemo
  const viewMode = useAppStore((state) => state.viewMode)
  const setViewMode = useAppStore((state) => state.setViewMode)
  const editMode = useAppStore((state) => state.editMode)
  const setEditMode = useAppStore((state) => state.setEditMode)
  const activeScaleLabel = useAppStore((state) => state.activeScaleLabel)
  const activeScaleRatio = useAppStore((state) => state.activeScaleRatio)
  const activeWorkspaceViewKind = useAppStore((state) => state.activeWorkspaceViewKind)
  const catalogAuthoringSelection = useAppStore((state) => state.catalogAuthoringSelection)
  const setWorkspaceViews = useAppStore((state) => state.setWorkspaceViews)
  const setActiveWorkspaceView = useAppStore((state) => state.setActiveWorkspaceView)
  const setShellHud = useWorkspaceShellStore((state) => state.setHud)
  const setShellSelectionSummary = useWorkspaceShellStore((state) => state.setSelectionSummary)
  const setShellWorkflowMode = useWorkspaceShellStore((state) => state.setWorkflowMode)
  const setShellInteractionState = useWorkspaceShellStore((state) => state.setInteractionState)
  const activeRibbonAction = useWorkspaceShellStore((state) => state.activeRibbonAction)
  const setRibbonState = useWorkspaceShellStore((state) => state.setRibbonState)
  const viewportZoom = useViewportStore((state) => state.zoom)
  const viewportPanX = useViewportStore((state) => state.panX)
  const viewportPanY = useViewportStore((state) => state.panY)
  const viewportLevelId = useViewportStore((state) => state.levelId)
  const viewportHasPlanTransform = useViewportStore((state) => state.hasPlanTransform)
  const setViewportPlanTransform = useViewportStore((state) => state.setPlanTransform)
  const setViewportViewType = useViewportStore((state) => state.setViewType)
  const setViewportLevelId = useViewportStore((state) => state.setLevelId)
  const projectWalls = useProjectStore((state) => state.walls)
  const projectFloors = useProjectStore((state) => state.floors)
  const projectSlabs = useProjectStore((state) => state.slabs)
  const projectCeilings = useProjectStore((state) => state.ceilings)
  const projectStairs = useProjectStore((state) => state.stairs)
  const projectRoofs = useProjectStore((state) => state.roofs)
  const projectDoors = useProjectStore((state) => state.doors)
  const projectWindows = useProjectStore((state) => state.windows)
  const projectRevision = useProjectStore((state) => state.revision)
  const [localFallbackItems, setLocalFallbackItems] = React.useState<Record<string, any[]>>({
    walls: [],
    doors: [],
    windows: [],
    slabs: [],
    ceilings: [],
    stairs: [],
    roofs: [],
  })
  const upsertLocalFallbackItem = React.useCallback((resourceKey: string, item: any) => {
    setLocalFallbackItems((current) => ({
      ...current,
      [resourceKey]: mergeRawItemsById([item], current[resourceKey] ?? []),
    }))
  }, [])
  const effectiveSceneElements = React.useMemo(
    () =>
      mergeRawItemsById(sceneElements, [
        ...localFallbackItems.walls.map((item) => projectItemAsSceneElement(item, 'wall')),
        ...localFallbackItems.doors.map((item) => projectItemAsSceneElement(item, 'door')),
        ...localFallbackItems.windows.map((item) => projectItemAsSceneElement(item, 'window')),
        ...localFallbackItems.stairs.map((item) => projectItemAsSceneElement(item, 'stair')),
        ...localFallbackItems.roofs.map((item) => projectItemAsSceneElement(item, 'roof')),
        ...projectWalls.map((item) => projectItemAsSceneElement(item, 'wall')),
        ...projectDoors.map((item) => projectItemAsSceneElement(item, 'door')),
        ...projectWindows.map((item) => projectItemAsSceneElement(item, 'window')),
        ...projectStairs.map((item) => projectItemAsSceneElement(item, 'stair')),
        ...projectRoofs.map((item) => projectItemAsSceneElement(item, 'roof')),
      ]),
    [localFallbackItems.doors, localFallbackItems.roofs, localFallbackItems.stairs, localFallbackItems.walls, localFallbackItems.windows, projectDoors, projectRoofs, projectStairs, projectWalls, projectWindows, sceneElements]
  )
  const normalizedWalls = React.useMemo(
    () => normalizeWalls(mergeRawItemsById(walls, mergeRawItemsById(projectWalls, localFallbackItems.walls))),
    [localFallbackItems.walls, projectWalls, walls]
  )
  const normalizedSlabs = React.useMemo(
    () => normalizeSurfaceItems(mergeRawItemsById(slabs, mergeRawItemsById([...projectFloors, ...projectSlabs], localFallbackItems.slabs)), 'slab'),
    [localFallbackItems.slabs, projectFloors, projectSlabs, slabs]
  )
  const normalizedCeilings = React.useMemo(
    () => normalizeSurfaceItems(mergeRawItemsById(ceilings, mergeRawItemsById(projectCeilings, localFallbackItems.ceilings)), 'ceiling'),
    [ceilings, localFallbackItems.ceilings, projectCeilings]
  )
  const normalizedStairs = React.useMemo(
    () => normalizeStairs(mergeRawItemsById(stairs, mergeRawItemsById(projectStairs, localFallbackItems.stairs))),
    [localFallbackItems.stairs, projectStairs, stairs]
  )
  const normalizedRoofs = React.useMemo(
    () => normalizeRoofs(mergeRawItemsById(roofs, mergeRawItemsById(projectRoofs, localFallbackItems.roofs))),
    [localFallbackItems.roofs, projectRoofs, roofs]
  )
  const [tool, setTool] = React.useState<CanvasTool>('select')
  const [draftStart, setDraftStart] = React.useState<{ x: number; y: number } | null>(null)
  const draftStartRef = React.useRef<{ x: number; y: number } | null>(null)
  const [currentPath, setCurrentPath] = React.useState<Array<{ x: number; y: number }>>([])
  const currentPathRef = React.useRef<Array<{ x: number; y: number }>>([])
  const currentPathIdRef = React.useRef<string | null>(null)
  const [draftCursorWorld, setDraftCursorWorld] = React.useState<{ x: number; y: number } | null>(null)
  const [draftLengthInput, setDraftLengthInput] = React.useState('')
  const [snapPreview, setSnapPreview] = React.useState<SnapPreview | null>(null)
  const [hoveredWallId, setHoveredWallId] = React.useState<string | null>(null)
  const [hoveredOpeningId, setHoveredOpeningId] = React.useState<string | null>(null)
  const [selectedElementIds, setSelectedElementIds] = React.useState<string[]>([])
  const canvasSelectionChangeRef = React.useRef(false)
  const [selectionBox, setSelectionBox] = React.useState<SelectionBoxState | null>(null)
  const [directDrag, setDirectDrag] = React.useState<DirectDragState | null>(null)
  const [dragStart, setDragStart] = React.useState<{ x: number; y: number } | null>(null)
  const pendingDragStartRef = React.useRef<{ x: number; y: number } | null>(null)
  const pointerDownRef = React.useRef(false)
  const dragCreateRef = React.useRef(false)
  const suppressNextClickRef = React.useRef(false)
  const [moveStart, setMoveStart] = React.useState<{
    wallId: string
    origin: { x: number; y: number }
    snapped: { x: number; y: number }
  } | null>(null)
  const [busy, setBusy] = React.useState(false)
  const [solverState, setSolverState] = React.useState<SolverState>({
    relationship_count: 0,
    relationships: [],
    all_satisfied: true,
    conflicts: [],
    unsatisfied_constraints: [],
    confidence_score: 1,
    stability: 'stable',
    applied_constraints: [],
    suggested_resolution: [],
    visualization: {
      lines: [],
      anchors: [],
      dependency_edges: [],
    },
    solve_order: [],
    deterministic: true,
    oscillation_detected: false,
    active_view: null,
    active_view_id: null,
  })
  const [views, setViews] = React.useState<ViewItem[]>(() => mergeDefaultViews(DEFAULT_VESTA_VIEWS))
  const [activeViewId, setActiveViewId] = React.useState<string | null>('view_plan_level_0')
  const [sprint121SheetCount, setSprint121SheetCount] = React.useState(1)
  const [sprint121ViewportCount, setSprint121ViewportCount] = React.useState(1)
  const [lengthDraft, setLengthDraft] = React.useState('')
  const [inlineDraft, setInlineDraft] = React.useState({
    width: '',
    height: '',
    offset: '',
    level: '',
    material: '',
  })
  const [constraintPreview, setConstraintPreview] = React.useState<ConstraintPreviewState | null>(null)
  const [showViewBrowser, setShowViewBrowser] = React.useState(true)
  const [showGrid, setShowGrid] = React.useState(true)
  const [showDimensions, setShowDimensions] = React.useState(true)
  const [clickFeedback, setClickFeedback] = React.useState<{ x: number; y: number; opacity: number } | null>(null)
  const [panStart, setPanStart] = React.useState<{ x: number; y: number } | null>(null)
  const [undoStack, setUndoStack] = React.useState<CanvasHistoryEntry[]>([])
  const [redoStack, setRedoStack] = React.useState<CanvasHistoryEntry[]>([])
  const [historyBusy, setHistoryBusy] = React.useState(false)
  const historyBusyRef = React.useRef(false)
  const shortcutBufferRef = React.useRef('')
  const clickFeedbackTimeoutRef = React.useRef<ReturnType<typeof setTimeout> | null>(null)
  const deferredStatusTimeoutRef = React.useRef<ReturnType<typeof setTimeout> | null>(null)
  const globalRerenderTimeoutRef = React.useRef<ReturnType<typeof setTimeout> | null>(null)
  const planGridStep = React.useMemo(() => {
    if (activeScaleRatio <= 25) return 0.25
    if (activeScaleRatio <= 50) return 0.5
    if (activeScaleRatio <= 75) return 0.75
    if (activeScaleRatio <= 100) return 1
    return 2
  }, [activeScaleRatio])
  const showDetailedViewLabels = activeScaleRatio <= 75
  const showDimensionGeometry = activeScaleRatio <= 100
  const setWallPath = React.useCallback((nextPath: Array<{ x: number; y: number }>) => {
    currentPathRef.current = nextPath
    setCurrentPath(nextPath)
  }, [])
  const resetWallPath = React.useCallback(() => {
    currentPathIdRef.current = null
    setWallPath([])
  }, [setWallPath])

  React.useEffect(() => {
    setEditMode('select')
    if (viewMode === '2d') {
      setViewportViewType('plan')
    }
    setShellWorkflowMode('modeling')
    onDebugLog?.('canvas mounted', 'success')
    return () => {
      if (deferredStatusTimeoutRef.current) {
        clearTimeout(deferredStatusTimeoutRef.current)
      }
      if (globalRerenderTimeoutRef.current) {
        clearTimeout(globalRerenderTimeoutRef.current)
      }
    }
  }, [onDebugLog, setEditMode, setShellWorkflowMode, setViewportViewType, viewMode])

  React.useEffect(() => {
    draftStartRef.current = draftStart
  }, [draftStart])

  React.useEffect(() => {
    currentPathRef.current = currentPath
  }, [currentPath])

  React.useEffect(() => {
    if (tool === 'wall') {
      return
    }
    setDraftStart(null)
    draftStartRef.current = null
    resetWallPath()
    setDragStart(null)
    setDraftCursorWorld(null)
    setDraftLengthInput('')
    pendingDragStartRef.current = null
    dragCreateRef.current = false
  }, [resetWallPath, tool])

  const selectedWall = React.useMemo(
    () => normalizedWalls.find((wall) => wall.id === String(selectedElementId || '')) ?? null,
    [normalizedWalls, selectedElementId]
  )

  React.useEffect(() => {
    if (canvasSelectionChangeRef.current) {
      canvasSelectionChangeRef.current = false
      return
    }
    setSelectedElementIds(selectedElementId ? [String(selectedElementId)] : [])
  }, [selectedElementId])

  const activeHostWall = React.useMemo(
    () => normalizedWalls.find((wall) => wall.id === String(activeHostWallId || '')) ?? null,
    [activeHostWallId, normalizedWalls]
  )
  const referenceWall = React.useMemo(
    () => referenceWallForSelection(selectedWall?.id ?? null, normalizedWalls),
    [normalizedWalls, selectedWall?.id]
  )

  const activeView = React.useMemo(
    () => views.find((item) => item.id === activeViewId) ?? solverState.active_view ?? null,
    [activeViewId, solverState.active_view, views]
  )
  const activeLevelId = React.useMemo(
    () => normalizeBimLevelId(activeView?.level_id ?? viewportLevelId),
    [activeView?.level_id, viewportLevelId]
  )
  const normalizedLevels = React.useMemo(() => {
    const source = levels.length ? levels : DEFAULT_BIM_LEVELS
    const byId = new Map<string, { id: string; elevation_m: number }>()
    source.forEach((level: any) => {
      const id = normalizeBimLevelId(level?.id ?? level?.level_id)
      if (!id) return
      const rawElevation = Number(level?.elevation ?? 0)
      byId.set(id, {
        id,
        elevation_m: Number(level?.elevation_m ?? (Math.abs(rawElevation) > 50 ? rawElevation / 1000 : rawElevation)),
      })
    })
    if (!byId.has('level_-1')) byId.set('level_-1', { id: 'level_-1', elevation_m: -0.3 })
    if (!byId.has('level_0')) byId.set('level_0', { id: 'level_0', elevation_m: 0 })
    if (!byId.has('level_1')) byId.set('level_1', { id: 'level_1', elevation_m: 3 })
    return Array.from(byId.values()).sort((left, right) => left.elevation_m - right.elevation_m)
  }, [levels])
  const activeLevel = React.useMemo(
    () => normalizedLevels.find((level) => level.id === activeLevelId) ?? normalizedLevels[0],
    [activeLevelId, normalizedLevels]
  )
  const nextLevel = React.useMemo(
    () => normalizedLevels.find((level) => level.elevation_m > (activeLevel?.elevation_m ?? 0) + 0.01) ?? normalizedLevels[normalizedLevels.length - 1],
    [activeLevel?.elevation_m, normalizedLevels]
  )
  const topLevelId = nextLevel?.id && nextLevel.id !== activeLevelId ? nextLevel.id : 'level_1'
  const activeLevelDeltaM = Math.max(2.4, Number((nextLevel?.elevation_m ?? 3) - (activeLevel?.elevation_m ?? 0)) || 3)
  const activeCatalogWallSelection = React.useMemo(
    () => (isWallCatalogSelection(catalogAuthoringSelection) ? catalogAuthoringSelection : null),
    [catalogAuthoringSelection]
  )

  const visibleWalls = React.useMemo(() => {
    const isolatedIds = Array.isArray(activeView?.isolate_element_ids) ? activeView.isolate_element_ids : []
    const levelFiltered = normalizedWalls.filter((wall) => normalizeBimLevelId(wall.level_id) === activeLevelId)
    const sourceWalls = levelFiltered.length ? levelFiltered : normalizedWalls
    if (isolatedIds.length) {
      return sourceWalls.filter((wall) => isolatedIds.includes(wall.id))
    }
    return sourceWalls
  }, [activeLevelId, activeView?.isolate_element_ids, normalizedWalls])
  const visibleSurfaces = React.useMemo(
    () =>
      [...normalizedSlabs, ...normalizedCeilings].filter((surface) => {
        const baseLevel = normalizeBimLevelId(surface.base_level_id ?? surface.level_id)
        const associatedLevel = normalizeBimLevelId(surface.associated_level_id ?? surface.top_level_id ?? surface.level_id)
        return baseLevel === activeLevelId || associatedLevel === activeLevelId
      }),
    [activeLevelId, normalizedCeilings, normalizedSlabs]
  )
  const visibleStairs = React.useMemo(
    () =>
      normalizedStairs.filter(
        (stair) =>
          normalizeBimLevelId(stair.base_level_id) === activeLevelId ||
          normalizeBimLevelId(stair.top_level_id) === activeLevelId
      ),
    [activeLevelId, normalizedStairs]
  )
  const visibleRoofs = React.useMemo(
    () => normalizedRoofs.filter((roof) => normalizeBimLevelId(roof.top_level_id ?? roof.level_id) === activeLevelId),
    [activeLevelId, normalizedRoofs]
  )
  const visibleOpenings = React.useMemo(
    () => buildPlanOpenings(effectiveSceneElements, visibleWalls),
    [effectiveSceneElements, visibleWalls]
  )
  const selectedOpening = React.useMemo(
    () => visibleOpenings.find((opening) => opening.id === String(selectedElementId || '')) ?? null,
    [selectedElementId, visibleOpenings]
  )
  const selectedRoof = React.useMemo(
    () => visibleRoofs.find((roof) => roof.id === String(selectedElementId || '')) ?? null,
    [selectedElementId, visibleRoofs]
  )
  const openingGhost = React.useMemo(() => {
    if ((tool !== 'door' && tool !== 'window') || !snapPreview?.world) {
      return null
    }
    const hostWall = findNearestWall(snapPreview.world, visibleWalls)
    return hostWall ? openingGeometryForPoint(tool, hostWall, snapPreview.world) : null
  }, [snapPreview?.world, tool, visibleWalls])
  const openingDragGhost = React.useMemo(() => {
    if (directDrag?.kind !== 'opening') {
      return null
    }
    return {
      id: directDrag.openingId,
      type: directDrag.openingType,
      ...openingGeometryForPoint(directDrag.openingType, directDrag.opening.wall, directDrag.snapped),
    }
  }, [directDrag])
  const planContentBounds = React.useMemo<ViewportBounds>(() => {
    const surfacePoints = visibleSurfaces.flatMap((surface) => surface.polygon)
    const roofPoints = visibleRoofs.flatMap((roof) => roof.footprint)
    const stairPoints = visibleStairs.flatMap((stair) => {
      const run = Math.max(0.5, stair.tread_m * stair.steps)
      const halfWidth = stair.width_m * 0.5
      return [
        { x: stair.location.x, y: stair.location.y - halfWidth },
        { x: stair.location.x + run, y: stair.location.y + halfWidth },
      ]
    })
    if (!visibleWalls.length && !surfacePoints.length && !stairPoints.length && !roofPoints.length) {
      return DEFAULT_VIEWPORT_BOUNDS
    }
    const xs = [
      ...visibleWalls.flatMap((wall) => [wall.x1, wall.x2, 0]),
      ...surfacePoints.map((point) => point.x),
      ...stairPoints.map((point) => point.x),
      ...roofPoints.map((point) => point.x),
    ]
    const ys = [
      ...visibleWalls.flatMap((wall) => [wall.y1, wall.y2, 0]),
      ...surfacePoints.map((point) => point.y),
      ...stairPoints.map((point) => point.y),
      ...roofPoints.map((point) => point.y),
    ]
    return {
      minX: Math.min(...xs) - 1.6,
      maxX: Math.max(...xs) + 1.6,
      minY: Math.min(...ys) - 1.6,
      maxY: Math.max(...ys) + 1.6,
    }
  }, [visibleRoofs, visibleStairs, visibleSurfaces, visibleWalls])
  const initialViewportTransform = React.useMemo<ViewportTransform | null>(
    () =>
      viewportHasPlanTransform
        ? {
            scale: viewportZoom,
            translateX: viewportPanX,
            translateY: viewportPanY,
          }
        : null,
    [viewportHasPlanTransform, viewportPanX, viewportPanY, viewportZoom]
  )
  const viewportManager = useViewportManager({
    contentBounds: planContentBounds,
    minScale: 18,
    maxScale: 150,
    paddingPx: 92,
    minWorldWidth: 8,
    minWorldHeight: 6,
    minVisiblePx: 104,
    initialTransform: initialViewportTransform,
    onTransformChange: setViewportPlanTransform,
  })
  const canvasWidth = viewportManager.viewportSize.width
  const canvasHeight = viewportManager.viewportSize.height
  const visibleWorldBounds = React.useMemo(
    () => viewportBoundsFromCorners(viewportManager.transform, viewportManager.viewportSize),
    [viewportManager.transform, viewportManager.viewportSize]
  )
  const toScreen = React.useCallback(
    (x: number, y: number) => viewportManager.worldToScreen(x, y),
    [viewportManager]
  )
  const toWorld = React.useCallback(
    (x: number, y: number) => viewportManager.screenToWorld(x, y),
    [viewportManager]
  )
  const strongSnapToleranceM = React.useMemo(
    () => Math.max(0.025, SNAP_THRESHOLD_PX / Math.max(viewportManager.transform.scale, 1)),
    [viewportManager.transform.scale]
  )
  const closeSnapToleranceM = React.useMemo(
    () => Math.max(strongSnapToleranceM, planGridStep * 0.55),
    [planGridStep, strongSnapToleranceM]
  )
  const activeCatalogPreview = React.useMemo(
    () => toRecord(activeCatalogWallSelection?.catalogSnapshot),
    [activeCatalogWallSelection]
  )
  const activeCatalogPreviewSrc = React.useMemo(
    () =>
      activeCatalogWallSelection
        ? resolveCatalogPreviewImageSrc({
            preview_asset: firstTextValue(activeCatalogPreview?.preview_asset),
            thumbnail: firstTextValue(activeCatalogPreview?.thumbnail),
            category: firstTextValue(activeCatalogPreview?.category, activeCatalogWallSelection.categoryLabel),
            discipline: 'vesta',
            family_type: activeCatalogWallSelection.typeLabel,
            name: activeCatalogWallSelection.itemLabel,
          })
        : null,
    [activeCatalogPreview, activeCatalogWallSelection]
  )

  React.useEffect(() => {
    if (!views.length) {
      return
    }
    setWorkspaceViews(
      views.map((view) => ({
        id: view.id,
        name: view.name,
        kind: view.view_type === '3d' ? '3d' : (view.view_type as 'floor_plan' | 'section' | 'elevation'),
        levelId: view.level_id ?? null,
        source: 'vesta',
        sectionBox: Boolean(view.section_box),
        scaleLabel: activeScaleLabel,
      }))
    )
  }, [activeScaleLabel, setWorkspaceViews, views])

  React.useEffect(() => {
    if (!views.length) {
      return
    }
    const desiredKind = activeWorkspaceViewKind === '3d' ? '3d' : activeWorkspaceViewKind
    if (String(activeView?.view_type || '') === desiredKind) {
      return
    }
    const matchingView = views.find((view) => String(view.view_type || '') === desiredKind)
    if (matchingView) {
      setActiveViewId(String(matchingView.id))
      onDebugLog?.(`view synced from shell: ${matchingView.view_type}`, 'info')
    }
  }, [activeView?.view_type, activeWorkspaceViewKind, onDebugLog, views])

  React.useEffect(() => {
    const nextTool = toolFromShellIntent(activeRibbonAction, editMode)
    setTool((current) => (current === nextTool ? current : nextTool))
  }, [activeRibbonAction, editMode])

  React.useEffect(() => {
    if (!activeView?.id) {
      return
    }
    setActiveWorkspaceView({
      id: activeView.id,
      kind: activeView.view_type === '3d' ? '3d' : (activeView.view_type as 'floor_plan' | 'section' | 'elevation'),
      name: activeView.name,
      levelId: activeView.level_id ?? null,
      source: 'vesta',
      sectionBox: Boolean(activeView.section_box),
      scaleLabel: activeScaleLabel,
    })
  }, [activeScaleLabel, activeView, setActiveWorkspaceView])

  const relationBadgesByWall = React.useMemo(() => {
    const next = new Map<string, SolverRelationship[]>()
    solverState.relationships.forEach((relationship) => {
      relationship.affected_elements.forEach((elementId) => {
        const bucket = next.get(elementId) ?? []
        bucket.push(relationship)
        next.set(elementId, bucket)
      })
    })
    return next
  }, [solverState.relationships])

  const directDragWallGhost = React.useMemo(() => {
    if (!directDrag || directDrag.kind === 'opening') {
      return null
    }
    if (directDrag.kind === 'wall-move') {
      return translatedWall(
        directDrag.wall,
        directDrag.snapped.x - directDrag.origin.x,
        directDrag.snapped.y - directDrag.origin.y
      )
    }
    if (directDrag.kind === 'wall-start') {
      return {
        ...directDrag.wall,
        x1: Number(directDrag.snapped.x.toFixed(3)),
        y1: Number(directDrag.snapped.y.toFixed(3)),
      }
    }
    return {
      ...directDrag.wall,
      x2: Number(directDrag.snapped.x.toFixed(3)),
      y2: Number(directDrag.snapped.y.toFixed(3)),
    }
  }, [directDrag])

  const moveGhostWall = React.useMemo(() => {
    if (directDragWallGhost) {
      return directDragWallGhost
    }
    if (!moveStart) {
      return null
    }
    const sourceWall = visibleWalls.find((wall) => wall.id === moveStart.wallId)
    if (!sourceWall) {
      return null
    }
    return translatedWall(
      sourceWall,
      moveStart.snapped.x - moveStart.origin.x,
      moveStart.snapped.y - moveStart.origin.y
    )
  }, [directDragWallGhost, moveStart, visibleWalls])

  React.useEffect(() => {
    setLengthDraft(selectedWall ? wallLength(selectedWall).toFixed(2) : '')
  }, [selectedWall])

  const selectedInlineElement = React.useMemo(() => {
    if (selectedWall) {
      return {
        id: selectedWall.id,
        kind: 'wall' as const,
        width: Number(selectedWall.thickness_m ?? 0.15),
        height: Number(selectedWall.height_m ?? 2.8),
        offset: Number(selectedWall.base_offset_m ?? selectedWall.offset_m ?? 0),
        level: normalizeBimLevelId(selectedWall.level_id),
        material: String(selectedWall.material || 'Concrete Block'),
      }
    }
    if (selectedOpening) {
      return {
        id: selectedOpening.id,
        kind: selectedOpening.type,
        width: Number(selectedOpening.properties.width_m ?? selectedOpening.width),
        height: Number(selectedOpening.properties.height_m ?? (selectedOpening.type === 'door' ? 2.1 : 1)),
        offset: Number(selectedOpening.properties.offset_m ?? selectedOpening.offset),
        level: normalizeBimLevelId(selectedOpening.properties.level_id ?? selectedOpening.wall.level_id),
        material: String(selectedOpening.properties.material || (selectedOpening.type === 'door' ? 'Wood' : 'Aluminum')),
      }
    }
    if (selectedRoof) {
      return {
        id: selectedRoof.id,
        kind: 'roof' as const,
        width: Number(selectedRoof.slope_ratio ?? 0.18),
        height: Number(selectedRoof.height_m ?? 1.2),
        offset: 0,
        level: normalizeBimLevelId(selectedRoof.top_level_id ?? selectedRoof.level_id),
        material: String(selectedRoof.material || 'Clay Tile'),
      }
    }
    return null
  }, [selectedOpening, selectedRoof, selectedWall])

  React.useEffect(() => {
    if (!selectedInlineElement) {
      setInlineDraft({ width: '', height: '', offset: '', level: '', material: '' })
      return
    }
    setInlineDraft({
      width: selectedInlineElement.width.toFixed(2),
      height: selectedInlineElement.height.toFixed(2),
      offset: selectedInlineElement.offset.toFixed(2),
      level: selectedInlineElement.level,
      material: selectedInlineElement.material,
    })
  }, [selectedInlineElement])

  React.useEffect(() => {
    setConstraintPreview(null)
  }, [selectedWall?.id, activeViewId])

  const loadAuthoringContext = React.useCallback(async () => {
    const query = projectId ? `?project_id=${encodeURIComponent(projectId)}` : ''
    const [solverResponse, viewsResponse] = await Promise.all([
      apiClient.get<any>(`/vesta/solver/state${query}`),
      apiClient.get<any>(`/vesta/views${query}`),
    ])

    if (!solverResponse.error && solverResponse.data) {
      setSolverState({
        relationship_count: Number(solverResponse.data.relationship_count ?? 0),
        relationships: Array.isArray(solverResponse.data.relationships) ? solverResponse.data.relationships : [],
        all_satisfied: Boolean(solverResponse.data.all_satisfied ?? true),
        conflicts: Array.isArray(solverResponse.data.conflicts) ? solverResponse.data.conflicts : [],
        unsatisfied_constraints: Array.isArray(solverResponse.data.unsatisfied_constraints)
          ? solverResponse.data.unsatisfied_constraints
          : [],
        confidence_score: Number(solverResponse.data.confidence_score ?? 1),
        stability:
          String(solverResponse.data.stability || 'stable') === 'unstable' ? 'unstable' : 'stable',
        applied_constraints: Array.isArray(solverResponse.data.applied_constraints)
          ? solverResponse.data.applied_constraints
          : [],
        suggested_resolution: Array.isArray(solverResponse.data.suggested_resolution)
          ? solverResponse.data.suggested_resolution
          : [],
        visualization:
          solverResponse.data.visualization && typeof solverResponse.data.visualization === 'object'
            ? solverResponse.data.visualization
            : { lines: [], anchors: [], dependency_edges: [] },
        solve_order: Array.isArray(solverResponse.data.solve_order) ? solverResponse.data.solve_order : [],
        deterministic: Boolean(solverResponse.data.deterministic ?? true),
        oscillation_detected: Boolean(solverResponse.data.oscillation_detected ?? false),
        active_view: solverResponse.data.active_view ?? null,
        active_view_id: solverResponse.data.active_view_id ?? null,
      })
      onDebugLog?.(`scene solver loaded: ${solverResponse.data.relationship_count ?? 0} constraints`, 'info')
      if (String(solverResponse.data.stability || 'stable') === 'unstable') {
        onDebugLog?.('solver unstable: revise constraints antes de continuar.', 'warning')
      }
    }

    if (!viewsResponse.error && viewsResponse.data) {
      const responseViews = Array.isArray(viewsResponse.data.items) ? viewsResponse.data.items : []
      const nextViews = mergeDefaultViews(responseViews.length ? responseViews : DEFAULT_VESTA_VIEWS)
      const desiredKind = activeWorkspaceViewKind === '3d' ? '3d' : activeWorkspaceViewKind || 'floor_plan'
      const preferredView =
        nextViews.find((view) => String(view.view_type || '') === desiredKind) ||
        nextViews.find((view) => String(view.view_type || '') === 'floor_plan') ||
        nextViews[0]
      setViews(nextViews)
      setActiveViewId(String(preferredView?.id || ''))
      if (preferredView?.level_id) {
        setViewportLevelId(preferredView.level_id)
      }
      onDebugLog?.(`views loaded: ${nextViews.length}`, 'info')
    } else if (viewsResponse.error) {
      setViews(mergeDefaultViews(DEFAULT_VESTA_VIEWS))
      setActiveViewId('view_plan_level_0')
      setViewportLevelId('level_0')
      onDebugLog?.('views fallback loaded: BIM base', 'warning')
    }
  }, [activeWorkspaceViewKind, onDebugLog, projectId, setViewportLevelId])

  React.useEffect(() => {
    void loadAuthoringContext()
  }, [loadAuthoringContext])

  const reloadSceneAndSolver = React.useCallback(async () => {
    await onReload()
    await loadAuthoringContext()
  }, [loadAuthoringContext, onReload])

  React.useEffect(() => {
    const handleGlobalRerender = () => {
      if (globalRerenderTimeoutRef.current) {
        clearTimeout(globalRerenderTimeoutRef.current)
      }
      globalRerenderTimeoutRef.current = setTimeout(() => {
        globalRerenderTimeoutRef.current = null
        void reloadSceneAndSolver()
      }, 250)
    }
    window.addEventListener('aurion:project-store-rerender', handleGlobalRerender)
    return () => {
      window.removeEventListener('aurion:project-store-rerender', handleGlobalRerender)
      if (globalRerenderTimeoutRef.current) {
        clearTimeout(globalRerenderTimeoutRef.current)
        globalRerenderTimeoutRef.current = null
      }
    }
  }, [reloadSceneAndSolver])

  const pushHistoryEntry = React.useCallback((entry: CanvasHistoryEntry) => {
    if (historyBusyRef.current || !entry.changes.length) {
      return
    }
    setUndoStack((current) => [...current.slice(Math.max(0, current.length - HISTORY_LIMIT + 1)), entry])
    setRedoStack([])
  }, [])

  const persistHistoryChange = React.useCallback(
    async (change: CanvasHistoryChange, direction: 'undo' | 'redo') => {
      const desiredAction =
        direction === 'redo'
          ? change.kind
          : change.kind === 'create'
            ? 'delete'
            : change.kind === 'delete'
              ? 'create'
              : 'update'
      const item =
        change.kind === 'update'
          ? direction === 'redo'
            ? change.after
            : change.before
          : change.item
      const id = itemId(item)
      if (!id) {
        return { error: t('aurion.vplan_item_sem_id_para_resource', undefined, { resource: historyResourceLabel(change.resource) }) }
      }

      if (desiredAction === 'delete') {
        return apiClient.delete<any>(`${historyEndpoint(change.resource)}/${encodeURIComponent(id)}`)
      }
      if (desiredAction === 'create') {
        return apiClient.post<any>(historyEndpoint(change.resource), item)
      }
      return apiClient.put<any>(`${historyEndpoint(change.resource)}/${encodeURIComponent(id)}`, item)
    },
    []
  )

  const syncHistoryLocalChange = React.useCallback(
    (change: CanvasHistoryChange, direction: 'undo' | 'redo') => {
      const desiredAction =
        direction === 'redo'
          ? change.kind
          : change.kind === 'create'
            ? 'delete'
            : change.kind === 'delete'
              ? 'create'
              : 'update'
      const item =
        change.kind === 'update'
          ? direction === 'redo'
            ? change.after
            : change.before
          : change.item
      const store = useProjectStore.getState()
      if (desiredAction === 'delete') {
        store.removeItem(change.resource, itemId(item))
      } else {
        store.upsertItem(change.resource, item)
      }
    },
    []
  )

  const applyHistoryEntry = React.useCallback(
    async (entry: CanvasHistoryEntry, direction: 'undo' | 'redo') => {
      historyBusyRef.current = true
      setHistoryBusy(true)
      const changes =
        direction === 'undo'
          ? [...entry.changes].reverse()
          : [...entry.changes]

      for (const change of changes) {
        const response = await persistHistoryChange(change, direction)
        if (response.error) {
          historyBusyRef.current = false
          setHistoryBusy(false)
          onError(direction === 'undo' ? t('aurion.vplan_nao_foi_possivel_desfazer_esta_acao') : t('aurion.vplan_nao_foi_possivel_refazer_esta_acao'))
          onDebugLog?.(`history ${direction} failed: ${response.error}`, 'error')
          return false
        }
        syncHistoryLocalChange(change, direction)
      }

      await reloadSceneAndSolver()
      historyBusyRef.current = false
      setHistoryBusy(false)
      onStatus(direction === 'undo' ? t('aurion.vplan_desfeito_label', undefined, { label: entry.label }) : t('aurion.vplan_refeito_label', undefined, { label: entry.label }))
      onDebugLog?.(`history ${direction}: ${entry.label}`, 'success')
      return true
    },
    [onDebugLog, onError, onStatus, persistHistoryChange, reloadSceneAndSolver, syncHistoryLocalChange]
  )

  const undoCanvasHistory = React.useCallback(async () => {
    const entry = undoStack[undoStack.length - 1]
    if (!entry || historyBusy) {
      onStatus(t('aurion.vplan_nada_para_desfazer'))
      return
    }
    const ok = await applyHistoryEntry(entry, 'undo')
    if (!ok) return
    setUndoStack((current) => current.slice(0, -1))
    setRedoStack((current) => [...current, entry])
  }, [applyHistoryEntry, historyBusy, onStatus, undoStack])

  const redoCanvasHistory = React.useCallback(async () => {
    const entry = redoStack[redoStack.length - 1]
    if (!entry || historyBusy) {
      onStatus(t('aurion.vplan_nada_para_refazer'))
      return
    }
    const ok = await applyHistoryEntry(entry, 'redo')
    if (!ok) return
    setRedoStack((current) => current.slice(0, -1))
    setUndoStack((current) => [...current.slice(Math.max(0, current.length - HISTORY_LIMIT + 1)), entry])
  }, [applyHistoryEntry, historyBusy, onStatus, redoStack])
  const autoFitKey = React.useMemo(
    () =>
      `${activeViewId || 'default'}:${visibleWalls.length}:${visibleSurfaces.length}:${visibleStairs.length}:${visibleRoofs.length}:${planContentBounds.minX}:${planContentBounds.maxX}:${planContentBounds.minY}:${planContentBounds.maxY}:${canvasWidth}:${canvasHeight}`,
    [
      activeViewId,
      canvasHeight,
      canvasWidth,
      planContentBounds.maxX,
      planContentBounds.maxY,
      planContentBounds.minX,
      planContentBounds.minY,
      visibleRoofs.length,
      visibleStairs.length,
      visibleSurfaces.length,
      visibleWalls.length,
    ]
  )
  const lastAutoFitKeyRef = React.useRef<string | null>(null)
  const selectedWallFocusKey = React.useMemo(() => {
    if (!selectedWall?.id) {
      return ''
    }
    const bounds = wallBounds(selectedWall)
    if (!bounds) {
      return `${selectedWall.id}:none`
    }
    return `${selectedWall.id}:${bounds.minX}:${bounds.maxX}:${bounds.minY}:${bounds.maxY}:${canvasWidth}:${canvasHeight}`
  }, [
    canvasHeight,
    canvasWidth,
    selectedWall?.id,
    selectedWall?.thickness_m,
    selectedWall?.x1,
    selectedWall?.x2,
    selectedWall?.y1,
    selectedWall?.y2,
  ])
  const lastSelectedWallFocusKeyRef = React.useRef<string | null>(null)

  React.useEffect(() => {
    if (lastAutoFitKeyRef.current === autoFitKey) {
      return
    }
    if (viewportHasPlanTransform) {
      lastAutoFitKeyRef.current = autoFitKey
      return
    }
    viewportManager.fitToViewport(planContentBounds)
    lastAutoFitKeyRef.current = autoFitKey
  }, [autoFitKey, planContentBounds, viewportHasPlanTransform, viewportManager.fitToViewport])

  React.useEffect(() => {
    if (!selectedWall?.id || !selectedWallFocusKey) {
      lastSelectedWallFocusKeyRef.current = null
      return
    }
    if (lastSelectedWallFocusKeyRef.current === selectedWallFocusKey) {
      return
    }
    const bounds = wallBounds(selectedWall)
    viewportManager.focusSelection(selectedWall.id, (id) => {
      return id === selectedWall.id ? bounds : null
    })
    lastSelectedWallFocusKeyRef.current = selectedWallFocusKey
  }, [selectedWall?.id, selectedWallFocusKey, viewportManager.focusSelection])

  const selectWall = React.useCallback(
    (wallId: string | null) => {
      if (!wallId) {
        canvasSelectionChangeRef.current = true
        setSelectedElementIds([])
        onSelectElement(null)
        return
      }
      const rawWall = normalizedWalls.find((wall) => wall.id === wallId) ?? null
      const matched =
        effectiveSceneElements.find((element) => String(element?.id || '') === wallId) ??
        (rawWall
          ? {
              ...rawWall,
              type: 'wall',
              properties: rawWall,
            }
          : null)
      canvasSelectionChangeRef.current = true
      setSelectedElementIds(matched ? [wallId] : [])
      onSelectElement(matched)
    },
    [effectiveSceneElements, normalizedWalls, onSelectElement]
  )

  const selectionElementForId = React.useCallback(
    (elementId: string) => {
      const wall = normalizedWalls.find((item) => item.id === elementId)
      if (wall) {
        return (
            effectiveSceneElements.find((element) => String(element?.id || '') === elementId) ?? {
            ...wall,
            type: 'wall',
            name: `Parede ${wall.id}`,
            properties: wall,
          }
        )
      }
      const opening = visibleOpenings.find((item) => item.id === elementId)
      if (opening) {
        const source = effectiveSceneElements.find((element) => String(element?.id || '') === elementId)
        return (
          source ?? {
            ...opening.properties,
            id: opening.id,
            type: opening.type,
            name: opening.type === 'door' ? 'Porta' : 'Janela',
            properties: opening.properties,
          }
        )
      }
      const stair = visibleStairs.find((item) => item.id === elementId)
      if (stair) {
        return { ...stair.properties, id: stair.id, type: 'stair', name: 'Escada', properties: stair.properties }
      }
      const roof = visibleRoofs.find((item) => item.id === elementId)
      if (roof) {
        return { ...roof.properties, id: roof.id, type: 'roof', name: 'Telhado', properties: roof.properties }
      }
      const surface = visibleSurfaces.find((item) => item.id === elementId)
      if (surface) {
        return {
          ...surface.properties,
          id: surface.id,
          type: surface.type,
          name: surface.type === 'floor' ? 'Piso' : surface.type === 'slab' ? 'Laje' : 'Forro',
          properties: surface.properties,
        }
      }
      return null
    },
    [effectiveSceneElements, normalizedWalls, visibleOpenings, visibleRoofs, visibleStairs, visibleSurfaces]
  )

  const commitCanvasSelection = React.useCallback(
    (ids: string[], focusId?: string | null) => {
      const uniqueIds = Array.from(new Set(ids.filter(Boolean)))
      canvasSelectionChangeRef.current = true
      setSelectedElementIds(uniqueIds)
      const focused = focusId || uniqueIds[uniqueIds.length - 1] || null
      onSelectElement(focused ? selectionElementForId(focused) : null)
    },
    [onSelectElement, selectionElementForId]
  )

  const toggleCanvasSelection = React.useCallback(
    (elementId: string) => {
      const selected = selectedElementIds.includes(elementId)
        ? selectedElementIds.filter((id) => id !== elementId)
        : [...selectedElementIds, elementId]
      commitCanvasSelection(selected, selected.includes(elementId) ? elementId : selected[selected.length - 1] ?? null)
      onStatus(selected.length ? t('aurion.vplan_count_elemento_s_selecionado_s', undefined, { count: selected.length }) : t('aurion.vplan_selecao_limpa'))
    },
    [commitCanvasSelection, onStatus, selectedElementIds]
  )

  const selectElementFromCanvas = React.useCallback(
    (elementId: string | null, additive = false) => {
      if (!elementId) {
        commitCanvasSelection([], null)
        return
      }
      if (additive) {
        toggleCanvasSelection(elementId)
        return
      }
      commitCanvasSelection([elementId], elementId)
    },
    [commitCanvasSelection, toggleCanvasSelection]
  )

  const showClickFeedback = React.useCallback((screenPos: { x: number; y: number }) => {
    setClickFeedback({ x: screenPos.x, y: screenPos.y, opacity: 1 })
    if (clickFeedbackTimeoutRef.current) {
      clearTimeout(clickFeedbackTimeoutRef.current)
    }
    clickFeedbackTimeoutRef.current = setTimeout(() => setClickFeedback(null), 260)
  }, [])
  const deferCanvasStatus = React.useCallback(
    (message: string, debugMessage?: string) => {
      if (deferredStatusTimeoutRef.current) {
        clearTimeout(deferredStatusTimeoutRef.current)
      }
      deferredStatusTimeoutRef.current = setTimeout(() => {
        onStatus(message)
        if (debugMessage) {
          onDebugLog?.(debugMessage, 'info')
        }
      }, 0)
    },
    [onDebugLog, onStatus]
  )
  const screenPointFromEvent = React.useCallback((event: React.MouseEvent<SVGSVGElement> | React.WheelEvent<SVGSVGElement>) => {
    const rect = event.currentTarget.getBoundingClientRect()
    return {
      x: event.clientX - rect.left,
      y: event.clientY - rect.top,
    }
  }, [])
  const shouldStartViewportPan = React.useCallback(
    (event: React.MouseEvent<SVGSVGElement>) => event.button === 1 || event.altKey,
    []
  )

  const buildSnapFromPointer = React.useCallback(
    (event: React.MouseEvent<SVGSVGElement>) => {
      const screenPoint = screenPointFromEvent(event)
      const world = toWorld(screenPoint.x, screenPoint.y)
      const wallDragContext =
        directDrag && directDrag.kind !== 'opening'
          ? directDrag.kind === 'wall-start'
            ? { x: directDrag.wall.x2, y: directDrag.wall.y2 }
            : directDrag.kind === 'wall-end'
              ? { x: directDrag.wall.x1, y: directDrag.wall.y1 }
              : directDrag.origin
          : null
      const activePath = currentPathRef.current
      const activePathStart = activePath[0] ?? null
      const activePathEnd = activePath[activePath.length - 1] ?? null
      const pathSnapEndpoints = [activePathStart, activePathEnd].filter(
        (point): point is { x: number; y: number } => Boolean(point)
      )
      if (
        tool === 'wall' &&
        activePathStart &&
        activePath.length >= 3 &&
        Math.hypot(world.x - activePathStart.x, world.y - activePathStart.y) <= closeSnapToleranceM
      ) {
        const closeScreen = toScreen(activePathStart.x, activePathStart.y)
        return {
          screen: closeScreen,
          world: { x: activePathStart.x, y: activePathStart.y },
          label: 'endpoint',
        }
      }

      let snapped = snapWorldPoint(world, visibleWalls, planGridStep, {
        contextPoint: wallDragContext ?? dragStart ?? activePathEnd ?? draftStart ?? null,
        alignmentPoints: [...wallAlignmentPoints(visibleWalls), ...activePath],
        extraEndpoints: pathSnapEndpoints,
        tolerance: strongSnapToleranceM,
      })
      if (tool === 'wall' && activePathEnd && snapped.label !== 'endpoint') {
        const rawDx = world.x - activePathEnd.x
        const rawDy = world.y - activePathEnd.y
        if (Math.hypot(rawDx, rawDy) >= MIN_WALL_SEGMENT_M) {
          snapped =
            Math.abs(rawDx) >= Math.abs(rawDy)
              ? {
                  x: Number((Math.round(world.x / planGridStep) * planGridStep).toFixed(3)),
                  y: activePathEnd.y,
                  label: 'orthogonal',
                  distance: Math.abs(world.y - activePathEnd.y),
                  magnetic: true,
                }
              : {
                  x: activePathEnd.x,
                  y: Number((Math.round(world.y / planGridStep) * planGridStep).toFixed(3)),
                  label: 'orthogonal',
                  distance: Math.abs(world.x - activePathEnd.x),
                  magnetic: true,
                }
        }
      }
      if (tool === 'wall' && activePathStart && shouldCloseWallPath(activePath, snapped, closeSnapToleranceM)) {
        snapped = {
          x: activePathStart.x,
          y: activePathStart.y,
          label: 'endpoint',
          distance: Math.hypot(world.x - activePathStart.x, world.y - activePathStart.y),
          magnetic: true,
        }
      }
      const snappedScreen = toScreen(snapped.x, snapped.y)
      return {
        screen: snappedScreen,
        world: { x: snapped.x, y: snapped.y },
        label: snapped.label,
      }
    },
    [closeSnapToleranceM, directDrag, dragStart, draftStart, planGridStep, screenPointFromEvent, strongSnapToleranceM, toScreen, tool, toWorld, visibleWalls]
  )

  const createWall = React.useCallback(
    async (
      start: { x: number; y: number },
      end: { x: number; y: number },
      metadata: Record<string, any> = {}
    ) => {
      const usingDefaultWall = !activeCatalogWallSelection
      if (usingDefaultWall) {
        onArmCatalogWallSelection?.()
        onDebugLog?.('wall create using default catalog fallback', 'info')
      }

      const connectedStart = canonicalizeWallPoint(start, visibleWalls, strongSnapToleranceM)
      const connectedEnd = canonicalizeWallPoint(end, visibleWalls, strongSnapToleranceM)
      if (Math.hypot(connectedEnd.x - connectedStart.x, connectedEnd.y - connectedStart.y) < MIN_WALL_SEGMENT_M) {
        onError(t('aurion.vplan_a_parede_precisa_de_dois_pontos_distintos'))
        return null
      }

      const draftWallId = `W_${Date.now().toString(36).toUpperCase()}`
      const authoringDefaults = catalogWallDefaults(activeCatalogWallSelection)
      const payload = {
        id: draftWallId,
        level_id: activeLevelId,
        base_level_id: activeLevelId,
        top_level_id: topLevelId,
        x1: connectedStart.x,
        y1: connectedStart.y,
        x2: connectedEnd.x,
        y2: connectedEnd.y,
        start: { x: connectedStart.x, y: connectedStart.y },
        end: { x: connectedEnd.x, y: connectedEnd.y },
        height_m: activeLevelDeltaM || authoringDefaults.heightM,
        thickness_m: authoringDefaults.thicknessM,
        thickness: authoringDefaults.thicknessM,
        material: authoringDefaults.material,
        sinapi_code: authoringDefaults.sinapiCode,
        family_id: authoringDefaults.familyId,
        family_type: authoringDefaults.familyType,
        family_name: authoringDefaults.familyId,
        display_name: authoringDefaults.displayName,
        ifc_class: authoringDefaults.ifcClass,
        catalog: authoringDefaults.catalog,
        ...metadata,
      }

      const storedWall = payload
      useProjectStore.getState().upsertItem('walls', storedWall)
      upsertLocalFallbackItem('walls', storedWall)
      pushHistoryEntry({
        id: `hist_wall_create_${draftWallId}_${Date.now().toString(36)}`,
        label: t('aurion.vplan_criar_parede_id', undefined, { id: draftWallId }),
        changes: [{ kind: 'create', resource: 'walls', item: cloneHistoryItem(storedWall) }],
      })
      onStatus(
        usingDefaultWall
          ? t('aurion.vplan_parede_criada_clique_novamente_no_canvas_para_iniciar_a_proxima')
          : t('aurion.vplan_parede_criada_com_tipo_type_clique_novamente_para_iniciar_a_prox', undefined, { type: authoringDefaults.familyType || authoringDefaults.displayName || t('aurion.vplan_catalogado') })
      )
      onDebugLog?.(`wall created: ${draftWallId}`, 'success')
      selectWall(draftWallId)

      setBusy(true)
      const response = await apiClient.post<any>('/vesta/walls', payload)
      setBusy(false)
      if (response.error) {
        onDebugLog?.(`wall create kept in local ProjectStore fallback: ${response.error}`, 'warning')
        return storedWall
      }
      const createdWall =
        response.data?.item && typeof response.data.item === 'object'
          ? {
              ...response.data.item,
              start: response.data.item.start ?? payload.start,
              end: response.data.item.end ?? payload.end,
              thickness: response.data.item.thickness ?? payload.thickness,
            }
          : null
      if (createdWall) {
        useProjectStore.getState().upsertItem('walls', createdWall)
        upsertLocalFallbackItem('walls', createdWall)
        onSelectElement({
          ...createdWall,
          id: String(createdWall.id || draftWallId),
          type: 'wall',
          name: String(createdWall.display_name || createdWall.family_name || createdWall.id || draftWallId),
          properties: createdWall,
        })
      }
      return createdWall ?? storedWall
    },
    [activeCatalogWallSelection, activeLevelDeltaM, activeLevelId, onArmCatalogWallSelection, onDebugLog, onError, onSelectElement, onStatus, pushHistoryEntry, selectWall, strongSnapToleranceM, topLevelId, upsertLocalFallbackItem, visibleWalls]
  )

  const finishWallPolyline = React.useCallback(
    (message = t('aurion.vplan_desenho_de_parede_finalizado')) => {
      resetWallPath()
      setDraftStart(null)
      draftStartRef.current = null
      setDragStart(null)
      setDraftCursorWorld(null)
      setDraftLengthInput('')
      pendingDragStartRef.current = null
      dragCreateRef.current = false
      onStatus(message)
    },
    [onStatus, resetWallPath]
  )

  const beginWallPolyline = React.useCallback(
    (point: { x: number; y: number }) => {
      currentPathIdRef.current = `PATH_${Date.now().toString(36).toUpperCase()}`
      const startPoint = { x: Number(point.x.toFixed(3)), y: Number(point.y.toFixed(3)) }
      setWallPath([startPoint])
      setDraftStart(startPoint)
      draftStartRef.current = startPoint
      setDraftCursorWorld(startPoint)
      setDraftLengthInput('')
      deferCanvasStatus(t('aurion.vplan_desenho_iniciado_clique_os_proximos_cantos_aproxime_do_primeiro'), 'wall polyline started')
    },
    [deferCanvasStatus, setWallPath]
  )

  const commitWallPolylinePoint = React.useCallback(
    (point: { x: number; y: number }) => {
      const path = currentPathRef.current
      const lastPoint = path[path.length - 1] ?? draftStartRef.current
      if (!lastPoint) {
        beginWallPolyline(point)
        return
      }

      const firstPoint = path[0] ?? lastPoint
      const closesShape = shouldCloseWallPath(path, point, closeSnapToleranceM)
      const targetPoint = closesShape ? firstPoint : { x: Number(point.x.toFixed(3)), y: Number(point.y.toFixed(3)) }
      if (Math.hypot(targetPoint.x - lastPoint.x, targetPoint.y - lastPoint.y) < MIN_WALL_SEGMENT_M) {
        onError(t('aurion.vplan_a_parede_precisa_de_dois_pontos_distintos'))
        return
      }

      const pathId = currentPathIdRef.current ?? `PATH_${Date.now().toString(36).toUpperCase()}`
      currentPathIdRef.current = pathId
      void createWall(lastPoint, targetPoint, {
        polyline_id: pathId,
        path_index: Math.max(0, path.length - 1),
        path_closed: closesShape,
        shape_closed: closesShape,
      })

      if (closesShape) {
        finishWallPolyline(t('aurion.vplan_planta_fechada_com_count_parede_s_conectadas', undefined, { count: path.length }))
        setSnapPreview({
          world: targetPoint,
          screen: toScreen(targetPoint.x, targetPoint.y),
          label: 'endpoint',
        })
        return
      }

      const nextPath = path.length ? [...path, targetPoint] : [lastPoint, targetPoint]
      setWallPath(nextPath)
      setDraftStart(targetPoint)
      draftStartRef.current = targetPoint
      setDraftCursorWorld(targetPoint)
      setDraftLengthInput('')
      onStatus(t('aurion.vplan_parede_criada_proximo_segmento_iniciado_no_endpoint'))
    },
    [beginWallPolyline, closeSnapToleranceM, createWall, finishWallPolyline, onError, onStatus, setWallPath, toScreen]
  )

  const createOpening = React.useCallback(
    async (
      openingType: 'door' | 'window',
      point: { x: number; y: number },
      rawPoint?: { x: number; y: number }
    ) => {
      const hostWall =
        (rawPoint ? findNearestWall(rawPoint, visibleWalls, 0.9) : null) ??
        findNearestWall(point, visibleWalls, 0.9)
      if (!hostWall) {
        onError(openingType === 'door' ? t('aurion.vplan_clique_sobre_uma_parede_para_inserir_a_porta') : t('aurion.vplan_clique_sobre_uma_parede_para_inserir_a_janela'))
        onDebugLog?.(`opening ${openingType} failed: no host wall`, 'warning')
        return
      }

      const insertionPoint = projectPointToSegment(rawPoint ?? point, hostWall)
      const geometry = openingGeometryForPoint(openingType, hostWall, insertionPoint)
      const openingId = `${openingType === 'door' ? 'D' : 'WIN'}_${Date.now().toString(36).toUpperCase()}`
      const payload = {
        id: openingId,
        level_id: normalizeBimLevelId(hostWall.level_id || activeLevelId),
        wall_id: hostWall.id,
        host_id: hostWall.id,
        host_type: 'wall',
        offset_m: Number(geometry.offset.toFixed(3)),
        sill_m: openingType === 'door' ? 0 : 1.1,
        width_m: openingType === 'door' ? 0.9 : 1.2,
        height_m: openingType === 'door' ? 2.1 : 1,
        thickness_m: 0.04,
        frame_m: 0.06,
        swing_side: 'left',
        material: openingType === 'door' ? 'Wood' : 'Aluminum',
      }

      setBusy(true)
      const response = await apiClient.post<any>(openingType === 'door' ? '/vesta/doors' : '/vesta/windows', payload)
      setBusy(false)
      if (response.error) {
        onDebugLog?.(`opening ${openingType} using local ProjectStore fallback: ${response.error}`, 'warning')
      }

      const createdOpening =
        !response.error && response.data?.item && typeof response.data.item === 'object'
          ? response.data.item
          : payload
      const projectStore = useProjectStore.getState()
      projectStore.upsertItem(openingType === 'door' ? 'doors' : 'windows', createdOpening)
      upsertLocalFallbackItem(openingType === 'door' ? 'doors' : 'windows', createdOpening)
      pushHistoryEntry({
        id: `hist_${openingType}_create_${openingId}_${Date.now().toString(36)}`,
        label: t('aurion.vplan_criar_kind_id', undefined, { kind: openingType === 'door' ? t('aurion.vplan_porta') : t('aurion.vplan_janela'), id: String(createdOpening.id || openingId) }),
        changes: [
          {
            kind: 'create',
            resource: openingType === 'door' ? 'doors' : 'windows',
            item: cloneHistoryItem(createdOpening),
          },
        ],
      })
      const storedWall: Record<string, any> =
        projectStore.walls.find((wall) => String(wall?.id || '') === hostWall.id) ?? hostWall
      const storedOpenings = Array.isArray(storedWall.openings) ? storedWall.openings : []
      projectStore.upsertItem('walls', {
        ...storedWall,
        openings: [
          ...storedOpenings.filter((opening: any) => String(opening?.id || '') !== String(createdOpening.id || openingId)),
          {
            id: String(createdOpening.id || openingId),
            type: openingType,
            position: Number(createdOpening.offset_m ?? geometry.offset),
            offset_m: Number(createdOpening.offset_m ?? geometry.offset),
            width_m: Number(createdOpening.width_m ?? payload.width_m),
            height_m: Number(createdOpening.height_m ?? payload.height_m),
            sill_m: Number(createdOpening.sill_m ?? payload.sill_m),
          },
        ],
      })
      projectStore.broadcastToModules()

      if (!response.error) {
        await reloadSceneAndSolver()
      }
      onSelectElement({
        ...createdOpening,
        id: String(createdOpening.id || openingId),
        type: openingType,
        name: openingType === 'door' ? 'Porta' : 'Janela',
        properties: createdOpening,
      })
      onStatus(openingType === 'door' ? t('aurion.vplan_porta_inserida_na_parede_wall', undefined, { wall: hostWall.id }) : t('aurion.vplan_janela_inserida_na_parede_wall', undefined, { wall: hostWall.id }))
      onDebugLog?.(`opening ${openingType} created on ${hostWall.id}`, 'success')
    },
    [activeLevelId, onDebugLog, onError, onSelectElement, onStatus, pushHistoryEntry, reloadSceneAndSolver, upsertLocalFallbackItem, visibleWalls]
  )

  const createHorizontalElement = React.useCallback(
    async (kind: HorizontalTool, point: { x: number; y: number }) => {
      const idPrefix = kind === 'floor' ? 'FLOOR' : kind === 'slab' ? 'SLAB' : kind === 'ceiling' ? 'CEIL' : 'ROOF'
      const elementId = `${idPrefix}_${Date.now().toString(36).toUpperCase()}`
      const generatedFloor =
        kind === 'floor' || kind === 'slab'
          ? generateFloorFromWalls(visibleWalls, {
              id: elementId,
              levelId: activeLevelId,
              kind: kind === 'floor' ? 'floor' : 'slab',
              thicknessM: kind === 'floor' ? 0.08 : 0.12,
            })
          : null
      const generatedRoof =
        kind === 'roof'
          ? generateRoofFromWalls(visibleWalls, {
              id: elementId,
              baseLevelId: activeLevelId,
              topLevelId,
              levels,
              thicknessM: 0.12,
              slopeRatio: 0.18,
            })
          : null
      const polygon = (generatedRoof?.footprint ?? generatedFloor?.polygon ?? footprintFromWallsOrPoint(visibleWalls, point)) as number[][]
      const wallDependency = generatedRoof
        ? {
            generated_from: 'walls',
            dependency: generatedRoof.dependency,
            source_wall_ids: generatedRoof.source_wall_ids,
            bounded_by_wall_ids: generatedRoof.bounded_by_wall_ids,
            relation: generatedRoof.relation,
            closes_volume: true,
            valid_contour: true,
          }
        : generatedFloor
          ? {
              generated_from: 'walls',
              dependency: generatedFloor.dependency,
              source_wall_ids: generatedFloor.source_wall_ids,
              bounded_by_wall_ids: generatedFloor.bounded_by_wall_ids,
              relation: generatedFloor.relation,
              valid_contour: true,
              area_m2: generatedFloor.area_m2,
              perimeter_m: generatedFloor.perimeter_m,
            }
          : {}
      const endpoint =
        kind === 'ceiling' ? '/vesta/ceilings' : kind === 'roof' ? '/vesta/roofs' : '/vesta/slabs'
      const payload =
        kind === 'ceiling'
          ? {
              id: elementId,
              level_id: activeLevelId,
              base_level_id: activeLevelId,
              top_level_id: topLevelId,
              associated_level_id: topLevelId,
              polygon,
              height_m: Math.max(2.2, activeLevelDeltaM - 0.1),
              thickness_m: 0.04,
              material: 'Gypsum',
              ifc_class: 'IfcCovering',
              predefined_type: 'CEILING',
            }
          : kind === 'roof'
            ? {
                id: elementId,
                level_id: topLevelId,
                base_level_id: activeLevelId,
                top_level_id: topLevelId,
                footprint: polygon,
                polygon,
                slope_ratio: 0.18,
                height_m: Math.max(0.6, activeLevelDeltaM * 0.32),
                thickness_m: 0.12,
                material: 'Clay Tile',
                ifc_class: 'IfcRoof',
                predefined_type: 'ROOF',
                ...wallDependency,
              }
          : {
              id: elementId,
              level_id: activeLevelId,
              base_level_id: activeLevelId,
              polygon,
              thickness_m: kind === 'floor' ? 0.08 : 0.12,
              material: 'Concrete',
              element_kind: kind,
              ifc_class: 'IfcSlab',
              predefined_type: kind === 'floor' ? 'FLOOR' : 'BASESLAB',
              ...wallDependency,
            }

      setBusy(true)
      const response = await apiClient.post<any>(endpoint, payload)
      setBusy(false)
      if (response.error) {
        onDebugLog?.(`${kind} using local ProjectStore fallback: ${response.error}`, 'warning')
      }
      const created = !response.error && response.data?.item && typeof response.data.item === 'object' ? response.data.item : payload
      const resourceKey: CanvasHistoryResource =
        kind === 'ceiling' ? 'ceilings' : kind === 'roof' ? 'roofs' : 'slabs'
      useProjectStore.getState().upsertItem(resourceKey, created)
      upsertLocalFallbackItem(resourceKey, created)
      pushHistoryEntry({
        id: `hist_${kind}_create_${elementId}_${Date.now().toString(36)}`,
        label: t('aurion.vplan_criar_kind_id', undefined, { kind: kind === 'floor' ? t('aurion.vplan_piso') : kind === 'slab' ? t('aurion.vplan_laje') : kind === 'roof' ? t('aurion.vplan_telhado') : t('aurion.vplan_forro'), id: String(created.id || elementId) }),
        changes: [{ kind: 'create', resource: resourceKey, item: cloneHistoryItem(created) }],
      })
      if (!response.error) {
        await reloadSceneAndSolver()
      }
      onSelectElement({
        ...created,
        id: String(created.id || elementId),
        type: kind,
        name: kind === 'floor' ? 'Piso' : kind === 'slab' ? 'Laje' : kind === 'roof' ? 'Telhado' : 'Forro',
        properties: created,
      })
      onStatus(
        kind === 'floor'
          ? t('aurion.vplan_piso_criado_pelo_contorno_ativo')
          : kind === 'slab'
            ? t('aurion.vplan_laje_criada_pelo_contorno_ativo')
            : kind === 'roof'
              ? t('aurion.vplan_telhado_criado_e_vinculado_ao_topo')
              : t('aurion.vplan_forro_criado_e_vinculado_ao_nivel_superior')
      )
      onDebugLog?.(`${kind} created: ${created.id || elementId}`, 'success')
    },
    [activeLevelDeltaM, activeLevelId, levels, onDebugLog, onError, onSelectElement, onStatus, pushHistoryEntry, reloadSceneAndSolver, topLevelId, upsertLocalFallbackItem, visibleWalls]
  )

  const createStair = React.useCallback(
    async (point: { x: number; y: number }) => {
      const stairId = `STAIR_${Date.now().toString(36).toUpperCase()}`
      const steps = Math.max(3, Math.ceil(activeLevelDeltaM / 0.175))
      const payload = {
        id: stairId,
        base_level_id: activeLevelId,
        top_level_id: topLevelId,
        width_m: 1.2,
        steps,
        riser_m: Number((activeLevelDeltaM / steps).toFixed(4)),
        tread_m: 0.28,
        location_xy: [Number(point.x.toFixed(3)), Number(point.y.toFixed(3))],
        rotation_deg: 0,
        material: 'Concrete',
        auto_height: true,
        ifc_class: 'IfcStair',
      }
      setBusy(true)
      const response = await apiClient.post<any>('/vesta/stairs', payload)
      setBusy(false)
      if (response.error) {
        onDebugLog?.(`stair using local ProjectStore fallback: ${response.error}`, 'warning')
      }
      const created = !response.error && response.data?.item && typeof response.data.item === 'object' ? response.data.item : payload
      useProjectStore.getState().upsertItem('stairs', created)
      upsertLocalFallbackItem('stairs', created)
      pushHistoryEntry({
        id: `hist_stair_create_${stairId}_${Date.now().toString(36)}`,
        label: t('aurion.vplan_criar_escada_id', undefined, { id: String(created.id || stairId) }),
        changes: [{ kind: 'create', resource: 'stairs', item: cloneHistoryItem(created) }],
      })
      await reloadSceneAndSolver()
      onSelectElement({
        ...created,
        id: String(created.id || stairId),
        type: 'stair',
        name: 'Escada',
        properties: created,
      })
      onStatus(t('aurion.vplan_escada_criada_de_from_para_to', undefined, { from: activeLevelId, to: topLevelId }))
      onDebugLog?.(`stair created: ${created.id || stairId}`, 'success')
    },
    [activeLevelDeltaM, activeLevelId, onDebugLog, onError, onSelectElement, onStatus, pushHistoryEntry, reloadSceneAndSolver, topLevelId, upsertLocalFallbackItem]
  )

  const upsertWallResults = React.useCallback((items: any[], removeIds: string[] = []) => {
    const projectStore = useProjectStore.getState()
    removeIds.forEach((itemId) => projectStore.removeItem('walls', itemId))
    items.forEach((item) => {
      if (item && typeof item === 'object' && String(item.id || '').trim()) {
        projectStore.upsertItem('walls', item)
      }
    })
    projectStore.broadcastToModules()
  }, [])

  const moveWall = React.useCallback(
    async (wallId: string, deltaX: number, deltaY: number) => {
      setBusy(true)
      const response = await apiClient.post<any>('/vesta/grips/update', {
        target_type: 'wall',
        target_id: wallId,
        grip_kind: 'move',
        delta: [deltaX, deltaY],
      })
      setBusy(false)
      if (response.error) {
        onError(t('aurion.vplan_erro_ao_mover_parede'))
        onDebugLog?.(`wall move failed: ${response.error}`, 'error')
        return
      }
      const sourceWall = visibleWalls.find((wall) => wall.id === wallId)
      if (sourceWall) {
        const updatedWall = response.data?.item && typeof response.data.item === 'object'
          ? response.data.item
          : translatedWall(sourceWall, deltaX, deltaY)
        useProjectStore.getState().upsertItem('walls', updatedWall)
        pushHistoryEntry({
          id: `hist_wall_move_${wallId}_${Date.now().toString(36)}`,
          label: t('aurion.vplan_mover_parede_id', undefined, { id: wallId }),
          changes: [
            {
              kind: 'update',
              resource: 'walls',
              before: cloneHistoryItem(sourceWall),
              after: cloneHistoryItem(updatedWall),
            },
          ],
        })
      }
      await reloadSceneAndSolver()
      if (String(response.data?.stability || 'stable') === 'unstable') {
        onDebugLog?.(t('aurion.vplan_solver_instavel_apos_mover_a_parede_revise_constraints_e_depende'), 'warning')
      }
      onStatus(t('aurion.vplan_elemento_id_movido_com_grips_solver', undefined, { id: wallId }))
      onDebugLog?.(`wall created/edit event persisted: ${wallId}`, 'info')
      selectWall(wallId)
    },
    [onDebugLog, onError, onStatus, pushHistoryEntry, reloadSceneAndSolver, selectWall, visibleWalls]
  )

  const updateWallVertex = React.useCallback(
    async (wall: WallLike, vertexIndex: 0 | 1, position: { x: number; y: number }) => {
      const nextWall =
        vertexIndex === 0
          ? { ...wall, x1: Number(position.x.toFixed(3)), y1: Number(position.y.toFixed(3)) }
          : { ...wall, x2: Number(position.x.toFixed(3)), y2: Number(position.y.toFixed(3)) }
      if (wallLength(nextWall) < 0.05) {
        onError(t('aurion.vplan_a_parede_ficaria_curta_demais_para_manter_aberturas_e_ifc'))
        return
      }
      setBusy(true)
      const response = await apiClient.post<any>('/vesta/grips/update', {
        target_type: 'wall',
        target_id: wall.id,
        grip_kind: 'vertex',
        vertex_index: vertexIndex,
        position: [nextWall.x1, nextWall.y1, nextWall.x2, nextWall.y2].slice(vertexIndex === 0 ? 0 : 2, vertexIndex === 0 ? 2 : 4),
      })
      setBusy(false)
      if (response.error) {
        onError(t('aurion.vplan_erro_ao_editar_grip_da_parede'))
        onDebugLog?.(`wall vertex drag failed: ${response.error}`, 'error')
        return
      }
      const updated = response.data?.item && typeof response.data.item === 'object' ? response.data.item : nextWall
      upsertWallResults([updated])
      pushHistoryEntry({
        id: `hist_wall_vertex_${wall.id}_${Date.now().toString(36)}`,
        label: t('aurion.vplan_editar_grip_id', undefined, { id: wall.id }),
        changes: [
          {
            kind: 'update',
            resource: 'walls',
            before: cloneHistoryItem(wall),
            after: cloneHistoryItem(updated),
          },
        ],
      })
      await reloadSceneAndSolver()
      selectWall(wall.id)
      onStatus(t('aurion.vplan_grip_da_parede_id_ajustado_para_length_m', undefined, { id: wall.id, length: wallLength(updated).toFixed(2) }))
      onDebugLog?.(`wall vertex drag: ${wall.id}`, 'success')
    },
    [onDebugLog, onError, onStatus, pushHistoryEntry, reloadSceneAndSolver, selectWall, upsertWallResults]
  )

  const moveOpening = React.useCallback(
    async (opening: PlanOpening, point: { x: number; y: number }) => {
      const geometry = openingGeometryForPoint(opening.type, opening.wall, point)
      const resourceKey = opening.type === 'door' ? 'doors' : 'windows'
      const payload = {
        ...opening.properties,
        id: opening.id,
        level_id: String(opening.properties.level_id || opening.wall.level_id || activeLevelId),
        wall_id: opening.wall.id,
        host_id: opening.wall.id,
        host_type: 'wall',
        offset_m: Number(geometry.offset.toFixed(3)),
        sill_m: Number(opening.properties.sill_m ?? (opening.type === 'door' ? 0 : 1.1)),
        width_m: Number(opening.properties.width_m ?? opening.width),
        height_m: Number(opening.properties.height_m ?? (opening.type === 'door' ? 2.1 : 1)),
        thickness_m: Number(opening.properties.thickness_m ?? 0.04),
        frame_m: Number(opening.properties.frame_m ?? 0.06),
        material: String(opening.properties.material || (opening.type === 'door' ? 'Wood' : 'Aluminum')),
      }
      setBusy(true)
      const response = await apiClient.put<any>(`/vesta/${resourceKey}/${encodeURIComponent(opening.id)}`, payload)
      setBusy(false)
      if (response.error) {
        onError(opening.type === 'door' ? t('aurion.vplan_erro_ao_mover_porta') : t('aurion.vplan_erro_ao_mover_janela'))
        onDebugLog?.(`opening drag failed: ${response.error}`, 'error')
        return
      }
      const updated = response.data?.item && typeof response.data.item === 'object' ? response.data.item : payload
      const projectStore = useProjectStore.getState()
      projectStore.upsertItem(resourceKey, updated)
      pushHistoryEntry({
        id: `hist_opening_move_${opening.id}_${Date.now().toString(36)}`,
        label: t('aurion.vplan_mover_kind_id', undefined, { kind: opening.type === 'door' ? t('aurion.vplan_porta') : t('aurion.vplan_janela'), id: opening.id }),
        changes: [
          {
            kind: 'update',
            resource: resourceKey,
            before: cloneHistoryItem({ ...opening.properties, id: opening.id }),
            after: cloneHistoryItem(updated),
          },
        ],
      })
      await reloadSceneAndSolver()
      commitCanvasSelection([opening.id], opening.id)
      onStatus(t('aurion.vplan_kind_id_reposicionada_na_parede_wall', undefined, { kind: opening.type === 'door' ? t('aurion.door') : t('aurion.window'), id: opening.id, wall: opening.wall.id }))
      onDebugLog?.(`opening drag: ${opening.id}`, 'success')
    },
    [activeLevelId, commitCanvasSelection, onDebugLog, onError, onStatus, pushHistoryEntry, reloadSceneAndSolver]
  )

  const deleteSelectedWall = React.useCallback(async () => {
    if (!selectedWall?.id) {
      onStatus(t('aurion.vplan_nenhum_elemento_selecionado'))
      onDebugLog?.('Nenhum elemento selecionado', 'warning')
      return
    }
    const hostedOpeningChanges: CanvasHistoryChange[] = visibleOpenings
      .filter((opening) => opening.wall.id === selectedWall.id)
      .map((opening) => ({
        kind: 'delete',
        resource: opening.type === 'door' ? 'doors' : 'windows',
        item: cloneHistoryItem({ ...opening.properties, id: opening.id }),
      }))

    setBusy(true)
    const response = await apiClient.delete<any>(`/vesta/walls/${encodeURIComponent(selectedWall.id)}`)
    setBusy(false)
    if (response.error) {
      onError(t('aurion.vplan_nao_foi_possivel_remover_a_parede_agora'))
      onDebugLog?.(`wall delete failed: ${response.error}`, 'error')
      return
    }
    useProjectStore.getState().removeItem('walls', selectedWall.id)
    pushHistoryEntry({
      id: `hist_wall_delete_${selectedWall.id}_${Date.now().toString(36)}`,
      label: t('aurion.vplan_remover_parede_id', undefined, { id: selectedWall.id }),
      changes: [
        { kind: 'delete', resource: 'walls', item: cloneHistoryItem(selectedWall) },
        ...hostedOpeningChanges,
      ],
    })
    onSelectElement(null)
    if (!response.error) {
      await reloadSceneAndSolver()
    }
    onStatus(t('aurion.vplan_parede_id_removida_canvas_pronto_para_continuar', undefined, { id: selectedWall.id }))
    onDebugLog?.(`wall deleted: ${selectedWall.id}`, 'success')
  }, [onDebugLog, onError, onSelectElement, onStatus, pushHistoryEntry, reloadSceneAndSolver, selectedWall, visibleOpenings])

  const rotateWallAroundMidpoint = React.useCallback((wall: WallLike, angleDeg: number): WallLike => {
    const radians = (angleDeg * Math.PI) / 180
    const cos = Math.cos(radians)
    const sin = Math.sin(radians)
    const pivot = { x: (wall.x1 + wall.x2) * 0.5, y: (wall.y1 + wall.y2) * 0.5 }
    const rotate = (x: number, y: number) => {
      const dx = x - pivot.x
      const dy = y - pivot.y
      return {
        x: Number((pivot.x + dx * cos - dy * sin).toFixed(3)),
        y: Number((pivot.y + dx * sin + dy * cos).toFixed(3)),
      }
    }
    const start = rotate(wall.x1, wall.y1)
    const end = rotate(wall.x2, wall.y2)
    return { ...wall, x1: start.x, y1: start.y, x2: end.x, y2: end.y }
  }, [])

  const updateSelectedWallEnd = React.useCallback(
    async (mode: 'trim' | 'extend') => {
      if (!selectedWall) {
        onError(t('aurion.vplan_selecione_uma_parede_para_editar'))
        return
      }
      const direction = wallDirection(selectedWall)
      const delta = mode === 'extend' ? 0.5 : -0.5
      if (mode === 'trim' && direction.length <= 0.55) {
        onError(t('aurion.vplan_a_parede_ficaria_curta_demais_para_manter_aberturas_e_ifc'))
        return
      }
      const position = [
        Number((selectedWall.x2 + direction.dx * delta).toFixed(3)),
        Number((selectedWall.y2 + direction.dy * delta).toFixed(3)),
      ]
      setBusy(true)
      const response = await apiClient.post<any>('/vesta/grips/update', {
        target_type: 'wall',
        target_id: selectedWall.id,
        grip_kind: 'vertex',
        vertex_index: 1,
        position,
      })
      setBusy(false)
      if (response.error) {
        onError(mode === 'extend' ? t('aurion.vplan_erro_ao_estender_parede') : t('aurion.vplan_erro_ao_aparar_parede'))
        onDebugLog?.(`wall ${mode} failed: ${response.error}`, 'error')
        return
      }
      const updated = response.data?.item && typeof response.data.item === 'object'
        ? response.data.item
        : { ...selectedWall, x2: position[0], y2: position[1] }
      upsertWallResults([updated])
      pushHistoryEntry({
        id: `hist_wall_${mode}_${selectedWall.id}_${Date.now().toString(36)}`,
        label: t('aurion.vplan_action_parede_id', undefined, { action: mode === 'extend' ? t('aurion.vplan_estender') : t('aurion.vplan_aparar'), id: selectedWall.id }),
        changes: [
          {
            kind: 'update',
            resource: 'walls',
            before: cloneHistoryItem(selectedWall),
            after: cloneHistoryItem(updated),
          },
        ],
      })
      await reloadSceneAndSolver()
      selectWall(selectedWall.id)
      onStatus(mode === 'extend' ? t('aurion.vplan_parede_id_estendida_mantendo_relacoes', undefined, { id: selectedWall.id }) : t('aurion.vplan_parede_id_aparada_mantendo_relacoes', undefined, { id: selectedWall.id }))
      onDebugLog?.(`wall ${mode}: ${selectedWall.id}`, 'success')
    },
    [onDebugLog, onError, onStatus, pushHistoryEntry, reloadSceneAndSolver, selectWall, selectedWall, upsertWallResults]
  )

  const copySelectedWall = React.useCallback(async () => {
    if (!selectedWall) {
      onError(t('aurion.vplan_selecione_uma_parede_para_copiar'))
      return
    }
    const direction = wallDirection(selectedWall)
    const dx = Number((-direction.dy * Math.max(0.5, planGridStep)).toFixed(3))
    const dy = Number((direction.dx * Math.max(0.5, planGridStep)).toFixed(3))
    setBusy(true)
    const response = await apiClient.post<any>('/vesta/transform/copy', {
      target_type: 'wall',
      target_ids: [selectedWall.id],
      dx,
      dy,
      suffix: 'COPY',
    })
    setBusy(false)
    if (response.error) {
      onError(t('aurion.vplan_erro_ao_copiar_parede'))
      onDebugLog?.(`wall copy failed: ${response.error}`, 'error')
      return
    }
    const fallbackId = `${selectedWall.id}_COPY_01`
    const items = Array.isArray(response.data?.items) && response.data.items.length
      ? response.data.items
      : [{ ...translatedWall(selectedWall, dx, dy), id: fallbackId, copied_from: selectedWall.id, ifc_source_id: selectedWall.ifc_class || 'IfcWall' }]
    upsertWallResults(items)
    pushHistoryEntry({
      id: `hist_wall_copy_${selectedWall.id}_${Date.now().toString(36)}`,
      label: t('aurion.vplan_copiar_parede_id', undefined, { id: selectedWall.id }),
      changes: items.map((item) => ({ kind: 'create', resource: 'walls', item: cloneHistoryItem(item) })),
    })
    await reloadSceneAndSolver()
    selectWall(String(items[0]?.id || fallbackId))
    onStatus(t('aurion.vplan_parede_id_copiada_sem_perder_tipo_parametros_e_ifc', undefined, { id: selectedWall.id }))
    onDebugLog?.(`wall copy: ${selectedWall.id}`, 'success')
  }, [onDebugLog, onError, onStatus, planGridStep, pushHistoryEntry, reloadSceneAndSolver, selectWall, selectedWall, upsertWallResults])

  const rotateSelectedWall = React.useCallback(async () => {
    if (!selectedWall) {
      onError(t('aurion.vplan_selecione_uma_parede_para_rotacionar'))
      return
    }
    const pivot = [Number(((selectedWall.x1 + selectedWall.x2) * 0.5).toFixed(3)), Number(((selectedWall.y1 + selectedWall.y2) * 0.5).toFixed(3))]
    setBusy(true)
    const response = await apiClient.post<any>('/vesta/transform/rotate', {
      target_type: 'wall',
      target_ids: [selectedWall.id],
      angle_deg: 90,
      pivot,
    })
    setBusy(false)
    if (response.error) {
      onError(t('aurion.vplan_erro_ao_rotacionar_parede'))
      onDebugLog?.(`wall rotate failed: ${response.error}`, 'error')
      return
    }
    const updated = Array.isArray(response.data?.items) && response.data.items[0]
      ? response.data.items[0]
      : rotateWallAroundMidpoint(selectedWall, 90)
    upsertWallResults([updated])
    pushHistoryEntry({
      id: `hist_wall_rotate_${selectedWall.id}_${Date.now().toString(36)}`,
      label: t('aurion.vplan_rotacionar_parede_id', undefined, { id: selectedWall.id }),
      changes: [
        {
          kind: 'update',
          resource: 'walls',
          before: cloneHistoryItem(selectedWall),
          after: cloneHistoryItem(updated),
        },
      ],
    })
    await reloadSceneAndSolver()
    selectWall(selectedWall.id)
    onStatus(t('aurion.vplan_parede_id_rotacionada_com_abertura_e_constraints_recalculadas', undefined, { id: selectedWall.id }))
    onDebugLog?.(`wall rotate: ${selectedWall.id}`, 'success')
  }, [onDebugLog, onError, onStatus, pushHistoryEntry, reloadSceneAndSolver, rotateWallAroundMidpoint, selectWall, selectedWall, upsertWallResults])

  const splitSelectedWall = React.useCallback(async () => {
    if (!selectedWall) {
      onError(t('aurion.vplan_selecione_uma_parede_para_dividir'))
      return
    }
    setBusy(true)
    const response = await apiClient.post<any>('/vesta/walls/split', {
      wall_id: selectedWall.id,
      split_distances_m: [],
      preserve_original: false,
    })
    setBusy(false)
    if (response.error) {
      onError(t('aurion.vplan_erro_ao_dividir_parede'))
      onDebugLog?.(`wall split failed: ${response.error}`, 'error')
      return
    }
    const direction = wallDirection(selectedWall)
    const midpoint = wallPointAtOffset(selectedWall, direction.length * 0.5)
    const fallbackItems = [
      { ...selectedWall, id: `${selectedWall.id}_SEG_01`, x2: midpoint.x, y2: midpoint.y, segmented_from: selectedWall.id },
      { ...selectedWall, id: `${selectedWall.id}_SEG_02`, x1: midpoint.x, y1: midpoint.y, segmented_from: selectedWall.id },
    ]
    const items = Array.isArray(response.data?.items) && response.data.items.length ? response.data.items : fallbackItems
    upsertWallResults(items, response.data?.deleted_original === false ? [] : [selectedWall.id])
    pushHistoryEntry({
      id: `hist_wall_split_${selectedWall.id}_${Date.now().toString(36)}`,
      label: t('aurion.vplan_dividir_parede_id', undefined, { id: selectedWall.id }),
      changes: [
        ...(response.data?.deleted_original === false
          ? []
          : [{ kind: 'delete', resource: 'walls', item: cloneHistoryItem(selectedWall) } as CanvasHistoryChange]),
        ...items.map((item) => ({ kind: 'create', resource: 'walls', item: cloneHistoryItem(item) } as CanvasHistoryChange)),
      ],
    })
    await reloadSceneAndSolver()
    selectWall(String(items[0]?.id || ''))
    onStatus(t('aurion.vplan_parede_id_dividida_em_segmentos_vinculados', undefined, { id: selectedWall.id }))
    onDebugLog?.(`wall split: ${selectedWall.id}`, 'success')
  }, [onDebugLog, onError, onStatus, pushHistoryEntry, reloadSceneAndSolver, selectWall, selectedWall, upsertWallResults])

  const previewConstraint = React.useCallback(
    (relationship: ConstraintAction | null) => {
      if (!relationship) {
        setConstraintPreview(null)
        return
      }
      const preview = buildConstraintPreview(relationship, selectedWall, referenceWall)
      setConstraintPreview(preview)
    },
    [referenceWall, selectedWall]
  )

  const applyInlineProperties = React.useCallback(async () => {
    if (!selectedInlineElement) {
      onStatus(t('aurion.vplan_selecione_um_elemento_para_editar_propriedades'))
      return
    }
    const width = parseMetersInput(inlineDraft.width)
    const height = parseMetersInput(inlineDraft.height)
    const offset = parseMetersInput(inlineDraft.offset)
    const level = normalizeBimLevelId(inlineDraft.level || activeLevelId)
    const material = inlineDraft.material.trim() || selectedInlineElement.material
    if (!Number.isFinite(width) || width <= 0 || !Number.isFinite(height) || height <= 0 || !Number.isFinite(offset) || offset < 0) {
      onError(t('aurion.vplan_largura_altura_e_offset_precisam_ser_valores_validos'))
      return
    }

    if (selectedInlineElement.kind === 'wall' && selectedWall) {
      const payload = {
        ...selectedWall,
        id: selectedWall.id,
        level_id: level,
        base_level_id: level,
        x1: selectedWall.x1,
        y1: selectedWall.y1,
        x2: selectedWall.x2,
        y2: selectedWall.y2,
        top_level_id: null,
        height_override: true,
        height_m: Number(height.toFixed(3)),
        thickness_m: Number(width.toFixed(3)),
        base_offset_m: Number(offset.toFixed(3)),
        offset_m: Number(offset.toFixed(3)),
        material,
      }
      setBusy(true)
      const response = await apiClient.put<any>(`/vesta/walls/${encodeURIComponent(selectedWall.id)}`, payload)
      setBusy(false)
      if (response.error) {
        onError(t('aurion.vplan_erro_ao_atualizar_propriedades_da_parede'))
        onDebugLog?.(`inline wall properties failed: ${response.error}`, 'error')
        return
      }
      const updated = response.data?.item && typeof response.data.item === 'object' ? response.data.item : payload
      upsertWallResults([updated])
      pushHistoryEntry({
        id: `hist_wall_props_${selectedWall.id}_${Date.now().toString(36)}`,
        label: t('aurion.vplan_editar_propriedades_id', undefined, { id: selectedWall.id }),
        changes: [
          {
            kind: 'update',
            resource: 'walls',
            before: cloneHistoryItem(selectedWall),
            after: cloneHistoryItem(updated),
          },
        ],
      })
      await reloadSceneAndSolver()
      commitCanvasSelection([selectedWall.id], selectedWall.id)
      onStatus(t('aurion.vplan_propriedades_da_parede_id_atualizadas_inline', undefined, { id: selectedWall.id }))
      onDebugLog?.(`inline wall properties: ${selectedWall.id}`, 'success')
      return
    }

    if ((selectedInlineElement.kind === 'door' || selectedInlineElement.kind === 'window') && selectedOpening) {
      const resourceKey = selectedOpening.type === 'door' ? 'doors' : 'windows'
      const payload = {
        ...selectedOpening.properties,
        id: selectedOpening.id,
        level_id: level,
        wall_id: selectedOpening.wall.id,
        host_id: selectedOpening.wall.id,
        host_type: 'wall',
        offset_m: Number(offset.toFixed(3)),
        sill_m: Number(selectedOpening.properties.sill_m ?? (selectedOpening.type === 'door' ? 0 : 1.1)),
        width_m: Number(width.toFixed(3)),
        height_m: Number(height.toFixed(3)),
        thickness_m: Number(selectedOpening.properties.thickness_m ?? 0.04),
        frame_m: Number(selectedOpening.properties.frame_m ?? 0.06),
        material,
      }
      setBusy(true)
      const response = await apiClient.put<any>(`/vesta/${resourceKey}/${encodeURIComponent(selectedOpening.id)}`, payload)
      setBusy(false)
      if (response.error) {
        onError(selectedOpening.type === 'door' ? t('aurion.vplan_erro_ao_atualizar_porta') : t('aurion.vplan_erro_ao_atualizar_janela'))
        onDebugLog?.(`inline opening properties failed: ${response.error}`, 'error')
        return
      }
      const updated = response.data?.item && typeof response.data.item === 'object' ? response.data.item : payload
      useProjectStore.getState().upsertItem(resourceKey, updated)
      pushHistoryEntry({
        id: `hist_opening_props_${selectedOpening.id}_${Date.now().toString(36)}`,
        label: t('aurion.vplan_editar_kind_id', undefined, { kind: selectedOpening.type === 'door' ? t('aurion.vplan_porta') : t('aurion.vplan_janela'), id: selectedOpening.id }),
        changes: [
          {
            kind: 'update',
            resource: resourceKey,
            before: cloneHistoryItem({ ...selectedOpening.properties, id: selectedOpening.id }),
            after: cloneHistoryItem(updated),
          },
        ],
      })
      await reloadSceneAndSolver()
      commitCanvasSelection([selectedOpening.id], selectedOpening.id)
      onStatus(t('aurion.vplan_kind_id_atualizada_inline', undefined, { kind: selectedOpening.type === 'door' ? t('aurion.door') : t('aurion.window'), id: selectedOpening.id }))
      onDebugLog?.(`inline opening properties: ${selectedOpening.id}`, 'success')
      return
    }

    if (selectedInlineElement.kind === 'roof' && selectedRoof) {
      const payload = {
        ...selectedRoof.properties,
        id: selectedRoof.id,
        level_id: level,
        top_level_id: level,
        footprint: selectedRoof.footprint,
        polygon: selectedRoof.footprint,
        slope_ratio: Number(width.toFixed(3)),
        height_m: Number(height.toFixed(3)),
        material,
      }
      setBusy(true)
      const response = await apiClient.put<any>(`/vesta/roofs/${encodeURIComponent(selectedRoof.id)}`, payload)
      setBusy(false)
      if (response.error) {
        onError(t('aurion.vplan_erro_ao_atualizar_telhado'))
        onDebugLog?.(`inline roof properties failed: ${response.error}`, 'error')
        return
      }
      const updated = response.data?.item && typeof response.data.item === 'object' ? response.data.item : payload
      useProjectStore.getState().upsertItem('roofs', updated)
      pushHistoryEntry({
        id: `hist_roof_props_${selectedRoof.id}_${Date.now().toString(36)}`,
        label: t('aurion.vplan_editar_telhado_id', undefined, { id: selectedRoof.id }),
        changes: [
          {
            kind: 'update',
            resource: 'roofs',
            before: cloneHistoryItem(selectedRoof.properties),
            after: cloneHistoryItem(updated),
          },
        ],
      })
      await reloadSceneAndSolver()
      commitCanvasSelection([selectedRoof.id], selectedRoof.id)
      onStatus(t('aurion.vplan_telhado_id_atualizado', undefined, { id: selectedRoof.id }))
      onDebugLog?.(`inline roof properties: ${selectedRoof.id}`, 'success')
    }
  }, [
    activeLevelId,
    commitCanvasSelection,
    inlineDraft.height,
    inlineDraft.level,
    inlineDraft.material,
    inlineDraft.offset,
    inlineDraft.width,
    onDebugLog,
    onError,
    onStatus,
    pushHistoryEntry,
    reloadSceneAndSolver,
    selectedInlineElement,
    selectedOpening,
    selectedRoof,
    selectedWall,
    upsertWallResults,
  ])

  const applyFixedLength = React.useCallback(async () => {
    if (!selectedWall) {
      onError(t('aurion.vplan_selecione_uma_parede_para_editar_a_cota'))
      return
    }
    const length = parseMetersInput(lengthDraft)
    if (!Number.isFinite(length) || length <= 0.05) {
      onError(t('aurion.vplan_informe_um_comprimento_valido_em_metros'))
      return
    }
    setBusy(true)
    const response = await apiClient.post<any>('/vesta/solver/apply', {
      project_id: projectId || 'default',
      relationship: 'fixed',
      target_id: selectedWall.id,
      length_m: length,
    })
    setBusy(false)
    if (response.error) {
      onError(t('aurion.vplan_erro_ao_aplicar_cota'))
      onDebugLog?.(`solver fixed failed: ${response.error}`, 'error')
      return
    }
    await reloadSceneAndSolver()
    const updatedWall = response.data?.item && typeof response.data.item === 'object'
      ? response.data.item
      : resizedWallFromStart(selectedWall, length)
    pushHistoryEntry({
      id: `hist_wall_length_${selectedWall.id}_${Date.now().toString(36)}`,
      label: t('aurion.vplan_ajustar_comprimento_id', undefined, { id: selectedWall.id }),
      changes: [
        {
          kind: 'update',
          resource: 'walls',
          before: cloneHistoryItem(selectedWall),
          after: cloneHistoryItem(updatedWall),
        },
      ],
    })
    setConstraintPreview(null)
    if (String(response.data?.stability || 'stable') === 'unstable') {
      onDebugLog?.(t('aurion.vplan_solver_instavel_apos_aplicar_a_cota_revise_as_constraints_antes'), 'warning')
    }
    onStatus(t('aurion.vplan_comprimento_da_parede_id_ajustado_para_length_m', undefined, { id: selectedWall.id, length: length.toFixed(2) }))
    onDebugLog?.(`solver apply fixed: ${selectedWall.id}`, 'success')
  }, [lengthDraft, onDebugLog, onError, onStatus, projectId, pushHistoryEntry, reloadSceneAndSolver, selectedWall])

  const applyWallConstraint = React.useCallback(
    async (relationship: ConstraintAction) => {
      if (!selectedWall) {
        onError(t('aurion.vplan_selecione_uma_parede_para_aplicar_constraint'))
        return
      }
      if (relationship !== 'horizontal' && relationship !== 'vertical' && relationship !== 'lock' && !referenceWall?.id) {
        onError(t('aurion.vplan_nao_ha_parede_de_referencia_suficiente_para_esta_constraint'))
        return
      }
      const referenceDistance =
        referenceWall
          ? Math.max(
              0.1,
              Math.hypot(
                (selectedWall.x1 + selectedWall.x2) * 0.5 - (referenceWall.x1 + referenceWall.x2) * 0.5,
                (selectedWall.y1 + selectedWall.y2) * 0.5 - (referenceWall.y1 + referenceWall.y2) * 0.5
              )
            )
          : 0.3
      setBusy(true)
      const response = await apiClient.post<any>('/vesta/solver/apply', {
        project_id: projectId || 'default',
        relationship,
        target_id: selectedWall.id,
        params:
          relationship === 'lock'
            ? {
                wall_id: selectedWall.id,
                x1: selectedWall.x1,
                y1: selectedWall.y1,
                x2: selectedWall.x2,
                y2: selectedWall.y2,
              }
            : relationship === 'horizontal' || relationship === 'vertical'
              ? {}
            : {
                wall_id_1: referenceWall?.id,
                wall_id_2: selectedWall.id,
                distance_m: relationship === 'offset' ? Number(referenceDistance.toFixed(3)) : undefined,
              },
      })
      setBusy(false)
      if (response.error) {
        onError(t('aurion.vplan_erro_ao_aplicar_constraint'))
        onDebugLog?.(`solver apply ${relationship} failed: ${response.error}`, 'error')
        return
      }
      await reloadSceneAndSolver()
      setConstraintPreview(null)
      if (String(response.data?.stability || 'stable') === 'unstable') {
        onDebugLog?.(t('aurion.vplan_constraint_aplicada_com_aviso_de_estabilidade_verifique_o_solver'), 'warning')
      }
      onStatus(t('aurion.vplan_constraint_relationship_aplicada_no_authoring_do_vesta', undefined, { relationship }))
      onDebugLog?.(`solver apply ${relationship}: ${selectedWall.id}`, 'success')
    },
    [onDebugLog, onError, onStatus, projectId, referenceWall, reloadSceneAndSolver, selectedWall]
  )

  const createView = React.useCallback(
    async (viewType: 'floor_plan' | '3d' | 'section' | 'elevation') => {
      setBusy(true)
      const response = await apiClient.post<any>('/vesta/views/create', {
        project_id: projectId || 'default',
        name:
          viewType === 'floor_plan'
            ? 'Planta baixa'
            : viewType === '3d'
              ? '3D'
              : viewType === 'section'
                ? 'Corte'
                : 'Elevação',
        view_type: viewType,
        level_id: activeLevelId,
        isolate_element_ids: selectedWall ? [selectedWall.id] : [],
        section_box: viewType === 'section',
      })
      setBusy(false)
      if (response.error) {
        onError(t('aurion.vesta_erro_ao_carregar_cena'))
        onDebugLog?.(`view create failed: ${response.error}`, 'error')
        return
      }
      const nextViews = mergeDefaultViews(Array.isArray(response.data?.items) ? response.data.items : views)
      setViews(nextViews)
      setActiveViewId(String(response.data?.active_view_id || response.data?.item?.id || ''))
      setViewportViewType(viewType === '3d' ? '3d' : 'plan')
      setViewportLevelId(activeLevelId)
      setViewMode(viewType === '3d' ? '3d' : '2d')
      onStatus(t('aurion.vplan_vista_kind_criada_no_project_browser', undefined, { kind: viewType === 'floor_plan' ? t('aurion.floor_plan') : viewType === 'section' ? t('aurion.section') : viewType === 'elevation' ? t('aurion.elevation') : '3D' }))
      onDebugLog?.(`view created: ${viewType}`, 'success')
    },
    [activeLevelId, onDebugLog, onError, onStatus, projectId, selectedWall, setViewMode, setViewportLevelId, setViewportViewType, views]
  )

  const handleViewSwitch = React.useCallback(
    (view: ViewItem) => {
      setActiveViewId(view.id)
      setViewportViewType(view.view_type === '3d' ? '3d' : 'plan')
      if (view.level_id) {
        setViewportLevelId(view.level_id)
      }
      setViewMode(view.view_type === '3d' ? '3d' : '2d')
      onStatus(t('aurion.vplan_vista_name_ativa', undefined, { name: view.name }))
      onDebugLog?.(`view switched: ${view.name}`, 'info')
    },
    [onDebugLog, onStatus, setViewMode, setViewportLevelId, setViewportViewType]
  )

  const projectBrowserSections = React.useMemo<ProjectBrowserSection[]>(() => {
    const viewItemsFor = (viewType: string) =>
      views
        .filter((view) => String(view.view_type || '') === viewType)
        .map((view) => ({
          id: view.id,
          label: view.name,
          meta: t('aurion.vplan_levelbox', undefined, { level: view.level_id ? normalizeBimLevelId(view.level_id) : activeScaleLabel, box: view.section_box ? t('aurion.vplan_caixa_de_corte') : '' }),
          active: activeViewId === view.id,
          onClick: () => handleViewSwitch(view),
        }))

    const levels = normalizedLevels.map((level) => level.id)
    const typeCounts: Record<string, number> = {}
    const disciplines: string[] = []
    const revitSections: ProjectBrowserSection[] = [
      {
        id: 'project',
        title: t('app.project'),
        items: [
          {
            id: 'project-root',
            label: 'Aurion BIM',
            meta: t('aurion.vplan_walls_parede_s_openings_abertura_s', undefined, { walls: normalizedWalls.length, openings: visibleOpenings.length }),
          },
        ],
      },
      { id: 'floor_plans', title: t('aurion.vplan_plantas'), items: viewItemsFor('floor_plan'), emptyLabel: t('aurion.vplan_sem_plantas') },
      {
        id: 'sections',
        title: t('aurion.vesta_cortes'),
        items: viewItemsFor('section'),
        emptyLabel: t('aurion.vplan_sem_cortes'),
        actions: [{ id: 'section', label: 'CS', onClick: () => void createView('section') }],
      },
      { id: 'elevations', title: t('aurion.vplan_fachadas'), items: viewItemsFor('elevation'), emptyLabel: t('aurion.vplan_sem_fachadas') },
      { id: 'view3d', title: '3D', items: viewItemsFor('3d'), emptyLabel: t('aurion.vplan_sem_vista_3d') },
      {
        id: 'quantities',
        title: t('aurion.vplan_quantitativos'),
        items: [
          { id: 'q-walls', label: t('aurion.walls'), meta: `${normalizedWalls.length}` },
          { id: 'q-openings', label: t('aurion.vplan_portas_e_janelas'), meta: `${visibleOpenings.length}` },
          { id: 'q-stairs', label: t('aurion.bimv_escadas'), meta: `${normalizedStairs.length}` },
          { id: 'q-roofs', label: t('aurion.vesta_telhados'), meta: `${normalizedRoofs.length}` },
        ],
      },
      {
        id: 'levels',
        title: t('aurion.vplan_niveis'),
        items: normalizedLevels.map((level) => ({
          id: level.id,
          label: level.id === 'level_-1' ? t('aurion.vulcano_tool_foundation') : level.id === 'level_0' ? t('aurion.vplan_terreo') : level.id === 'level_1' ? t('aurion.vplan_pav_1') : level.id,
          meta: t('aurion.vplan_elevation_m_count_parede_s', undefined, { elevation: level.elevation_m.toFixed(2), count: normalizedWalls.filter((wall) => normalizeBimLevelId(wall.level_id) === level.id).length }),
          active: activeLevelId === level.id,
          onClick: () => {
            setViewportLevelId(level.id)
            onStatus(t('aurion.vplan_nivel_label_ativo', undefined, { label: level.id === 'level_-1' ? t('aurion.vulcano_tool_foundation') : level.id === 'level_0' ? t('aurion.vplan_terreo') : level.id === 'level_1' ? t('aurion.vplan_pav_1') : level.id }))
          },
        })),
      },
    ]
    return revitSections

    return [
      {
        id: 'views',
        title: t('aurion.views'),
        items: views.map((view) => ({
          id: view.id,
          label: view.name,
          meta: t('aurion.vplan_typebox_scale', undefined, { type: view.view_type, box: view.section_box ? t('aurion.vplan_caixa_de_corte') : '', scale: activeScaleLabel }),
          active: activeViewId === view.id,
          onClick: () => handleViewSwitch(view),
        })),
        emptyLabel: t('aurion.vplan_crie_uma_vista_para_iniciar_o_browser'),
        actions: [
          { id: 'plan', label: t('aurion.plan_view'), onClick: () => void createView('floor_plan') },
          { id: '3d', label: '3D', onClick: () => void createView('3d') },
          { id: 'section', label: t('aurion.section'), onClick: () => void createView('section') },
          { id: 'elevation', label: t('aurion.elevation'), onClick: () => void createView('elevation') },
        ],
      },
      {
        id: 'levels',
        title: t('aurion.levels'),
        items: levels.map((levelId) => ({
          id: levelId,
          label: levelId === 'level_0' ? t('aurion.vplan_terreo_2') : levelId === 'level_1' ? t('aurion.vplan_superior') : levelId,
          meta: t('aurion.vplan_count_parede_s_grid_stepm', undefined, { count: normalizedWalls.filter((wall) => normalizeBimLevelId(wall.level_id) === levelId).length, step: planGridStep }),
          active: activeLevelId === levelId,
          onClick: () => {
            setViewportLevelId(levelId)
            onStatus(t('aurion.vplan_nivel_label_ativo_2', undefined, { label: levelId === 'level_0' ? t('aurion.vplan_terreo_2') : levelId === 'level_1' ? t('aurion.vplan_superior') : levelId }))
          },
        })),
        emptyLabel: t('aurion.vplan_sem_niveis_carregados'),
      },
      {
        id: 'categories',
        title: t('aurion.vplan_categorias'),
        items: Object.entries(typeCounts)
          .sort((left, right) => right[1] - left[1])
          .slice(0, 4)
          .map(([type, count]) => ({
            id: type,
            label: type,
            meta: t('aurion.console_selected_items_template', undefined, { count }),
          })),
        emptyLabel: t('aurion.vplan_canvas_vazio_e_pronto_para_modelagem'),
      },
      {
        id: 'disciplines',
        title: t('aurion.disciplines'),
        items: (disciplines.length ? disciplines : ['architecture']).map((discipline) => ({
          id: discipline,
          label: discipline === 'architecture' ? t('aurion.workspace_architecture_label') : discipline,
          meta: discipline === 'architecture' ? t('aurion.vplan_authoring_ativo') : t('aurion.vplan_federacao_visivel'),
        })),
      },
    ]
  }, [activeLevelId, activeScaleLabel, activeViewId, createView, handleViewSwitch, normalizedWalls, onStatus, planGridStep, sceneElements, setViewportLevelId, views])

  const sprint121Documentation = React.useMemo(() => getProjectDocumentationPackage(), [projectRevision])
  const sprint121PlanView = sprint121Documentation.views.find((view) => view.type === 'plan')
  const sprint121Sheet = sprint121Documentation.sheets[0]
  const sprint121StatusLabel = sprint121Documentation.sheetConsistency.valid ? t('aurion.sheet_consistent') : t('aurion.main_step_review')

  const draftPreviewWall = React.useMemo(() => {
    const start = dragStart ?? draftStart
    const end = draftCursorWorld ?? snapPreview?.world ?? null
    if (!start || !end || Math.hypot(end.x - start.x, end.y - start.y) < 0.02) {
      return null
    }
    return {
      id: 'draft_preview',
      x1: start.x,
      y1: start.y,
      x2: end.x,
      y2: end.y,
      level_id: activeLevelId,
      height_m: 2.8,
      thickness_m: 0.15,
      material: 'Preview',
    }
  }, [activeLevelId, draftCursorWorld, draftStart, dragStart, snapPreview?.world])

  const temporaryDimensionWall = React.useMemo(
    () => moveGhostWall ?? draftPreviewWall ?? selectedWall,
    [draftPreviewWall, moveGhostWall, selectedWall]
  )

  const temporaryDimension = React.useMemo(
    () => (temporaryDimensionWall ? buildWallDimensionGeometry(temporaryDimensionWall) : null),
    [temporaryDimensionWall]
  )

  const automaticWallDimensions = React.useMemo(
    () =>
      visibleWalls
        .filter((wall) => wall.id !== temporaryDimensionWall?.id)
        .map((wall, index) => ({
          id: wall.id,
          geometry: buildWallDimensionGeometry(wall, 0.34 + (index % 3) * 0.08),
        }))
        .filter((item): item is { id: string; geometry: NonNullable<ReturnType<typeof buildWallDimensionGeometry>> } =>
          Boolean(item.geometry)
        ),
    [temporaryDimensionWall?.id, visibleWalls]
  )

  const interElementDimension = React.useMemo(
    () => (selectedWall && referenceWall ? buildWallToWallDimensionGeometry(referenceWall, selectedWall) : null),
    [referenceWall, selectedWall]
  )

  React.useEffect(() => {
    const toolLabel =
      tool === 'wall'
        ? t('aurion.wall')
        : tool === 'floor'
          ? t('aurion.editor_floor')
          : tool === 'slab'
            ? t('aurion.slab')
            : tool === 'ceiling'
              ? t('aurion.ceiling')
              : tool === 'stair'
                ? t('aurion.stairs')
                : tool === 'door'
                  ? t('aurion.door')
                  : tool === 'window'
                    ? t('aurion.window')
                    : tool === 'move'
                      ? t('aurion.cmd_mod_mover')
                      : t('aurion.select')
    setShellHud({
      toolLabel,
      modeLabel:
        tool === 'wall'
          ? t('aurion.vplan_modo_parede')
          : tool === 'floor'
            ? t('aurion.vplan_modo_piso')
          : tool === 'slab'
            ? t('aurion.vplan_modo_laje')
          : tool === 'ceiling'
            ? t('aurion.vplan_modo_forro')
          : tool === 'stair'
            ? t('aurion.vplan_modo_escada')
          : tool === 'roof'
            ? t('aurion.vplan_modo_telhado')
          : tool === 'door'
            ? t('aurion.vplan_modo_porta')
          : tool === 'window'
            ? t('aurion.vplan_modo_janela')
          : tool === 'move'
            ? t('aurion.vplan_modo_arrastar')
            : t('aurion.vplan_modo_selecao'),
      measurement:
        draftLengthInput && Number.isFinite(Number(draftLengthInput))
          ? `${Number(draftLengthInput).toFixed(2)} m`
          : temporaryDimension
            ? `${temporaryDimension.value.toFixed(2)} m`
            : null,
      constraint:
        constraintPreview?.relationship ||
        (selectedWall && solverState.relationship_count > 0 ? t('aurion.vplan_count_relacoes', undefined, { count: solverState.relationship_count }) : null),
      snap: snapPreview?.label || (viewMode === '2d' ? t('aurion.badge_active') : '3d'),
      hint:
        selectionBox
          ? t('aurion.vplan_arraste_a_janela_para_selecionar_multiplos_elementos')
          : directDrag
            ? directDrag.kind === 'opening'
              ? t('aurion.vplan_reposicionando_kind_com_snap_snap', undefined, { kind: directDrag.openingType === 'door' ? t('aurion.vplan_porta') : t('aurion.vplan_janela'), snap: snapPreview?.label || t('aurion.grid_lower') })
              : directDrag.kind === 'wall-move'
                ? t('aurion.vplan_movendo_parede_com_preview_solte_para_confirmar')
                : t('aurion.vplan_editando_extremidade_da_parede_solte_para_recalcular')
        : dragStart || draftStart
          ? moveStart
            ? t('aurion.vplan_libere_para_confirmar_a_movimentacao')
            : currentPath.length >= 3
              ? t('aurion.vplan_polilinha_ativa_clique_no_primeiro_ponto_para_fechar_ou_enter_pa', undefined, { snap: snapPreview?.label || t('aurion.grid_lower') })
              : t('aurion.vplan_polilinha_ativa_clique_o_proximo_ponto_digite_uma_medida_ou_ente', undefined, { snap: snapPreview?.label || t('aurion.grid_lower') })
          : tool === 'wall'
            ? t('aurion.vplan_clique_no_canvas_para_iniciar_a_parede')
            : tool === 'floor'
              ? t('aurion.vplan_clique_para_criar_um_piso_pelo_contorno_ativo')
            : tool === 'slab'
              ? t('aurion.vplan_clique_para_criar_uma_laje_pelo_contorno_ativo')
            : tool === 'ceiling'
              ? t('aurion.vplan_clique_para_criar_um_forro_vinculado_ao_nivel_superior')
            : tool === 'stair'
              ? t('aurion.vplan_clique_para_inserir_uma_escada_entre_niveis')
            : tool === 'roof'
              ? t('aurion.vplan_clique_para_criar_um_telhado_pelo_contorno')
            : tool === 'door'
              ? t('aurion.vplan_clique_sobre_uma_parede_para_inserir_porta')
            : tool === 'window'
              ? t('aurion.vplan_clique_sobre_uma_parede_para_inserir_janela')
            : tool === 'move'
              ? t('aurion.vplan_arraste_uma_parede_com_preview_em_tempo_real')
              : t('aurion.vplan_clique_em_uma_parede_para_selecionar_e_editar'),
    })
  }, [
    constraintPreview?.relationship,
    currentPath.length,
    directDrag,
    draftLengthInput,
    dragStart,
    draftStart,
    activeScaleLabel,
    planGridStep,
    selectedWall,
    setShellHud,
    solverState.relationship_count,
    snapPreview?.label,
    temporaryDimension,
    tool,
    viewMode,
    moveStart,
    selectionBox,
  ])

  React.useEffect(() => {
    if (!selectedWall) {
      setShellSelectionSummary(null)
      return
    }

    setShellSelectionSummary({
      title: t('aurion.sbd_wall_id_template', undefined, { id: selectedWall.id }),
      subtitle: t('aurion.vplan_view_scale_vesta', undefined, { view: activeView?.name || t('aurion.floor_plan'), scale: activeScaleLabel }),
      badges: [
        normalizeBimLevelId(selectedWall.level_id) === 'level_0' ? t('aurion.vplan_terreo_2') : normalizeBimLevelId(selectedWall.level_id),
        solverState.stability,
        solverState.all_satisfied ? t('aurion.vplan_constraints_ok') : t('aurion.vplan_revisar_constraints'),
      ],
      fields: [
        { label: t('aurion.field_length'), value: `${wallLength(selectedWall).toFixed(2)} m`, tone: 'info' },
        { label: t('aurion.insp_thickness'), value: `${Number(selectedWall.thickness_m ?? 0.15).toFixed(2)} m` },
        { label: t('aurion.field_height'), value: `${Number(selectedWall.height_m ?? 2.8).toFixed(2)} m` },
        {
          label: t('aurion.material'),
          value:
            firstTextValue(
              selectedWall.material,
              selectedWall.catalog?.material_profile && toRecord(selectedWall.catalog.material_profile)?.label,
              selectedWall.catalog?.material_profile && toRecord(selectedWall.catalog.material_profile)?.material_label,
              'Concrete Block'
            ) || 'Concrete Block',
        },
        {
          label: t('aurion.family'),
          value:
            firstTextValue(
              selectedWall.family_id,
              selectedWall.family_name,
              selectedWall.catalog?.family_id,
              selectedWall.family_type,
              selectedWall.catalog?.family_type,
              'Parede canonica'
            ) || 'Parede canonica',
        },
        {
          label: 'IFC',
          value: firstTextValue(selectedWall.ifc_class, selectedWall.catalog?.ifc_class, 'IfcWall') || 'IfcWall',
          tone: 'info',
        },
        {
          label: 'SINAPI',
          value: firstTextValue(selectedWall.sinapi_code, selectedWall.catalog?.sinapi_code, 'n/a') || 'n/a',
        },
        {
          label: 'LOD',
          value: firstTextValue(selectedWall.catalog?.lod, '300') || '300',
          tone: 'info',
        },
        {
          label: 'ABNT',
          value:
            Array.isArray(selectedWall.catalog?.abnt_norms_applicable) && selectedWall.catalog.abnt_norms_applicable.length
              ? selectedWall.catalog.abnt_norms_applicable.slice(0, 2).join(' | ')
              : 'n/a',
          tone:
            Array.isArray(selectedWall.catalog?.abnt_norms_applicable) && selectedWall.catalog.abnt_norms_applicable.length
              ? 'info'
              : 'neutral',
        },
        {
          label: t('aurion.cost'),
          value:
            firstTextValue(
              selectedWall.catalog?.cost_composition && toRecord(selectedWall.catalog.cost_composition)?.code,
              selectedWall.catalog?.cost_composition && toRecord(selectedWall.catalog.cost_composition)?.composition_code,
              selectedWall.sinapi_code,
              selectedWall.catalog?.sinapi_code,
              'n/a'
            ) || 'n/a',
          tone:
            firstTextValue(
              selectedWall.catalog?.cost_composition && toRecord(selectedWall.catalog.cost_composition)?.code,
              selectedWall.catalog?.cost_composition && toRecord(selectedWall.catalog.cost_composition)?.composition_code,
              selectedWall.sinapi_code,
              selectedWall.catalog?.sinapi_code,
              ''
            )
              ? 'ready'
              : 'neutral',
        },
        {
          label: t('aurion.console_constraint'),
          value: constraintPreview?.relationship || (solverState.relationship_count ? t('aurion.vplan_count_ativas', undefined, { count: solverState.relationship_count }) : t('aurion.console_free')),
          tone: solverState.all_satisfied ? 'ready' : 'attention',
        },
        {
          label: t('aurion.props_compliance'),
          value: solverState.stability,
          tone: solverState.stability === 'stable' ? 'ready' : 'attention',
        },
      ],
    })
  }, [
    activeScaleLabel,
    activeView?.name,
    constraintPreview?.relationship,
    selectedWall,
    setShellSelectionSummary,
    solverState.all_satisfied,
    solverState.relationship_count,
    solverState.stability,
  ])

  React.useEffect(() => {
    const editingToolActive =
      tool === 'move' ||
      tool === 'door' ||
      tool === 'window' ||
      tool === 'floor' ||
      tool === 'slab' ||
      tool === 'ceiling' ||
      tool === 'stair' ||
      tool === 'roof' ||
      isWorkspaceEditingAction(tool)
    const nextInteractionState =
      !visibleWalls.length && !visibleSurfaces.length && !visibleStairs.length && !visibleRoofs.length && !selectedWall && !draftStart && !dragStart && !activeCatalogWallSelection
        ? 'idle'
        : moveStart || directDrag || selectionBox || editingToolActive
        ? 'editing'
        : draftStart || dragStart
          ? 'drawing'
          : tool === 'wall'
            ? 'tool_selected'
            : selectedWall
              ? 'inspecting'
              : hoveredWallId
                ? 'tool_selected'
                : 'idle'
    setShellInteractionState(nextInteractionState)
  }, [activeCatalogWallSelection, directDrag, dragStart, hoveredWallId, moveStart, selectedWall, selectionBox, setShellInteractionState, tool, draftStart, visibleRoofs.length, visibleStairs.length, visibleSurfaces.length, visibleWalls.length])

  const visibleConstraintLines = React.useMemo(
    () => [...solverState.visualization.lines, ...(constraintPreview?.lines ?? [])],
    [constraintPreview?.lines, solverState.visualization.lines]
  )

  const visibleConstraintAnchors = React.useMemo(
    () => [...solverState.visualization.anchors, ...(constraintPreview?.anchors ?? [])],
    [constraintPreview?.anchors, solverState.visualization.anchors]
  )

  const activateCanvasTool = React.useCallback(
    (nextTool: CanvasTool, actionLabel: string) => {
      setTool(nextTool)
      setEditMode(
        nextTool === 'wall' || nextTool === 'floor' || nextTool === 'slab' || nextTool === 'ceiling' || nextTool === 'stair' || nextTool === 'move'
          ? nextTool
          : 'select'
      )
      setRibbonState({ activeRibbonAction: actionLabel, activeRibbonSection: 'architecture' })
      onStatus(t('aurion.vplan_label_ativo', undefined, { label: actionLabel }))
    },
    [onStatus, setEditMode, setRibbonState]
  )

  const switchLevelByDelta = React.useCallback(
    (delta: number) => {
      const currentIndex = Math.max(0, normalizedLevels.findIndex((level) => level.id === activeLevelId))
      const nextIndex = Math.max(0, Math.min(normalizedLevels.length - 1, currentIndex + delta))
      const nextLevel = normalizedLevels[nextIndex]
      if (!nextLevel) {
        return
      }
      setViewportLevelId(nextLevel.id)
      const matchingPlan = views.find((view) => view.view_type === 'floor_plan' && normalizeBimLevelId(view.level_id) === nextLevel.id)
      if (matchingPlan) {
        handleViewSwitch(matchingPlan)
      }
      onStatus(t('aurion.vplan_nivel_label_ativo', undefined, { label: nextLevel.id === 'level_-1' ? t('aurion.vulcano_tool_foundation') : nextLevel.id === 'level_0' ? t('aurion.vplan_terreo') : nextLevel.id === 'level_1' ? t('aurion.vplan_pav_1') : nextLevel.id }))
    },
    [activeLevelId, handleViewSwitch, normalizedLevels, onStatus, setViewportLevelId, views]
  )

  const flipSelectedDoorSide = React.useCallback(async () => {
    if (!selectedOpening || selectedOpening.type !== 'door') {
      onStatus(t('aurion.vplan_selecione_uma_porta_para_inverter_o_lado'))
      return
    }
    const currentSide = String(selectedOpening.properties.swing_side ?? selectedOpening.properties.side ?? 'left')
    const nextSide = currentSide === 'right' ? 'left' : 'right'
    const payload = {
      ...selectedOpening.properties,
      id: selectedOpening.id,
      swing_side: nextSide,
      side: nextSide,
      wall_id: selectedOpening.wall.id,
      host_id: selectedOpening.wall.id,
    }
    setBusy(true)
    const response = await apiClient.put<any>(`/vesta/doors/${encodeURIComponent(selectedOpening.id)}`, payload)
    setBusy(false)
    if (response.error) {
      onDebugLog?.(`door flip using local ProjectStore fallback: ${response.error}`, 'warning')
    }
    const updated = !response.error && response.data?.item && typeof response.data.item === 'object' ? response.data.item : payload
    useProjectStore.getState().upsertItem('doors', updated)
    upsertLocalFallbackItem('doors', updated)
    pushHistoryEntry({
      id: `hist_door_flip_${selectedOpening.id}_${Date.now().toString(36)}`,
      label: t('aurion.vplan_inverter_porta_id', undefined, { id: selectedOpening.id }),
      changes: [
        {
          kind: 'update',
          resource: 'doors',
          before: cloneHistoryItem({ ...selectedOpening.properties, id: selectedOpening.id }),
          after: cloneHistoryItem(updated),
        },
      ],
    })
    if (!response.error) {
      await reloadSceneAndSolver()
    }
    commitCanvasSelection([selectedOpening.id], selectedOpening.id)
    onStatus(t('aurion.vplan_porta_id_invertida', undefined, { id: selectedOpening.id }))
  }, [commitCanvasSelection, onDebugLog, onError, onStatus, pushHistoryEntry, reloadSceneAndSolver, selectedOpening, upsertLocalFallbackItem])

  React.useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (isEditableTarget(event.target)) {
        return
      }

      const key = event.key.toLowerCase()
      if ((event.ctrlKey || event.metaKey) && key === 'z') {
        event.preventDefault()
        if (event.shiftKey) {
          void redoCanvasHistory()
        } else {
          void undoCanvasHistory()
        }
        return
      }

      if ((event.ctrlKey || event.metaKey) && key === 'y') {
        event.preventDefault()
        void redoCanvasHistory()
        return
      }

      if (event.code === 'Space') {
        event.preventDefault()
        void flipSelectedDoorSide()
        return
      }

      if (event.key === 'Escape') {
        event.preventDefault()
        finishWallPolyline(t('aurion.vplan_comando_cancelado_canvas_pronto_para_a_proxima_acao'))
        pendingDragStartRef.current = null
        setConstraintPreview(null)
        setSnapPreview(null)
        setPanStart(null)
        setSelectionBox(null)
        setDirectDrag(null)
        setHoveredOpeningId(null)
        if (moveStart) {
          setMoveStart(null)
        }
        return
      }

      if (!event.ctrlKey && !event.metaKey && !event.altKey && /^[a-z]$/i.test(event.key)) {
        shortcutBufferRef.current = `${shortcutBufferRef.current}${event.key.toUpperCase()}`.slice(-2)
        const shortcut = shortcutBufferRef.current
        const activate = (nextTool: CanvasTool, label: string) => {
          event.preventDefault()
          shortcutBufferRef.current = ''
          activateCanvasTool(nextTool, label)
        }
        if (shortcut === 'WA') {
          activate('wall', t('aurion.wall'))
          return
        }
        if (shortcut === 'DR') {
          activate('door', t('aurion.door'))
          return
        }
        if (shortcut === 'WN') {
          activate('window', t('aurion.window'))
          return
        }
        if (shortcut === 'ST') {
          activate('stair', t('aurion.stairs'))
          return
        }
        if (shortcut === 'RF') {
          activate('roof', t('aurion.editor_roof'))
          return
        }
        if (shortcut === 'FL') {
          activate('floor', t('aurion.editor_floor'))
          return
        }
        if (shortcut === 'CS') {
          event.preventDefault()
          shortcutBufferRef.current = ''
          const sectionView =
            views.find((view) => view.id === 'view_section_AA') ||
            views.find((view) => view.view_type === 'section')
          if (sectionView) {
            handleViewSwitch(sectionView)
          } else {
            void createView('section')
          }
          return
        }
        if (shortcut === 'ZE') {
          event.preventDefault()
          shortcutBufferRef.current = ''
          viewportManager.fitToViewport(planContentBounds)
          onStatus(t('aurion.vplan_zoom_extents_aplicado'))
          return
        }
      }

      if ((event.key === 'Delete' || event.key === 'Del') && !(draftStart || dragStart)) {
        event.preventDefault()
        void deleteSelectedWall()
        return
      }

      if (!(draftStart || dragStart) || tool !== 'wall') {
        return
      }

      if (event.key === 'Backspace') {
        event.preventDefault()
        setDraftLengthInput((current) => current.slice(0, -1))
        return
      }

      if (/^[0-9.,]$/.test(event.key)) {
        event.preventDefault()
        setDraftLengthInput((current) => `${current}${event.key === ',' ? '.' : event.key}`)
        return
      }

      if (event.key !== 'Enter') {
        return
      }

      event.preventDefault()
      if (!draftLengthInput.trim()) {
        finishWallPolyline(
          currentPathRef.current.length > 1
            ? t('aurion.vplan_desenho_finalizado_com_count_parede_s_conectadas', undefined, { count: currentPathRef.current.length - 1 })
            : t('aurion.vplan_desenho_de_parede_finalizado')
        )
        return
      }

      const start = dragStart ?? draftStart
      if (!start) {
        return
      }

      const typedLength = parseMetersInput(draftLengthInput)
      const fallbackEnd = draftCursorWorld ?? snapPreview?.world ?? { x: start.x + 1, y: start.y }
      const rawDx = fallbackEnd.x - start.x
      const rawDy = fallbackEnd.y - start.y
      const rawLength = Math.hypot(rawDx, rawDy) || 1
      const resolvedLength = Number.isFinite(typedLength) && typedLength > 0.05 ? typedLength : rawLength
      const end = {
        x: Number((start.x + (rawDx / rawLength) * resolvedLength).toFixed(3)),
        y: Number((start.y + (rawDy / rawLength) * resolvedLength).toFixed(3)),
      }

      const path = currentPathRef.current
      const pathId = currentPathIdRef.current ?? `PATH_${Date.now().toString(36).toUpperCase()}`
      currentPathIdRef.current = pathId
      void createWall(start, end, {
        polyline_id: pathId,
        path_index: Math.max(0, path.length - 1),
        path_closed: false,
        shape_closed: false,
      })
      const nextPath = path.length ? [...path, end] : [start, end]
      setWallPath(nextPath)
      setDraftStart(end)
      setDragStart(null)
      setDraftCursorWorld(end)
      setDraftLengthInput('')
      onStatus(t('aurion.vplan_parede_criada_proximo_segmento_iniciado_no_endpoint'))
    }

    window.addEventListener('keydown', handleKeyDown)
    return () => {
      window.removeEventListener('keydown', handleKeyDown)
    }
  }, [
    activateCanvasTool,
    commitWallPolylinePoint,
    createView,
    createWall,
    deleteSelectedWall,
    draftCursorWorld,
    draftLengthInput,
    draftStart,
    dragStart,
    finishWallPolyline,
    flipSelectedDoorSide,
    handleViewSwitch,
    moveStart,
    onStatus,
    planContentBounds,
    redoCanvasHistory,
    snapPreview?.world,
    setWallPath,
    tool,
    undoCanvasHistory,
    viewportManager,
    views,
  ])

  const handleCanvasClick = React.useCallback(
    async (event: React.MouseEvent<SVGSVGElement>) => {
      if (suppressNextClickRef.current) {
        suppressNextClickRef.current = false
        return
      }
      if (busy || panStart || viewMode !== '2d') {
        return
      }
      const clickScreenPoint = screenPointFromEvent(event)
      showClickFeedback(clickScreenPoint)

      const snapped = buildSnapFromPointer(event)
      const rawWorld = toWorld(clickScreenPoint.x, clickScreenPoint.y)
      setSnapPreview(snapped)
      setDraftCursorWorld(snapped.world)

      if (tool === 'select') {
        const openingHit = findNearestOpening(snapped.world, visibleOpenings)
        if (openingHit) {
          selectElementFromCanvas(openingHit.id, event.shiftKey)
          onStatus(t('aurion.vplan_kind_id_selecionadamulti', undefined, { kind: openingHit.type === 'door' ? t('aurion.door') : t('aurion.window'), id: openingHit.id, multi: event.shiftKey ? t('aurion.vplan_na_selecao_multipla') : '' }))
          return
        }
        const hit = findNearestWall(snapped.world, visibleWalls)
        if (hit) {
          selectElementFromCanvas(hit.id, event.shiftKey)
          onStatus(t('aurion.vplan_elemento_id_selecionadomulti', undefined, { id: hit.id, multi: event.shiftKey ? t('aurion.vplan_na_selecao_multipla') : '' }))
          return
        }
        const stairHit = [...visibleStairs].reverse().find((stair) => pointInPolygon(snapped.world, stairPlanPolygon(stair)))
        if (stairHit) {
          selectElementFromCanvas(stairHit.id, event.shiftKey)
          onStatus(t('aurion.vplan_escada_id_selecionada', undefined, { id: stairHit.id }))
          return
        }
        const roofHit = [...visibleRoofs].reverse().find((roof) => pointInPolygon(snapped.world, roof.footprint))
        if (roofHit) {
          selectElementFromCanvas(roofHit.id, event.shiftKey)
          onStatus(t('aurion.vplan_telhado_id_selecionado', undefined, { id: roofHit.id }))
          return
        }
        const surfaceHit = [...visibleSurfaces].reverse().find((surface) => pointInPolygon(snapped.world, surface.polygon))
        if (surfaceHit) {
          selectElementFromCanvas(surfaceHit.id, event.shiftKey)
          onStatus(t('aurion.vplan_kind_id_selecionado', undefined, { kind: surfaceHit.type === 'floor' ? t('aurion.editor_floor') : surfaceHit.type === 'slab' ? t('aurion.slab') : t('aurion.ceiling'), id: surfaceHit.id }))
          return
        }
        if (!event.shiftKey) {
          selectElementFromCanvas(null)
          onStatus(t('aurion.vplan_nenhum_elemento_no_ponto_clicado'))
        }
        return
      }

      if (tool === 'move') {
        const hit = findNearestWall(snapped.world, visibleWalls)
        if (hit) {
          selectWall(hit.id)
          onStatus(t('aurion.vplan_mover_ativo_em_id_arraste_para_reposicionar', undefined, { id: hit.id }))
        }
        return
      }

      if (tool === 'door' || tool === 'window') {
        await createOpening(tool, snapped.world, rawWorld)
        return
      }

      if (tool === 'floor' || tool === 'slab' || tool === 'ceiling' || tool === 'roof') {
        await createHorizontalElement(tool, snapped.world)
        return
      }

      if (tool === 'stair') {
        await createStair(snapped.world)
        return
      }

      pendingDragStartRef.current = null
      commitWallPolylinePoint(snapped.world)
    },
    [
      busy,
      buildSnapFromPointer,
      commitWallPolylinePoint,
      createOpening,
      createHorizontalElement,
      createStair,
      draftStart,
      onDebugLog,
      onError,
      onStatus,
      panStart,
      selectElementFromCanvas,
      selectWall,
      screenPointFromEvent,
      showClickFeedback,
      tool,
      toWorld,
      visibleOpenings,
      visibleRoofs,
      visibleStairs,
      visibleSurfaces,
      visibleWalls,
      viewMode,
    ]
  )

  const handlePointerDown = React.useCallback(
    (event: React.MouseEvent<SVGSVGElement>) => {
      if (viewMode !== '2d') {
        return
      }
      event.preventDefault()
      pointerDownRef.current = true
      if (shouldStartViewportPan(event)) {
        suppressNextClickRef.current = true
        setPanStart({ x: event.clientX, y: event.clientY })
        setSnapPreview(null)
        setDraftCursorWorld(null)
        return
      }
      const snapped = buildSnapFromPointer(event)
      setSnapPreview(snapped)
      setDraftCursorWorld(snapped.world)
      if (tool === 'select') {
        const openingHit = findNearestOpening(snapped.world, visibleOpenings)
        if (openingHit && !event.shiftKey) {
          setDirectDrag({
            kind: 'opening',
            openingId: openingHit.id,
            openingType: openingHit.type,
            origin: snapped.world,
            snapped: snapped.world,
            opening: openingHit,
          })
          selectElementFromCanvas(openingHit.id)
          return
        }
        const wallHit = findNearestWall(snapped.world, visibleWalls)
        if (wallHit && !event.shiftKey) {
          const startDistance = Math.hypot(snapped.world.x - wallHit.x1, snapped.world.y - wallHit.y1)
          const endDistance = Math.hypot(snapped.world.x - wallHit.x2, snapped.world.y - wallHit.y2)
          const gripKind =
            startDistance <= 0.28
              ? 'wall-start'
              : endDistance <= 0.28
                ? 'wall-end'
                : 'wall-move'
          setDirectDrag({
            kind: gripKind,
            wallId: wallHit.id,
            origin: snapped.world,
            snapped: snapped.world,
            wall: wallHit,
          })
          selectElementFromCanvas(wallHit.id)
          return
        }
        const screenPoint = screenPointFromEvent(event)
        setSelectionBox({
          startScreen: screenPoint,
          currentScreen: screenPoint,
          startWorld: snapped.world,
          currentWorld: snapped.world,
          additive: event.shiftKey,
        })
        return
      }
      if (tool === 'door' || tool === 'window') {
        suppressNextClickRef.current = true
        const screenPoint = screenPointFromEvent(event)
        void createOpening(tool, snapped.world, toWorld(screenPoint.x, screenPoint.y))
        return
      }
      if (tool === 'wall') {
        suppressNextClickRef.current = true
        pendingDragStartRef.current = null
        commitWallPolylinePoint(snapped.world)
        return
      }
      if (tool !== 'move') {
        return
      }
      const hit = findNearestWall(snapped.world, visibleWalls)
      if (!hit) {
        return
      }
      setMoveStart({
        wallId: hit.id,
        origin: snapped.world,
        snapped: snapped.world,
      })
      selectWall(hit.id)
    },
    [buildSnapFromPointer, commitWallPolylinePoint, createOpening, publicDemo, screenPointFromEvent, selectElementFromCanvas, selectWall, shouldStartViewportPan, tool, toWorld, viewMode, visibleOpenings, visibleWalls]
  )

  const handlePointerMove = React.useCallback(
    (event: React.MouseEvent<SVGSVGElement>) => {
      if (panStart) {
        viewportManager.panBy(event.clientX - panStart.x, event.clientY - panStart.y)
        setPanStart({ x: event.clientX, y: event.clientY })
        return
      }
      const snapped = buildSnapFromPointer(event)
      setSnapPreview(snapped)
      setDraftCursorWorld(snapped.world)
      if (selectionBox) {
        setSelectionBox((current) =>
          current
            ? {
                ...current,
                currentScreen: screenPointFromEvent(event),
                currentWorld: snapped.world,
              }
            : current
        )
        return
      }
      if (directDrag) {
        setDirectDrag((current) => (current ? { ...current, snapped: snapped.world } : current))
        const dragDistance = Math.hypot(snapped.world.x - directDrag.origin.x, snapped.world.y - directDrag.origin.y)
        if (dragDistance >= 0.08) {
          suppressNextClickRef.current = true
        }
        return
      }
      const hovered = findNearestWall(snapped.world, visibleWalls)
      const hoveredOpening = findNearestOpening(snapped.world, visibleOpenings)
      setHoveredWallId(hovered?.id ?? null)
      setHoveredOpeningId(hoveredOpening?.id ?? null)
      const pendingDragStart = pendingDragStartRef.current
      if (event.buttons === 1 && tool === 'wall' && pendingDragStart && !draftStart && !dragStart) {
        const dragDistance = Math.hypot(snapped.world.x - pendingDragStart.x, snapped.world.y - pendingDragStart.y)
        if (dragDistance >= 0.16) {
          dragCreateRef.current = true
          suppressNextClickRef.current = true
          setDragStart(pendingDragStart)
        }
      }
      if (dragStart) {
        const dragDistance = Math.hypot(snapped.world.x - dragStart.x, snapped.world.y - dragStart.y)
        dragCreateRef.current = dragDistance >= 0.16
      }
      if (!moveStart) {
        return
      }
      setMoveStart((current) => (current ? { ...current, snapped: snapped.world } : current))
    },
    [buildSnapFromPointer, directDrag, draftStart, dragStart, moveStart, panStart, screenPointFromEvent, selectionBox, tool, viewportManager, visibleOpenings, visibleWalls]
  )

  const handlePointerUp = React.useCallback(async () => {
    pointerDownRef.current = false
    pendingDragStartRef.current = null
    if (panStart) {
      setPanStart(null)
      setSnapPreview(null)
      viewportManager.ensureVisible(planContentBounds)
      return
    }
    if (selectionBox) {
      const distance = selectionBoxDistance(selectionBox)
      const bounds = selectionBoundsFromBox(selectionBox)
      setSelectionBox(null)
      if (distance >= 8) {
        suppressNextClickRef.current = true
        const wallIds = visibleWalls
          .filter((wall) => segmentIntersectsBounds({ x: wall.x1, y: wall.y1 }, { x: wall.x2, y: wall.y2 }, bounds))
          .map((wall) => wall.id)
        const openingIds = visibleOpenings
          .filter((opening) => {
            const midpoint = { x: (opening.start.x + opening.end.x) * 0.5, y: (opening.start.y + opening.end.y) * 0.5 }
            return pointInBounds(midpoint, bounds)
          })
          .map((opening) => opening.id)
        const surfaceIds = visibleSurfaces
          .filter((surface) => surface.polygon.some((point) => pointInBounds(point, bounds)))
          .map((surface) => surface.id)
        const stairIds = visibleStairs
          .filter((stair) => stairPlanPolygon(stair).some((point) => pointInBounds(point, bounds)))
          .map((stair) => stair.id)
        const roofIds = visibleRoofs
          .filter((roof) => roof.footprint.some((point) => pointInBounds(point, bounds)))
          .map((roof) => roof.id)
        const ids = [...wallIds, ...openingIds, ...surfaceIds, ...stairIds, ...roofIds]
        const nextIds = selectionBox.additive ? [...selectedElementIds, ...ids] : ids
        commitCanvasSelection(nextIds, ids[ids.length - 1] ?? nextIds[nextIds.length - 1] ?? null)
        onStatus(nextIds.length ? t('aurion.vplan_count_elemento_s_selecionado_s_por_area', undefined, { count: Array.from(new Set(nextIds)).length }) : t('aurion.vplan_nenhum_elemento_dentro_da_janela_de_selecao'))
      }
      return
    }
    if (directDrag) {
      const deltaX = Number((directDrag.snapped.x - directDrag.origin.x).toFixed(3))
      const deltaY = Number((directDrag.snapped.y - directDrag.origin.y).toFixed(3))
      const dragDistance = Math.hypot(deltaX, deltaY)
      const activeDrag = directDrag
      setDirectDrag(null)
      if (dragDistance < 0.01) {
        if (activeDrag.kind === 'opening') {
          commitCanvasSelection([activeDrag.openingId], activeDrag.openingId)
        } else {
          commitCanvasSelection([activeDrag.wallId], activeDrag.wallId)
        }
        return
      }
      suppressNextClickRef.current = true
      if (activeDrag.kind === 'opening') {
        await moveOpening(activeDrag.opening, activeDrag.snapped)
        return
      }
      if (activeDrag.kind === 'wall-move') {
        await moveWall(activeDrag.wallId, deltaX, deltaY)
      }
      if (activeDrag.kind === 'wall-start') {
        await updateWallVertex(activeDrag.wall, 0, activeDrag.snapped)
      } else if (activeDrag.kind === 'wall-end') {
        await updateWallVertex(activeDrag.wall, 1, activeDrag.snapped)
      }
      return
    }
    const activeDragStart = dragStart ?? (dragCreateRef.current ? pendingDragStartRef.current : null)
    if (activeDragStart) {
      const end = draftCursorWorld ?? snapPreview?.world ?? activeDragStart
      const dragDistance = Math.hypot(end.x - activeDragStart.x, end.y - activeDragStart.y)
      const shouldCreate = dragCreateRef.current && dragDistance >= 0.16
      setDragStart(null)
      pendingDragStartRef.current = null
      if (shouldCreate) {
        suppressNextClickRef.current = true
        const path = currentPathRef.current
        const pathId = currentPathIdRef.current ?? `PATH_${Date.now().toString(36).toUpperCase()}`
        currentPathIdRef.current = pathId
        void createWall(activeDragStart, end, {
          polyline_id: pathId,
          path_index: Math.max(0, path.length - 1),
          path_closed: false,
          shape_closed: false,
        })
        const nextPath = path.length ? [...path, end] : [activeDragStart, end]
        setWallPath(nextPath)
        setDraftStart(end)
        draftStartRef.current = end
        setDraftCursorWorld(end)
        setDraftLengthInput('')
        onStatus(t('aurion.vplan_parede_criada_proximo_segmento_iniciado_no_endpoint'))
      }
      dragCreateRef.current = false
    } else {
      pendingDragStartRef.current = null
      dragCreateRef.current = false
    }

    if (!moveStart) {
      return
    }
    const deltaX = Number((moveStart.snapped.x - moveStart.origin.x).toFixed(3))
    const deltaY = Number((moveStart.snapped.y - moveStart.origin.y).toFixed(3))
    setMoveStart(null)
    if (Math.abs(deltaX) < 0.01 && Math.abs(deltaY) < 0.01) {
      return
    }
    await moveWall(moveStart.wallId, deltaX, deltaY)
  }, [
    commitCanvasSelection,
    createWall,
    directDrag,
    dragStart,
    draftCursorWorld,
    moveOpening,
    moveStart,
    moveWall,
    onStatus,
    panStart,
    planContentBounds,
    selectedElementIds,
    setWallPath,
    selectionBox,
    snapPreview?.world,
    updateWallVertex,
    viewportManager,
    visibleOpenings,
    visibleRoofs,
    visibleStairs,
    visibleSurfaces,
    visibleWalls,
  ])

  const handleCanvasWheel = React.useCallback(
    (event: React.WheelEvent<SVGSVGElement>) => {
      if (viewMode !== '2d') {
        return
      }
      event.preventDefault()
      const anchor = screenPointFromEvent(event)
      const nextScale = event.deltaY < 0 ? viewportManager.transform.scale * 1.12 : viewportManager.transform.scale / 1.12
      viewportManager.zoomAt(nextScale, anchor)
    },
    [screenPointFromEvent, viewMode, viewportManager]
  )

  const gridLines = React.useMemo(() => {
    if (!showGrid) {
      return []
    }
    const lines: Array<React.ReactNode> = []
    const startX = Math.floor(visibleWorldBounds.minX / planGridStep) * planGridStep
    const endX = Math.ceil(visibleWorldBounds.maxX / planGridStep) * planGridStep
    const startY = Math.floor(visibleWorldBounds.minY / planGridStep) * planGridStep
    const endY = Math.ceil(visibleWorldBounds.maxY / planGridStep) * planGridStep

    for (let x = startX; x <= endX; x += planGridStep) {
      const screenX = toScreen(x, 0).x
      lines.push(
        <line
          key={`vx_${x}`}
          x1={screenX}
          y1={0}
          x2={screenX}
          y2={canvasHeight}
          stroke={x === 0 ? '#0f172a' : '#d9e0ec'}
          strokeWidth={x === 0 ? 1.4 : planGridStep <= 0.5 ? 0.55 : 0.8}
        />
      )
    }
    for (let y = startY; y <= endY; y += planGridStep) {
      const screenY = toScreen(0, y).y
      lines.push(
        <line
          key={`hz_${y}`}
          x1={0}
          y1={screenY}
          x2={canvasWidth}
          y2={screenY}
          stroke={y === 0 ? '#0f172a' : '#d9e0ec'}
          strokeWidth={y === 0 ? 1.4 : planGridStep <= 0.5 ? 0.55 : 0.8}
        />
      )
    }
    return lines
  }, [canvasHeight, canvasWidth, planGridStep, showGrid, toScreen, visibleWorldBounds.maxX, visibleWorldBounds.maxY, visibleWorldBounds.minX, visibleWorldBounds.minY])

  const originMarker = React.useMemo(() => toScreen(0, 0), [toScreen])
  const canvasCursorClass =
    viewMode !== '2d'
      ? 'cursor-default'
      : panStart
        ? 'cursor-grabbing'
        : directDrag
          ? 'cursor-grabbing'
        : selectionBox
          ? 'cursor-crosshair'
        : tool === 'wall'
        ? 'cursor-crosshair'
        : tool === 'floor' || tool === 'slab' || tool === 'ceiling' || tool === 'stair' || tool === 'roof'
        ? 'cursor-copy'
        : tool === 'door' || tool === 'window'
          ? 'cursor-cell'
        : tool === 'move'
          ? moveStart
            ? 'cursor-grabbing'
            : 'cursor-grab'
          : 'cursor-pointer'
  const activeToolLabel =
    tool === 'wall'
      ? t('aurion.wall')
      : tool === 'floor'
        ? t('aurion.editor_floor')
        : tool === 'slab'
          ? t('aurion.slab')
          : tool === 'ceiling'
            ? t('aurion.ceiling')
            : tool === 'stair'
              ? t('aurion.stairs')
              : tool === 'roof'
                ? t('aurion.editor_roof')
                : tool === 'door'
                  ? t('aurion.door')
                  : tool === 'window'
                    ? t('aurion.window')
                    : tool === 'move'
                      ? t('aurion.cmd_mod_mover')
                      : t('aurion.select')
  const selectedContextLabel = selectedInlineElement
    ? t('aurion.vplan_kind_id', undefined, { kind: selectedInlineElement.kind === 'wall' ? t('aurion.wall') : selectedInlineElement.kind === 'door' ? t('aurion.door') : selectedInlineElement.kind === 'roof' ? t('aurion.editor_roof') : t('aurion.window'), id: selectedInlineElement.id })
    : selectedElementIds.length > 1
      ? t('aurion.vplan_count_selecionados', undefined, { count: selectedElementIds.length })
      : t('aurion.lares_none')
  const currentModeLabel =
    directDrag || moveStart
      ? t('aurion.vplan_editando')
      : dragStart || draftStart
        ? t('aurion.vplan_desenhando')
        : tool === 'select'
          ? t('aurion.vplan_inspecao')
          : t('aurion.vplan_authoring')
  const canUndo = undoStack.length > 0 && !historyBusy
  const canRedo = redoStack.length > 0 && !historyBusy
  const activeDraftStart = dragStart ?? draftStart
  const isDrawingWallPolyline = tool === 'wall' && currentPath.length > 0
  const wallPathFirstPoint = currentPath[0] ?? null
  const wallPathClosePossible =
    Boolean(wallPathFirstPoint && currentPath.length >= 3 && snapPreview?.world) &&
    shouldCloseWallPath(currentPath, snapPreview?.world ?? wallPathFirstPoint ?? { x: 0, y: 0 }, closeSnapToleranceM)
  const selectionActive = selectedElementIds.length > 0
  const showInitialHero =
    !clarityLockInitial &&
    !visibleWalls.length &&
    !visibleSurfaces.length &&
    !visibleStairs.length &&
    !visibleRoofs.length &&
    !selectedWall &&
    !activeDraftStart &&
    !activeCatalogWallSelection
  const showPassiveCanvasPrompt =
    false
  const showWorkspaceHud =
    !clarityLockInitial &&
    (
      Boolean(selectedWall) ||
      Boolean(activeDraftStart) ||
      Boolean(activeCatalogWallSelection) ||
      Boolean(openingGhost) ||
      Boolean(selectedOpening) ||
      Boolean(selectedRoof) ||
      Boolean(directDrag) ||
      Boolean(selectionBox) ||
      Boolean(moveStart) ||
      Boolean(hoveredWallId) ||
      Boolean(hoveredOpeningId) ||
      solverState.conflicts.length > 0 ||
      solverState.stability === 'unstable'
    )

  if (viewMode !== '2d') {
    return null
  }

  return (
    <div className="pointer-events-none absolute inset-0 z-40 flex flex-col">
      {clarityLockInitial ? null : (
        <div className="pointer-events-auto relative z-40 flex items-center justify-between gap-2 border-b border-slate-200/70 bg-white/76 px-3 py-1 backdrop-blur">
          <div className="min-w-0">
            <div className="text-[9px] font-semibold uppercase tracking-[0.16em] text-slate-500">{t('aurion.main_canvas')}</div>
            <div className="truncate text-xs font-semibold text-slate-900">
              {projectId ? t('aurion.merc_project_id_template', undefined, { id: projectId }) : t('aurion.vplan_canvas_editavel_do_vesta')}
            </div>
          </div>
          <div className="flex flex-wrap items-center justify-end gap-1.5">
            <ToolButton
              label={t('aurion.select')}
              active={tool === 'select'}
              onClick={() => {
                setTool('select')
                setEditMode('select')
                setRibbonState({ activeRibbonAction: 'Selecionar', activeRibbonSection: 'architecture' })
                onStatus(t('aurion.vplan_ferramenta_selecao_ativa'))
              }}
              icon={<MousePointer2 className="h-3.5 w-3.5" />}
              testId="vesta-tool-select"
            />
            <ToolButton
              label={t('aurion.wall')}
              active={tool === 'wall'}
              onClick={() => {
                setTool('wall')
                setEditMode('wall')
                setRibbonState({ activeRibbonAction: 'Parede', activeRibbonSection: 'architecture' })
                onStatus(t('aurion.vplan_clique_no_canvas_para_iniciar_a_parede'))
              }}
              icon={<Square className="h-3.5 w-3.5" />}
              testId="vesta-tool-wall"
            />
            <ToolButton
              label={t('aurion.editor_floor')}
              active={tool === 'floor'}
              onClick={() => {
                setTool('floor')
                setEditMode('floor')
                setRibbonState({ activeRibbonAction: 'Piso', activeRibbonSection: 'architecture' })
                onStatus(t('aurion.vplan_ferramenta_piso_ativa_clique_para_criar_pelo_contorno'))
              }}
              icon={<Layers className="h-3.5 w-3.5" />}
              testId="vesta-tool-floor"
            />
            <ToolButton
              label={t('aurion.slab')}
              active={tool === 'slab'}
              onClick={() => {
                setTool('slab')
                setEditMode('slab')
                setRibbonState({ activeRibbonAction: 'Laje', activeRibbonSection: 'architecture' })
                onStatus(t('aurion.vplan_ferramenta_laje_ativa_clique_para_criar_pelo_contorno'))
              }}
              icon={<Square className="h-3.5 w-3.5" />}
              testId="vesta-tool-slab"
            />
            <ToolButton
              label={t('aurion.ceiling')}
              active={tool === 'ceiling'}
              onClick={() => {
                setTool('ceiling')
                setEditMode('ceiling')
                setRibbonState({ activeRibbonAction: 'Forro', activeRibbonSection: 'architecture' })
                onStatus(t('aurion.vplan_ferramenta_forro_ativa_clique_para_criar_no_nivel_superior'))
              }}
              icon={<PanelTop className="h-3.5 w-3.5" />}
              testId="vesta-tool-ceiling"
            />
            <ToolButton
              label={t('aurion.stairs')}
              active={tool === 'stair'}
              onClick={() => {
                setTool('stair')
                setEditMode('stair')
                setRibbonState({ activeRibbonAction: 'Escada', activeRibbonSection: 'architecture' })
                onStatus(t('aurion.vplan_ferramenta_escada_ativa_clique_para_conectar_os_niveis'))
              }}
              icon={<Ruler className="h-3.5 w-3.5" />}
              testId="vesta-tool-stair"
            />
            <ToolButton
              label={t('aurion.editor_roof')}
              active={tool === 'roof'}
              onClick={() => {
                setTool('roof')
                setEditMode('select')
                setRibbonState({ activeRibbonAction: 'Telhado', activeRibbonSection: 'architecture' })
                onStatus(t('aurion.vplan_ferramenta_telhado_ativa_clique_para_criar_pelo_contorno'))
              }}
              icon={<House className="h-3.5 w-3.5" />}
              testId="vesta-tool-roof"
            />
            <ToolButton
              label={t('aurion.door')}
              active={tool === 'door'}
              onClick={() => {
                setTool('door')
                setEditMode('select')
                setRibbonState({ activeRibbonAction: 'Porta', activeRibbonSection: 'architecture' })
                onStatus(t('aurion.vplan_ferramenta_porta_ativa_clique_sobre_uma_parede'))
              }}
              icon={<DoorOpen className="h-3.5 w-3.5" />}
              testId="vesta-tool-door"
            />
            <ToolButton
              label={t('aurion.window')}
              active={tool === 'window'}
              onClick={() => {
                setTool('window')
                setEditMode('select')
                setRibbonState({ activeRibbonAction: 'Janela', activeRibbonSection: 'architecture' })
                onStatus(t('aurion.vplan_ferramenta_janela_ativa_clique_sobre_uma_parede'))
              }}
              icon={<PanelTop className="h-3.5 w-3.5" />}
              testId="vesta-tool-window"
            />
            <ToolButton
              label={t('aurion.cmd_mod_mover')}
              active={tool === 'move'}
              onClick={() => {
                setTool('move')
                setEditMode('move')
                setRibbonState({ activeRibbonAction: 'Mover', activeRibbonSection: 'modify' })
                onStatus(t('aurion.vplan_ferramenta_grips_ativa_para_arrastar_paredes'))
              }}
              icon={<Move className="h-3.5 w-3.5" />}
            />
            <MiniButton
              icon={<Undo2 className="h-3.5 w-3.5" />}
              label={undoStack.length ? t('aurion.vplan_desfazer_label', undefined, { label: undoStack[undoStack.length - 1].label }) : t('aurion.cmd_ger_desfazer')}
              compact
              disabled={!canUndo}
              onClick={() => void undoCanvasHistory()}
            />
            <MiniButton
              icon={<Redo2 className="h-3.5 w-3.5" />}
              label={redoStack.length ? t('aurion.vplan_refazer_label', undefined, { label: redoStack[redoStack.length - 1].label }) : t('aurion.redo')}
              compact
              disabled={!canRedo}
              onClick={() => void redoCanvasHistory()}
            />
            <MiniButton
              icon={<Grid3X3 className="h-3.5 w-3.5" />}
              label={showGrid ? t('aurion.vplan_grid_visivel') : t('aurion.vplan_grid_oculto')}
              compact
              active={showGrid}
              onClick={() => {
                setShowGrid((current) => !current)
                onStatus(showGrid ? t('aurion.vplan_grid_oculto_snap_refinado_permanece_ativo') : t('aurion.vplan_grid_visivel_com_snap_refinado_ativo'))
              }}
            />
            <MiniButton
              icon={<Ruler className="h-3.5 w-3.5" />}
              label={showDimensions ? t('aurion.vplan_cotas_visiveis') : t('aurion.vplan_cotas_ocultas')}
              compact
              active={showDimensions}
              onClick={() => {
                setShowDimensions((current) => !current)
                onStatus(showDimensions ? t('aurion.vplan_cotas_automaticas_ocultas') : t('aurion.vplan_cotas_automaticas_visiveis'))
              }}
            />
            <button
              type="button"
              className={`rounded-full border px-2.5 py-1 text-[11px] font-medium ${
                showViewBrowser
                  ? 'border-slate-900 bg-slate-900 text-white'
                  : 'border-slate-200/90 bg-white/88 text-slate-700'
              }`}
              onClick={() => setShowViewBrowser((current) => !current)}
            >
              Vistas
            </button>
            <MiniButton
              icon={<LocateFixed className="h-3.5 w-3.5" />}
              label={t('aurion.vplan_centralizar')}
              compact
              onClick={() => {
                viewportManager.centerCanvas(planContentBounds)
                onStatus(t('aurion.vplan_canvas_centralizado_sem_perder_a_area_util'))
              }}
            />
            {visibleWalls.length ? (
              <MiniButton
                icon={<ScanSearch className="h-3.5 w-3.5" />}
                label={t('aurion.vplan_enquadrar_tudo')}
                compact
                onClick={() => {
                  viewportManager.fitToViewport(planContentBounds)
                  onStatus(t('aurion.vplan_canvas_enquadrado_novamente_na_viewport'))
                }}
              />
            ) : null}
            {selectedWall ? (
              <MiniButton
                icon={<Crosshair className="h-3.5 w-3.5" />}
                label={t('aurion.vplan_ir_para_selecao')}
                compact
                onClick={() => {
                  if (!selectedWall.id) {
                    onStatus(t('aurion.vplan_nenhum_elemento_selecionado'))
                    return
                  }
                  viewportManager.focusSelection(selectedWall.id, (id) => {
                    const targetWall = visibleWalls.find((wall) => wall.id === id) ?? null
                    return wallBounds(targetWall)
                  })
                  onStatus(t('aurion.vplan_canvas_focado_em_id', undefined, { id: selectedWall.id }))
                }}
              />
            ) : null}
            {selectedWall ? (
              <MiniButton
                icon={<Trash2 className="h-3.5 w-3.5" />}
                label={t('aurion.vesta_remover')}
                compact
                testId="delete-button"
                onClick={() => void deleteSelectedWall()}
              />
            ) : null}
            {selectedWall ? (
              <span className="rounded-full border border-slate-200/90 bg-white/88 px-2.5 py-1 text-[11px] font-medium text-slate-700">
                {selectedWall.id}
              </span>
            ) : null}
            <span className="rounded-full border border-emerald-200 bg-emerald-50/92 px-2.5 py-1 text-[11px] font-medium text-emerald-700">
              nivel {activeLevelId}
            </span>
            {selectedElementIds.length > 1 ? (
              <span className="rounded-full border border-sky-200 bg-sky-50/92 px-2.5 py-1 text-[11px] font-medium text-sky-700">
                {selectedElementIds.length} selecionados
              </span>
            ) : null}
            {activeView?.section_box ? (
              <span className="rounded-full border border-amber-200 bg-amber-50/92 px-2.5 py-1 text-[11px] font-medium text-amber-700">
                corte ativo
              </span>
            ) : null}
            {activeHostWall ? (
              <span className="rounded-full border border-amber-200 bg-amber-50/92 px-2.5 py-1 text-[11px] font-medium text-amber-700">
                host ativo {activeHostWall.id}
              </span>
            ) : null}
            {draftLengthInput ? (
              <span className="rounded-full border border-sky-200 bg-sky-50/92 px-2.5 py-1 text-[11px] font-medium text-sky-700">
                comprimento: {draftLengthInput} m
              </span>
            ) : null}
          </div>
        </div>
      )}

      {!clarityLockInitial ? (
        <div
          className="pointer-events-auto absolute left-1/2 top-[54px] z-40 flex -translate-x-1/2 items-center gap-1 rounded-md border border-slate-200 bg-white/92 px-1.5 py-1 shadow-sm"
          onWheel={(event) => {
            event.preventDefault()
            switchLevelByDelta(event.deltaY > 0 ? 1 : -1)
          }}
        >
          {normalizedLevels.map((level) => {
            const label = level.id === 'level_-1' ? 'level_-1' : level.id === 'level_0' ? t('aurion.vplan_terreo') : level.id === 'level_1' ? t('aurion.vplan_pav_1') : level.id
            return (
              <button
                key={level.id}
                type="button"
                className={`h-7 rounded px-2 text-[11px] font-semibold ${
                  activeLevelId === level.id ? 'bg-slate-900 text-white' : 'text-slate-700 hover:bg-slate-100'
                }`}
                onClick={() => {
                  setViewportLevelId(level.id)
                  const matchingPlan = views.find((view) => view.view_type === 'floor_plan' && normalizeBimLevelId(view.level_id) === level.id)
                  if (matchingPlan) {
                    handleViewSwitch(matchingPlan)
                  } else {
                    onStatus(t('aurion.vplan_nivel_label_ativo', undefined, { label }))
                  }
                }}
              >
                {label}
              </button>
            )
          })}
        </div>
      ) : null}

      <div
        ref={viewportManager.containerRef}
        className="pointer-events-none relative flex-1 overflow-hidden bg-[linear-gradient(180deg,rgba(255,255,255,0.84),rgba(248,250,252,0.74))]"
      >
        <svg
          viewBox={`0 0 ${canvasWidth} ${canvasHeight}`}
          data-testid="main-canvas"
          data-canvas-testid="vesta-plan-canvas"
          className={`${canvasInputLocked ? 'pointer-events-none' : 'pointer-events-auto'} h-full w-full transition-all ${canvasCursorClass}`}
          onClick={(event) => void handleCanvasClick(event)}
          onMouseDown={handlePointerDown}
          onMouseMove={handlePointerMove}
          onMouseUp={() => void handlePointerUp()}
          onWheel={handleCanvasWheel}
          onMouseLeave={() => {
            pointerDownRef.current = false
            setSnapPreview(null)
            setHoveredWallId(null)
            setHoveredOpeningId(null)
            pendingDragStartRef.current = null
            if (moveStart || dragStart || panStart || directDrag || selectionBox) {
              void handlePointerUp()
            }
          }}
        >
          <rect x={0} y={0} width={canvasWidth} height={canvasHeight} fill="transparent" />
          {gridLines}
          {!clarityLockInitial ? (
            <g>
              <circle cx={originMarker.x} cy={originMarker.y} r={7} fill="#ffffff" stroke="#dc2626" strokeWidth={2} />
              <line
                x1={originMarker.x - 12}
                y1={originMarker.y}
                x2={originMarker.x + 12}
                y2={originMarker.y}
                stroke="#dc2626"
                strokeWidth={2}
              />
              <line
                x1={originMarker.x}
                y1={originMarker.y - 12}
                x2={originMarker.x}
                y2={originMarker.y + 12}
                stroke="#dc2626"
                strokeWidth={2}
              />
              <text x={originMarker.x + 16} y={originMarker.y - 10} fontSize="11" fill="#991b1b">
                0,0
              </text>
            </g>
          ) : null}

          {snapPreview ? (
            <>
              <line
                x1={snapPreview.screen.x}
                y1={0}
                x2={snapPreview.screen.x}
                y2={canvasHeight}
                stroke="#0ea5e9"
                strokeWidth={1.2}
                strokeDasharray="9 7"
                opacity={0.38}
              />
              <line
                x1={0}
                y1={snapPreview.screen.y}
                x2={canvasWidth}
                y2={snapPreview.screen.y}
                stroke="#0ea5e9"
                strokeWidth={1.2}
                strokeDasharray="9 7"
                opacity={0.38}
              />
            </>
          ) : null}

          {visibleConstraintLines.map((line, index) => {
            const start = toScreen(line.x1, line.y1)
            const end = toScreen(line.x2, line.y2)
            return (
              <line
                key={`${line.constraint_id}_${index}`}
                x1={start.x}
                y1={start.y}
                x2={end.x}
                y2={end.y}
                stroke={relationshipColor(line.type)}
                strokeWidth={2}
                strokeDasharray={constraintPreview && line.constraint_id.startsWith('preview_') ? '8 6' : '5 5'}
                opacity={0.85}
              />
            )
          })}

          {visibleConstraintAnchors.map((anchor, index) => {
            const point = toScreen(anchor.x, anchor.y)
            return (
              <g key={`${anchor.constraint_id}_${anchor.role}_${index}`}>
                <circle cx={point.x} cy={point.y} r={5} fill="#ffffff" stroke={relationshipColor(constraintPreview?.relationship || 'fixed')} strokeWidth={2} />
                <text x={point.x + 9} y={point.y - 8} fontSize="10" fill="#334155">
                  {anchor.role}
                </text>
              </g>
            )
          })}

          {activeView?.view_type !== 'section' && activeView?.view_type !== 'elevation'
            ? views
                .filter((view) => view.marker)
                .map((view) => {
                  const marker = view.marker
                  if (!marker) return null
                  const minX = planContentBounds.minX + 0.45
                  const maxX = planContentBounds.maxX - 0.45
                  const minY = planContentBounds.minY + 0.45
                  const maxY = planContentBounds.maxY - 0.45
                  const centerX = (minX + maxX) * 0.5
                  const centerY = (minY + maxY) * 0.5
                  const startWorld =
                    marker.kind === 'section'
                      ? marker.axis === 'vertical'
                        ? { x: centerX, y: minY }
                        : { x: minX, y: centerY }
                      : marker.direction === 'north'
                        ? { x: minX, y: minY }
                        : marker.direction === 'south'
                          ? { x: minX, y: maxY }
                          : marker.direction === 'east'
                            ? { x: maxX, y: minY }
                            : { x: minX, y: minY }
                  const endWorld =
                    marker.kind === 'section'
                      ? marker.axis === 'vertical'
                        ? { x: centerX, y: maxY }
                        : { x: maxX, y: centerY }
                      : marker.direction === 'north'
                        ? { x: maxX, y: minY }
                        : marker.direction === 'south'
                          ? { x: maxX, y: maxY }
                          : marker.direction === 'east'
                            ? { x: maxX, y: maxY }
                            : { x: minX, y: maxY }
                  const start = toScreen(startWorld.x, startWorld.y)
                  const end = toScreen(endWorld.x, endWorld.y)
                  const label = toScreen((startWorld.x + endWorld.x) * 0.5, (startWorld.y + endWorld.y) * 0.5)
                  return (
                    <g
                      key={view.id}
                      data-testid="vesta-view-marker"
                      pointerEvents="none"
                    >
                      <line x1={start.x} y1={start.y} x2={end.x} y2={end.y} stroke="#0f172a" strokeWidth={1.6} strokeDasharray="12 7" />
                      <circle cx={start.x} cy={start.y} r={8} fill="#ffffff" stroke="#0f172a" strokeWidth={1.5} />
                      <circle cx={end.x} cy={end.y} r={8} fill="#ffffff" stroke="#0f172a" strokeWidth={1.5} />
                      <rect
                        x={label.x - 18}
                        y={label.y - 11}
                        width={36}
                        height={22}
                        rx={4}
                        fill="#0f172a"
                        pointerEvents="auto"
                        className="cursor-pointer"
                        onClick={(event) => {
                          event.stopPropagation()
                          handleViewSwitch(view)
                        }}
                      />
                      <text x={label.x} y={label.y + 4} textAnchor="middle" fontSize="11" fontWeight={700} fill="#ffffff">
                        {marker.label}
                      </text>
                    </g>
                  )
                })
            : null}

          {visibleSurfaces.map((surface) => {
            const path = surface.polygon
              .map((point, index) => {
                const screen = toScreen(point.x, point.y)
                return `${index === 0 ? 'M' : 'L'} ${screen.x} ${screen.y}`
              })
              .join(' ')
            const active = selectedElementIds.includes(surface.id)
            const color = surface.type === 'floor' ? '#0f766e' : surface.type === 'slab' ? '#64748b' : '#7c3aed'
            const bounds = polygonBounds(surface.polygon, 0)
            const labelPoint = bounds
              ? toScreen((bounds.minX + bounds.maxX) * 0.5, (bounds.minY + bounds.maxY) * 0.5)
              : null
            return (
              <g key={surface.id} data-testid={`vesta-${surface.type}`} data-element-id={surface.id} pointerEvents="none">
                {active ? (
                  <path
                    d={`${path} Z`}
                    fill="transparent"
                    stroke="#0ea5e9"
                    strokeWidth={7}
                    strokeLinejoin="round"
                    opacity={0.22}
                  />
                ) : null}
                <path
                  d={`${path} Z`}
                  fill={surface.type === 'ceiling' ? 'rgba(124,58,237,0.08)' : surface.type === 'floor' ? 'rgba(15,118,110,0.1)' : 'rgba(100,116,139,0.12)'}
                  stroke={active ? '#0f172a' : color}
                  strokeWidth={active ? 2.4 : 1.4}
                  strokeDasharray={surface.type === 'ceiling' ? '7 5' : undefined}
                />
                {labelPoint && (active || showDetailedViewLabels) ? (
                  <text x={labelPoint.x} y={labelPoint.y} textAnchor="middle" fontSize="10" fill={color}>
                    {surface.type === 'floor' ? 'piso' : surface.type === 'slab' ? 'laje' : 'forro'}
                  </text>
                ) : null}
              </g>
            )
          })}

          {visibleRoofs.map((roof) => {
            const path = roof.footprint
              .map((point, index) => {
                const screen = toScreen(point.x, point.y)
                return `${index === 0 ? 'M' : 'L'} ${screen.x} ${screen.y}`
              })
              .join(' ')
            const active = selectedElementIds.includes(roof.id)
            const bounds = polygonBounds(roof.footprint, 0)
            const labelPoint = bounds
              ? toScreen((bounds.minX + bounds.maxX) * 0.5, (bounds.minY + bounds.maxY) * 0.5)
              : null
            return (
              <g key={roof.id} data-testid="vesta-roof" data-element-id={roof.id} pointerEvents="none">
                {active ? <path d={`${path} Z`} fill="transparent" stroke="#0ea5e9" strokeWidth={7} opacity={0.22} /> : null}
                <path
                  d={`${path} Z`}
                  fill="rgba(185,28,28,0.08)"
                  stroke={active ? '#0f172a' : '#b91c1c'}
                  strokeWidth={active ? 2.5 : 1.6}
                  strokeDasharray="10 6"
                  strokeLinejoin="round"
                />
                {labelPoint && (active || showDetailedViewLabels) ? (
                  <text x={labelPoint.x} y={labelPoint.y} textAnchor="middle" fontSize="10" fill="#991b1b">
                    telhado {Math.round(roof.slope_ratio * 100)}%
                  </text>
                ) : null}
              </g>
            )
          })}

          {visibleStairs.map((stair) => {
            const polygon = stairPlanPolygon(stair)
            const path = polygon
              .map((point, index) => {
                const screen = toScreen(point.x, point.y)
                return `${index === 0 ? 'M' : 'L'} ${screen.x} ${screen.y}`
              })
              .join(' ')
            const run = Math.max(0.5, stair.tread_m * stair.steps)
            const treadLines = Array.from({ length: Math.min(stair.steps, 18) }, (_, index) => {
              const ratio = (index + 1) / stair.steps
              const angle = (stair.rotation_deg * Math.PI) / 180
              const cos = Math.cos(angle)
              const sin = Math.sin(angle)
              const x = run * ratio
              const halfWidth = stair.width_m * 0.5
              const a = {
                x: stair.location.x + x * cos - -halfWidth * sin,
                y: stair.location.y + x * sin + -halfWidth * cos,
              }
              const b = {
                x: stair.location.x + x * cos - halfWidth * sin,
                y: stair.location.y + x * sin + halfWidth * cos,
              }
              return { a, b }
            })
            const active = selectedElementIds.includes(stair.id)
            return (
              <g key={stair.id} data-testid="vesta-stair" data-element-id={stair.id} pointerEvents="none">
                {active ? <path d={`${path} Z`} fill="transparent" stroke="#0ea5e9" strokeWidth={6} opacity={0.22} /> : null}
                <path d={`${path} Z`} fill="rgba(234,88,12,0.1)" stroke={active ? '#0f766e' : '#ea580c'} strokeWidth={active ? 2.4 : 1.6} />
                {treadLines.map((line, index) => {
                  const a = toScreen(line.a.x, line.a.y)
                  const b = toScreen(line.b.x, line.b.y)
                  return <line key={`${stair.id}_${index}`} x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke="#ea580c" strokeWidth={0.9} opacity={0.8} />
                })}
              </g>
            )
          })}

          {visibleWalls.map((wall) => {
            const start = toScreen(wall.x1, wall.y1)
            const end = toScreen(wall.x2, wall.y2)
            const mid = toScreen((wall.x1 + wall.x2) * 0.5, (wall.y1 + wall.y2) * 0.5)
            const active = selectedElementIds.includes(wall.id)
            const hostActive = activeHostWall?.id === wall.id
            const hovered = hoveredWallId === wall.id
            const wallStroke = resolveAbntPlanWallStrokeStyle(wall)
            const badges = relationBadgesByWall.get(wall.id) ?? []
            const wallLabel = active
              ? `${wall.id} ${wallLength(wall).toFixed(2)} m`
              : hostActive
                ? t('aurion.vplan_id_host_ativo', undefined, { id: wall.id })
              : hovered
                ? `${wall.id}`
                : `${wallLength(wall).toFixed(2)} m`
            const labelWidth = active ? 126 : hostActive ? 118 : hovered ? 94 : 72
            return (
              <g
                key={wall.id}
                data-testid="vesta-wall"
                data-wall-id={wall.id}
                data-start={`${wall.x1.toFixed(3)},${wall.y1.toFixed(3)}`}
                data-end={`${wall.x2.toFixed(3)},${wall.y2.toFixed(3)}`}
                data-thickness={String(wall.thickness_m ?? 0.15)}
                opacity={selectionActive && !active && !hostActive ? (hovered ? 0.78 : 0.36) : 1}
              >
                {hovered && !active ? (
                  <line
                    x1={start.x}
                    y1={start.y}
                    x2={end.x}
                    y2={end.y}
                    stroke="rgba(6, 182, 212, 0.12)"
                    strokeWidth={20}
                    strokeLinecap="round"
                  />
                ) : null}
                {hostActive && !active ? (
                  <line
                    x1={start.x}
                    y1={start.y}
                    x2={end.x}
                    y2={end.y}
                    stroke="rgba(245,158,11,0.22)"
                    strokeWidth={14}
                    strokeLinecap="round"
                  />
                ) : null}
                {active ? (
                  <line
                    x1={start.x}
                    y1={start.y}
                    x2={end.x}
                    y2={end.y}
                    stroke="rgba(14,165,233,0.28)"
                    strokeWidth={16}
                    strokeLinecap="round"
                  />
                ) : null}
                <line
                  x1={start.x}
                  y1={start.y}
                  x2={end.x}
                  y2={end.y}
                  stroke={active ? '#0f766e' : hostActive ? '#d97706' : hovered ? '#06b6d4' : '#1e293b'}
                  strokeWidth={
                    active
                      ? Math.max(8, wallStroke.width + 1)
                      : hostActive
                        ? Math.max(6.2, wallStroke.width)
                        : hovered
                          ? Math.max(6.5, wallStroke.width)
                          : wallStroke.width
                  }
                  strokeDasharray={wallStroke.dash}
                  strokeLinecap="round"
                  opacity={wallStroke.opacity}
                />
                <circle
                  cx={start.x}
                  cy={start.y}
                  r={active ? 6 : hostActive ? 5.7 : hovered ? 5.5 : 4}
                  fill={active ? '#0f766e' : hostActive ? '#d97706' : hovered ? '#06b6d4' : '#475569'}
                />
                <circle
                  cx={end.x}
                  cy={end.y}
                  r={active ? 6 : hostActive ? 5.7 : hovered ? 5.5 : 4}
                  fill={active ? '#0f766e' : hostActive ? '#d97706' : hovered ? '#06b6d4' : '#475569'}
                />
                {active ? (
                  <>
                    <rect x={start.x - 4} y={start.y - 4} width={8} height={8} rx={2} fill="#ffffff" stroke="#0f766e" strokeWidth={2} />
                    <rect x={end.x - 4} y={end.y - 4} width={8} height={8} rx={2} fill="#ffffff" stroke="#0f766e" strokeWidth={2} />
                    <rect x={mid.x - 5} y={mid.y - 5} width={10} height={10} rx={3} fill="#14b8a6" stroke="#ffffff" strokeWidth={2} />
                  </>
                ) : hostActive ? (
                  <rect x={mid.x - 5} y={mid.y - 5} width={10} height={10} rx={3} fill="#f59e0b" stroke="#ffffff" strokeWidth={2} />
                ) : null}
                {showDetailedViewLabels || active || hostActive || hovered ? (
                  <>
                    <rect
                      x={mid.x - labelWidth * 0.5}
                      y={mid.y - 18}
                      width={labelWidth}
                      height={18}
                      rx={9}
                      fill="rgba(255,255,255,0.95)"
                      stroke={active ? '#0f766e' : hostActive ? '#fbbf24' : hovered ? '#7dd3fc' : '#dbe2ea'}
                    />
                    <text x={mid.x} y={mid.y - 5} textAnchor="middle" fontSize="11" fill="#0f172a">
                      {wallLabel}
                    </text>
                  </>
                ) : null}
                {showDimensionGeometry
                  ? badges.slice(0, 2).map((badge, index) => (
                      <g key={badge.id}>
                        <rect
                          x={mid.x - 34}
                          y={mid.y + 6 + index * 18}
                          width={68}
                          height={16}
                          rx={8}
                          fill={badge.satisfied ? 'rgba(16,185,129,0.18)' : 'rgba(245,158,11,0.18)'}
                          stroke={badge.satisfied ? '#10b981' : '#f59e0b'}
                        />
                        <circle cx={mid.x - 23} cy={mid.y + 14 + index * 18} r={5} fill={relationshipColor(badge.type)} />
                        <text x={mid.x - 23} y={mid.y + 17 + index * 18} textAnchor="middle" fontSize="7" fill="#ffffff">
                          {relationshipBadge(badge.type)}
                        </text>
                        <text x={mid.x + 6} y={mid.y + 18 + index * 18} textAnchor="middle" fontSize="10" fill="#0f172a">
                          {badge.type}
                        </text>
                      </g>
                    ))
                  : null}
              </g>
            )
          })}

          {visibleOpenings.map((opening) => {
            const start = toScreen(opening.start.x, opening.start.y)
            const end = toScreen(opening.end.x, opening.end.y)
            const hinge = toScreen(opening.hinge.x, opening.hinge.y)
            const swing = toScreen(opening.swing.x, opening.swing.y)
            const radius = Math.max(10, Math.hypot(hinge.x - swing.x, hinge.y - swing.y))
            const midX = (start.x + end.x) * 0.5
            const midY = (start.y + end.y) * 0.5
            const active = selectedElementIds.includes(opening.id)
            const hovered = hoveredOpeningId === opening.id
            if (opening.type === 'door') {
              return (
                <g key={opening.id} data-testid="vesta-door" pointerEvents="none">
                  {active || hovered ? (
                    <line
                      x1={start.x}
                      y1={start.y}
                      x2={end.x}
                      y2={end.y}
                      stroke={active ? 'rgba(14,165,233,0.32)' : 'rgba(6,182,212,0.2)'}
                      strokeWidth={20}
                      strokeLinecap="round"
                    />
                  ) : null}
                  <line x1={start.x} y1={start.y} x2={end.x} y2={end.y} stroke="#f8fafc" strokeWidth={12} strokeLinecap="round" />
                  <line x1={hinge.x} y1={hinge.y} x2={swing.x} y2={swing.y} stroke={active ? '#0f766e' : hovered ? '#06b6d4' : '#0f172a'} strokeWidth={active ? 2.8 : 2.2} strokeLinecap="round" />
                  <path d={`M ${hinge.x} ${hinge.y} A ${radius} ${radius} 0 0 1 ${swing.x} ${swing.y}`} fill="none" stroke={active ? '#0f766e' : hovered ? '#06b6d4' : '#0f172a'} strokeWidth={active ? 2 : 1.6} />
                  {active ? <rect x={midX - 5} y={midY - 5} width={10} height={10} rx={3} fill="#ffffff" stroke="#0f766e" strokeWidth={2} /> : null}
                </g>
              )
            }
            return (
              <g key={opening.id} data-testid="vesta-window" pointerEvents="none">
                {active || hovered ? (
                  <line
                    x1={start.x}
                    y1={start.y}
                    x2={end.x}
                    y2={end.y}
                    stroke={active ? 'rgba(14,165,233,0.3)' : 'rgba(6,182,212,0.18)'}
                    strokeWidth={18}
                    strokeLinecap="round"
                  />
                ) : null}
                <line x1={start.x} y1={start.y} x2={end.x} y2={end.y} stroke="#f8fafc" strokeWidth={11} strokeLinecap="round" />
                <line x1={start.x} y1={start.y} x2={end.x} y2={end.y} stroke={active ? '#0f766e' : hovered ? '#06b6d4' : '#2563eb'} strokeWidth={active ? 3.6 : 3} strokeLinecap="round" />
                <line x1={start.x} y1={start.y + 4} x2={end.x} y2={end.y + 4} stroke="#93c5fd" strokeWidth={1.4} strokeLinecap="round" />
                {active ? <rect x={midX - 5} y={midY - 5} width={10} height={10} rx={3} fill="#ffffff" stroke="#0f766e" strokeWidth={2} /> : null}
                <text x={midX} y={midY - 8} textAnchor="middle" fontSize="9" fill="#1d4ed8">
                  janela
                </text>
              </g>
            )
          })}

          {openingGhost ? (
            <g pointerEvents="none" opacity={0.9}>
              {(() => {
                const start = toScreen(openingGhost.start.x, openingGhost.start.y)
                const end = toScreen(openingGhost.end.x, openingGhost.end.y)
                const hinge = toScreen(openingGhost.hinge.x, openingGhost.hinge.y)
                const swing = toScreen(openingGhost.swing.x, openingGhost.swing.y)
                const radius = Math.max(10, Math.hypot(hinge.x - swing.x, hinge.y - swing.y))
                const isDoor = tool === 'door'
                return (
                  <>
                    <line x1={start.x} y1={start.y} x2={end.x} y2={end.y} stroke="#ffffff" strokeWidth={13} strokeLinecap="round" />
                    <line
                      x1={start.x}
                      y1={start.y}
                      x2={end.x}
                      y2={end.y}
                      stroke={isDoor ? '#f59e0b' : '#2563eb'}
                      strokeWidth={3}
                      strokeDasharray="7 5"
                      strokeLinecap="round"
                    />
                    {isDoor ? (
                      <>
                        <line x1={hinge.x} y1={hinge.y} x2={swing.x} y2={swing.y} stroke="#f59e0b" strokeWidth={2.2} strokeLinecap="round" />
                        <path d={`M ${hinge.x} ${hinge.y} A ${radius} ${radius} 0 0 1 ${swing.x} ${swing.y}`} fill="none" stroke="#f59e0b" strokeWidth={1.6} strokeDasharray="5 4" />
                      </>
                    ) : null}
                    <text x={(start.x + end.x) * 0.5} y={(start.y + end.y) * 0.5 - 10} textAnchor="middle" fontSize="10" fill={isDoor ? '#92400e' : '#1d4ed8'}>
                      {isDoor ? 'porta' : 'janela'}
                    </text>
                  </>
                )
              })()}
            </g>
          ) : null}

          {openingDragGhost ? (
            <g pointerEvents="none" opacity={0.9}>
              {(() => {
                const start = toScreen(openingDragGhost.start.x, openingDragGhost.start.y)
                const end = toScreen(openingDragGhost.end.x, openingDragGhost.end.y)
                const hinge = toScreen(openingDragGhost.hinge.x, openingDragGhost.hinge.y)
                const swing = toScreen(openingDragGhost.swing.x, openingDragGhost.swing.y)
                const radius = Math.max(10, Math.hypot(hinge.x - swing.x, hinge.y - swing.y))
                const isDoor = openingDragGhost.type === 'door'
                return (
                  <>
                    <line x1={start.x} y1={start.y} x2={end.x} y2={end.y} stroke="rgba(20,184,166,0.18)" strokeWidth={18} strokeLinecap="round" />
                    <line
                      x1={start.x}
                      y1={start.y}
                      x2={end.x}
                      y2={end.y}
                      stroke="#14b8a6"
                      strokeWidth={3.2}
                      strokeDasharray="8 6"
                      strokeLinecap="round"
                    />
                    {isDoor ? (
                      <>
                        <line x1={hinge.x} y1={hinge.y} x2={swing.x} y2={swing.y} stroke="#14b8a6" strokeWidth={2.2} strokeLinecap="round" />
                        <path d={`M ${hinge.x} ${hinge.y} A ${radius} ${radius} 0 0 1 ${swing.x} ${swing.y}`} fill="none" stroke="#14b8a6" strokeWidth={1.6} strokeDasharray="5 4" />
                      </>
                    ) : null}
                    <text x={(start.x + end.x) * 0.5} y={(start.y + end.y) * 0.5 - 10} textAnchor="middle" fontSize="10" fill="#0f766e">
                      mover {isDoor ? 'porta' : 'janela'}
                    </text>
                  </>
                )
              })()}
            </g>
          ) : null}

          {moveGhostWall ? (
            <g opacity={0.85}>
              <line
                x1={toScreen(moveGhostWall.x1, moveGhostWall.y1).x}
                y1={toScreen(moveGhostWall.x1, moveGhostWall.y1).y}
                x2={toScreen(moveGhostWall.x2, moveGhostWall.y2).x}
                y2={toScreen(moveGhostWall.x2, moveGhostWall.y2).y}
                stroke="#14b8a6"
                strokeWidth={5}
                strokeDasharray="9 7"
              />
              <circle
                cx={toScreen(moveGhostWall.x1, moveGhostWall.y1).x}
                cy={toScreen(moveGhostWall.x1, moveGhostWall.y1).y}
                r={5}
                fill="rgba(20, 184, 166, 0.4)"
                stroke="#14b8a6"
                strokeWidth={1.5}
              />
              <circle
                cx={toScreen(moveGhostWall.x2, moveGhostWall.y2).x}
                cy={toScreen(moveGhostWall.x2, moveGhostWall.y2).y}
                r={5}
                fill="rgba(20, 184, 166, 0.4)"
                stroke="#14b8a6"
                strokeWidth={1.5}
              />
            </g>
          ) : null}

          {showDimensions && showDimensionGeometry ? (
            <g pointerEvents="none">
              {automaticWallDimensions.map(({ id, geometry }) => {
                const dimStart = toScreen(geometry.dimStart.x, geometry.dimStart.y)
                const dimEnd = toScreen(geometry.dimEnd.x, geometry.dimEnd.y)
                const start = toScreen(geometry.start.x, geometry.start.y)
                const end = toScreen(geometry.end.x, geometry.end.y)
                const label = toScreen(geometry.label.x, geometry.label.y)
                const width = dimensionLabelWidth(geometry.value)
                return (
                  <g key={`dim_${id}`} opacity={0.82}>
                    <line x1={start.x} y1={start.y} x2={dimStart.x} y2={dimStart.y} stroke="#64748b" strokeWidth={1} strokeDasharray="3 4" />
                    <line x1={end.x} y1={end.y} x2={dimEnd.x} y2={dimEnd.y} stroke="#64748b" strokeWidth={1} strokeDasharray="3 4" />
                    <line x1={dimStart.x} y1={dimStart.y} x2={dimEnd.x} y2={dimEnd.y} stroke="#334155" strokeWidth={1.3} />
                    <circle cx={dimStart.x} cy={dimStart.y} r={2.4} fill="#334155" />
                    <circle cx={dimEnd.x} cy={dimEnd.y} r={2.4} fill="#334155" />
                    <rect x={label.x - width * 0.5} y={label.y - 18} width={width} height={17} rx={8.5} fill="rgba(255,255,255,0.96)" stroke="#cbd5e1" />
                    <text x={label.x} y={label.y - 6} textAnchor="middle" fontSize="10" fill="#0f172a">
                      {geometry.value.toFixed(2)} m
                    </text>
                  </g>
                )
              })}
              {interElementDimension ? (() => {
                const dimStart = toScreen(interElementDimension.dimStart.x, interElementDimension.dimStart.y)
                const dimEnd = toScreen(interElementDimension.dimEnd.x, interElementDimension.dimEnd.y)
                const start = toScreen(interElementDimension.start.x, interElementDimension.start.y)
                const end = toScreen(interElementDimension.end.x, interElementDimension.end.y)
                const label = toScreen(interElementDimension.label.x, interElementDimension.label.y)
                const width = dimensionLabelWidth(interElementDimension.value) + 20
                return (
                  <g opacity={0.9}>
                    <line x1={start.x} y1={start.y} x2={dimStart.x} y2={dimStart.y} stroke="#7c3aed" strokeWidth={1.2} strokeDasharray="4 4" />
                    <line x1={end.x} y1={end.y} x2={dimEnd.x} y2={dimEnd.y} stroke="#7c3aed" strokeWidth={1.2} strokeDasharray="4 4" />
                    <line x1={dimStart.x} y1={dimStart.y} x2={dimEnd.x} y2={dimEnd.y} stroke="#7c3aed" strokeWidth={1.8} strokeDasharray="6 4" />
                    <rect x={label.x - width * 0.5} y={label.y - 20} width={width} height={18} rx={9} fill="rgba(255,255,255,0.97)" stroke="#7c3aed" />
                    <text x={label.x} y={label.y - 7} textAnchor="middle" fontSize="10" fill="#4c1d95">
                      entre elementos {interElementDimension.value.toFixed(2)} m
                    </text>
                  </g>
                )
              })() : null}
            </g>
          ) : null}

          {temporaryDimension && showDimensions && showDimensionGeometry ? (
            <g>
              <line
                x1={toScreen(temporaryDimension.start.x, temporaryDimension.start.y).x}
                y1={toScreen(temporaryDimension.start.x, temporaryDimension.start.y).y}
                x2={toScreen(temporaryDimension.dimStart.x, temporaryDimension.dimStart.y).x}
                y2={toScreen(temporaryDimension.dimStart.x, temporaryDimension.dimStart.y).y}
                stroke="#0f766e"
                strokeWidth={1.5}
              />
              <line
                x1={toScreen(temporaryDimension.end.x, temporaryDimension.end.y).x}
                y1={toScreen(temporaryDimension.end.x, temporaryDimension.end.y).y}
                x2={toScreen(temporaryDimension.dimEnd.x, temporaryDimension.dimEnd.y).x}
                y2={toScreen(temporaryDimension.dimEnd.x, temporaryDimension.dimEnd.y).y}
                stroke="#0f766e"
                strokeWidth={1.5}
              />
              <line
                x1={toScreen(temporaryDimension.dimStart.x, temporaryDimension.dimStart.y).x}
                y1={toScreen(temporaryDimension.dimStart.x, temporaryDimension.dimStart.y).y}
                x2={toScreen(temporaryDimension.dimEnd.x, temporaryDimension.dimEnd.y).x}
                y2={toScreen(temporaryDimension.dimEnd.x, temporaryDimension.dimEnd.y).y}
                stroke="#0f766e"
                strokeWidth={2}
                strokeDasharray="7 5"
              />
              <rect
                x={toScreen(temporaryDimension.label.x, temporaryDimension.label.y).x - 34}
                y={toScreen(temporaryDimension.label.x, temporaryDimension.label.y).y - 24}
                width={68}
                height={18}
                rx={9}
                fill="rgba(255,255,255,0.95)"
                stroke="#0f766e"
              />
              <text
                x={toScreen(temporaryDimension.label.x, temporaryDimension.label.y).x}
                y={toScreen(temporaryDimension.label.x, temporaryDimension.label.y).y - 11}
                textAnchor="middle"
                fontSize="11"
                fill="#0f172a"
              >
                {temporaryDimension.value.toFixed(2)} m
              </text>
            </g>
          ) : null}

          {activeDraftStart && snapPreview ? (
            <g>
              <line
                x1={toScreen(activeDraftStart.x, activeDraftStart.y).x}
                y1={toScreen(activeDraftStart.x, activeDraftStart.y).y}
                x2={snapPreview.screen.x}
                y2={snapPreview.screen.y}
                stroke="rgba(249, 115, 22, 0.15)"
                strokeWidth={14}
                strokeDasharray="8 6"
                strokeLinecap="round"
              />
              <line
                x1={toScreen(activeDraftStart.x, activeDraftStart.y).x}
                y1={toScreen(activeDraftStart.x, activeDraftStart.y).y}
                x2={snapPreview.screen.x}
                y2={snapPreview.screen.y}
                stroke="#f97316"
                strokeWidth={3}
                strokeDasharray="8 6"
                strokeLinecap="round"
              />
              <circle
                cx={toScreen(activeDraftStart.x, activeDraftStart.y).x}
                cy={toScreen(activeDraftStart.x, activeDraftStart.y).y}
                r={6}
                fill="#f97316"
              />
            </g>
          ) : null}

          {isDrawingWallPolyline && wallPathFirstPoint ? (
            <g data-testid="vesta-wall-polyline-preview" pointerEvents="none">
              {currentPath.map((point, index) => {
                const screen = toScreen(point.x, point.y)
                const isFirst = index === 0
                const isLast = index === currentPath.length - 1
                return (
                  <g key={`wall_path_point_${index}`}>
                    <circle
                      cx={screen.x}
                      cy={screen.y}
                      r={isFirst ? 11 : isLast ? 8 : 6}
                      fill={isFirst ? (wallPathClosePossible ? 'rgba(34,197,94,0.26)' : 'rgba(249,115,22,0.22)') : 'rgba(249,115,22,0.18)'}
                      stroke={isFirst ? (wallPathClosePossible ? '#16a34a' : '#f97316') : '#f97316'}
                      strokeWidth={isFirst ? 2.4 : 1.8}
                    />
                    <circle cx={screen.x} cy={screen.y} r={3.5} fill={isFirst && wallPathClosePossible ? '#16a34a' : '#f97316'} />
                  </g>
                )
              })}
              {wallPathClosePossible ? (
                <g data-testid="vesta-wall-close-preview">
                  {(() => {
                    const first = toScreen(wallPathFirstPoint.x, wallPathFirstPoint.y)
                    return (
                      <>
                        <circle cx={first.x} cy={first.y} r={18} fill="none" stroke="#16a34a" strokeWidth={2.2} strokeDasharray="5 4" />
                        <rect x={first.x + 12} y={first.y + 10} width={58} height={22} rx={11} fill="rgba(22,101,52,0.92)" />
                        <text x={first.x + 41} y={first.y + 25} textAnchor="middle" fontSize="11" fontWeight={800} fill="#f0fdf4">
                          fechar
                        </text>
                      </>
                    )
                  })()}
                </g>
              ) : null}
            </g>
          ) : null}

          {snapPreview ? (
            <g>
              <circle cx={snapPreview.screen.x} cy={snapPreview.screen.y} r={15} fill="rgba(14,165,233,0.16)" stroke="#38bdf8" strokeWidth={1.5} />
              <circle cx={snapPreview.screen.x} cy={snapPreview.screen.y} r={8} fill="#0ea5e9" stroke="#ffffff" strokeWidth={2} />
              <line x1={snapPreview.screen.x - 13} y1={snapPreview.screen.y} x2={snapPreview.screen.x + 13} y2={snapPreview.screen.y} stroke="#0284c7" strokeWidth={1.2} />
              <line x1={snapPreview.screen.x} y1={snapPreview.screen.y - 13} x2={snapPreview.screen.x} y2={snapPreview.screen.y + 13} stroke="#0284c7" strokeWidth={1.2} />
              <rect
                x={snapPreview.screen.x + 10}
                y={snapPreview.screen.y - 28}
                width={Math.max(112, snapFullLabel(snapPreview.label).length * 8 + 46)}
                height={24}
                rx={12}
                fill="rgba(15,23,42,0.9)"
              />
              <text
                x={snapPreview.screen.x + 22}
                y={snapPreview.screen.y - 12}
                textAnchor="middle"
                fontSize="9"
                fontWeight="700"
                fill="#7dd3fc"
              >
                {snapPriority(snapPreview.label)}
              </text>
              <text
                x={snapPreview.screen.x + 10 + Math.max(112, snapFullLabel(snapPreview.label).length * 8 + 46) * 0.56}
                y={snapPreview.screen.y - 12}
                textAnchor="middle"
                fontSize="11"
                fill="#f8fafc"
              >
                {snapFullLabel(snapPreview.label)}
              </text>
            </g>
          ) : null}

          {clickFeedback ? (
            <g opacity={clickFeedback.opacity}>
              <circle
                cx={clickFeedback.x}
                cy={clickFeedback.y}
                r={8}
                fill="none"
                stroke="#06b6d4"
                strokeWidth={2.5}
              />
              <circle
                cx={clickFeedback.x}
                cy={clickFeedback.y}
                r={4}
                fill="#06b6d4"
                opacity={0.6}
              />
            </g>
          ) : null}

          {selectionBox ? (
            <rect
              data-testid="vesta-selection-area"
              x={screenRectFromSelectionBox(selectionBox).x}
              y={screenRectFromSelectionBox(selectionBox).y}
              width={screenRectFromSelectionBox(selectionBox).width}
              height={screenRectFromSelectionBox(selectionBox).height}
              fill="rgba(14,165,233,0.1)"
              stroke="#0ea5e9"
              strokeWidth={1.6}
              strokeDasharray="6 5"
            />
          ) : null}

          {activeView?.view_type === 'section' || activeView?.view_type === 'elevation'
            ? (() => {
                const minElevation = Math.min(...normalizedLevels.map((level) => level.elevation_m), -0.3)
                const maxElevation = Math.max(...normalizedLevels.map((level) => level.elevation_m), 3)
                const scale = Math.min(94, (canvasHeight * 0.62) / Math.max(3.2, maxElevation - minElevation + 1.2))
                const baseYFor = (elevation: number) => canvasHeight - 96 - (elevation - minElevation) * scale
                const wallItems = normalizedWalls.length ? normalizedWalls : visibleWalls
                return (
                  <g data-testid="vesta-section-view" pointerEvents="none">
                    <rect x={0} y={0} width={canvasWidth} height={canvasHeight} fill="#f8fafc" opacity={0.98} />
                    <rect x={42} y={44} width={canvasWidth - 84} height={canvasHeight - 96} fill="#ffffff" stroke="#cbd5e1" strokeWidth={1.2} />
                    {normalizedLevels.map((level) => {
                      const y = baseYFor(level.elevation_m)
                      return (
                        <g key={`section_level_${level.id}`}>
                          <line x1={70} y1={y} x2={canvasWidth - 70} y2={y} stroke="#64748b" strokeWidth={1} strokeDasharray="8 6" />
                          <text x={78} y={y - 7} fontSize="11" fill="#334155" fontWeight={700}>
                            {level.id === 'level_-1' ? t('aurion.vulcano_tool_foundation') : level.id === 'level_0' ? t('aurion.vplan_terreo') : level.id === 'level_1' ? t('aurion.vplan_pav_1') : level.id}
                          </text>
                        </g>
                      )
                    })}
                    {wallItems.map((wall, index) => {
                      const level = normalizedLevels.find((item) => item.id === normalizeBimLevelId(wall.level_id))
                      const baseElevation = level?.elevation_m ?? 0
                      const wallHeight = Math.max(0.4, Number(wall.height_m ?? activeLevelDeltaM))
                      const x = 138 + (index % 16) * Math.max(34, (canvasWidth - 280) / Math.max(1, Math.min(wallItems.length, 16)))
                      const baseY = baseYFor(baseElevation)
                      const heightPx = wallHeight * scale
                      return (
                        <g key={`section_wall_${wall.id}`}>
                          <rect x={x} y={baseY - heightPx} width={26} height={heightPx} fill="#dbeafe" stroke="#0f172a" strokeWidth={1.6} />
                          <text x={x + 13} y={baseY - heightPx - 8} textAnchor="middle" fontSize="9" fill="#0f172a">
                            {wall.id}
                          </text>
                        </g>
                      )
                    })}
                    <text x={canvasWidth * 0.5} y={30} textAnchor="middle" fontSize="13" fill="#0f172a" fontWeight={800}>
                      {activeView?.name || t('aurion.section')}
                    </text>
                  </g>
                )
              })()
            : null}

          {activeView?.section_box ? (
            <rect
              x={canvasWidth * 0.18}
              y={canvasHeight * 0.16}
              width={canvasWidth * 0.64}
              height={canvasHeight * 0.58}
              rx={20}
              fill="transparent"
              stroke="#f59e0b"
              strokeWidth={2}
              strokeDasharray="12 8"
            />
          ) : null}
        </svg>

        {!clarityLockInitial ? (
          <div className="pointer-events-none absolute bottom-4 right-4 z-10 max-w-[min(720px,calc(100%-2rem))] rounded-full border border-slate-200/90 bg-white/90 px-3 py-2 shadow-sm backdrop-blur">
            <div className="flex flex-wrap items-center gap-2 text-[11px] font-medium text-slate-700">
              <span className="rounded-full bg-slate-900 px-2 py-1 text-white">{t('aurion.vplan_ferramenta')} {activeToolLabel}</span>
              <span>{t('aurion.ws_selection')} {selectedContextLabel}</span>
              <span>{t('aurion.vplan_nivel')} {activeLevelId}</span>
              <span>{t('aurion.vplan_modo')} {currentModeLabel}</span>
              <span>{t('aurion.snap_lower')} {snapPreview ? `${snapFullLabel(snapPreview.label)} ${snapPriority(snapPreview.label)}` : t('aurion.grid_lower')}</span>
              <span>{t('aurion.grid_lower')} {showGrid ? `${planGridStep} m` : t('aurion.off')}</span>
              <span>{t('aurion.vplan_cotas')} {showDimensions ? t('aurion.on') : t('aurion.off')}</span>
            </div>
          </div>
        ) : null}

        {showViewBrowser && !clarityLockInitial ? (
          <ProjectBrowser
            title={activeView?.name || t('aurion.floor_plan')}
            subtitle={projectId ? t('aurion.merc_project_id_template', undefined, { id: projectId }) : t('aurion.vplan_browser_do_authoring_ativo')}
            sections={projectBrowserSections}
            className="pointer-events-auto absolute left-4 top-16 w-[280px]"
          />
        ) : null}

        {publicDemo && showViewBrowser && !clarityLockInitial ? (
          <div
            className="pointer-events-auto absolute left-4 bottom-4 z-20 w-[280px] rounded-xl border border-slate-200 bg-white/95 p-3 text-xs text-slate-700 shadow-sm backdrop-blur"
            data-testid="sprint121-documentation-panel"
          >
            <div className="flex items-start justify-between gap-2">
              <div>
                <div className="text-[10px] font-semibold uppercase tracking-[0.18em] text-slate-500">{t('aurion.platform_documentation')}</div>
                <div className="mt-1 font-semibold text-slate-900">{t('aurion.vplan_pranchas_e_views')}</div>
              </div>
              <span
                className={`rounded-full border px-2 py-1 text-[10px] ${
                  sprint121Documentation.sheetConsistency.valid
                    ? 'border-emerald-200 bg-emerald-50 text-emerald-700'
                    : 'border-amber-200 bg-amber-50 text-amber-700'
                }`}
                data-testid="sprint121-sheet-consistency-status"
              >
                {sprint121StatusLabel}
              </span>
            </div>
            <div className="mt-3 grid gap-2">
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-2">
                <div className="font-medium text-slate-900">{sprint121PlanView?.name || t('aurion.floor_plan')}</div>
                <div className="mt-1 text-slate-500">
                  {sprint121Documentation.views.length} view(s) | rev {projectRevision}
                </div>
              </div>
              <div
                className="relative h-28 rounded-lg border border-slate-300 bg-white"
                data-testid="sprint121-sheet-preview"
              >
                <div className="absolute inset-[7%] border border-slate-300" />
                {Array.from({ length: sprint121ViewportCount }).map((_, index) => (
                  <div
                    key={`sprint121_vp_${index}`}
                    className="absolute rounded-sm border border-slate-400 bg-slate-50 px-1 py-1 text-[9px] text-slate-600"
                    style={{
                      left: `${8 + (index % 2) * 42}%`,
                      top: `${12 + Math.floor(index / 2) * 34}%`,
                      width: '36%',
                      height: '28%',
                    }}
                    data-testid="sprint121-sheet-viewport"
                  >
                    {index === 0 ? sprint121Sheet?.viewports[0]?.title || t('aurion.plan_view') : t('aurion.vplan_view_referenciada')}
                  </div>
                ))}
                <div className="absolute bottom-[7%] right-[7%] h-[24%] w-[36%] border border-slate-500 bg-white px-1 py-1 text-[8px] text-slate-700">
                  {sprint121Sheet?.titleBlock.sheetNumber || 'A-001'} | {sprint121Sheet?.titleBlock.scale || '1:50'}
                </div>
              </div>
            </div>
            <div className="mt-3 flex flex-wrap gap-2">
              <button
                type="button"
                className="rounded-md border border-slate-200 bg-white px-2 py-1 text-[11px] font-medium text-slate-700"
                data-testid="sprint121-new-sheet"
                onClick={() => {
                  setSprint121SheetCount((current) => current + 1)
                  setSprint121ViewportCount(1)
                  onStatus(t('aurion.vplan_nova_prancha_count_criada_sem_copiar_geometria', undefined, { count: sprint121SheetCount + 1 }))
                }}
              >
                Nova prancha
              </button>
              <button
                type="button"
                className="rounded-md bg-slate-900 px-2 py-1 text-[11px] font-medium text-white"
                data-testid="sprint121-add-view"
                onClick={() => {
                  setSprint121ViewportCount((current) => current + 1)
                  onStatus(t('aurion.vplan_view_adicionada_a_prancha_por_referencia'))
                }}
              >
                Adicionar view a prancha
              </button>
            </div>
          </div>
        ) : null}

        {showPassiveCanvasPrompt ? (
          <div className="pointer-events-none absolute bottom-4 left-1/2 z-10 w-[min(520px,calc(100%-2rem))] -translate-x-1/2">
            <div className="rounded-2xl border border-slate-200/90 bg-white/88 px-4 py-3 text-center shadow-[0_18px_42px_rgba(15,23,42,0.12)] backdrop-blur">
              <div className="text-[10px] font-semibold uppercase tracking-[0.18em] text-slate-500">{t('aurion.vplan_canvas_pronto')}</div>
              <div className="mt-1 text-sm font-semibold text-slate-900">{t('aurion.vplan_clique_no_canvas_para_desenhar_a_primeira_parede')}</div>
              <div className="mt-1 text-xs text-slate-600">{t('aurion.vplan_ferramenta_parede_ativa_por_padrao')}</div>
            </div>
          </div>
        ) : null}

        {activeCatalogWallSelection && !clarityLockInitial ? (
          <div className="pointer-events-none absolute left-4 bottom-28 z-10 w-[min(320px,calc(100%-2rem))] rounded-lg border border-sky-200 bg-white/96 p-4 shadow-[0_22px_48px_rgba(15,23,42,0.16)]">
            <div className="text-[11px] font-semibold uppercase tracking-[0.18em] text-sky-700">{t('aurion.vplan_preview_do_catalogo')}</div>
            <div className="mt-1 text-sm font-semibold text-slate-900">
              {activeCatalogWallSelection.itemLabel}
            </div>
            <div className="mt-1 text-xs text-slate-600">
              {activeCatalogWallSelection.familyLabel} | {activeCatalogWallSelection.typeLabel}
            </div>
            {activeCatalogPreviewSrc ? (
              <img
                src={activeCatalogPreviewSrc}
                alt={activeCatalogWallSelection.itemLabel}
                className="mt-3 h-56 w-full rounded-2xl border border-slate-200 object-cover"
                loading="lazy"
                onError={(event) => {
                  event.currentTarget.src = generateCatalogPlaceholderDataUri({
                    name: activeCatalogWallSelection.itemLabel,
                    category: activeCatalogWallSelection.categoryLabel,
                    discipline: 'vesta',
                    family_type: activeCatalogWallSelection.typeLabel,
                  })
                }}
              />
            ) : (
              <div className="mt-3 rounded-2xl border border-dashed border-slate-200 bg-slate-50 px-3 py-5 text-xs text-slate-500">
                Preview leve ativo no canvas. O desenho continua responsivo mesmo sem imagem dedicada.
              </div>
            )}
            <div className="mt-3 flex flex-wrap gap-2 text-[11px]">
              <span className="rounded-full border border-sky-200 bg-sky-50 px-2 py-1 text-sky-700">
                pronto para desenhar
              </span>
              {activeCatalogWallSelection.lodLabel ? (
                <span className="rounded-full border border-slate-200 bg-white px-2 py-1 text-slate-600">
                  LOD {activeCatalogWallSelection.lodLabel}
                </span>
              ) : null}
            </div>
          </div>
        ) : null}

        {!clarityLockInitial && (selectedInlineElement || solverState.stability === 'unstable' || solverState.conflicts.length) ? (
          <div className="pointer-events-auto absolute right-4 top-16 w-[272px] rounded-2xl border border-slate-200 bg-white/95 p-4 shadow-sm">
            <div className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-500">{t('aurion.vplan_modeling_feedback')}</div>
            <div className="mt-1 text-sm font-semibold text-slate-900">
              {selectedInlineElement
                ? t('aurion.vplan_kind_id', undefined, { kind: selectedInlineElement.kind === 'wall' ? t('aurion.wall') : selectedInlineElement.kind === 'door' ? t('aurion.door') : selectedInlineElement.kind === 'roof' ? t('aurion.editor_roof') : t('aurion.window'), id: selectedInlineElement.id })
                : t('aurion.vplan_solver_em_atencao')}
            </div>
            <div className="mt-2 flex flex-wrap gap-2 text-[11px]">
              <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2 py-1 text-emerald-700">
                {solverState.stability === 'stable' ? t('aurion.vplan_estavel') : t('aurion.ws_review')}
              </span>
              <span className="rounded-full border border-slate-200 bg-slate-50 px-2 py-1 text-slate-600">
                {t('aurion.snap_lower')} {snapPreview?.label || t('aurion.grid_lower')}
              </span>
              <span className="rounded-full border border-slate-200 bg-slate-50 px-2 py-1 text-slate-600">
                view {activeView?.view_type || 'floor_plan'}
              </span>
              <span className="rounded-full border border-slate-200 bg-slate-50 px-2 py-1 text-slate-600">
                escala {activeScaleLabel}
              </span>
            </div>
            {selectedWall ? (
              <div className="mt-3 flex items-center gap-2">
                <Ruler className="h-4 w-4 text-slate-500" />
                <input
                  type="text"
                  inputMode="decimal"
                  data-testid="vesta-selected-wall-length"
                  value={lengthDraft}
                  onChange={(event) => setLengthDraft(event.target.value)}
                  onKeyDown={(event) => {
                    if (event.key === 'Enter') {
                      event.preventDefault()
                      void applyFixedLength()
                    }
                  }}
                  className="w-full rounded-xl border border-slate-200 px-3 py-2 text-sm text-slate-900 outline-none"
                  placeholder={t('aurion.vplan_comprimento_m')}
                />
                <button
                  type="button"
                  data-testid="vesta-apply-wall-length"
                  className="rounded-xl border border-slate-900 bg-slate-900 px-3 py-2 text-xs font-medium text-white"
                  onClick={() => void applyFixedLength()}
                  disabled={busy}
                >
                  Aplicar
                </button>
              </div>
            ) : null}
            {selectedInlineElement ? (
              <div className="mt-3 rounded-xl border border-slate-200 bg-slate-50 p-3">
                <div className="text-[11px] font-semibold uppercase tracking-[0.14em] text-slate-500">{t('aurion.vplan_propriedades_inline')}</div>
                <div className="mt-2 grid grid-cols-2 gap-2">
                  <label className="text-[10px] font-medium uppercase tracking-[0.12em] text-slate-500">
                    largura
                    <input
                      type="text"
                      inputMode="decimal"
                      data-testid="vesta-inline-width"
                      value={inlineDraft.width}
                      onChange={(event) => setInlineDraft((current) => ({ ...current, width: event.target.value }))}
                      onKeyDown={(event) => {
                        if (event.key === 'Enter') {
                          event.preventDefault()
                          void applyInlineProperties()
                        }
                      }}
                      className="mt-1 w-full rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-xs text-slate-900 outline-none"
                    />
                  </label>
                  <label className="text-[10px] font-medium uppercase tracking-[0.12em] text-slate-500">
                    altura
                    <input
                      type="text"
                      inputMode="decimal"
                      data-testid="vesta-inline-height"
                      value={inlineDraft.height}
                      onChange={(event) => setInlineDraft((current) => ({ ...current, height: event.target.value }))}
                      onKeyDown={(event) => {
                        if (event.key === 'Enter') {
                          event.preventDefault()
                          void applyInlineProperties()
                        }
                      }}
                      className="mt-1 w-full rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-xs text-slate-900 outline-none"
                    />
                  </label>
                  <label className="text-[10px] font-medium uppercase tracking-[0.12em] text-slate-500">
                    offset
                    <input
                      type="text"
                      inputMode="decimal"
                      data-testid="vesta-inline-offset"
                      value={inlineDraft.offset}
                      onChange={(event) => setInlineDraft((current) => ({ ...current, offset: event.target.value }))}
                      onKeyDown={(event) => {
                        if (event.key === 'Enter') {
                          event.preventDefault()
                          void applyInlineProperties()
                        }
                      }}
                      className="mt-1 w-full rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-xs text-slate-900 outline-none"
                    />
                  </label>
                  <label className="text-[10px] font-medium uppercase tracking-[0.12em] text-slate-500">
                    {t('aurion.vplan_nivel')}
                    <select
                      data-testid="vesta-inline-level"
                      value={inlineDraft.level}
                      onChange={(event) => setInlineDraft((current) => ({ ...current, level: event.target.value }))}
                      className="mt-1 w-full rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-xs text-slate-900 outline-none"
                    >
                      {normalizedLevels.map((level) => (
                        <option key={level.id} value={level.id}>
                          {level.id === 'level_0' ? t('aurion.vplan_terreo') : level.id === 'level_1' ? t('aurion.vplan_superior') : level.id}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label className="text-[10px] font-medium uppercase tracking-[0.12em] text-slate-500">
                    {t('aurion.material')}
                    <input
                      type="text"
                      data-testid="vesta-inline-material"
                      value={inlineDraft.material}
                      onChange={(event) => setInlineDraft((current) => ({ ...current, material: event.target.value }))}
                      onKeyDown={(event) => {
                        if (event.key === 'Enter') {
                          event.preventDefault()
                          void applyInlineProperties()
                        }
                      }}
                      className="mt-1 w-full rounded-lg border border-slate-200 bg-white px-2 py-1.5 text-xs text-slate-900 outline-none"
                    />
                  </label>
                </div>
                <button
                  type="button"
                  data-testid="vesta-inline-apply"
                  className="mt-2 w-full rounded-xl border border-slate-900 bg-slate-900 px-3 py-2 text-xs font-medium text-white"
                  onClick={() => void applyInlineProperties()}
                  disabled={busy}
                >
                  Atualizar modelo
                </button>
              </div>
            ) : null}
            {selectedWall ? (
              <div className="mt-3 grid grid-cols-3 gap-2">
                <MiniButton icon={<Scissors className="h-3.5 w-3.5" />} label={t('aurion.vplan_trim')} onClick={() => void updateSelectedWallEnd('trim')} />
                <MiniButton icon={<Move className="h-3.5 w-3.5" />} label={t('aurion.vplan_extend')} onClick={() => void updateSelectedWallEnd('extend')} />
                <MiniButton icon={<Square className="h-3.5 w-3.5" />} label={t('aurion.vplan_split')} onClick={() => void splitSelectedWall()} />
                <MiniButton icon={<Copy className="h-3.5 w-3.5" />} label={t('aurion.vplan_copy')} onClick={() => void copySelectedWall()} />
                <MiniButton icon={<RotateCw className="h-3.5 w-3.5" />} label={t('aurion.lares_tool_rotate')} onClick={() => void rotateSelectedWall()} />
                <MiniButton icon={<Crosshair className="h-3.5 w-3.5" />} label={t('aurion.vdm_align')} onClick={() => void applyWallConstraint('aligned')} onHoverChange={(hovered) => previewConstraint(hovered ? 'aligned' : null)} />
              </div>
            ) : null}
            {selectedWall ? (
              <div className="mt-3 grid grid-cols-2 gap-2">
                <MiniButton icon={<Lock className="h-3.5 w-3.5" />} label={t('aurion.vplan_horizontal')} onClick={() => void applyWallConstraint('horizontal')} onHoverChange={(hovered) => previewConstraint(hovered ? 'horizontal' : null)} />
                <MiniButton icon={<Lock className="h-3.5 w-3.5" />} label={t('aurion.vplan_vertical')} onClick={() => void applyWallConstraint('vertical')} onHoverChange={(hovered) => previewConstraint(hovered ? 'vertical' : null)} />
                <MiniButton icon={<Lock className="h-3.5 w-3.5" />} label={t('aurion.vplan_paralela')} onClick={() => void applyWallConstraint('parallel')} onHoverChange={(hovered) => previewConstraint(hovered ? 'parallel' : null)} />
                <MiniButton icon={<Lock className="h-3.5 w-3.5" />} label={t('aurion.vdm_perpendicular')} onClick={() => void applyWallConstraint('perpendicular')} onHoverChange={(hovered) => previewConstraint(hovered ? 'perpendicular' : null)} />
                <MiniButton icon={<Lock className="h-3.5 w-3.5" />} label={t('aurion.cmd_mod_offset')} onClick={() => void applyWallConstraint('offset')} onHoverChange={(hovered) => previewConstraint(hovered ? 'offset' : null)} />
                <MiniButton icon={<Lock className="h-3.5 w-3.5" />} label={t('aurion.vplan_lock')} onClick={() => void applyWallConstraint('lock')} onHoverChange={(hovered) => previewConstraint(hovered ? 'lock' : null)} />
              </div>
            ) : null}
            <div className="mt-3 rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs text-slate-600">
              {constraintPreview
                ? t('aurion.vplan_preview_ativo_label', undefined, { label: constraintPreview.label })
                : temporaryDimension && showDimensionGeometry
                  ? t('aurion.vplan_preview_value_m_com_snap_snap_em_scale', undefined, { value: temporaryDimension.value.toFixed(2), snap: snapPreview?.label || t('aurion.grid_lower'), scale: activeScaleLabel })
                  : t('aurion.vplan_passe_o_cursor_no_canvas_para_ver_hover_snap_e_preview_de_modela', undefined, { step: planGridStep, scale: activeScaleLabel })}
            </div>
            {solverState.conflicts.length ? (
              <div className="mt-3 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
                {solverState.conflicts[0]?.message}
              </div>
            ) : null}
          </div>
        ) : null}

        {showWorkspaceHud ? (
          <div className="pointer-events-none absolute bottom-4 left-4 rounded-2xl border border-slate-200 bg-white/88 px-4 py-3 shadow-sm">
            <div className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-500">{t('aurion.vplan_workspace_hud')}</div>
            <div className="mt-1 text-sm font-semibold text-slate-900">
              {visibleWalls.length ? t('aurion.saturno_count_wall_s_template', undefined, { count: visibleWalls.length }) : t('aurion.vplan_canvas_pronto_para_modelagem')}
            </div>
            <div className="mt-2 flex flex-wrap gap-2 text-[11px] text-slate-600">
              <span className="rounded-full border border-slate-200 bg-white px-2 py-1">{t('aurion.vplan_origem_0_0')}</span>
              <span className="rounded-full border border-slate-200 bg-white px-2 py-1">{t('aurion.snap_lower')} {snapPreview?.label || t('aurion.grid_lower')}</span>
              {visibleWalls.length ? (
                <>
                  <span className="rounded-full border border-slate-200 bg-white px-2 py-1">{t('aurion.vplan_hover')} {hoveredWallId || t('aurion.console_free')}</span>
                  <span className="rounded-full border border-slate-200 bg-white px-2 py-1">{t('aurion.ws_selection')} {selectedElementIds.length || 0}</span>
                  <span className="rounded-full border border-amber-200 bg-amber-50 px-2 py-1 text-amber-700">{t('aurion.vplan_host')} {activeHostWall?.id || t('aurion.lares_none')}</span>
                  <span className="rounded-full border border-slate-200 bg-white px-2 py-1">{t('aurion.scale_lower')} {activeScaleLabel}</span>
                </>
              ) : null}
            </div>
          </div>
        ) : null}
      </div>
    </div>
  )
}

function ToolButton(props: {
  label: string
  active: boolean
  onClick: () => void
  icon: React.ReactNode
  testId?: string
}) {
  return (
    <button
      type="button"
      data-testid={props.testId}
      data-active={props.active ? 'true' : 'false'}
      aria-pressed={props.active}
      aria-label={props.label}
      title={props.label}
      className={`inline-flex h-7 w-8 items-center justify-center rounded-full border text-[11px] font-medium ${
        props.active
          ? 'border-slate-900 bg-slate-900 text-white'
          : 'border-slate-200/90 bg-white/88 text-slate-700'
      }`}
      onClick={props.onClick}
    >
      {props.icon}
      <span className="sr-only">{props.label}</span>
    </button>
  )
}

function MiniButton(props: {
  icon: React.ReactNode
  label: string
  onClick: () => void
  onHoverChange?: (hovered: boolean) => void
  active?: boolean
  compact?: boolean
  disabled?: boolean
  testId?: string
}) {
  return (
    <button
      type="button"
      title={props.label}
      aria-label={props.label}
      aria-pressed={props.active}
      data-testid={props.testId}
      disabled={props.disabled}
      className={
        props.compact
          ? `inline-flex h-8 w-8 items-center justify-center rounded-full border ${
              props.active
                ? 'border-slate-900 bg-slate-900 text-white'
                : 'border-slate-200/90 bg-white/88 text-slate-700'
            } ${props.disabled ? 'cursor-not-allowed opacity-40' : ''}`
          : `inline-flex items-center justify-center gap-2 rounded-full border ${
              props.active
                ? 'border-slate-900 bg-slate-900 text-white'
                : 'border-slate-200/90 bg-white/88 text-slate-700'
            } px-2.5 py-1.5 text-xs font-medium ${props.disabled ? 'cursor-not-allowed opacity-40' : ''}`
      }
      onClick={() => {
        if (!props.disabled) props.onClick()
      }}
      onMouseEnter={() => {
        if (!props.disabled) props.onHoverChange?.(true)
      }}
      onMouseLeave={() => {
        if (!props.disabled) props.onHoverChange?.(false)
      }}
    >
      {props.icon}
      {props.compact ? null : props.label}
    </button>
  )
}
