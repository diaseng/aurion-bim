import type { BIMElement } from '@/types'
import type {
  ToposEnvironmentDetectResponse,
  ToposOsmContextResponse,
  ToposTerrainImportResponse,
} from '@/api/topos'
import { assetElement, boxElement, resolveCatalogAssetUrl, segmentElement } from './scenePrimitives'
import { buildVestaProxyScene, type VestaSceneSnapshot } from './vestaScene'

function safeNumber(value: unknown, fallback = 0): number {
  const numeric = Number(value)
  return Number.isFinite(numeric) ? numeric : fallback
}

function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value))
}

export type GeoViewerLayerKey = 'osm' | 'satellite' | 'terrain' | 'trees' | 'water'

export interface ViewerGeoTileLayer {
  id: string
  label: string
  url: string
  center: [number, number, number]
  width: number
  height: number
  opacity?: number
}

export interface ViewerGeoTerrainLayer {
  id: string
  label: string
  opacity?: number
  mesh: {
    id: string
    points: Array<{
      id: string
      position: [number, number, number]
      elevation: number
    }>
    triangles: number[][]
    area_m2: number
  }
}

export interface ViewerGeoContext {
  note?: string
  anchor?: {
    lat: number
    lon: number
  }
  availableLayers: GeoViewerLayerKey[]
  initialVisibility?: Partial<Record<GeoViewerLayerKey, boolean>>
  satellite?: ViewerGeoTileLayer | null
  terrain?: ViewerGeoTerrainLayer | null
}

function isLikelyLongitude(value: number): boolean {
  return value >= -180 && value <= 180
}

function isLikelyLatitude(value: number): boolean {
  return value >= -90 && value <= 90
}

function metersPerDegreeLongitude(lat: number): number {
  return 111_111 * Math.max(Math.cos((lat * Math.PI) / 180), 0.0001)
}

export function lonLatToLocalPosition(
  lon: number,
  lat: number,
  anchorLat: number,
  anchorLon: number,
  elevation = 0
): [number, number, number] {
  const x = (lon - anchorLon) * metersPerDegreeLongitude(anchorLat)
  const y = (lat - anchorLat) * 111_111
  return [Number(x.toFixed(3)), Number(y.toFixed(3)), Number(elevation.toFixed(3))]
}

function localPositionFromUnknown(
  point: unknown,
  anchorLat?: number,
  anchorLon?: number,
  fallbackZ = 0
): [number, number, number] {
  const value = Array.isArray(point) ? point : []
  const x = safeNumber(value[0], 0)
  const y = safeNumber(value[1], 0)
  const z = safeNumber(value[2], fallbackZ)
  if (
    typeof anchorLat === 'number' &&
    typeof anchorLon === 'number' &&
    isLikelyLongitude(x) &&
    isLikelyLatitude(y)
  ) {
    return lonLatToLocalPosition(x, y, anchorLat, anchorLon, z)
  }
  return [x, y, z]
}

function polygonBounds(points: Array<[number, number]>) {
  if (!points.length) {
    return {
      minX: 0,
      maxX: 1,
      minY: 0,
      maxY: 1,
    }
  }

  const xs = points.map((point) => safeNumber(point[0], 0))
  const ys = points.map((point) => safeNumber(point[1], 0))
  return {
    minX: Math.min(...xs),
    maxX: Math.max(...xs),
    minY: Math.min(...ys),
    maxY: Math.max(...ys),
  }
}

function polygonArea(points: Array<[number, number]>): number {
  if (points.length < 3) {
    return 0
  }
  let area = 0
  for (let index = 0; index < points.length; index += 1) {
    const current = points[index]
    const next = points[(index + 1) % points.length]
    area += safeNumber(current[0], 0) * safeNumber(next[1], 0)
    area -= safeNumber(next[0], 0) * safeNumber(current[1], 0)
  }
  return Math.abs(area) * 0.5
}

function metersPerPixel(lat: number, zoom: number): number {
  return (156543.03392 * Math.cos((lat * Math.PI) / 180)) / Math.pow(2, zoom)
}

export function tileXYFromLatLon(lat: number, lon: number, zoom: number): { x: number; y: number } {
  const latRad = (lat * Math.PI) / 180
  const scale = Math.pow(2, zoom)
  const x = Math.floor(((lon + 180) / 360) * scale)
  const y = Math.floor(
    ((1 - Math.log(Math.tan(latRad) + 1 / Math.cos(latRad)) / Math.PI) / 2) * scale
  )
  return { x, y }
}

export function buildGeoTileLayer(
  lat: number,
  lon: number,
  zoom: number,
  url: string,
  provider = 'google'
): ViewerGeoTileLayer {
  const tileSizeMeters = Math.max(4, metersPerPixel(lat, zoom) * 256)
  return {
    id: `tile_${provider}_${zoom}`,
    label: `${provider} z${zoom}`,
    url,
    center: [0, 0, -0.04],
    width: Number(tileSizeMeters.toFixed(3)),
    height: Number(tileSizeMeters.toFixed(3)),
    opacity: 0.95,
  }
}

function buildPolygonFootprintElement(
  id: string,
  type: string,
  points: Array<[number, number]>,
  z: number,
  height: number,
  properties: Record<string, unknown>
): BIMElement {
  const bounds = polygonBounds(points)
  const width = Math.max(0.5, bounds.maxX - bounds.minX)
  const depth = Math.max(0.5, bounds.maxY - bounds.minY)
  return boxElement(
    id,
    type,
    [bounds.minX + width * 0.5, bounds.minY + depth * 0.5, z + height * 0.5],
    [width, depth, Math.max(0.05, height)],
    0,
    properties
  )
}

