import { ABNT_PLAN_CUT_HEIGHT_M, classifyAbntPlanHeight } from './abntPlanRenderer'
import {
  generateFloorFromWalls,
  normalizeVestaParametricSnapshot,
  type VestaParametricSnapshot,
} from './vestaParametricCore'
import {
  createDefaultSheet,
  createProfessionalViews,
  renderSheet2D,
  validateSheetConsistency,
  type AurionDocumentationView,
  type AurionRenderedSheet,
  type AurionSheet,
  type AurionSheetConsistencyResult,
} from './viewSheetSystem'

export {
  AURION_DEFAULT_TITLE_BLOCK,
  AURION_DEFAULT_VISIBILITY,
  AURION_PAPER_SIZES,
  addViewToSheet,
  createDefaultSheet,
  createProfessionalViews,
  paperDefinition,
  renderSheet2D,
  validateSheetConsistency,
  type AurionCropRegion,
  type AurionDetailLevel,
  type AurionDocumentationView,
  type AurionPaperDefinition,
  type AurionPaperSize,
  type AurionRenderedSheet,
  type AurionSheet,
  type AurionSheetConsistencyResult,
  type AurionSheetOrientation,
  type AurionSheetViewport,
  type AurionTitleBlock,
  type AurionViewType,
  type AurionVisibilitySettings,
} from './viewSheetSystem'

type VestaItem = Record<string, any>

export type VestaDocumentationViewType = 'floor_plan' | 'section' | 'elevation'
export type VestaElevationDirection = 'north' | 'south' | 'east' | 'west'
export type VestaSectionAxis = 'horizontal' | 'vertical'

export interface VestaViewProperties {
  id: string
  name: string
  view_type: VestaDocumentationViewType
  type: VestaDocumentationViewType
  scale: string
  scale_ratio: number
  level_id: string
}

export interface VestaPoint2D {
  x: number
  y: number
}

export interface VestaPlanWallGraphic {
  id: string
  layer: 'cut' | 'below' | 'above'
  start: VestaPoint2D
  end: VestaPoint2D
  centerline_length_m: number
  thickness_m: number
  polygon: VestaPoint2D[]
}

export interface VestaPlanOpeningGraphic {
  id: string
  type: 'door' | 'window'
  wall_id: string
  width_m: number
  height_m: number
  sill_m: number
  cut_layer: 'cut' | 'below' | 'above'
  start: VestaPoint2D
  end: VestaPoint2D
  center: VestaPoint2D
  door_arc?: {
    hinge: VestaPoint2D
    swing: VestaPoint2D
    radius_m: number
    angle_deg: number
  }
  window_opening?: {
    cut: [VestaPoint2D, VestaPoint2D]
    jambs: Array<[VestaPoint2D, VestaPoint2D]>
  }
}

export interface VestaDocumentationDimension {
  id: string
  kind: 'wall' | 'opening'
  target_id: string
  value_m: number
  label: string
  start: VestaPoint2D
  end: VestaPoint2D
  line_start: VestaPoint2D
  line_end: VestaPoint2D
}

export interface VestaFloorPlanView extends VestaViewProperties {
  view_type: 'floor_plan'
  type: 'floor_plan'
  cut_height_m: number
  walls: VestaPlanWallGraphic[]
  doors: VestaPlanOpeningGraphic[]
  windows: VestaPlanOpeningGraphic[]
  dimensions: VestaDocumentationDimension[]
}

export interface VestaSectionLine {
  id: string
  axis: VestaSectionAxis
  label: string
  start: VestaPoint2D
  end: VestaPoint2D
  cut_elevation_m: number
}

export interface VestaSectionWallGraphic {
  id: string
  base_elevation_m: number
  top_elevation_m: number
  height_m: number
  thickness_m: number
  position_m: number
}

export interface VestaSectionFloorGraphic {
  id: string
  level_id: string
  elevation_m: number
  thickness_m: number
}

export interface VestaSectionOpeningGraphic {
  id: string
  type: 'door' | 'window'
  wall_id: string
  sill_m: number
  height_m: number
  width_m: number
  base_elevation_m: number
  top_elevation_m: number
  position_m: number
}

export interface VestaLevelDatum {
  id: string
  name: string
  elevation_m: number
}

export interface VestaSectionView extends VestaViewProperties {
  view_type: 'section'
  type: 'section'
  section_line: VestaSectionLine
  cut_walls: VestaSectionWallGraphic[]
  openings: VestaSectionOpeningGraphic[]
  floors: VestaSectionFloorGraphic[]
  levels: VestaLevelDatum[]
}

export interface VestaElevationWallGraphic {
  id: string
  base_elevation_m: number
  top_elevation_m: number
  height_m: number
  projected_start_m: number
  projected_end_m: number
}

export interface VestaElevationOpeningGraphic {
  id: string
  type: 'door' | 'window'
  wall_id: string
  sill_m: number
  height_m: number
  width_m: number
  projected_center_m: number
  base_elevation_m: number
  top_elevation_m: number
}

export interface VestaElevationView extends VestaViewProperties {
  view_type: 'elevation'
  type: 'elevation'
  direction: VestaElevationDirection
  walls: VestaElevationWallGraphic[]
  openings: VestaElevationOpeningGraphic[]
  height_range_m: {
    min: number
    max: number
  }
}

