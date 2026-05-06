import type { APIResponse } from '@/types'
import {
  buildDependencyGraph,
  createVestaBimEventBus,
  normalizeVestaParametricSnapshot,
  updateModelFrom,
  type VestaBimEvent,
  type VestaParametricSnapshot,
} from '@/modules/shared/vestaParametricCore'

interface DemoState {
  levels: Array<Record<string, any>>
  walls: Array<Record<string, any>>
  doors: Array<Record<string, any>>
  windows: Array<Record<string, any>>
  floors: Array<Record<string, any>>
  slabs: Array<Record<string, any>>
  ceilings: Array<Record<string, any>>
  roofs: Array<Record<string, any>>
  stairs: Array<Record<string, any>>
  ramps: Array<Record<string, any>>
  rooms: Array<Record<string, any>>
  guides: Array<Record<string, any>>
  constraints: Array<Record<string, any>>
  views: Array<Record<string, any>>
  furniture: Array<Record<string, any>>
  pools: Array<Record<string, any>>
  spas: Array<Record<string, any>>
  waterFeatures: Array<Record<string, any>>
  feedback: Array<Record<string, any>>
}

const stateBySession = new Map<string, DemoState>()

const CATALOG_ITEMS = [
  {
    id: 'demo-vesta-wall-brick-14cm',
    item_id: 'demo-vesta-wall-brick-14cm',
    name: 'Parede alvenaria 14cm',
    discipline: 'vesta',
    category: 'wall',
    family_id: 'wall_brick_14cm',
    family_type: 'wall_brick_14cm',
    version: 'demo',
    proxy_type: 'wall',
    default_parameters: { height_m: 2.8, thickness_m: 0.14 },
    dimensions: { width: 3.6, depth: 0.14, height: 2.8 },
    asset_representations: {},
    tags: ['vesta', 'wall', 'catalog-reduced'],
    source_type: 'real_catalog_reduced',
    placeholder: false,
    generation_metadata: {},
    ifc_class: 'IfcWall',
    sinapi_code: 'SINAPI_001',
    lod: 100,
  },
  {
    id: 'demo-lares-sofa',
    item_id: 'demo-lares-sofa',
    name: 'Sofa compacto',
    discipline: 'interior',
    category: 'furniture',
    family_id: 'furniture_compact_sofa',
    family_type: 'sofa',
    version: 'demo',
    proxy_type: 'sofa',
    default_parameters: { furniture_type: 'sofa', dimensions: [1.8, 0.9, 0.85], material: 'fabric' },
    dimensions: { width: 1.8, depth: 0.9, height: 0.85 },
    asset_representations: {},
    tags: ['interior', 'lares', 'catalog-reduced'],
    source_type: 'real_catalog_reduced',
    placeholder: false,
    generation_metadata: {},
    ifc_class: 'IfcFurniture',
    lod: 200,
  },
  {
    id: 'demo-lares-table',
    item_id: 'demo-lares-table',
    name: 'Mesa de jantar',
    discipline: 'interior',
    category: 'furniture',
    family_id: 'furniture_meeting_table',
    family_type: 'table',
    version: 'demo',
    proxy_type: 'table',
    default_parameters: { furniture_type: 'table', dimensions: [1.6, 0.9, 0.76], material: 'wood' },
    dimensions: { width: 1.6, depth: 0.9, height: 0.76 },
    asset_representations: {},
    tags: ['interior', 'lares', 'catalog-reduced'],
    source_type: 'real_catalog_reduced',
    placeholder: false,
    generation_metadata: {},
    ifc_class: 'IfcFurniture',
    lod: 200,
  },
  {
    id: 'demo-naiade-pool',
    item_id: 'demo-naiade-pool',
    name: 'Piscina retangular',
    discipline: 'naiade',
    category: 'pool',
    family_id: 'naiade_pool',
    family_type: 'rectangular_pool',
    version: 'demo',
    proxy_type: 'pool',
    default_parameters: { length_m: 8, width_m: 3, depth_m: 1.4, pool_type: 'rectangular_pool' },
    dimensions: { width: 8, depth: 3, height: 1.4 },
    asset_representations: {},
    tags: ['naiade', 'pool', 'product-fallback'],
    source_type: 'product_fallback',
    placeholder: false,
    generation_metadata: {},
    ifc_class: 'IfcElementAssembly',
    lod: 200,
  },
]