export function buildOsmContextSceneElements(
  context: ToposOsmContextResponse | null | undefined,
  anchorLat: number,
  anchorLon: number
): BIMElement[] {
  if (!context?.layers) {
    return []
  }

  const elements: BIMElement[] = []
  const lineThickness = 0.3

  ;(context.layers.roads_layer ?? []).slice(0, 120).forEach((feature, featureIndex) => {
    const coordinates = Array.isArray(feature?.geometry?.coordinates) ? feature.geometry.coordinates : []
    if (feature?.geometry?.type === 'LineString') {
      for (let index = 0; index < coordinates.length - 1; index += 1) {
        const start = localPositionFromUnknown(coordinates[index], anchorLat, anchorLon, 0.03)
        const end = localPositionFromUnknown(coordinates[index + 1], anchorLat, anchorLon, 0.03)
        elements.push(
          {
            ...buildSegmentElement(
              `${String(feature.id || `OSM_ROAD_${featureIndex}`)}_${index}`,
              'osm-road',
              start,
              end,
              lineThickness,
              0.06,
              {
                layer: 'osm',
                source: 'topos/osm/context',
                tags: feature.tags ?? {},
              }
            ),
            layer: 'osm',
          }
        )
      }
    }
  })

  ;(context.layers.buildings_layer ?? []).slice(0, 80).forEach((feature, featureIndex) => {
    const coordinates = Array.isArray(feature?.geometry?.coordinates?.[0])
      ? (feature.geometry?.coordinates?.[0] as Array<[number, number]>)
      : []
    const local = coordinates.map((point) =>
      localPositionFromUnknown(point, anchorLat, anchorLon, 0)
    )
    const footprint = local.map((point) => [point[0], point[1]] as [number, number])
    const buildingLevels = safeNumber((feature.tags as Record<string, unknown> | undefined)?.['building:levels'], 2)
    elements.push(
      {
        ...buildPolygonFootprintElement(
          String(feature.id || `OSM_BUILDING_${featureIndex}`),
          'osm-building',
          footprint,
          0,
          Math.max(3, buildingLevels * 3),
          {
            layer: 'osm',
            source: 'topos/osm/context',
            tags: feature.tags ?? {},
          }
        ),
        layer: 'osm',
      }
    )
  })

  ;(context.layers.parcels_layer ?? []).slice(0, 80).forEach((feature, featureIndex) => {
    const coordinates = Array.isArray(feature?.geometry?.coordinates?.[0])
      ? (feature.geometry?.coordinates?.[0] as Array<[number, number]>)
      : []
    const local = coordinates.map((point) =>
      localPositionFromUnknown(point, anchorLat, anchorLon, 0)
    )
    const footprint = local.map((point) => [point[0], point[1]] as [number, number])
    elements.push(
      {
        ...buildPolygonFootprintElement(
          String(feature.id || `OSM_PARCEL_${featureIndex}`),
          'plot',
          footprint,
          -0.02,
          0.04,
          {
            layer: 'osm',
            source: 'topos/osm/context',
            tags: feature.tags ?? {},
          }
        ),
        layer: 'osm',
      }
    )
  })

  ;(context.layers.water_layer ?? []).slice(0, 40).forEach((feature, featureIndex) => {
    const coordinates = Array.isArray(feature?.geometry?.coordinates?.[0])
      ? (feature.geometry?.coordinates?.[0] as Array<[number, number]>)
      : []
    const local = coordinates.map((point) =>
      localPositionFromUnknown(point, anchorLat, anchorLon, -0.03)
    )
    const footprint = local.map((point) => [point[0], point[1]] as [number, number])
    elements.push(
      {
        ...buildPolygonFootprintElement(
          String(feature.id || `OSM_WATER_${featureIndex}`),
          'water_feature',
          footprint,
          -0.04,
          0.08,
          {
            layer: 'water',
            source: 'topos/osm/context',
            tags: feature.tags ?? {},
          }
        ),
        layer: 'water',
      }
    )
  })

  return elements
}

export function buildDetectedEnvironmentSceneElements(
  detection: ToposEnvironmentDetectResponse | null | undefined,
  anchorLat: number,
  anchorLon: number
): BIMElement[] {
  if (!detection) {
    return []
  }

  const elements: BIMElement[] = []

  ;(detection.trees ?? []).slice(0, 48).forEach((tree, index) => {
    const [x, y] = lonLatToLocalPosition(
      safeNumber(tree.position?.[0], anchorLon),
      safeNumber(tree.position?.[1], anchorLat),
      anchorLat,
      anchorLon,
      0
    )
    const height = 4 + (index % 4) * 0.8
    const canopy = 2.4 + (index % 3) * 0.5
    elements.push(
      {
        ...boxElement(
          `${String(tree.id || `TREE_${index}`)}_trunk`,
          'plant-trunk',
          [x, y, height * 0.18],
          [0.25, 0.25, Math.max(0.8, height * 0.36)],
          0,
          {
            layer: 'trees',
            discipline: 'flora',
            species: tree.species || 'arvore detectada',
            source: 'topos/environment/detect',
          }
        ),
        layer: 'trees',
      }
    )
    elements.push(
      {
        ...boxElement(
          String(tree.id || `TREE_${index}`),
          'plant-canopy',
          [x, y, height * 0.72],
          [canopy, canopy, Math.max(1.2, height * 0.45)],
          0,
          {
            layer: 'trees',
            discipline: 'flora',
            species: tree.species || 'arvore detectada',
            source: 'topos/environment/detect',
          }
        ),
        layer: 'trees',
      }
    )
  })

  ;(detection.water_bodies ?? []).slice(0, 12).forEach((body, index) => {
    const localPolygon = (body.polygon ?? []).map((point) => {
      const [x, y] = lonLatToLocalPosition(
        safeNumber(point?.[0], anchorLon),
        safeNumber(point?.[1], anchorLat),
        anchorLat,
        anchorLon,
        0
      )
      return [x, y] as [number, number]
    })
    elements.push(
      {
        ...buildPolygonFootprintElement(
          String(body.id || `WATER_${index}`),
          'water_feature',
          localPolygon,
          -0.06,
          0.12,
          {
            layer: 'water',
            discipline: 'naiade',
            source: 'topos/environment/detect',
            polygon_area_m2: Number(polygonArea(localPolygon).toFixed(2)),
          }
        ),
        layer: 'water',
      }
    )
  })

  ;(detection.built_masses ?? []).slice(0, 24).forEach((mass, index) => {
    const [x, y] = lonLatToLocalPosition(
      safeNumber(mass.centroid?.[0], anchorLon),
      safeNumber(mass.centroid?.[1], anchorLat),
      anchorLat,
      anchorLon,
      0
    )
    const width = 7 + (index % 3) * 2
    const depth = 6 + (index % 2) * 2
    const height = 8 + (index % 4) * 2.5
    elements.push(
      {
        ...boxElement(
          String(mass.id || `BUILT_${index}`),
          'built-mass',
          [x, y, height * 0.5],
          [width, depth, height],
          0,
          {
            layer: 'built_masses',
            discipline: 'topos',
            label: mass.label || 'built_mass',
            source: 'topos/environment/detect',
          }
        ),
        layer: 'built_masses',
      }
    )
  })

  return elements
}

