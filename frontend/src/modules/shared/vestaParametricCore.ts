export type VestaConstraintType =
  | 'align'
  | 'ALIGN'
  | 'offset'
  | 'OFFSET'
  | 'perpendicular'
  | 'PERPENDICULAR'
  | 'parallel'
  | 'PARALLEL'
  | 'lock'
  | 'LOCK'
  | 'horizontal'
  | 'HORIZONTAL'
  | 'vertical'
  | 'VERTICAL'

export interface VestaParamSet {
  width: number
  height: number
  thickness: number
  offset: number
  level: string
  material: string
}

export type VestaFamilyKind =
  | 'WallType'
  | 'DoorType'
  | 'WindowType'
  | 'FloorType'
  | 'SlabType'
  | 'CeilingType'
  | 'StairType'
  | 'RoofType'

export type VestaFamilyCategory = 'wall' | 'door' | 'window' | 'floor' | 'slab' | 'ceiling' | 'stair' | 'roof' | string

export interface VestaFamily {
  id: string
  category: VestaFamilyCategory
  name?: string
  parameters?: Partial<VestaParamSet> & Record<string, unknown>
}

export interface VestaElementType {
  id: string
  familyId?: string
  family_id?: string
  category?: VestaFamilyCategory
  name: string
  parameters?: Partial<VestaParamSet> & Record<string, unknown>
}

export interface VestaInstance {
  id: string
  typeId?: string
  type_id?: string
  position?: unknown
  overrides?: Record<string, unknown>
}

export type VestaParamPrioritySource = 'override' | 'constraint' | 'type' | 'default'

export const VESTA_PARAM_PRIORITY: VestaParamPrioritySource[] = ['override', 'constraint', 'type', 'default']

export interface VestaResolvedParam<T = unknown> {
  value: T
  source: VestaParamPrioritySource
  overridden: boolean
  constrained: boolean
  warning?: string
}

export interface VestaFamilyType {
  id: string
  familyId?: string
  category?: VestaFamilyCategory
  kind: VestaFamilyKind
  name: string
  params: VestaParamSet
  behavior: {
    hosted: boolean
    cutsHost: boolean
    followsHost: boolean
  }
}

export interface VestaConstraint {
  id?: string
  type: VestaConstraintType | string
  sourceId?: string
  targetId?: string
  wall_id_1?: string
  wall_id_2?: string
  wall_id?: string
  distance_m?: number
  side?: 'left' | 'right'
  params?: Record<string, unknown>
}

export interface NormalizeVestaParametricOptions {
  userActionNodeId?: string
}

export interface VestaSnapResult {
  x: number
  y: number
  label: 'endpoint' | 'midpoint' | 'intersection' | 'perpendicular' | 'orthogonal' | 'alignment' | 'grid'
  distance: number
  magnetic: boolean
}

type VestaItem = Record<string, any>
type NodeId = string

export interface VestaParametricSnapshot {
  levels?: VestaItem[]
  walls?: VestaItem[]
  doors?: VestaItem[]
  windows?: VestaItem[]
  floors?: VestaItem[]
  slabs?: VestaItem[]
  ceilings?: VestaItem[]
  stairs?: VestaItem[]
  roofs?: VestaItem[]
  families?: VestaFamily[]
  types?: VestaElementType[]
  constraints?: VestaConstraint[]
  [key: string]: any
}

export type DependencyNodeType =
  | 'family'
  | 'type'
  | 'level'
  | 'wall'
  | 'door'
  | 'window'
  | 'floor'
  | 'slab'
  | 'ceiling'
  | 'stair'
  | 'roof'
  | 'unknown'

export interface DependencyNode {
  id: NodeId
  type: DependencyNodeType
  dependsOn: NodeId[]
  dependents: NodeId[]
  dirty: boolean
  deleted?: boolean
}

export interface DependencyEdge {
  from: NodeId
  to: NodeId
  relation: string
}

export interface DependencyGraph {
  nodes: Map<NodeId, DependencyNode>
  edges: DependencyEdge[]
}

export type VestaBimEventName =
  | 'WALL_UPDATED'
  | 'WALL_DELETED'
  | 'OPENING_ADDED'
  | 'FLOOR_RECALCULATED'
  | 'TYPE_UPDATED'
  | 'FAMILY_UPDATED'

export interface VestaBimEvent {
  event: VestaBimEventName
  payload: Record<string, any>
}

export interface CycleDetectionResult {
  hasCycle: boolean
  cycle: NodeId[]
}

export interface ModelValidationResult {
  valid: boolean
  errors: string[]
  warnings: string[]
}

type VestaBimEventHandler = (payload: Record<string, any>, event: VestaBimEventName) => void

const DEFAULT_LEVELS = [
  { id: 'level_-1', name: 'Fundacao', elevation_m: -0.3, elevation: -0.3 },
  { id: 'level_0', name: 'Terreo', elevation_m: 0, elevation: 0 },
  { id: 'level_1', name: 'Pavimento Superior', elevation_m: 3, elevation: 3 },
]

export class VestaBimEventBus {
  private handlers = new Map<VestaBimEventName, Set<VestaBimEventHandler>>()
  readonly emitted: VestaBimEvent[] = []

  on(event: VestaBimEventName, handler: VestaBimEventHandler): () => void {
    const handlers = this.handlers.get(event) ?? new Set<VestaBimEventHandler>()
    handlers.add(handler)
    this.handlers.set(event, handlers)
    return () => handlers.delete(handler)
  }

  emit(event: VestaBimEventName, payload: Record<string, any> = {}): void {
    this.emitted.push({ event, payload })
    ;(this.handlers.get(event) ?? new Set<VestaBimEventHandler>()).forEach((handler) => handler(payload, event))
  }

  clear(): void {
    this.emitted.splice(0, this.emitted.length)
  }
}

export function createVestaBimEventBus(): VestaBimEventBus {
  return new VestaBimEventBus()
}

export const vestaBimEventBus = createVestaBimEventBus()

export const DEFAULT_VESTA_FAMILY_TYPES: Record<string, VestaFamilyType> = {
  WallType_Generic_15cm: {
    id: 'WallType_Generic_15cm',
    kind: 'WallType',
    name: 'Parede generica 15cm',
    params: {
      width: 0,
      height: 3,
      thickness: 0.15,
      offset: 0,
      level: 'level_0',
      material: 'Concrete Block',
    },
    behavior: { hosted: false, cutsHost: false, followsHost: false },
  },
  DoorType_Single_90cm: {
    id: 'DoorType_Single_90cm',
    kind: 'DoorType',
    name: 'Porta simples 90cm',
    params: {
      width: 0.9,
      height: 2.1,
      thickness: 0.04,
      offset: 1,
      level: 'level_0',
      material: 'Wood',
    },
    behavior: { hosted: true, cutsHost: true, followsHost: true },
  },
  WindowType_Fixed_120cm: {
    id: 'WindowType_Fixed_120cm',
    kind: 'WindowType',
    name: 'Janela fixa 120cm',
    params: {
      width: 1.2,
      height: 1,
      thickness: 0.04,
      offset: 1.2,
      level: 'level_0',
      material: 'Aluminum',
    },
    behavior: { hosted: true, cutsHost: true, followsHost: true },
  },
  FloorType_Generic_8cm: {
    id: 'FloorType_Generic_8cm',
    kind: 'FloorType',
    name: 'Piso generico 8cm',
    params: {
      width: 0,
      height: 0,
      thickness: 0.08,
      offset: 0,
      level: 'level_0',
      material: 'Concrete',
    },
    behavior: { hosted: false, cutsHost: false, followsHost: false },
  },
  SlabType_Generic_12cm: {
    id: 'SlabType_Generic_12cm',
    kind: 'SlabType',
    name: 'Laje generica 12cm',
    params: {
      width: 0,
      height: 0,
      thickness: 0.12,
      offset: 0,
      level: 'level_0',
      material: 'Concrete',
    },
    behavior: { hosted: false, cutsHost: false, followsHost: false },
  },
  CeilingType_Generic_4cm: {
    id: 'CeilingType_Generic_4cm',
    kind: 'CeilingType',
    name: 'Forro generico 4cm',
    params: {
      width: 0,
      height: 2.7,
      thickness: 0.04,
      offset: 2.7,
      level: 'level_1',
      material: 'Gypsum',
    },
    behavior: { hosted: false, cutsHost: false, followsHost: false },
  },
  StairType_Concrete_120cm: {
    id: 'StairType_Concrete_120cm',
    kind: 'StairType',
    name: 'Escada concreto 120cm',
    params: {
      width: 1.2,
      height: 3,
      thickness: 0.12,
      offset: 0,
      level: 'level_0',
      material: 'Concrete',
    },
    behavior: { hosted: false, cutsHost: false, followsHost: false },
  },
  RoofType_Generic_12cm: {
    id: 'RoofType_Generic_12cm',
    kind: 'RoofType',
    name: 'Telhado generico 12cm',
    params: {
      width: 0,
      height: 0,
      thickness: 0.12,
      offset: 3,
      level: 'level_1',
      material: 'Clay Tile',
    },
    behavior: { hosted: false, cutsHost: false, followsHost: false },
  },
}

function safeNumber(value: unknown, fallback = 0): number {
  const numeric = Number(value)
  return Number.isFinite(numeric) ? numeric : fallback
}

function round(value: number, digits = 6): number {
  const factor = 10 ** digits
  return Math.round(value * factor) / factor
}

function normalizeLevelId(value: unknown): string {
  const raw = String(value || '').trim()
  const normalized = raw.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase()
  if (
    normalized === 'l-1' ||
    normalized === 'level-1' ||
    normalized === 'level_-1' ||
    normalized === 'fundacao' ||
    normalized === 'foundation'
  ) {
    return 'level_-1'
  }
  if (!raw || normalized === 'l0' || normalized === 'level0' || normalized === 'level_0' || normalized === 'terreo') return 'level_0'
  if (
    normalized === 'l1' ||
    normalized === 'level1' ||
    normalized === 'level_1' ||
    normalized === 'superior' ||
    normalized === 'pav 1' ||
    normalized === 'pavimento superior'
  ) {
    return 'level_1'
  }
  return raw
}

export interface VestaTypeContext {
  familiesById: Map<string, VestaFamily>
  typesById: Map<string, VestaElementType>
  constraintsByTarget: Map<string, VestaConstraint[]>
}

function familyKindForCategory(category: unknown): VestaFamilyKind {
  const normalized = String(category || '').toLowerCase().trim()
  if (normalized === 'door' || normalized === 'doors') return 'DoorType'
  if (normalized === 'window' || normalized === 'windows') return 'WindowType'
  if (normalized === 'floor' || normalized === 'floors') return 'FloorType'
  if (normalized === 'slab' || normalized === 'slabs') return 'SlabType'
  if (normalized === 'ceiling' || normalized === 'ceilings') return 'CeilingType'
  if (normalized === 'stair' || normalized === 'stairs') return 'StairType'
  if (normalized === 'roof' || normalized === 'roofs') return 'RoofType'
  return 'WallType'
}

function categoryForFamilyKind(kind: VestaFamilyKind): VestaFamilyCategory {
  if (kind === 'DoorType') return 'door'
  if (kind === 'WindowType') return 'window'
  if (kind === 'FloorType') return 'floor'
  if (kind === 'SlabType') return 'slab'
  if (kind === 'CeilingType') return 'ceiling'
  if (kind === 'StairType') return 'stair'
  if (kind === 'RoofType') return 'roof'
  return 'wall'
}

function defaultFamilyForKind(kind: VestaFamilyKind): VestaFamilyType {
  if (kind === 'DoorType') return DEFAULT_VESTA_FAMILY_TYPES.DoorType_Single_90cm
  if (kind === 'WindowType') return DEFAULT_VESTA_FAMILY_TYPES.WindowType_Fixed_120cm
  if (kind === 'FloorType') return DEFAULT_VESTA_FAMILY_TYPES.FloorType_Generic_8cm
  if (kind === 'SlabType') return DEFAULT_VESTA_FAMILY_TYPES.SlabType_Generic_12cm
  if (kind === 'CeilingType') return DEFAULT_VESTA_FAMILY_TYPES.CeilingType_Generic_4cm
  if (kind === 'StairType') return DEFAULT_VESTA_FAMILY_TYPES.StairType_Concrete_120cm
  if (kind === 'RoofType') return DEFAULT_VESTA_FAMILY_TYPES.RoofType_Generic_12cm
  return DEFAULT_VESTA_FAMILY_TYPES.WallType_Generic_15cm
}

function itemTypeId(item: VestaItem): string {
  return String(item.typeId ?? item.type_id ?? item.family_type ?? item.type?.id ?? '').trim()
}

function itemFamilyId(item: VestaItem): string {
  return String(item.familyId ?? item.family_id ?? item.family?.id ?? '').trim()
}

function resolveParamSet(base: VestaParamSet, ...sources: Array<Record<string, unknown>>): VestaParamSet {
  return sources.reduce<VestaParamSet>(
    (params, source) => {
      const width = source.width ?? source.width_m
      const height = source.height ?? source.height_m
      const thickness = source.thickness ?? source.thickness_m
      const offset = source.offset ?? source.offset_m
      const level = source.level ?? source.level_id
      const material = source.material
      return {
        width: width === undefined ? params.width : safeNumber(width, params.width),
        height: height === undefined ? params.height : safeNumber(height, params.height),
        thickness: thickness === undefined ? params.thickness : safeNumber(thickness, params.thickness),
        offset: offset === undefined ? params.offset : safeNumber(offset, params.offset),
        level: level === undefined ? params.level : normalizeLevelId(level),
        material: material === undefined ? params.material : String(material),
      }
    },
    { ...base }
  )
}

function buildVestaTypeContext(snapshot: Partial<VestaParametricSnapshot>): VestaTypeContext {
  const familiesById = new Map<string, VestaFamily>()
  ;(snapshot.families ?? []).forEach((family) => {
    const id = String(family.id || '').trim()
    if (!id) return
    familiesById.set(id, {
      ...family,
      id,
      category: family.category || 'wall',
      parameters: asRecord(family.parameters) as VestaFamily['parameters'],
    })
  })

  const typesById = new Map<string, VestaElementType>()
  ;(snapshot.types ?? []).forEach((type) => {
    const id = String(type.id || '').trim()
    if (!id) return
    typesById.set(id, {
      ...type,
      id,
      familyId: String(type.familyId ?? type.family_id ?? '').trim(),
      name: String(type.name || id),
      parameters: asRecord(type.parameters) as VestaElementType['parameters'],
    })
  })

  const constraintsByTarget = new Map<string, VestaConstraint[]>()
  collectVestaConstraints(snapshot).forEach((constraint) => {
    const params = asRecord(constraint.params)
    const { sourceId, targetId } = constraintIds(constraint)
    const target = String(
      targetId ||
        constraint.wall_id ||
        params.wall_id ||
        params.target_id ||
        params.element_id ||
        params.instance_id ||
        sourceId ||
        ''
    ).trim()
    if (!target) return
    constraintsByTarget.set(target, [...(constraintsByTarget.get(target) ?? []), constraint])
  })

  return { familiesById, typesById, constraintsByTarget }
}