export interface VestaDocumentationQuantities {
  built_area_m2: number
  perimeter_m: number
  door_count: number
  window_count: number
}

export interface VestaDocumentationConsistency {
  valid: boolean
  has_floor_plan: boolean
  has_section: boolean
  has_elevations: boolean
  view_properties_complete: boolean
  quantities_consistent: boolean
  model_view_consistent: boolean
  openings_consistent: boolean
  cut_engine_consistent: boolean
  issues: string[]
}

export interface VestaDocumentationValidationResult {
  valid: boolean
  errors: string[]
  warnings: string[]
}

export interface VestaDocumentationPackage {
  metadata: {
    generated_by: 'vesta_documentation_engine'
    cut_height_m: number
    default_scale: string
    source_model_revision: number
  }
  floor_plans: VestaFloorPlanView[]
  sections: VestaSectionView[]
  elevations: VestaElevationView[]
  quantities: VestaDocumentationQuantities
  views: AurionDocumentationView[]
  sheets: AurionSheet[]
  sheetConsistency: AurionSheetConsistencyResult
  sheetRenderPreview: AurionRenderedSheet
  consistency: VestaDocumentationConsistency
}

export interface GenerateVestaDocumentationOptions {
  levelId?: string
  planScale?: string
  sectionScale?: string
  elevationScale?: string
  cutHeightM?: number
  sourceModelRevision?: number
}

type VestaDocumentationCorePackage = Pick<
  VestaDocumentationPackage,
  'metadata' | 'floor_plans' | 'sections' | 'elevations' | 'quantities'
>

const EPSILON = 0.001

function safeNumber(value: unknown, fallback = 0): number {
  const numeric = Number(value)
  return Number.isFinite(numeric) ? numeric : fallback
}

function round(value: number, digits = 4): number {
  const factor = 10 ** digits
  return Math.round(value * factor) / factor
}

function scaleRatio(scale: string): number {
  const match = String(scale || '').match(/1\s*:\s*(\d+)/)
  return match ? Math.max(1, Number(match[1])) : 100
}

function levelIdFor(snapshot: VestaParametricSnapshot, requested?: string): string {
  const explicit = String(requested || '').trim()
  if (explicit) return explicit
  const levels = snapshot.levels ?? []
  const levelZero = levels.find((level) => String(level.id ?? level.level_id ?? '') === 'level_0')
  if (levelZero) return 'level_0'
  const habitable = levels.find((level) => safeNumber(level.elevation_m, 0) >= 0)
  return String(habitable?.id ?? habitable?.level_id ?? levels[0]?.id ?? levels[0]?.level_id ?? 'level_0')
}

function point(x: unknown, y: unknown): VestaPoint2D {
  return { x: round(safeNumber(x)), y: round(safeNumber(y)) }
}

function wallLength(wall: VestaItem): number {
  return Math.hypot(safeNumber(wall.x2) - safeNumber(wall.x1), safeNumber(wall.y2) - safeNumber(wall.y1))
}

function wallDirection(wall: VestaItem): { ux: number; uy: number; nx: number; ny: number; length: number } {
  const dx = safeNumber(wall.x2) - safeNumber(wall.x1)
  const dy = safeNumber(wall.y2) - safeNumber(wall.y1)
  const length = Math.hypot(dx, dy) || 1
  const ux = dx / length
  const uy = dy / length
  return { ux, uy, nx: -uy, ny: ux, length }
}

function wallPointAtOffset(wall: VestaItem, offsetM: number): VestaPoint2D {
  const direction = wallDirection(wall)
  const clamped = Math.max(0, Math.min(offsetM, direction.length))
  return point(safeNumber(wall.x1) + direction.ux * clamped, safeNumber(wall.y1) + direction.uy * clamped)
}

function wallThicknessPolygon(wall: VestaItem): VestaPoint2D[] {
  const direction = wallDirection(wall)
  const half = Math.max(0.01, safeNumber(wall.thickness_m ?? wall.thickness, 0.15)) * 0.5
  const x1 = safeNumber(wall.x1)
  const y1 = safeNumber(wall.y1)
  const x2 = safeNumber(wall.x2)
  const y2 = safeNumber(wall.y2)
  return [
    point(x1 + direction.nx * half, y1 + direction.ny * half),
    point(x2 + direction.nx * half, y2 + direction.ny * half),
    point(x2 - direction.nx * half, y2 - direction.ny * half),
    point(x1 - direction.nx * half, y1 - direction.ny * half),
  ]
}

function modelBounds(walls: VestaItem[]): { minX: number; maxX: number; minY: number; maxY: number } {
  const xs = walls.flatMap((wall) => [safeNumber(wall.x1), safeNumber(wall.x2)])
  const ys = walls.flatMap((wall) => [safeNumber(wall.y1), safeNumber(wall.y2)])
  return {
    minX: xs.length ? Math.min(...xs) : 0,
    maxX: xs.length ? Math.max(...xs) : 0,
    minY: ys.length ? Math.min(...ys) : 0,
    maxY: ys.length ? Math.max(...ys) : 0,
  }
}