function emptyState(): DemoState {
  return {
    levels: [
      { id: 'level_0', name: 'Terreo', elevation_m: 0, ifc_class: 'IfcBuildingStorey' },
      { id: 'level_1', name: 'Superior', elevation_m: 3, ifc_class: 'IfcBuildingStorey' },
    ],
    walls: [],
    doors: [],
    windows: [],
    floors: [],
    slabs: [],
    ceilings: [],
    roofs: [],
    stairs: [],
    ramps: [],
    rooms: [],
    guides: [],
    constraints: [],
    views: [
      { id: 'view_plan_level_0', name: 'Planta - Terreo', view_type: 'floor_plan', level_id: 'level_0' },
      { id: 'view_3d_base', name: '3D', view_type: '3d', level_id: null },
      { id: 'view_section_base', name: 'Corte A', view_type: 'section', level_id: 'level_0', section_box: true },
      { id: 'view_elevation_base', name: 'Elevacao Norte', view_type: 'elevation', level_id: 'level_0' },
    ],
    furniture: [],
    pools: [],
    spas: [],
    waterFeatures: [],
    feedback: [],
  }
}

function stateForSession(sessionId: string): DemoState {
  const key = sessionId || 'default'
  if (!stateBySession.has(key)) {
    stateBySession.set(key, emptyState())
  }
  return stateBySession.get(key) ?? emptyState()
}

function parseEndpoint(endpoint: string): URL {
  return new URL(endpoint.startsWith('http') ? endpoint : `http://aurion.local${endpoint.startsWith('/') ? endpoint : `/${endpoint}`}`)
}

function parseBody(body: BodyInit | null | undefined): Record<string, any> {
  if (!body || typeof body !== 'string') {
    return {}
  }
  try {
    const parsed = JSON.parse(body)
    return parsed && typeof parsed === 'object' ? parsed : {}
  } catch {
    return {}
  }
}

function createdItem(prefix: string, bucket: Array<Record<string, any>>, payload: Record<string, any>): Record<string, any> {
  return {
    ...payload,
    id: payload.id || `${prefix}_${String(bucket.length + 1).padStart(3, '0')}`,
  }
}

function normalizeDemoState(state: DemoState): void {
  const normalized = normalizeVestaParametricSnapshot({
    levels: state.levels,
    walls: state.walls,
    doors: state.doors,
    windows: state.windows,
    floors: state.floors,
    slabs: state.slabs,
    ceilings: state.ceilings,
    roofs: state.roofs,
    stairs: state.stairs,
    constraints: state.constraints as any,
  })
  state.levels = cloneItems(normalized.levels ?? state.levels)
  state.walls = cloneItems(normalized.walls ?? state.walls)
  state.doors = cloneItems(normalized.doors ?? state.doors)
  state.windows = cloneItems(normalized.windows ?? state.windows)
  state.floors = cloneItems(normalized.floors ?? state.floors)
  state.slabs = cloneItems(normalized.slabs ?? state.slabs)
  state.ceilings = cloneItems(normalized.ceilings ?? state.ceilings)
  state.roofs = cloneItems(normalized.roofs ?? state.roofs)
  state.stairs = cloneItems(normalized.stairs ?? state.stairs)
}

function demoSnapshot(state: DemoState): VestaParametricSnapshot {
  return {
    levels: cloneItems(state.levels),
    walls: cloneItems(state.walls),
    doors: cloneItems(state.doors),
    windows: cloneItems(state.windows),
    floors: cloneItems(state.floors),
    slabs: cloneItems(state.slabs),
    ceilings: cloneItems(state.ceilings),
    roofs: cloneItems(state.roofs),
    stairs: cloneItems(state.stairs),
    constraints: cloneItems(state.constraints) as any,
  }
}

