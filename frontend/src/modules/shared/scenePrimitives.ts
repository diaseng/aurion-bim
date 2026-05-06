import type { BIMElement } from '@/types'

function safeNumber(value: unknown, fallback = 0): number {
  const numeric = Number(value)
  return Number.isFinite(numeric) ? numeric : fallback
}

export function boxElement(
  id: string,
  type: string,
  position: [number, number, number],
  scale: [number, number, number],
  rotationZ = 0,
  properties: Record<string, unknown> = {}
): BIMElement {
  return {
    id,
    type,
    name: id,
    discipline: typeof properties.discipline === 'string' ? properties.discipline : undefined,
    layer: typeof properties.layer === 'string' ? properties.layer : undefined,
    geometry: {
      position,
      rotation: [0, 0, rotationZ],
      scale,
    },
    properties,
  }
}

export function assetElement(
  id: string,
  type: string,
  assetUrl: string,
  position: [number, number, number],
  scale: [number, number, number] = [1, 1, 1],
  rotationZ = 0,
  properties: Record<string, unknown> = {}
): BIMElement {
  return {
    id,
    type,
    name: id,
    discipline: typeof properties.discipline === 'string' ? properties.discipline : undefined,
    layer: typeof properties.layer === 'string' ? properties.layer : undefined,
    assetUrl,
    geometry: {
      position,
      rotation: [0, 0, rotationZ],
      scale,
    },
    properties: {
      ...properties,
      assetUrl,
    },
  }
}

export function resolveCatalogAssetUrl(item: any): string {
  const catalog = item?.catalog && typeof item.catalog === 'object' ? item.catalog : {}
  const representations =
    catalog?.asset_representations && typeof catalog.asset_representations === 'object'
      ? catalog.asset_representations
      : {}

  return String(
    item?.assetUrl ||
      item?.preview_asset ||
      catalog?.preview_asset ||
      representations?.hero_glb ||
      representations?.full_glb ||
      representations?.proxy_glb ||
      ''
  )
}

export function segmentElement(
  id: string,
  type: string,
  start: unknown,
  end: unknown,
  thickness: number,
  height: number,
  properties: Record<string, unknown> = {}
): BIMElement {
  const a = Array.isArray(start) ? start : []
  const b = Array.isArray(end) ? end : []
  const x1 = safeNumber(a[0], 0)
  const y1 = safeNumber(a[1], 0)
  const z1 = safeNumber(a[2], 0)
  const x2 = safeNumber(b[0], 0)
  const y2 = safeNumber(b[1], 0)
  const z2 = safeNumber(b[2], z1)

  const dx = x2 - x1
  const dy = y2 - y1
  const dz = z2 - z1
  const length = Math.max(0.05, Math.hypot(dx, dy, dz))
  const angle = Math.atan2(dy, dx)

  return boxElement(
    id,
    type,
    [(x1 + x2) * 0.5, (y1 + y2) * 0.5, (z1 + z2) * 0.5],
    [length, Math.max(0.05, thickness), Math.max(0.05, height)],
    angle,
    properties
  )
}

export function rectangleFootprint(
  x: number,
  y: number,
  width: number,
  depth: number
): [number, number, number, number] {
  return [x + width * 0.5, y + depth * 0.5, width, depth]
}