function polygonArea(points: Array<VestaPoint2D | [number, number]>): number {
  if (points.length < 3) return 0
  return Math.abs(
    points.reduce((total, current, index) => {
      const next = points[(index + 1) % points.length]
      const cx = Array.isArray(current) ? safeNumber(current[0]) : current.x
      const cy = Array.isArray(current) ? safeNumber(current[1]) : current.y
      const nx = Array.isArray(next) ? safeNumber(next[0]) : next.x
      const ny = Array.isArray(next) ? safeNumber(next[1]) : next.y
      return total + cx * ny - nx * cy
    }, 0) * 0.5
  )
}

function polygonPerimeter(points: Array<VestaPoint2D | [number, number]>): number {
  if (points.length < 2) return 0
  return points.reduce((total, current, index) => {
    const next = points[(index + 1) % points.length]
    const cx = Array.isArray(current) ? safeNumber(current[0]) : current.x
    const cy = Array.isArray(current) ? safeNumber(current[1]) : current.y
    const nx = Array.isArray(next) ? safeNumber(next[0]) : next.x
    const ny = Array.isArray(next) ? safeNumber(next[1]) : next.y
    return total + Math.hypot(nx - cx, ny - cy)
  }, 0)
}

function contourFromWalls(walls: VestaItem[]): Array<[number, number]> {
  const generated = generateFloorFromWalls(walls, { id: 'DOC_AREA_FOOTPRINT' })
  if (Array.isArray(generated?.polygon) && generated.polygon.length >= 3) return generated.polygon
  const bounds = modelBounds(walls)
  if (!walls.length) return []
  return [
    [bounds.minX, bounds.minY],
    [bounds.maxX, bounds.minY],
    [bounds.maxX, bounds.maxY],
    [bounds.minX, bounds.maxY],
  ]
}

function floorArea(snapshot: VestaParametricSnapshot, walls: VestaItem[]): number {
  const roomArea = (snapshot.rooms ?? []).reduce((total, room) => {
    if (room.area_m2 !== undefined) return total + Math.max(0, safeNumber(room.area_m2))
    if (Array.isArray(room.polygon)) return total + polygonArea(room.polygon)
    return total
  }, 0)
  if (roomArea > 0) return roomArea
  const explicit = [...(snapshot.floors ?? []), ...(snapshot.slabs ?? [])].find((item) => Array.isArray(item.polygon))
  if (explicit?.area_m2 !== undefined) return safeNumber(explicit.area_m2)
  if (explicit?.polygon) return polygonArea(explicit.polygon)
  return polygonArea(contourFromWalls(walls))
}

function wallPerimeter(walls: VestaItem[]): number {
  return walls.reduce((total, wall) => total + wallLength(wall), 0)
}

function openingKind(item: VestaItem, fallback: 'door' | 'window'): 'door' | 'window' {
  const raw = String(item.type ?? item.kind ?? item.ifc_class ?? item.id ?? '').toLowerCase()
  if (raw.includes('window') || raw.includes('janela') || raw.startsWith('win')) return 'window'
  if (raw.includes('door') || raw.includes('porta')) return 'door'
  return fallback
}

function makeOpeningGraphic(opening: VestaItem, kind: 'door' | 'window', wall: VestaItem): VestaPlanOpeningGraphic {
  const direction = wallDirection(wall)
  const width = Math.max(0.1, safeNumber(opening.width_m ?? opening.width, kind === 'door' ? 0.9 : 1.2))
  const height = Math.max(0.1, safeNumber(opening.height_m ?? opening.height, kind === 'door' ? 2.1 : 1))
  const sill = safeNumber(opening.sill_m, kind === 'door' ? 0 : 1.1)
  const offset = Math.max(width * 0.5, safeNumber(opening.offset_m ?? opening.offset, width))
  const center = wallPointAtOffset(wall, offset)
  const start = point(center.x - direction.ux * width * 0.5, center.y - direction.uy * width * 0.5)
  const end = point(center.x + direction.ux * width * 0.5, center.y + direction.uy * width * 0.5)
  const classification = classifyAbntPlanHeight({
    baseElevationM: safeNumber(wall.base_elevation_m, 0) + sill,
    heightM: height,
    cutHeightM: ABNT_PLAN_CUT_HEIGHT_M,
  })
  const base: VestaPlanOpeningGraphic = {
    id: String(opening.id || ''),
    type: kind,
    wall_id: String(wall.id || ''),
    width_m: round(width),
    height_m: round(height),
    sill_m: round(sill),
    cut_layer: classification.layer,
    start,
    end,
    center,
  }

  if (kind === 'door') {
    const hinge = start
    const swingSide = String(opening.swing_side ?? opening.side ?? 'left').toLowerCase()
    const side = swingSide === 'right' ? -1 : 1
    base.door_arc = {
      hinge,
      swing: point(hinge.x + direction.nx * width * side, hinge.y + direction.ny * width * side),
      radius_m: round(width),
      angle_deg: 90,
    }
    return base
  }

  base.window_opening = {
    cut: [start, end],
    jambs: [
      [point(start.x - direction.nx * 0.08, start.y - direction.ny * 0.08), point(start.x + direction.nx * 0.08, start.y + direction.ny * 0.08)],
      [point(end.x - direction.nx * 0.08, end.y - direction.ny * 0.08), point(end.x + direction.nx * 0.08, end.y + direction.ny * 0.08)],
    ],
  }
  return base
}