function applyDemoSnapshot(state: DemoState, snapshot: VestaParametricSnapshot): void {
  state.levels = cloneItems(snapshot.levels ?? state.levels)
  state.walls = cloneItems(snapshot.walls ?? state.walls)
  state.doors = cloneItems(snapshot.doors ?? state.doors)
  state.windows = cloneItems(snapshot.windows ?? state.windows)
  state.floors = cloneItems(snapshot.floors ?? state.floors)
  state.slabs = cloneItems(snapshot.slabs ?? state.slabs)
  state.ceilings = cloneItems(snapshot.ceilings ?? state.ceilings)
  state.roofs = cloneItems(snapshot.roofs ?? state.roofs)
  state.stairs = cloneItems(snapshot.stairs ?? state.stairs)
}

function runDemoDependencyEvent(
  state: DemoState,
  before: VestaParametricSnapshot,
  event: VestaBimEvent,
  nodeId: string
): void {
  const current = demoSnapshot(state)
  const result = updateModelFrom(current, nodeId, {
    graph: buildDependencyGraph(event.event === 'WALL_DELETED' ? before : current),
    event,
    eventBus: createVestaBimEventBus(),
  })
  applyDemoSnapshot(state, result.snapshot)
}

function cloneItem(item: Record<string, any>): Record<string, any> {
  return { ...item }
}

function cloneItems(items: Array<Record<string, any>>): Array<Record<string, any>> {
  return items.map(cloneItem)
}

function deleteById(bucket: Array<Record<string, any>>, itemId: string): Array<Record<string, any>> {
  return bucket.filter((item) => String(item.id) !== itemId)
}

function openingHostId(item: Record<string, any>): string {
  return String(item.wall_id ?? item.host_id ?? item.properties?.wall_id ?? item.properties?.host_id ?? '').trim()
}

function safeNumber(value: unknown, fallback = 0): number {
  const numeric = Number(value)
  return Number.isFinite(numeric) ? numeric : fallback
}

function wallLength(wall: Record<string, any>): number {
  const x1 = safeNumber(wall.x1)
  const y1 = safeNumber(wall.y1)
  const x2 = safeNumber(wall.x2)
  const y2 = safeNumber(wall.y2)
  return Math.hypot(x2 - x1, y2 - y1)
}

function wallDirection(wall: Record<string, any>): { dx: number; dy: number; length: number } {
  const length = wallLength(wall) || 1
  return {
    dx: (safeNumber(wall.x2) - safeNumber(wall.x1)) / length,
    dy: (safeNumber(wall.y2) - safeNumber(wall.y1)) / length,
    length,
  }
}

function translateWall(wall: Record<string, any>, dx: number, dy: number): Record<string, any> {
  return {
    ...wall,
    x1: Number((safeNumber(wall.x1) + dx).toFixed(3)),
    y1: Number((safeNumber(wall.y1) + dy).toFixed(3)),
    x2: Number((safeNumber(wall.x2) + dx).toFixed(3)),
    y2: Number((safeNumber(wall.y2) + dy).toFixed(3)),
  }
}

function rotateWall(wall: Record<string, any>, angleDeg: number, pivot: [number, number]): Record<string, any> {
  const radians = (angleDeg * Math.PI) / 180
  const cos = Math.cos(radians)
  const sin = Math.sin(radians)
  const rotate = (x: number, y: number) => {
    const dx = x - pivot[0]
    const dy = y - pivot[1]
    return [
      Number((pivot[0] + dx * cos - dy * sin).toFixed(3)),
      Number((pivot[1] + dx * sin + dy * cos).toFixed(3)),
    ]
  }
  const [x1, y1] = rotate(safeNumber(wall.x1), safeNumber(wall.y1))
  const [x2, y2] = rotate(safeNumber(wall.x2), safeNumber(wall.y2))
  return { ...wall, x1, y1, x2, y2 }
}

function polygonArea(points: Array<[number, number]>): number {
  if (points.length < 3) {
    return 0
  }
  let total = 0
  points.forEach((point, index) => {
    const next = points[(index + 1) % points.length]
    total += point[0] * next[1] - next[0] * point[1]
  })
  return Math.abs(total) * 0.5
}

