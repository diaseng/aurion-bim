import { create } from 'zustand'
import {
  DEFAULT_BIM_LEVELS,
  DEFAULT_BIM_VIEWS,
  normalizeBimLevelId,
  type BimLevel,
  type BimView,
} from '@/state/viewportStore'
import {
  buildDependencyGraph,
  normalizeVestaParametricSnapshot,
  updateModelFrom,
  vestaBimEventBus,
  type VestaBimEvent,
} from '@/modules/shared/vestaParametricCore'
import {
  generateVestaDocumentationPackage,
  type VestaDocumentationPackage,
} from '@/modules/shared/vestaDocumentationEngine'
import { AURION_DEFAULT_VISIBILITY, type AurionViewType } from '@/modules/shared/viewSheetSystem'

export type ProjectResourceBucket =
  | 'walls'
  | 'openings'
  | 'doors'
  | 'windows'
  | 'furniture'
  | 'terrain'
  | 'pool'
  | 'pools'
  | 'spas'
  | 'waterFeatures'
  | 'floors'
  | 'slabs'
  | 'ceilings'
  | 'stairs'
  | 'roofs'
  | 'ramps'
  | 'rooms'
  | 'guides'
  | 'levels'
  | 'layouts'

export type ProjectItem = Record<string, any>

export interface ProjectIfcModel {
  id: string
  schema: 'IFC4'
  revision: number
  updatedAt: string
  levels: BimLevel[]
  elements: {
    walls: ProjectItem[]
    doors: ProjectItem[]
    windows: ProjectItem[]
    stairs: ProjectItem[]
    roofs: ProjectItem[]
    slabs: ProjectItem[]
    ceilings: ProjectItem[]
  }
  federated: {
    furniture: ProjectItem[]
    terrain: ProjectItem[]
    pool: ProjectItem[]
    pools: ProjectItem[]
    spas: ProjectItem[]
    waterFeatures: ProjectItem[]
    rooms: ProjectItem[]
    layouts: ProjectItem[]
  }
  counts: Record<string, number>
}

export interface ProjectBimSemanticItem {
  id: string
  type: string
  ifc_type: string
  geometry: ProjectItem
  properties: ProjectItem
  relations: Record<string, any>
}

export interface ProjectViewSystem {
  all: ProjectItem[]
  plans: ProjectItem[]
  floorPlans: ProjectItem[]
  sections: ProjectItem[]
  elevations: ProjectItem[]
  view3D: ProjectItem[]
  schedules: ProjectItem[]
  quantities: ProjectItem[]
}

export interface ProjectBimModel {
  id: string
  revision: number
  updatedAt: string
  levels: BimLevel[]
  walls: ProjectBimSemanticItem[]
  floors: ProjectBimSemanticItem[]
  slabs: ProjectBimSemanticItem[]
  ceilings: ProjectBimSemanticItem[]
  roofs: ProjectBimSemanticItem[]
  openings: ProjectBimSemanticItem[]
  stairs: ProjectBimSemanticItem[]
  terrain: ProjectBimSemanticItem[]
  views: ProjectViewSystem
  ifcModel: ProjectIfcModel
}

export interface ProjectSceneSnapshot {
  walls: ProjectItem[]
  openings: ProjectItem[]
  doors: ProjectItem[]
  windows: ProjectItem[]
  furniture: ProjectItem[]
  terrain: ProjectItem[]
  pool: ProjectItem[]
  pools: ProjectItem[]
  spas: ProjectItem[]
  waterFeatures: ProjectItem[]
  floors: ProjectItem[]
  slabs: ProjectItem[]
  ceilings: ProjectItem[]
  stairs: ProjectItem[]
  roofs: ProjectItem[]
  ramps: ProjectItem[]
  rooms: ProjectItem[]
  guides: ProjectItem[]
  levels: ProjectItem[]
  layouts: ProjectItem[]
}

export interface ProjectStoreState extends ProjectSceneSnapshot {
  revision: number
  ifcModel: ProjectIfcModel
  bimModel: ProjectBimModel
  replaceBucket: (resourceKey: string, items: ProjectItem[]) => void
  upsertMany: (resourceKey: string, items: ProjectItem[]) => void
  upsertItem: (resourceKey: string, item: ProjectItem) => void
  removeItem: (resourceKey: string, itemId: string) => void
  mergeItemsByResource: (itemsByResource: Record<string, ProjectItem[]>) => void
  assignElementToLevel: (resourceKey: string, itemId: string, levelId: string) => void
  updateIFCModel: () => void
  broadcastToModules: () => void
  resetProject: () => void
}

function projectItemFromBimView(view: BimView): ProjectItem {
  const professionalType: AurionViewType = view.viewType === 'floor_plan' ? 'plan' : view.viewType
  return {
    id: view.id,
    name: view.name,
    kind: view.kind,
    view_type: view.viewType,
    type: professionalType,
    level_id: view.levelId ?? null,
    levelId: view.levelId ?? null,
    section_box: Boolean(view.sectionBox),
    scale_label: view.scaleLabel,
    scale: view.scaleLabel ?? '1:100',
    cropRegion: null,
    visibility: { ...AURION_DEFAULT_VISIBILITY },
    detailLevel: 'medium',
    style: view.viewType === '3d' ? 'derived-preview-image' : 'technical-linework',
    sourceModelRevision: 0,
    marker: view.marker ? { ...view.marker } : null,
  }
}

