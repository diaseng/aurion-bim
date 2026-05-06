import type {
  ToposEnvironmentDetectResponse,
  ToposOsmContextResponse,
  ToposTerrainImportResponse,
} from '@/api/topos'

const SITE_GEO_CONTEXT_KEY = 'aurion.geo.site_context'

export interface SiteGeoContext {
  lat: number
  lon: number
  radius: number
  tileZoom: number
  tileProvider: string
  updatedAt: string
  projectRotationDeg?: number
  projectAnchor?: [number, number, number]
  shadowPreview?: {
    enabled?: boolean
    studyHour?: number
    summary?: string | null
    solarAzimuthDeg?: number | null
    orientationStory?: string | null
    recommendedFacade?: string | null
    solarStrategy?: string | null
  } | null
  osmContext?: ToposOsmContextResponse | null
  terrainImport?: ToposTerrainImportResponse | null
  environmentDetection?: ToposEnvironmentDetectResponse | null
}

function isFiniteNumber(value: unknown): value is number {
  return typeof value === 'number' && Number.isFinite(value)
}

export function loadSiteGeoContext(): SiteGeoContext | null {
  if (typeof window === 'undefined') {
    return null
  }

  try {
    const raw = window.localStorage.getItem(SITE_GEO_CONTEXT_KEY)
    if (!raw) {
      return null
    }
    const parsed = JSON.parse(raw) as Partial<SiteGeoContext>
    if (!isFiniteNumber(parsed.lat) || !isFiniteNumber(parsed.lon)) {
      return null
    }
    return {
      lat: parsed.lat,
      lon: parsed.lon,
      radius: isFiniteNumber(parsed.radius) ? parsed.radius : 500,
      tileZoom: isFiniteNumber(parsed.tileZoom) ? parsed.tileZoom : 18,
      tileProvider: typeof parsed.tileProvider === 'string' && parsed.tileProvider ? parsed.tileProvider : 'google',
      updatedAt: typeof parsed.updatedAt === 'string' && parsed.updatedAt ? parsed.updatedAt : new Date().toISOString(),
      projectRotationDeg: isFiniteNumber(parsed.projectRotationDeg) ? parsed.projectRotationDeg : 0,
      projectAnchor: Array.isArray(parsed.projectAnchor) && parsed.projectAnchor.length >= 3
        ? [Number(parsed.projectAnchor[0] ?? 0), Number(parsed.projectAnchor[1] ?? 0), Number(parsed.projectAnchor[2] ?? 0)]
        : [0, 0, 0],
      shadowPreview:
        parsed.shadowPreview && typeof parsed.shadowPreview === 'object'
          ? {
              enabled: parsed.shadowPreview.enabled !== false,
              studyHour: isFiniteNumber(parsed.shadowPreview.studyHour) ? parsed.shadowPreview.studyHour : 15,
              summary: typeof parsed.shadowPreview.summary === 'string' ? parsed.shadowPreview.summary : null,
              solarAzimuthDeg: isFiniteNumber(parsed.shadowPreview.solarAzimuthDeg)
                ? parsed.shadowPreview.solarAzimuthDeg
                : null,
              orientationStory:
                typeof parsed.shadowPreview.orientationStory === 'string'
                  ? parsed.shadowPreview.orientationStory
                  : null,
              recommendedFacade:
                typeof parsed.shadowPreview.recommendedFacade === 'string'
                  ? parsed.shadowPreview.recommendedFacade
                  : null,
              solarStrategy:
                typeof parsed.shadowPreview.solarStrategy === 'string'
                  ? parsed.shadowPreview.solarStrategy
                  : null,
            }
          : {
              enabled: true,
              studyHour: 15,
              summary: null,
              solarAzimuthDeg: null,
              orientationStory: null,
              recommendedFacade: null,
              solarStrategy: null,
            },
      osmContext: parsed.osmContext ?? null,
      terrainImport: parsed.terrainImport ?? null,
      environmentDetection: parsed.environmentDetection ?? null,
    }
  } catch {
    return null
  }
}

export function saveSiteGeoContext(
  value: Omit<SiteGeoContext, 'updatedAt'> | SiteGeoContext
): SiteGeoContext | null {
  if (typeof window === 'undefined') {
    return null
  }

  const normalized: SiteGeoContext = {
    ...value,
    updatedAt: new Date().toISOString(),
  }

  try {
    window.localStorage.setItem(SITE_GEO_CONTEXT_KEY, JSON.stringify(normalized))
    return normalized
  } catch {
    return normalized
  }
}

export function clearSiteGeoContext(): void {
  if (typeof window === 'undefined') {
    return
  }
  window.localStorage.removeItem(SITE_GEO_CONTEXT_KEY)
}