function closedWallPolygon(walls: Array<Record<string, any>>): Array<[number, number]> {
  if (walls.length < 3) {
    return []
  }
  const points = walls.map((wall) => [safeNumber(wall.x1), safeNumber(wall.y1)] as [number, number])
  const last = walls[walls.length - 1]
  const first = walls[0]
  if (Math.hypot(safeNumber(last.x2) - safeNumber(first.x1), safeNumber(last.y2) - safeNumber(first.y1)) > 0.01) {
    return []
  }
  return points
}

function slabArea(slab: Record<string, any>): number {
  if (Array.isArray(slab.polygon)) {
    return polygonArea(
      slab.polygon
        .filter((point: unknown) => Array.isArray(point) && point.length >= 2)
        .map((point: any[]) => [safeNumber(point[0]), safeNumber(point[1])] as [number, number])
    )
  }
  return safeNumber(slab.width_m) * safeNumber(slab.depth_m)
}

function sceneMetrics(scene: Record<string, any>) {
  const walls = Array.isArray(scene.walls) ? scene.walls : []
  const slabs = Array.isArray(scene.slabs) ? scene.slabs : []
  const perimeter = walls.reduce((sum: number, wall: Record<string, any>) => sum + wallLength(wall), 0)
  const areaFromSlabs = slabs.reduce((sum: number, slab: Record<string, any>) => sum + slabArea(slab), 0)
  const area = areaFromSlabs || polygonArea(closedWallPolygon(walls))
  return {
    area,
    perimeter,
  }
}

function budgetFromScene(scene: Record<string, any>, month: string, uf: string) {
  const metrics = sceneMetrics(scene)
  const area = metrics.area > 0 ? metrics.area : 50
  const perimeter = metrics.perimeter
  const wallCost = Number((perimeter * 100).toFixed(2))
  const floorCost = Number((area * 1200).toFixed(2))
  const subtotal = Number((wallCost + floorCost).toFixed(2))

  return {
    ok: true,
    month,
    uf,
    items: [
      {
        id: 'DEMO-WALL-PERIMETER',
        name: 'Paredes por perimetro',
        qty: Number(perimeter.toFixed(2)),
        unit: 'm',
        price: 100,
        total: wallCost,
        category: 'walls',
        discipline: 'vesta',
        sinapi_code: 'DEMO-SINAPI-WALL',
        source: 'mock_sinapi_demo',
        quantity_method: 'sum(vesta.walls.length)',
      },
      {
        id: 'DEMO-FLOOR-AREA',
        name: 'Area de piso/laje',
        qty: Number(area.toFixed(2)),
        unit: 'm2',
        price: 1200,
        total: floorCost,
        category: 'slabs',
        discipline: 'vesta',
        sinapi_code: 'DEMO-SINAPI-FLOOR',
        source: 'mock_sinapi_demo',
        quantity_method: 'slab_area || closed_wall_polygon_area',
      },
    ],
    totals: {
      cost_subtotal: subtotal,
      missing_prices_count: 0,
      currency: 'BRL',
    },
    breakdown: {
      by_category: {
        walls: { total_cost: wallCost, items: 1 },
        slabs: { total_cost: floorCost, items: 1 },
      },
      by_discipline: {
        vesta: { total_cost: subtotal, items: 2 },
      },
    },
    regional_preview: {
      uf,
      month,
      sinapi_available: false,
      fallback_mode: 'mock_sinapi_demo',
    },
    cost_visual_status: 'demo_mock_prices_real_quantities',
    totalCost: subtotal,
    currency: 'BRL',
    generatedAt: new Date().toISOString(),
    sinapi_available: false,
  }
}

function catalogResponse(searchParams: URLSearchParams) {
  const discipline = String(searchParams.get('discipline') || '').toLowerCase()
  const query = String(searchParams.get('q') || '').toLowerCase()
  const items = CATALOG_ITEMS.filter((item) => {
    const itemDiscipline = String(item.discipline || '').toLowerCase()
    const disciplineMatch =
      !discipline ||
      itemDiscipline === discipline ||
      (discipline === 'interior' && itemDiscipline === 'lares') ||
      (discipline === 'lares' && itemDiscipline === 'interior')
    const text = `${item.name} ${item.category} ${item.family_type}`.toLowerCase()
    return disciplineMatch && (!query || text.includes(query))
  })
  return {
    registry_id: 'aurion-bim-browser-demo',
    generated_at: 'browser',
    items,
    count: items.length,
    disciplines: ['vesta', 'lares', 'naiade', 'saturno'],
    categories: Array.from(new Set(items.map((item) => item.category))),
  }
}

