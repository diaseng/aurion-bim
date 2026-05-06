export interface VestaSeedLevel {
  id: string
  name: string
  elevation_m: number
}

export interface VestaSeedGrid {
  id: string
  axis: 'X' | 'Y'
  x1: number
  y1: number
  x2: number
  y2: number
  label?: string
}

export interface VestaSeedWall {
  id: string
  level_id: string
  x1: number
  y1: number
  x2: number
  y2: number
  height_m: number
  thickness_m: number
  material: string
  sinapi_code?: string
}

export interface VestaSeedDoor {
  id: string
  level_id: string
  wall_id: string
  offset_m: number
  width_m: number
  height_m: number
  thickness_m?: number
  frame_m?: number
  material?: string
  sinapi_code?: string
}

export interface VestaSeedWindow {
  id: string
  level_id: string
  wall_id: string
  offset_m: number
  sill_m: number
  width_m: number
  height_m: number
  thickness_m?: number
  frame_m?: number
  material?: string
  sinapi_code?: string
}

export interface VestaSeedSlab {
  id: string
  level_id: string
  polygon: Array<[number, number]>
  thickness_m: number
  material: string
  sinapi_code?: string
}

export interface VestaSeedRoof {
  id: string
  level_id: string
  footprint: Array<[number, number]>
  height_m: number
  thickness_m: number
  material: string
}

export interface VestaSeedRamp {
  id: string
  base_level_id: string
  top_level_id?: string
  path_start: [number, number]
  path_end: [number, number]
  width_m: number
  rise_m: number
  run_m?: number
  thickness_m?: number
  material?: string
}

export interface VestaSeedRoom {
  id: string
  level_id: string
  name: string
  polygon: Array<[number, number]>
  height_m: number
}

export interface VestaSeedCatalogPlacement {
  asset_id: string
  discipline?: string
  category?: string
  position?: [number, number, number]
  rotation_deg?: number
  quantity?: number
}

export interface VestaSeedModuleHandoff {
  module: string
  status: string
  notes?: string
}

export interface VestaSceneSeed {
  seed_id: string
  template_id?: string
  label: string
  source_type: 'small_bim_editor_demo' | 'template_payload' | 'project_entry_bootstrap'
  source_path?: string
  reference_mode?: string
  created_at: string
  project: {
    id: string
    name: string
    use_type?: string
    domain?: string
  }
  levels: VestaSeedLevel[]
  grids?: VestaSeedGrid[]
  walls: VestaSeedWall[]
  doors?: VestaSeedDoor[]
  windows?: VestaSeedWindow[]
  slabs?: VestaSeedSlab[]
  roofs?: VestaSeedRoof[]
  ramps?: VestaSeedRamp[]
  rooms?: VestaSeedRoom[]
  zones?: Array<Record<string, unknown>>
  catalog_placements?: VestaSeedCatalogPlacement[]
  cost_seed?: Record<string, unknown> | null
  orientation_seed?: Record<string, unknown> | null
  module_handoffs?: VestaSeedModuleHandoff[]
  preview_metrics?: Record<string, number | string>
}

export interface SmallBimDemoWall {
  id: string
  start: [number, number]
  end: [number, number]
}

export interface SmallBimDemoOpening {
  id: string
  kind: 'door' | 'window'
  position: [number, number]
  width: number
  height: number
}

export interface SmallBimDemoSurface {
  id: string
  kind: 'floor' | 'roof'
  points: Array<[number, number]>
}

export interface SmallBimCostPreview {
  total: number
  wallLength: number
  floorArea: number
  roofArea: number
}

export interface BuildSmallBimSeedInput {
  referenceMode: 'dxf' | 'ifc'
  walls: SmallBimDemoWall[]
  openings: SmallBimDemoOpening[]
  surfaces: SmallBimDemoSurface[]
  costPreview: SmallBimCostPreview
}

export interface ProjectEntrySeedInput {
  projectId: string
  projectName: string
  useType?: string
}