export function buildImportedTerrainGeoLayer(
  payload: ToposTerrainImportResponse | null | undefined,
  anchorLat: number,
  anchorLon: number
): ViewerGeoTerrainLayer | null {
  const mesh = payload?.terrain_mesh
  if (!mesh?.points?.length) {
    return null
  }

  return {
    id: String(mesh.id || 'terrain_import'),
    label: 'Terrain import',
    opacity: 0.78,
    mesh: {
      id: String(mesh.id || 'terrain_import'),
      triangles: Array.isArray(mesh.triangles) ? mesh.triangles : [],
      area_m2: safeNumber(mesh.area_m2, 0),
      points: (mesh.points ?? []).map((point) => {
        const localPosition = localPositionFromUnknown(point?.position, anchorLat, anchorLon, point?.elevation ?? 0)
        return {
          id: String(point?.id || 'point'),
          position: localPosition,
          elevation: safeNumber(point?.elevation, localPosition[2]),
        }
      }),
    },
  }
}

export function buildViewerGeoContext(options: {
  lat: number
  lon: number
  note?: string
  tileUrl?: string
  tileProvider?: string
  tileZoom?: number
  terrainImport?: ToposTerrainImportResponse | null
  hasOsm?: boolean
  hasTrees?: boolean
  hasWater?: boolean
}): ViewerGeoContext {
  const availableLayers: GeoViewerLayerKey[] = []
  if (options.hasOsm) {
    availableLayers.push('osm')
  }
  if (options.tileUrl) {
    availableLayers.push('satellite')
  }
  const terrain = buildImportedTerrainGeoLayer(options.terrainImport, options.lat, options.lon)
  if (terrain) {
    availableLayers.push('terrain')
  }
  if (options.hasTrees) {
    availableLayers.push('trees')
  }
  if (options.hasWater) {
    availableLayers.push('water')
  }

  return {
    note: options.note,
    anchor: {
      lat: options.lat,
      lon: options.lon,
    },
    availableLayers,
    initialVisibility: {
      osm: Boolean(options.hasOsm),
      satellite: Boolean(options.tileUrl),
      terrain: Boolean(terrain),
      trees: Boolean(options.hasTrees),
      water: Boolean(options.hasWater),
    },
    satellite: options.tileUrl
      ? buildGeoTileLayer(
          options.lat,
          options.lon,
          Math.max(14, Math.round(options.tileZoom ?? 18)),
          options.tileUrl,
          options.tileProvider || 'google'
        )
      : null,
    terrain,
  }
}

function buildSegmentElement(
  id: string,
  type: string,
  start: [number, number, number],
  end: [number, number, number],
  thickness: number,
  height: number,
  properties: Record<string, unknown>
): BIMElement {
  const dx = end[0] - start[0]
  const dy = end[1] - start[1]
  const dz = end[2] - start[2]
  const length = Math.max(0.05, Math.hypot(dx, dy, dz))
  const angle = Math.atan2(dy, dx)
  return boxElement(
    id,
    type,
    [(start[0] + end[0]) * 0.5, (start[1] + end[1]) * 0.5, (start[2] + end[2]) * 0.5],
    [length, Math.max(0.05, thickness), Math.max(0.05, height)],
    angle,
    properties
  )
}

function inferUnifiedViewerLayer(type: string): string | undefined {
  const normalized = String(type || '').toLowerCase()
  if (normalized === 'terrain' || normalized === 'terrain-point') return 'topos-terrain'
  if (normalized === 'excavation') return 'topos-excavation'
  if (normalized === 'guide' || normalized === 'shadow-axis' || normalized === 'project-anchor') return 'topos-editor'
  if (normalized.startsWith('landscape-zone') || normalized === 'zone') return 'flora-zones'
  if (normalized === 'plant-trunk' || normalized === 'plant-canopy' || normalized === 'canopy') return 'flora-vegetation'
  if (normalized === 'irrigation' || normalized === 'surface-drainage') return 'flora-irrigation'
  if (normalized === 'exterior-lighting' || normalized === 'streetlight') return 'flora-lighting'
  if (
    normalized === 'landscape-path' ||
    normalized === 'landscape-lawn' ||
    normalized === 'landscape-terrain' ||
    normalized === 'deck' ||
    normalized === 'pergola' ||
    normalized === 'playground' ||
    normalized === 'retaining-wall' ||
    normalized === 'sidewalk' ||
    normalized === 'terrain_stair' ||
    normalized === 'fence' ||
    normalized === 'kiosk' ||
    normalized === 'footbridge'
  ) {
    return 'flora-hardscape'
  }
  if (normalized === 'bench' || normalized === 'planter' || normalized === 'signage') return 'flora-furniture'
  if (normalized === 'sports-court') return 'stadium-courts'
  if (normalized === 'sports-support' || normalized === 'sports-support-zone') return 'stadium-support'
  if (normalized === 'sports-equipment') return 'stadium-equipment'
  if (normalized === 'sports-light' || normalized === 'sports-drainage') return 'stadium-lighting'
  if (normalized === 'bleacher') return 'stadium-assets'
  return undefined
}

function withUnifiedViewerLayer(element: BIMElement): BIMElement {
  const inferredLayer =
    String(element?.layer || element?.properties?.layer || '').trim().toLowerCase() ||
    inferUnifiedViewerLayer(String(element?.type || '')) ||
    ''

  if (!inferredLayer) {
    return element
  }

  return {
    ...element,
    layer: inferredLayer,
    properties: {
      ...(element.properties ?? {}),
      layer: inferredLayer,
    },
  }
}

function extractTerrainBounds(mesh: any) {
  const points = Array.isArray(mesh?.points) ? mesh.points : []
  if (points.length === 0) {
    return {
      minX: 0,
      maxX: 4,
      minY: 0,
      maxY: 4,
      minZ: 0,
      maxZ: 0,
      points,
    }
  }

  const xs = points.map((point: any) => safeNumber(point?.position?.[0], 0))
  const ys = points.map((point: any) => safeNumber(point?.position?.[1], 0))
  const zs = points.map((point: any) => safeNumber(point?.position?.[2], point?.elevation ?? 0))

  return {
    minX: Math.min(...xs),
    maxX: Math.max(...xs),
    minY: Math.min(...ys),
    maxY: Math.max(...ys),
    minZ: Math.min(...zs),
    maxZ: Math.max(...zs),
    points,
  }
}

