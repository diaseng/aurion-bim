import React from 'react'
import { Button, Input } from '@/components/ui'
import { apiClient } from '@/api/client'
import { projectsAPI } from '@/api/projects'
import { vestaAPI, type LibraryCatalogItem } from '@/api/vesta'
import { saturnoAPI } from '@/api/saturno'
import { useAppStore } from '@/state/appStore'
import { getProjectDocumentationPackage, useProjectStore } from '@/state/projectStore'
import { useRuntimeFeedbackStore } from '@/state/runtimeFeedbackStore'
import { DEFAULT_BIM_LEVELS, normalizeBimLevelId } from '@/state/viewportStore'
import type { FederationSurface, RevisionSummary } from '@/types'
import { DisciplineWorkspace, type DisciplineResourceConfig } from './shared/DisciplineWorkspace'
import { buildFederationViewerScene, buildLibraryPlacementElements } from './shared/federationScene'
import { AiUserAssistPanel } from './shared/AiUserAssistPanel'
import { loadSiteGeoContext, type SiteGeoContext } from './shared/geoSession'
import { FederationVisibilityPanel } from './shared/FederationVisibilityPanel'
import { VestaDirectModelingPanel } from './shared/VestaDirectModelingPanel'
import { VestaPlanCanvas } from './shared/VestaPlanCanvas'
import { VestaSheetDocumentationPanel } from './shared/VestaSheetDocumentationPanel'
import { WorkspaceNoticeStrip } from './shared/WorkspaceNoticeStrip'
import { isProductSurfaceTechnicalErrorMessage } from './shared/WorkspaceStatePanel'
import { buildVestaSprintScene } from './shared/vestaGeoScene'
import { evaluateVestaConsistency } from './shared/vestaConsistency'
import { numberValue, point2, rectanglePolygon, textValue } from './shared/configHelpers'
import { useSyncedProjectField } from './shared/projectSync'
import { boxElement, rectangleFootprint, segmentElement } from './shared/scenePrimitives'
import {
  clearPendingVestaSeed,
  loadPendingVestaSeed,
  summarizeVestaSeed,
  type VestaSceneSeed,
} from './shared/vestaSeedBridge'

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

function recordValue(value: unknown): Record<string, unknown> | null {
  if (!value || typeof value !== 'object' || Array.isArray(value)) {
    return null
  }
  return value as Record<string, unknown>
}

function firstTextValue(...values: unknown[]): string | null {
  for (const value of values) {
    if (typeof value === 'string' && value.trim()) {
      return value.trim()
    }
    if (typeof value === 'number' && Number.isFinite(value)) {
      return String(value)
    }
  }
  return null
}

function firstNumberValue(...values: unknown[]): number | null {
  for (const value of values) {
    if (typeof value === 'number' && Number.isFinite(value)) {
      return value
    }
    if (typeof value === 'string' && value.trim()) {
      const parsed = Number(value)
      if (Number.isFinite(parsed)) {
        return parsed
      }
    }
  }
  return null
}

function withProjectQuery(endpoint: string, projectId: string): string {
  if (!projectId) {
    return endpoint
  }
  return `${endpoint}${endpoint.includes('?') ? '&' : '?'}project_id=${encodeURIComponent(projectId)}`
}

function isWallLibraryItem(item: LibraryCatalogItem | null): boolean {
  const category = String(item?.category || '').toLowerCase()
  if (['wall', 'walls', 'parede', 'paredes'].includes(category)) {
    return true
  }
  const hint = `${item?.display_name || ''} ${item?.technical_name || ''} ${item?.family_kind || ''}`.toLowerCase()
  return hint.includes('wall') || hint.includes('parede')
}

const resources: DisciplineResourceConfig[] = [
  {
    key: 'walls',
    label: 'Paredes',
    endpoint: '/vesta/walls',
    idPrefix: 'W',
    description: 'Desenho autoral de paredes com comprimento, altura e espessura reais.',
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: 'Nivel', defaultValue: 'level_0' },
      { name: 'x1', label: 'X1', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'y1', label: 'Y1', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'x2', label: 'X2', type: 'number', step: '0.1', defaultValue: '4' },
      { name: 'y2', label: 'Y2', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'height_m', label: 'Altura', type: 'number', step: '0.1', defaultValue: '2.8' },
      { name: 'thickness_m', label: 'Espessura', type: 'number', step: '0.01', defaultValue: '0.15' },
      { name: 'material', label: 'Material', defaultValue: 'Concrete Block' },
    ],
    buildPayload: (values) => ({
      id: textValue(values, 'id'),
      level_id: normalizeBimLevelId(textValue(values, 'level_id', 'level_0')),
      x1: numberValue(values, 'x1', 0),
      y1: numberValue(values, 'y1', 0),
      x2: numberValue(values, 'x2', 4),
      y2: numberValue(values, 'y2', 0),
      height_m: numberValue(values, 'height_m', 2.8),
      thickness_m: numberValue(values, 'thickness_m', 0.15),
      material: textValue(values, 'material', 'Concrete Block'),
      sinapi_code: '',
    }),
    itemSummary: (item) =>
      `Nivel ${item.level_id} | (${item.x1}, ${item.y1}) -> (${item.x2}, ${item.y2}) | h=${item.height_m}m`,
  },
  {
    key: 'doors',
    label: 'Portas',
    endpoint: '/vesta/doors',
    idPrefix: 'D',
    description: 'Portas vinculadas a paredes existentes com offset real de implantacao.',
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: 'Nivel', defaultValue: 'level_0' },
      { name: 'wall_id', label: 'Parede', placeholder: 'W_...' },
      { name: 'offset_m', label: 'Offset', type: 'number', step: '0.1', defaultValue: '1' },
      { name: 'sill_m', label: 'Soleira', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'width_m', label: 'Largura', type: 'number', step: '0.1', defaultValue: '0.9' },
      { name: 'height_m', label: 'Altura', type: 'number', step: '0.1', defaultValue: '2.1' },
    ],
    buildPayload: (values) => ({
      id: textValue(values, 'id'),
      level_id: normalizeBimLevelId(textValue(values, 'level_id', 'level_0')),
      wall_id: textValue(values, 'wall_id'),
      offset_m: numberValue(values, 'offset_m', 1),
      sill_m: numberValue(values, 'sill_m', 0),
      width_m: numberValue(values, 'width_m', 0.9),
      height_m: numberValue(values, 'height_m', 2.1),
      thickness_m: 0.04,
      frame_m: 0.06,
      material: 'Wood',
      sinapi_code: '',
    }),
    itemSummary: (item) =>
      `Parede ${item.wall_id || 'n/a'} | ${item.width_m} x ${item.height_m}m | offset ${item.offset_m}m`,
  },
  {
    key: 'windows',
    label: 'Janelas',
    endpoint: '/vesta/windows',
    idPrefix: 'WIN',
    description: 'Janelas BIM com peitoril e vao posicionados na parede canonica.',
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: 'Nivel', defaultValue: 'level_0' },
      { name: 'wall_id', label: 'Parede', placeholder: 'W_...' },
      { name: 'offset_m', label: 'Offset', type: 'number', step: '0.1', defaultValue: '1.2' },
      { name: 'sill_m', label: 'Peitoril', type: 'number', step: '0.1', defaultValue: '1.1' },
      { name: 'width_m', label: 'Largura', type: 'number', step: '0.1', defaultValue: '1.2' },
      { name: 'height_m', label: 'Altura', type: 'number', step: '0.1', defaultValue: '1' },
    ],
    buildPayload: (values) => ({
      id: textValue(values, 'id'),
      level_id: normalizeBimLevelId(textValue(values, 'level_id', 'level_0')),
      wall_id: textValue(values, 'wall_id'),
      offset_m: numberValue(values, 'offset_m', 1.2),
      sill_m: numberValue(values, 'sill_m', 1.1),
      width_m: numberValue(values, 'width_m', 1.2),
      height_m: numberValue(values, 'height_m', 1),
      thickness_m: 0.04,
      frame_m: 0.06,
      material: 'Aluminum',
      sinapi_code: '',
    }),
    itemSummary: (item) =>
      `Parede ${item.wall_id || 'n/a'} | ${item.width_m} x ${item.height_m}m | peitoril ${item.sill_m}m`,
  },
  {
    key: 'slabs',
    label: 'Lajes',
    endpoint: '/vesta/slabs',
    idPrefix: 'SLAB',
    description: 'Lajes parametricas minimas por retangulo seguro convertido para poligono.',
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: 'Nivel', defaultValue: 'level_0' },
      { name: 'origin_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'origin_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'width_m', label: 'Largura', type: 'number', step: '0.1', defaultValue: '6' },
      { name: 'depth_m', label: 'Profundidade', type: 'number', step: '0.1', defaultValue: '4' },
      { name: 'thickness_m', label: 'Espessura', type: 'number', step: '0.01', defaultValue: '0.12' },
    ],
    buildPayload: (values) => {
      const x = numberValue(values, 'origin_x', 0)
      const y = numberValue(values, 'origin_y', 0)
      const width = numberValue(values, 'width_m', 6)
      const depth = numberValue(values, 'depth_m', 4)
      return {
        id: textValue(values, 'id'),
        level_id: normalizeBimLevelId(textValue(values, 'level_id', 'level_0')),
        polygon: rectanglePolygon(x, y, width, depth),
        thickness_m: numberValue(values, 'thickness_m', 0.12),
        material: 'Concrete',
        sinapi_code: '',
      }
    },
    itemSummary: (item) => `Nivel ${item.level_id} | ${item.polygon?.length ?? 0} vertices | e=${item.thickness_m}m`,
  },
  {
    key: 'ceilings',
    label: 'Forros',
    endpoint: '/vesta/ceilings',
    idPrefix: 'CEIL',
    description: 'Forros hospedados em nivel, mantendo o fechamento superior como elemento BIM real.',
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: 'Nivel', defaultValue: 'level_0' },
      { name: 'origin_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'origin_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'width_m', label: 'Largura', type: 'number', step: '0.1', defaultValue: '6' },
      { name: 'depth_m', label: 'Profundidade', type: 'number', step: '0.1', defaultValue: '4' },
      { name: 'height_m', label: 'Cota', type: 'number', step: '0.1', defaultValue: '2.8' },
      { name: 'thickness_m', label: 'Espessura', type: 'number', step: '0.01', defaultValue: '0.04' },
    ],
    buildPayload: (values) => {
      const x = numberValue(values, 'origin_x', 0)
      const y = numberValue(values, 'origin_y', 0)
      const width = numberValue(values, 'width_m', 6)
      const depth = numberValue(values, 'depth_m', 4)
      return {
        id: textValue(values, 'id'),
        level_id: normalizeBimLevelId(textValue(values, 'level_id', 'level_0')),
        polygon: rectanglePolygon(x, y, width, depth),
        height_m: numberValue(values, 'height_m', 2.8),
        thickness_m: numberValue(values, 'thickness_m', 0.04),
        material: 'Gypsum',
        sinapi_code: '',
      }
    },
    itemSummary: (item) => `Nivel ${item.level_id} | forro ${item.polygon?.length ?? 0} vertices | h=${item.height_m ?? 2.8}m`,
  },
  {
    key: 'roofs',
    label: 'Telhados',
    endpoint: '/vesta/roofs',
    idPrefix: 'ROOF',
    description: 'Telhados minimos com footprint, slope e height offset parametricos.',
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: 'Nivel', defaultValue: 'level_0' },
      { name: 'origin_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'origin_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'width_m', label: 'Largura', type: 'number', step: '0.1', defaultValue: '6' },
      { name: 'depth_m', label: 'Profundidade', type: 'number', step: '0.1', defaultValue: '4' },
      { name: 'height_m', label: 'Altura', type: 'number', step: '0.1', defaultValue: '1.2' },
      { name: 'slope_ratio', label: 'Slope', type: 'number', step: '0.01', defaultValue: '0.15' },
      { name: 'ridge_axis', label: 'Ridge axis', defaultValue: 'x' },
      { name: 'height_offset_m', label: 'Offset Z', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'eave_overhang_m', label: 'Eave', type: 'number', step: '0.05', defaultValue: '0.2' },
      { name: 'thickness_m', label: 'Espessura', type: 'number', step: '0.01', defaultValue: '0.08' },
    ],
    buildPayload: (values) => {
      const x = numberValue(values, 'origin_x', 0)
      const y = numberValue(values, 'origin_y', 0)
      const width = numberValue(values, 'width_m', 6)
      const depth = numberValue(values, 'depth_m', 4)
      return {
        id: textValue(values, 'id'),
        level_id: normalizeBimLevelId(textValue(values, 'level_id', 'level_0')),
        footprint: rectanglePolygon(x, y, width, depth),
        height_m: numberValue(values, 'height_m', 1.2),
        slope_ratio: numberValue(values, 'slope_ratio', 0.15),
        ridge_axis: textValue(values, 'ridge_axis', 'x') === 'y' ? 'y' : 'x',
        height_offset_m: numberValue(values, 'height_offset_m', 0),
        eave_overhang_m: numberValue(values, 'eave_overhang_m', 0.2),
        thickness_m: numberValue(values, 'thickness_m', 0.08),
        material: 'Ceramic Tile',
      }
    },
    itemSummary: (item) =>
      `Nivel ${item.level_id} | ridge ${item.ridge_axis || 'x'} | slope ${item.slope_ratio ?? 0.15} | eave ${item.eave_overhang_m ?? 0}m`,
  },
  {
    key: 'stairs',
    label: 'Escadas',
    endpoint: '/vesta/stairs',
    idPrefix: 'STAIR',
    description: 'Escadas parametricas basicas com numero de degraus, piso, espelho e rotacao.',
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'base_level_id', label: 'Nivel base', defaultValue: 'level_0' },
      { name: 'top_level_id', label: 'Nivel topo', defaultValue: 'level_1' },
      { name: 'location_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'location_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'width_m', label: 'Largura', type: 'number', step: '0.1', defaultValue: '1.2' },
      { name: 'steps', label: 'Degraus', type: 'number', step: '1', defaultValue: '16' },
      { name: 'riser_m', label: 'Espelho', type: 'number', step: '0.01', defaultValue: '0.175' },
      { name: 'tread_m', label: 'Piso', type: 'number', step: '0.01', defaultValue: '0.28' },
      { name: 'rotation_deg', label: 'Rotacao', type: 'number', step: '1', defaultValue: '0' },
    ],
    buildPayload: (values) => ({
      id: textValue(values, 'id'),
      base_level_id: normalizeBimLevelId(textValue(values, 'base_level_id', 'level_0')),
      top_level_id: normalizeBimLevelId(textValue(values, 'top_level_id', 'level_1')),
      location_xy: point2(values, 'location', [0, 0]),
      width_m: numberValue(values, 'width_m', 1.2),
      steps: numberValue(values, 'steps', 16),
      riser_m: numberValue(values, 'riser_m', 0.175),
      tread_m: numberValue(values, 'tread_m', 0.28),
      rotation_deg: numberValue(values, 'rotation_deg', 0),
      material: 'Concrete',
    }),
    itemSummary: (item) =>
      `${item.base_level_id} -> ${item.top_level_id} | ${item.steps} degraus | largura ${item.width_m}m`,
  },
  {
    key: 'ramps',
    label: 'Rampas',
    endpoint: '/vesta/ramps',
    idPrefix: 'RAMP',
    description: 'Rampas minimas por caminho com largura, desnivel e slope consistentes para export IFC.',
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'base_level_id', label: 'Nivel base', defaultValue: 'level_0' },
      { name: 'top_level_id', label: 'Nivel topo', defaultValue: 'level_1' },
      { name: 'path_start_x', label: 'X1', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'path_start_y', label: 'Y1', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'path_end_x', label: 'X2', type: 'number', step: '0.1', defaultValue: '4' },
      { name: 'path_end_y', label: 'Y2', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'width_m', label: 'Largura', type: 'number', step: '0.1', defaultValue: '1.2' },
      { name: 'rise_m', label: 'Desnivel', type: 'number', step: '0.1', defaultValue: '0.75' },
      { name: 'run_m', label: 'Desenvolvimento', type: 'number', step: '0.1', defaultValue: '4' },
      { name: 'slope_ratio', label: 'Slope', type: 'number', step: '0.01', defaultValue: '0.19' },
      { name: 'thickness_m', label: 'Espessura', type: 'number', step: '0.01', defaultValue: '0.12' },
    ],
    buildPayload: (values) => ({
      id: textValue(values, 'id'),
      base_level_id: normalizeBimLevelId(textValue(values, 'base_level_id', 'level_0')),
      top_level_id: normalizeBimLevelId(textValue(values, 'top_level_id', 'level_1')),
      path_start: point2(values, 'path_start', [0, 0]),
      path_end: point2(values, 'path_end', [4, 0]),
      width_m: numberValue(values, 'width_m', 1.2),
      rise_m: numberValue(values, 'rise_m', 0.75),
      run_m: numberValue(values, 'run_m', 4),
      slope_ratio: numberValue(values, 'slope_ratio', 0.19),
      thickness_m: numberValue(values, 'thickness_m', 0.12),
      material: 'Concrete',
    }),
    itemSummary: (item) =>
      `${item.base_level_id} -> ${item.top_level_id || 'n/a'} | slope ${item.slope_ratio ?? 0} | rise ${item.rise_m}m`,
  },
]