function familyFor(kind: VestaFamilyKind, item: VestaItem, typeContext?: VestaTypeContext): VestaFamilyType {
  const requestedTypeId = itemTypeId(item)
  const explicitType = requestedTypeId ? typeContext?.typesById.get(requestedTypeId) : undefined
  if (explicitType) {
    const familyId = String((explicitType.familyId ?? explicitType.family_id ?? itemFamilyId(item)) || '').trim()
    const family = familyId ? typeContext?.familiesById.get(familyId) : undefined
    const familyKind = family ? familyKindForCategory(family.category) : explicitType.category ? familyKindForCategory(explicitType.category) : kind
    const base = defaultFamilyForKind(familyKind)
    return {
      ...base,
      id: explicitType.id,
      familyId,
      category: family?.category ?? explicitType.category ?? categoryForFamilyKind(familyKind),
      kind: familyKind,
      name: explicitType.name || base.name,
      params: resolveParamSet(base.params, asRecord(family?.parameters), asRecord(explicitType.parameters)),
    }
  }

  const requested = String(requestedTypeId || itemFamilyId(item)).trim()
  const matching = Object.values(DEFAULT_VESTA_FAMILY_TYPES).find(
    (family) => family.kind === kind && family.id === requested
  )
  if (matching) return matching
  return defaultFamilyForKind(kind)
}

function normalizeLevels(levels: VestaItem[] = []): VestaItem[] {
  const byId = new Map<string, VestaItem>()
  DEFAULT_LEVELS.forEach((level) => byId.set(level.id, { ...level }))
  levels.forEach((level) => {
    const id = normalizeLevelId(level.id ?? level.level_id)
    const rawElevation = safeNumber(level.elevation, 0)
    const elevationM = safeNumber(level.elevation_m, Math.abs(rawElevation) > 50 ? rawElevation / 1000 : rawElevation)
    byId.set(id, {
      ...level,
      id,
      level_id: id,
      elevation_m: round(elevationM, 4),
      elevation: safeNumber(level.elevation, elevationM),
      ifc_class: String(level.ifc_class || 'IfcBuildingStorey'),
    })
  })
  return Array.from(byId.values()).sort((left, right) => safeNumber(left.elevation_m) - safeNumber(right.elevation_m))
}

function levelElevation(levels: VestaItem[], levelId: unknown, fallback = 0): number {
  const id = normalizeLevelId(levelId)
  const level = levels.find((item) => normalizeLevelId(item.id ?? item.level_id) === id)
  return safeNumber(level?.elevation_m, fallback) + safeNumber(level?.offset_m, 0)
}

function nextLevelId(levels: VestaItem[], levelId: unknown): string {
  const normalizedLevel = normalizeLevelId(levelId)
  const sortedLevels = [...levels].sort((left, right) => safeNumber(left.elevation_m) - safeNumber(right.elevation_m))
  const baseLevel = sortedLevels.find((level) => normalizeLevelId(level.id ?? level.level_id) === normalizedLevel)
  const topLevel = sortedLevels.find((level) => safeNumber(level.elevation_m) > safeNumber(baseLevel?.elevation_m, 0))
  return normalizeLevelId(topLevel?.id ?? topLevel?.level_id ?? normalizedLevel)
}

function wallLength(wall: VestaItem): number {
  return Math.hypot(safeNumber(wall.x2) - safeNumber(wall.x1), safeNumber(wall.y2) - safeNumber(wall.y1))
}

function wallDirection(wall: VestaItem): { ux: number; uy: number; length: number; angleDeg: number } {
  const dx = safeNumber(wall.x2) - safeNumber(wall.x1)
  const dy = safeNumber(wall.y2) - safeNumber(wall.y1)
  const length = Math.hypot(dx, dy) || 1
  return {
    ux: dx / length,
    uy: dy / length,
    length,
    angleDeg: (Math.atan2(dy, dx) * 180) / Math.PI,
  }
}

function wallPointAtOffset(wall: VestaItem, offset: number): { x: number; y: number } {
  const direction = wallDirection(wall)
  const clamped = Math.max(0, Math.min(offset, direction.length))
  return {
    x: round(safeNumber(wall.x1) + direction.ux * clamped),
    y: round(safeNumber(wall.y1) + direction.uy * clamped),
  }
}

type VestaElementKind = 'wall' | 'door' | 'window' | 'floor' | 'slab' | 'ceiling' | 'stair' | 'roof'

const IFC_CLASS_BY_KIND: Record<VestaElementKind, string> = {
  wall: 'IfcWall',
  door: 'IfcDoor',
  window: 'IfcWindow',
  floor: 'IfcSlab',
  slab: 'IfcSlab',
  ceiling: 'IfcCovering',
  stair: 'IfcStair',
  roof: 'IfcRoof',
}

function asRecord(value: unknown): Record<string, unknown> {
  return value && typeof value === 'object' && !Array.isArray(value) ? (value as Record<string, unknown>) : {}
}

function hasResolvedType(item: VestaItem, typeContext?: VestaTypeContext): boolean {
  const typeId = itemTypeId(item)
  return Boolean(typeId && typeContext?.typesById.has(typeId))
}

function normalizeParamAlias(value: unknown): string {
  const normalized = String(value || '')
    .trim()
    .toLowerCase()
    .replace(/[\s-]+/g, '_')
  if (normalized === 'width_m' || normalized === 'width' || normalized === 'largura') return 'width'
  if (normalized === 'height_m' || normalized === 'height' || normalized === 'altura') return 'height'
  if (normalized === 'thickness_m' || normalized === 'thickness' || normalized === 'espessura') return 'thickness'
  if (normalized === 'offset_m' || normalized === 'offset' || normalized === 'deslocamento') return 'offset'
  if (normalized === 'level_id' || normalized === 'base_level_id' || normalized === 'level' || normalized === 'nivel') return 'level'
  if (normalized === 'material') return 'material'
  return normalized
}

function aliasesContainParam(aliases: string[], paramName: string): boolean {
  const normalizedAliases = new Set(aliases.map((alias) => normalizeParamAlias(alias)))
  return normalizedAliases.has(normalizeParamAlias(paramName))
}

function overrideParamValue(item: VestaItem, aliases: string[]): unknown {
  const overrides = asRecord(
    item.overrides ?? item.instance_overrides ?? item.param_overrides ?? item.parameter_overrides
  )
  for (const alias of aliases) {
    if (overrides[alias] !== undefined) return overrides[alias]
    const canonical = normalizeParamAlias(alias)
    if (overrides[canonical] !== undefined) return overrides[canonical]
  }
  return undefined
}

function hasInstanceParamOverrides(item: VestaItem | null | undefined): boolean {
  if (!item) return false
  const overrides = asRecord(
    item.overrides ?? item.instance_overrides ?? item.param_overrides ?? item.parameter_overrides
  )
  return Object.keys(overrides).length > 0 || hasManualOverride(item)
}

function firstItemValue(item: VestaItem, aliases: string[]): unknown {
  for (const alias of aliases) {
    if (item[alias] !== undefined) return item[alias]
  }
  return undefined
}

function constraintParameterName(constraint: VestaConstraint): string {
  const params = asRecord(constraint.params)
  return String(
    (constraint as any).parameter ??
      (constraint as any).param ??
      (constraint as any).field ??
      (constraint as any).key ??
      (constraint as any).property ??
      params.parameter ??
      params.param ??
      params.field ??
      params.key ??
      params.property ??
      ''
  ).trim()
}

function constraintParamValue(item: VestaItem, constraint: VestaConstraint, aliases: string[]): unknown {
  const params = asRecord(constraint.params)
  const paramName = constraintParameterName(constraint)
  if (paramName && !aliasesContainParam(aliases, paramName)) return undefined

  for (const alias of aliases) {
    const canonical = normalizeParamAlias(alias)
    const directValue = (constraint as any)[alias] ?? (constraint as any)[canonical]
    if (directValue !== undefined) return directValue
    const paramValue = params[alias] ?? params[canonical]
    if (paramValue !== undefined) return paramValue
  }

  const genericValue =
    params.value ??
    params.locked_value ??
    params.fixed_value ??
    params.constraint_value ??
    (constraint as any).value ??
    (constraint as any).locked_value ??
    (constraint as any).fixed_value
  if (genericValue !== undefined && (!paramName || aliasesContainParam(aliases, paramName))) return genericValue

  if (constraintType(constraint.type) === 'lock' && paramName && aliasesContainParam(aliases, paramName)) {
    return firstItemValue(item, aliases)
  }
  return undefined
}

function itemParametricConstraints(item: VestaItem, typeContext?: VestaTypeContext): VestaConstraint[] {
  const itemId = String(item.id || '').trim()
  const inlineConstraints = Array.isArray(item.constraints)
    ? item.constraints.filter((constraint: unknown): constraint is VestaConstraint =>
        Boolean(constraint && typeof constraint === 'object' && !Array.isArray(constraint) && (constraint as VestaConstraint).type)
      )
    : []
  const contextConstraints = itemId ? typeContext?.constraintsByTarget.get(itemId) ?? [] : []
  const seen = new Set<string>()
  return [...inlineConstraints, ...contextConstraints].filter((constraint, index) => {
    const key = String(constraint.id || `${constraint.type}:${constraintParameterName(constraint)}:${index}`)
    if (seen.has(key)) return false
    seen.add(key)
    return true
  })
}

function constrainedParamValue(item: VestaItem, aliases: string[], typeContext?: VestaTypeContext): unknown {
  for (const constraint of itemParametricConstraints(item, typeContext)) {
    const value = constraintParamValue(item, constraint, aliases)
    if (value !== undefined) return value
  }
  return undefined
}

function paramValuesConflict(left: unknown, right: unknown): boolean {
  if (left === undefined || right === undefined) return false
  const leftNumber = Number(left)
  const rightNumber = Number(right)
  if (Number.isFinite(leftNumber) && Number.isFinite(rightNumber)) {
    return Math.abs(leftNumber - rightNumber) > 0.000001
  }
  return String(left) !== String(right)
}

function conflictValue(value: unknown): string {
  if (value === undefined) return '<undefined>'
  if (typeof value === 'string') return value
  if (typeof value === 'number' || typeof value === 'boolean') return String(value)
  return JSON.stringify(value)
}

function warnParametricConflict(
  item: VestaItem,
  aliases: string[],
  winningSource: VestaParamPrioritySource,
  winningValue: unknown,
  blockedSource: VestaParamPrioritySource,
  blockedValue: unknown
): string | undefined {
  if (!paramValuesConflict(winningValue, blockedValue)) return undefined
  const itemId = String(item.id || '<unknown>')
  const paramName = normalizeParamAlias(aliases[0])
  const warning = `parametric conflict on ${itemId}.${paramName}: ${blockedSource}=${conflictValue(blockedValue)} blocked by ${winningSource}=${conflictValue(winningValue)}`
  console.warn(`[VestaParametricCore] ${warning}`)
  return warning
}

export function resolveVestaInstanceParam<T = unknown>(
  item: VestaInstance | VestaItem,
  aliases: string[],
  inherited: T,
  typeContext?: VestaTypeContext
): VestaResolvedParam<T> {
  const typedItem = item as VestaItem
  const override = overrideParamValue(typedItem, aliases)
  const constrained = constrainedParamValue(typedItem, aliases, typeContext)
  if (override !== undefined) {
    return {
      value: override as T,
      source: 'override',
      overridden: true,
      constrained: constrained !== undefined,
      warning: warnParametricConflict(typedItem, aliases, 'override', override, 'constraint', constrained),
    }
  }
  if (constrained !== undefined) {
    return {
      value: constrained as T,
      source: 'constraint',
      overridden: false,
      constrained: true,
      warning: warnParametricConflict(typedItem, aliases, 'constraint', constrained, 'type', inherited),
    }
  }
  if (hasResolvedType(typedItem, typeContext)) {
    return {
      value: inherited,
      source: 'type',
      overridden: false,
      constrained: false,
    }
  }
  const defaultValue = firstItemValue(typedItem, aliases)
  return {
    value: (defaultValue === undefined ? inherited : defaultValue) as T,
    source: 'default',
    overridden: false,
    constrained: false,
  }
}

function resolvedInstanceNumberParam(
  item: VestaItem,
  aliases: string[],
  inherited: number,
  typeContext?: VestaTypeContext
): number {
  return safeNumber(resolveVestaInstanceParam(item, aliases, inherited, typeContext).value, inherited)
}

function resolvedInstanceStringParam(
  item: VestaItem,
  aliases: string[],
  inherited: string,
  typeContext?: VestaTypeContext
): string {
  const value = resolveVestaInstanceParam(item, aliases, inherited, typeContext).value
  return value === undefined ? inherited : String(value)
}

function truthyFlag(value: unknown): boolean {
  if (value === true) return true
  const normalized = String(value || '').toLowerCase().trim()
  return normalized === 'true' || normalized === '1' || normalized === 'yes' || normalized === 'locked'
}

function falseFlag(value: unknown): boolean {
  if (value === false) return true
  const normalized = String(value || '').toLowerCase().trim()
  return normalized === 'false' || normalized === '0' || normalized === 'no'
}

function isElementLocked(item: VestaItem | null | undefined): boolean {
  if (!item) return false
  return truthyFlag(item.locked) || truthyFlag(item.parameters?.locked) || truthyFlag(item.params?.locked)
}

function hasManualOverride(item: VestaItem | null | undefined): boolean {
  if (!item) return false
  return (
    falseFlag(item.auto) ||
    falseFlag(item.auto_update) ||
    falseFlag(item.automatic) ||
    truthyFlag(item.override) ||
    truthyFlag(item.manual_override)
  )
}

function canAutoUpdateElement(item: VestaItem | null | undefined, userActionNodeId?: string): boolean {
  if (!item) return false
  const itemId = String(item.id || '').trim()
  if (itemId && itemId === String(userActionNodeId || '').trim()) return true
  return !isElementLocked(item) && !hasManualOverride(item)
}

function elementTypeFor(item: VestaItem, kind: VestaElementKind): string {
  return String(
    item.typeId ??
      item.type_id ??
      item.family_type ??
      item.family_id ??
      item.element_kind ??
      item.predefined_type ??
      item.type ??
      kind
  )
}

