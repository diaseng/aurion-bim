import type { BIMElement, FederationSurface } from '@/types'
import { assetElement, boxElement, rectangleFootprint, segmentElement } from './scenePrimitives'

function safeNumber(value: unknown, fallback = 0): number {
  const numeric = Number(value)
  return Number.isFinite(numeric) ? numeric : fallback
}

function wallPoint(wall: any, offset: number): [number, number, number] {
  const x1 = safeNumber(wall?.params?.x1, 0)
  const y1 = safeNumber(wall?.params?.y1, 0)
  const x2 = safeNumber(wall?.params?.x2, 0)
  const y2 = safeNumber(wall?.params?.y2, 0)
  const dx = x2 - x1
  const dy = y2 - y1
  const length = Math.hypot(dx, dy) || 1
  const ratio = offset / length
  return [x1 + dx * ratio, y1 + dy * ratio, 0]
}

function withDiscipline(element: BIMElement, discipline: unknown): BIMElement {
  const normalizedDiscipline = String(discipline || '')
  return { ...element, discipline: normalizedDiscipline, layer: element.layer || normalizedDiscipline }
}

function normalizeElementType(rawType: unknown): string {
  const value = String(rawType || 'generic').toLowerCase()
  if (value.includes('ifcwall')) return 'wall'
  if (value.includes('ifcslab')) return 'slab'
  if (value.includes('ifcdoor')) return 'door'
  if (value.includes('ifcwindow')) return 'window'
  if (value.includes('ifcroof')) return 'roof'
  if (value.includes('ifcstair')) return 'stair'
  if (value.includes('ifcbeam')) return 'beam'
  if (value.includes('ifccolumn')) return 'column'
  return value
}

function fallbackBoxScale(type: string): [number, number, number] {
  if (type === 'beam') return [3, 0.3, 0.5]
  if (type === 'column') return [0.4, 0.4, 3]
  if (type === 'pump') return [1.2, 0.8, 0.8]
  if (type === 'light') return [1.2, 0.2, 0.2]
  if (type === 'outlet') return [0.2, 0.1, 0.2]
  if (type === 'pool') return [4, 2.5, 1.2]
  return [1, 1, 1]
}

function convertFederatedElement(element: any, index: number, wallById: Map<string, any>): BIMElement {
  const type = normalizeElementType(element?.element_type || element?.type || element?.ifc_class)
  const params = element?.params ?? {}
  const geometryRef = element?.geometry_ref ?? {}
  const discipline = element?.discipline
  const assetUrl = String(
    geometryRef?.asset_url ||
      geometryRef?.glb_public_url ||
      geometryRef?.glb_url ||
      ''
  )

  if (assetUrl) {
    return withDiscipline(
      assetElement(
        String(element.id),
        type,
        assetUrl,
        [safeNumber(params.x, index * 1.5), safeNumber(params.y, 0), safeNumber(params.z, 0)],
        [
          Math.max(0.1, safeNumber(params.scale_x, safeNumber(params.scale, 1))),
          Math.max(0.1, safeNumber(params.scale_y, safeNumber(params.scale, 1))),
          Math.max(0.1, safeNumber(params.scale_z, safeNumber(params.scale, 1))),
        ],
        (safeNumber(params.rotation_deg, 0) * Math.PI) / 180,
        params
      ),
      discipline
    )
  }

  if (type === 'wall') {
    return withDiscipline(
      segmentElement(
        String(element.id),
        type,
        [safeNumber(params.x1, 0), safeNumber(params.y1, 0), safeNumber(params.height, 2.8) * 0.5],
        [safeNumber(params.x2, 4), safeNumber(params.y2, 0), safeNumber(params.height, 2.8) * 0.5],
        safeNumber(params.thickness, 0.15),
        safeNumber(params.height, 2.8),
        params
      ),
      discipline
    )
  }

  if (type === 'door' || type === 'window') {
    const wall = wallById.get(String(params.wall_id || ''))
    const [x, y] = wallPoint(wall, safeNumber(params.offset, type === 'door' ? 1 : 1.2))
    const height = safeNumber(params.height, type === 'door' ? 2.1 : 1.1)
    const zBase = type === 'window' ? safeNumber(params.sill, 1.1) : 0
    return withDiscipline(
      boxElement(
        String(element.id),
        type,
        [x, y, zBase + height * 0.5],
        [safeNumber(params.width, type === 'door' ? 0.9 : 1.2), 0.1, height],
        0,
        params
      ),
      discipline
    )
  }

  if (type === 'slab' || type === 'roof') {
    const polygon = Array.isArray(params.polygon)
      ? params.polygon
      : Array.isArray(params.footprint)
        ? params.footprint
        : []
    const xs = polygon.map((point: number[]) => safeNumber(point?.[0], 0))
    const ys = polygon.map((point: number[]) => safeNumber(point?.[1], 0))
    const minX = xs.length ? Math.min(...xs) : index * 1.5
    const maxX = xs.length ? Math.max(...xs) : minX + 4
    const minY = ys.length ? Math.min(...ys) : 0
    const maxY = ys.length ? Math.max(...ys) : minY + 4
    const [cx, cy, width, depth] = rectangleFootprint(minX, minY, maxX - minX, maxY - minY)
    const height = type === 'roof' ? safeNumber(params.height, 1.2) : safeNumber(params.thickness, 0.12)
    return withDiscipline(
      boxElement(
        String(element.id),
        type,
        [cx, cy, height * 0.5 + (type === 'roof' ? 3 : 0)],
        [width, depth, Math.max(0.08, height)],
        0,
        params
      ),
      discipline
    )
  }

  if (type === 'stair') {
    const location = Array.isArray(params.location_xy) ? params.location_xy : [0, 0]
    const run = safeNumber(params.tread, 0.28) * safeNumber(params.steps, 16)
    const rise = safeNumber(params.riser, 0.175) * safeNumber(params.steps, 16)
    return withDiscipline(
      boxElement(
        String(element.id),
        type,
        [safeNumber(location[0], 0) + run * 0.5, safeNumber(location[1], 0), rise * 0.5],
        [Math.max(0.4, run), safeNumber(params.width, 1.2), Math.max(0.2, rise)],
        (safeNumber(params.rotation_deg, 0) * Math.PI) / 180,
        params
      ),
      discipline
    )
  }

  return withDiscipline(
    boxElement(
      String(element.id),
      type,
      [index * 1.5, 0, fallbackBoxScale(type)[2] * 0.5],
      fallbackBoxScale(type),
      0,
      params
    ),
    discipline
  )
}