function buildWallDimensions(walls: VestaItem[]): VestaDocumentationDimension[] {
  return walls.map((wall) => {
    const direction = wallDirection(wall)
    const start = point(wall.x1, wall.y1)
    const end = point(wall.x2, wall.y2)
    const offset = 0.35 + Math.max(0.05, safeNumber(wall.thickness_m, 0.15))
    return {
      id: `DIM_WALL_${wall.id}`,
      kind: 'wall',
      target_id: String(wall.id || ''),
      value_m: round(wallLength(wall)),
      label: `${round(wallLength(wall), 2).toFixed(2)} m`,
      start,
      end,
      line_start: point(start.x + direction.nx * offset, start.y + direction.ny * offset),
      line_end: point(end.x + direction.nx * offset, end.y + direction.ny * offset),
    }
  })
}

function buildOpeningDimensions(openings: VestaPlanOpeningGraphic[]): VestaDocumentationDimension[] {
  return openings.map((opening) => {
    const dx = opening.end.x - opening.start.x
    const dy = opening.end.y - opening.start.y
    const length = Math.hypot(dx, dy) || 1
    const nx = -dy / length
    const ny = dx / length
    return {
      id: `DIM_OPENING_${opening.id}`,
      kind: 'opening',
      target_id: opening.id,
      value_m: round(opening.width_m),
      label: `${round(opening.width_m, 2).toFixed(2)} m`,
      start: opening.start,
      end: opening.end,
      line_start: point(opening.start.x + nx * 0.18, opening.start.y + ny * 0.18),
      line_end: point(opening.end.x + nx * 0.18, opening.end.y + ny * 0.18),
    }
  })
}

function buildFloorPlan(
  snapshot: VestaParametricSnapshot,
  walls: VestaItem[],
  doors: VestaItem[],
  windows: VestaItem[],
  options: Required<Pick<GenerateVestaDocumentationOptions, 'cutHeightM' | 'planScale'>> & { levelId: string }
): VestaFloorPlanView {
  const wallsById = new Map(walls.map((wall) => [String(wall.id || ''), wall]))
  const wallGraphics = walls.map((wall) => {
    const classification = classifyAbntPlanHeight({
      baseElevationM: wall.base_elevation_m ?? 0,
      heightM: wall.height_m,
      cutHeightM: options.cutHeightM,
    })
    return {
      id: String(wall.id || ''),
      layer: classification.layer,
      start: point(wall.x1, wall.y1),
      end: point(wall.x2, wall.y2),
      centerline_length_m: round(wallLength(wall)),
      thickness_m: round(safeNumber(wall.thickness_m ?? wall.thickness, 0.15)),
      polygon: wallThicknessPolygon(wall),
    }
  })
  const doorGraphics = doors
    .map((door) => {
      const host = wallsById.get(String(door.wall_id ?? door.host_id ?? ''))
      return host ? makeOpeningGraphic(door, 'door', host) : null
    })
    .filter((item): item is VestaPlanOpeningGraphic => Boolean(item))
  const windowGraphics = windows
    .map((windowItem) => {
      const host = wallsById.get(String(windowItem.wall_id ?? windowItem.host_id ?? ''))
      return host ? makeOpeningGraphic(windowItem, 'window', host) : null
    })
    .filter((item): item is VestaPlanOpeningGraphic => Boolean(item))
  const allOpenings = [...doorGraphics, ...windowGraphics]
  return {
    id: `doc_plan_${options.levelId}`,
    name: `Planta baixa ${options.levelId}`,
    view_type: 'floor_plan',
    type: 'floor_plan',
    scale: options.planScale,
    scale_ratio: scaleRatio(options.planScale),
    level_id: options.levelId,
    cut_height_m: options.cutHeightM,
    walls: wallGraphics,
    doors: doorGraphics,
    windows: windowGraphics,
    dimensions: [...buildWallDimensions(walls), ...buildOpeningDimensions(allOpenings)],
  }
}

function lineIntersectsWall(line: VestaSectionLine, wall: VestaItem): boolean {
  const minX = Math.min(safeNumber(wall.x1), safeNumber(wall.x2)) - EPSILON
  const maxX = Math.max(safeNumber(wall.x1), safeNumber(wall.x2)) + EPSILON
  const minY = Math.min(safeNumber(wall.y1), safeNumber(wall.y2)) - EPSILON
  const maxY = Math.max(safeNumber(wall.y1), safeNumber(wall.y2)) + EPSILON
  if (line.axis === 'horizontal') return line.start.y >= minY && line.start.y <= maxY && maxX >= line.start.x && minX <= line.end.x
  return line.start.x >= minX && line.start.x <= maxX && maxY >= line.start.y && minY <= line.end.y
}

function wallPositionOnSection(line: VestaSectionLine, wall: VestaItem): number {
  if (line.axis === 'horizontal') return round((safeNumber(wall.x1) + safeNumber(wall.x2)) * 0.5 - line.start.x)
  return round((safeNumber(wall.y1) + safeNumber(wall.y2)) * 0.5 - line.start.y)
}