function withBimElementContract(
  item: VestaItem,
  kind: VestaElementKind,
  params: VestaParamSet,
  ifcClass = IFC_CLASS_BY_KIND[kind],
  ifcRelations: Record<string, unknown> = {}
): VestaItem {
  const type = elementTypeFor(item, kind)
  const parameters = {
    ...asRecord(item.parameters),
    material: params.material,
    level: params.level,
    height: params.height,
    thickness: params.thickness,
    type,
  }
  return {
    ...item,
    parameters,
    ifc_class: ifcClass,
    ifc_type: String(item.ifc_type || ifcClass),
    ifc: {
      ...asRecord(item.ifc),
      entity: ifcClass,
      class: ifcClass,
      type,
      level: params.level,
      export_ready: true,
      ...ifcRelations,
    },
  }
}

function wallEndpoint(wall: VestaItem, endpoint: 'start' | 'end'): { x: number; y: number } {
  const nested = wall[endpoint]
  if (Array.isArray(nested)) {
    return { x: round(safeNumber(nested[0]), 3), y: round(safeNumber(nested[1]), 3) }
  }
  if (nested && typeof nested === 'object') {
    return {
      x: round(safeNumber((nested as Record<string, unknown>).x), 3),
      y: round(safeNumber((nested as Record<string, unknown>).y), 3),
    }
  }
  return endpoint === 'start'
    ? { x: round(safeNumber(wall.x1), 3), y: round(safeNumber(wall.y1), 3) }
    : { x: round(safeNumber(wall.x2), 3), y: round(safeNumber(wall.y2), 3) }
}

function pointKey(point: { x: number; y: number }, digits = 3): string {
  const x = Math.abs(point.x) < 1e-9 ? 0 : round(point.x, digits)
  const y = Math.abs(point.y) < 1e-9 ? 0 : round(point.y, digits)
  return `${x.toFixed(digits)}:${y.toFixed(digits)}`
}

function polygonArea(points: Array<{ x: number; y: number }>): number {
  if (points.length < 3) return 0
  let area = 0
  for (let index = 0; index < points.length; index += 1) {
    const current = points[index]
    const next = points[(index + 1) % points.length]
    area += current.x * next.y - next.x * current.y
  }
  return area * 0.5
}

function polygonPerimeter(points: Array<{ x: number; y: number }>): number {
  if (points.length < 2) return 0
  return points.reduce((total, point, index) => {
    const next = points[(index + 1) % points.length]
    return total + Math.hypot(next.x - point.x, next.y - point.y)
  }, 0)
}

function stableHash(value: string): string {
  let hash = 2166136261
  for (let index = 0; index < value.length; index += 1) {
    hash ^= value.charCodeAt(index)
    hash = Math.imul(hash, 16777619)
  }
  return (hash >>> 0).toString(36).toUpperCase()
}

function openingHostId(item: VestaItem): string {
  return String(item.wall_id ?? item.host_id ?? item.properties?.wall_id ?? item.properties?.host_id ?? '').trim()
}

function inferOpeningKind(item: VestaItem, fallback: 'door' | 'window' = 'door'): 'door' | 'window' {
  const raw = String(item.type ?? item.kind ?? item.ifc_class ?? item.family_type ?? item.id ?? '').toLowerCase()
  if (raw.includes('window') || raw.includes('janela') || raw.startsWith('win')) return 'window'
  if (raw.includes('door') || raw.includes('porta')) return 'door'
  return fallback
}

function openingPoint(item: VestaItem): { x: number; y: number } | null {
  const x = safeNumber(item.x, Number.NaN)
  const y = safeNumber(item.y, Number.NaN)
  if (Number.isFinite(x) && Number.isFinite(y)) return { x, y }
  const position = item.position ?? item.location_xy
  if (Array.isArray(position) && position.length >= 2) {
    return { x: safeNumber(position[0]), y: safeNumber(position[1]) }
  }
  return null
}

function nearestWallForOpening(item: VestaItem, walls: VestaItem[]): VestaItem | null {
  const point = openingPoint(item)
  if (!point) return null
  return (
    walls
      .map((wall) => ({ wall, projection: projectPointToWall(point, wall) }))
      .sort((left, right) => left.projection.distance - right.projection.distance)[0]?.wall ?? null
  )
}

function wallParams(wall: VestaItem, levels: VestaItem[], typeContext?: VestaTypeContext): VestaItem {
  const family = familyFor('WallType', wall, typeContext)
  const baseLevel = normalizeLevelId(wall.base_level_id ?? wall.level_id ?? family.params.level)
  const hasHeightOverride = wall.height_override === true || wall.top_level_id === null || wall.topLevel === null
  const topLevel = hasHeightOverride ? null : normalizeLevelId(wall.top_level_id ?? wall.topLevel ?? nextLevelId(levels, baseLevel))
  const baseElevation = levelElevation(levels, baseLevel, 0) + safeNumber(wall.base_offset_m, 0)
  const explicitHeight = resolvedInstanceNumberParam(wall, ['height', 'height_m'], family.params.height, typeContext)
  const topElevation = topLevel
    ? levelElevation(levels, topLevel, baseElevation + explicitHeight) + safeNumber(wall.top_offset_m, 0)
    : baseElevation + explicitHeight
  const height = Math.max(0.1, topElevation - baseElevation)
  const length = wallLength(wall)
  const thickness = Math.max(
    0.01,
    resolvedInstanceNumberParam(wall, ['thickness', 'thickness_m'], family.params.thickness, typeContext)
  )
  const material = resolvedInstanceStringParam(wall, ['material'], family.params.material, typeContext)
  const typeId = itemTypeId(wall) || family.id
  const familyId = itemFamilyId(wall) || family.familyId || ''
  const params: VestaParamSet = {
    width: round(length, 4),
    height: round(height, 4),
    thickness: round(thickness, 4),
    offset: round(safeNumber(wall.offset_m, safeNumber(wall.base_offset_m, 0)), 4),
    level: baseLevel,
    material,
  }
  const normalized: VestaItem = {
    ...wall,
    level_id: baseLevel,
    base_level_id: baseLevel,
    top_level_id: topLevel,
    height_override: hasHeightOverride,
    base_elevation_m: round(baseElevation, 4),
    top_elevation_m: round(topElevation, 4),
    length_m: params.width,
    height_m: params.height,
    thickness_m: params.thickness,
    material,
    typeId,
    type_id: typeId,
    family_id: familyId || wall.family_id,
    family_type: String(wall.family_type || typeId),
    ifc_class: String(wall.ifc_class || 'IfcWall'),
    params: { ...(wall.params ?? {}), ...params },
  }
  return withBimElementContract(normalized, 'wall', params, String(normalized.ifc_class || 'IfcWall'), {
    base_level: baseLevel,
    top_level: topLevel,
  })
}

function openingParams(
  item: VestaItem,
  kind: 'door' | 'window',
  wallsById: Map<string, VestaItem>,
  typeContext?: VestaTypeContext
): VestaItem {
  const family = familyFor(kind === 'door' ? 'DoorType' : 'WindowType', item, typeContext)
  const hostId = String(item.wall_id || item.host_id || '').trim()
  const host = wallsById.get(hostId)
  const hostLevel = normalizeLevelId(host?.level_id ?? item.level_id ?? family.params.level)
  const width = Math.max(0.1, resolvedInstanceNumberParam(item, ['width', 'width_m'], family.params.width, typeContext))
  const height = Math.max(0.1, resolvedInstanceNumberParam(item, ['height', 'height_m'], family.params.height, typeContext))
  const thickness = Math.max(
    0.01,
    resolvedInstanceNumberParam(item, ['thickness', 'thickness_m'], family.params.thickness, typeContext)
  )
  const rawOffset = safeNumber(item.offset_m ?? item.offset, family.params.offset)
  const maxOffset = host ? Math.max(width * 0.5, wallLength(host) - width * 0.5) : rawOffset
  const offset = Math.max(width * 0.5, Math.min(rawOffset, maxOffset))
  const hostPoint = host ? wallPointAtOffset(host, offset) : { x: safeNumber(item.x), y: safeNumber(item.y) }
  const rotationDeg = host ? wallDirection(host).angleDeg : safeNumber(item.rotation_deg, 0)
  const sill = kind === 'door' ? safeNumber(item.sill_m, 0) : safeNumber(item.sill_m, 1.1)
  const baseElevation = safeNumber(host?.base_elevation_m, 0)
  const material = resolvedInstanceStringParam(item, ['material'], family.params.material, typeContext)
  const typeId = itemTypeId(item) || family.id
  const familyId = itemFamilyId(item) || family.familyId || ''
  const params: VestaParamSet = {
    width: round(width, 4),
    height: round(height, 4),
    thickness: round(thickness, 4),
    offset: round(offset, 4),
    level: hostLevel,
    material,
  }
  const normalized: VestaItem = {
    ...item,
    type: kind,
    level_id: hostLevel,
    wall_id: hostId,
    host_id: hostId,
    host_type: 'wall',
    relation: 'fills_host_wall',
    wall_cut: true,
    x: hostPoint.x,
    y: hostPoint.y,
    z: round(baseElevation + sill),
    rotation_deg: round(rotationDeg, 4),
    offset_m: params.offset,
    sill_m: round(sill, 4),
    width_m: params.width,
    height_m: params.height,
    thickness_m: params.thickness,
    material,
    typeId,
    type_id: typeId,
    family_id: familyId || item.family_id,
    family_type: String(item.family_type || typeId),
    ifc_class: String(item.ifc_class || (kind === 'door' ? 'IfcDoor' : 'IfcWindow')),
    params: { ...(item.params ?? {}), ...params },
  }
  return withBimElementContract(normalized, kind, params, String(normalized.ifc_class), {
    host: hostId,
    host_type: 'IfcWall',
    fills_opening: true,
    cuts_host: true,
  })
}

function surfaceParams(
  item: VestaItem,
  levels: VestaItem[],
  fallbackKind: 'floor' | 'slab' | 'ceiling',
  typeContext?: VestaTypeContext
): VestaItem {
  const polygon = Array.isArray(item.polygon) ? item.polygon : []
  const xs = polygon.map((point: any) => safeNumber(point?.[0] ?? point?.x))
  const ys = polygon.map((point: any) => safeNumber(point?.[1] ?? point?.y))
  const width = xs.length ? Math.max(...xs) - Math.min(...xs) : 0
  const familyKind = fallbackKind === 'floor' ? 'FloorType' : fallbackKind === 'ceiling' ? 'CeilingType' : 'SlabType'
  const family = familyFor(familyKind, item, typeContext)
  const level = normalizeLevelId(item.base_level_id ?? item.level_id ?? 'level_0')
  const topLevel = normalizeLevelId(item.top_level_id ?? item.associated_level_id ?? 'level_1')
  const material = resolvedInstanceStringParam(
    item,
    ['material'],
    family.params.material || (fallbackKind === 'ceiling' ? 'Gypsum' : 'Concrete'),
    typeContext
  )
  const typeId = itemTypeId(item) || family.id
  const familyId = itemFamilyId(item) || family.familyId || ''
  const params: VestaParamSet = {
    width: round(width, 4),
    height: round(
      fallbackKind === 'ceiling'
        ? resolvedInstanceNumberParam(
            item,
            ['height', 'height_m'],
            Math.max(2.4, family.params.height || levelElevation(levels, topLevel, 3) - levelElevation(levels, level, 0)),
            typeContext
          )
        : resolvedInstanceNumberParam(item, ['height', 'height_m'], family.params.height, typeContext),
      4
    ),
    thickness: round(
      resolvedInstanceNumberParam(item, ['thickness', 'thickness_m'], family.params.thickness, typeContext),
      4
    ),
    offset: round(levelElevation(levels, level, 0), 4),
    level,
    material,
  }
  const normalized = {
    ...item,
    level_id: level,
    base_level_id: item.base_level_id ? level : item.base_level_id,
    associated_level_id: fallbackKind === 'ceiling' ? topLevel : item.associated_level_id,
    height_m: params.height,
    thickness_m: params.thickness,
    material,
    typeId,
    type_id: typeId,
    family_id: familyId || item.family_id,
    family_type: String(item.family_type || typeId),
    ifc_class: String(item.ifc_class || (fallbackKind === 'ceiling' ? 'IfcCovering' : 'IfcSlab')),
    predefined_type: String(item.predefined_type || (fallbackKind === 'floor' ? 'FLOOR' : fallbackKind === 'ceiling' ? 'CEILING' : 'BASESLAB')),
    params: { ...(item.params ?? {}), ...params },
  }
  return withBimElementContract(
    normalized,
    fallbackKind,
    params,
    String(normalized.ifc_class || (fallbackKind === 'ceiling' ? 'IfcCovering' : 'IfcSlab')),
    { predefined_type: normalized.predefined_type }
  )
}

function stairParams(item: VestaItem, levels: VestaItem[], typeContext?: VestaTypeContext): VestaItem {
  const family = familyFor('StairType', item, typeContext)
  const baseLevel = normalizeLevelId(item.base_level_id ?? item.level_id ?? 'level_0')
  const topLevel = normalizeLevelId(item.top_level_id ?? 'level_1')
  const baseElevation = levelElevation(levels, baseLevel, 0)
  const topElevation = levelElevation(levels, topLevel, baseElevation + safeNumber(item.height_m, 3))
  const height = Math.max(0.1, topElevation - baseElevation)
  const existingSteps = Math.max(1, Math.round(safeNumber(item.steps, 0)))
  const steps = item.auto_height || !existingSteps ? Math.max(3, Math.ceil(height / 0.175)) : existingSteps
  const width = Math.max(0.5, resolvedInstanceNumberParam(item, ['width', 'width_m'], family.params.width || 1.2, typeContext))
  const material = resolvedInstanceStringParam(item, ['material'], family.params.material || 'Concrete', typeContext)
  const typeId = itemTypeId(item) || family.id
  const familyId = itemFamilyId(item) || family.familyId || ''
  const params: VestaParamSet = {
    width,
    height: round(height, 4),
    thickness: round(
      resolvedInstanceNumberParam(item, ['thickness', 'thickness_m'], family.params.thickness || 0.12, typeContext),
      4
    ),
    offset: round(baseElevation, 4),
    level: baseLevel,
    material,
  }
  const normalized = {
    ...item,
    base_level_id: baseLevel,
    top_level_id: topLevel,
    level_id: baseLevel,
    base_elevation_m: round(baseElevation, 4),
    top_elevation_m: round(topElevation, 4),
    height_m: params.height,
    width_m: params.width,
    steps,
    riser_m: round(height / steps, 4),
    material,
    typeId,
    type_id: typeId,
    family_id: familyId || item.family_id,
    family_type: String(item.family_type || typeId),
    ifc_class: String(item.ifc_class || 'IfcStair'),
    params: { ...(item.params ?? {}), ...params },
  }
  return withBimElementContract(normalized, 'stair', params, String(normalized.ifc_class || 'IfcStair'), {
    base_level: baseLevel,
    top_level: topLevel,
  })
}