const DEFAULT_PROJECT_LAYOUTS: ProjectItem[] = DEFAULT_BIM_VIEWS.map(projectItemFromBimView)
const PROJECT_STORE_STORAGE_KEY = 'aurion.projectStore.v1'

const EMPTY_PROJECT: ProjectSceneSnapshot = {
  walls: [],
  openings: [],
  doors: [],
  windows: [],
  furniture: [],
  terrain: [],
  pool: [],
  pools: [],
  spas: [],
  waterFeatures: [],
  floors: [],
  slabs: [],
  ceilings: [],
  stairs: [],
  roofs: [],
  ramps: [],
  rooms: [],
  guides: [],
  levels: DEFAULT_BIM_LEVELS,
  layouts: DEFAULT_PROJECT_LAYOUTS,
}

function cloneItem<T extends ProjectItem>(item: T): T {
  return { ...item }
}

function cloneItems(items: ProjectItem[]): ProjectItem[] {
  return items.map(cloneItem)
}

function canonicalResourceKey(resourceKey: string): ProjectResourceBucket | null {
  const key = String(resourceKey || '').trim()
  const normalized = key.replace(/[-_]/g, '').toLowerCase()
  if (normalized === 'walls') return 'walls'
  if (normalized === 'openings') return 'openings'
  if (normalized === 'doors') return 'doors'
  if (normalized === 'windows') return 'windows'
  if (normalized === 'furniture' || normalized === 'moveis') return 'furniture'
  if (normalized === 'terrain' || normalized === 'terrains' || normalized === 'terreno' || normalized === 'terrenos') return 'terrain'
  if (normalized === 'pool') return 'pool'
  if (normalized === 'pools') return 'pools'
  if (normalized === 'spas') return 'spas'
  if (normalized === 'waterfeatures') return 'waterFeatures'
  if (normalized === 'waterfeature') return 'waterFeatures'
  if (normalized === 'floors' || normalized === 'piso' || normalized === 'pisos') return 'floors'
  if (normalized === 'slabs' || normalized === 'laje' || normalized === 'lajes') return 'slabs'
  if (normalized === 'ceilings') return 'ceilings'
  if (normalized === 'forros') return 'ceilings'
  if (normalized === 'stairs' || normalized === 'escada' || normalized === 'escadas') return 'stairs'
  if (normalized === 'roofs' || normalized === 'telhado' || normalized === 'telhados' || normalized === 'cobertura' || normalized === 'coberturas') return 'roofs'
  if (normalized === 'ramps') return 'ramps'
  if (normalized === 'rooms') return 'rooms'
  if (normalized === 'guides') return 'guides'
  if (normalized === 'levels') return 'levels'
  if (normalized === 'niveis') return 'levels'
  if (normalized === 'layouts') return 'layouts'
  return null
}

function mergeById(currentItems: ProjectItem[], nextItems: ProjectItem[]): ProjectItem[] {
  const merged = new Map<string, ProjectItem>()
  currentItems.forEach((item) => {
    const id = String(item?.id || '')
    if (id) {
      merged.set(id, cloneItem(item))
    }
  })
  nextItems.forEach((item) => {
    const id = String(item?.id || '')
    if (id) {
      merged.set(id, cloneItem(item))
    }
  })
  return Array.from(merged.values())
}

function projectItemSignature(item: ProjectItem): string {
  try {
    return JSON.stringify(item)
  } catch {
    return String(item?.id ?? '')
  }
}

function projectItemArraysEqual(currentItems: ProjectItem[] = [], nextItems: ProjectItem[] = []): boolean {
  if (currentItems.length !== nextItems.length) {
    return false
  }
  return currentItems.every((item, index) => projectItemSignature(item) === projectItemSignature(nextItems[index]))
}

function mergeDefaultProjectViews(layouts: ProjectItem[] = []): ProjectItem[] {
  return mergeById(DEFAULT_PROJECT_LAYOUTS, layouts)
}

function professionalViewType(item: ProjectItem): AurionViewType {
  const raw = String(item.type ?? item.view_type ?? item.kind ?? '').toLowerCase()
  if (raw === 'floor_plan' || raw === 'floorplan' || raw === 'plan') return 'plan'
  if (raw === 'section') return 'section'
  if (raw === 'elevation') return 'elevation'
  if (raw === '3d' || raw === 'view3d') return '3d'
  if (raw === 'schedule') return 'schedule'
  if (raw === 'quantity' || raw === 'quantities') return 'quantity'
  return 'plan'
}

function stripViewGeometry(item: ProjectItem): ProjectItem {
  const {
    walls,
    doors,
    windows,
    openings,
    furniture,
    terrain,
    geometry,
    elements,
    bimModel,
    ifcModel,
    ...rest
  } = item
  void walls
  void doors
  void windows
  void openings
  void furniture
  void terrain
  void geometry
  void elements
  void bimModel
  void ifcModel
  return rest
}