function openingPositionOnSection(line: VestaSectionLine, wall: VestaItem, opening: VestaItem): number {
  const center = wallPointAtOffset(wall, safeNumber(opening.offset_m ?? opening.offset))
  if (line.axis === 'horizontal') return round(center.x - line.start.x)
  return round(center.y - line.start.y)
}

function buildSection(
  id: string,
  label: string,
  axis: VestaSectionAxis,
  snapshot: VestaParametricSnapshot,
  walls: VestaItem[],
  openings: VestaItem[],
  options: Required<Pick<GenerateVestaDocumentationOptions, 'sectionScale'>> & { levelId: string }
): VestaSectionView {
  const bounds = modelBounds(walls)
  const line =
    axis === 'horizontal'
      ? {
          id: `line_${id}`,
          axis,
          label,
          start: point(bounds.minX, (bounds.minY + bounds.maxY) * 0.5),
          end: point(bounds.maxX, (bounds.minY + bounds.maxY) * 0.5),
          cut_elevation_m: ABNT_PLAN_CUT_HEIGHT_M,
        }
      : {
          id: `line_${id}`,
          axis,
          label,
          start: point((bounds.minX + bounds.maxX) * 0.5, bounds.minY),
          end: point((bounds.minX + bounds.maxX) * 0.5, bounds.maxY),
          cut_elevation_m: ABNT_PLAN_CUT_HEIGHT_M,
        }
  const cutWalls = walls
    .filter((wall) => lineIntersectsWall(line, wall))
    .map((wall) => ({
      id: String(wall.id || ''),
      base_elevation_m: round(safeNumber(wall.base_elevation_m, 0)),
      top_elevation_m: round(safeNumber(wall.top_elevation_m, safeNumber(wall.height_m, 3))),
      height_m: round(safeNumber(wall.height_m, 3)),
      thickness_m: round(safeNumber(wall.thickness_m, 0.15)),
      position_m: wallPositionOnSection(line, wall),
    }))
  const cutWallIds = new Set(cutWalls.map((wall) => wall.id))
  const wallsById = new Map(walls.map((wall) => [String(wall.id || ''), wall]))
  const sectionOpenings = openings
    .filter((opening) => cutWallIds.has(String(opening.wall_id ?? opening.host_id ?? '')))
    .map((opening) => {
      const wall = wallsById.get(String(opening.wall_id ?? opening.host_id ?? ''))
      const kind = openingKind(opening, 'door')
      const sill = safeNumber(opening.sill_m, kind === 'door' ? 0 : 1.1)
      const height = safeNumber(opening.height_m ?? opening.height, kind === 'door' ? 2.1 : 1)
      const baseElevation = safeNumber(wall?.base_elevation_m, 0) + sill
      return {
        id: String(opening.id || ''),
        type: kind,
        wall_id: String(opening.wall_id ?? opening.host_id ?? ''),
        sill_m: round(sill),
        height_m: round(height),
        width_m: round(safeNumber(opening.width_m ?? opening.width, kind === 'door' ? 0.9 : 1.2)),
        base_elevation_m: round(baseElevation),
        top_elevation_m: round(baseElevation + height),
        position_m: wall ? openingPositionOnSection(line, wall, opening) : 0,
      }
    })
  const explicitFloors = [...(snapshot.floors ?? []), ...(snapshot.slabs ?? [])]
    .filter((item) => String(item.element_kind || item.predefined_type || '').toLowerCase() === 'floor')
  const fallbackFloor = explicitFloors.length ? null : generateFloorFromWalls(walls, { id: 'DOC_SECTION_FLOOR', levelId: options.levelId })
  const floors = [...explicitFloors, ...(fallbackFloor ? [fallbackFloor] : [])]
    .map((item) => ({
      id: String(item.id || ''),
      level_id: String(item.level_id ?? options.levelId),
      elevation_m: round(safeNumber(item.elevation_m ?? item.offset_m, 0)),
      thickness_m: round(safeNumber(item.thickness_m, 0.08)),
    }))

  return {
    id,
    name: `Corte ${label}`,
    view_type: 'section',
    type: 'section',
    scale: options.sectionScale,
    scale_ratio: scaleRatio(options.sectionScale),
    level_id: options.levelId,
    section_line: line,
    cut_walls: cutWalls,
    openings: sectionOpenings,
    floors,
    levels: (snapshot.levels ?? []).map((level) => ({
      id: String(level.id ?? level.level_id ?? ''),
      name: String(level.name ?? level.id ?? level.level_id ?? ''),
      elevation_m: round(safeNumber(level.elevation_m)),
    })),
  }
}

function wallSide(wall: VestaItem, bounds: ReturnType<typeof modelBounds>): VestaElevationDirection | null {
  const x1 = safeNumber(wall.x1)
  const x2 = safeNumber(wall.x2)
  const y1 = safeNumber(wall.y1)
  const y2 = safeNumber(wall.y2)
  const midX = (x1 + x2) * 0.5
  const midY = (y1 + y2) * 0.5
  const horizontal = Math.abs(y2 - y1) <= Math.abs(x2 - x1)
  if (horizontal && Math.abs(midY - bounds.maxY) <= EPSILON) return 'north'
  if (horizontal && Math.abs(midY - bounds.minY) <= EPSILON) return 'south'
  if (!horizontal && Math.abs(midX - bounds.maxX) <= EPSILON) return 'east'
  if (!horizontal && Math.abs(midX - bounds.minX) <= EPSILON) return 'west'
  return null
}