function roofParams(item: VestaItem, levels: VestaItem[], typeContext?: VestaTypeContext): VestaItem {
  const family = familyFor('RoofType', item, typeContext)
  const topLevel = normalizeLevelId(item.top_level_id ?? item.level_id ?? 'level_1')
  const footprint = Array.isArray(item.footprint) ? item.footprint : Array.isArray(item.polygon) ? item.polygon : []
  const xs = footprint.map((point: any) => safeNumber(point?.[0] ?? point?.x))
  const ys = footprint.map((point: any) => safeNumber(point?.[1] ?? point?.y))
  const width = xs.length ? Math.max(...xs) - Math.min(...xs) : safeNumber(item.width_m, 0)
  const depth = ys.length ? Math.max(...ys) - Math.min(...ys) : safeNumber(item.depth_m, 0)
  const slopeRatio = Math.max(0, safeNumber(item.slope_ratio ?? item.slope, 0.18))
  const roofHeight = Math.max(
    0.1,
    resolvedInstanceNumberParam(
      item,
      ['height', 'height_m'],
      family.params.height || Math.max(width, depth) * slopeRatio * 0.5,
      typeContext
    )
  )
  const topElevation = levelElevation(levels, topLevel, 3) + safeNumber(item.offset_m, 0)
  const material = resolvedInstanceStringParam(item, ['material'], family.params.material || 'Clay Tile', typeContext)
  const typeId = itemTypeId(item) || family.id
  const familyId = itemFamilyId(item) || family.familyId || ''
  const params: VestaParamSet = {
    width: round(width, 4),
    height: round(roofHeight, 4),
    thickness: round(
      resolvedInstanceNumberParam(item, ['thickness', 'thickness_m'], family.params.thickness || 0.12, typeContext),
      4
    ),
    offset: round(topElevation, 4),
    level: topLevel,
    material,
  }
  const normalized: VestaItem = {
    ...item,
    level_id: topLevel,
    top_level_id: topLevel,
    footprint,
    polygon: Array.isArray(item.polygon) ? item.polygon : footprint,
    elevation_m: round(topElevation, 4),
    height_m: params.height,
    width_m: params.width,
    depth_m: round(depth, 4),
    slope_ratio: round(slopeRatio, 4),
    material,
    typeId,
    type_id: typeId,
    family_id: familyId || item.family_id,
    family_type: String(item.family_type || typeId),
    ifc_class: String(item.ifc_class || 'IfcRoof'),
    predefined_type: String(item.predefined_type || 'ROOF'),
    params: { ...(item.params ?? {}), ...params },
  }
  return withBimElementContract(normalized, 'roof', params, String(normalized.ifc_class || 'IfcRoof'), {
    closes_volume: Boolean(normalized.closes_volume ?? true),
    top_level: topLevel,
  })
}

function closedWallLoop(walls: VestaItem[]): Array<{ x: number; y: number }> | null {
  const segments = walls
    .map((wall, index) => {
      const start = wallEndpoint(wall, 'start')
      const end = wallEndpoint(wall, 'end')
      const startKey = pointKey(start)
      const endKey = pointKey(end)
      return {
        index,
        id: String(wall.id || index),
        start,
        end,
        startKey,
        endKey,
        length: Math.hypot(end.x - start.x, end.y - start.y),
      }
    })
    .filter((segment) => segment.length > 0.001 && segment.startKey !== segment.endKey)

  if (segments.length < 3) return null

  const vertices = new Map<string, { x: number; y: number }>()
  const adjacency = new Map<string, number[]>()
  segments.forEach((segment, index) => {
    vertices.set(segment.startKey, segment.start)
    vertices.set(segment.endKey, segment.end)
    adjacency.set(segment.startKey, [...(adjacency.get(segment.startKey) ?? []), index])
    adjacency.set(segment.endKey, [...(adjacency.get(segment.endKey) ?? []), index])
  })

  const hasSimpleLoopDegrees = Array.from(adjacency.values()).every((indices) => indices.length === 2)
  if (!hasSimpleLoopDegrees || vertices.size < 3) return null

  const startKey = Array.from(vertices.keys()).sort((left, right) => {
    const leftPoint = vertices.get(left)!
    const rightPoint = vertices.get(right)!
    return leftPoint.x - rightPoint.x || leftPoint.y - rightPoint.y
  })[0]

  const points: Array<{ x: number; y: number }> = []
  const used = new Set<number>()
  let currentKey = startKey

  for (let guard = 0; guard < segments.length; guard += 1) {
    const currentPoint = vertices.get(currentKey)
    if (!currentPoint) return null
    points.push(currentPoint)
    const nextSegmentIndex = (adjacency.get(currentKey) ?? []).find((index) => !used.has(index))
    if (nextSegmentIndex === undefined) return null
    used.add(nextSegmentIndex)
    const segment = segments[nextSegmentIndex]
    currentKey = segment.startKey === currentKey ? segment.endKey : segment.startKey
  }

  if (currentKey !== startKey || used.size !== segments.length) return null
  const area = polygonArea(points)
  if (Math.abs(area) < 0.001) return null
  return area < 0 ? [...points].reverse() : points
}

function dependencyWallIds(item: VestaItem): string[] {
  const dependency = asRecord(item.dependency)
  const ids =
    item.source_wall_ids ??
    item.bounded_by_wall_ids ??
    item.wall_ids ??
    dependency.wall_ids ??
    dependency.source_wall_ids
  return Array.isArray(ids) ? ids.map((id) => String(id)).filter(Boolean) : []
}

function isWallContourDependent(item: VestaItem, roof = false): boolean {
  const dependency = asRecord(item.dependency)
  const dependencyType = String(dependency.type || item.dependency_type || '').toLowerCase()
  const source = String(item.generated_from || item.source || '').toLowerCase()
  return (
    source === 'walls' ||
    dependencyType === 'wall_contour' ||
    dependencyType === 'wall_footprint' ||
    (roof && dependencyType === 'top_wall_contour') ||
    dependencyWallIds(item).length > 0
  )
}

function wallsForDependentItem(item: VestaItem, walls: VestaItem[]): VestaItem[] {
  const ids = dependencyWallIds(item)
  if (ids.length) {
    const idSet = new Set(ids)
    return walls.filter((wall) => idSet.has(String(wall.id || '')))
  }
  const levelId = normalizeLevelId(item.base_level_id ?? item.level_id ?? 'level_0')
  return walls.filter((wall) => normalizeLevelId(wall.base_level_id ?? wall.level_id ?? 'level_0') === levelId)
}

function createDependencyGraph(): DependencyGraph {
  return { nodes: new Map<NodeId, DependencyNode>(), edges: [] }
}

function nodeTypeForKind(kind: string): DependencyNodeType {
  const normalized = String(kind || '').toLowerCase()
  if (normalized === 'families' || normalized === 'family') return 'family'
  if (normalized === 'types' || normalized === 'type') return 'type'
  if (normalized === 'levels' || normalized === 'level') return 'level'
  if (normalized === 'walls' || normalized === 'wall') return 'wall'
  if (normalized === 'doors' || normalized === 'door') return 'door'
  if (normalized === 'windows' || normalized === 'window') return 'window'
  if (normalized === 'floors' || normalized === 'floor') return 'floor'
  if (normalized === 'slabs' || normalized === 'slab') return 'slab'
  if (normalized === 'ceilings' || normalized === 'ceiling') return 'ceiling'
  if (normalized === 'stairs' || normalized === 'stair') return 'stair'
  if (normalized === 'roofs' || normalized === 'roof') return 'roof'
  return 'unknown'
}

function ensureGraphNode(graph: DependencyGraph, id: unknown, type: DependencyNodeType): DependencyNode | null {
  const nodeId = String(id || '').trim()
  if (!nodeId) return null
  const existing = graph.nodes.get(nodeId)
  if (existing) {
    if (existing.type === 'unknown' && type !== 'unknown') existing.type = type
    return existing
  }
  const node: DependencyNode = { id: nodeId, type, dependsOn: [], dependents: [], dirty: false }
  graph.nodes.set(nodeId, node)
  return node
}

function addGraphDependency(graph: DependencyGraph, nodeId: unknown, dependsOnId: unknown, relation: string): void {
  const dependent = ensureGraphNode(graph, nodeId, 'unknown')
  const dependency = ensureGraphNode(graph, dependsOnId, 'unknown')
  if (!dependent || !dependency || dependent.id === dependency.id) return
  if (!dependent.dependsOn.includes(dependency.id)) dependent.dependsOn.push(dependency.id)
  if (!dependency.dependents.includes(dependent.id)) dependency.dependents.push(dependent.id)
  if (!graph.edges.some((edge) => edge.from === dependency.id && edge.to === dependent.id && edge.relation === relation)) {
    graph.edges.push({ from: dependency.id, to: dependent.id, relation })
  }
}

function elementIds(items: VestaItem[] = []): string[] {
  return items.map((item) => String(item.id || '')).filter(Boolean)
}

function itemById(items: VestaItem[] = []): Map<string, VestaItem> {
  const byId = new Map<string, VestaItem>()
  items.forEach((item) => {
    const id = String(item.id || '')
    if (id) byId.set(id, item)
  })
  return byId
}

function itemLevelDependencies(item: VestaItem): string[] {
  return Array.from(
    new Set(
      [
        item.level_id,
        item.base_level_id,
        item.top_level_id,
        item.associated_level_id,
        item.parameters?.level,
      ]
        .map((id) => String(id || '').trim())
        .filter(Boolean)
    )
  )
}

function itemTypeDependencies(item: VestaItem): string[] {
  const typeId = itemTypeId(item)
  return typeId ? [typeId] : []
}

function collectVestaConstraints(snapshot: Partial<VestaParametricSnapshot>): VestaConstraint[] {
  const collected: VestaConstraint[] = []
  ;(snapshot.constraints ?? []).forEach((constraint) => {
    if (constraint && typeof constraint === 'object') collected.push(constraint)
  })

  const buckets = [
    ...(snapshot.walls ?? []),
    ...(snapshot.doors ?? []),
    ...(snapshot.windows ?? []),
    ...(snapshot.floors ?? []),
    ...(snapshot.slabs ?? []),
    ...(snapshot.ceilings ?? []),
    ...(snapshot.stairs ?? []),
    ...(snapshot.roofs ?? []),
  ]

  buckets.forEach((item) => {
    const itemId = String(item.id || '').trim()
    if (!itemId || !Array.isArray(item.constraints)) return
    item.constraints.forEach((constraint: unknown, index: number) => {
      if (!constraint || typeof constraint !== 'object' || Array.isArray(constraint)) return
      const typed = constraint as VestaConstraint
      if (!typed.type) return
      const type = constraintType(typed.type)
      collected.push({
        ...typed,
        id: typed.id ?? `${itemId}_CONSTRAINT_${index + 1}`,
        targetId: typed.targetId ?? typed.wall_id_2 ?? (type === 'lock' ? itemId : undefined),
        wall_id: typed.wall_id ?? (type === 'lock' ? itemId : undefined),
      })
    })
  })

  const seen = new Set<string>()
  return collected.filter((constraint, index) => {
    const { sourceId, targetId } = constraintIds(constraint)
    const key =
      constraint.id ||
      `${constraintType(constraint.type)}:${sourceId}:${targetId}:${constraint.wall_id || ''}:${index}`
    if (seen.has(key)) return false
    seen.add(key)
    return true
  })
}

export function buildDependencyGraph(snapshot: Partial<VestaParametricSnapshot>): DependencyGraph {
  const graph = createDependencyGraph()

  ;(snapshot.families ?? []).forEach((family) => ensureGraphNode(graph, family.id, 'family'))
  ;(snapshot.types ?? []).forEach((type) => {
    ensureGraphNode(graph, type.id, 'type')
    const familyId = String(type.familyId ?? type.family_id ?? '').trim()
    if (familyId) addGraphDependency(graph, type.id, familyId, 'type_of_family')
  })
  ;(snapshot.levels ?? []).forEach((level) => ensureGraphNode(graph, level.id ?? level.level_id, 'level'))
  ;(snapshot.walls ?? []).forEach((wall) => {
    ensureGraphNode(graph, wall.id, 'wall')
    itemTypeDependencies(wall).forEach((typeId) => addGraphDependency(graph, wall.id, typeId, 'typed_by'))
    itemLevelDependencies(wall).forEach((levelId) => addGraphDependency(graph, wall.id, normalizeLevelId(levelId), 'level_host'))
  })
  ;(snapshot.doors ?? []).forEach((door) => {
    ensureGraphNode(graph, door.id, 'door')
    itemTypeDependencies(door).forEach((typeId) => addGraphDependency(graph, door.id, typeId, 'typed_by'))
    const hostId = openingHostId(door)
    if (hostId) addGraphDependency(graph, door.id, hostId, 'hosted_by_wall')
  })
  ;(snapshot.windows ?? []).forEach((windowItem) => {
    ensureGraphNode(graph, windowItem.id, 'window')
    itemTypeDependencies(windowItem).forEach((typeId) => addGraphDependency(graph, windowItem.id, typeId, 'typed_by'))
    const hostId = openingHostId(windowItem)
    if (hostId) addGraphDependency(graph, windowItem.id, hostId, 'hosted_by_wall')
  })
  ;(snapshot.floors ?? []).forEach((floor) => {
    ensureGraphNode(graph, floor.id, 'floor')
    itemTypeDependencies(floor).forEach((typeId) => addGraphDependency(graph, floor.id, typeId, 'typed_by'))
    dependencyWallIds(floor).forEach((wallId) => addGraphDependency(graph, floor.id, wallId, 'bounded_by_wall_contour'))
    itemLevelDependencies(floor).forEach((levelId) => addGraphDependency(graph, floor.id, normalizeLevelId(levelId), 'level_host'))
  })
  ;(snapshot.slabs ?? []).forEach((slab) => {
    const kind = String(slab.element_kind || slab.predefined_type || '').toLowerCase() === 'floor' ? 'floor' : 'slab'
    ensureGraphNode(graph, slab.id, kind)
    itemTypeDependencies(slab).forEach((typeId) => addGraphDependency(graph, slab.id, typeId, 'typed_by'))
    dependencyWallIds(slab).forEach((wallId) => addGraphDependency(graph, slab.id, wallId, 'bounded_by_wall_contour'))
    itemLevelDependencies(slab).forEach((levelId) => addGraphDependency(graph, slab.id, normalizeLevelId(levelId), 'level_host'))
  })
  ;(snapshot.ceilings ?? []).forEach((ceiling) => {
    ensureGraphNode(graph, ceiling.id, 'ceiling')
    itemTypeDependencies(ceiling).forEach((typeId) => addGraphDependency(graph, ceiling.id, typeId, 'typed_by'))
    itemLevelDependencies(ceiling).forEach((levelId) => addGraphDependency(graph, ceiling.id, normalizeLevelId(levelId), 'level_host'))
  })
  ;(snapshot.stairs ?? []).forEach((stair) => {
    ensureGraphNode(graph, stair.id, 'stair')
    itemTypeDependencies(stair).forEach((typeId) => addGraphDependency(graph, stair.id, typeId, 'typed_by'))
    itemLevelDependencies(stair).forEach((levelId) => addGraphDependency(graph, stair.id, normalizeLevelId(levelId), 'level_span'))
  })
  ;(snapshot.roofs ?? []).forEach((roof) => {
    ensureGraphNode(graph, roof.id, 'roof')
    itemTypeDependencies(roof).forEach((typeId) => addGraphDependency(graph, roof.id, typeId, 'typed_by'))
    dependencyWallIds(roof).forEach((wallId) => addGraphDependency(graph, roof.id, wallId, 'caps_wall_contour'))
    itemLevelDependencies(roof).forEach((levelId) => addGraphDependency(graph, roof.id, normalizeLevelId(levelId), 'level_host'))
  })

  collectVestaConstraints(snapshot).forEach((constraint) => {
    const type = constraintType(constraint.type)
    const { sourceId, targetId } = constraintIds(constraint)
    const lockedId = String((constraint.wall_id ?? constraint.params?.wall_id ?? targetId) || sourceId || '').trim()
    if (type === 'lock') {
      if (lockedId) ensureGraphNode(graph, lockedId, graph.nodes.get(lockedId)?.type ?? 'unknown')
      return
    }
    if (sourceId && targetId && sourceId !== targetId) {
      addGraphDependency(graph, targetId, sourceId, `constraint:${type}`)
    }
  })

  return graph
}