function professionalProjectView(item: ProjectItem, sourceModelRevision: number): ProjectItem {
  const view = stripViewGeometry(cloneItem(item))
  const type = professionalViewType(view)
  return {
    ...view,
    type,
    levelId: view.levelId ?? view.level_id ?? null,
    scale: view.scale ?? view.scale_label ?? '1:100',
    cropRegion: view.cropRegion ?? view.crop_region ?? null,
    visibility: view.visibility ?? { ...AURION_DEFAULT_VISIBILITY },
    detailLevel: view.detailLevel ?? view.detail_level ?? 'medium',
    style: view.style ?? (type === '3d' ? 'derived-preview-image' : type === 'schedule' || type === 'quantity' ? 'tabular' : 'technical-linework'),
    sourceModelRevision,
  }
}

function buildProjectViews(layouts: ProjectItem[] = [], sourceModelRevision = 0): ProjectViewSystem {
  const merged = mergeDefaultProjectViews(layouts).map((item) => professionalProjectView(item, sourceModelRevision))
  const viewKind = (item: ProjectItem) => professionalViewType(item)
  return {
    all: merged,
    plans: merged.filter((item) => viewKind(item) === 'plan'),
    floorPlans: merged.filter((item) => viewKind(item) === 'plan'),
    sections: merged.filter((item) => viewKind(item) === 'section'),
    elevations: merged.filter((item) => viewKind(item) === 'elevation'),
    view3D: merged.filter((item) => viewKind(item) === '3d'),
    schedules: merged.filter((item) => viewKind(item) === 'schedule'),
    quantities: merged.filter((item) => viewKind(item) === 'quantity'),
  }
}

function defaultTopLevelFor(levelId: string): string {
  const baseLevelId = normalizeBimLevelId(levelId)
  const sortedLevels = [...DEFAULT_BIM_LEVELS].sort((a, b) => Number(a.elevation_m ?? 0) - Number(b.elevation_m ?? 0))
  const baseLevel = sortedLevels.find((level) => level.id === baseLevelId) ?? sortedLevels[0]
  const topLevel = sortedLevels.find((level) => Number(level.elevation_m ?? 0) > Number(baseLevel?.elevation_m ?? 0))
  return topLevel?.id ?? baseLevelId
}

function isWallLikeElement(item: ProjectItem): boolean {
  const kind = String(item.type ?? item.kind ?? item.element_kind ?? item.ifc_class ?? item.ifc_type ?? '').toLowerCase()
  return (
    kind.includes('wall') ||
    kind.includes('parede') ||
    'baseLevel' in item ||
    'base_level_id' in item ||
    'topLevel' in item ||
    'top_level_id' in item ||
    ('x1' in item && 'x2' in item && 'y1' in item && 'y2' in item)
  )
}

function isRoofLikeElement(item: ProjectItem): boolean {
  const kind = String(item.type ?? item.kind ?? item.element_kind ?? item.ifc_class ?? item.ifc_type ?? '').toLowerCase()
  return kind.includes('roof') || kind.includes('telhado') || kind.includes('cobertura')
}

export function assignElementToLevel<T extends ProjectItem>(element: T, levelId: string): T {
  const level = normalizeBimLevelId(levelId)
  const next: ProjectItem = { ...element, level_id: level, levelId: level }

  if ('baseLevel' in next || 'base_level_id' in next || isWallLikeElement(next)) {
    next.base_level_id = level
    next.baseLevel = level
  }

  if ('topLevel' in next && next.topLevel !== null && next.topLevel !== undefined) {
    next.top_level_id = normalizeBimLevelId(next.topLevel)
  }

  if ('top_level_id' in next && next.top_level_id !== null && next.top_level_id !== undefined) {
    next.top_level_id = normalizeBimLevelId(next.top_level_id)
    next.topLevel = next.top_level_id
  }

  if (isWallLikeElement(next)) {
    const hasHeightOverride = next.height_override === true || next.top_level_id === null || next.topLevel === null
    if (hasHeightOverride) {
      next.height_override = true
      next.top_level_id = null
      next.topLevel = null
    } else {
      const topLevelId =
        next.top_level_id && next.top_level_id !== level ? normalizeBimLevelId(next.top_level_id) : defaultTopLevelFor(level)
      next.top_level_id = topLevelId
      next.topLevel = topLevelId
    }
  }

  if (isRoofLikeElement(next)) {
    next.top_level_id = level
    next.topLevel = level
  }

  if ('height' in next && !('height_m' in next)) {
    next.height_m = Number(next.height)
  }

  return next as T
}

function openingHostId(item: ProjectItem): string {
  return String(item?.wall_id ?? item?.host_id ?? item?.properties?.wall_id ?? item?.properties?.host_id ?? '').trim()
}

function withNormalizedLevel<T extends ProjectItem>(item: T): T {
  const next: ProjectItem = { ...item }
  const rawLevel = next.level_id ?? next.levelId ?? next.level ?? next.base_level_id ?? next.baseLevel
  const normalizedLevel = normalizeBimLevelId(rawLevel)
  Object.assign(next, assignElementToLevel(next, normalizedLevel))
  if ('baseLevel' in next) {
    next.base_level_id = normalizeBimLevelId(next.baseLevel)
  }
  if ('topLevel' in next && next.topLevel !== null && next.topLevel !== undefined) {
    next.top_level_id = normalizeBimLevelId(next.topLevel)
  }
  if ('height' in next && !('height_m' in next)) {
    next.height_m = Number(next.height)
  }
  return next as T
}

