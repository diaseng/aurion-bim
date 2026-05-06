import { boxElement, rectangleFootprint, segmentElement } from './scenePrimitives'
import { buildLibraryPlacementElements } from './federationScene'
import {
  buildDetectedEnvironmentSceneElements,
  buildOsmContextSceneElements,
  buildViewerGeoContext,
  tileXYFromLatLon,
} from './environmentScene'
import { toposAPI } from '@/api/topos'
import type { SiteGeoContext } from './geoSession'

function withVestaLayer<T extends { properties?: Record<string, unknown>; layer?: string }>(
  element: T,
  layer: string
): T {
  return {
    ...element,
    layer,
    properties: {
      ...(element.properties ?? {}),
      layer,
    },
  }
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

function roomElement(room: any) {
  const polygon = Array.isArray(room?.polygon) ? room.polygon : []
  const xs = polygon.map((point: number[]) => Number(point?.[0] ?? 0))
  const ys = polygon.map((point: number[]) => Number(point?.[1] ?? 0))
  const minX = xs.length ? Math.min(...xs) : 0
  const maxX = xs.length ? Math.max(...xs) : 6
  const minY = ys.length ? Math.min(...ys) : 0
  const maxY = ys.length ? Math.max(...ys) : 4
  const [cx, cy, width, depth] = rectangleFootprint(minX, minY, maxX - minX, maxY - minY)
  return boxElement(String(room.id), 'zone', [cx, cy, Number(room.height_m ?? 2.9) * 0.5], [width, depth, Math.max(0.08, Number(room.height_m ?? 2.9))], 0, room)
}

export function buildVestaSprintScene(
  itemsByResource: Record<string, any[]>,
  libraryPlacements: any[],
  options: {
    siteGeo?: SiteGeoContext | null
    levels?: any[]
    rooms?: any[]
    grids?: any[]
    guides?: any[]
    consistencyHighlights?: Array<{
      element_id?: string
      status?: string
      badge?: string
      message?: string
      severity?: string
    }>
  } = {}
) {
  const walls = itemsByResource.walls ?? []
  const doors = itemsByResource.doors ?? []
  const windows = itemsByResource.windows ?? []
  const slabs = itemsByResource.slabs ?? []
  const ceilings = itemsByResource.ceilings ?? []
  const roofs = itemsByResource.roofs ?? []
  const stairs = itemsByResource.stairs ?? []
  const ramps = itemsByResource.ramps ?? []
  const wallById = new Map<string, any>()
  walls.forEach((wall) => wallById.set(String(wall.id), wall))
  const highlightByElementId = new Map<string, any>()
  ;(options.consistencyHighlights ?? []).forEach((highlight) => {
    const elementId = String(highlight?.element_id || '').trim()
    if (!elementId) {
      return
    }
    highlightByElementId.set(elementId, {
      status: String(highlight?.status || 'warning'),
      badge: String(highlight?.badge || 'warning'),
      message: String(highlight?.message || ''),
      severity: String(highlight?.severity || 'medium'),
    })
  })

  const withIssueHighlight = <T extends { id?: string; properties?: Record<string, unknown> }>(element: T): T => {
    const elementId = String(element?.id || '').trim()
    if (!elementId || !highlightByElementId.has(elementId)) {
      return element
    }
    return {
      ...element,
      properties: {
        ...(element.properties ?? {}),
        issue_highlight: highlightByElementId.get(elementId),
      },
    }
  }

  const authoringElements = [
    ...walls.map((wall) =>
      withIssueHighlight(withVestaLayer(
        segmentElement(
          String(wall.id),
          'wall',
          [Number(wall.x1 ?? 0), Number(wall.y1 ?? 0), Number(wall.base_elevation_m ?? 0) + Number(wall.height_m ?? 2.8) * 0.5],
          [Number(wall.x2 ?? 0), Number(wall.y2 ?? 0), Number(wall.base_elevation_m ?? 0) + Number(wall.height_m ?? 2.8) * 0.5],
          Number(wall.thickness_m ?? 0.15),
          Number(wall.height_m ?? 2.8),
          wall
        ),
        'vesta-walls'
      ))
    ),
    ...doors.map((door) => {
      const wall = wallById.get(String(door.wall_id))
      const [fallbackX, fallbackY] = wallPoint(wall, Number(door.offset_m ?? 1))
      const x = Number(door.x ?? fallbackX)
      const y = Number(door.y ?? fallbackY)
      const z = Number(door.z ?? wall?.base_elevation_m ?? 0) + Number(door.height_m ?? 2.1) * 0.5
      return withIssueHighlight(withVestaLayer(
        boxElement(String(door.id), 'door', [x, y, z], [Number(door.width_m ?? 0.9), 0.12, Number(door.height_m ?? 2.1)], 0, door),
        'vesta-openings'
      ))
    }),
    ...windows.map((windowItem) => {
      const wall = wallById.get(String(windowItem.wall_id))
      const [fallbackX, fallbackY] = wallPoint(wall, Number(windowItem.offset_m ?? 1.2))
      const x = Number(windowItem.x ?? fallbackX)
      const y = Number(windowItem.y ?? fallbackY)
      const z = Number(windowItem.z ?? Number(wall?.base_elevation_m ?? 0) + Number(windowItem.sill_m ?? 1.1)) + Number(windowItem.height_m ?? 1) * 0.5
      return withIssueHighlight(withVestaLayer(
        boxElement(String(windowItem.id), 'window', [x, y, z], [Number(windowItem.width_m ?? 1.2), 0.08, Number(windowItem.height_m ?? 1)], 0, windowItem),
        'vesta-openings'
      ))
    }),
    ...slabs.map((slab) => {
      const polygon = Array.isArray(slab.polygon) ? slab.polygon : []
      const xs = polygon.map((point: number[]) => Number(point?.[0] ?? 0))
      const ys = polygon.map((point: number[]) => Number(point?.[1] ?? 0))
      const minX = xs.length ? Math.min(...xs) : 0
      const maxX = xs.length ? Math.max(...xs) : 4
      const minY = ys.length ? Math.min(...ys) : 0
      const maxY = ys.length ? Math.max(...ys) : 4
      const [cx, cy, width, depth] = rectangleFootprint(minX, minY, maxX - minX, maxY - minY)
      return withIssueHighlight(withVestaLayer(
        boxElement(String(slab.id), 'slab', [cx, cy, Number(slab.params?.offset ?? slab.base_elevation_m ?? 0) + Number(slab.thickness_m ?? 0.12) * 0.5], [width, depth, Number(slab.thickness_m ?? 0.12)], 0, slab),
        'vesta-slabs'
      ))
    }),
    ...ceilings.map((ceiling) => {
      const polygon = Array.isArray(ceiling.polygon) ? ceiling.polygon : []
      const xs = polygon.map((point: number[]) => Number(point?.[0] ?? 0))
      const ys = polygon.map((point: number[]) => Number(point?.[1] ?? 0))
      const minX = xs.length ? Math.min(...xs) : 0
      const maxX = xs.length ? Math.max(...xs) : 4
      const minY = ys.length ? Math.min(...ys) : 0
      const maxY = ys.length ? Math.max(...ys) : 4
      const [cx, cy, width, depth] = rectangleFootprint(minX, minY, maxX - minX, maxY - minY)
      const thickness = Number(ceiling.thickness_m ?? 0.04)
      return withIssueHighlight(withVestaLayer(
        boxElement(String(ceiling.id), 'ceiling', [cx, cy, Number(ceiling.height_m ?? 2.8) + thickness * 0.5], [width, depth, thickness], 0, ceiling),
        'vesta-ceilings'
      ))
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
      return withIssueHighlight(withVestaLayer(
        boxElement(String(roof.id), 'roof', [cx, cy, heightOffset + rise * 0.5 + 3], [width, depth, rise], 0, roof),
        'vesta-roofs'
      ))
    }),
    ...stairs.map((stair) => {
      const location = Array.isArray(stair.location_xy) ? stair.location_xy : [0, 0]
      const run = Number(stair.tread_m ?? 0.28) * Number(stair.steps ?? 16)
      const rise = Number(stair.riser_m ?? 0.175) * Number(stair.steps ?? 16)
      return withIssueHighlight(withVestaLayer(
        boxElement(String(stair.id), 'stair', [Number(location[0] ?? 0) + run * 0.5, Number(location[1] ?? 0), Number(stair.base_elevation_m ?? 0) + rise * 0.5], [run, Number(stair.width_m ?? 1.2), rise], (Number(stair.rotation_deg ?? 0) * Math.PI) / 180, stair),
        'vesta-stairs'
      ))
    }),
    ...ramps.map((ramp) => {
      const start = Array.isArray(ramp.path_start) ? ramp.path_start : [0, 0]
      const end = Array.isArray(ramp.path_end) ? ramp.path_end : [4, 0]
      const run = Number(ramp.run_m ?? Math.hypot(Number(end[0] ?? 4) - Number(start[0] ?? 0), Number(end[1] ?? 0) - Number(start[1] ?? 0)))
      const rise = Number(ramp.rise_m ?? 0.75)
      const cx = (Number(start[0] ?? 0) + Number(end[0] ?? 4)) * 0.5
      const cy = (Number(start[1] ?? 0) + Number(end[1] ?? 0)) * 0.5
      return withIssueHighlight(withVestaLayer(
        boxElement(String(ramp.id), 'ramp', [cx, cy, rise * 0.5], [Math.max(run, 0.5), Number(ramp.width_m ?? 1.2), Math.max(rise, Number(ramp.thickness_m ?? 0.12))], (Number(ramp.rotation_deg ?? 0) * Math.PI) / 180, ramp),
        'vesta-ramps'
      ))
    }),
    ...(options.guides ?? []).map((guide) =>
      withVestaLayer(
        segmentElement(
          String(guide.id),
          'guide',
          [Number(guide.start?.[0] ?? 0), Number(guide.start?.[1] ?? 0), 0.06],
          [Number(guide.end?.[0] ?? 0), Number(guide.end?.[1] ?? 0), 0.06],
          0.03,
          0.08,
          guide
        ),
        'vesta-guides'
      )
    ),
    ...(options.rooms ?? []).map((room) => withVestaLayer(roomElement(room), 'vesta-rooms')),
    ...(options.grids ?? []).map((grid) =>
      withVestaLayer(
        segmentElement(String(grid.id), 'grid-line', [Number(grid.x1 ?? 0), Number(grid.y1 ?? 0), 0.04], [Number(grid.x2 ?? 0), Number(grid.y2 ?? 0), 0.04], 0.05, 0.08, grid),
        'vesta-grids'
      )
    ),
    ...buildLibraryPlacementElements(libraryPlacements),
  ]

  if (!options.siteGeo) {
    return { elements: authoringElements, totalElements: authoringElements.length }
  }

  const osmElements = buildOsmContextSceneElements(options.siteGeo.osmContext, options.siteGeo.lat, options.siteGeo.lon)
  const envElements = buildDetectedEnvironmentSceneElements(options.siteGeo.environmentDetection, options.siteGeo.lat, options.siteGeo.lon)
  const tile = tileXYFromLatLon(options.siteGeo.lat, options.siteGeo.lon, options.siteGeo.tileZoom)
  return {
    elements: [...authoringElements, ...osmElements, ...envElements],
    totalElements: authoringElements.length + osmElements.length + envElements.length,
    viewerQuality: 'balanced' as const,
    viewerGeo: buildViewerGeoContext({
      lat: options.siteGeo.lat,
      lon: options.siteGeo.lon,
      note: 'Vesta sobre contexto GEO compartilhado',
      tileUrl: toposAPI.buildTileUrl({ provider: options.siteGeo.tileProvider, z: options.siteGeo.tileZoom, x: tile.x, y: tile.y }),
      tileProvider: options.siteGeo.tileProvider,
      tileZoom: options.siteGeo.tileZoom,
      terrainImport: options.siteGeo.terrainImport,
      hasOsm: osmElements.length > 0,
      hasTrees: Boolean(options.siteGeo.environmentDetection?.trees?.length),
      hasWater: Boolean(options.siteGeo.environmentDetection?.water_bodies?.length),
    }),
  }
}