function dependencyTypePriority(type: DependencyNodeType): number {
  if (type === 'family') return 0
  if (type === 'type' || type === 'level') return 1
  if (type === 'wall') return 2
  if (type === 'door' || type === 'window') return 3
  if (type === 'floor' || type === 'slab' || type === 'ceiling' || type === 'stair') return 4
  if (type === 'roof') return 5
  return 9
}

function sortNodeIds(graph: DependencyGraph, ids: string[]): string[] {
  return [...ids].sort((left, right) => {
    const leftType = graph.nodes.get(left)?.type ?? 'unknown'
    const rightType = graph.nodes.get(right)?.type ?? 'unknown'
    return dependencyTypePriority(leftType) - dependencyTypePriority(rightType) || left.localeCompare(right)
  })
}

export function topologicalSort(graph: DependencyGraph): string[] {
  const cycle = detectCycle(graph)
  if (cycle.hasCycle) {
    return []
  }

  const inDegree = new Map<string, number>()
  graph.nodes.forEach((_, nodeId) => inDegree.set(nodeId, 0))
  graph.edges.forEach((edge) => {
    inDegree.set(edge.to, (inDegree.get(edge.to) ?? 0) + 1)
    if (!inDegree.has(edge.from)) inDegree.set(edge.from, 0)
  })

  const queue = sortNodeIds(
    graph,
    Array.from(inDegree.entries())
      .filter(([, degree]) => degree === 0)
      .map(([nodeId]) => nodeId)
  )
  const ordered: string[] = []

  while (queue.length) {
    const nodeId = queue.shift()
    if (!nodeId) continue
    ordered.push(nodeId)

    const dependents = sortNodeIds(graph, graph.nodes.get(nodeId)?.dependents ?? [])
    dependents.forEach((dependentId) => {
      const nextDegree = Math.max(0, (inDegree.get(dependentId) ?? 0) - 1)
      inDegree.set(dependentId, nextDegree)
      if (nextDegree === 0) {
        queue.push(dependentId)
        queue.sort((left, right) => {
          const leftType = graph.nodes.get(left)?.type ?? 'unknown'
          const rightType = graph.nodes.get(right)?.type ?? 'unknown'
          return dependencyTypePriority(leftType) - dependencyTypePriority(rightType) || left.localeCompare(right)
        })
      }
    })
  }

  return ordered.length === graph.nodes.size ? ordered : []
}

export function detectCycle(graph: DependencyGraph): CycleDetectionResult {
  const visiting = new Set<string>()
  const visited = new Set<string>()
  const stack: string[] = []

  const visit = (nodeId: string): string[] | null => {
    if (visiting.has(nodeId)) {
      const startIndex = stack.indexOf(nodeId)
      return [...stack.slice(Math.max(0, startIndex)), nodeId]
    }
    if (visited.has(nodeId)) {
      return null
    }

    visiting.add(nodeId)
    stack.push(nodeId)
    const dependents = graph.nodes.get(nodeId)?.dependents ?? []
    for (const dependentId of dependents) {
      const cycle = visit(dependentId)
      if (cycle) return cycle
    }
    stack.pop()
    visiting.delete(nodeId)
    visited.add(nodeId)
    return null
  }

  for (const nodeId of sortNodeIds(graph, Array.from(graph.nodes.keys()))) {
    const cycle = visit(nodeId)
    if (cycle) {
      return { hasCycle: true, cycle }
    }
  }

  return { hasCycle: false, cycle: [] }
}

function validateFinitePoint(value: unknown): boolean {
  if (Array.isArray(value)) {
    return value.length >= 2 && Number.isFinite(Number(value[0])) && Number.isFinite(Number(value[1]))
  }
  if (value && typeof value === 'object') {
    const record = value as Record<string, unknown>
    return Number.isFinite(Number(record.x)) && Number.isFinite(Number(record.y))
  }
  return false
}

function validatePolygon(value: unknown): boolean {
  if (!Array.isArray(value) || value.length < 3) return false
  const points = value
    .map((point) =>
      Array.isArray(point)
        ? { x: safeNumber(point[0], Number.NaN), y: safeNumber(point[1], Number.NaN) }
        : { x: safeNumber(point?.x, Number.NaN), y: safeNumber(point?.y, Number.NaN) }
    )
    .filter((point) => Number.isFinite(point.x) && Number.isFinite(point.y))
  return points.length >= 3 && Math.abs(polygonArea(points)) > 0.0001
}

export function validateModel(snapshot: Partial<VestaParametricSnapshot>, graph = buildDependencyGraph(snapshot)): ModelValidationResult {
  const errors: string[] = []
  const warnings: string[] = []
  const cycle = detectCycle(graph)
  if (cycle.hasCycle) {
    errors.push(`dependency cycle detected: ${cycle.cycle.join(' -> ')}`)
  }

  const wallIds = new Set(elementIds(snapshot.walls ?? []))
  const levelIds = new Set((snapshot.levels ?? []).map((level) => normalizeLevelId(level.id ?? level.level_id)))
  if (!levelIds.size) {
    warnings.push('model has no explicit BIM levels')
  }

  graph.edges.forEach((edge) => {
    if (!graph.nodes.has(edge.from)) {
      errors.push(`missing dependency node ${edge.from} for ${edge.to}`)
    }
    if (!graph.nodes.has(edge.to)) {
      errors.push(`missing dependent node ${edge.to} for ${edge.from}`)
    }
  })

  ;(snapshot.walls ?? []).forEach((wall) => {
    const id = String(wall.id || '')
    const length = wallLength(wall)
    if (!id) errors.push('wall without id')
    if (!Number.isFinite(length) || length <= 0.001) errors.push(`wall ${id || '<unknown>'} has invalid geometry`)
    if (safeNumber(wall.thickness_m ?? wall.thickness, 0.15) <= 0) errors.push(`wall ${id || '<unknown>'} has invalid thickness`)
  })

  ;[...(snapshot.doors ?? []), ...(snapshot.windows ?? [])].forEach((opening) => {
    const id = String(opening.id || '')
    const hostId = openingHostId(opening)
    if (!id) errors.push('opening without id')
    if (!hostId || !wallIds.has(hostId)) errors.push(`opening ${id || '<unknown>'} is orphaned`)
    if (!Number.isFinite(safeNumber(opening.offset_m ?? opening.offset, Number.NaN))) {
      errors.push(`opening ${id || '<unknown>'} has invalid offset`)
    }
  })

  ;[...(snapshot.floors ?? []), ...(snapshot.slabs ?? [])].forEach((surface) => {
    const id = String(surface.id || '')
    if (!id) errors.push('surface without id')
    if (!validatePolygon(surface.polygon)) errors.push(`surface ${id || '<unknown>'} has invalid polygon`)
    dependencyWallIds(surface).forEach((wallId) => {
      if (!wallIds.has(wallId)) errors.push(`surface ${id || '<unknown>'} depends on missing wall ${wallId}`)
    })
  })

  ;(snapshot.roofs ?? []).forEach((roof) => {
    const id = String(roof.id || '')
    if (!id) errors.push('roof without id')
    if (!validatePolygon(roof.footprint ?? roof.polygon)) errors.push(`roof ${id || '<unknown>'} has invalid footprint`)
    dependencyWallIds(roof).forEach((wallId) => {
      if (!wallIds.has(wallId)) errors.push(`roof ${id || '<unknown>'} depends on missing wall ${wallId}`)
    })
  })

  ;(snapshot.stairs ?? []).forEach((stair) => {
    const id = String(stair.id || '')
    if (!id) errors.push('stair without id')
    if (String(stair.base_level_id || '') && !levelIds.has(normalizeLevelId(stair.base_level_id))) {
      errors.push(`stair ${id || '<unknown>'} has missing base level ${stair.base_level_id}`)
    }
    if (String(stair.top_level_id || '') && !levelIds.has(normalizeLevelId(stair.top_level_id))) {
      errors.push(`stair ${id || '<unknown>'} has missing top level ${stair.top_level_id}`)
    }
  })

  ;(snapshot.ceilings ?? []).forEach((ceiling) => {
    if (!validatePolygon(ceiling.polygon)) {
      errors.push(`ceiling ${String(ceiling.id || '<unknown>')} has invalid polygon`)
    }
  })

  ;(snapshot.guides ?? []).forEach((guide) => {
    if (guide.start !== undefined && !validateFinitePoint(guide.start)) warnings.push(`guide ${String(guide.id || '<unknown>')} has invalid start`)
    if (guide.end !== undefined && !validateFinitePoint(guide.end)) warnings.push(`guide ${String(guide.id || '<unknown>')} has invalid end`)
  })

  return { valid: errors.length === 0, errors, warnings }
}

function collectDependentNodeIds(graph: DependencyGraph, nodeId: string): string[] {
  const visited = new Set<string>()
  const dependents: string[] = []
  const queue = [...(graph.nodes.get(nodeId)?.dependents ?? [])]
  while (queue.length) {
    const currentId = queue.shift()
    if (!currentId || visited.has(currentId) || currentId === nodeId) continue
    visited.add(currentId)
    dependents.push(currentId)
    queue.push(...(graph.nodes.get(currentId)?.dependents ?? []))
  }
  return dependents
}

function markGraphDirty(graph: DependencyGraph, ids: Iterable<string>): string[] {
  const dirtyIds: string[] = []
  for (const id of ids) {
    const node = graph.nodes.get(id)
    if (!node) continue
    node.dirty = true
    dirtyIds.push(id)
  }
  return dirtyIds
}

function cloneSnapshot<T extends Partial<VestaParametricSnapshot>>(snapshot: T): T {
  return {
    ...snapshot,
    levels: [...(snapshot.levels ?? [])],
    walls: [...(snapshot.walls ?? [])],
    doors: [...(snapshot.doors ?? [])],
    windows: [...(snapshot.windows ?? [])],
    floors: [...(snapshot.floors ?? [])],
    slabs: [...(snapshot.slabs ?? [])],
    ceilings: [...(snapshot.ceilings ?? [])],
    stairs: [...(snapshot.stairs ?? [])],
    roofs: [...(snapshot.roofs ?? [])],
    families: [...(snapshot.families ?? [])],
    types: [...(snapshot.types ?? [])],
  } as T
}

function mergeDirtyItems(
  baseItems: VestaItem[] = [],
  normalizedItems: VestaItem[] = [],
  dirtyIds: Set<string>,
  userActionNodeId?: string,
  skipInstanceOverrides = false
): VestaItem[] {
  const normalizedById = itemById(normalizedItems)
  return baseItems.map((item) => {
    const id = String(item.id || '')
    if (!dirtyIds.has(id)) return item
    if (!canAutoUpdateElement(item, userActionNodeId)) return item
    if (skipInstanceOverrides && hasInstanceParamOverrides(item)) return item
    return normalizedById.get(id) ?? item
  })
}

function mergeWallOpenings(walls: VestaItem[] = [], doors: VestaItem[] = [], windows: VestaItem[] = []): VestaItem[] {
  const openingsByWall = new Map<string, VestaItem[]>()
  ;[...doors, ...windows].forEach((opening) => {
    const wallId = openingHostId(opening)
    if (!wallId) return
    openingsByWall.set(wallId, [...(openingsByWall.get(wallId) ?? []), opening])
  })
  return walls.map((wall) => ({
    ...wall,
    openings: openingsByWall.get(String(wall.id || '')) ?? [],
  }))
}

function removeDirtyDependents(snapshot: VestaParametricSnapshot, deletedIds: Set<string>): VestaParametricSnapshot {
  const keep = (item: VestaItem) => !deletedIds.has(String(item.id || ''))
  return {
    ...snapshot,
    doors: (snapshot.doors ?? []).filter(keep),
    windows: (snapshot.windows ?? []).filter(keep),
    openings: Array.isArray(snapshot.openings) ? snapshot.openings.filter(keep) : snapshot.openings,
    floors: (snapshot.floors ?? []).filter(keep),
    slabs: (snapshot.slabs ?? []).filter(keep),
    roofs: (snapshot.roofs ?? []).filter(keep),
  }
}

export interface UpdateModelOptions {
  graph?: DependencyGraph
  event?: VestaBimEvent
  eventBus?: VestaBimEventBus
}

export interface UpdateModelResult<T extends VestaParametricSnapshot = VestaParametricSnapshot> {
  snapshot: T
  graph: DependencyGraph
  updatedNodeIds: string[]
  dirtyNodeIds: string[]
  deletedNodeIds: string[]
  updateOrder: string[]
  cycle: CycleDetectionResult
  validation: ModelValidationResult
  events: VestaBimEvent[]
}