export const PENDING_VESTA_SEED_STORAGE_KEY = 'aurion.vesta.pending_seed'

const GRID_UNIT_M = 0.25

function toMeters(value: number): number {
  return Number((value * GRID_UNIT_M).toFixed(3))
}

function wallLengthMeters(wall: SmallBimDemoWall): number {
  return Number(
    Math.hypot(wall.end[0] - wall.start[0], wall.end[1] - wall.start[1]) * GRID_UNIT_M
  )
}

function polygonBounds(points: Array<[number, number]>): {
  minX: number
  minY: number
  maxX: number
  maxY: number
} {
  const xs = points.map((point) => point[0])
  const ys = points.map((point) => point[1])
  return {
    minX: Math.min(...xs),
    minY: Math.min(...ys),
    maxX: Math.max(...xs),
    maxY: Math.max(...ys),
  }
}

function perimeterGridOffset(
  point: [number, number],
  wall: SmallBimDemoWall
): number {
  const dx = point[0] - wall.start[0]
  const dy = point[1] - wall.start[1]
  const wallDx = wall.end[0] - wall.start[0]
  const wallDy = wall.end[1] - wall.start[1]
  const length = Math.hypot(wallDx, wallDy) || 1
  const projection = (dx * wallDx + dy * wallDy) / length
  return Math.max(0, projection)
}

function closestWall(
  opening: SmallBimDemoOpening,
  walls: SmallBimDemoWall[]
): SmallBimDemoWall | null {
  if (!walls.length) {
    return null
  }
  let best: { wall: SmallBimDemoWall; distance: number } | null = null
  walls.forEach((wall) => {
    const midX = (wall.start[0] + wall.end[0]) * 0.5
    const midY = (wall.start[1] + wall.end[1]) * 0.5
    const distance = Math.hypot(opening.position[0] - midX, opening.position[1] - midY)
    if (!best || distance < best.distance) {
      best = { wall, distance }
    }
  })
  return best?.wall ?? null
}

export function buildProjectEntrySeed(input: ProjectEntrySeedInput): VestaSceneSeed {
  const projectId = String(input.projectId || `prj_${Date.now().toString(36).toUpperCase()}`)
  const projectName = String(input.projectName || 'Novo Projeto')
  return {
    seed_id: `project_entry_${Date.now().toString(36).toUpperCase()}`,
    label: `${projectName} - cena inicial`,
    source_type: 'project_entry_bootstrap',
    created_at: new Date().toISOString(),
    project: {
      id: projectId,
      name: projectName,
      use_type: input.useType || 'residential',
      domain: 'architecture',
    },
    levels: [{ id: 'L1', name: 'Nivel 01', elevation_m: 0 }],
    grids: [
      {
        id: 'A',
        axis: 'X',
        x1: -8,
        y1: -8,
        x2: -8,
        y2: 8,
        label: 'A',
      },
      {
        id: '1',
        axis: 'Y',
        x1: -8,
        y1: -8,
        x2: 8,
        y2: -8,
        label: '1',
      },
    ],
    walls: [],
    doors: [],
    windows: [],
    slabs: [],
    roofs: [],
    rooms: [],
    zones: [
      {
        id: 'ENTRY_ZONE_01',
        role: 'editable_canvas',
        name: 'Canvas inicial',
      },
    ],
    catalog_placements: [],
    cost_seed: {
      uf: 'SP',
      month: '2026-03',
      source: 'project_entry_bootstrap',
      preview_total_brl: 0,
    },
    orientation_seed: {
      north_deg: 0,
      facade_axis: 'entry_axis',
      source: 'project_entry_bootstrap',
    },
    module_handoffs: [
      { module: 'vesta', status: 'ready', notes: 'canvas inicial preparado' },
      { module: 'saturno', status: 'pending', notes: 'aguardando elementos BIM' },
      { module: 'vulcano', status: 'pending', notes: 'aguardando paredes e lajes' },
    ],
    preview_metrics: {
      wall_length_m: 0,
      floor_area_m2: 0,
      roof_area_m2: 0,
      element_count: 0,
      grid_count: 2,
      level_count: 1,
    },
  }
}