const EMPTY_RESOURCE_ITEMS: any[] = []

function metrics(summary: any, itemsByResource: Record<string, any[]>) {
  const counts = summary?.counts ?? {}
  const quantities = summary?.quantities ?? {}
  const fallbackCount =
    Object.values(itemsByResource).reduce((total, current) => total + (current?.length ?? 0), 0) || 0

  return [
    { label: 'Elementos', value: String(fallbackCount) },
    { label: 'Paredes', value: String(counts.walls ?? itemsByResource.walls?.length ?? 0) },
    { label: 'Lajes', value: String(counts.slabs ?? itemsByResource.slabs?.length ?? 0) },
    { label: 'Forros', value: String(counts.ceilings ?? itemsByResource.ceilings?.length ?? 0) },
    { label: 'Telhados', value: String(counts.roofs ?? itemsByResource.roofs?.length ?? 0) },
    { label: 'Escadas', value: String(counts.stairs ?? itemsByResource.stairs?.length ?? 0) },
    { label: 'Rampas', value: String(counts.ramps ?? itemsByResource.ramps?.length ?? 0) },
    { label: 'Area de laje', value: `${Number(quantities.slab_area_m2 ?? 0).toFixed(2)} m2` },
  ]
}

function buildAuthoringScene(itemsByResource: Record<string, any[]>, libraryPlacements: any[] = []) {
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
      const xs = footprint.map((point: number[]) => Number(point[0] ?? 0))
      const ys = footprint.map((point: number[]) => Number(point[1] ?? 0))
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
      const run = Number(ramp.run_m ?? Math.hypot(Number(end[0] ?? 4) - Number(start[0] ?? 0), Number(end[1] ?? 0) - Number(start[1] ?? 0)))
      const rise = Number(ramp.rise_m ?? 0.75)
      const cx = (Number(start[0] ?? 0) + Number(end[0] ?? 4)) * 0.5
      const cy = (Number(start[1] ?? 0) + Number(end[1] ?? 0)) * 0.5
      return boxElement(
        String(ramp.id),
        'ramp',
        [cx, cy, rise * 0.5],
        [Math.max(run, 0.5), Number(ramp.width_m ?? 1.2), Math.max(rise, Number(ramp.thickness_m ?? 0.12))],
        (Number(ramp.rotation_deg ?? 0) * Math.PI) / 180,
        ramp
      )
    }),
    ...buildLibraryPlacementElements(libraryPlacements),
  ]

  return {
    elements,
    totalElements: elements.length,
  }
}

function formatRevisionTimestamp(value?: string | null): string {
  if (!value) {
    return 'n/a'
  }
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString('pt-BR')
}

function formatTiming(durationMs?: number | null): string {
  const value = Number(durationMs ?? 0)
  if (!Number.isFinite(value) || value <= 0) {
    return 'n/a'
  }
  if (value < 1000) {
    return `${value.toFixed(0)} ms`
  }
  return `${(value / 1000).toFixed(2)} s`
}

function selectedWallFromElement(element: any): {
  id: string
  level_id: string
  x1: number
  y1: number
  x2: number
  y2: number
  height_m: number
  thickness_m: number
} | null {
  if (String(element?.type || '').toLowerCase() !== 'wall') {
    return null
  }
  const wall = element?.properties && typeof element.properties === 'object' ? element.properties : element
  return {
    id: String(wall?.id || element?.id || ''),
    level_id: normalizeBimLevelId(wall?.level_id || 'level_0'),
    x1: Number(wall?.x1 ?? 0),
    y1: Number(wall?.y1 ?? 0),
    x2: Number(wall?.x2 ?? 0),
    y2: Number(wall?.y2 ?? 0),
    height_m: Number(wall?.height_m ?? 2.8),
    thickness_m: Number(wall?.thickness_m ?? 0.15),
  }
}

function activeHostWallIdFromElement(element: any): string | null {
  const selectedWall = selectedWallFromElement(element)
  if (selectedWall?.id) {
    return selectedWall.id
  }
  const source = element?.properties && typeof element.properties === 'object' ? element.properties : element
  return firstTextValue(source?.wall_id, source?.host_id)
}

function wallLengthMeters(wall: { x1: number; y1: number; x2: number; y2: number }): number {
  return Math.hypot(Number(wall.x2) - Number(wall.x1), Number(wall.y2) - Number(wall.y1))
}

function wallMidpoint2D(wall: { x1: number; y1: number; x2: number; y2: number }): [number, number] {
  return [Number(((wall.x1 + wall.x2) * 0.5).toFixed(3)), Number(((wall.y1 + wall.y2) * 0.5).toFixed(3))]
}

function summarizeDocumentationUsability(documentationResult: any, rooms: any[]) {
  const namedRooms = rooms
    .map((room) => String(room?.name || '').trim())
    .filter(Boolean)
  const unnamedRooms = Math.max(0, rooms.length - namedRooms.length)
  const readableViews =
    Number(documentationResult?.floor_plans?.length ?? 0) +
    Number(documentationResult?.sections?.length ?? 0) +
    Number(documentationResult?.elevations?.length ?? 0)

  return {
    scaleLabel: String(
      documentationResult?.metadata?.scale ||
        documentationResult?.metadata?.default_scale ||
        documentationResult?.sheets?.[0]?.titleBlock?.scale ||
        documentationResult?.abnt_features?.visible_scale ||
        '1:100'
    ),
    namedRooms,
    unnamedRooms,
    readableViews,
    sheetCount: Number(documentationResult?.sheets?.length ?? documentationResult?.sheet_count ?? 0),
    sheetName: String(documentationResult?.sheets?.[0]?.name || documentationResult?.sheet_name || 'Prancha principal'),
  }
}

function normalizeConstraintSnapshot(payload: any): Array<{
  id: string
  type: string
  referenceId: string
  targetId: string
  satisfied: boolean
}> {
  const constraints = Array.isArray(payload?.constraints) ? payload.constraints : []
  const satisfaction = payload?.satisfaction && typeof payload.satisfaction === 'object' ? payload.satisfaction : {}
  return constraints.map((constraint: any) => {
    const params = constraint?.params && typeof constraint.params === 'object' ? constraint.params : {}
    const referenceId = String(params.wall_id_1 || params.wall_id || '')
    const targetId = String(params.wall_id_2 || params.wall_id || '')
    return {
      id: String(constraint?.id || ''),
      type: String(constraint?.type || ''),
      referenceId,
      targetId,
      satisfied: Boolean(satisfaction?.[String(constraint?.id || '')]),
    }
  })
}

function normalizeVestaConsistencySummary(payload: any) {
  const issues = Array.isArray(payload?.issues) ? payload.issues : []
  return {
    status: String(payload?.status || 'warning') === 'pass' ? 'pass' : 'warning',
    headline: String(payload?.headline || 'Revisao de consistencia indisponivel.'),
    issues: issues.map((issue: any) => ({
      code: String(issue?.code || 'warning'),
      severity: String(issue?.severity || 'warning'),
      message: String(issue?.message || ''),
      relatedIds: Array.isArray(issue?.related_ids) ? issue.related_ids.map((item: unknown) => String(item)) : [],
    })),
    roomCount: Number(payload?.room_count ?? payload?.roomCount ?? 0),
    unnamedRoomCount: Number(payload?.unnamed_room_count ?? payload?.unnamedRoomCount ?? 0),
    openingCount: Number(payload?.opening_count ?? payload?.openingCount ?? 0),
    shortWallCount: Number(payload?.short_wall_count ?? payload?.shortWallCount ?? 0),
    duplicateWallCount: Number(payload?.duplicate_wall_count ?? payload?.duplicateWallCount ?? 0),
    orphanedOpeningCount: Number(payload?.orphaned_opening_count ?? payload?.orphanedOpeningCount ?? 0),
    overlappingOpeningCount: Number(payload?.overlapping_opening_count ?? payload?.overlappingOpeningCount ?? 0),
  }
}

function buildViewerConsistencyHighlights(
  summary: ReturnType<typeof normalizeVestaConsistencySummary>
) {
  const highlights: Array<{
    element_id: string
    status: string
    badge: string
    message: string
    severity: string
  }> = []
  const seen = new Set<string>()
  summary.issues.forEach((issue) => {
    issue.relatedIds.forEach((relatedId) => {
      const elementId = String(relatedId || '').trim()
      if (!elementId) {
        return
      }
      const key = `${elementId}:${issue.code}`
      if (seen.has(key)) {
        return
      }
      seen.add(key)
      highlights.push({
        element_id: elementId,
        status: 'warning',
        badge: issue.code,
        message: issue.message,
        severity: issue.severity === 'error' ? 'high' : issue.severity,
      })
    })
  })
  return highlights
}