function extractPlots(cityModel: any): any[] {
  if (Array.isArray(cityModel?.plots)) {
    return cityModel.plots
  }
  if (Array.isArray(cityModel?.geometry?.plots)) {
    return cityModel.geometry.plots
  }
  return []
}

function extractBuildings(cityModel: any): any[] {
  if (Array.isArray(cityModel?.buildings)) {
    return cityModel.buildings
  }
  if (Array.isArray(cityModel?.geometry?.buildings)) {
    return cityModel.geometry.buildings
  }
  return []
}

export function buildToposViewerScene(
  terrainMeshes: any[],
  excavationPlans: any[]
): { elements: BIMElement[]; totalElements: number } {
  const elements: BIMElement[] = []
  let terrainMaxX = 8
  let terrainMidY = 0

  terrainMeshes.forEach((mesh, meshIndex) => {
    const bounds = extractTerrainBounds(mesh)
    const width = Math.max(1, bounds.maxX - bounds.minX)
    const depth = Math.max(1, bounds.maxY - bounds.minY)
    const centerX = bounds.minX + width * 0.5
    const centerY = bounds.minY + depth * 0.5

    terrainMaxX = Math.max(terrainMaxX, bounds.maxX)
    terrainMidY = centerY

    elements.push(
      boxElement(
        `${String(mesh?.id || `TERRAIN_${meshIndex}`)}_surface`,
        'terrain',
        [centerX, centerY, bounds.minZ - 0.04],
        [width, depth, 0.08],
        0,
        mesh
      )
    )

    bounds.points.slice(0, 64).forEach((point: any, pointIndex: number) => {
      const position = Array.isArray(point?.position) ? point.position : [0, 0, 0]
      elements.push(
        boxElement(
          `${String(mesh?.id || `TERRAIN_${meshIndex}`)}_point_${pointIndex}`,
          'terrain-point',
          [
            safeNumber(position[0], 0),
            safeNumber(position[1], 0),
            safeNumber(position[2], point?.elevation ?? 0) + 0.08,
          ],
          [0.22, 0.22, 0.16],
          0,
          point
        )
      )
    })
  })

  excavationPlans.forEach((plan, index) => {
    const totalVolume = Math.max(1, safeNumber(plan?.cut_volume, 0) + safeNumber(plan?.fill_volume, 0))
    const footprint = clamp(Math.sqrt(totalVolume), 1.2, 8)
    const depth = clamp(Math.abs(safeNumber(plan?.net_volume, 0)) / Math.max(footprint, 1), 0.4, 6)
    elements.push(
      boxElement(
        String(plan?.id || `EXC_${index}`),
        'excavation',
        [terrainMaxX + 3 + index * (footprint + 1.5), terrainMidY, depth * 0.5],
        [footprint, footprint, depth],
        0,
        plan
      )
    )
  })

  const layeredElements = elements.map(withUnifiedViewerLayer)
  return {
    elements: layeredElements,
    totalElements: layeredElements.length,
  }
}

export function buildUrbanViewerScene(cityModel: any): { elements: BIMElement[]; totalElements: number } {
  const elements: BIMElement[] = []
  const plots = extractPlots(cityModel)
  const buildings = extractBuildings(cityModel)
  const columns = Math.max(1, Math.ceil(Math.sqrt(Math.max(plots.length, 1))))

  plots.forEach((plot, index) => {
    const area = Math.max(64, safeNumber(plot?.area, 100))
    const side = clamp(Math.sqrt(area), 8, 24)
    const column = index % columns
    const row = Math.floor(index / columns)
    const centerX = column * 26
    const centerY = row * 26

    elements.push(
      boxElement(
        String(plot?.id || `PLOT_${index + 1}`),
        'plot',
        [centerX, centerY, 0.05],
        [side, side, 0.1],
        0,
        plot
      )
    )
  })

  buildings.forEach((building, index) => {
    const plotIndex = plots.length > 0 ? index % plots.length : index
    const plotColumn = plotIndex % columns
    const plotRow = Math.floor(plotIndex / columns)
    const floorArea = Math.max(60, safeNumber(building?.floor_area, building?.area ?? 120))
    const footprint = clamp(Math.sqrt(floorArea * 0.45), 4, 14)
    const height = clamp(floorArea / 18, 6, 36)
    const centerX = plotColumn * 26
    const centerY = plotRow * 26

    elements.push(
      boxElement(
        String(building?.id || `BUILDING_${index + 1}`),
        'urban-building',
        [centerX, centerY, height * 0.5],
        [footprint, footprint, height],
        0,
        building
      )
    )
  })

  return {
    elements,
    totalElements: elements.length,
  }
}