export function shouldUseBrowserDemoBackend(): boolean {
  return typeof window !== 'undefined' && window.__AURION_RUNTIME_CONFIG__?.browserMockBackend === true
}

export async function handleBrowserDemoApiRequest<T>(
  endpoint: string,
  options: RequestInit,
  sessionId: string
): Promise<APIResponse<T> | null> {
  if (!shouldUseBrowserDemoBackend()) {
    return null
  }

  const url = parseEndpoint(endpoint)
  const path = url.pathname
  const method = String(options.method || 'GET').toUpperCase()
  const body = parseBody(options.body)
  const state = stateForSession(sessionId)

  if (path === '/demo/reset' && method === 'POST') {
    stateBySession.set(sessionId || 'default', emptyState())
    return { data: { ok: true, reset: true } as T }
  }

  if (path === '/health' || path === '/api/health') {
    return { data: { status: 'ok', service: 'aurion-browser-demo', appMode: 'demo' } as T }
  }

  if (path === '/licensing/status') {
    return {
      data: {
        tenant_id: 'browser-demo',
        shell: {
          license_mode: 'public_demo',
          trial_active: true,
          entitlements: { vesta: true, lares: true, naiade: true, saturno: true },
        },
      } as T,
    }
  }

  if (path.startsWith('/licensing/')) {
    return { data: { ok: true, valid: true, mode: 'public_demo' } as T }
  }

  if (path === '/catalog/items' || path === '/catalog/marketplace') {
    return { data: catalogResponse(url.searchParams) as T }
  }

  if (path === '/vesta/scene/summary') {
    normalizeDemoState(state)
    const metrics = sceneMetrics(state)
    return {
      data: {
        counts: {
          levels: state.levels.length,
          walls: state.walls.length,
          floors: state.floors.length,
          slabs: state.slabs.length,
          ceilings: state.ceilings.length,
          stairs: state.stairs.length,
          doors: state.doors.length,
          windows: state.windows.length,
        },
        quantities: {
          floor_area_m2: Number(metrics.area.toFixed(2)),
          wall_perimeter_m: Number(metrics.perimeter.toFixed(2)),
          slab_area_m2: Number(metrics.area.toFixed(2)),
        },
      } as T,
    }
  }

  if (path === '/vesta/views' && method === 'GET') {
    return {
      data: {
        items: cloneItems(state.views),
        active_view_id: state.views[0]?.id ?? null,
        count: state.views.length,
      } as T,
    }
  }

  if (path === '/vesta/views/create' && method === 'POST') {
    const item = {
      id: body.id || `view_${String(body.view_type || 'floor_plan')}_${state.views.length + 1}`,
      name: body.name || String(body.view_type || 'Vista'),
      view_type: body.view_type || 'floor_plan',
      level_id: body.level_id ?? 'level_0',
      isolate_element_ids: Array.isArray(body.isolate_element_ids) ? body.isolate_element_ids : [],
      section_box: Boolean(body.section_box),
    }
    state.views.push(item)
    return { data: { item, items: cloneItems(state.views), active_view_id: item.id } as T }
  }

  if (path === '/vesta/solver/state' && method === 'GET') {
    return {
      data: {
        ok: true,
        relationship_count: state.constraints.length,
        relationships: state.constraints.map((constraint, index) => ({
          id: constraint.id || `C_${index + 1}`,
          type: String(constraint.type || 'parallel'),
          affected_elements: [constraint.wall_id_1, constraint.wall_id_2, constraint.wall_id].filter(Boolean),
          satisfied: true,
          solve_order: index + 1,
        })),
        all_satisfied: true,
        conflicts: [],
        unsatisfied_constraints: [],
        confidence_score: 1,
        stability: 'stable',
        applied_constraints: cloneItems(state.constraints),
        suggested_resolution: [],
        visualization: { lines: [], anchors: [], dependency_edges: [] },
        solve_order: state.constraints.map((constraint, index) => constraint.id || `C_${index + 1}`),
        deterministic: true,
        oscillation_detected: false,
        active_view: state.views[0] ?? null,
        active_view_id: state.views[0]?.id ?? null,
      } as T,
    }
  }

  if (path === '/vesta/solver/apply' && method === 'POST') {
    const params = body.params && typeof body.params === 'object' ? body.params : {}
    const relationship = String(body.relationship || 'parallel')
    const targetId = String(body.target_id || params.wall_id_2 || params.wall_id || '')
    const sourceId = String(params.wall_id_1 || targetId)
    const sourceWall = state.walls.find((wall) => String(wall.id) === sourceId)
    const targetWall = state.walls.find((wall) => String(wall.id) === targetId)
    const enrichedParams = { ...params }
    if (
      (relationship === 'parallel' || relationship === 'perpendicular') &&
      sourceWall &&
      targetWall &&
      enrichedParams.offset_x === undefined &&
      enrichedParams.offset_y === undefined
    ) {
      enrichedParams.offset_x = safeNumber(targetWall.x1) - safeNumber(sourceWall.x1)
      enrichedParams.offset_y = safeNumber(targetWall.y1) - safeNumber(sourceWall.y1)
    }
    state.constraints.push({
      id: `C_${relationship}_${state.constraints.length + 1}`,
      type: relationship,
      wall_id_1: enrichedParams.wall_id_1 || targetId,
      wall_id_2: enrichedParams.wall_id_2 || targetId,
      wall_id: enrichedParams.wall_id || targetId,
      params: enrichedParams,
    })
    normalizeDemoState(state)
    return { data: { ok: true, stability: 'stable', item: state.constraints.at(-1), relationship_count: state.constraints.length } as T }
  }

  if (path === '/vesta/grips/update' && method === 'POST') {
    const wallIndex = state.walls.findIndex((wall) => String(wall.id) === String(body.target_id))
    if (wallIndex >= 0) {
      const before = demoSnapshot(state)
      const wall = state.walls[wallIndex]
      if (body.grip_kind === 'move') {
        const delta = Array.isArray(body.delta) ? body.delta : [0, 0]
        state.walls[wallIndex] = translateWall(wall, safeNumber(delta[0]), safeNumber(delta[1]))
      } else if (body.grip_kind === 'rotate') {
        const pivot = Array.isArray(body.pivot)
          ? [safeNumber(body.pivot[0]), safeNumber(body.pivot[1])] as [number, number]
          : [(safeNumber(wall.x1) + safeNumber(wall.x2)) * 0.5, (safeNumber(wall.y1) + safeNumber(wall.y2)) * 0.5] as [number, number]
        state.walls[wallIndex] = rotateWall(wall, safeNumber(body.angle_deg, 90), pivot)
      } else if (body.grip_kind === 'vertex') {
        const position = Array.isArray(body.position) ? body.position : [wall.x2, wall.y2]
        state.walls[wallIndex] = {
          ...wall,
          ...(safeNumber(body.vertex_index) <= 0
            ? { x1: safeNumber(position[0]), y1: safeNumber(position[1]) }
            : { x2: safeNumber(position[0]), y2: safeNumber(position[1]) }),
        }
      }
      runDemoDependencyEvent(state, before, {
        event: 'WALL_UPDATED',
        payload: { wallId: body.target_id, id: body.target_id },
      }, String(body.target_id))
      const updated = state.walls.find((wallItem) => String(wallItem.id) === String(body.target_id)) ?? state.walls[wallIndex]
      return { data: { ok: true, updated: true, item: cloneItem(updated), stability: 'stable' } as T }
    }
    return { data: { ok: false, error: 'target not found' } as T }
  }

  if (path === '/vesta/transform/copy' && method === 'POST') {
    const ids = Array.isArray(body.target_ids) ? body.target_ids.map(String) : []
    const items = ids
      .map((id: string, index: number) => {
        const source = state.walls.find((wall) => String(wall.id) === id)
        if (!source) return null
        return {
          ...translateWall(source, safeNumber(body.dx), safeNumber(body.dy)),
          id: `${id}_${String(body.suffix || 'COPY')}_${String(index + 1).padStart(2, '0')}`,
          copied_from: id,
        }
      })
      .filter(Boolean) as Array<Record<string, any>>
    state.walls.push(...items)
    normalizeDemoState(state)
    return { data: { ok: true, created: true, items: cloneItems(items), count: items.length } as T }
  }

  if (path === '/vesta/transform/rotate' && method === 'POST') {
    const ids = Array.isArray(body.target_ids) ? body.target_ids.map(String) : []
    const items: Array<Record<string, any>> = []
    ids.forEach((id: string) => {
      const index = state.walls.findIndex((wall) => String(wall.id) === id)
      if (index < 0) return
      const wall = state.walls[index]
      const pivot = Array.isArray(body.pivot)
        ? [safeNumber(body.pivot[0]), safeNumber(body.pivot[1])] as [number, number]
        : [(safeNumber(wall.x1) + safeNumber(wall.x2)) * 0.5, (safeNumber(wall.y1) + safeNumber(wall.y2)) * 0.5] as [number, number]
      state.walls[index] = rotateWall(wall, safeNumber(body.angle_deg, 90), pivot)
      items.push(state.walls[index])
    })
    normalizeDemoState(state)
    return { data: { ok: true, updated: true, items: cloneItems(items), count: items.length } as T }
  }

  if (path === '/vesta/walls/split' && method === 'POST') {
    const index = state.walls.findIndex((wall) => String(wall.id) === String(body.wall_id))
    if (index >= 0) {
      const wall = state.walls[index]
      const direction = wallDirection(wall)
      const mid = {
        x: safeNumber(wall.x1) + direction.dx * direction.length * 0.5,
        y: safeNumber(wall.y1) + direction.dy * direction.length * 0.5,
      }
      const items = [
        { ...wall, id: `${wall.id}_SEG_01`, x2: Number(mid.x.toFixed(3)), y2: Number(mid.y.toFixed(3)), segmented_from: wall.id },
        { ...wall, id: `${wall.id}_SEG_02`, x1: Number(mid.x.toFixed(3)), y1: Number(mid.y.toFixed(3)), segmented_from: wall.id },
      ]
      if (!body.preserve_original) {
        state.walls.splice(index, 1, ...items)
      } else {
        state.walls.push(...items)
      }
      normalizeDemoState(state)
      return { data: { ok: true, created: true, deleted_original: !body.preserve_original, items: cloneItems(items), segment_count: 2 } as T }
    }
    return { data: { ok: false, error: 'wall not found' } as T }
  }

  const vestaMatch = path.match(/^\/vesta\/(levels|walls|doors|windows|floors|slabs|ceilings|roofs|stairs|ramps|rooms|guides)(?:\/([^/]+))?$/)
  if (vestaMatch) {
    const bucketName = vestaMatch[1] as keyof Pick<DemoState, 'levels' | 'walls' | 'doors' | 'windows' | 'floors' | 'slabs' | 'ceilings' | 'roofs' | 'stairs' | 'ramps' | 'rooms' | 'guides'>
    const itemId = vestaMatch[2]
    if (method === 'GET') {
      return { data: { items: cloneItems(state[bucketName]), count: state[bucketName].length } as T }
    }
    if (method === 'POST') {
      const before = demoSnapshot(state)
      const item = createdItem(bucketName.slice(0, -1).toUpperCase(), state[bucketName], body)
      state[bucketName].push(item)
      if (bucketName === 'doors' || bucketName === 'windows') {
        runDemoDependencyEvent(state, before, {
          event: 'OPENING_ADDED',
          payload: { openingId: item.id, id: item.id, wallId: openingHostId(item), resource: bucketName },
        }, String(item.id))
      } else if (bucketName === 'walls') {
        runDemoDependencyEvent(state, before, {
          event: 'WALL_UPDATED',
          payload: { wallId: item.id, id: item.id },
        }, String(item.id))
      } else {
        normalizeDemoState(state)
      }
      return { data: { item: cloneItem(item) } as T }
    }
    if (method === 'PUT' && itemId) {
      const before = demoSnapshot(state)
      const index = state[bucketName].findIndex((item) => String(item.id) === String(itemId))
      const merged: Record<string, any> = {
        ...(index >= 0 ? state[bucketName][index] : {}),
        ...(body && typeof body === 'object' ? body : {}),
        id: itemId,
      }
      if (index >= 0) {
        state[bucketName][index] = merged
      } else {
        state[bucketName].push(merged)
      }
      if (bucketName === 'doors' || bucketName === 'windows') {
        runDemoDependencyEvent(state, before, {
          event: 'OPENING_ADDED',
          payload: { openingId: merged.id, id: merged.id, wallId: openingHostId(merged), resource: bucketName },
        }, String(merged.id))
      } else if (bucketName === 'walls') {
        runDemoDependencyEvent(state, before, {
          event: 'WALL_UPDATED',
          payload: { wallId: merged.id, id: merged.id },
        }, String(merged.id))
      } else {
        normalizeDemoState(state)
      }
      return { data: { ok: true, updated: true, item: cloneItem(merged) } as T }
    }
    if (method === 'DELETE' && itemId) {
      const before = demoSnapshot(state)
      state[bucketName] = deleteById(state[bucketName], itemId) as any
      if (bucketName === 'walls') {
        runDemoDependencyEvent(state, before, {
          event: 'WALL_DELETED',
          payload: { wallId: itemId, id: itemId },
        }, String(itemId))
      } else {
        normalizeDemoState(state)
      }
      return { data: { ok: true } as T }
    }
  }

  if (path === '/lares/furniture') {
    if (method === 'GET') {
      const furniture = cloneItems(state.furniture)
      return { data: { furniture, items: furniture } as T }
    }
    if (method === 'POST') {
      const item = createdItem('FURNITURE', state.furniture, body)
      state.furniture.push(item)
      return { data: { item: cloneItem(item) } as T }
    }
  }

  const naiadeMatch = path.match(/^\/naiade\/(pools|spas|water-features)(?:\/([^/]+))?$/)
  if (naiadeMatch) {
    const bucketName = naiadeMatch[1] === 'water-features' ? 'waterFeatures' : naiadeMatch[1] as 'pools' | 'spas'
    const bucket = state[bucketName]
    const itemId = naiadeMatch[2]
    if (method === 'GET') {
      return { data: { items: cloneItems(bucket), count: bucket.length } as T }
    }
    if (method === 'POST') {
      const item = createdItem(bucketName === 'waterFeatures' ? 'WF' : bucketName.slice(0, -1).toUpperCase(), bucket, body)
      bucket.push(item)
      return { data: { item: cloneItem(item) } as T }
    }
    if (method === 'DELETE' && itemId) {
      state[bucketName] = deleteById(bucket, itemId) as any
      return { data: { ok: true } as T }
    }
  }

  if (path === '/naiade/water/summary') {
    return {
      data: {
        counts: {
          pools: state.pools.length,
          spas: state.spas.length,
          water_features: state.waterFeatures.length,
        },
        quantities: {},
      } as T,
    }
  }

  if (path === '/saturno/budget/from_vesta' || path === '/saturno/budget/from_scene') {
    return {
      data: budgetFromScene(body.scene || state, String(body.month || '2026-04'), String(body.uf || 'SP').toUpperCase()) as T,
    }
  }

  if (path.startsWith('/saturno/sinapi/search')) {
    return {
      data: {
        ok: true,
        query: url.searchParams.get('q') || '',
        month: url.searchParams.get('month') || '2026-04',
        uf: url.searchParams.get('uf') || 'SP',
        count: 2,
        items: [
          { code: 'DEMO-SINAPI-WALL', description: 'Composicao demo para paredes', unit: 'm', price: 185 },
          { code: 'DEMO-SINAPI-FLOOR', description: 'Composicao demo para piso/laje', unit: 'm2', price: 310 },
        ],
      } as T,
    }
  }

  if (path.endsWith('/revisions')) {
    return { data: [] as T }
  }

  if (path.startsWith('/projects') || path.startsWith('/registry') || path.startsWith('/system') || path.startsWith('/engines')) {
    return { data: { items: [], count: 0 } as T }
  }

  if (method !== 'GET') {
    return { data: { ok: true, demo: true } as T }
  }

  return { data: { items: [], count: 0 } as T }
}