function normalizeProjectLevels(levels: ProjectItem[]): BimLevel[] {
  const byId = new Map<string, BimLevel>()
  DEFAULT_BIM_LEVELS.forEach((level) => byId.set(level.id, { ...level }))
  levels.forEach((level) => {
    const id = normalizeBimLevelId(level?.id ?? level?.level_id)
    if (!id) {
      return
    }
    const rawElevation = Number(level?.elevation ?? 0)
    const elevationM = Number(
      level?.elevation_m ?? (Math.abs(rawElevation) > 50 ? rawElevation / 1000 : rawElevation)
    )
    byId.set(id, {
      id,
      name: String(level?.name || byId.get(id)?.name || id),
      elevation: Number(level?.elevation ?? elevationM),
      elevation_m: elevationM,
    })
  })
  return Array.from(byId.values())
}

function syncWallOpenings(walls: ProjectItem[], doors: ProjectItem[], windows: ProjectItem[]): ProjectItem[] {
  if (!walls.length) {
    return walls
  }

  const openingsByWall = new Map<string, ProjectItem[]>()
  ;[...doors, ...windows].forEach((opening) => {
    const hostId = openingHostId(opening)
    if (!hostId) {
      return
    }
    const current = openingsByWall.get(hostId) ?? []
    const type = String(opening?.type || opening?.kind || '').trim()
    current.push({
      ...cloneItem(opening),
      type: type || (String(opening?.id || '').toUpperCase().startsWith('WIN') ? 'window' : 'door'),
      wall_id: hostId,
    })
    openingsByWall.set(hostId, current)
  })

  return walls.map((wall) => {
    const wallId = String(wall?.id || '').trim()
    const hostedOpenings = wallId ? openingsByWall.get(wallId) ?? [] : []
    return {
      ...cloneItem(wall),
      openings: hostedOpenings,
    }
    })
}

function projectSnapshotFromState(state: ProjectSceneSnapshot): ProjectSceneSnapshot {
  return {
    walls: cloneItems(state.walls),
    openings: cloneItems(state.openings),
    doors: cloneItems(state.doors),
    windows: cloneItems(state.windows),
    furniture: cloneItems(state.furniture),
    terrain: cloneItems(state.terrain),
    pool: cloneItems(state.pool),
    pools: cloneItems(state.pools),
    spas: cloneItems(state.spas),
    waterFeatures: cloneItems(state.waterFeatures),
    floors: cloneItems(state.floors),
    slabs: cloneItems(state.slabs),
    ceilings: cloneItems(state.ceilings),
    stairs: cloneItems(state.stairs),
    roofs: cloneItems(state.roofs),
    ramps: cloneItems(state.ramps),
    rooms: cloneItems(state.rooms),
    guides: cloneItems(state.guides),
    levels: cloneItems(state.levels),
    layouts: mergeDefaultProjectViews(state.layouts),
  }
}

function hasProjectStorage(): boolean {
  try {
    return typeof window !== 'undefined' && Boolean(window.localStorage)
  } catch {
    return false
  }
}

function loadPersistedProjectSnapshot(): Partial<ProjectSceneSnapshot> | null {
  if (!hasProjectStorage()) {
    return null
  }
  try {
    const raw = window.localStorage.getItem(PROJECT_STORE_STORAGE_KEY)
    if (!raw) {
      return null
    }
    const parsed = JSON.parse(raw)
    const snapshot = parsed?.snapshot && typeof parsed.snapshot === 'object' ? parsed.snapshot : parsed
    if (!snapshot || typeof snapshot !== 'object') {
      return null
    }
    return snapshot as Partial<ProjectSceneSnapshot>
  } catch {
    return null
  }
}

function buildInitialProjectSnapshot(): ProjectSceneSnapshot {
  const persisted = loadPersistedProjectSnapshot()
  const snapshot = normalizeVestaParametricSnapshot({
    ...EMPTY_PROJECT,
    ...(persisted ?? {}),
    levels: Array.isArray(persisted?.levels) && persisted.levels.length ? persisted.levels : EMPTY_PROJECT.levels,
    layouts: mergeDefaultProjectViews(
      Array.isArray(persisted?.layouts) && persisted.layouts.length ? persisted.layouts : EMPTY_PROJECT.layouts
    ),
  })
  snapshot.layouts = mergeDefaultProjectViews(snapshot.layouts)
  if (!Array.isArray(snapshot.levels) || !snapshot.levels.length) {
    snapshot.levels = cloneItems(EMPTY_PROJECT.levels)
  }
  return snapshot
}

function persistProjectSnapshot(snapshot: ProjectSceneSnapshot): void {
  if (!hasProjectStorage()) {
    return
  }
  try {
    window.localStorage.setItem(
      PROJECT_STORE_STORAGE_KEY,
      JSON.stringify({
        schemaVersion: 1,
        savedAt: new Date().toISOString(),
        snapshot: projectSnapshotFromState(snapshot),
      })
    )
  } catch {
    // Persistence is best effort; authoring should keep working without storage access.
  }
}