export function buildFloraViewerScene(
  plants: any[],
  irrigationSystems: any[],
  terrainElements: any[],
  zones: any[] = [],
  furnitureItems: any[] = []
): { elements: BIMElement[]; totalElements: number } {
  const elements: BIMElement[] = []

  zones.forEach((zone, index) => {
    const points = Array.isArray(zone?.points)
      ? zone.points.map((point: any) => [safeNumber(point?.[0], 0), safeNumber(point?.[1], 0)] as [number, number])
      : []
    const bounds = polygonBounds(points)
    const width = Math.max(1.5, bounds.maxX - bounds.minX || 6)
    const depth = Math.max(1.5, bounds.maxY - bounds.minY || 4)
    const centerX = bounds.minX + width * 0.5
    const centerY = bounds.minY + depth * 0.5
    const normalizedType = String(zone?.zone_type || zone?.role || 'zone').toLowerCase()
    const elementType =
      normalizedType.includes('plant') ? 'landscape-zone-planting' :
      normalizedType.includes('hardscape') ? 'landscape-zone-hardscape' :
      normalizedType.includes('irrigation') ? 'landscape-zone-irrigation' :
      'zone'

    elements.push(
      boxElement(
        String(zone?.id || `ZONE_${index + 1}`),
        elementType,
        [centerX, centerY, 0.02],
        [width, depth, 0.04],
        0,
        {
          ...zone,
          zone_area_m2: Number(polygonArea(points).toFixed(2)),
        }
      )
    )
  })

  terrainElements.forEach((item, index) => {
    const normalizedType = String(item?.type || '').toLowerCase()
    const width = clamp(safeNumber(item?.width_m, Math.sqrt(Math.max(1, safeNumber(item?.area, 25)))), 1.2, 18)
    const depth = clamp(safeNumber(item?.depth_m, width), 1.2, 18)
    const thickness = clamp(safeNumber(item?.height_m, item?.thickness ?? 0.12), 0.05, 1.2)
    const position = Array.isArray(item?.position)
      ? item.position
      : [index % 3 * 18, Math.floor(index / 3) * 18, 0]
    const centerX = safeNumber(position[0], index % 3 * 18)
    const centerY = safeNumber(position[1], Math.floor(index / 3) * 18)
    const centerZ = safeNumber(position[2], 0)
    const assetUrl = resolveCatalogAssetUrl(item)
    if (
      normalizedType.includes('path') ||
      normalizedType.includes('walk') ||
      normalizedType.includes('road') ||
      normalizedType.includes('cycle')
    ) {
      elements.push(
        segmentElement(
          String(item?.id || `LAND_${index + 1}`),
          'landscape-path',
          [centerX - width * 0.5, centerY, centerZ + thickness * 0.5],
          [centerX + width * 0.5, centerY, centerZ + thickness * 0.5],
          Math.max(0.5, depth * 0.28),
          thickness,
          item
        )
      )
      return
    }

    if (normalizedType.includes('pergola')) {
      elements.push(
        boxElement(
          String(item?.id || `LAND_${index + 1}`),
          'pergola',
          [centerX, centerY, centerZ + Math.max(1.35, thickness * 0.5)],
          [width, Math.max(1.6, depth), Math.max(2.7, safeNumber(item?.height_m, 2.7))],
          0,
          item
        )
      )
      return
    }

    if (normalizedType.includes('deck')) {
      elements.push(
        assetUrl
          ? assetElement(
              String(item?.id || `LAND_${index + 1}`),
              'deck',
              assetUrl,
              [centerX, centerY, centerZ + thickness * 0.5],
              [width, depth, Math.max(thickness, 0.08)],
              0,
              item
            )
          : boxElement(
              String(item?.id || `LAND_${index + 1}`),
              'deck',
              [centerX, centerY, centerZ + thickness * 0.5],
              [width, depth, thickness],
              0,
              item
            )
      )
      return
    }

    if (normalizedType.includes('play')) {
      elements.push(
        assetUrl
          ? assetElement(
              String(item?.id || `LAND_${index + 1}`),
              'playground',
              assetUrl,
              [centerX, centerY, centerZ + Math.max(0.9, safeNumber(item?.height_m, 1.8) * 0.5)],
              [Math.max(2.4, width), Math.max(2.4, depth), Math.max(1.8, safeNumber(item?.height_m, 1.8))],
              0,
              item
            )
          : boxElement(
              String(item?.id || `LAND_${index + 1}`),
              'playground',
              [centerX, centerY, centerZ + 0.9],
              [Math.max(3, width), Math.max(3, depth), 1.8],
              0,
              item
            )
      )
      return
    }

    if (normalizedType.includes('wall') || normalizedType.includes('retaining')) {
      elements.push(
        segmentElement(
          String(item?.id || `LAND_${index + 1}`),
          'retaining-wall',
          [centerX - width * 0.45, centerY, centerZ + 0.6],
          [centerX + width * 0.45, centerY, centerZ + 0.6],
          0.4,
          1.2,
          item
        )
      )
      return
    }

    elements.push(
      assetUrl
        ? assetElement(
            String(item?.id || `LAND_${index + 1}`),
            normalizedType.includes('lawn') || normalizedType.includes('garden') || normalizedType.includes('bosque')
              ? 'landscape-lawn'
              : 'landscape-terrain',
            assetUrl,
            [centerX, centerY, centerZ + thickness * 0.5],
            [width, depth, thickness],
            0,
            item
          )
        : boxElement(
            String(item?.id || `LAND_${index + 1}`),
            normalizedType.includes('lawn') || normalizedType.includes('garden') || normalizedType.includes('bosque')
              ? 'landscape-lawn'
              : 'landscape-terrain',
            [centerX, centerY, centerZ + thickness * 0.5],
            [width, depth, thickness],
            0,
            item
          )
    )
  })

  plants.forEach((plant, index) => {
    const position = Array.isArray(plant?.position) ? plant.position : [index * 3, 0, 0]
    const height = clamp(safeNumber(plant?.height, 3), 0.8, 18)
    const canopy = clamp(safeNumber(plant?.canopy_radius, 1.2) * 2, 0.8, 8)
    const assetUrl = resolveCatalogAssetUrl(plant)

    if (assetUrl) {
      elements.push(
        assetElement(
          String(plant?.id || `PLANT_${index + 1}`),
          'plant-canopy',
          assetUrl,
          [safeNumber(position[0], 0), safeNumber(position[1], 0), safeNumber(position[2], 0) + height * 0.5],
          [canopy, canopy, height],
          0,
          plant
        )
      )
      return
    }

    elements.push(
      boxElement(
        `${String(plant?.id || `PLANT_${index + 1}`)}_trunk`,
        'plant-trunk',
        [safeNumber(position[0], 0), safeNumber(position[1], 0), safeNumber(position[2], 0) + height * 0.2],
        [0.2, 0.2, Math.max(0.6, height * 0.4)],
        0,
        plant
      )
    )
    elements.push(
      boxElement(
        String(plant?.id || `PLANT_${index + 1}`),
        'plant-canopy',
        [safeNumber(position[0], 0), safeNumber(position[1], 0), safeNumber(position[2], 0) + height * 0.7],
        [canopy, canopy, Math.max(0.8, height * 0.6)],
        0,
        plant
      )
    )
  })

  furnitureItems.forEach((item, index) => {
    const position = Array.isArray(item?.position) ? item.position : [index * 4, -8, 0]
    const width = clamp(safeNumber(item?.width_m, 1.4), 0.3, 12)
    const depth = clamp(safeNumber(item?.depth_m, 0.8), 0.3, 12)
    const height = clamp(safeNumber(item?.height_m, 1.0), 0.3, 12)
    const assetUrl = resolveCatalogAssetUrl(item)
    const normalizedType = String(item?.type || 'street_furniture').toLowerCase()
    elements.push(
      assetUrl
        ? assetElement(
            String(item?.id || `FURN_${index + 1}`),
            normalizedType,
            assetUrl,
            [safeNumber(position[0], 0), safeNumber(position[1], 0), safeNumber(position[2], 0) + height * 0.5],
            [width, depth, height],
            (safeNumber(item?.rotation_deg, 0) * Math.PI) / 180,
            item
          )
        : boxElement(
            String(item?.id || `FURN_${index + 1}`),
            normalizedType,
            [safeNumber(position[0], 0), safeNumber(position[1], 0), safeNumber(position[2], 0) + height * 0.5],
            [width, depth, height],
            (safeNumber(item?.rotation_deg, 0) * Math.PI) / 180,
            item
          )
    )
  })

  irrigationSystems.forEach((system, index) => {
    const normalizedType = String(system?.type || '').toLowerCase()
    const coverage = clamp(Math.sqrt(Math.max(1, safeNumber(system?.coverage_area, 16))), 1.5, 12)
    if (normalizedType.includes('drain')) {
      elements.push(
        segmentElement(
          String(system?.id || `IRR_${index + 1}`),
          'surface-drainage',
          [index * 8 - coverage * 0.5, -16, 0.05],
          [index * 8 + coverage * 0.5, -16, 0.05],
          0.22,
          0.12,
          system
        )
      )
      return
    }
    if (normalizedType.includes('light')) {
      elements.push(
        boxElement(
          String(system?.id || `IRR_${index + 1}`),
          'exterior-lighting',
          [index * 8, -16, 1.8],
          [0.24, 0.24, 3.6],
          0,
          system
        )
      )
      return
    }
    elements.push(
      boxElement(
        String(system?.id || `IRR_${index + 1}`),
        'irrigation',
        [index * 8, -16, 0.04],
        [coverage, coverage, 0.08],
        0,
        system
      )
    )
  })

  const layeredElements = elements.map(withUnifiedViewerLayer)
  return {
    elements: layeredElements,
    totalElements: layeredElements.length,
  }
}

