import { apiClient } from '@/api/client'
import { getProjectSceneSnapshot } from '@/state/projectStore'
import { boxElement, rectangleFootprint, segmentElement } from './scenePrimitives'

export interface VestaSceneSnapshot {
  walls: any[]
  slabs: any[]
  doors: any[]
  windows: any[]
  roofs?: any[]
  ceilings?: any[]
  stairs?: any[]
  ramps?: any[]
  rooms?: any[]
  guides?: any[]
  lines?: any[]
  summary?: any | null
}

function wallPoint(wall: any, offset: number): [number, number, number] {
  const x1 = Number(wall?.x1 ?? 0)
  const y1 = Number(wall?.y1 ?? 0)
  const x2 = Number(wall?.x2 ?? 0)
  const y2 = Number(wall?.y2 ?? 0)
  const dx = x2 - x1
  const dy = y2 - y1
  const length = Math.hypot(dx, dy) || 1
  const ratio = offset / length
  return [x1 + dx * ratio, y1 + dy * ratio, 0]
}

function roofRise(roof: any): number {
  const footprint = Array.isArray(roof?.footprint) ? roof.footprint : []
  const xs = footprint.map((point: number[]) => Number(point?.[0] ?? 0))
  const ys = footprint.map((point: number[]) => Number(point?.[1] ?? 0))
  const spanX = xs.length ? Math.max(...xs) - Math.min(...xs) : 6
  const spanY = ys.length ? Math.max(...ys) - Math.min(...ys) : 4
  const span = Math.max(Math.min(spanX, spanY) || Math.max(spanX, spanY), 0.5)
  const baseHeight = Number(roof?.height_m ?? 1.2)
  const slopeRatio = Number(roof?.slope_ratio ?? 0.15)
  return Math.max(0.05, baseHeight + span * slopeRatio * 0.5)
}

function mergeItemsById(primary: any[], fallback: any[]): any[] {
  const merged = new Map<string, any>()
  fallback.forEach((item) => {
    const id = String(item?.id || '')
    if (id) {
      merged.set(id, item)
    }
  })
  primary.forEach((item) => {
    const id = String(item?.id || '')
    if (id) {
      merged.set(id, item)
    }
  })
  return Array.from(merged.values())
}

export async function fetchVestaSceneSnapshot(): Promise<VestaSceneSnapshot> {
  const [walls, slabs, doors, windows, roofs, ceilings, stairs, ramps, rooms, guides, summary] = await Promise.all([
    apiClient.get<{ items?: any[] }>('/vesta/walls'),
    apiClient.get<{ items?: any[] }>('/vesta/slabs'),
    apiClient.get<{ items?: any[] }>('/vesta/doors'),
    apiClient.get<{ items?: any[] }>('/vesta/windows'),
    apiClient.get<{ items?: any[] }>('/vesta/roofs'),
    apiClient.get<{ items?: any[] }>('/vesta/ceilings'),
    apiClient.get<{ items?: any[] }>('/vesta/stairs'),
    apiClient.get<{ items?: any[] }>('/vesta/ramps'),
    apiClient.get<{ items?: any[] }>('/vesta/rooms'),
    apiClient.get<{ items?: any[] }>('/vesta/guides'),
    apiClient.get<any>('/vesta/scene/summary'),
  ])

  const errors = [walls.error, slabs.error, doors.error, windows.error, roofs.error, ceilings.error, stairs.error, ramps.error, rooms.error, guides.error].filter(Boolean)
  const projectSnapshot = getProjectSceneSnapshot()
  const hasLocalScene =
    projectSnapshot.walls.length > 0 ||
    projectSnapshot.slabs.length > 0 ||
    projectSnapshot.ceilings.length > 0 ||
    projectSnapshot.roofs.length > 0 ||
    projectSnapshot.stairs.length > 0 ||
    projectSnapshot.doors.length > 0 ||
    projectSnapshot.windows.length > 0 ||
    projectSnapshot.furniture.length > 0 ||
    projectSnapshot.pool.length > 0
  if (errors.length > 0 && !hasLocalScene) {
    throw new Error(errors[0])
  }

  return {
    walls: mergeItemsById(walls.data?.items ?? [], projectSnapshot.walls),
    slabs: mergeItemsById(slabs.data?.items ?? [], projectSnapshot.slabs),
    doors: mergeItemsById(doors.data?.items ?? [], projectSnapshot.doors),
    windows: mergeItemsById(windows.data?.items ?? [], projectSnapshot.windows),
    roofs: mergeItemsById(roofs.data?.items ?? [], projectSnapshot.roofs),
    ceilings: mergeItemsById(ceilings.data?.items ?? [], projectSnapshot.ceilings),
    stairs: mergeItemsById(stairs.data?.items ?? [], projectSnapshot.stairs),
    ramps: mergeItemsById(ramps.data?.items ?? [], projectSnapshot.ramps),
    rooms: mergeItemsById(rooms.data?.items ?? [], projectSnapshot.rooms),
    guides: mergeItemsById(guides.data?.items ?? [], projectSnapshot.guides),
    lines: [],
    summary: summary.data ?? null,
  }
}