function buildIfcModel(snapshot: ProjectSceneSnapshot, revision: number): ProjectIfcModel {
  const levels = normalizeProjectLevels(snapshot.levels)
  const elements = {
    walls: cloneItems(snapshot.walls).map(withNormalizedLevel),
    doors: cloneItems(snapshot.doors).map(withNormalizedLevel),
    windows: cloneItems(snapshot.windows).map(withNormalizedLevel),
    stairs: cloneItems(snapshot.stairs).map(withNormalizedLevel),
    roofs: cloneItems(snapshot.roofs).map(withNormalizedLevel),
    slabs: cloneItems(snapshot.slabs).map(withNormalizedLevel),
    ceilings: cloneItems(snapshot.ceilings).map(withNormalizedLevel),
  }
  const federated = {
    furniture: cloneItems(snapshot.furniture).map(withNormalizedLevel),
    terrain: cloneItems(snapshot.terrain).map(withNormalizedLevel),
    pool: cloneItems(snapshot.pool).map(withNormalizedLevel),
    pools: cloneItems(snapshot.pools).map(withNormalizedLevel),
    spas: cloneItems(snapshot.spas).map(withNormalizedLevel),
    waterFeatures: cloneItems(snapshot.waterFeatures).map(withNormalizedLevel),
    rooms: cloneItems(snapshot.rooms).map(withNormalizedLevel),
    layouts: cloneItems(snapshot.layouts).map(withNormalizedLevel),
  }
  return {
    id: 'aurion-central-ifc',
    schema: 'IFC4',
    revision,
    updatedAt: new Date().toISOString(),
    levels,
    elements,
    federated,
    counts: {
      walls: elements.walls.length,
      doors: elements.doors.length,
      windows: elements.windows.length,
      stairs: elements.stairs.length,
      roofs: elements.roofs.length,
      slabs: elements.slabs.length,
      ceilings: elements.ceilings.length,
      IfcWall: elements.walls.length,
      IfcDoor: elements.doors.length,
      IfcWindow: elements.windows.length,
      IfcSlab: elements.slabs.length,
      IfcRoof: elements.roofs.length,
      furniture: federated.furniture.length,
      terrain: federated.terrain.length,
      pools: federated.pools.length + federated.pool.length,
      rooms: federated.rooms.length,
      layouts: federated.layouts.length,
    },
  }
}

function semanticItem(
  item: ProjectItem,
  type: string,
  ifcType: string,
  relations: Record<string, any> = {}
): ProjectBimSemanticItem {
  const normalized = withNormalizedLevel(cloneItem(item))
  return {
    id: String(normalized.id || ''),
    type,
    ifc_type: String(normalized.ifc_type || normalized.ifc_class || ifcType),
    geometry: cloneItem(normalized),
    properties: cloneItem(normalized),
    relations,
  }
}

function buildBimModel(
  snapshot: ProjectSceneSnapshot,
  revision: number,
  ifcModel: ProjectIfcModel
): ProjectBimModel {
  const levels = normalizeProjectLevels(snapshot.levels)
  const doors = cloneItems(snapshot.doors).map(withNormalizedLevel)
  const windows = cloneItems(snapshot.windows).map(withNormalizedLevel)
  const openings = [...doors, ...windows]
  const openingsByWall = new Map<string, string[]>()
  openings.forEach((opening) => {
    const hostId = openingHostId(opening)
    if (!hostId) return
    openingsByWall.set(hostId, [...(openingsByWall.get(hostId) ?? []), String(opening.id || '')])
  })
  const slabItems = cloneItems(snapshot.slabs).map(withNormalizedLevel)
  const floors = slabItems.filter((item) => {
    const kind = String(item.element_kind || item.predefined_type || '').toLowerCase()
    return kind === 'floor'
  })
  const slabs = slabItems.filter((item) => !floors.some((floor) => String(floor.id || '') === String(item.id || '')))

  return {
    id: 'aurion-bim-model',
    revision,
    updatedAt: ifcModel.updatedAt,
    levels,
    walls: cloneItems(snapshot.walls)
      .map(withNormalizedLevel)
      .map((wall) =>
        semanticItem(wall, 'wall', 'IfcWall', {
          baseLevel: wall.base_level_id ?? wall.level_id,
          topLevel: wall.top_level_id ?? null,
          openings: openingsByWall.get(String(wall.id || '')) ?? [],
        })
      ),
    floors: floors.map((floor) =>
      semanticItem(floor, 'floor', 'IfcSlab', {
        level: floor.level_id,
        predefinedType: floor.predefined_type ?? 'FLOOR',
      })
    ),
    slabs: slabs.map((slab) =>
      semanticItem(slab, 'slab', 'IfcSlab', {
        level: slab.level_id,
        predefinedType: slab.predefined_type ?? 'BASESLAB',
      })
    ),
    ceilings: cloneItems(snapshot.ceilings)
      .map(withNormalizedLevel)
      .map((ceiling) =>
        semanticItem(ceiling, 'ceiling', 'IfcCovering', {
          baseLevel: ceiling.base_level_id ?? ceiling.level_id,
          topLevel: ceiling.top_level_id ?? ceiling.associated_level_id ?? null,
          predefinedType: 'CEILING',
        })
      ),
    roofs: cloneItems(snapshot.roofs)
      .map(withNormalizedLevel)
      .map((roof) =>
        semanticItem(roof, 'roof', 'IfcRoof', {
          baseLevel: roof.base_level_id ?? null,
          topLevel: roof.top_level_id ?? roof.level_id,
          closesVolume: Boolean(roof.closes_volume ?? true),
          boundedByWalls: Array.isArray(roof.bounded_by_wall_ids) ? roof.bounded_by_wall_ids : [],
        })
      ),
    openings: openings.map((opening) =>
      semanticItem(opening, String(opening.type || opening.kind || 'opening'), String(opening.ifc_class || (String(opening.id || '').toUpperCase().startsWith('WIN') ? 'IfcWindow' : 'IfcDoor')), {
        host: openingHostId(opening),
        hostType: opening.host_type ?? 'wall',
        cutsHost: Boolean(opening.wall_cut ?? true),
      })
    ),
    stairs: cloneItems(snapshot.stairs)
      .map(withNormalizedLevel)
      .map((stair) =>
        semanticItem(stair, 'stair', 'IfcStair', {
          baseLevel: stair.base_level_id,
          topLevel: stair.top_level_id,
        })
      ),
    terrain: cloneItems(snapshot.terrain)
      .map(withNormalizedLevel)
      .map((terrain) =>
        semanticItem(terrain, 'terrain', 'IfcGeographicElement', {
          source: terrain.source ?? terrain.layer ?? 'topos',
          level: terrain.level_id ?? 'site',
        })
      ),
    views: buildProjectViews(snapshot.layouts, revision),
    ifcModel,
  }
}