function projectedValue(direction: VestaElevationDirection, item: { x: number; y: number }): number {
  if (direction === 'north' || direction === 'south') return item.x
  return item.y
}

function buildElevation(
  direction: VestaElevationDirection,
  snapshot: VestaParametricSnapshot,
  walls: VestaItem[],
  openings: VestaItem[],
  options: Required<Pick<GenerateVestaDocumentationOptions, 'elevationScale'>> & { levelId: string }
): VestaElevationView {
  const bounds = modelBounds(walls)
  const visibleWalls = walls.filter((wall) => wallSide(wall, bounds) === direction)
  const visibleWallIds = new Set(visibleWalls.map((wall) => String(wall.id || '')))
  const openingGraphics = openings
    .filter((opening) => visibleWallIds.has(String(opening.wall_id ?? opening.host_id ?? '')))
    .map((opening) => {
      const wall = visibleWalls.find((candidate) => String(candidate.id || '') === String(opening.wall_id ?? opening.host_id ?? ''))
      const center = wall ? wallPointAtOffset(wall, safeNumber(opening.offset_m ?? opening.offset)) : point(opening.x, opening.y)
      const sill = safeNumber(opening.sill_m, openingKind(opening, 'door') === 'door' ? 0 : 1.1)
      const baseElevation = safeNumber(wall?.base_elevation_m, 0) + sill
      const height = safeNumber(opening.height_m ?? opening.height, openingKind(opening, 'door') === 'door' ? 2.1 : 1)
      return {
        id: String(opening.id || ''),
        type: openingKind(opening, 'door'),
        wall_id: String(opening.wall_id ?? opening.host_id ?? ''),
        sill_m: round(sill),
        height_m: round(height),
        width_m: round(safeNumber(opening.width_m ?? opening.width, 0.9)),
        projected_center_m: round(projectedValue(direction, center)),
        base_elevation_m: round(baseElevation),
        top_elevation_m: round(baseElevation + height),
      }
    })
  const wallGraphics = visibleWalls.map((wall) => ({
    id: String(wall.id || ''),
    base_elevation_m: round(safeNumber(wall.base_elevation_m, 0)),
    top_elevation_m: round(safeNumber(wall.top_elevation_m, safeNumber(wall.height_m, 3))),
    height_m: round(safeNumber(wall.height_m, 3)),
    projected_start_m: round(projectedValue(direction, point(wall.x1, wall.y1))),
    projected_end_m: round(projectedValue(direction, point(wall.x2, wall.y2))),
  }))
  const elevations = [
    ...wallGraphics.flatMap((wall) => [wall.base_elevation_m, wall.top_elevation_m]),
    ...openingGraphics.flatMap((opening) => [opening.base_elevation_m, opening.top_elevation_m]),
  ]

  return {
    id: `doc_elevation_${direction}`,
    name:
      direction === 'north'
        ? 'Fachada Norte'
        : direction === 'south'
          ? 'Fachada Sul'
          : direction === 'east'
            ? 'Fachada Leste'
            : 'Fachada Oeste',
    view_type: 'elevation',
    type: 'elevation',
    scale: options.elevationScale,
    scale_ratio: scaleRatio(options.elevationScale),
    level_id: options.levelId,
    direction,
    walls: wallGraphics,
    openings: openingGraphics,
    height_range_m: {
      min: round(elevations.length ? Math.min(...elevations) : 0),
      max: round(elevations.length ? Math.max(...elevations) : 0),
    },
  }
}

function viewPropertiesComplete(packageResult: VestaDocumentationCorePackage): boolean {
  const views = [
    ...packageResult.floor_plans,
    ...packageResult.sections,
    ...packageResult.elevations,
  ]
  return views.every((view) =>
    Boolean(view.id && view.scale && Number(view.scale_ratio) > 0 && view.level_id && view.type && view.view_type)
  )
}

function valuesMatch(left: unknown, right: unknown, tolerance = 0.001): boolean {
  return Math.abs(safeNumber(left, Number.NaN) - safeNumber(right, Number.NaN)) <= tolerance
}

function openingHostId(item: VestaItem): string {
  return String(item.wall_id ?? item.host_id ?? item.properties?.wall_id ?? item.properties?.host_id ?? '').trim()
}

function modelOpenings(snapshot: VestaParametricSnapshot): VestaItem[] {
  return [...(snapshot.doors ?? []), ...(snapshot.windows ?? [])]
}