export function buildVestaProxyScene(snapshot: Partial<VestaSceneSnapshot>) {
  const walls = snapshot.walls ?? []
  const slabs = snapshot.slabs ?? []
  const doors = snapshot.doors ?? []
  const windows = snapshot.windows ?? []
  const roofs = snapshot.roofs ?? []
  const ceilings = snapshot.ceilings ?? []
  const stairs = snapshot.stairs ?? []
  const ramps = snapshot.ramps ?? []
  const rooms = snapshot.rooms ?? []
  const guides = snapshot.guides ?? []
  const lines = snapshot.lines ?? []

  const wallById = new Map<string, any>()
  walls.forEach((wall) => wallById.set(String(wall.id), wall))

  const elements = [
    ...walls.map((wall) =>
      segmentElement(
        String(wall.id),
        'wall',
        [Number(wall.x1 ?? 0), Number(wall.y1 ?? 0), Number(wall.height_m ?? 2.8) * 0.5],
        [Number(wall.x2 ?? 0), Number(wall.y2 ?? 0), Number(wall.height_m ?? 2.8) * 0.5],
        Number(wall.thickness_m ?? 0.15),
        Number(wall.height_m ?? 2.8),
        wall
      )
    ),
    ...doors.map((door) => {
      const wall = wallById.get(String(door.wall_id))
      const [x, y] = wallPoint(wall, Number(door.offset_m ?? 1))
      return boxElement(
        String(door.id),
        'door',
        [x, y, Number(door.height_m ?? 2.1) * 0.5],
        [Number(door.width_m ?? 0.9), 0.12, Number(door.height_m ?? 2.1)],
        0,
        door
      )
    }),
    ...windows.map((windowItem) => {
      const wall = wallById.get(String(windowItem.wall_id))
      const [x, y] = wallPoint(wall, Number(windowItem.offset_m ?? 1.2))
      return boxElement(
        String(windowItem.id),
        'window',
        [x, y, Number(windowItem.sill_m ?? 1.1) + Number(windowItem.height_m ?? 1) * 0.5],
        [Number(windowItem.width_m ?? 1.2), 0.08, Number(windowItem.height_m ?? 1)],
        0,
        windowItem
      )
    }),
    ...slabs.map((slab) => {
      const polygon = Array.isArray(slab.polygon) ? slab.polygon : []
      const xs = polygon.map((point: number[]) => Number(point[0] ?? 0))
      const ys = polygon.map((point: number[]) => Number(point[1] ?? 0))
      const minX = xs.length ? Math.min(...xs) : 0
      const maxX = xs.length ? Math.max(...xs) : 4
      const minY = ys.length ? Math.min(...ys) : 0
      const maxY = ys.length ? Math.max(...ys) : 4
      const [cx, cy, width, depth] = rectangleFootprint(minX, minY, maxX - minX, maxY - minY)
      return boxElement(
        String(slab.id),
        'slab',
        [cx, cy, Number(slab.thickness_m ?? 0.12) * 0.5],
        [width, depth, Number(slab.thickness_m ?? 0.12)],
        0,
        slab
      )
    }),
    ...ceilings.map((ceiling) => {
      const polygon = Array.isArray(ceiling.polygon) ? ceiling.polygon : []
      const xs = polygon.map((point: number[]) => Number(point[0] ?? 0))
      const ys = polygon.map((point: number[]) => Number(point[1] ?? 0))
      const minX = xs.length ? Math.min(...xs) : 0
      const maxX = xs.length ? Math.max(...xs) : 4
      const minY = ys.length ? Math.min(...ys) : 0
      const maxY = ys.length ? Math.max(...ys) : 4
      const [cx, cy, width, depth] = rectangleFootprint(minX, minY, maxX - minX, maxY - minY)
      const thickness = Number(ceiling.thickness_m ?? 0.04)
      return boxElement(
        String(ceiling.id),
        'ceiling',
        [cx, cy, Number(ceiling.height_m ?? 2.8) + thickness * 0.5],
        [width, depth, thickness],
        0,
        ceiling
      )
    }),
    ...roofs.map((roof) => {
      const footprint = Array.isArray(roof.footprint) ? roof.footprint : []
      const xs = footprint.map((point: number[]) => Number(point?.[0] ?? 0))
      const ys = footprint.map((point: number[]) => Number(point?.[1] ?? 0))
      const minX = xs.length ? Math.min(...xs) : 0
      const maxX = xs.length ? Math.max(...xs) : 6
      const minY = ys.length ? Math.min(...ys) : 0
      const maxY = ys.length ? Math.max(...ys) : 4
      const [cx, cy, width, depth] = rectangleFootprint(minX, minY, maxX - minX, maxY - minY)
      const heightOffset = Number(roof.height_offset_m ?? 0)
      const rise = roofRise(roof)
      return boxElement(
        String(roof.id),
        'roof',
        [cx, cy, heightOffset + rise * 0.5 + 3],
        [width, depth, rise],
        0,
        roof
      )
    }),
    ...stairs.map((stair) => {
      const location = Array.isArray(stair.location_xy) ? stair.location_xy : [0, 0]
      const run = Number(stair.tread_m ?? 0.28) * Number(stair.steps ?? 16)
      const rise = Number(stair.riser_m ?? 0.175) * Number(stair.steps ?? 16)
      return boxElement(
        String(stair.id),
        'stair',
        [Number(location[0] ?? 0) + run * 0.5, Number(location[1] ?? 0), rise * 0.5],
        [run, Number(stair.width_m ?? 1.2), rise],
        (Number(stair.rotation_deg ?? 0) * Math.PI) / 180,
        stair
      )
    }),
    ...ramps.map((ramp) => {
      const start = Array.isArray(ramp.path_start) ? ramp.path_start : [0, 0]
      const end = Array.isArray(ramp.path_end) ? ramp.path_end : [4, 0]
      const cx = (Number(start[0] ?? 0) + Number(end[0] ?? 4)) * 0.5
      const cy = (Number(start[1] ?? 0) + Number(end[1] ?? 0)) * 0.5
      const run = Number(ramp.run_m ?? Math.hypot(Number(end[0] ?? 4) - Number(start[0] ?? 0), Number(end[1] ?? 0) - Number(start[1] ?? 0)) ?? 4)
      const rise = Number(ramp.rise_m ?? 0.75)
      const rotation = (Number(ramp.rotation_deg ?? 0) * Math.PI) / 180
      return boxElement(
        String(ramp.id),
        'ramp',
        [cx, cy, rise * 0.5],
        [Math.max(run, 0.5), Number(ramp.width_m ?? 1.2), Math.max(rise, Number(ramp.thickness_m ?? 0.12))],
        rotation,
        ramp
      )
    }),
    ...rooms.map((room) => {
      const polygon = Array.isArray(room.polygon) ? room.polygon : []
      const xs = polygon.map((point: number[]) => Number(point?.[0] ?? 0))
      const ys = polygon.map((point: number[]) => Number(point?.[1] ?? 0))
      const minX = xs.length ? Math.min(...xs) : 0
      const maxX = xs.length ? Math.max(...xs) : 6
      const minY = ys.length ? Math.min(...ys) : 0
      const maxY = ys.length ? Math.max(...ys) : 4
      const [cx, cy, width, depth] = rectangleFootprint(minX, minY, maxX - minX, maxY - minY)
      return boxElement(
        String(room.id),
        'zone',
        [cx, cy, Number(room.height_m ?? 2.8) * 0.5],
        [width, depth, Number(room.height_m ?? 2.8)],
        0,
        room
      )
    }),
    ...guides.map((guide) =>
      segmentElement(
        String(guide.id),
        'guide',
        [Number(guide.start?.[0] ?? 0), Number(guide.start?.[1] ?? 0), 0.02],
        [Number(guide.end?.[0] ?? 0), Number(guide.end?.[1] ?? 0), 0.02],
        0.025,
        0.04,
        guide
      )
    ),
    ...lines.map((line) =>
      segmentElement(
        String(line.id),
        String(line.kind || 'reference'),
        [Number(line.start?.[0] ?? 0), Number(line.start?.[1] ?? 0), 0.03],
        [Number(line.end?.[0] ?? 0), Number(line.end?.[1] ?? 0), 0.03],
        0.03,
        0.05,
        line
      )
    ),
  ]

  return {
    elements,
    totalElements: elements.length,
  }
}