function deriveSyncedState(state: ProjectStoreState, patch: Partial<ProjectSceneSnapshot>) {
  const next = { ...patch }
  const doors = patch.doors ?? state.doors
  const windows = patch.windows ?? state.windows
  const walls = patch.walls ?? state.walls
  if (patch.doors || patch.windows) {
    next.openings = [...doors, ...windows].map(cloneItem)
  }

  if (patch.openings) {
    next.openings = cloneItems(patch.openings)
  }

  if (patch.slabs) {
    next.floors = cloneItems(patch.slabs)
  }
  if (patch.floors && !patch.slabs) {
    next.slabs = cloneItems(patch.floors)
  }
  if (patch.pools) {
    next.pool = cloneItems(patch.pools)
  }
  if (patch.pool && !patch.pools) {
    next.pools = cloneItems(patch.pool)
  }
  if (patch.walls || patch.doors || patch.windows || patch.openings) {
    const syncedDoors = patch.doors ?? doors
    const syncedWindows = patch.windows ?? windows
    const openingItems = patch.openings ?? [...syncedDoors, ...syncedWindows]
    if (patch.walls) {
      next.walls = cloneItems(walls)
    }
    next.openings = cloneItems(openingItems)
  }
  return next
}

function idsFor(items: ProjectItem[] = []): Set<string> {
  return new Set(items.map((item) => String(item?.id || '')).filter(Boolean))
}

function itemMap(items: ProjectItem[] = []): Map<string, ProjectItem> {
  const byId = new Map<string, ProjectItem>()
  items.forEach((item) => {
    const id = String(item?.id || '')
    if (id) byId.set(id, item)
  })
  return byId
}

function inferDependencyEvents(before: ProjectSceneSnapshot, after: ProjectSceneSnapshot, patch: Partial<ProjectSceneSnapshot>): VestaBimEvent[] {
  const events: VestaBimEvent[] = []
  const beforeWalls = itemMap(before.walls)
  const afterWalls = itemMap(after.walls)
  const beforeWallIds = idsFor(before.walls)
  const afterWallIds = idsFor(after.walls)

  if (patch.walls) {
    beforeWallIds.forEach((wallId) => {
      if (!afterWallIds.has(wallId)) {
        events.push({ event: 'WALL_DELETED', payload: { wallId, id: wallId } })
      }
    })
    afterWallIds.forEach((wallId) => {
      const previous = beforeWalls.get(wallId)
      const next = afterWalls.get(wallId)
      if (!previous || projectItemSignature(previous) !== projectItemSignature(next ?? {})) {
        events.push({ event: 'WALL_UPDATED', payload: { wallId, id: wallId } })
      }
    })
  }

  const registerOpeningEvents = (resource: 'doors' | 'windows') => {
    if (!patch[resource]) return
    const previous = itemMap(before[resource])
    const next = itemMap(after[resource])
    next.forEach((opening, openingId) => {
      if (!previous.has(openingId)) {
        events.push({
          event: 'OPENING_ADDED',
          payload: {
            openingId,
            id: openingId,
            wallId: openingHostId(opening),
            resource,
          },
        })
      }
    })
  }

  registerOpeningEvents('doors')
  registerOpeningEvents('windows')

  return events
}

