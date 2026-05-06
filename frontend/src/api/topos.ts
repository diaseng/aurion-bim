import { apiClient } from './client'

export interface ToposOsmContextFeature {
  id: string
  category: string
  tags?: Record<string, unknown>
  geometry?: {
    type?: string
    coordinates?: unknown
  }
  geometry_ref?: Record<string, unknown>
}

export interface ToposOsmContextResponse {
  lat: number
  lon: number
  radius: number
  status?: string
  reason?: string | null
  data?: Array<Record<string, unknown>>
  cached?: boolean
  error?: string
  fetched_at?: number
  layers: {
    roads_layer: ToposOsmContextFeature[]
    buildings_layer: ToposOsmContextFeature[]
    parcels_layer: ToposOsmContextFeature[]
    water_layer: ToposOsmContextFeature[]
    vegetation_layer: ToposOsmContextFeature[]
  }
}

export interface ToposTerrainPoint {
  id: string
  position: [number, number, number]
  elevation: number
}

export interface ToposTerrainMesh {
  id: string
  points: ToposTerrainPoint[]
  triangles: number[][]
  area_m2: number
}

export interface ToposTerrainImportResponse {
  status?: string
  reason?: string | null
  data?: Array<Record<string, unknown>>
  terrain_mesh?: ToposTerrainMesh
  elevation_data?: Record<string, unknown>
  bounds?: Record<string, unknown>
  source_metadata?: Record<string, unknown>
}

export interface ToposSatelliteTile {
  provider: string
  z: number
  x: number
  y: number
}

export interface ToposBBox {
  min_lat: number
  min_lon: number
  max_lat: number
  max_lon: number
}

export interface ToposEnvironmentDetectPayload {
  satellite_tile?: ToposSatelliteTile
  bbox?: ToposBBox
}

export interface ToposEnvironmentTree {
  id: string
  position: [number, number]
  species?: string | null
}

export interface ToposEnvironmentWaterBody {
  id: string
  polygon: Array<[number, number]>
}

export interface ToposEnvironmentBuiltMass {
  id: string
  centroid: [number, number]
  label?: string | null
}

export interface ToposEnvironmentDetectResponse {
  trees: ToposEnvironmentTree[]
  water_bodies: ToposEnvironmentWaterBody[]
  built_masses?: ToposEnvironmentBuiltMass[]
  note?: string | null
  status?: string
  reason?: string | null
  context_summary?: Record<string, unknown>
  orientation_hint?: Record<string, unknown>
  site_guidance?: Record<string, unknown>
  module_handoffs?: Array<Record<string, unknown>>
}

export interface ToposTileRequest {
  provider?: string
  z: number
  x: number
  y: number
}

export const toposAPI = {
  async getOsmContext(lat: number, lon: number, radius = 500, forceRefresh = false) {
    const params = new URLSearchParams({
      lat: String(lat),
      lon: String(lon),
      radius: String(radius),
      force_refresh: String(forceRefresh),
    })
    return apiClient.get<ToposOsmContextResponse>(`/topos/osm/context?${params.toString()}`)
  },

  async importTerrain(lat: number, lon: number) {
    const params = new URLSearchParams({
      lat: String(lat),
      lon: String(lon),
    })
    return apiClient.get<ToposTerrainImportResponse>(`/topos/terrain/import?${params.toString()}`)
  },

  async detectEnvironment(payload: ToposEnvironmentDetectPayload) {
    return apiClient.post<ToposEnvironmentDetectResponse>('/topos/environment/detect', payload)
  },

  buildTileUrl({ provider = 'google', z, x, y }: ToposTileRequest): string {
    const params = new URLSearchParams({
      provider,
      z: String(z),
      x: String(x),
      y: String(y),
    })
    return `${apiClient.baseURL}/topos/map/tiles?${params.toString()}`
  },
}