export function validateVestaDocumentConsistency(
  snapshot: VestaParametricSnapshot,
  documentation: VestaDocumentationCorePackage | VestaDocumentationPackage
): VestaDocumentationValidationResult {
  const normalized = normalizeVestaParametricSnapshot(snapshot)
  const levelId = documentation.floor_plans[0]?.level_id ?? levelIdFor(normalized)
  const walls = (normalized.walls ?? []).filter((wall) => String(wall.level_id ?? 'level_0') === levelId)
  const openings = modelOpenings(normalized).filter((opening) => String(opening.level_id ?? levelId) === levelId)
  const plan = documentation.floor_plans[0]
  const planWalls = new Map((plan?.walls ?? []).map((wall) => [wall.id, wall]))
  const planOpenings = new Map(
    [...(plan?.doors ?? []), ...(plan?.windows ?? [])].map((opening) => [opening.id, opening])
  )
  const sectionWallIds = new Set(documentation.sections.flatMap((section) => section.cut_walls.map((wall) => wall.id)))
  const sectionOpeningIds = new Set(documentation.sections.flatMap((section) => section.openings.map((opening) => opening.id)))
  const elevationWallIds = new Set(documentation.elevations.flatMap((elevation) => elevation.walls.map((wall) => wall.id)))
  const elevationOpeningIds = new Set(documentation.elevations.flatMap((elevation) => elevation.openings.map((opening) => opening.id)))
  const errors: string[] = []
  const warnings: string[] = []

  if (safeNumber(documentation.metadata.cut_height_m, 0) !== ABNT_PLAN_CUT_HEIGHT_M) {
    errors.push(`CUT_HEIGHT expected ${ABNT_PLAN_CUT_HEIGHT_M} but got ${documentation.metadata.cut_height_m}`)
  }

  walls.forEach((wall) => {
    const wallId = String(wall.id || '')
    const planWall = planWalls.get(wallId)
    if (!planWall) {
      errors.push(`wall ${wallId} missing in floor plan`)
      return
    }
    if (!valuesMatch(planWall.centerline_length_m, wallLength(wall))) {
      errors.push(`wall ${wallId} length diverges between model and plan`)
    }
    if (!valuesMatch(planWall.thickness_m, safeNumber(wall.thickness_m, 0.15))) {
      errors.push(`wall ${wallId} thickness diverges between model and plan`)
    }
    const expectedLayer = classifyAbntPlanHeight({
      baseElevationM: wall.base_elevation_m ?? 0,
      heightM: wall.height_m,
      cutHeightM: ABNT_PLAN_CUT_HEIGHT_M,
    }).layer
    if (planWall.layer !== expectedLayer) {
      errors.push(`wall ${wallId} cut layer diverges: ${planWall.layer} != ${expectedLayer}`)
    }
    if (!sectionWallIds.has(wallId) && !elevationWallIds.has(wallId)) {
      warnings.push(`wall ${wallId} is visible only in plan`)
    }
  })

  openings.forEach((opening) => {
    const openingId = String(opening.id || '')
    const hostId = openingHostId(opening)
    const planOpening = planOpenings.get(openingId)
    if (!hostId || !walls.some((wall) => String(wall.id || '') === hostId)) {
      errors.push(`opening ${openingId} has missing host wall ${hostId || '<empty>'}`)
    }
    if (!planOpening) {
      errors.push(`opening ${openingId} missing in floor plan`)
    } else {
      const kind = openingKind(opening, 'door')
      const host = walls.find((wall) => String(wall.id || '') === hostId)
      const expectedLayer = classifyAbntPlanHeight({
        baseElevationM: safeNumber(host?.base_elevation_m, 0) + safeNumber(opening.sill_m, kind === 'door' ? 0 : 1.1),
        heightM: safeNumber(opening.height_m ?? opening.height, kind === 'door' ? 2.1 : 1),
        cutHeightM: ABNT_PLAN_CUT_HEIGHT_M,
      }).layer
      if (planOpening.cut_layer !== expectedLayer) {
        errors.push(`opening ${openingId} cut layer diverges: ${planOpening.cut_layer} != ${expectedLayer}`)
      }
    }
    if (!sectionOpeningIds.has(openingId)) {
      errors.push(`opening ${openingId} missing in section`)
    }
    if (!elevationOpeningIds.has(openingId)) {
      errors.push(`opening ${openingId} missing in elevation`)
    }
  })

  const builtArea = round(floorArea(normalized, walls), 3)
  const perimeter = round(wallPerimeter(walls), 3)
  if (!valuesMatch(documentation.quantities.built_area_m2, builtArea)) {
    errors.push(`built area diverges: ${documentation.quantities.built_area_m2} != ${builtArea}`)
  }
  if (!valuesMatch(documentation.quantities.perimeter_m, perimeter)) {
    errors.push(`perimeter diverges: ${documentation.quantities.perimeter_m} != ${perimeter}`)
  }
  const doors = (normalized.doors ?? []).filter((door) => String(door.level_id ?? levelId) === levelId)
  const windows = (normalized.windows ?? []).filter((windowItem) => String(windowItem.level_id ?? levelId) === levelId)
  if (documentation.quantities.door_count !== doors.length) {
    errors.push(`door count diverges: ${documentation.quantities.door_count} != ${doors.length}`)
  }
  if (documentation.quantities.window_count !== windows.length) {
    errors.push(`window count diverges: ${documentation.quantities.window_count} != ${windows.length}`)
  }

  if (errors.length) {
    console.error('VIEW INCONSISTENCY', errors)
  }
  return { valid: errors.length === 0, errors, warnings }
}