export function buildSmallBimSceneSeed(input: BuildSmallBimSeedInput): VestaSceneSeed {
  const walls = input.walls.map<VestaSeedWall>((wall) => ({
    id: wall.id,
    level_id: 'L1',
    x1: toMeters(wall.start[0]),
    y1: toMeters(wall.start[1]),
    x2: toMeters(wall.end[0]),
    y2: toMeters(wall.end[1]),
    height_m: 2.8,
    thickness_m: 0.15,
    material: 'Concrete Block',
    sinapi_code: 'SINAPI_WALL_DEMO',
  }))

  const floor = input.surfaces.find((surface) => surface.kind === 'floor')
  const floorBounds = floor ? polygonBounds(floor.points) : null
  const roof = input.surfaces.find((surface) => surface.kind === 'roof')

  const doors: VestaSeedDoor[] = []
  const windows: VestaSeedWindow[] = []

  input.openings.forEach((opening) => {
    const wall = closestWall(opening, input.walls)
    const wallId = wall?.id || walls[0]?.id || 'W1'
    const offset = wall ? toMeters(perimeterGridOffset(opening.position, wall)) : 1
    if (opening.kind === 'door') {
      doors.push({
        id: opening.id,
        level_id: 'L1',
        wall_id: wallId,
        offset_m: offset,
        width_m: toMeters(opening.width),
        height_m: 2.1,
        thickness_m: 0.04,
        frame_m: 0.06,
        material: 'Wood',
        sinapi_code: 'SINAPI_DOOR_DEMO',
      })
      return
    }
    windows.push({
      id: opening.id,
      level_id: 'L1',
      wall_id: wallId,
      offset_m: offset,
      sill_m: 1.1,
      width_m: Math.max(0.8, toMeters(opening.height)),
      height_m: 1,
      thickness_m: 0.04,
      frame_m: 0.06,
      material: 'Aluminum',
      sinapi_code: 'SINAPI_WINDOW_DEMO',
    })
  })

  return {
    seed_id: `small_demo_${Date.now().toString(36).toUpperCase()}`,
    label: 'Small BIM Editor Demo',
    source_type: 'small_bim_editor_demo',
    reference_mode: input.referenceMode,
    created_at: new Date().toISOString(),
    project: {
      id: 'small_bim_demo_project',
      name: 'Small BIM Editor Demo',
      use_type: 'residential',
      domain: 'architecture',
    },
    levels: [
      { id: 'L1', name: 'Nivel 01', elevation_m: 0 },
      { id: 'L2', name: 'Cobertura', elevation_m: 3.2 },
    ],
    grids: floorBounds
      ? [
          {
            id: 'A',
            axis: 'X',
            x1: toMeters(floorBounds.minX),
            y1: toMeters(floorBounds.minY) - 0.8,
            x2: toMeters(floorBounds.minX),
            y2: toMeters(floorBounds.maxY) + 0.8,
            label: 'A',
          },
          {
            id: '1',
            axis: 'Y',
            x1: toMeters(floorBounds.minX) - 0.8,
            y1: toMeters(floorBounds.minY),
            x2: toMeters(floorBounds.maxX) + 0.8,
            y2: toMeters(floorBounds.minY),
            label: '1',
          },
        ]
      : [],
    walls,
    doors,
    windows,
    slabs: input.surfaces
      .filter((surface) => surface.kind === 'floor')
      .map((surface) => ({
        id: surface.id,
        level_id: 'L1',
        polygon: surface.points.map((point) => [toMeters(point[0]), toMeters(point[1])] as [number, number]),
        thickness_m: 0.12,
        material: 'Concrete',
        sinapi_code: 'SINAPI_SLAB_DEMO',
      })),
    roofs: input.surfaces
      .filter((surface) => surface.kind === 'roof')
      .map((surface) => ({
        id: surface.id,
        level_id: 'L2',
        footprint: surface.points.map((point) => [toMeters(point[0]), toMeters(point[1])] as [number, number]),
        height_m: 1.2,
        thickness_m: 0.08,
        material: 'Ceramic Tile',
      })),
    rooms:
      floor && floorBounds
        ? [
            {
              id: 'ROOM_DEMO_01',
              level_id: 'L1',
              name: input.referenceMode === 'ifc' ? 'Sala demo IFC' : 'Sala demo DXF',
              polygon: floor.points.map((point) => [toMeters(point[0]), toMeters(point[1])] as [number, number]),
              height_m: 2.8,
            },
          ]
        : [],
    zones: [
      {
        id: 'ZONE_DEMO_01',
        name: input.referenceMode === 'ifc' ? 'Contexto IFC' : 'Base DXF',
        role: 'reference_overlay',
      },
    ],
    catalog_placements: [
      {
        asset_id: 'vesta_windows_window_sliding_120_001',
        discipline: 'vesta',
        category: 'window',
        quantity: windows.length || 1,
      },
      {
        asset_id: 'vesta_doors_door_single_090_001',
        discipline: 'vesta',
        category: 'door',
        quantity: doors.length || 1,
      },
    ],
    cost_seed: {
      uf: 'SP',
      month: '2026-03',
      source: 'small_bim_editor_demo',
      preview_total_brl: Number(input.costPreview.total.toFixed(2)),
    },
    orientation_seed: {
      north_deg: 0,
      facade_axis: 'south_entry',
      reference_mode: input.referenceMode,
    },
    module_handoffs: [
      { module: 'vesta', status: 'ready', notes: 'authoring seed compatible' },
      { module: 'mercurio', status: 'reference_ready', notes: input.referenceMode.toUpperCase() },
      { module: 'saturno', status: 'preview_ready', notes: 'cost seed attached' },
      { module: 'vulcano', status: 'suggested', notes: 'walls and slabs available' },
      { module: 'jupiter', status: 'suggested', notes: 'openings and room shell available' },
      { module: 'netuno', status: 'suggested', notes: 'room shell available' },
    ],
    preview_metrics: {
      wall_length_m: Number(input.costPreview.wallLength.toFixed(2)),
      floor_area_m2: Number(input.costPreview.floorArea.toFixed(2)),
      roof_area_m2: Number(input.costPreview.roofArea.toFixed(2)),
      element_count:
        walls.length +
        doors.length +
        windows.length +
        input.surfaces.length,
      longest_wall_m: Number(
        Math.max(...input.walls.map((wall) => wallLengthMeters(wall)), 0).toFixed(2)
      ),
    },
  }
}

