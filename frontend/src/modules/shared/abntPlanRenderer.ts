export const ABNT_PLAN_CUT_HEIGHT_M = 1.2

export type AbntPlanHeightLayer = 'cut' | 'below' | 'above'

export interface AbntPlanClassifiedElement {
  baseElevationM: number
  topElevationM: number
  layer: AbntPlanHeightLayer
}

export interface AbntPlanStrokeStyle {
  width: number
  dash?: string
  opacity: number
  layer: AbntPlanHeightLayer
}

function finiteNumber(value: unknown, fallback: number): number {
  const numeric = Number(value)
  return Number.isFinite(numeric) ? numeric : fallback
}

function recordNumber(record: Record<string, unknown> | null | undefined, key: string, fallback: number): number {
  return finiteNumber(record?.[key], fallback)
}

export function classifyAbntPlanHeight(params: {
  baseElevationM?: unknown
  heightM?: unknown
  cutHeightM?: number
}): AbntPlanClassifiedElement {
  const cutHeightM = finiteNumber(params.cutHeightM, ABNT_PLAN_CUT_HEIGHT_M)
  const baseElevationM = finiteNumber(params.baseElevationM, 0)
  const topElevationM = baseElevationM + finiteNumber(params.heightM, 0)

  if (baseElevationM < cutHeightM && topElevationM > cutHeightM) {
    return { baseElevationM, topElevationM, layer: 'cut' }
  }

  if (baseElevationM >= cutHeightM) {
    return { baseElevationM, topElevationM, layer: 'above' }
  }

  return { baseElevationM, topElevationM, layer: 'below' }
}

export function resolveAbntPlanWallStrokeStyle(wall: {
  height_m?: unknown
  catalog?: Record<string, unknown> | null
}): AbntPlanStrokeStyle {
  const classification = classifyAbntPlanHeight({
    baseElevationM: recordNumber(wall.catalog, 'base_elevation_m', 0),
    heightM: wall.height_m,
  })

  if (classification.layer === 'cut') {
    return { width: 5, opacity: 1, layer: 'cut' }
  }

  if (classification.layer === 'above') {
    return { width: 1.8, dash: '7 5', opacity: 0.58, layer: 'above' }
  }

  return { width: 2.8, opacity: 0.95, layer: 'below' }
}