export function buildLaresViewerScene(
  furnitureItems: any[],
  layoutAnalyses: any[]
): { elements: BIMElement[]; totalElements: number } {
  const elements: BIMElement[] = []

  layoutAnalyses.forEach((analysis, index) => {
    const results = analysis?.results && typeof analysis.results === 'object' ? analysis.results : {}
    const origin = Array.isArray((results as any).layout_origin)
      ? (results as any).layout_origin
      : [index % 3 * 14, Math.floor(index / 3) * 14, 0]
    const width = clamp(
      safeNumber((results as any).layout_width_m, Math.sqrt(Math.max(1, safeNumber((results as any).layout_area_m2, 24)))),
      2,
      18
    )
    const depth = clamp(
      safeNumber((results as any).layout_depth_m, width * 0.8),
      2,
      18
    )

    elements.push(
      boxElement(
        `${String(analysis?.id || `LAYOUT_${index + 1}`)}_zone`,
        'interior-layout',
        [
          safeNumber(origin[0], 0) + width * 0.5,
          safeNumber(origin[1], 0) + depth * 0.5,
          safeNumber(origin[2], 0) + 0.03,
        ],
        [width, depth, 0.06],
        0,
        {
          ...analysis,
          discipline: 'interior',
          layout_type: analysis?.layout_type || analysis?.analysis_type || 'layout',
          space_id: analysis?.space_id || analysis?.id || `SPACE_${index + 1}`,
          circulation_clearance_m: (results as any).circulation_clearance_m,
          occupied_area_m2: (results as any).layout_area_m2,
          layout_origin: origin,
        }
      )
    )
  })

  furnitureItems.forEach((item, index) => {
    const position = Array.isArray(item?.position)
      ? item.position
      : [index % 4 * 2.2, Math.floor(index / 4) * 2.2, 0]
    const dimensions = Array.isArray(item?.dimensions) ? item.dimensions : [1.2, 0.8, 0.9]
    const width = clamp(safeNumber(dimensions[0], 1.2), 0.3, 8)
    const depth = clamp(safeNumber(dimensions[1], 0.8), 0.3, 8)
    const height = clamp(safeNumber(dimensions[2], 0.9), 0.3, 4)

    const assetUrl = resolveCatalogAssetUrl(item)
    const center: [number, number, number] = [
      safeNumber(position[0], 0),
      safeNumber(position[1], 0),
      safeNumber(position[2], 0) + height * 0.5,
    ]
    elements.push(
      assetUrl
        ? assetElement(
            String(item?.id || `FURNITURE_${index + 1}`),
            String(item?.type || 'furniture'),
            assetUrl,
            center,
            [width, depth, height],
            0,
            {
              ...item,
              discipline: item?.discipline || 'interior',
              category: item?.category || item?.type || 'furniture',
            }
          )
        : boxElement(
            String(item?.id || `FURNITURE_${index + 1}`),
            String(item?.type || 'furniture'),
            center,
            [width, depth, height],
            0,
            {
              ...item,
              discipline: item?.discipline || 'interior',
              category: item?.category || item?.type || 'furniture',
            }
          )
    )
  })

  return {
    elements,
    totalElements: elements.length,
  }
}