export const VestaModule: React.FC = () => {
  const currentProject = useAppStore((state) => state.currentProject)
  const setProject = useAppStore((state) => state.setProject)
  const setViewMode = useAppStore((state) => state.setViewMode)
  const setEditMode = useAppStore((state) => state.setEditMode)
  const setCatalogAuthoringSelection = useAppStore((state) => state.setCatalogAuthoringSelection)
  const pushLog = useRuntimeFeedbackStore((state) => state.pushLog)
  const pushToast = useRuntimeFeedbackStore((state) => state.pushToast)
  const [siteGeo, setSiteGeo] = React.useState<SiteGeoContext | null>(() => loadSiteGeoContext())
  const [projectId, setProjectId] = React.useState(currentProject?.id || '')
  const [catalogItems, setCatalogItems] = React.useState<LibraryCatalogItem[]>([])
  const [selectedCategory, setSelectedCategory] = React.useState('')
  const [selectedAssetId, setSelectedAssetId] = React.useState('')
  const [selectedProfile, setSelectedProfile] = React.useState('proxy')
  const [placements, setPlacements] = React.useState<any[]>([])
  const [viewerMode, setViewerMode] = React.useState<'authoring' | 'federation'>('authoring')
  const [disciplineFilter, setDisciplineFilter] = React.useState('all')
  const [federation, setFederation] = React.useState<FederationSurface | null>(null)
  const [revisionHistory, setRevisionHistory] = React.useState<RevisionSummary[]>([])
  const [levels, setLevels] = React.useState<any[]>(DEFAULT_BIM_LEVELS)
  const [rooms, setRooms] = React.useState<any[]>([])
  const [grids, setGrids] = React.useState<any[]>([])
  const [guides, setGuides] = React.useState<any[]>([])
  const [placementDraft, setPlacementDraft] = React.useState({
    x: '0',
    y: '0',
    z: '0',
    rotation_deg: '0',
    scale: '1',
  })
  const [massingDraft, setMassingDraft] = React.useState({
    origin_x: '0',
    origin_y: '0',
    width_m: '18',
    depth_m: '12',
    floors: '2',
    use_type: 'residential',
    structural_grid: true,
    electrical: false,
    hydraulic: false,
  })
  const [documentationResult, setDocumentationResult] = React.useState<any | null>(null)
  const [budgetResult, setBudgetResult] = React.useState<any | null>(null)
  const [pendingSeed, setPendingSeed] = React.useState<VestaSceneSeed | null>(() => loadPendingVestaSeed())
  const [directModelingContext, setDirectModelingContext] = React.useState<any | null>(null)
  const [snapPreview, setSnapPreview] = React.useState<any | null>(null)
  const [consistencySummaryState, setConsistencySummaryState] = React.useState<any | null>(null)
  const [viewerConsistencyHighlights, setViewerConsistencyHighlights] = React.useState<any[]>([])
  const [directModelingConstraints, setDirectModelingConstraints] = React.useState({
    lockAxisX: false,
    lockAxisY: false,
    orthogonalLock: true,
    keepThickness: true,
  })
  const [persistedConstraints, setPersistedConstraints] = React.useState<
    Array<{ id: string; type: string; referenceId: string; targetId: string; satisfied: boolean }>
  >([])
  const [referenceWallId, setReferenceWallId] = React.useState('')
  const [busyAction, setBusyAction] = React.useState('')
  const [statusMessage, setStatusMessage] = React.useState(
    'Modo autoral ativo. Publique o Vesta para gerar revisao e carregar a federacao do projeto.'
  )
  const [errorMessage, setErrorMessage] = React.useState('')
  const [, startTransition] = React.useTransition()
  const workspaceReloadRef = React.useRef<(() => Promise<void>) | null>(null)
  const autoImportedSeedRef = React.useRef<string | null>(null)
  const sceneBootstrapRef = React.useRef<string | null>(null)
  const projectRestoreRef = React.useRef<string | null>(null)
  const lastLoggedProjectRef = React.useRef<string | null>(null)
  const lastProjectResetRef = React.useRef<string | null>(null)

  const logVestaEvent = React.useCallback(
    (message: string, level: 'info' | 'success' | 'warning' | 'error' = 'info') => {
      pushLog({
        source: 'vesta-ui',
        level,
        message,
      })
      const isTechnicalSurfaceNoise = isProductSurfaceTechnicalErrorMessage(message)
      if ((level === 'error' || level === 'warning') && !isTechnicalSurfaceNoise) {
        pushToast({
          source: 'vesta-ui',
          level,
          message,
        })
      }
      if (level === 'error') {
        console.error(`[VESTA UI] ${message}`)
        return
      }
      if (level === 'warning') {
        console.warn(`[VESTA UI] ${message}`)
        return
      }
      console.info(`[VESTA UI] ${message}`)
    },
    [pushLog, pushToast]
  )

  const reportSceneError = React.useCallback(
    (detail: string, friendlyMessage = 'Erro ao carregar cena.') => {
      setErrorMessage(friendlyMessage)
      logVestaEvent(`scene load failed: ${detail}`, 'error')
    },
    [logVestaEvent]
  )

  useSyncedProjectField(currentProject?.id, setProjectId)

  React.useEffect(() => {
    if (!projectId || lastLoggedProjectRef.current === projectId) {
      return
    }
    lastLoggedProjectRef.current = projectId
    logVestaEvent(`project loaded: ${projectId}`, 'info')
  }, [logVestaEvent, projectId])

  React.useEffect(() => {
    setEditMode('select')
  }, [setEditMode])

  React.useEffect(() => {
    setPendingSeed(loadPendingVestaSeed())
  }, [])

  React.useEffect(() => {
    if (lastProjectResetRef.current === projectId) {
      return
    }
    lastProjectResetRef.current = projectId
    sceneBootstrapRef.current = null
    projectRestoreRef.current = null
    setPlacements([])
    setFederation(null)
    setRevisionHistory([])
    setLevels(DEFAULT_BIM_LEVELS)
    setRooms([])
    setGrids([])
    setGuides([])
    setDocumentationResult(null)
    setBudgetResult(null)
    setDirectModelingContext(null)
    setSnapPreview(null)
    setConsistencySummaryState(null)
    setViewerConsistencyHighlights([])
    setPersistedConstraints([])
    setReferenceWallId('')
    setErrorMessage('')
    setStatusMessage(
      projectId
        ? 'Projeto alterado. Recarregando uma cena limpa do Vesta.'
        : 'Crie ou selecione um projeto para abrir a cena do Vesta.'
    )
  }, [projectId])

  const loadCatalog = React.useCallback(async () => {
    const response = await vestaAPI.getLibraryCatalog()
    if (response.error) {
      setErrorMessage(response.error)
      return
    }
    const items = response.data?.items ?? []
    setCatalogItems(items)
    const preferredCategory =
      items.find((item) => isWallLibraryItem(item))?.category ??
      items.find((item) => item.authoring_ready)?.category ??
      items[0]?.category
    if (preferredCategory && (!selectedCategory || !items.some((item) => String(item.category) === selectedCategory))) {
      setSelectedCategory(String(preferredCategory))
    }
  }, [selectedCategory])

  const loadPlacements = React.useCallback(async () => {
    const response = await vestaAPI.listLibraryPlacements(projectId || undefined)
    if (response.error) {
      setErrorMessage(response.error)
      return
    }
    startTransition(() => setPlacements(response.data?.items ?? []))
  }, [projectId])

  const loadGeneratedAuthoringData = React.useCallback(async () => {
    const [levelsResponse, roomsResponse, gridsResponse, guidesResponse] = await Promise.all([
      apiClient.get<{ items?: any[] } | any[]>(withProjectQuery('/vesta/levels', projectId)),
      apiClient.get<{ items?: any[] } | any[]>(withProjectQuery('/vesta/rooms', projectId)),
      apiClient.get<{ items?: any[] } | any[]>(withProjectQuery('/vesta/grids', projectId)),
      apiClient.get<{ items?: any[] } | any[]>(withProjectQuery('/vesta/guides', projectId)),
    ])

    const firstError = [
      levelsResponse.error,
      roomsResponse.error,
      gridsResponse.error,
      guidesResponse.error,
    ].find(Boolean)
    if (firstError) {
      reportSceneError(String(firstError))
    }

    if (levelsResponse.error) {
      setLevels(DEFAULT_BIM_LEVELS)
      useProjectStore.getState().replaceBucket('levels', DEFAULT_BIM_LEVELS)
    } else {
      const data = Array.isArray(levelsResponse.data) ? levelsResponse.data : levelsResponse.data?.items ?? levelsResponse.data ?? []
      const nextLevels = Array.isArray(data) && data.length ? data : DEFAULT_BIM_LEVELS
      setLevels(nextLevels)
      useProjectStore.getState().replaceBucket('levels', nextLevels)
    }

    if (roomsResponse.error) {
      setRooms([])
    } else {
      const data = Array.isArray(roomsResponse.data) ? roomsResponse.data : roomsResponse.data?.items ?? roomsResponse.data ?? []
      setRooms(Array.isArray(data) ? data : [])
    }

    if (gridsResponse.error) {
      setGrids([])
    } else {
      const data = Array.isArray(gridsResponse.data) ? gridsResponse.data : gridsResponse.data?.items ?? gridsResponse.data ?? []
      setGrids(Array.isArray(data) ? data : [])
    }

    if (guidesResponse.error) {
      setGuides([])
    } else {
      const data = Array.isArray(guidesResponse.data) ? guidesResponse.data : guidesResponse.data?.items ?? guidesResponse.data ?? []
      setGuides(Array.isArray(data) ? data : [])
    }
  }, [projectId, reportSceneError])

  const createDefaultScene = React.useCallback(async (
    options?: { resetExisting?: boolean; quiet?: boolean }
  ) => {
    if (!projectId) {
      setStatusMessage('Crie ou selecione um projeto para abrir a cena do Vesta.')
      return false
    }

    setBusyAction('scene-default')
    setErrorMessage('')
    const response = await apiClient.post<any>('/vesta/scene/default', {
      project_id: projectId,
      create_default_grids: true,
      reset_existing: Boolean(options?.resetExisting),
    })
    setBusyAction('')

    if (response.error) {
      reportSceneError(response.error)
      return false
    }

    await loadGeneratedAuthoringData()
    logVestaEvent(`scene loaded: ${projectId}`, 'success')
    if (!options?.quiet) {
      setStatusMessage(
        options?.resetExisting
          ? 'Cena limpa e reiniciada no Vesta com grid e origem visiveis.'
          : 'Cena default carregada no Vesta com grid e origem visiveis.'
      )
    }
    return true
  }, [loadGeneratedAuthoringData, logVestaEvent, projectId, reportSceneError])

  const ensureDefaultScene = React.useCallback(async () => {
    if (!projectId) {
      return
    }
    if (pendingSeed) {
      return
    }
    if ((currentProject?.id === projectId && currentProject?.revisionId) || revisionHistory.length) {
      return
    }
    if (levels.length || grids.length) {
      return
    }
    if (sceneBootstrapRef.current === projectId) {
      return
    }
    sceneBootstrapRef.current = projectId
    const ok = await createDefaultScene({ quiet: true })
    if (!ok) {
      sceneBootstrapRef.current = null
      return
    }
    setStatusMessage('Cena inicial do Vesta criada automaticamente com nivel, grids e canvas editavel.')
  }, [createDefaultScene, currentProject?.id, currentProject?.revisionId, grids.length, levels.length, pendingSeed, projectId, revisionHistory.length])

  const restorePublishedScene = React.useCallback(async () => {
    const hasPublishedRevision = Boolean(
      (currentProject?.id === projectId ? currentProject?.revisionId : '') || revisionHistory.at(-1)?.revision_id
    )
    if (!projectId || !hasPublishedRevision) {
      return
    }
    if (pendingSeed) {
      return
    }
    if (levels.length || grids.length) {
      return
    }
    if (projectRestoreRef.current === projectId) {
      return
    }

    projectRestoreRef.current = projectId
    setBusyAction('load')
    setErrorMessage('')
    const response = await vestaAPI.loadProject(projectId)
    setBusyAction('')
    if (response.error) {
      projectRestoreRef.current = null
      reportSceneError(response.error, 'Falha ao restaurar o modelo publicado do Vesta.')
      return
    }

    await loadGeneratedAuthoringData()
    if (workspaceReloadRef.current) {
      await workspaceReloadRef.current()
    }
    logVestaEvent(`published scene restored: ${projectId}`, 'success')
    setStatusMessage('Modelo publicado do Vesta restaurado a partir da revisao ativa.')
  }, [
    currentProject?.id,
    currentProject?.revisionId,
    grids.length,
    levels.length,
    loadGeneratedAuthoringData,
    logVestaEvent,
    pendingSeed,
    projectId,
    reportSceneError,
    revisionHistory,
  ])

  const loadPersistedConstraints = React.useCallback(async () => {
    const response = await apiClient.get<any>('/vesta/constraints')
    if (response.error) {
      setErrorMessage(response.error)
      return []
    }
    const normalized = normalizeConstraintSnapshot(response.data)
    setPersistedConstraints(normalized)
    return normalized
  }, [])

  const refreshProjectSurface = React.useCallback(async () => {
    if (!projectId) {
      setFederation(null)
      setRevisionHistory([])
      return
    }

    const revisionsResponse = await projectsAPI.listRevisions(projectId)
    if (revisionsResponse.error && !String(revisionsResponse.error).includes('404')) {
      setErrorMessage(revisionsResponse.error)
      return
    } else {
      const revisions = revisionsResponse.data ?? []
      setRevisionHistory(revisions)
      const latestRevisionId = revisions.at(-1)?.revision_id || ''
      if (
        latestRevisionId &&
        currentProject?.id === projectId &&
        currentProject.revisionId !== latestRevisionId
      ) {
        setProject({
          ...currentProject,
          revisionId: latestRevisionId,
        })
      }
      if (!revisions.length) {
        setFederation(null)
        return
      }
    }

    const federationResponse = await projectsAPI.getFederation(projectId)
    if (federationResponse.error && !String(federationResponse.error).includes('404')) {
      setErrorMessage(federationResponse.error)
    } else {
      setFederation(federationResponse.data ?? null)
      const revisionId = federationResponse.data?.revision_id || ''
      if (
        revisionId &&
        currentProject?.id === projectId &&
        currentProject.revisionId !== revisionId
      ) {
        setProject({
          ...currentProject,
          revisionId,
        })
      }
    }
  }, [currentProject, projectId, setProject])

  React.useEffect(() => {
    void loadCatalog()
  }, [loadCatalog])

  React.useEffect(() => {
    void loadPlacements()
  }, [loadPlacements])

  React.useEffect(() => {
    void loadGeneratedAuthoringData()
  }, [loadGeneratedAuthoringData])

  React.useEffect(() => {
    void ensureDefaultScene()
  }, [ensureDefaultScene])

  React.useEffect(() => {
    void restorePublishedScene()
  }, [restorePublishedScene])

  React.useEffect(() => {
    void loadPersistedConstraints()
  }, [loadPersistedConstraints])

  React.useEffect(() => {
    void refreshProjectSurface()
  }, [refreshProjectSurface])

  const categories = React.useMemo(
    () => Array.from(new Set(catalogItems.map((item) => String(item.category || '')))).filter(Boolean),
    [catalogItems]
  )

  React.useEffect(() => {
    const preferredCategory = categories.find((category) => ['wall', 'walls', 'parede', 'paredes'].includes(String(category).toLowerCase())) ?? categories[0]
    if (preferredCategory && (!selectedCategory || !categories.includes(selectedCategory))) {
      setSelectedCategory(preferredCategory)
    }
  }, [categories, selectedCategory])

  const filteredCatalogItems = React.useMemo(
    () => catalogItems.filter((item) => !selectedCategory || String(item.category) === selectedCategory),
    [catalogItems, selectedCategory]
  )

  React.useEffect(() => {
    if (!filteredCatalogItems.length) {
      setSelectedAssetId('')
      return
    }
    if (!selectedAssetId) {
      return
    }
    if (!filteredCatalogItems.some((item) => String(item.asset_id) === selectedAssetId)) {
      setSelectedAssetId(String(filteredCatalogItems[0].asset_id))
    }
  }, [filteredCatalogItems, selectedAssetId])

  const selectedAsset = React.useMemo(
    () => filteredCatalogItems.find((item) => String(item.asset_id) === selectedAssetId) ?? null,
    [filteredCatalogItems, selectedAssetId]
  )
  const selectedAssetProfiles = React.useMemo(
    () => Object.keys(selectedAsset?.profile_urls ?? {}).filter(Boolean),
    [selectedAsset]
  )
  const selectedAssetSource = React.useMemo(() => {
    const generationMode = String(selectedAsset?.generation_metadata?.generation_mode ?? '').trim()
    if (generationMode) {
      return generationMode
    }
    return String(selectedAsset?.generated_with || 'library_manifest')
  }, [selectedAsset])

  React.useEffect(() => {
    if (!selectedAsset || !selectedAsset.authoring_ready) {
      return
    }
    const dimensions = recordValue(selectedAsset.dimensions)
    const defaultParameters = recordValue(selectedAsset.default_parameters)
    const materialProfile = recordValue(selectedAsset.material_profile)
    const wallSelection = isWallLibraryItem(selectedAsset)
    setCatalogAuthoringSelection({
      moduleId: 'vesta',
      itemId: String(selectedAsset.asset_id || ''),
      itemLabel: String(selectedAsset.display_name || selectedAsset.asset_id || 'Vesta family'),
      familyLabel: String(selectedAsset.family_id || selectedAsset.asset_id || selectedAsset.display_name || 'vesta-family'),
      typeLabel: String(
        selectedAsset.family_type ||
          selectedAsset.technical_name ||
          selectedAsset.display_name ||
          selectedAsset.asset_id ||
          'type'
      ),
      categoryLabel: String(selectedAsset.category || ''),
      sourceLabel: String(selectedAsset.source_type || selectedAsset.generated_with || 'vesta_library'),
      ifcClass: firstTextValue(selectedAsset.ifc_class),
      sinapiCode: firstTextValue(selectedAsset.sinapi_code),
      lodLabel: typeof selectedAsset.lod === 'number' ? String(selectedAsset.lod) : null,
      materialLabel: firstTextValue(
        materialProfile?.label,
        materialProfile?.material_label,
        materialProfile?.material_id,
        defaultParameters?.material,
        defaultParameters?.material_preset
      ),
      heightM: firstNumberValue(dimensions?.height, defaultParameters?.height_m, defaultParameters?.wall_height_m),
      thicknessM: firstNumberValue(dimensions?.thickness, defaultParameters?.thickness_m, defaultParameters?.wall_thickness_m),
      catalogSnapshot: {
        family_id: selectedAsset.family_id || null,
        family_type: selectedAsset.family_type || null,
        family_kind: selectedAsset.family_kind || null,
        category: selectedAsset.category || null,
        ifc_class: selectedAsset.ifc_class || null,
        sinapi_code: selectedAsset.sinapi_code || null,
        lod: selectedAsset.lod ?? null,
        source_type: selectedAsset.source_type || null,
        generated_with: selectedAsset.generated_with || null,
        default_parameters: selectedAsset.default_parameters || null,
        dimensions: selectedAsset.dimensions || null,
        material_profile: selectedAsset.material_profile || null,
      },
      placementHint: wallSelection
        ? 'Familia de parede pronta. Clique no canvas para desenhar.'
        : 'Familia parametricamente pronta. Selecione a ferramenta e continue no canvas.',
      readyToDraw: true,
    })
  }, [selectedAsset, setCatalogAuthoringSelection])

  const armInitialWallSelection = React.useCallback(() => {
    const preferredWall =
      filteredCatalogItems.find((item) => isWallLibraryItem(item) && item.authoring_ready) ??
      catalogItems.find((item) => isWallLibraryItem(item) && item.authoring_ready) ??
      filteredCatalogItems.find((item) => item.authoring_ready) ??
      catalogItems.find((item) => item.authoring_ready) ??
      null

    if (!preferredWall) {
      return false
    }

    const preferredCategory = String(preferredWall.category || '')
    if (preferredCategory && preferredCategory !== selectedCategory) {
      setSelectedCategory(preferredCategory)
    }
    setSelectedAssetId(String(preferredWall.asset_id))
    logVestaEvent(`catalog wall armed: ${String(preferredWall.asset_id)}`, 'info')
    return true
  }, [catalogItems, filteredCatalogItems, logVestaEvent, selectedCategory])

  const buildScene = React.useCallback(
    (itemsByResource: Record<string, any[]>) => {
      if (viewerMode === 'federation' && federation) {
        return buildFederationViewerScene(federation, disciplineFilter)
      }
      return buildVestaSprintScene(itemsByResource, placements, {
        siteGeo,
        levels,
        rooms,
        grids,
        guides,
        consistencyHighlights: viewerConsistencyHighlights,
      })
    },
    [disciplineFilter, federation, grids, guides, levels, placements, rooms, siteGeo, viewerConsistencyHighlights, viewerMode]
  )

  const handlePlacementDraftChange = (field: keyof typeof placementDraft, value: string) => {
    setPlacementDraft((current) => ({ ...current, [field]: value }))
  }

  const handleAddPlacement = async () => {
    if (!selectedAsset) {
      setErrorMessage('Selecione um asset da biblioteca antes de inserir.')
      return
    }

    setBusyAction('library')
    setErrorMessage('')
    const response = await vestaAPI.upsertLibraryPlacement({
      id: `LIB_${Date.now().toString(36).toUpperCase()}`,
      asset_id: String(selectedAsset.asset_id),
      discipline: String(selectedAsset.discipline),
      category: String(selectedAsset.category),
      profile: selectedProfile,
      project_id: projectId || undefined,
      display_name: String(selectedAsset.display_name || selectedAsset.asset_id),
      x: Number(placementDraft.x || 0),
      y: Number(placementDraft.y || 0),
      z: Number(placementDraft.z || 0),
      rotation_deg: Number(placementDraft.rotation_deg || 0),
      scale: Number(placementDraft.scale || 1),
    } as any)
    setBusyAction('')

    if (response.error) {
      setErrorMessage(response.error)
      return
    }

    await loadPlacements()
    setStatusMessage(`Asset ${selectedAsset.display_name} inserido no viewer.`)
  }

  const handleDeletePlacement = async (placementId: string) => {
    setBusyAction('library')
    const response = await vestaAPI.deleteLibraryPlacement(placementId)
    setBusyAction('')
    if (response.error) {
      setErrorMessage(response.error)
      return
    }
    await loadPlacements()
    setStatusMessage('Instancia removida da biblioteca BIM.')
  }

  const runProjectAction = async (
    action: 'publish' | 'load' | 'federation',
    task: () => Promise<any>,
    successMessage: string
  ) => {
    if (!projectId) {
      setErrorMessage('Informe um project_id para usar revisoes e federacao.')
      return
    }

    setBusyAction(action)
    setErrorMessage('')
    const response = await task()
    setBusyAction('')
    if (response.error) {
      setErrorMessage(response.error)
      return
    }

    const revisionId = String(response.data?.revision_id || '')
    if (revisionId && currentProject?.id === projectId) {
      setProject({
        ...currentProject,
        revisionId,
      })
    }
    await refreshProjectSurface()
    if (action === 'load') {
      await loadGeneratedAuthoringData()
      if (workspaceReloadRef.current) {
        await workspaceReloadRef.current()
      }
      setViewerMode('authoring')
    } else {
      setViewerMode('federation')
    }
    setStatusMessage(successMessage)
  }

  const handleRefreshGeoContext = () => {
    setSiteGeo(loadSiteGeoContext())
    setStatusMessage('Contexto GEO recarregado do workspace compartilhado de Topos.')
  }

  const handleMassingDraftChange = (
    field: keyof typeof massingDraft,
    value: string | boolean
  ) => {
    setMassingDraft((current) => ({ ...current, [field]: value }))
  }

  const handleGenerateBuilding = async (reloadWorkspace: () => Promise<void>) => {
    setBusyAction('massing')
    setErrorMessage('')
    const originX = Number(massingDraft.origin_x || 0)
    const originY = Number(massingDraft.origin_y || 0)
    const width = Math.max(6, Number(massingDraft.width_m || 18))
    const depth = Math.max(6, Number(massingDraft.depth_m || 12))
    const payload = {
      project_id: projectId || 'demo-project',
      geometry_ref: {
        geometry: {
          type: 'Polygon',
          coordinates: [[[originX, originY], [originX + width, originY], [originX + width, originY + depth], [originX, originY + depth], [originX, originY]]],
        },
      },
      floors: Math.max(1, Number(massingDraft.floors || 2)),
      use_type: massingDraft.use_type || 'residential',
      system_hints: {
        structural_grid: Boolean(massingDraft.structural_grid),
        electrical: Boolean(massingDraft.electrical),
        hydraulic: Boolean(massingDraft.hydraulic),
        saturno: true,
      },
    }

    const response = await vestaAPI.generateBuilding(payload)
    if (response.error || !response.data?.massing) {
      setBusyAction('')
      setErrorMessage(response.error || 'Falha ao gerar edificio a partir da massa.')
      return
    }

    const massing = response.data.massing
    const requests: Array<Promise<any>> = [
      ...(massing.levels ?? []).map((level: any) => apiClient.post('/vesta/levels', level)),
      ...(massing.grids ?? []).map((grid: any) => apiClient.post('/vesta/grids', grid)),
      ...(massing.walls ?? []).map((wall: any) => apiClient.post('/vesta/walls', wall)),
      ...(massing.slabs ?? []).map((slab: any) => apiClient.post('/vesta/slabs', slab)),
      ...(massing.zones ?? []).map((room: any) =>
        apiClient.post('/vesta/rooms', {
          id: room.id,
          level_id: room.level_id,
          name: room.name,
          polygon: room.polygon,
          height_m: room.height_m,
        })
      ),
      massing.circulation_core
        ? apiClient.post('/vesta/stairs', {
            id: massing.circulation_core.id,
            base_level_id: massing.circulation_core.base_level_id,
            top_level_id: massing.circulation_core.top_level_id,
            width_m: massing.circulation_core.width_m,
            riser_m: massing.circulation_core.riser_m,
            tread_m: massing.circulation_core.tread_m,
            steps: massing.circulation_core.steps,
            location_xy: massing.circulation_core.location_xy,
            rotation_deg: massing.circulation_core.rotation_deg,
            material: 'Concrete',
          })
        : Promise.resolve({}),
    ]

    const results = await Promise.all(requests)
    const failed = results.find((result) => result?.error)
    if (failed?.error) {
      setBusyAction('')
      setErrorMessage(String(failed.error))
      return
    }

    const budgetResponse = await saturnoAPI.budgetFromVesta({
      project_id: projectId || undefined,
      scene: {
        walls: massing.walls ?? [],
        slabs: massing.slabs ?? [],
        doors: [],
        windows: [],
      },
    })
    setBudgetResult(budgetResponse.data ?? null)

    await reloadWorkspace()
    await loadGeneratedAuthoringData()
    setBusyAction('')
    setStatusMessage(`Massa convertida em edificio inicial navegavel e persistido no Vesta. Tempo: ${formatTiming(response.data?.timing?.duration_ms)}.`)
  }

  const handleGenerateDocumentation = async () => {
    setBusyAction('documentation')
    setErrorMessage('')
    const revisionId = federation?.revision_id ?? revisionHistory.at(-1)?.revision_id ?? 'draft'
    const response = await vestaAPI.generateDocumentation({
      project_id: projectId || 'demo-project',
      revision_id: revisionId,
      requested_outputs: ['floor_plan', 'section', 'elevation', 'sheet', 'pdf', 'json'],
      project_snapshot: {
        levels,
        rooms,
        grids,
      },
    })
    setBusyAction('')
    if (response.error) {
      setErrorMessage(response.error)
      return
    }
    setDocumentationResult(response.data?.documentation ?? null)
    setStatusMessage(`Documentacao tecnica MVP gerada em JSON estruturado e PDF tecnico. Tempo: ${formatTiming(response.data?.timing?.duration_ms)}.`)
  }

  const handleImportPendingSeed = React.useCallback(async (reloadWorkspace: () => Promise<void>) => {
    const seed = loadPendingVestaSeed()
    setPendingSeed(seed)
    if (!seed) {
      setStatusMessage('Nenhuma seed pendente do Product Hub ou da Small BIM Demo.')
      return
    }

    setBusyAction('seed-import')
    setErrorMessage('')

    const responses = await Promise.all([
      ...(seed.levels ?? []).map((level) => apiClient.post('/vesta/levels', level)),
      ...(seed.grids ?? []).map((grid) => apiClient.post('/vesta/grids', grid)),
      ...(seed.walls ?? []).map((wall) =>
        apiClient.post('/vesta/walls', {
          ...wall,
          sinapi_code: wall.sinapi_code || '',
        })
      ),
      ...(seed.slabs ?? []).map((slab) =>
        apiClient.post('/vesta/slabs', {
          ...slab,
          sinapi_code: slab.sinapi_code || '',
        })
      ),
      ...(seed.roofs ?? []).map((roof) => apiClient.post('/vesta/roofs', roof)),
      ...(seed.ramps ?? []).map((ramp) => apiClient.post('/vesta/ramps', ramp)),
      ...(seed.doors ?? []).map((door) =>
        apiClient.post('/vesta/doors', {
          ...door,
          thickness_m: door.thickness_m ?? 0.04,
          frame_m: door.frame_m ?? 0.06,
          material: door.material || 'Wood',
          sinapi_code: door.sinapi_code || '',
        })
      ),
      ...(seed.windows ?? []).map((windowItem) =>
        apiClient.post('/vesta/windows', {
          ...windowItem,
          thickness_m: windowItem.thickness_m ?? 0.04,
          frame_m: windowItem.frame_m ?? 0.06,
          material: windowItem.material || 'Aluminum',
          sinapi_code: windowItem.sinapi_code || '',
        })
      ),
      ...(seed.rooms ?? []).map((room) => apiClient.post('/vesta/rooms', room)),
    ])

    setBusyAction('')
    const firstError = responses.find((response) => response.error)?.error
    if (firstError) {
      reportSceneError(String(firstError))
      return
    }

    if (!projectId && seed.project?.id) {
      setProjectId(seed.project.id)
    }
    if (seed.project?.use_type) {
      setMassingDraft((current) => ({ ...current, use_type: String(seed.project.use_type) }))
    }

    clearPendingVestaSeed()
    setPendingSeed(null)
    setDocumentationResult(null)
    setBudgetResult(null)
    setViewerMode('authoring')
    await reloadWorkspace()
    await loadGeneratedAuthoringData()
    logVestaEvent(`project loaded: ${seed.project?.id || 'seed_local'}`, 'success')
    logVestaEvent(`scene loaded: ${seed.project?.id || projectId || 'seed_local'}`, 'success')
    setStatusMessage(
      `${seed.label} importado como seed real do Vesta com ${seed.walls.length} paredes, ${seed.slabs?.length ?? 0} lajes e ${seed.rooms?.length ?? 0} ambientes.`
    )
  }, [loadGeneratedAuthoringData, logVestaEvent, projectId, reportSceneError])

  const handleClearMassing = async (reloadWorkspace: () => Promise<void>) => {
    setBusyAction('massing-clear')
    setErrorMessage('')
    const response = await vestaAPI.clearMassing({ project_id: projectId || 'demo-project' })
    setBusyAction('')
    if (response.error) {
      setErrorMessage(response.error)
      return
    }
    await reloadWorkspace()
    await loadGeneratedAuthoringData()
    setDocumentationResult(null)
    setBudgetResult(null)
    setViewerMode('authoring')
    setStatusMessage(response.data?.cleared ? 'Massa gerada removida do projeto atual sem resetar o restante do workspace.' : String(response.data?.reason || 'Nenhuma massa gerada encontrada para limpar.'))
  }

  React.useEffect(() => {
    if (!pendingSeed?.seed_id || !workspaceReloadRef.current) {
      return
    }
    if (autoImportedSeedRef.current === pendingSeed.seed_id) {
      return
    }
    autoImportedSeedRef.current = pendingSeed.seed_id
    void handleImportPendingSeed(workspaceReloadRef.current)
  }, [handleImportPendingSeed, pendingSeed])

  const handleResetMassing = async (reloadWorkspace: () => Promise<void>) => {
    setBusyAction('massing-reset')
    setErrorMessage('')
    const response = await vestaAPI.resetMassing({ project_id: projectId || 'demo-project' })
    setBusyAction('')
    if (response.error) {
      setErrorMessage(response.error)
      return
    }
    await reloadWorkspace()
    await loadGeneratedAuthoringData()
    setDocumentationResult(null)
    setBudgetResult(null)
    setLevels(DEFAULT_BIM_LEVELS)
    setRooms([])
    setGrids([])
    setViewerMode('authoring')
    setStatusMessage(`Estado de massing resetado para nova tentativa. Tempo: ${formatTiming(response.data?.timing?.duration_ms)}.`)
  }

  const toggleDirectConstraint = (
    key: keyof typeof directModelingConstraints
  ) => {
    setDirectModelingConstraints((current) => {
      const next = { ...current, [key]: !current[key] }
      setStatusMessage(`Constraint ${key} ${next[key] ? 'ativada' : 'desativada'} no editor do Vesta.`)
      return next
    })
  }

  const validateWorkspaceConsistency = React.useCallback(async (selectedWallId?: string | null) => {
    const validationResponse = await vestaAPI.validate({
      project_id: projectId || 'default',
      selected_wall_id: selectedWallId ?? null,
      auto_fix_basic_issues: true,
    })
    if (!validationResponse.error && validationResponse.data?.consistency) {
      const normalized = normalizeVestaConsistencySummary(validationResponse.data.consistency)
      setConsistencySummaryState(normalized)
      const highlights = Array.isArray(validationResponse.data?.highlighted_elements)
        ? validationResponse.data.highlighted_elements
        : buildViewerConsistencyHighlights(normalized)
      setViewerConsistencyHighlights(highlights)
      if ((validationResponse.data?.auto_fix_applied ?? []).length > 0) {
        await loadGeneratedAuthoringData()
      }
      return normalized
    }

    const selected = selectedWallId ? encodeURIComponent(selectedWallId) : ''
    const summaryResponse = await apiClient.get<any>(
      withProjectQuery(`/vesta/scene/summary${selected ? `?selected_wall_id=${selected}` : ''}`, projectId)
    )
    if (!summaryResponse.error && summaryResponse.data?.consistency) {
      const normalized = normalizeVestaConsistencySummary(summaryResponse.data.consistency)
      setConsistencySummaryState(normalized)
      setViewerConsistencyHighlights(buildViewerConsistencyHighlights(normalized))
      return normalized
    }

    const [wallsResponse, doorsResponse, windowsResponse, roomsResponse] = await Promise.all([
      apiClient.get<{ items?: any[] } | any[]>(withProjectQuery('/vesta/walls', projectId)),
      apiClient.get<{ items?: any[] } | any[]>(withProjectQuery('/vesta/doors', projectId)),
      apiClient.get<{ items?: any[] } | any[]>(withProjectQuery('/vesta/windows', projectId)),
      apiClient.get<{ items?: any[] } | any[]>(withProjectQuery('/vesta/rooms', projectId)),
    ])
    const walls = Array.isArray(wallsResponse.data) ? wallsResponse.data : wallsResponse.data?.items ?? []
    const doors = Array.isArray(doorsResponse.data) ? doorsResponse.data : doorsResponse.data?.items ?? []
    const windows = Array.isArray(windowsResponse.data) ? windowsResponse.data : windowsResponse.data?.items ?? []
    const roomItems = Array.isArray(roomsResponse.data) ? roomsResponse.data : roomsResponse.data?.items ?? []
    const normalized = evaluateVestaConsistency({
      walls,
      doors,
      windows,
      rooms: roomItems,
      selectedWallId,
    })
    setConsistencySummaryState(normalized)
    setViewerConsistencyHighlights(buildViewerConsistencyHighlights(normalized))
    return normalized
  }, [loadGeneratedAuthoringData, projectId])

  React.useEffect(() => {
    void validateWorkspaceConsistency()
  }, [validateWorkspaceConsistency])

  const loadWallSelectionContext = async (selectedElement: any) => {
    const wall = selectedWallFromElement(selectedElement)
    if (!wall) {
      setDirectModelingContext(null)
      return null
    }
    const response = await apiClient.post<any>('/vesta/select/context', {
      project_id: projectId || 'default',
      target_type: 'wall',
      target_id: wall.id,
      point: wallMidpoint2D(wall),
    })
    if (response.error) {
      setErrorMessage(response.error)
      return null
    }
    setDirectModelingContext(response.data?.context ?? null)
    return response.data?.context ?? null
  }

  const previewWallSnap = async (selectedElement: any) => {
    const wall = selectedWallFromElement(selectedElement)
    if (!wall) {
      setStatusMessage('Selecione uma parede para validar snap avancado.')
      return
    }
    setBusyAction('direct-modeling')
    const response = await apiClient.post<any>('/vesta/snap/preview', {
      project_id: projectId || 'default',
      point: wallMidpoint2D(wall),
      snap_to_grid_m: 0.25,
      search_radius_m: 1.5,
      target_types: ['guide', 'line', 'wall', 'grid', 'sketch'],
    })
    setBusyAction('')
    if (response.error) {
      setErrorMessage(response.error)
      return
    }
    setSnapPreview(response.data?.preview ?? null)
    setStatusMessage(`Preview de snap executado para ${wall.id}.`)
  }

  const moveWallWithGrip = async (
    selectedElement: any,
    reloadWorkspace: () => Promise<void>,
    rawDx: number,
    rawDy: number
  ) => {
    const wall = selectedWallFromElement(selectedElement)
    if (!wall) {
      setStatusMessage('Selecione uma parede para mover com grips.')
      return
    }
    let dx = rawDx
    let dy = rawDy
    if (directModelingConstraints.lockAxisX && !directModelingConstraints.lockAxisY) {
      dy = 0
    }
    if (directModelingConstraints.lockAxisY && !directModelingConstraints.lockAxisX) {
      dx = 0
    }

    setBusyAction('direct-modeling')
    const response = await apiClient.post<any>('/vesta/grips/update', {
      target_type: 'wall',
      target_id: wall.id,
      grip_kind: 'move',
      delta: [dx, dy],
    })
    setBusyAction('')
    if (response.error) {
      setErrorMessage(response.error)
      return
    }
    setDirectModelingContext(response.data?.context ?? null)
    await reloadWorkspace()
    await loadPersistedConstraints()
    const consistency = response.data?.consistency
      ? normalizeVestaConsistencySummary(response.data.consistency)
      : await validateWorkspaceConsistency(wall.id)
    setConsistencySummaryState(consistency)
    setViewerConsistencyHighlights(buildViewerConsistencyHighlights(consistency))
    setStatusMessage(
      consistency.status === 'pass'
        ? `Grip move aplicado em ${wall.id} com delta [${dx.toFixed(2)}, ${dy.toFixed(2)}]. Workspace consistente apos a edicao.`
        : `Grip move aplicado em ${wall.id}. Revise consistencia: ${consistency.headline}`
    )
  }

  const moveWallVertex = async (
    selectedElement: any,
    reloadWorkspace: () => Promise<void>,
    vertexIndex: 0 | 1,
    rawDx: number,
    rawDy: number
  ) => {
    const wall = selectedWallFromElement(selectedElement)
    if (!wall) {
      setStatusMessage('Selecione uma parede para editar vertices.')
      return
    }

    const currentPoint: [number, number] =
      vertexIndex === 0 ? [wall.x1, wall.y1] : [wall.x2, wall.y2]
    const fixedPoint: [number, number] =
      vertexIndex === 0 ? [wall.x2, wall.y2] : [wall.x1, wall.y1]

    let nextPoint: [number, number] = [
      Number((currentPoint[0] + rawDx).toFixed(3)),
      Number((currentPoint[1] + rawDy).toFixed(3)),
    ]

    if (directModelingConstraints.lockAxisX && !directModelingConstraints.lockAxisY) {
      nextPoint = [nextPoint[0], currentPoint[1]]
    }
    if (directModelingConstraints.lockAxisY && !directModelingConstraints.lockAxisX) {
      nextPoint = [currentPoint[0], nextPoint[1]]
    }
    if (directModelingConstraints.orthogonalLock) {
      nextPoint =
        Math.abs(rawDx) >= Math.abs(rawDy)
          ? [nextPoint[0], fixedPoint[1]]
          : [fixedPoint[0], nextPoint[1]]
    }

    setBusyAction('direct-modeling')
    const response = await apiClient.post<any>('/vesta/grips/update', {
      target_type: 'wall',
      target_id: wall.id,
      grip_kind: 'vertex',
      vertex_index: vertexIndex,
      position: nextPoint,
    })
    setBusyAction('')
    if (response.error) {
      setErrorMessage(response.error)
      return
    }
    setDirectModelingContext(response.data?.context ?? null)
    await reloadWorkspace()
    await loadPersistedConstraints()
    const consistency = response.data?.consistency
      ? normalizeVestaConsistencySummary(response.data.consistency)
      : await validateWorkspaceConsistency(wall.id)
    setConsistencySummaryState(consistency)
    setViewerConsistencyHighlights(buildViewerConsistencyHighlights(consistency))
    setStatusMessage(
      consistency.status === 'pass'
        ? `Vertice ${vertexIndex === 0 ? 'inicial' : 'final'} atualizado em ${wall.id} sem alertas de geometria.`
        : `Vertice ${vertexIndex === 0 ? 'inicial' : 'final'} atualizado em ${wall.id}. ${consistency.headline}`
    )
  }

  const createGuideFromWall = async (
    selectedElement: any,
    reloadWorkspace: () => Promise<void>
  ) => {
    const wall = selectedWallFromElement(selectedElement)
    if (!wall) {
      setStatusMessage('Selecione uma parede para criar um guide persistente.')
      return
    }
    setBusyAction('direct-modeling')
    const response = await apiClient.post<any>('/vesta/guides/create', {
      replace_existing: false,
      items: [
        {
          id: `GUIDE_${wall.id}_${Date.now().toString(36).toUpperCase()}`,
          kind: 'guide',
          start: [wall.x1, wall.y1],
          end: [wall.x2, wall.y2],
          label: `Guide ${wall.id}`,
          locked: true,
        },
      ],
    })
    setBusyAction('')
    if (response.error) {
      setErrorMessage(response.error)
      return
    }
    await loadGeneratedAuthoringData()
    await reloadWorkspace()
    setStatusMessage(`Guide persistente criado a partir da parede ${wall.id}.`)
  }

  const applyWallRelationConstraint = async (
    selectedElement: any,
    reloadWorkspace: () => Promise<void>,
    type: 'align' | 'parallel' | 'perpendicular'
  ) => {
    const wall = selectedWallFromElement(selectedElement)
    const referenceId = String(referenceWallId || '').trim()
    if (!wall) {
      setStatusMessage('Selecione uma parede antes de aplicar uma constraint relacional.')
      return
    }
    if (!referenceId) {
      setStatusMessage('Informe a parede de referencia para aplicar align, parallel ou perpendicular.')
      return
    }
    if (referenceId === wall.id) {
      setStatusMessage('A parede de referencia precisa ser diferente da parede editada.')
      return
    }

    setBusyAction('direct-modeling')
    setErrorMessage('')
    const response = await apiClient.post<any>('/vesta/constraints/add', {
      type,
      params: {
        wall_id_1: referenceId,
        wall_id_2: wall.id,
      },
    })
    setBusyAction('')
    if (response.error) {
      setErrorMessage(response.error)
      return
    }
    await reloadWorkspace()
    await loadPersistedConstraints()
    await loadWallSelectionContext(selectedElement)
    const consistency = response.data?.consistency
      ? normalizeVestaConsistencySummary(response.data.consistency)
      : await validateWorkspaceConsistency(wall.id)
    setConsistencySummaryState(consistency)
    setViewerConsistencyHighlights(buildViewerConsistencyHighlights(consistency))
    setStatusMessage(
      consistency.status === 'pass'
        ? `Constraint ${type} aplicada entre ${referenceId} e ${wall.id} com solver deterministico ativo.`
        : `Constraint ${type} aplicada, mas o Vesta ainda sinaliza revisao: ${consistency.headline}`
    )
  }

  const activeRevisionId =
    (currentProject?.id === projectId ? currentProject?.revisionId : '') ||
    federation?.revision_id ||
    revisionHistory.at(-1)?.revision_id ||
    ''

  return (
    <DisciplineWorkspace
      title="Vesta"
      subtitle="Fluxo arquitetonico minimo com paredes, portas, janelas, lajes, telhados e escadas parametricas."
      projectId={projectId}
      revisionId={activeRevisionId}
      summaryEndpoint={withProjectQuery('/vesta/scene/summary', projectId)}
      uiMode="minimal"
      resources={resources}
      buildScene={buildScene}
      getMetrics={metrics}
      renderViewerOverlay={({ itemsByResource, reloadWorkspace, selectedViewerElement, sceneData, selectViewerElement, clarityLockInitial }) => {
        workspaceReloadRef.current = reloadWorkspace
        return (
          <VestaPlanCanvas
            projectId={projectId}
            walls={itemsByResource.walls ?? EMPTY_RESOURCE_ITEMS}
            slabs={[...(itemsByResource.floors ?? EMPTY_RESOURCE_ITEMS), ...(itemsByResource.slabs ?? EMPTY_RESOURCE_ITEMS)]}
            ceilings={itemsByResource.ceilings ?? EMPTY_RESOURCE_ITEMS}
            stairs={itemsByResource.stairs ?? EMPTY_RESOURCE_ITEMS}
            roofs={itemsByResource.roofs ?? EMPTY_RESOURCE_ITEMS}
            levels={itemsByResource.levels ?? DEFAULT_BIM_LEVELS}
            sceneElements={sceneData.elements}
            selectedElementId={selectedViewerElement?.id ? String(selectedViewerElement.id) : null}
            activeHostWallId={activeHostWallIdFromElement(selectedViewerElement)}
            clarityLockInitial={clarityLockInitial}
            onArmCatalogWallSelection={armInitialWallSelection}
            onReload={async () => {
              await reloadWorkspace()
              await loadGeneratedAuthoringData()
              await validateWorkspaceConsistency(selectedViewerElement?.id ? String(selectedViewerElement.id) : null)
              logVestaEvent(`scene loaded: ${projectId || 'local'}`, 'info')
            }}
            onSelectElement={selectViewerElement}
            onStatus={(message) => {
              setStatusMessage(message)
              logVestaEvent(message, 'info')
            }}
            onError={(message) => {
              setErrorMessage(message)
              logVestaEvent(message, 'error')
            }}
            onDebugLog={logVestaEvent}
          />
        )
      }}
      renderAuxPanel={({ itemsByResource, selectedViewerElement, reloadWorkspace, summaryPayload }) => {
        workspaceReloadRef.current = reloadWorkspace
        const selectedWall = selectedWallFromElement(selectedViewerElement)
        const relatedConstraints = persistedConstraints.filter((constraint) =>
          selectedWall
            ? constraint.referenceId === selectedWall.id || constraint.targetId === selectedWall.id
            : false
        )
        const consistencySummary =
          consistencySummaryState ??
          (summaryPayload?.consistency
            ? normalizeVestaConsistencySummary(summaryPayload.consistency)
            : evaluateVestaConsistency({
                walls: itemsByResource.walls ?? [],
                doors: itemsByResource.doors ?? [],
                windows: itemsByResource.windows ?? [],
                rooms,
                selectedWallId: selectedWall?.id ?? null,
              }))
        const derivedDocumentation = getProjectDocumentationPackage()
        const professionalDocumentation = documentationResult
          ? {
              ...derivedDocumentation,
              ...documentationResult,
              views: documentationResult.views ?? derivedDocumentation.views,
              sheets: documentationResult.sheets ?? derivedDocumentation.sheets,
              sheetConsistency: documentationResult.sheetConsistency ?? derivedDocumentation.sheetConsistency,
              sheetRenderPreview: documentationResult.sheetRenderPreview ?? derivedDocumentation.sheetRenderPreview,
            }
          : derivedDocumentation
        const documentationUsability = summarizeDocumentationUsability(professionalDocumentation, rooms)
        const centralDocumentationRevision = Number(
          professionalDocumentation.metadata?.source_model_revision ?? useProjectStore.getState().revision ?? 0
        )
        const documentationCue = {
          scaleLabel: documentationUsability.scaleLabel,
          roomNames: documentationUsability.namedRooms.slice(0, 5),
          dimensionLabels: (itemsByResource.walls ?? [])
            .slice(0, 6)
            .map((wall) => `${String(wall.id)} ${wallLengthMeters(wall).toFixed(2)} m`),
        }
        const documentationViewGroups = documentationResult
          ? [
              {
                label: 'Plantas baixas',
                items: (documentationResult.floor_plans ?? []).map((item: any, index: number) =>
                  String(item?.name || item?.label || `Planta baixa ${index + 1}`)
                ),
              },
              {
                label: 'Cortes',
                items: (documentationResult.sections ?? []).map((item: any, index: number) =>
                  String(item?.name || item?.label || `Corte ${index + 1}`)
                ),
              },
              {
                label: 'Elevações',
                items: (documentationResult.elevations ?? []).map((item: any, index: number) =>
                  String(item?.name || item?.label || `Elevação ${index + 1}`)
                ),
              },
            ]
          : []
        const professionalDocumentationViewGroups = [
          {
            label: 'Plantas baixas',
            items: (professionalDocumentation.views ?? [])
              .filter((view: any) => view.type === 'plan')
              .map((view: any) => String(view.name || view.id)),
          },
          {
            label: 'Cortes',
            items: (professionalDocumentation.views ?? [])
              .filter((view: any) => view.type === 'section')
              .map((view: any) => String(view.name || view.id)),
          },
          {
            label: 'Elevacoes',
            items: (professionalDocumentation.views ?? [])
              .filter((view: any) => view.type === 'elevation')
              .map((view: any) => String(view.name || view.id)),
          },
          {
            label: 'Tabelas',
            items: (professionalDocumentation.views ?? [])
              .filter((view: any) => view.type === 'schedule' || view.type === 'quantity')
              .map((view: any) => String(view.name || view.id)),
          },
        ]
        const activeDocumentationScale = String(documentationUsability.scaleLabel || '1:100').trim().toLowerCase()
        const documentationScaleLadder = ['1:100', '1:50', '1:25', documentationUsability.scaleLabel || 'custom']
        const sceneCounts = summaryPayload?.counts ?? {
          walls: itemsByResource.walls?.length ?? 0,
          rooms: rooms.length,
          grids: grids.length,
        }
        const doorCount = itemsByResource.doors?.length ?? 0
        const windowCount = itemsByResource.windows?.length ?? 0
        const roofCount = itemsByResource.roofs?.length ?? 0
        const vestaMinervaFindings = [
          ...(sceneCounts.walls === 0
            ? [
                {
                  title: 'Nenhuma parede no projeto',
                  detail: 'O Vesta ainda nao recebeu a primeira parede da revisao atual.',
                  impact: 'Sem paredes, o projeto fica sem base para aberturas, rooms, quantitativos e documentacao.',
                  severity: 'high' as const,
                  actionLabel: 'Iniciar paredes',
                  onAction: () => {
                    setEditMode('wall')
                    setStatusMessage('Modo parede ativo por acao explicita. Clique no canvas; se nenhum tipo estiver selecionado, o Vesta usa a parede padrao.')
                  },
                },
              ]
            : []),
          ...(sceneCounts.walls > 0 && doorCount + windowCount === 0
            ? [
                {
                  title: 'Paredes sem aberturas',
                  detail: 'A geometria atual tem paredes, mas ainda nao recebeu portas ou janelas.',
                  impact: 'O modelo perde leitura funcional, fachada e compatibilidade para documentacao comercial.',
                  severity: 'medium' as const,
                  actionLabel: 'Planejar aberturas',
                  onAction: () => {
                    setStatusMessage('Abra portas ou janelas no Vesta e hospede as aberturas nas paredes principais.')
                  },
                },
              ]
            : []),
          ...(sceneCounts.walls > 0 && roofCount === 0
            ? [
                {
                  title: 'Cobertura ausente',
                  detail: 'O estudo atual ainda nao recebeu telhado ou fechamento superior.',
                  impact: 'Sem cobertura, custo, volumetria e pacote documental ficam incompletos.',
                  severity: 'medium' as const,
                  actionLabel: 'Fechar cobertura',
                  onAction: () => {
                    setStatusMessage('Use o recurso de telhados para fechar a cobertura antes do publish.')
                  },
                },
              ]
            : []),
          ...(consistencySummary.issues.slice(0, 2).map((issue) => ({
            title: issue.code || 'Issue de consistencia',
            detail: issue.message,
            impact: 'A issue atual pode comprometer hosted elements, documentacao ou handoff manual.',
            severity: issue.severity === 'error' ? ('high' as const) : ('medium' as const),
          })) || []),
          ...(!consistencySummary.issues.length
            ? [
                {
                  title: 'Geometria coerente',
                  detail: 'O estado atual esta apto para abrir hosted elements, documentacao e handoff manual.',
                  impact: 'O modelo ja sustenta a proxima etapa do demo sem esconder lacunas.',
                  severity: 'low' as const,
                },
              ]
            : []),
        ].slice(0, 4)

        return (
          <div className="space-y-4">
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
              <div>
                <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-700">
                  Entrada do projeto
                </h3>
                <p className="mt-1 text-sm text-slate-600">
                  Fluxo reduzido para modelagem: canvas 2D sempre visivel, selecao inicial neutra e inspector pronto.
                </p>
              </div>

              <div className="mt-3 rounded-lg border border-slate-200 bg-white p-3 text-sm text-slate-700">
                <div>Projeto: {projectId || 'local'}</div>
                <div>
                  Cena: {sceneCounts.walls ?? 0} parede(s) | {sceneCounts.rooms ?? rooms.length} room(s) |{' '}
                  {sceneCounts.grids ?? grids.length} grid(s) | {levels.length} nivel(is)
                </div>
                <div>Seed: {summarizeVestaSeed(pendingSeed)}</div>
                <div>Modo padrao: Desenhar parede</div>
                <div>Consistencia: {consistencySummary.headline}</div>
              </div>

              <div className="mt-3 flex flex-wrap gap-2">
                <Button
                  type="button"
                  onClick={() => void handleImportPendingSeed(reloadWorkspace)}
                  disabled={!pendingSeed || busyAction === 'seed-import'}
                >
                  {busyAction === 'seed-import' ? 'Importando...' : 'Importar seed'}
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  onClick={() =>
                    void createDefaultScene({ resetExisting: false }).then(async (ok) => {
                      if (!ok) {
                        return
                      }
                      await reloadWorkspace()
                      await validateWorkspaceConsistency(selectedWall?.id ?? null)
                    })
                  }
                  disabled={!projectId || busyAction === 'scene-default'}
                >
                  {busyAction === 'scene-default' ? 'Carregando...' : 'Carregar cena default'}
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  onClick={() =>
                    void createDefaultScene({ resetExisting: true }).then(async (ok) => {
                      if (!ok) {
                        return
                      }
                      await reloadWorkspace()
                      await validateWorkspaceConsistency(selectedWall?.id ?? null)
                    })
                  }
                  disabled={!projectId || busyAction === 'scene-default'}
                >
                  Limpar e reiniciar
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  onClick={() =>
                    void reloadWorkspace()
                      .then(async () => {
                        await loadGeneratedAuthoringData()
                        await validateWorkspaceConsistency(selectedWall?.id ?? null)
                        logVestaEvent(`scene loaded: ${projectId || 'local'}`, 'info')
                        setStatusMessage('Cena recarregada no Vesta.')
                      })
                      .catch((error) => {
                        reportSceneError(error instanceof Error ? error.message : String(error))
                      })
                  }
                >
                  Recarregar cena
                </Button>
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-4">
              <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-700">
                Selecao do canvas
              </h3>
              {selectedWall ? (
                <div className="mt-3 space-y-2 text-sm text-slate-700">
                  <div>ID: {selectedWall.id}</div>
                  <div>Nivel: {selectedWall.level_id}</div>
                  <div>Comprimento: {wallLengthMeters(selectedWall).toFixed(2)} m</div>
                  <div>Espessura: {Number(selectedWall.thickness_m ?? 0.15).toFixed(2)} m</div>
                  <div>Altura: {Number(selectedWall.height_m ?? 2.8).toFixed(2)} m</div>
                </div>
              ) : (
                <div className="mt-3 text-sm text-slate-600">
                  O editor ativo fica acima. Selecione uma parede no canvas para abrir a edicao parametrica e os controles de modelagem.
                </div>
              )}
              {consistencySummary.issues.length ? (
                <div className="mt-3 rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900">
                  {consistencySummary.issues[0]?.message || consistencySummary.headline}
                </div>
              ) : null}
              <WorkspaceNoticeStrip
                items={[
                  statusMessage ? { tone: 'success', message: statusMessage } : null,
                  errorMessage ? { tone: 'error', message: errorMessage } : null,
                ].filter((item): item is { tone: 'success' | 'error'; message: string } => Boolean(item))}
                className="mt-3"
              />
            </div>

            <details className="rounded-xl border border-slate-200 bg-slate-50 p-4">
            <summary className="cursor-pointer list-none text-sm font-semibold uppercase tracking-wide text-slate-700">
              Product seeds
            </summary>
            <div className="mt-4">
            <div className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
              <div>
                <p className="text-sm text-slate-600">
                  Recebe templates reais e a Small BIM Demo via bridge seguro para popular o Vesta sem quebrar o authoring canonico.
                </p>
              </div>
              <Button
                type="button"
                variant="outline"
                onClick={() => void handleImportPendingSeed(reloadWorkspace)}
                disabled={busyAction === 'seed-import'}
              >
                {busyAction === 'seed-import' ? 'Importando seed...' : 'Importar seed pendente'}
              </Button>
            </div>

            <div className="mt-3 rounded-lg border border-slate-200 bg-white p-3 text-sm text-slate-700">
              <div>Resumo: {summarizeVestaSeed(pendingSeed)}</div>
              <div>Source type: {pendingSeed?.source_type || 'n/a'} | project: {pendingSeed?.project?.name || 'n/a'}</div>
              <div>
                Handoffs: {(pendingSeed?.module_handoffs ?? []).map((entry) => entry.module).join(', ') || 'nenhum'}
              </div>
              <div>
                Cost seed: {pendingSeed?.cost_seed ? `${String(pendingSeed.cost_seed.uf || 'n/a')} / ${String(pendingSeed.cost_seed.month || 'n/a')}` : 'nao anexado'}
              </div>
            </div>
            </div>
            </details>

            <VestaDirectModelingPanel
            wall={
              selectedWall
                ? {
                    id: selectedWall.id,
                    levelId: selectedWall.level_id,
                    lengthM: wallLengthMeters(selectedWall),
                    thicknessM: selectedWall.thickness_m,
                    heightM: selectedWall.height_m,
                    start: [selectedWall.x1, selectedWall.y1],
                    end: [selectedWall.x2, selectedWall.y2],
                  }
                : null
            }
            selectionBadge={String(directModelingContext?.selection_badge || (selectedWall ? `WALL:${selectedWall.id}` : ''))}
            contextHandleCount={Number(directModelingContext?.handle_count ?? 0)}
            snapPreview={
              snapPreview
                ? {
                    snapMode: String(snapPreview.snap_mode || 'grid'),
                    snappedPoint: [
                      Number(snapPreview.snapped_point?.[0] ?? 0),
                      Number(snapPreview.snapped_point?.[1] ?? 0),
                    ],
                    nearestLabel: String(
                      snapPreview.nearest_candidate?.label || snapPreview.nearest_candidate?.kind || ''
                    ),
                    distanceM:
                      typeof snapPreview.nearest_distance_m === 'number'
                        ? snapPreview.nearest_distance_m
                        : null,
                  }
                : null
            }
            constraints={directModelingConstraints}
            relationConstraints={relatedConstraints}
            referenceWallId={referenceWallId}
            documentationCue={documentationCue}
            consistencySummary={{
              status: consistencySummary.status,
              headline: consistencySummary.headline,
              issueCount: consistencySummary.issues.length,
              roomCount: consistencySummary.roomCount,
              unnamedRoomCount: consistencySummary.unnamedRoomCount,
              openingCount: consistencySummary.openingCount,
              shortWallCount: consistencySummary.shortWallCount,
              duplicateWallCount: consistencySummary.duplicateWallCount,
              orphanedOpeningCount: consistencySummary.orphanedOpeningCount,
              overlappingOpeningCount: consistencySummary.overlappingOpeningCount,
              issues: consistencySummary.issues.map((issue) => issue.message),
            }}
            onToggleConstraint={toggleDirectConstraint}
            onReferenceWallIdChange={setReferenceWallId}
            onApplyRelationConstraint={(type) =>
              void applyWallRelationConstraint(selectedViewerElement, reloadWorkspace, type)
            }
            onGripMove={(dx, dy) => void moveWallWithGrip(selectedViewerElement, reloadWorkspace, dx, dy)}
            onVertexMove={(vertexIndex, dx, dy) => void moveWallVertex(selectedViewerElement, reloadWorkspace, vertexIndex, dx, dy)}
            onRefreshContext={() => void loadWallSelectionContext(selectedViewerElement)}
            onPreviewSnap={() => void previewWallSnap(selectedViewerElement)}
            onCreateGuide={() => void createGuideFromWall(selectedViewerElement, reloadWorkspace)}
            onRefreshConstraints={() => void loadPersistedConstraints()}
          />

            <details className="rounded-xl border border-slate-200 bg-slate-50 p-4">
            <summary className="cursor-pointer list-none text-sm font-semibold uppercase tracking-wide text-slate-700">
              Advanced tools
            </summary>
            <div className="mt-4 space-y-4">

            <AiUserAssistPanel
              eyebrow="Minerva"
              title="Assistente operacional do Vesta"
              message="Minerva cruza editor, consistencia, seed, documentacao e publish para orientar a proxima acao com base no estado real do workspace."
              contextItems={[
                { label: 'Projeto', value: projectId || 'local', tone: projectId ? 'ready' : 'attention' },
                { label: 'Revisao', value: activeRevisionId || 'draft', tone: activeRevisionId ? 'ready' : 'attention' },
                { label: 'Selecao', value: selectedWall?.id || 'nenhuma', tone: selectedWall ? 'ready' : 'neutral' },
                { label: 'Seed', value: pendingSeed?.label || 'nenhuma', tone: pendingSeed ? 'info' : 'neutral' },
                { label: 'Docs', value: documentationResult ? documentationUsability.scaleLabel : 'pendente', tone: documentationResult ? 'ready' : 'attention' },
                { label: 'Consistencia', value: consistencySummary.status, tone: consistencySummary.status === 'pass' ? 'ready' : 'attention' },
              ]}
              findings={vestaMinervaFindings}
              statusLabel={
                consistencySummary.status === 'pass'
                  ? selectedWall
                    ? 'parede pronta para grips'
                    : pendingSeed
                      ? 'seed pronta para importar'
                      : 'selecione um elemento'
                  : 'revisao de consistencia recomendada'
              }
              suggestions={[
                selectedWall
                  ? `Use grips e vertex edit em ${selectedWall.id} antes de abrir portas ou janelas hosted.`
                  : 'Selecione uma parede no viewer para habilitar grips, constraints e snap guiado.',
                pendingSeed
                  ? `A seed pendente ${pendingSeed.label} pode popular niveis, rooms e grids rapidamente.`
                  : 'Sem seed pendente: gere massa ou use a Small BIM Demo para iniciar um estudo.',
                documentationResult
                  ? `A documentacao atual ja exibe escala ${documentationUsability.scaleLabel}; refine rooms e guias antes do proximo pacote.`
                  : 'Gere planta, cortes e prancha depois de nomear rooms e validar as dimensoes principais.',
                consistencySummary.status === 'pass'
                  ? 'A geometria atual esta consistente para seguir com doors/windows hosted e pacote documental.'
                  : consistencySummary.headline,
              ]}
              actions={[
                {
                  label: 'Atualizar cena',
                  onClick: () => {
                    void reloadWorkspace()
                      .then(async () => {
                        await loadGeneratedAuthoringData()
                        await validateWorkspaceConsistency(selectedWall?.id ?? null)
                        setStatusMessage('Cena recarregada no Vesta.')
                      })
                      .catch((error) => {
                        setErrorMessage(error instanceof Error ? error.message : String(error))
                      })
                  },
                  disabled: busyAction === 'publish' || busyAction === 'load' || busyAction === 'federation',
                  variant: 'outline' as const,
                },
                ...(pendingSeed
                  ? [
                      {
                        label: 'Importar seed',
                        onClick: () => {
                          void handleImportPendingSeed(reloadWorkspace)
                        },
                        disabled: busyAction === 'seed',
                        variant: 'default' as const,
                      },
                    ]
                  : []),
                ...(!documentationResult
                  ? [
                      {
                        label: 'Gerar documentacao',
                        onClick: () => {
                          void handleGenerateDocumentation()
                        },
                        disabled: busyAction === 'documentation',
                        variant: 'outline' as const,
                      },
                    ]
                  : []),
                ...(selectedWall
                  ? [
                      {
                        label: 'Preview snap',
                        onClick: () => {
                          void previewWallSnap(selectedWall)
                        },
                        variant: 'outline' as const,
                      },
                    ]
                  : projectId
                    ? [
                        {
                          label: 'Publish Vesta',
                          onClick: () => {
                            void runProjectAction(
                              'publish',
                              () => vestaAPI.publishProject(projectId),
                              'Vesta publicado manualmente. A federacao passa a refletir essa revisao depois do refresh/load.'
                            )
                          },
                          disabled: busyAction === 'publish',
                          variant: 'outline' as const,
                        },
                      ]
                    : []),
              ].slice(0, 4)}
            />

            <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
            <div className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
              <div>
                <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-700">Geo + massing + documentation</h3>
                <p className="mt-1 text-sm text-slate-600">
                  Reaproveita o contexto salvo em Topos para gerar edifício inicial, orçamento base e documentação MVP.
                </p>
              </div>
              <Button type="button" variant="outline" onClick={handleRefreshGeoContext}>
                Recarregar contexto GEO
              </Button>
            </div>

            <div className="mt-3 rounded-lg border border-slate-200 bg-white p-3 text-sm text-slate-700">
              <div>Contexto GEO: {siteGeo ? `${siteGeo.lat.toFixed(5)}, ${siteGeo.lon.toFixed(5)}` : 'nao carregado'}</div>
              <div>OSM: {siteGeo?.osmContext ? 'ativo' : 'nao carregado'} | terreno: {siteGeo?.terrainImport?.terrain_mesh ? 'ativo' : 'nao carregado'}</div>
              <div>Rooms persistidos: {rooms.length} | grids persistidos: {grids.length} | niveis persistidos: {levels.length}</div>
              <div>Orcamento base: {budgetResult?.totals?.cost_subtotal ? `R$ ${Number(budgetResult.totals.cost_subtotal).toFixed(2)}` : 'pendente'}</div>
              <div>Regional: {String(budgetResult?.regional_preview?.uf || 'SP')} / {String(budgetResult?.regional_preview?.month || 'n/a')} | visual {String(budgetResult?.cost_visual_status || 'pending')}</div>
            </div>

            <div className="mt-3 grid gap-2 lg:grid-cols-5">
              <Input value={massingDraft.origin_x} onChange={(event) => handleMassingDraftChange('origin_x', event.target.value)} placeholder="Origem X" />
              <Input value={massingDraft.origin_y} onChange={(event) => handleMassingDraftChange('origin_y', event.target.value)} placeholder="Origem Y" />
              <Input value={massingDraft.width_m} onChange={(event) => handleMassingDraftChange('width_m', event.target.value)} placeholder="Largura" />
              <Input value={massingDraft.depth_m} onChange={(event) => handleMassingDraftChange('depth_m', event.target.value)} placeholder="Profundidade" />
              <Input value={massingDraft.floors} onChange={(event) => handleMassingDraftChange('floors', event.target.value)} placeholder="Pavimentos" />
            </div>
            <div className="mt-3 grid gap-2 lg:grid-cols-[1.2fr_1fr_1fr_1fr]">
              <Input value={massingDraft.use_type} onChange={(event) => handleMassingDraftChange('use_type', event.target.value)} placeholder="Uso" />
              <Button type="button" variant={massingDraft.structural_grid ? 'default' : 'outline'} onClick={() => handleMassingDraftChange('structural_grid', !massingDraft.structural_grid)}>
                Grid estrutural
              </Button>
              <Button type="button" variant={massingDraft.electrical ? 'default' : 'outline'} onClick={() => handleMassingDraftChange('electrical', !massingDraft.electrical)}>
                Pre-eletrica
              </Button>
              <Button type="button" variant={massingDraft.hydraulic ? 'default' : 'outline'} onClick={() => handleMassingDraftChange('hydraulic', !massingDraft.hydraulic)}>
                Pre-hidraulica
              </Button>
            </div>
            <div className="mt-3 flex flex-wrap gap-2">
              <Button type="button" onClick={() => void handleGenerateBuilding(reloadWorkspace)} disabled={busyAction === 'massing'}>
                {busyAction === 'massing' ? 'Gerando edificio...' : 'Gerar edificio da massa'}
              </Button>
              <Button type="button" variant="outline" onClick={() => void handleClearMassing(reloadWorkspace)} disabled={busyAction === 'massing-clear'}>
                {busyAction === 'massing-clear' ? 'Limpando...' : 'Limpar edificio gerado'}
              </Button>
              <Button type="button" variant="outline" onClick={() => void handleResetMassing(reloadWorkspace)} disabled={busyAction === 'massing-reset'}>
                {busyAction === 'massing-reset' ? 'Resetando...' : 'Resetar tentativa'}
              </Button>
              <Button type="button" variant="outline" onClick={() => void handleGenerateDocumentation()} disabled={busyAction === 'documentation'}>
                {busyAction === 'documentation' ? 'Gerando documentacao...' : 'Gerar planta, cortes, fachadas e prancha'}
              </Button>
            </div>

            {budgetResult?.items?.length ? (
              <div className="mt-3 rounded-lg border border-slate-200 bg-white p-3 text-sm text-slate-700">
                <div className="font-medium text-slate-900">Fechamento visual de custo</div>
                <div className="mt-1 text-xs text-slate-500">
                  UF {String(budgetResult?.regional_preview?.uf || 'SP')} | mes {String(budgetResult?.regional_preview?.month || 'n/a')} | fallback {String(budgetResult?.regional_preview?.fallback_mode || 'n/a')}
                </div>
                <div className="mt-3 grid gap-2 lg:grid-cols-2">
                  <div className="rounded-lg border border-slate-100 bg-slate-50 p-3 text-xs">
                    <div className="uppercase tracking-wide text-slate-500">Por categoria</div>
                    <div className="mt-2 space-y-1">
                      {Object.entries((budgetResult?.breakdown?.by_category ?? {}) as Record<string, any>).map(([key, value]) => (
                        <div key={key}>
                          {key}: R$ {Number(value?.total_cost ?? 0).toFixed(2)} | itens {Number(value?.items ?? 0)}
                        </div>
                      ))}
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-100 bg-slate-50 p-3 text-xs">
                    <div className="uppercase tracking-wide text-slate-500">Itens relevantes</div>
                    <div className="mt-2 space-y-2">
                      {(budgetResult.items ?? []).slice(0, 4).map((item: any) => (
                        <div key={String(item.id)} className="rounded-md border border-slate-100 bg-white px-2 py-2">
                          <div className="font-medium text-slate-800">{String(item.name || item.id)}</div>
                          <div className="mt-1 text-slate-500">
                            {String(item.sinapi_code || 'sem codigo')} | total R$ {Number(item.total ?? 0).toFixed(2)}
                          </div>
                          {item.composition_code ? (
                            <div className="mt-1 text-slate-500">Composicao {String(item.composition_code)}</div>
                          ) : null}
                          {(item.abnt_norms_applicable ?? []).length ? (
                            <div className="mt-1 flex flex-wrap gap-1">
                              {(item.abnt_norms_applicable ?? []).slice(0, 4).map((norm: string) => (
                                <span key={`${String(item.id)}_${norm}`} className="rounded-full border border-slate-200 bg-slate-50 px-2 py-1 text-[10px] text-slate-600">
                                  {norm}
                                </span>
                              ))}
                            </div>
                          ) : null}
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              </div>
            ) : null}

            {professionalDocumentation ? (
              <div className="mt-3 rounded-lg border border-slate-200 bg-white p-3 text-sm text-slate-700">
                <div>Plantas: {professionalDocumentation.floor_plans?.length ?? 0}</div>
                <div>Cortes: {professionalDocumentation.sections?.length ?? 0} | fachadas: {professionalDocumentation.elevations?.length ?? 0}</div>
                <div>PDF: {professionalDocumentation.exports?.pdf_url || 'n/a'}</div>
                <div>JSON: {professionalDocumentation.exports?.json_url || 'n/a'}</div>
                <div>Escala visivel: {documentationUsability.scaleLabel} | prancha: {documentationUsability.sheetName}</div>
                <div>
                  Rooms nomeados: {documentationUsability.namedRooms.length}/{rooms.length} | sem nome: {documentationUsability.unnamedRooms}
                </div>
                <div>
                  Leitura da prancha: {documentationUsability.readableViews} vista(s) tecnicas + {documentationUsability.sheetCount} prancha(s)
                </div>
                {documentationUsability.namedRooms.length ? (
                  <div className="mt-2 flex flex-wrap gap-1">
                    {documentationUsability.namedRooms.slice(0, 6).map((roomName) => (
                      <span key={roomName} className="rounded-full border border-slate-200 bg-slate-50 px-2 py-1 text-[10px] text-slate-600">
                        {roomName}
                      </span>
                    ))}
                  </div>
                ) : null}
                <div className="mt-4 grid gap-3 lg:grid-cols-[1.25fr_1fr_0.9fr]">
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                    <div className="text-[11px] uppercase tracking-wide text-slate-500">Views browser</div>
                    <div className="mt-2 grid gap-2">
                      {professionalDocumentationViewGroups.map((group) => (
                        <div key={group.label} className="rounded-md border border-slate-200 bg-white p-2 text-xs">
                          <div className="font-medium uppercase tracking-wide text-slate-500">{group.label}</div>
                          <div className="mt-2 flex flex-wrap gap-1">
                            {group.items.length ? (
                              group.items.slice(0, 4).map((item) => (
                                <span key={`${group.label}_${item}`} className="rounded-full border border-slate-200 bg-slate-50 px-2 py-1 text-[10px] text-slate-700">
                                  {item}
                                </span>
                              ))
                            ) : (
                              <span className="text-slate-500">sem vistas</span>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                    <div className="text-[11px] uppercase tracking-wide text-slate-500">Sheet browser</div>
                    <div className="mt-2 text-xs text-slate-600">
                      <div className="font-medium text-slate-900">{documentationUsability.sheetName}</div>
                      <div className="mt-1">{documentationUsability.sheetCount} prancha(s) gerada(s)</div>
                      <div className="mt-1">PDF {professionalDocumentation.exports?.pdf_url || 'n/a'}</div>
                      <div className="mt-1">JSON {professionalDocumentation.exports?.json_url || 'n/a'}</div>
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                    <div className="text-[11px] uppercase tracking-wide text-slate-500">Scale ladder</div>
                    <div className="mt-2 flex flex-wrap gap-1">
                      {Array.from(new Set(documentationScaleLadder.filter(Boolean))).map((scaleLabel) => {
                        const normalizedScale = String(scaleLabel).trim().toLowerCase()
                        const active = normalizedScale === activeDocumentationScale
                        return (
                          <span
                            key={String(scaleLabel)}
                            className={`rounded-full border px-2 py-1 text-[10px] ${
                              active
                                ? 'border-slate-900 bg-slate-900 text-white'
                                : 'border-slate-200 bg-white text-slate-600'
                            }`}
                          >
                            {scaleLabel}
                          </span>
                        )
                      })}
                    </div>
                    <div className="mt-2 text-[11px] text-slate-500">
                      escala ativa: {documentationUsability.scaleLabel}
                    </div>
                  </div>
                </div>
                <div className="mt-4">
                  <VestaSheetDocumentationPanel
                    documentation={professionalDocumentation}
                    modelRevision={centralDocumentationRevision}
                    projectName={currentProject?.name || 'Aurion BIM'}
                    onStatus={setStatusMessage}
                  />
                </div>
              </div>
            ) : null}
          </div>

            <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
            <div className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
              <div>
                <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-700">Federacao e revisoes</h3>
                <p className="mt-1 text-sm text-slate-600">
                  Publish manual do Vesta para gerar revisao e, a partir dela, abrir a federacao do projeto com honestidade operacional.
                </p>
              </div>
              <label className="block min-w-[220px] space-y-1">
                <span className="text-xs font-medium uppercase tracking-wide text-slate-500">project_id</span>
                <Input value={projectId} onChange={(event) => setProjectId(event.target.value)} />
              </label>
            </div>

            <div className="mt-3 flex flex-wrap gap-2">
              <Button
                type="button"
                variant="outline"
                data-testid="vesta-publish-project"
                onClick={() =>
                  void runProjectAction(
                    'publish',
                    () => vestaAPI.publishProject(projectId),
                    'Vesta publicado manualmente. A federacao passa a refletir essa revisao depois do refresh/load.'
                  )
                }
                disabled={!projectId || busyAction === 'publish'}
              >
                {busyAction === 'publish' ? 'Publicando...' : 'Publish Vesta'}
              </Button>
              <Button
                type="button"
                variant="outline"
                data-testid="vesta-load-project"
                onClick={() =>
                  void runProjectAction(
                    'load',
                    () => vestaAPI.loadProject(projectId),
                    'Carga Vesta executada a partir do modelo central.'
                  )
                }
                disabled={!projectId || busyAction === 'load'}
              >
                {busyAction === 'load' ? 'Carregando...' : 'Load Vesta'}
              </Button>
              <Button
                type="button"
                variant="outline"
                data-testid="vesta-refresh-federation"
                onClick={() =>
                  void runProjectAction(
                    'federation',
                    () => projectsAPI.getFederation(projectId),
                    'Federacao carregada manualmente no viewer.'
                  )
                }
                disabled={!projectId || busyAction === 'federation'}
              >
                {busyAction === 'federation' ? 'Atualizando...' : 'Atualizar federacao manual'}
              </Button>
              <Button
                type="button"
                data-testid="vesta-toggle-federation-view"
                variant={viewerMode === 'federation' ? 'default' : 'outline'}
                onClick={() => setViewerMode((current) => (current === 'federation' ? 'authoring' : 'federation'))}
                disabled={!federation}
              >
                {viewerMode === 'federation' ? 'Voltar ao autoral' : 'Ver federacao'}
              </Button>
            </div>

            <div className="mt-3 rounded-lg border border-slate-200 bg-white p-3 text-sm text-slate-700" data-testid="vesta-federation-status">
              <div>Modo do viewer: {viewerMode === 'federation' ? 'federado' : 'autoral'}</div>
              <div>Ultima revisao: {federation?.revision_id ?? revisionHistory.at(-1)?.revision_id ?? 'n/a'}</div>
              <div>Timestamp: {formatRevisionTimestamp(revisionHistory.at(-1)?.timestamp || revisionHistory.at(-1)?.created_at)}</div>
              <div>Elementos federados: {federation?.merged_elements ?? 0}</div>
              <div>Instancias BIM library: {placements.length}</div>
              <div>Shared coordinates: {String(federation?.shared_coordinates?.status || 'pending')}</div>
              <div>Clashes abertos: {Number(federation?.clash_detection?.open_clashes ?? 0)}</div>
              <div>Compliance Vesta: {String(federation?.compliance_by_module?.vesta?.compliance_status || 'pending')}</div>
              <div>Fluxo comercial: authoring em Vesta {'->'} publish manual {'->'} Mercurio/export {'->'} federacao.</div>
              <div>Regra do produto: viewer federado nao implica sincronizacao live entre disciplinas.</div>
            </div>

            <div className="mt-3">
              <FederationVisibilityPanel
                federation={federation}
                disciplineFilter={disciplineFilter}
                onDisciplineChange={setDisciplineFilter}
              />
            </div>

            {revisionHistory.length ? (
              <div className="mt-3 grid gap-2 lg:grid-cols-3">
                {revisionHistory.slice(-3).reverse().map((revision) => (
                  <div key={revision.revision_id} className="rounded-lg border border-slate-200 bg-white p-3 text-sm">
                    <div className="font-mono text-xs text-slate-900">{revision.revision_id}</div>
                    <div className="mt-1 text-slate-700">{revision.discipline || 'manual'}</div>
                    <div className="mt-1 text-slate-500">{formatRevisionTimestamp(revision.timestamp || revision.created_at)}</div>
                  </div>
                ))}
              </div>
            ) : null}
          </div>

            <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
            <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-700">BIM library picker</h3>
            <p className="mt-1 text-sm text-slate-600">
              Biblioteca Sprint 29 servida pelo backend Vesta e renderizada no viewer via GLB.
            </p>

            <div className="mt-3 flex flex-wrap gap-2">
              {categories.map((category) => (
                <Button
                  key={category}
                  type="button"
                  size="sm"
                  variant={selectedCategory === category ? 'default' : 'outline'}
                  onClick={() => setSelectedCategory(category)}
                >
                  {category}
                </Button>
              ))}
            </div>

            <div className="mt-3 grid gap-2 lg:grid-cols-3">
              {filteredCatalogItems.map((item) => (
                <button
                  key={String(item.asset_id)}
                  type="button"
                  data-testid={`catalog-item-${String(item.asset_id)}`}
                  className={`rounded-lg border p-3 text-left ${
                    selectedAssetId === String(item.asset_id)
                      ? 'border-slate-900 bg-white'
                      : 'border-slate-200 bg-white/70'
                  }`}
                  onClick={() => setSelectedAssetId(String(item.asset_id))}
                >
                  <div className="font-medium text-slate-900">{String(item.display_name || item.asset_id)}</div>
                  <div className="mt-1 text-xs uppercase tracking-wide text-slate-500">
                    {String(item.discipline)} / {String(item.category)}
                  </div>
                  {item.technical_name ? (
                    <div className="mt-1 text-xs text-slate-500">{String(item.technical_name)}</div>
                  ) : null}
                  <div className="mt-2 flex flex-wrap gap-2 text-[11px] text-slate-500">
                    {item.sinapi_code ? <span>{String(item.sinapi_code)}</span> : null}
                    {item.ifc_class ? <span>{String(item.ifc_class)}</span> : null}
                    {typeof item.lod === 'number' ? <span>LOD {item.lod}</span> : null}
                  </div>
                </button>
              ))}
            </div>

            <div className="mt-3 flex flex-wrap gap-2">
              {['proxy', 'full', 'hero'].map((profile) => (
                <Button
                  key={profile}
                  type="button"
                  size="sm"
                  variant={selectedProfile === profile ? 'default' : 'outline'}
                  onClick={() => setSelectedProfile(profile)}
                >
                  {profile}
                </Button>
              ))}
            </div>

            {selectedAsset ? (
              <div className="mt-3 rounded-lg border border-slate-200 bg-white p-3 text-sm text-slate-700">
                <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
                  <div>
                    <div className="text-sm font-semibold text-slate-900">{String(selectedAsset.display_name || selectedAsset.asset_id)}</div>
                    {selectedAsset.technical_name ? (
                      <div className="mt-1 text-xs text-slate-500">Ficha: {String(selectedAsset.technical_name)}</div>
                    ) : null}
                    {selectedAsset.manufacturer ? (
                      <div className="mt-1 text-xs text-slate-500">Fabricante: {String(selectedAsset.manufacturer)}</div>
                    ) : null}
                    <div className="mt-1 text-xs text-slate-500">Fonte do asset: {selectedAssetSource}</div>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {selectedAsset.sinapi_code ? (
                      <span className="rounded-full border border-sky-200 bg-sky-50 px-2 py-1 text-[11px] text-sky-700">
                        SINAPI {String(selectedAsset.sinapi_code)}
                      </span>
                    ) : null}
                    {selectedAsset.ifc_class ? (
                      <span className="rounded-full border border-violet-200 bg-violet-50 px-2 py-1 text-[11px] text-violet-700">
                        IFC {String(selectedAsset.ifc_class)}
                      </span>
                    ) : null}
                    {typeof selectedAsset.lod === 'number' ? (
                      <span className="rounded-full border border-blue-200 bg-blue-50 px-2 py-1 text-[11px] text-blue-700">
                        LOD {selectedAsset.lod}
                      </span>
                    ) : null}
                    <span className="rounded-full border border-slate-200 bg-slate-100 px-2 py-1 text-[11px] text-slate-700">
                      {selectedAssetSource}
                    </span>
                  </div>
                </div>

                {selectedAssetProfiles.length ? (
                  <div className="mt-3">
                    <div className="text-[11px] uppercase tracking-wide text-slate-500">Perfis 3D</div>
                    <div className="mt-2 flex flex-wrap gap-2">
                      {selectedAssetProfiles.map((profile) => (
                        <span key={profile} className="rounded-full border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] text-slate-600">
                          {profile}
                        </span>
                      ))}
                    </div>
                  </div>
                ) : null}

                {selectedAsset.authoring_ready ? (
                  <div className="mt-3 rounded-lg border border-emerald-100 bg-emerald-50 px-3 py-2 text-xs text-emerald-700">
                    Familia autoral pronta. Use o canvas para desenhar/posicionar em vez de inserir um GLB.
                  </div>
                ) : null}

                {selectedAsset.cost_composition?.code ? (
                  <div className="mt-3 rounded-lg border border-slate-100 bg-slate-50 px-3 py-2 text-xs text-slate-600">
                    Custo: {selectedAsset.cost_composition.code}
                    {selectedAsset.cost_composition.composition_code ? ` | composicao ${selectedAsset.cost_composition.composition_code}` : ''}
                    {selectedAsset.cost_composition.unit ? ` | unidade ${selectedAsset.cost_composition.unit}` : ''}
                    {selectedAsset.cost_composition.quantity_method ? ` | metodo ${selectedAsset.cost_composition.quantity_method}` : ''}
                    {selectedAsset.cost_composition.confidence ? ` | confianca ${selectedAsset.cost_composition.confidence}` : ''}
                  </div>
                ) : null}

                {(selectedAsset.abnt_norms_applicable ?? []).length ? (
                  <div className="mt-3">
                    <div className="text-[11px] uppercase tracking-wide text-slate-500">Normas ABNT</div>
                    <div className="mt-2 flex flex-wrap gap-2">
                      {(selectedAsset.abnt_norms_applicable ?? []).slice(0, 6).map((norm) => (
                        <span key={norm} className="rounded-full border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] text-slate-600">
                          {norm}
                        </span>
                      ))}
                    </div>
                  </div>
                ) : null}

                {(selectedAsset.rules_applicable ?? []).length ? (
                  <div className="mt-3 flex flex-wrap gap-2">
                    {(selectedAsset.rules_applicable ?? []).slice(0, 4).map((rule) => (
                      <span key={rule} className="rounded-full border border-rose-200 bg-rose-50 px-2 py-1 text-[11px] text-rose-700">
                        {rule}
                      </span>
                    ))}
                  </div>
                ) : null}

                {selectedAsset.preview_asset ? (
                  <div className="mt-3 text-xs text-slate-500">Preview asset: {String(selectedAsset.preview_asset)}</div>
                ) : null}
                {selectedAsset.technical_spec_path ? (
                  <div className="mt-1 text-xs text-slate-500">Spec path: {String(selectedAsset.technical_spec_path)}</div>
                ) : null}
              </div>
            ) : null}

            <div className="mt-3 grid gap-2 lg:grid-cols-5">
              <Input value={placementDraft.x} onChange={(event) => handlePlacementDraftChange('x', event.target.value)} placeholder="X" />
              <Input value={placementDraft.y} onChange={(event) => handlePlacementDraftChange('y', event.target.value)} placeholder="Y" />
              <Input value={placementDraft.z} onChange={(event) => handlePlacementDraftChange('z', event.target.value)} placeholder="Z" />
              <Input value={placementDraft.rotation_deg} onChange={(event) => handlePlacementDraftChange('rotation_deg', event.target.value)} placeholder="Rot." />
              <Input value={placementDraft.scale} onChange={(event) => handlePlacementDraftChange('scale', event.target.value)} placeholder="Escala" />
            </div>

            <div className="mt-3 flex flex-wrap gap-2">
              <Button
                type="button"
                onClick={handleAddPlacement}
                disabled={!selectedAsset || Boolean(selectedAsset?.authoring_ready) || busyAction === 'library'}
              >
                {busyAction === 'library' ? 'Salvando...' : 'Inserir asset'}
              </Button>
              <Button type="button" variant="outline" onClick={() => void loadPlacements()}>
                Recarregar instancias
              </Button>
            </div>

            <div className="mt-3 grid gap-2 lg:grid-cols-2">
              {placements.slice(0, 8).map((placement) => (
                <div key={String(placement.id)} className="rounded-lg border border-slate-200 bg-white p-3 text-sm">
                  <div className="font-medium text-slate-900">{String(placement.display_name || placement.asset_id)}</div>
                  <div className="mt-1 text-slate-600">
                    {String(placement.category)} | [{placement.x}, {placement.y}, {placement.z}]
                  </div>
                  <div className="mt-2">
                    <Button type="button" size="sm" variant="outline" onClick={() => void handleDeletePlacement(String(placement.id))}>
                      Remover
                    </Button>
                  </div>
                </div>
              ))}
            </div>

            <WorkspaceNoticeStrip
              items={[
                statusMessage ? { tone: 'success', message: statusMessage } : null,
                errorMessage ? { tone: 'error', message: errorMessage } : null,
              ].filter((item): item is { tone: 'success' | 'error'; message: string } => Boolean(item))}
              className="mt-3"
            />
            </div>
            </div>
            </details>
          </div>
        )
      }}
    />
  )
}