export function updateModelFrom<T extends VestaParametricSnapshot>(
  snapshot: T,
  nodeId: string,
  options: UpdateModelOptions = {}
): UpdateModelResult<T> {
  const eventBus = options.eventBus ?? createVestaBimEventBus()
  const graph = options.graph ?? buildDependencyGraph(snapshot)
  const sourceId = String(nodeId || '').trim()
  const emittedBefore = eventBus.emitted.length
  const cycle = detectCycle(graph)
  if (cycle.hasCycle) {
    const message = `Dependency graph cycle detected: ${cycle.cycle.join(' -> ')}`
    console.error(message)
    return {
      snapshot,
      graph,
      updatedNodeIds: [],
      dirtyNodeIds: [],
      deletedNodeIds: [],
      updateOrder: [],
      cycle,
      validation: validateModel(snapshot, graph),
      events: eventBus.emitted.slice(emittedBefore),
    }
  }

  const topologicalOrder = topologicalSort(graph)
  const dependentSet = new Set(collectDependentNodeIds(graph, sourceId))
  const dependentIds = topologicalOrder.filter((id) => dependentSet.has(id))
  const dirtyIds = new Set<string>([sourceId, ...dependentIds])
  const deletedNodeIds: string[] = []

  if (options.event) {
    eventBus.emit(options.event.event, options.event.payload)
  }

  if (options.event?.event === 'OPENING_ADDED') {
    const openingId = String(options.event.payload.openingId || options.event.payload.id || sourceId)
    const wallId = String(options.event.payload.wallId || options.event.payload.wall_id || '')
    dirtyIds.add(openingId)
    if (wallId) dirtyIds.add(wallId)
  }

  const dirtyOrder = topologicalOrder.filter((id) => dirtyIds.has(id))
  const dirtyNodeIds = markGraphDirty(graph, dirtyOrder.length ? dirtyOrder : dirtyIds)
  let next = cloneSnapshot(snapshot)
  if (options.event?.event === 'WALL_UPDATED' && sourceId) {
    next.walls = (next.walls ?? []).map((wall) =>
      String(wall.id || '') === sourceId ? { ...wall, auto: false } : wall
    )
  }

  if (options.event?.event === 'WALL_DELETED') {
    const idsToDelete = dependentIds.filter((id) => {
      const type = graph.nodes.get(id)?.type
      return type === 'door' || type === 'window' || type === 'floor' || type === 'slab' || type === 'roof'
    })
    idsToDelete.forEach((id) => {
      const node = graph.nodes.get(id)
      if (node) {
        node.deleted = true
        node.dirty = true
      }
      deletedNodeIds.push(id)
    })
    next = removeDirtyDependents(next, new Set(idsToDelete)) as T
  }

  const normalized = normalizeVestaParametricSnapshot(next, { userActionNodeId: sourceId })
  const dirty = new Set(dirtyIds)
  const skipInstanceOverrides =
    options.event?.event === 'TYPE_UPDATED' ||
    options.event?.event === 'FAMILY_UPDATED' ||
    graph.nodes.get(sourceId)?.type === 'type' ||
    graph.nodes.get(sourceId)?.type === 'family'
  const nextSnapshot = {
    ...normalized,
    walls: mergeDirtyItems(next.walls ?? [], normalized.walls ?? [], dirty, sourceId, skipInstanceOverrides),
    doors: mergeDirtyItems(next.doors ?? [], normalized.doors ?? [], dirty, sourceId, skipInstanceOverrides),
    windows: mergeDirtyItems(next.windows ?? [], normalized.windows ?? [], dirty, sourceId, skipInstanceOverrides),
    floors: mergeDirtyItems(next.floors ?? [], normalized.floors ?? [], dirty, sourceId, skipInstanceOverrides),
    slabs: mergeDirtyItems(next.slabs ?? [], normalized.slabs ?? [], dirty, sourceId, skipInstanceOverrides),
    ceilings: mergeDirtyItems(next.ceilings ?? [], normalized.ceilings ?? [], dirty, sourceId, skipInstanceOverrides),
    stairs: mergeDirtyItems(next.stairs ?? [], normalized.stairs ?? [], dirty, sourceId, skipInstanceOverrides),
    roofs: mergeDirtyItems(next.roofs ?? [], normalized.roofs ?? [], dirty, sourceId, skipInstanceOverrides),
  } as T
  nextSnapshot.walls = mergeWallOpenings(nextSnapshot.walls ?? [], nextSnapshot.doors ?? [], nextSnapshot.windows ?? [])

  ;[...(nextSnapshot.floors ?? []), ...(nextSnapshot.slabs ?? [])].forEach((floor) => {
    const floorId = String(floor.id || '')
    if (dirty.has(floorId)) {
      eventBus.emit('FLOOR_RECALCULATED', { floorId, sourceNodeId: sourceId })
    }
  })

  const updatedNodeIds = dirtyNodeIds.filter((id) => !deletedNodeIds.includes(id) && id !== sourceId)

  const finalGraph = buildDependencyGraph(nextSnapshot)
  deletedNodeIds.forEach((id) => {
    const node = finalGraph.nodes.get(id)
    if (node) node.deleted = true
  })
  const validation = validateModel(nextSnapshot, finalGraph)
  if (!validation.valid) {
    console.error(`Invalid BIM model after update from ${sourceId}: ${validation.errors.join('; ')}`)
  }

  return {
    snapshot: nextSnapshot,
    graph: finalGraph,
    updatedNodeIds,
    dirtyNodeIds,
    deletedNodeIds,
    updateOrder: dirtyNodeIds,
    cycle,
    validation,
    events: eventBus.emitted.slice(emittedBefore),
  }
}

function vestaModelInstances(snapshot: Partial<VestaParametricSnapshot>): VestaItem[] {
  return [
    ...(snapshot.walls ?? []),
    ...(snapshot.doors ?? []),
    ...(snapshot.windows ?? []),
    ...(snapshot.floors ?? []),
    ...(snapshot.slabs ?? []),
    ...(snapshot.ceilings ?? []),
    ...(snapshot.stairs ?? []),
    ...(snapshot.roofs ?? []),
  ]
}

function normalizeTypeParameterPatch(parameters: Record<string, unknown> = {}): Record<string, unknown> {
  const patch: Record<string, unknown> = {}
  Object.entries(parameters).forEach(([key, value]) => {
    const canonical = normalizeParamAlias(key)
    if (canonical === 'width') {
      patch.width = value
      return
    }
    if (canonical === 'height') {
      patch.height = value
      return
    }
    if (canonical === 'thickness') {
      patch.thickness = value
      return
    }
    if (canonical === 'offset') {
      patch.offset = value
      return
    }
    if (canonical === 'level') {
      patch.level = value
      return
    }
    patch[key] = value
  })
  return patch
}

function typePatchAliases(parameters: Record<string, unknown>): string[] {
  return Array.from(
    new Set(
      Object.keys(parameters).flatMap((key) => {
        const canonical = normalizeParamAlias(key)
        if (canonical === 'width') return ['width', 'width_m']
        if (canonical === 'height') return ['height', 'height_m']
        if (canonical === 'thickness') return ['thickness', 'thickness_m']
        if (canonical === 'offset') return ['offset', 'offset_m']
        if (canonical === 'level') return ['level', 'level_id']
        return [key, canonical]
      })
    )
  )
}

export interface UpdateVestaTypeOptions extends UpdateModelOptions {
  familyId?: string
  family_id?: string
  category?: VestaFamilyCategory
  name?: string
}

export interface VestaTypePropagationResult<T extends VestaParametricSnapshot = VestaParametricSnapshot>
  extends UpdateModelResult<T> {
  typeId: string
  propagatedInstanceIds: string[]
  skippedOverrideInstanceIds: string[]
  constrainedInstanceIds: string[]
}

export function updateVestaTypeAndPropagate<T extends VestaParametricSnapshot>(
  snapshot: T,
  typeId: string,
  parameters: Record<string, unknown>,
  options: UpdateVestaTypeOptions = {}
): VestaTypePropagationResult<T> {
  const normalizedTypeId = String(typeId || '').trim()
  const patch = normalizeTypeParameterPatch(parameters)
  const base = normalizeVestaParametricSnapshot(snapshot)
  const baseTypeContext = buildVestaTypeContext(base)
  const typedInstances = vestaModelInstances(base).filter((item) => itemTypeId(item) === normalizedTypeId)
  const patchAliases = typePatchAliases(patch)
  const skippedOverrideInstanceIds = typedInstances
    .filter((item) => hasInstanceParamOverrides(item))
    .map((item) => String(item.id || ''))
    .filter(Boolean)
  const constrainedInstanceIds = typedInstances
    .filter((item) =>
      itemParametricConstraints(item, baseTypeContext).some((constraint) =>
        patchAliases.some((alias) => constraintParamValue(item, constraint, [alias]) !== undefined)
      )
    )
    .map((item) => String(item.id || ''))
    .filter(Boolean)
  const existingTypes = base.types ?? []
  const hasExistingType = existingTypes.some((type) => String(type.id || '') === normalizedTypeId)
  const nextTypes = hasExistingType
    ? existingTypes.map((type) =>
        String(type.id || '') === normalizedTypeId
          ? {
              ...type,
              name: options.name ?? type.name ?? normalizedTypeId,
              parameters: {
                ...asRecord(type.parameters),
                ...patch,
              },
            }
          : type
      )
    : [
        ...existingTypes,
        {
          id: normalizedTypeId,
          familyId: String(options.familyId ?? options.family_id ?? '').trim(),
          family_id: String(options.familyId ?? options.family_id ?? '').trim(),
          category: options.category,
          name: options.name ?? normalizedTypeId,
          parameters: patch,
        },
      ]
  const nextSnapshot = {
    ...base,
    types: nextTypes,
  } as T
  const result = updateModelFrom(nextSnapshot, normalizedTypeId, {
    graph: options.graph ?? buildDependencyGraph(base),
    event: {
      event: 'TYPE_UPDATED',
      payload: { typeId: normalizedTypeId, parameters: patch },
    },
    eventBus: options.eventBus,
  })
  const skipped = new Set(skippedOverrideInstanceIds)
  const constrained = new Set(constrainedInstanceIds)
  const propagatedInstanceIds = typedInstances
    .map((item) => String(item.id || ''))
    .filter((id) => id && result.dirtyNodeIds.includes(id) && !skipped.has(id) && !constrained.has(id))

  return {
    ...result,
    typeId: normalizedTypeId,
    propagatedInstanceIds,
    skippedOverrideInstanceIds,
    constrainedInstanceIds,
  }
}

export interface VestaTypeBatchUpdate {
  typeId: string
  parameters: Record<string, unknown>
  options?: UpdateVestaTypeOptions
}

export interface VestaTypeBatchResult<T extends VestaParametricSnapshot = VestaParametricSnapshot>
  extends UpdateModelResult<T> {
  typeIds: string[]
  groupedUpdateCount: number
  propagatedInstanceIds: string[]
  skippedOverrideInstanceIds: string[]
  constrainedInstanceIds: string[]
  results: VestaTypePropagationResult<T>[]
}

export function batchUpdateVestaTypes<T extends VestaParametricSnapshot>(
  snapshot: T,
  updates: VestaTypeBatchUpdate[],
  options: UpdateModelOptions = {}
): VestaTypeBatchResult<T> {
  const grouped = new Map<string, VestaTypeBatchUpdate>()
  updates.forEach((update) => {
    const typeId = String(update.typeId || '').trim()
    if (!typeId) return
    const existing = grouped.get(typeId)
    grouped.set(typeId, {
      typeId,
      parameters: {
        ...(existing?.parameters ?? {}),
        ...update.parameters,
      },
      options: {
        ...(existing?.options ?? {}),
        ...(update.options ?? {}),
      },
    })
  })

  if (!grouped.size) {
    const graph = options.graph ?? buildDependencyGraph(snapshot)
    return {
      snapshot,
      graph,
      updatedNodeIds: [],
      dirtyNodeIds: [],
      deletedNodeIds: [],
      updateOrder: [],
      cycle: detectCycle(graph),
      validation: validateModel(snapshot, graph),
      events: [],
      typeIds: [],
      groupedUpdateCount: 0,
      propagatedInstanceIds: [],
      skippedOverrideInstanceIds: [],
      constrainedInstanceIds: [],
      results: [],
    }
  }

  let current = snapshot
  const results: VestaTypePropagationResult<T>[] = []
  grouped.forEach((update) => {
    const result = updateVestaTypeAndPropagate(current, update.typeId, update.parameters, {
      ...(update.options ?? {}),
      eventBus: update.options?.eventBus ?? options.eventBus,
    })
    current = result.snapshot
    results.push(result)
  })

  const last = results[results.length - 1]
  const unique = (values: string[]) => Array.from(new Set(values.filter(Boolean)))
  return {
    ...last,
    snapshot: current,
    typeIds: Array.from(grouped.keys()),
    groupedUpdateCount: grouped.size,
    propagatedInstanceIds: unique(results.flatMap((result) => result.propagatedInstanceIds)),
    skippedOverrideInstanceIds: unique(results.flatMap((result) => result.skippedOverrideInstanceIds)),
    constrainedInstanceIds: unique(results.flatMap((result) => result.constrainedInstanceIds)),
    dirtyNodeIds: unique(results.flatMap((result) => result.dirtyNodeIds)),
    updatedNodeIds: unique(results.flatMap((result) => result.updatedNodeIds)),
    deletedNodeIds: unique(results.flatMap((result) => result.deletedNodeIds)),
    updateOrder: unique(results.flatMap((result) => result.updateOrder)),
    events: results.flatMap((result) => result.events),
    results,
  }
}

export interface VestaTypeUpdateBatcher<T extends VestaParametricSnapshot = VestaParametricSnapshot> {
  schedule: (
    typeId: string,
    parameters: Record<string, unknown>,
    options?: UpdateVestaTypeOptions
  ) => Promise<VestaTypeBatchResult<T>>
  flush: () => VestaTypeBatchResult<T> | null
  snapshot: () => T
  dispose: () => void
}

export function createVestaTypeUpdateBatcher<T extends VestaParametricSnapshot>(
  snapshot: T,
  options: {
    debounceMs?: number
    eventBus?: VestaBimEventBus
    onFlush?: (result: VestaTypeBatchResult<T>) => void
  } = {}
): VestaTypeUpdateBatcher<T> {
  let current = snapshot
  let timer: ReturnType<typeof setTimeout> | null = null
  let pending: VestaTypeBatchUpdate[] = []
  let waiters: Array<(result: VestaTypeBatchResult<T>) => void> = []
  const debounceMs = Math.max(0, safeNumber(options.debounceMs, 16))

  const flush = (): VestaTypeBatchResult<T> | null => {
    if (timer) {
      clearTimeout(timer)
      timer = null
    }
    if (!pending.length) return null
    const updates = pending
    const resolvers = waiters
    pending = []
    waiters = []
    const result = batchUpdateVestaTypes(current, updates, { eventBus: options.eventBus })
    current = result.snapshot
    resolvers.forEach((resolve) => resolve(result))
    options.onFlush?.(result)
    return result
  }

  const schedule: VestaTypeUpdateBatcher<T>['schedule'] = (typeId, parameters, updateOptions = {}) => {
    pending.push({ typeId, parameters, options: updateOptions })
    if (timer) clearTimeout(timer)
    timer = setTimeout(() => {
      flush()
    }, debounceMs)
    return new Promise((resolve) => {
      waiters.push(resolve)
    })
  }

  return {
    schedule,
    flush,
    snapshot: () => current,
    dispose: () => {
      if (timer) clearTimeout(timer)
      timer = null
      pending = []
      waiters = []
    },
  }
}