export function buildApoloViewerScene(
  system: any,
  panels: any[],
  inverters: any[]
): { elements: BIMElement[]; totalElements: number } {
  if (!system && panels.length === 0 && inverters.length === 0) {
    return {
      elements: [],
      totalElements: 0,
    }
  }

  const elements: BIMElement[] = []
  const roofSide = clamp(Math.sqrt(Math.max(1, safeNumber(system?.roof_area_m2, 64))), 6, 36)

  elements.push(
    boxElement(
      `${String(system?.id || 'SOLAR')}_roof`,
      'solar-roof',
      [0, 0, 0.05],
      [roofSide, roofSide, 0.1],
      0,
      {
        ...(system ?? {}),
        discipline: 'apolo',
        system_id: system?.id || 'SOLAR',
        roof_area_m2: system?.roof_area_m2,
        total_capacity_kw: system?.total_capacity_kw,
        estimated_generation_kwh_year: system?.estimated_generation_kwh_year,
        panel_count: panels.length,
        inverter_count: inverters.length,
        alignment_context: system?.alignment_context || {},
        topology_summary: system?.topology_summary || {},
        cost_link: system?.cost_link || {},
      }
    )
  )

  const panelColumns = Math.max(1, Math.ceil(Math.sqrt(Math.max(panels.length, 1))))
  panels.forEach((panel, index) => {
    const dimensions = panel?.dimensions && typeof panel.dimensions === 'object' ? panel.dimensions : {}
    const position = panel?.position && typeof panel.position === 'object' ? panel.position : {}
    const width = clamp(safeNumber((dimensions as any).width, 1.1), 0.6, 2.6)
    const depth = clamp(safeNumber((dimensions as any).height, 1.8), 0.8, 3.2)
    const thickness = clamp(safeNumber((dimensions as any).thickness, 0.08), 0.06, 0.25)
    const fallbackX = (index % panelColumns) * (width + 0.4) - ((panelColumns - 1) * (width + 0.4)) * 0.5
    const fallbackY =
      Math.floor(index / panelColumns) * (depth + 0.4) -
      Math.floor(Math.max(panels.length - 1, 0) / panelColumns) * (depth + 0.4) * 0.5
    const rotationZ = safeNumber(panel?.azimuth_angle, 180) * (Math.PI / 180)

    elements.push(
      boxElement(
        String(panel?.id || `PANEL_${index + 1}`),
        'solar-panel',
        [
          safeNumber((position as any).x, fallbackX),
          safeNumber((position as any).y, fallbackY),
          safeNumber((position as any).z, 0.12) + thickness * 0.5,
        ],
        [width, depth, thickness],
        rotationZ,
        {
          ...panel,
          discipline: 'apolo',
          system_id: system?.id || 'SOLAR',
          category: 'panel',
          string_id: panel?.string_id,
          row_index: panel?.row_index,
          column_index: panel?.column_index,
          roof_face_id: panel?.roof_face_id,
          support_profile: panel?.support_profile,
          alignment_source: panel?.alignment_source,
        }
      )
    )
  })

  inverters.forEach((inverter, index) => {
    const width = clamp(safeNumber(inverter?.power_rating_kw, 5) * 0.08, 0.6, 1.8)
    const height = clamp(safeNumber(inverter?.mppt_channels, 2) * 0.3, 0.8, 2.2)
    const position = inverter?.position && typeof inverter.position === 'object'
      ? inverter.position
      : {}

    elements.push(
      boxElement(
        String(inverter?.id || `INV_${index + 1}`),
        'solar-inverter',
        [
          safeNumber((position as any).x, -roofSide * 0.5 - 1.5),
          safeNumber((position as any).y, index * 1.6 - Math.max(inverters.length - 1, 0) * 0.8),
          safeNumber((position as any).z, height * 0.5),
        ],
        [width, 0.45, height],
        0,
        {
          ...inverter,
          discipline: 'apolo',
          system_id: system?.id || 'SOLAR',
          category: 'inverter',
          group_id: inverter?.group_id,
          input_string_ids: inverter?.input_string_ids,
        }
      )
    )
  })

  return {
    elements,
    totalElements: elements.length,
  }
}