function applyDependencyEvents(
  before: ProjectSceneSnapshot,
  patched: ProjectSceneSnapshot,
  events: VestaBimEvent[]
): ProjectSceneSnapshot {
  if (!events.length) {
    return patched
  }
  let snapshot = patched
  events.forEach((event) => {
    const nodeId = String(event.payload.wallId || event.payload.openingId || event.payload.id || '')
    if (!nodeId) return
    const result = updateModelFrom(snapshot, nodeId, {
      graph: buildDependencyGraph(event.event === 'WALL_DELETED' ? before : snapshot),
      event,
      eventBus: vestaBimEventBus,
    })
    snapshot = result.snapshot
  })
  return snapshot
}

function commitProjectPatch(
  state: ProjectStoreState,
  patch: Partial<ProjectSceneSnapshot>
): Partial<ProjectStoreState> {
  const baseSnapshot = projectSnapshotFromState(state)
  const syncedPatch = deriveSyncedState(state, patch)
  const patched = {
    ...baseSnapshot,
    ...syncedPatch,
  }
  const events = inferDependencyEvents(baseSnapshot, patched, patch)
  const dependencySnapshot = applyDependencyEvents(baseSnapshot, patched, events)
  const lastEvent = events.at(-1)
  const snapshot = normalizeVestaParametricSnapshot(dependencySnapshot, {
    userActionNodeId: String(lastEvent?.payload.wallId || lastEvent?.payload.openingId || lastEvent?.payload.id || ''),
  })
  snapshot.layouts = mergeDefaultProjectViews(snapshot.layouts)
  const revision = Number(state.revision ?? 0) + 1
  const ifcModel = buildIfcModel(snapshot, revision)
  return {
    ...snapshot,
    revision,
    ifcModel,
    bimModel: buildBimModel(snapshot, revision, ifcModel),
  }
}

function itemsForResourceFromState(resourceKey: string, state: ProjectSceneSnapshot): ProjectItem[] {
  const key = canonicalResourceKey(resourceKey)
  if (!key) {
    return []
  }
  return state[key] ?? []
}

export function getProjectItemsForResource(resourceKey: string): ProjectItem[] {
  return cloneItems(itemsForResourceFromState(resourceKey, useProjectStore.getState()))
}

export function mergeProjectStoreIntoResources(
  itemsByResource: Record<string, ProjectItem[]>,
  resourceKeys: string[]
): Record<string, ProjectItem[]> {
  const state = useProjectStore.getState()
  const next: Record<string, ProjectItem[]> = { ...itemsByResource }
  resourceKeys.forEach((resourceKey) => {
    const storeItems = itemsForResourceFromState(resourceKey, state)
    if (storeItems.length) {
      next[resourceKey] = mergeById(next[resourceKey] ?? [], storeItems)
    } else if (!Array.isArray(next[resourceKey])) {
      next[resourceKey] = []
    }
  })
  return next
}

export function getProjectSceneSnapshot(): ProjectSceneSnapshot {
  const state = useProjectStore.getState()
  return {
    walls: cloneItems(state.walls),
    openings: cloneItems(state.openings),
    doors: cloneItems(state.doors),
    windows: cloneItems(state.windows),
    furniture: cloneItems(state.furniture),
    terrain: cloneItems(state.terrain),
    pool: cloneItems(state.pool),
    pools: cloneItems(state.pools),
    spas: cloneItems(state.spas),
    waterFeatures: cloneItems(state.waterFeatures),
    floors: cloneItems(state.floors),
    slabs: cloneItems(state.slabs),
    ceilings: cloneItems(state.ceilings),
    stairs: cloneItems(state.stairs),
    roofs: cloneItems(state.roofs),
    ramps: cloneItems(state.ramps),
    rooms: cloneItems(state.rooms),
    guides: cloneItems(state.guides),
    levels: cloneItems(state.levels),
    layouts: mergeDefaultProjectViews(state.layouts),
  }
}

const INITIAL_PROJECT = buildInitialProjectSnapshot()
const INITIAL_IFC_MODEL = buildIfcModel(INITIAL_PROJECT, 0)