function buildConsistency(
  snapshot: VestaParametricSnapshot,
  packageResult: VestaDocumentationCorePackage
): VestaDocumentationConsistency {
  const issues: string[] = []
  if (!packageResult.floor_plans.length) issues.push('missing floor plan')
  if (!packageResult.sections.length) issues.push('missing section')
  if (packageResult.elevations.length < 4) issues.push('missing cardinal elevations')
  if (!viewPropertiesComplete(packageResult)) issues.push('view properties incomplete')
  const quantitiesConsistent =
    packageResult.quantities.built_area_m2 > 0 &&
    packageResult.quantities.perimeter_m > 0 &&
    packageResult.quantities.door_count >= 0 &&
    packageResult.quantities.window_count >= 0
  if (!quantitiesConsistent) issues.push('quantities are incomplete')
  const validation = validateVestaDocumentConsistency(snapshot, packageResult)
  issues.push(...validation.errors)

  return {
    valid: issues.length === 0,
    has_floor_plan: packageResult.floor_plans.length > 0,
    has_section: packageResult.sections.length > 0,
    has_elevations: packageResult.elevations.length >= 4,
    view_properties_complete: viewPropertiesComplete(packageResult),
    quantities_consistent: quantitiesConsistent,
    model_view_consistent: validation.errors.length === 0,
    openings_consistent: !validation.errors.some((error) => error.includes('opening')),
    cut_engine_consistent: !validation.errors.some((error) => error.includes('CUT_HEIGHT') || error.includes('cut layer')),
    issues,
  }
}

export function generateVestaDocumentationPackage(
  snapshot: VestaParametricSnapshot,
  options: GenerateVestaDocumentationOptions = {}
): VestaDocumentationPackage {
  const normalized = normalizeVestaParametricSnapshot(snapshot)
  const sourceModelRevision = Math.max(0, Math.trunc(safeNumber(options.sourceModelRevision ?? (snapshot as VestaItem).revision, 0)))
  const levelId = levelIdFor(normalized, options.levelId)
  const planScale = options.planScale ?? '1:50'
  const sectionScale = options.sectionScale ?? '1:50'
  const elevationScale = options.elevationScale ?? '1:50'
  const cutHeightM = round(safeNumber(options.cutHeightM, ABNT_PLAN_CUT_HEIGHT_M))
  const walls = (normalized.walls ?? []).filter((wall) => String(wall.level_id ?? 'level_0') === levelId)
  const allOpenings = [...(normalized.doors ?? []), ...(normalized.windows ?? [])]
  const doors = (normalized.doors ?? []).filter((door) => String(door.level_id ?? levelId) === levelId)
  const windows = (normalized.windows ?? []).filter((windowItem) => String(windowItem.level_id ?? levelId) === levelId)
  const floorPlan = buildFloorPlan(normalized, walls, doors, windows, { levelId, cutHeightM, planScale })
  const quantities: VestaDocumentationQuantities = {
    built_area_m2: round(floorArea(normalized, walls), 3),
    perimeter_m: round(wallPerimeter(walls), 3),
    door_count: doors.length,
    window_count: windows.length,
  }
  const packageResult: VestaDocumentationCorePackage = {
    metadata: {
      generated_by: 'vesta_documentation_engine',
      cut_height_m: cutHeightM,
      default_scale: planScale,
      source_model_revision: sourceModelRevision,
    },
    floor_plans: [floorPlan],
    sections: [
      buildSection('doc_section_AA', 'A-A', 'horizontal', normalized, walls, allOpenings, { levelId, sectionScale }),
      buildSection('doc_section_BB', 'B-B', 'vertical', normalized, walls, allOpenings, { levelId, sectionScale }),
    ],
    elevations: (['north', 'south', 'east', 'west'] as VestaElevationDirection[]).map((direction) =>
      buildElevation(direction, normalized, walls, allOpenings, { levelId, elevationScale })
    ),
    quantities,
  }
  const views = createProfessionalViews(
    { ...normalized, revision: sourceModelRevision },
    packageResult,
    { sourceModelRevision, defaultScale: planScale }
  )
  const sheets = [
    createDefaultSheet(views, {
      id: 'sheet_a3_landscape_001',
      name: 'Prancha principal',
      paperSize: 'A3',
      orientation: 'landscape',
      sourceModelRevision,
    }),
  ]
  const sheetConsistency = validateSheetConsistency({ ...normalized, revision: sourceModelRevision }, views, sheets)
  const sheetRenderPreview = renderSheet2D(sheets[0], views, packageResult)

  return {
    ...packageResult,
    views,
    sheets,
    sheetConsistency,
    sheetRenderPreview,
    consistency: buildConsistency(normalized, packageResult),
  }
}

export function generatePlanView(
  snapshot: VestaParametricSnapshot,
  options: GenerateVestaDocumentationOptions = {}
): VestaFloorPlanView {
  return generateVestaDocumentationPackage(snapshot, options).floor_plans[0]
}

export function generateSectionViews(
  snapshot: VestaParametricSnapshot,
  options: GenerateVestaDocumentationOptions = {}
): VestaSectionView[] {
  return generateVestaDocumentationPackage(snapshot, options).sections
}

export function generateElevationViews(
  snapshot: VestaParametricSnapshot,
  options: GenerateVestaDocumentationOptions = {}
): VestaElevationView[] {
  return generateVestaDocumentationPackage(snapshot, options).elevations
}