export function buildStadiumViewerScene(
  courts: any[],
  equipmentItems: any[],
  lightingSystems: any[],
  supportZones: any[] = [],
  outdoorAssets: any[] = []
): { elements: BIMElement[]; totalElements: number } {
  const elements: BIMElement[] = []
  const courtColumns = Math.max(1, Math.ceil(Math.sqrt(Math.max(courts.length, 1))))

  supportZones.forEach((zone, index) => {
    const points = Array.isArray(zone?.points)
      ? zone.points.map((point: any) => [safeNumber(point?.[0], 0), safeNumber(point?.[1], 0)] as [number, number])
      : []
    const bounds = polygonBounds(points)
    const width = Math.max(2, bounds.maxX - bounds.minX || 8)
    const depth = Math.max(2, bounds.maxY - bounds.minY || 4)
    const centerX = bounds.minX + width * 0.5
    const centerY = bounds.minY + depth * 0.5
    elements.push(
      boxElement(
        String(zone?.id || `SUPPORT_${index + 1}`),
        'sports-support-zone',
        [centerX, centerY, 0.02],
        [width, depth, 0.04],
        0,
        zone
      )
    )
  })

  courts.forEach((court, index) => {
    const dimensions = Array.isArray(court?.dimensions) ? court.dimensions : [28, 15]
    const length = clamp(safeNumber(dimensions[0], 28), 8, 120)
    const width = clamp(safeNumber(dimensions[1], 15), 6, 80)
    const position = Array.isArray(court?.position)
      ? court.position
      : [(index % courtColumns) * 42, Math.floor(index / courtColumns) * 28, 0]
    const centerX = safeNumber(position[0], (index % courtColumns) * 42)
    const centerY = safeNumber(position[1], Math.floor(index / courtColumns) * 28)

    elements.push(
      boxElement(
        String(court?.id || `COURT_${index + 1}`),
        'sports-court',
        [centerX, centerY, 0.04],
        [length, width, 0.08],
        0,
        court
      )
    )

    if (court?.spectator_support) {
      elements.push(
        boxElement(
          `${String(court?.id || `COURT_${index + 1}`)}_support`,
          'sports-support',
          [centerX, centerY - width * 0.6, 0.35],
          [Math.max(length * 0.55, 4), 1.4, 0.7],
          0,
          court
        )
      )
    }

    if ((court?.drainage_hook_ids ?? []).length) {
      elements.push(
        boxElement(
          `${String(court?.id || `COURT_${index + 1}`)}_drainage`,
          'sports-drainage',
          [centerX, centerY + width * 0.58, 0.06],
          [length, 0.3, 0.12],
          0,
          court
        )
      )
    }
  })

  equipmentItems.forEach((equipment, index) => {
    const position = Array.isArray(equipment?.position)
      ? equipment.position
      : [index * 2, -10, 0]
    const dimensions = Array.isArray(equipment?.dimensions) ? equipment.dimensions : [1.8, 0.6, 1.2]
    const width = clamp(safeNumber(dimensions[0], 1.8), 0.3, 12)
    const depth = clamp(safeNumber(dimensions[1], 0.6), 0.3, 12)
    const height = clamp(safeNumber(dimensions[2], 1.2), 0.3, 14)
    const assetUrl = resolveCatalogAssetUrl(equipment)

    elements.push(
      assetUrl
        ? assetElement(
            String(equipment?.id || `EQUIPMENT_${index + 1}`),
            'sports-equipment',
            assetUrl,
            [
              safeNumber(position[0], 0),
              safeNumber(position[1], 0),
              safeNumber(position[2], 0) + height * 0.5,
            ],
            [width, depth, height],
            0,
            equipment
          )
        : boxElement(
            String(equipment?.id || `EQUIPMENT_${index + 1}`),
            'sports-equipment',
            [
              safeNumber(position[0], 0),
              safeNumber(position[1], 0),
              safeNumber(position[2], 0) + height * 0.5,
            ],
            [width, depth, height],
            0,
            equipment
          )
    )
  })

  lightingSystems.forEach((lighting, index) => {
    const position = Array.isArray(lighting?.position)
      ? lighting.position
      : [index * 10, 18, 0]
    const height = clamp(
      safeNumber(lighting?.pole_height_m, Math.sqrt(Math.max(1, safeNumber(lighting?.coverage_area, 64)))),
      4,
      18
    )
    const assetUrl = resolveCatalogAssetUrl(lighting)

    elements.push(
      assetUrl
        ? assetElement(
            String(lighting?.id || `LIGHT_${index + 1}`),
            'sports-light',
            assetUrl,
            [
              safeNumber(position[0], 0),
              safeNumber(position[1], 0),
              safeNumber(position[2], 0) + height * 0.5,
            ],
            [0.35, 0.35, height],
            0,
            lighting
          )
        : boxElement(
            String(lighting?.id || `LIGHT_${index + 1}`),
            'sports-light',
            [
              safeNumber(position[0], 0),
              safeNumber(position[1], 0),
              safeNumber(position[2], 0) + height * 0.5,
            ],
            [0.35, 0.35, height],
            0,
            lighting
          )
    )
  })

  outdoorAssets.forEach((asset, index) => {
    const position = Array.isArray(asset?.position) ? asset.position : [index * 4, -18, 0]
    const width = clamp(safeNumber(asset?.width_m, 2.0), 0.4, 16)
    const depth = clamp(safeNumber(asset?.depth_m, 1.0), 0.4, 16)
    const height = clamp(safeNumber(asset?.height_m, 1.2), 0.2, 16)
    const assetUrl = resolveCatalogAssetUrl(asset)
    const normalizedType = String(asset?.type || 'outdoor_asset').toLowerCase()

    elements.push(
      assetUrl
        ? assetElement(
            String(asset?.id || `OUT_${index + 1}`),
            normalizedType,
            assetUrl,
            [safeNumber(position[0], 0), safeNumber(position[1], 0), safeNumber(position[2], 0) + height * 0.5],
            [width, depth, height],
            (safeNumber(asset?.rotation_deg, 0) * Math.PI) / 180,
            asset
          )
        : boxElement(
            String(asset?.id || `OUT_${index + 1}`),
            normalizedType,
            [safeNumber(position[0], 0), safeNumber(position[1], 0), safeNumber(position[2], 0) + height * 0.5],
            [width, depth, height],
            (safeNumber(asset?.rotation_deg, 0) * Math.PI) / 180,
            asset
          )
    )
  })

  const layeredElements = elements.map(withUnifiedViewerLayer)
  return {
    elements: layeredElements,
    totalElements: layeredElements.length,
  }
}

function wallMidpoint(wall: any): [number, number, number] {
  const x1 = safeNumber(wall?.x1, 0)
  const y1 = safeNumber(wall?.y1, 0)
  const x2 = safeNumber(wall?.x2, x1 + 3)
  const y2 = safeNumber(wall?.y2, y1)
  const height = safeNumber(wall?.height_m, 2.8)
  return [(x1 + x2) * 0.5, (y1 + y2) * 0.5, height + 0.45]
}

export function buildAIWorkflowViewerScene(
  snapshot: Partial<VestaSceneSnapshot> | null,
  reviewResult: any,
  appliedSuggestionIds: string[]
): { elements: BIMElement[]; totalElements: number; viewerQuality: 'balanced' } {
  const baseScene = buildVestaProxyScene(snapshot ?? {})
  const walls = Array.isArray(snapshot?.walls) ? snapshot!.walls : []
  const wallById = new Map<string, any>()
  walls.forEach((wall) => wallById.set(String(wall?.id || ''), wall))

  const overlayElements: BIMElement[] = []
  const issues = Array.isArray(reviewResult?.issues) ? reviewResult.issues : []
  const suggestions = Array.isArray(reviewResult?.suggestions) ? reviewResult.suggestions : []

  issues.forEach((issue: any, index: number) => {
    const wall = wallById.get(String(issue?.target_element_id || ''))
    const [x, y, z] = wall ? wallMidpoint(wall) : [index * 1.5, -6, 1.8]
    overlayElements.push(
      boxElement(
        `${String(issue?.id || `AI_ISSUE_${index + 1}`)}_marker`,
        'ai-issue',
        [x, y, z],
        [0.45, 0.45, 0.45],
        0,
        issue
      )
    )
  })

  suggestions.forEach((suggestion: any, index: number) => {
    const wall = wallById.get(String(suggestion?.target_element_id || ''))
    const [x, y, z] = wall ? wallMidpoint(wall) : [index * 1.5, 6, 1.8]
    const type = appliedSuggestionIds.includes(String(suggestion?.id || '')) ? 'ai-applied' : 'ai-suggestion'
    overlayElements.push(
      boxElement(
        `${String(suggestion?.id || `AI_SUGGESTION_${index + 1}`)}_marker`,
        type,
        [x, y, z + (type === 'ai-applied' ? 0.45 : 0.2)],
        [0.38, 0.38, type === 'ai-applied' ? 0.72 : 0.52],
        0,
        suggestion
      )
    )
  })

  return {
    elements: [...baseScene.elements, ...overlayElements],
    totalElements: baseScene.elements.length + overlayElements.length,
    viewerQuality: 'balanced',
  }
}