export function attachOpeningToWall(opening: VestaItem, wall: VestaItem, kind?: 'door' | 'window'): VestaItem {
  const levels = normalizeLevels([])
  const normalizedWall = wallParams(wall, levels)
  const openingKind = kind ?? inferOpeningKind(opening)
  const explicitPoint = openingPoint(opening)
  const hasStoredOffset = opening.offset_m !== undefined || opening.offset !== undefined || opening.position !== undefined
  const projected = explicitPoint ? projectPointToWall(explicitPoint, normalizedWall) : null
  const rawOffset =
    hasStoredOffset
      ? safeNumber(opening.offset_m ?? opening.offset ?? opening.position, openingKind === 'door' ? 1 : 1.2)
      : projected && Number.isFinite(projected.t)
      ? projected.t * wallLength(normalizedWall)
      : safeNumber(opening.offset_m ?? opening.offset ?? opening.position, openingKind === 'door' ? 1 : 1.2)
  return openingParams(
    {
      ...opening,
      wall_id: String(normalizedWall.id || ''),
      host_id: String(normalizedWall.id || ''),
      host_type: 'wall',
      offset_m: round(rawOffset, 4),
    },
    openingKind,
    new Map([[String(normalizedWall.id || ''), normalizedWall]])
  )
}

export function syncOpeningsWithWall(
  wall: VestaItem,
  openings: VestaItem[] = []
): { wall: VestaItem; openings: VestaItem[] } {
  const levels = normalizeLevels([])
  const normalizedWall = wallParams(wall, levels)
  const wallId = String(normalizedWall.id || '')
  const hostedOpenings = openings
    .filter((opening) => openingHostId(opening) === wallId)
    .map((opening) => attachOpeningToWall(opening, normalizedWall, inferOpeningKind(opening)))
  return {
    wall: {
      ...normalizedWall,
      openings: hostedOpenings,
    },
    openings: hostedOpenings,
  }
}

export function generateFloorFromWalls(
  walls: VestaItem[] = [],
  options: {
    id?: string
    levelId?: string
    kind?: 'floor' | 'slab'
    material?: string
    thicknessM?: number
    existing?: VestaItem
  } = {}
): VestaItem | null {
  const loop = closedWallLoop(walls)
  if (!loop) return null

  const levelId = normalizeLevelId(options.levelId ?? walls[0]?.base_level_id ?? walls[0]?.level_id ?? 'level_0')
  const wallIds = walls.map((wall) => String(wall.id || '')).filter(Boolean)
  const polygon = loop.map((point) => [round(point.x, 3), round(point.y, 3)])
  const kind = options.kind ?? 'floor'
  const area = Math.abs(polygonArea(loop))
  const perimeter = polygonPerimeter(loop)
  const existing = options.existing ?? {}
  const explicitId = options.id || String(existing.id || '')
  const id = explicitId || `FLOOR_${stableHash(`${levelId}:${wallIds.join('|')}:${JSON.stringify(polygon)}`)}`
  return surfaceParams(
    {
      ...existing,
      id,
      level_id: levelId,
      base_level_id: levelId,
      polygon,
      thickness_m: options.thicknessM ?? safeNumber(existing.thickness_m, kind === 'floor' ? 0.08 : 0.12),
      material: options.material ?? String(existing.material || 'Concrete'),
      element_kind: kind,
      predefined_type: kind === 'floor' ? 'FLOOR' : 'BASESLAB',
      ifc_class: 'IfcSlab',
      generated_from: 'walls',
      dependency: { ...asRecord(existing.dependency), type: 'wall_contour', wall_ids: wallIds },
      source_wall_ids: wallIds,
      bounded_by_wall_ids: wallIds,
      relation: 'bounded_by_walls',
      valid_contour: true,
      area_m2: round(area, 4),
      perimeter_m: round(perimeter, 4),
    },
    normalizeLevels([]),
    kind
  )
}

export function generateRoofFromWalls(
  walls: VestaItem[] = [],
  options: {
    id?: string
    baseLevelId?: string
    topLevelId?: string
    material?: string
    thicknessM?: number
    slopeRatio?: number
    existing?: VestaItem
    levels?: VestaItem[]
  } = {}
): VestaItem | null {
  const levels = normalizeLevels(options.levels ?? [])
  const footprintSource = generateFloorFromWalls(walls, {
    id: options.id ? `${options.id}_FOOTPRINT` : undefined,
    levelId: options.baseLevelId ?? walls[0]?.base_level_id ?? walls[0]?.level_id ?? 'level_0',
  })
  if (!footprintSource) return null

  const baseLevel = normalizeLevelId(options.baseLevelId ?? walls[0]?.base_level_id ?? walls[0]?.level_id ?? 'level_0')
  const topLevel = normalizeLevelId(options.topLevelId ?? walls[0]?.top_level_id ?? nextLevelId(levels, baseLevel))
  const wallIds = walls.map((wall) => String(wall.id || '')).filter(Boolean)
  const existing = options.existing ?? {}
  const explicitId = options.id || String(existing.id || '')
  const id =
    explicitId ||
    `ROOF_${stableHash(`${topLevel}:${wallIds.join('|')}:${JSON.stringify(footprintSource.polygon)}`)}`
  return roofParams(
    {
      ...existing,
      id,
      level_id: topLevel,
      base_level_id: baseLevel,
      top_level_id: topLevel,
      footprint: footprintSource.polygon,
      polygon: footprintSource.polygon,
      slope_ratio: options.slopeRatio ?? safeNumber(existing.slope_ratio ?? existing.slope, 0.18),
      thickness_m: options.thicknessM ?? safeNumber(existing.thickness_m, 0.12),
      material: options.material ?? String(existing.material || 'Clay Tile'),
      ifc_class: 'IfcRoof',
      predefined_type: 'ROOF',
      generated_from: 'walls',
      dependency: { ...asRecord(existing.dependency), type: 'top_wall_contour', wall_ids: wallIds },
      source_wall_ids: wallIds,
      bounded_by_wall_ids: wallIds,
      relation: 'caps_wall_volume',
      closes_volume: true,
      valid_contour: true,
    },
    levels
  )
}

function refreshWallDependentSurface(
  item: VestaItem,
  walls: VestaItem[],
  levels: VestaItem[],
  fallbackKind: 'floor' | 'slab' | 'ceiling',
  typeContext?: VestaTypeContext
): VestaItem {
  if (!canAutoUpdateElement(item)) {
    return surfaceParams(item, levels, fallbackKind, typeContext)
  }
  if (fallbackKind === 'ceiling' || !isWallContourDependent(item)) {
    return surfaceParams(item, levels, fallbackKind, typeContext)
  }
  const generated = generateFloorFromWalls(wallsForDependentItem(item, walls), {
    id: String(item.id || ''),
    levelId: String(item.base_level_id ?? item.level_id ?? 'level_0'),
    kind: String(item.element_kind || item.predefined_type || '').toLowerCase() === 'floor' ? 'floor' : fallbackKind,
    material: item.material,
    thicknessM: safeNumber(item.thickness_m, fallbackKind === 'floor' ? 0.08 : 0.12),
    existing: item,
  })
  if (generated) return surfaceParams({ ...item, ...generated }, levels, fallbackKind, typeContext)
  return surfaceParams({ ...item, valid_contour: false, dependency_status: 'broken_contour' }, levels, fallbackKind, typeContext)
}

function refreshWallDependentRoof(
  item: VestaItem,
  walls: VestaItem[],
  levels: VestaItem[],
  typeContext?: VestaTypeContext
): VestaItem {
  if (!canAutoUpdateElement(item)) {
    return roofParams(item, levels, typeContext)
  }
  if (!isWallContourDependent(item, true)) {
    return roofParams(item, levels, typeContext)
  }
  const generated = generateRoofFromWalls(wallsForDependentItem(item, walls), {
    id: String(item.id || ''),
    baseLevelId: String(item.base_level_id ?? 'level_0'),
    topLevelId: String(item.top_level_id ?? item.level_id ?? 'level_1'),
    material: item.material,
    thicknessM: safeNumber(item.thickness_m, 0.12),
    slopeRatio: safeNumber(item.slope_ratio ?? item.slope, 0.18),
    existing: item,
    levels,
  })
  if (generated) return roofParams({ ...item, ...generated }, levels, typeContext)
  return roofParams({ ...item, valid_contour: false, dependency_status: 'broken_contour' }, levels, typeContext)
}

export function normalizeVestaParametricSnapshot<T extends VestaParametricSnapshot>(
  snapshot: T,
  options: NormalizeVestaParametricOptions = {}
): T {
  const levels = normalizeLevels(snapshot.levels ?? [])
  const typeContext = buildVestaTypeContext(snapshot)
  const constrainedWalls = solveVestaConstraints(snapshot.walls ?? [], collectVestaConstraints(snapshot), {
    userActionNodeId: options.userActionNodeId,
  })
  const walls = constrainedWalls.map((wall) => wallParams(wall, levels, typeContext))
  const wallsById = new Map(walls.map((wall) => [String(wall.id || ''), wall]))
  const attachOpening = (opening: VestaItem, kind: 'door' | 'window') => {
    const explicitHost = wallsById.get(openingHostId(opening))
    const host = explicitHost ?? nearestWallForOpening(opening, walls)
    return host
      ? openingParams(
          {
            ...opening,
            wall_id: String(host.id || ''),
            host_id: String(host.id || ''),
            host_type: 'wall',
            offset_m:
              opening.offset_m !== undefined || opening.offset !== undefined
                ? opening.offset_m ?? opening.offset
                : openingPoint(opening)
                ? round(projectPointToWall(openingPoint(opening)!, host).t * wallLength(host), 4)
                : opening.offset_m,
          },
          kind,
          wallsById,
          typeContext
        )
      : openingParams(opening, kind, wallsById, typeContext)
  }
  const doors = (snapshot.doors ?? []).map((door) => attachOpening(door, 'door'))
  const windows = (snapshot.windows ?? []).map((windowItem) => attachOpening(windowItem, 'window'))
  const openingsByWall = new Map<string, VestaItem[]>()
  ;[...doors, ...windows].forEach((opening) => {
    const wallId = String(opening.wall_id || '')
    if (!wallId) return
    openingsByWall.set(wallId, [...(openingsByWall.get(wallId) ?? []), opening])
  })
  const wallsWithOpenings = walls.map((wall) => ({
    ...wall,
    openings: openingsByWall.get(String(wall.id || '')) ?? [],
  }))

  return {
    ...snapshot,
    levels,
    families: snapshot.families,
    types: snapshot.types,
    walls: wallsWithOpenings,
    doors,
    windows,
    floors: (snapshot.floors ?? []).map((floor) => refreshWallDependentSurface(floor, walls, levels, 'floor', typeContext)),
    slabs: (snapshot.slabs ?? []).map((slab) =>
      refreshWallDependentSurface(
        slab,
        walls,
        levels,
        String(slab.element_kind || slab.predefined_type || '').toLowerCase() === 'floor' ? 'floor' : 'slab',
        typeContext
      )
    ),
    ceilings: (snapshot.ceilings ?? []).map((ceiling) => surfaceParams(ceiling, levels, 'ceiling', typeContext)),
    stairs: (snapshot.stairs ?? []).map((stair) => stairParams(stair, levels, typeContext)),
    roofs: (snapshot.roofs ?? []).map((roof) => refreshWallDependentRoof(roof, walls, levels, typeContext)),
  }
}

function constraintIds(constraint: VestaConstraint): { sourceId: string; targetId: string } {
  const params = constraint.params ?? {}
  const sourceId = String(
    constraint.sourceId ?? constraint.wall_id_1 ?? params.wall_id_1 ?? params.source_id ?? params.element_id ?? ''
  ).trim()
  const targetId = String(
    constraint.targetId ?? constraint.wall_id_2 ?? params.wall_id_2 ?? params.target_id ?? params.reference_id ?? ''
  ).trim()
  return { sourceId, targetId }
}

function rotateVector(ux: number, uy: number, degrees: number): { ux: number; uy: number } {
  const radians = (degrees * Math.PI) / 180
  const cos = Math.cos(radians)
  const sin = Math.sin(radians)
  return { ux: ux * cos - uy * sin, uy: ux * sin + uy * cos }
}

function projectPointToWall(point: { x: number; y: number }, wall: VestaItem): { x: number; y: number; t: number; distance: number } {
  const x1 = safeNumber(wall.x1)
  const y1 = safeNumber(wall.y1)
  const dx = safeNumber(wall.x2) - x1
  const dy = safeNumber(wall.y2) - y1
  const lengthSq = dx * dx + dy * dy || 1
  const t = Math.max(0, Math.min(1, ((point.x - x1) * dx + (point.y - y1) * dy) / lengthSq))
  const x = x1 + dx * t
  const y = y1 + dy * t
  return { x: round(x), y: round(y), t, distance: Math.hypot(point.x - x, point.y - y) }
}

function lineIntersection(a: VestaItem, b: VestaItem): { x: number; y: number } | null {
  const x1 = safeNumber(a.x1)
  const y1 = safeNumber(a.y1)
  const x2 = safeNumber(a.x2)
  const y2 = safeNumber(a.y2)
  const x3 = safeNumber(b.x1)
  const y3 = safeNumber(b.y1)
  const x4 = safeNumber(b.x2)
  const y4 = safeNumber(b.y2)
  const denominator = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
  if (Math.abs(denominator) < 1e-9) return null
  const px =
    ((x1 * y2 - y1 * x2) * (x3 - x4) - (x1 - x2) * (x3 * y4 - y3 * x4)) / denominator
  const py =
    ((x1 * y2 - y1 * x2) * (y3 - y4) - (y1 - y2) * (x3 * y4 - y3 * x4)) / denominator
  const onA = projectPointToWall({ x: px, y: py }, a)
  const onB = projectPointToWall({ x: px, y: py }, b)
  if (onA.distance <= 0.001 && onB.distance <= 0.001) {
    return { x: round(px), y: round(py) }
  }
  return null
}