export const useProjectStore = create<ProjectStoreState>()((set, get) => ({
  ...INITIAL_PROJECT,
  revision: 0,
  ifcModel: INITIAL_IFC_MODEL,
  bimModel: buildBimModel(INITIAL_PROJECT, 0, INITIAL_IFC_MODEL),

  replaceBucket: (resourceKey, items) => {
    const key = canonicalResourceKey(resourceKey)
    if (!key) {
      return
    }
    const cloned = cloneItems(items)
    set((state) => {
      const currentItems = state[key] ?? []
      if (projectItemArraysEqual(currentItems, cloned)) {
        return state
      }
      return commitProjectPatch(state, { [key]: cloned })
    })
  },

  upsertMany: (resourceKey, items) => {
    if (!items.length) {
      return
    }
    const key = canonicalResourceKey(resourceKey)
    if (!key) {
      return
    }
    set((state) => {
      const currentItems = state[key] ?? []
      const merged = mergeById(currentItems, items)
      if (projectItemArraysEqual(currentItems, merged)) {
        return state
      }
      return commitProjectPatch(state, { [key]: merged })
    })
  },

  upsertItem: (resourceKey, item) => {
    get().upsertMany(resourceKey, [item])
  },

  removeItem: (resourceKey, itemId) => {
    const key = canonicalResourceKey(resourceKey)
    const normalizedId = String(itemId || '')
    if (!key || !normalizedId) {
      return
    }
    set((state) => {
      const currentItems = state[key] ?? []
      const nextItems = currentItems.filter((item) => String(item?.id || '') !== normalizedId)
      if (projectItemArraysEqual(currentItems, nextItems)) {
        return state
      }
      return commitProjectPatch(state, { [key]: cloneItems(nextItems) })
    })
  },

  mergeItemsByResource: (itemsByResource) => {
    Object.entries(itemsByResource).forEach(([resourceKey, items]) => {
      if (Array.isArray(items) && items.length) {
        get().upsertMany(resourceKey, items)
      }
    })
  },

  assignElementToLevel: (resourceKey, itemId, levelId) => {
    const key = canonicalResourceKey(resourceKey)
    const normalizedId = String(itemId || '')
    if (!key || !normalizedId) {
      return
    }
    set((state) => {
      const currentItems = state[key] ?? []
      const nextItems = currentItems.map((item) =>
        String(item?.id || '') === normalizedId ? assignElementToLevel(item, levelId) : cloneItem(item)
      )
      if (projectItemArraysEqual(currentItems, nextItems)) {
        return state
      }
      return commitProjectPatch(state, { [key]: nextItems })
    })
  },

  updateIFCModel: () =>
    set((state) => {
      const revision = Number(state.revision ?? 0) + 1
      const snapshot = projectSnapshotFromState(state)
      snapshot.layouts = mergeDefaultProjectViews(snapshot.layouts)
      const ifcModel = buildIfcModel(snapshot, revision)
      return {
        revision,
        layouts: snapshot.layouts,
        ifcModel,
        bimModel: buildBimModel(snapshot, revision, ifcModel),
      }
    }),

  broadcastToModules: () => {
    get().updateIFCModel()
  },

  resetProject: () =>
    set((state) => {
      const revision = Number(state.revision ?? 0) + 1
      const emptyProject = normalizeVestaParametricSnapshot(EMPTY_PROJECT)
      emptyProject.layouts = mergeDefaultProjectViews(emptyProject.layouts)
      const ifcModel = buildIfcModel(emptyProject, revision)
      return {
        ...emptyProject,
        revision,
        ifcModel,
        bimModel: buildBimModel(emptyProject, revision, ifcModel),
      }
    }),
}))

export const ProjectStore = useProjectStore

interface ProjectDocumentationCache {
  revision: number
  documentation: VestaDocumentationPackage
}

let projectDocumentationCache: ProjectDocumentationCache | null = null
let projectDocumentationTimer: ReturnType<typeof setTimeout> | null = null

export function regenerateProjectDocumentation(state: ProjectStoreState = useProjectStore.getState()): VestaDocumentationPackage {
  const documentation = generateVestaDocumentationPackage(projectSnapshotFromState(state), {
    sourceModelRevision: Number(state.revision ?? 0),
  })
  projectDocumentationCache = {
    revision: Number(state.revision ?? 0),
    documentation,
  }
  return documentation
}

export function getProjectDocumentationPackage(): VestaDocumentationPackage {
  const state = useProjectStore.getState()
  const revision = Number(state.revision ?? 0)
  if (projectDocumentationCache?.revision === revision) {
    return projectDocumentationCache.documentation
  }
  return regenerateProjectDocumentation(state)
}

function scheduleProjectDocumentationRegeneration(
  state: ProjectStoreState = useProjectStore.getState(),
  debounceMs = 16
): void {
  if (projectDocumentationTimer) {
    clearTimeout(projectDocumentationTimer)
  }
  projectDocumentationTimer = setTimeout(() => {
    projectDocumentationTimer = null
    regenerateProjectDocumentation(state)
  }, Math.max(0, debounceMs))
}

export function onProjectModelChange(
  handler: (documentation: VestaDocumentationPackage, state: ProjectStoreState) => void,
  options: { debounceMs?: number } = {}
): () => void {
  let timer: ReturnType<typeof setTimeout> | null = null
  const debounceMs = Math.max(0, Number(options.debounceMs ?? 16))
  return useProjectStore.subscribe((state, previousState) => {
    if (state.revision === previousState.revision) return
    if (timer) clearTimeout(timer)
    timer = setTimeout(() => {
      timer = null
      handler(regenerateProjectDocumentation(state), state)
    }, debounceMs)
  })
}

export function triggerGlobalRerender(): void {
  if (typeof window === 'undefined') {
    return
  }
  const state = useProjectStore.getState()
  window.dispatchEvent(
    new CustomEvent('aurion:project-store-rerender', {
      detail: {
        revision: state.revision,
        snapshot: getProjectSceneSnapshot(),
        ifcModel: state.ifcModel,
        bimModel: state.bimModel,
      },
    })
  )
}

export function subscribe(
  store: typeof ProjectStore = ProjectStore,
  callback: (state: ProjectStoreState) => void = (state) => {
    scheduleProjectDocumentationRegeneration(state)
    persistProjectSnapshot(projectSnapshotFromState(state))
    triggerGlobalRerender()
  }
): () => void {
  return store.subscribe((state, previousState) => {
    if (state.revision !== previousState.revision) {
      callback(state)
    }
  })
}

if (typeof window !== 'undefined') {
  subscribe(ProjectStore)
}