export function savePendingVestaSeed(seed: VestaSceneSeed): void {
  if (typeof window === 'undefined') {
    return
  }
  window.localStorage.setItem(PENDING_VESTA_SEED_STORAGE_KEY, JSON.stringify(seed))
}

export function loadPendingVestaSeed(): VestaSceneSeed | null {
  if (typeof window === 'undefined') {
    return null
  }
  const raw = window.localStorage.getItem(PENDING_VESTA_SEED_STORAGE_KEY)
  if (!raw) {
    return null
  }
  try {
    return JSON.parse(raw) as VestaSceneSeed
  } catch {
    return null
  }
}

export function clearPendingVestaSeed(): void {
  if (typeof window === 'undefined') {
    return
  }
  window.localStorage.removeItem(PENDING_VESTA_SEED_STORAGE_KEY)
}

export function summarizeVestaSeed(seed: VestaSceneSeed | null): string {
  if (!seed) {
    return 'Nenhuma seed carregada.'
  }
  const elementCount =
    (seed.walls?.length ?? 0) +
    (seed.doors?.length ?? 0) +
    (seed.windows?.length ?? 0) +
    (seed.slabs?.length ?? 0) +
    (seed.roofs?.length ?? 0)
  return `${seed.label} | ${elementCount} elementos | origem ${seed.source_type}`
}