function constraintType(value: unknown): VestaConstraintType {
  const normalized = String(value || '').toLowerCase().trim()
  if (normalized === 'align' || normalized === 'aligned' || normalized === 'alignment') return 'align'
  if (normalized === 'fixed' || normalized === 'fixed_length') return 'lock'
  if (normalized === 'offset') return 'offset'
  if (normalized === 'perpendicular') return 'perpendicular'
  if (normalized === 'parallel') return 'parallel'
  if (normalized === 'horizontal') return 'horizontal'
  if (normalized === 'vertical') return 'vertical'
  if (normalized === 'lock' || normalized === 'locked') return 'lock'
  return 'parallel'
}

function constraintNumber(constraint: VestaConstraint, key: string, fallback = Number.NaN): number {
  const params = constraint.params ?? {}
  return safeNumber((constraint as any)[key] ?? params[key], fallback)
}

function constraintOffsetVector(constraint: VestaConstraint): { x: number; y: number } | null {
  const params = constraint.params ?? {}
  const vector = (constraint as any).offset_vector ?? params.offset_vector ?? params.offsetVector
  if (Array.isArray(vector) && vector.length >= 2) {
    const x = safeNumber(vector[0], Number.NaN)
    const y = safeNumber(vector[1], Number.NaN)
    return Number.isFinite(x) && Number.isFinite(y) ? { x, y } : null
  }
  const x = safeNumber(
    (constraint as any).offset_x ?? params.offset_x ?? params.offsetX ?? params.delta_x ?? params.dx,
    Number.NaN
  )
  const y = safeNumber(
    (constraint as any).offset_y ?? params.offset_y ?? params.offsetY ?? params.delta_y ?? params.dy,
    Number.NaN
  )
  return Number.isFinite(x) && Number.isFinite(y) ? { x, y } : null
}

function shouldSkipConstraintTarget(target: VestaItem, type: VestaConstraintType, userActionNodeId?: string): boolean {
  const targetId = String(target.id || '').trim()
  const userId = String(userActionNodeId || '').trim()
  if (targetId && targetId === userId && type !== 'horizontal' && type !== 'vertical') return true
  return !canAutoUpdateElement(target, userActionNodeId)
}

export function solveVestaConstraints(
  walls: VestaItem[] = [],
  constraints: VestaConstraint[] = [],
  options: NormalizeVestaParametricOptions = {}
): VestaItem[] {
  if (!constraints.length || walls.length < 1) {
    return walls.map((wall) => ({ ...wall }))
  }
  const byId = new Map(walls.map((wall) => [String(wall.id || ''), { ...wall }]))
  const userActionNodeId = String(options.userActionNodeId || '').trim()

  constraints.forEach((constraint) => {
    const type = constraintType(constraint.type)
    const { sourceId, targetId } = constraintIds(constraint)
    const source = byId.get(sourceId)
    const target = byId.get(targetId || sourceId)
    const params = constraint.params ?? {}
    if (type === 'lock') {
      const wallId = String(constraint.wall_id ?? params.wall_id ?? (sourceId || targetId))
      const locked = byId.get(wallId)
      if (!locked) return
      const hasLockedGeometry = ['x1', 'y1', 'x2', 'y2'].every((key) => params[key] !== undefined || constraint[key as keyof VestaConstraint] !== undefined)
      if (hasLockedGeometry && wallId !== userActionNodeId) {
        byId.set(wallId, {
          ...locked,
          x1: safeNumber(params.x1 ?? (constraint as any).x1, locked.x1),
          y1: safeNumber(params.y1 ?? (constraint as any).y1, locked.y1),
          x2: safeNumber(params.x2 ?? (constraint as any).x2, locked.x2),
          y2: safeNumber(params.y2 ?? (constraint as any).y2, locked.y2),
          locked: true,
        })
      } else {
        byId.set(wallId, { ...locked, locked: true })
      }
      return
    }
    if (!target) return
    if (shouldSkipConstraintTarget(target, type, userActionNodeId)) return
    const targetLength = wallLength(target)
    const targetStart = { x: safeNumber(target.x1), y: safeNumber(target.y1) }
    const sourceDirection = source ? wallDirection(source) : wallDirection(target)
    let nextDirection = { ux: sourceDirection.ux, uy: sourceDirection.uy }

    if (type === 'vertical') nextDirection = { ux: 0, uy: 1 }
    if (type === 'horizontal') nextDirection = { ux: 1, uy: 0 }
    if (type === 'perpendicular') nextDirection = rotateVector(sourceDirection.ux, sourceDirection.uy, 90)

    let nextStart = targetStart
    const offsetVector = source ? constraintOffsetVector(constraint) : null
    if ((type === 'parallel' || type === 'perpendicular') && source && offsetVector) {
      nextStart = {
        x: round(safeNumber(source.x1) + offsetVector.x),
        y: round(safeNumber(source.y1) + offsetVector.y),
      }
    }
    if ((type === 'align' || type === 'offset') && source) {
      const projected = projectPointToWall(targetStart, source)
      const side = String(constraint.side ?? params.side ?? 'left') === 'right' ? -1 : 1
      const distance = type === 'offset' ? constraintNumber(constraint, 'distance_m', 0.3) : 0
      nextStart = {
        x: round(projected.x + -sourceDirection.uy * distance * side),
        y: round(projected.y + sourceDirection.ux * distance * side),
      }
    }

    byId.set(String(target.id || ''), {
      ...target,
      x1: nextStart.x,
      y1: nextStart.y,
      x2: round(nextStart.x + nextDirection.ux * targetLength),
      y2: round(nextStart.y + nextDirection.uy * targetLength),
      constraints: Array.from(new Set([...(Array.isArray(target.constraints) ? target.constraints : []), constraint.id || type])),
    })
  })

  return walls.map((wall) => byId.get(String(wall.id || '')) ?? { ...wall })
}

export function moveWallWithRelations<T extends VestaParametricSnapshot>(snapshot: T, wallId: string, deltaX: number, deltaY: number): T {
  return normalizeVestaParametricSnapshot({
    ...snapshot,
    walls: (snapshot.walls ?? []).map((wall) =>
      String(wall.id || '') === wallId
        ? {
            ...wall,
            auto: false,
            x1: round(safeNumber(wall.x1) + deltaX),
            y1: round(safeNumber(wall.y1) + deltaY),
            x2: round(safeNumber(wall.x2) + deltaX),
            y2: round(safeNumber(wall.y2) + deltaY),
          }
        : wall
    ),
  }, { userActionNodeId: wallId })
}

export function deleteWallWithRelations<T extends VestaParametricSnapshot>(snapshot: T, wallId: string): T {
  const normalizedWallId = String(wallId || '')
  const isHostedByDeletedWall = (opening: VestaItem) => openingHostId(opening) === normalizedWallId
  return normalizeVestaParametricSnapshot({
    ...snapshot,
    walls: (snapshot.walls ?? []).filter((wall) => String(wall.id || '') !== normalizedWallId),
    doors: (snapshot.doors ?? []).filter((door) => !isHostedByDeletedWall(door)),
    windows: (snapshot.windows ?? []).filter((windowItem) => !isHostedByDeletedWall(windowItem)),
    openings: Array.isArray(snapshot.openings)
      ? snapshot.openings.filter((opening: VestaItem) => !isHostedByDeletedWall(opening))
      : snapshot.openings,
  })
}

export function updateLevelAndRecalculate<T extends VestaParametricSnapshot>(snapshot: T, levelId: string, elevationM: number): T {
  const normalizedLevel = normalizeLevelId(levelId)
  const levels = normalizeLevels(snapshot.levels ?? []).map((level) =>
    normalizeLevelId(level.id ?? level.level_id) === normalizedLevel
      ? { ...level, elevation_m: round(elevationM, 4), elevation: round(elevationM * 1000, 2) }
      : level
  )
  return normalizeVestaParametricSnapshot({ ...snapshot, levels })
}

export function snapVestaPoint(
  point: { x: number; y: number },
  walls: VestaItem[] = [],
  options: {
    gridStep?: number
    tolerance?: number
    magnetTolerance?: number
    contextPoint?: { x: number; y: number } | null
    alignmentPoints?: Array<{ x: number; y: number }>
    extraEndpoints?: Array<{ x: number; y: number }>
  } = {}
): VestaSnapResult {
  const gridStep = Math.max(0.01, safeNumber(options.gridStep, 1))
  const tolerance = Math.max(0.01, safeNumber(options.tolerance, 0.4))
  const magnetTolerance = Math.max(tolerance, safeNumber(options.magnetTolerance, tolerance))
  const candidates: Array<Omit<VestaSnapResult, 'magnetic'>> = []

  walls.forEach((wall) => {
    const endpoints = [
      { x: safeNumber(wall.x1), y: safeNumber(wall.y1) },
      { x: safeNumber(wall.x2), y: safeNumber(wall.y2) },
    ]
    endpoints.forEach((candidate) => {
      candidates.push({ ...candidate, label: 'endpoint', distance: Math.hypot(point.x - candidate.x, point.y - candidate.y) })
    })
    const midpoint = {
      x: (safeNumber(wall.x1) + safeNumber(wall.x2)) * 0.5,
      y: (safeNumber(wall.y1) + safeNumber(wall.y2)) * 0.5,
    }
    candidates.push({ ...midpoint, label: 'midpoint', distance: Math.hypot(point.x - midpoint.x, point.y - midpoint.y) })
    const perpendicular = projectPointToWall(point, wall)
    candidates.push({
      x: perpendicular.x,
      y: perpendicular.y,
      label: 'perpendicular',
      distance: perpendicular.distance,
    })
  })

  ;(options.extraEndpoints ?? []).forEach((candidate) => {
    candidates.push({
      x: safeNumber(candidate.x),
      y: safeNumber(candidate.y),
      label: 'endpoint',
      distance: Math.hypot(point.x - safeNumber(candidate.x), point.y - safeNumber(candidate.y)),
    })
  })

  for (let index = 0; index < walls.length; index += 1) {
    for (let otherIndex = index + 1; otherIndex < walls.length; otherIndex += 1) {
      const intersection = lineIntersection(walls[index], walls[otherIndex])
      if (intersection) {
        candidates.push({
          ...intersection,
          label: 'intersection',
          distance: Math.hypot(point.x - intersection.x, point.y - intersection.y),
        })
      }
    }
  }

  if (options.contextPoint) {
    const context = options.contextPoint
    candidates.push({
      x: round(point.x),
      y: round(context.y),
      label: 'orthogonal',
      distance: Math.abs(point.y - context.y),
    })
    candidates.push({
      x: round(context.x),
      y: round(point.y),
      label: 'orthogonal',
      distance: Math.abs(point.x - context.x),
    })
  }

  const alignmentPoints = options.alignmentPoints ?? []
  alignmentPoints.forEach((anchor) => {
    candidates.push({
      x: round(anchor.x),
      y: round(point.y),
      label: 'alignment',
      distance: Math.abs(point.x - anchor.x),
    })
    candidates.push({
      x: round(point.x),
      y: round(anchor.y),
      label: 'alignment',
      distance: Math.abs(point.y - anchor.y),
    })
  })

  const priority: Record<VestaSnapResult['label'], number> = {
    endpoint: 0,
    intersection: 1,
    midpoint: 2,
    perpendicular: 3,
    orthogonal: 4,
    alignment: 5,
    grid: 6,
  }
  const best = candidates
    .filter((candidate) => candidate.distance <= tolerance)
    .sort((left, right) =>
      priority[left.label] - priority[right.label] || left.distance - right.distance
    )[0]

  if (best) {
    return { ...best, x: round(best.x), y: round(best.y), magnetic: best.distance <= magnetTolerance }
  }

  const grid = {
    x: round(Math.round(point.x / gridStep) * gridStep),
    y: round(Math.round(point.y / gridStep) * gridStep),
  }
  return {
    ...grid,
    label: 'grid',
    distance: Math.hypot(point.x - grid.x, point.y - grid.y),
    magnetic: true,
  }
}

export function validateSprint105ProfessionalFlow(): { ok: boolean; checks: Record<string, boolean>; snapshot: VestaParametricSnapshot } {
  let snapshot: VestaParametricSnapshot = normalizeVestaParametricSnapshot({
    levels: [
      { id: 'level_0', name: 'Terreo', elevation_m: 0 },
      { id: 'level_1', name: 'Superior', elevation_m: 3 },
    ],
    walls: [
      { id: 'W1', level_id: 'level_0', top_level_id: 'level_1', x1: 0, y1: 0, x2: 5, y2: 0 },
      { id: 'W2', level_id: 'level_0', top_level_id: 'level_1', x1: 0, y1: 2.1, x2: 5, y2: 2.4 },
    ],
    doors: [{ id: 'D1', wall_id: 'W1', offset_m: 2, width_m: 0.9 }],
    slabs: [{ id: 'F1', element_kind: 'floor', level_id: 'level_0', polygon: [[0, 0], [5, 0], [5, 2.4], [0, 2.4]] }],
    stairs: [{ id: 'S1', base_level_id: 'level_0', top_level_id: 'level_1', location_xy: [1, 1], auto_height: true }],
    constraints: [{ id: 'C_ALIGN', type: 'align', wall_id_1: 'W1', wall_id_2: 'W2' }],
  } as VestaParametricSnapshot)
  snapshot = moveWallWithRelations(snapshot, 'W1', 1, 1)
  snapshot = {
    ...snapshot,
    slabs: [{ ...snapshot.slabs?.[0], polygon: [[1, 1], [6, 1], [6, 3], [1, 3]] }],
  }
  snapshot = updateLevelAndRecalculate(snapshot, 'level_1', 3.4)
  const movedWall = snapshot.walls?.find((wall) => wall.id === 'W1')
  const alignedWall = snapshot.walls?.find((wall) => wall.id === 'W2')
  const door = snapshot.doors?.find((item) => item.id === 'D1')
  const stair = snapshot.stairs?.find((item) => item.id === 'S1')
  const floor = snapshot.slabs?.find((item) => item.id === 'F1')
  const checks = {
    levelsCreated: (snapshot.levels?.length ?? 0) >= 2,
    wallsDrawn: (snapshot.walls?.length ?? 0) >= 2,
    wallsAligned: Math.abs(safeNumber(alignedWall?.y1) - safeNumber(movedWall?.y1)) < 0.001,
    doorsHosted: String(door?.wall_id || '') === 'W1',
    doorFollowsMovedWall: safeNumber(door?.x) > 2.9 && safeNumber(door?.y) === safeNumber(movedWall?.y1),
    floorCreated: Boolean(floor),
    contourEdited: floor?.polygon?.[0]?.[0] === 1,
    stairCreated: Boolean(stair),
    stairRecalculates: safeNumber(stair?.height_m) === 3.4 && safeNumber(stair?.riser_m) > 0,
  }
  return {
    ok: Object.values(checks).every(Boolean),
    checks,
    snapshot,
  }
}