export function buildLibraryPlacementElements(placements: any[]): BIMElement[] {
  return placements.map((placement, index) =>
    withDiscipline(
      assetElement(
        String(placement.id || `LIB_${index}`),
        String(placement.category || 'asset'),
        String(placement.asset_url || placement.assetUrl || ''),
        [safeNumber(placement.x, index * 1.5), safeNumber(placement.y, 0), safeNumber(placement.z, 0)],
        [
          Math.max(0.1, safeNumber(placement.scale, 1)),
          Math.max(0.1, safeNumber(placement.scale, 1)),
          Math.max(0.1, safeNumber(placement.scale, 1)),
        ],
        (safeNumber(placement.rotation_deg, 0) * Math.PI) / 180,
        placement
      ),
      placement.discipline
    )
  )
}

export function buildFederationViewerScene(
  federation: FederationSurface | null | undefined,
  disciplineFilter = 'all'
): {
  elements: BIMElement[]
  totalElements: number
  viewerLayers: Array<{ key: string; label: string; initialVisible: boolean }>
  federationOverlay: {
    clashSummary: FederationSurface['clash_detection'] | null | undefined
    complianceSummary: Array<{
      moduleId: string
      complianceStatus?: string | null
      abntRuleCount: number
      isoRuleCount: number
    }>
    linkedModels: Array<{
      importId: string
      modelName: string
      discipline: string
      coordinateSystem: string
    }>
  }
} {
  const allElements = Array.isArray(federation?.central_model?.elements)
    ? federation?.central_model?.elements ?? []
    : []
  const wallById = new Map<string, any>()
  allElements.forEach((element) => {
    if (normalizeElementType(element?.element_type || element?.type || element?.ifc_class) === 'wall') {
      wallById.set(String(element.id), element)
    }
  })

  const filteredElements =
    disciplineFilter === 'all'
      ? allElements
      : allElements.filter((element) => String(element?.discipline || '') === disciplineFilter)

  const elements = filteredElements.map((element, index) => convertFederatedElement(element, index, wallById))
  const viewerLayers = (federation?.layers ?? []).map((layer) => ({
    key: String(layer.discipline || '').toLowerCase(),
    label: String(layer.layer_name || layer.discipline || '').trim(),
    initialVisible: layer.visible_by_default !== false,
  }))
  const complianceSummary = Object.entries(federation?.compliance_by_module ?? {})
    .slice(0, 8)
    .map(([moduleId, summary]) => ({
      moduleId,
      complianceStatus: summary?.compliance_status,
      abntRuleCount: Array.isArray(summary?.abnt_rules_applied) ? summary.abnt_rules_applied.length : 0,
      isoRuleCount: Array.isArray(summary?.iso_rules_applied) ? summary.iso_rules_applied.length : 0,
    }))
  const linkedModels = (federation?.linked_models ?? []).map((item) => ({
    importId: item.import_id,
    modelName: item.model_name || item.filename,
    discipline: item.dominant_discipline || item.discipline_hint || 'mixed',
    coordinateSystem: item.coordinate_system || 'shared_project_base',
  }))
  return {
    elements,
    totalElements: elements.length,
    viewerLayers,
    federationOverlay: {
      clashSummary: federation?.clash_detection ?? null,
      complianceSummary,
      linkedModels,
    },
  }
}
