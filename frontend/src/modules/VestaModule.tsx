import React from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'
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

function buildResources(): DisciplineResourceConfig[] {
  return [
  {
    key: 'walls',
    label: t('aurion.walls'),
    endpoint: '/vesta/walls',
    idPrefix: 'W',
    description: t('aurion.vesta_desenho_autoral_de_paredes_com_comprimento_altura_e_espessura_re'),
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: t('aurion.field_level'), defaultValue: 'level_0' },
      { name: 'x1', label: 'X1', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'y1', label: 'Y1', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'x2', label: 'X2', type: 'number', step: '0.1', defaultValue: '4' },
      { name: 'y2', label: 'Y2', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'height_m', label: t('aurion.field_height'), type: 'number', step: '0.1', defaultValue: '2.8' },
      { name: 'thickness_m', label: t('aurion.insp_thickness'), type: 'number', step: '0.01', defaultValue: '0.15' },
      { name: 'material', label: t('aurion.material'), defaultValue: 'Concrete Block' },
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
      t('aurion.vesta_nivel_h_m_template', undefined, { level: item.level_id, x1: item.x1, y1: item.y1, x2: item.x2, y2: item.y2, height: item.height_m }),
  },
  {
    key: 'doors',
    label: t('aurion.doors'),
    endpoint: '/vesta/doors',
    idPrefix: 'D',
    description: t('aurion.vesta_portas_vinculadas_a_paredes_existentes_com_offset_real_de_implan'),
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: t('aurion.field_level'), defaultValue: 'level_0' },
      { name: 'wall_id', label: t('aurion.wall'), placeholder: 'W_...' },
      { name: 'offset_m', label: t('aurion.cmd_mod_offset'), type: 'number', step: '0.1', defaultValue: '1' },
      { name: 'sill_m', label: t('aurion.vesta_soleira'), type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'width_m', label: t('aurion.field_width'), type: 'number', step: '0.1', defaultValue: '0.9' },
      { name: 'height_m', label: t('aurion.field_height'), type: 'number', step: '0.1', defaultValue: '2.1' },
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
      t('aurion.vesta_parede_x_m_offset_m_template', undefined, { wall: item.wall_id || 'n/a', width: item.width_m, height: item.height_m, offset: item.offset_m }),
  },
  {
    key: 'windows',
    label: t('aurion.vesta_janelas'),
    endpoint: '/vesta/windows',
    idPrefix: 'WIN',
    description: t('aurion.vesta_janelas_bim_com_peitoril_e_vao_posicionados_na_parede_canonica'),
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: t('aurion.field_level'), defaultValue: 'level_0' },
      { name: 'wall_id', label: t('aurion.wall'), placeholder: 'W_...' },
      { name: 'offset_m', label: t('aurion.cmd_mod_offset'), type: 'number', step: '0.1', defaultValue: '1.2' },
      { name: 'sill_m', label: t('aurion.insp_sill'), type: 'number', step: '0.1', defaultValue: '1.1' },
      { name: 'width_m', label: t('aurion.field_width'), type: 'number', step: '0.1', defaultValue: '1.2' },
      { name: 'height_m', label: t('aurion.field_height'), type: 'number', step: '0.1', defaultValue: '1' },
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
      t('aurion.vesta_parede_x_m_peitoril_m_template', undefined, { wall: item.wall_id || 'n/a', width: item.width_m, height: item.height_m, sill: item.sill_m }),
  },
  {
    key: 'slabs',
    label: t('aurion.bimv_lajes'),
    endpoint: '/vesta/slabs',
    idPrefix: 'SLAB',
    description: t('aurion.vesta_lajes_parametricas_minimas_por_retangulo_seguro_convertido_para'),
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: t('aurion.field_level'), defaultValue: 'level_0' },
      { name: 'origin_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'origin_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'width_m', label: t('aurion.field_width'), type: 'number', step: '0.1', defaultValue: '6' },
      { name: 'depth_m', label: t('aurion.field_depth'), type: 'number', step: '0.1', defaultValue: '4' },
      { name: 'thickness_m', label: t('aurion.insp_thickness'), type: 'number', step: '0.01', defaultValue: '0.12' },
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
    itemSummary: (item) => t('aurion.vesta_nivel_vertices_e_m_template', undefined, { level: item.level_id, count: item.polygon?.length ?? 0, thickness: item.thickness_m }),
  },
  {
    key: 'ceilings',
    label: t('aurion.bimv_forros'),
    endpoint: '/vesta/ceilings',
    idPrefix: 'CEIL',
    description: t('aurion.vesta_forros_hospedados_em_nivel_mantendo_o_fechamento_superior_como_e'),
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: t('aurion.field_level'), defaultValue: 'level_0' },
      { name: 'origin_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'origin_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'width_m', label: t('aurion.field_width'), type: 'number', step: '0.1', defaultValue: '6' },
      { name: 'depth_m', label: t('aurion.field_depth'), type: 'number', step: '0.1', defaultValue: '4' },
      { name: 'height_m', label: t('aurion.vesta_cota'), type: 'number', step: '0.1', defaultValue: '2.8' },
      { name: 'thickness_m', label: t('aurion.insp_thickness'), type: 'number', step: '0.01', defaultValue: '0.04' },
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
    itemSummary: (item) => t('aurion.vesta_nivel_forro_vertices_h_m_template', undefined, { level: item.level_id, count: item.polygon?.length ?? 0, height: item.height_m ?? 2.8 }),
  },
  {
    key: 'roofs',
    label: t('aurion.vesta_telhados'),
    endpoint: '/vesta/roofs',
    idPrefix: 'ROOF',
    description: t('aurion.vesta_telhados_minimos_com_footprint_slope_e_height_offset_parametrico'),
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: t('aurion.field_level'), defaultValue: 'level_0' },
      { name: 'origin_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'origin_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'width_m', label: t('aurion.field_width'), type: 'number', step: '0.1', defaultValue: '6' },
      { name: 'depth_m', label: t('aurion.field_depth'), type: 'number', step: '0.1', defaultValue: '4' },
      { name: 'height_m', label: t('aurion.field_height'), type: 'number', step: '0.1', defaultValue: '1.2' },
      { name: 'slope_ratio', label: t('aurion.insp_slope'), type: 'number', step: '0.01', defaultValue: '0.15' },
      { name: 'ridge_axis', label: t('aurion.vesta_ridge_axis'), defaultValue: 'x' },
      { name: 'height_offset_m', label: t('aurion.vesta_offset_z'), type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'eave_overhang_m', label: t('aurion.vesta_eave'), type: 'number', step: '0.05', defaultValue: '0.2' },
      { name: 'thickness_m', label: t('aurion.insp_thickness'), type: 'number', step: '0.01', defaultValue: '0.08' },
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
      t('aurion.vesta_nivel_ridge_slope_eave_m_template', undefined, { level: item.level_id, ridge: item.ridge_axis || 'x', slope: item.slope_ratio ?? 0.15, eave: item.eave_overhang_m ?? 0 }),
  },
  {
    key: 'stairs',
    label: t('aurion.bimv_escadas'),
    endpoint: '/vesta/stairs',
    idPrefix: 'STAIR',
    description: t('aurion.vesta_escadas_parametricas_basicas_com_numero_de_degraus_piso_espelho'),
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'base_level_id', label: t('aurion.insp_base_level'), defaultValue: 'level_0' },
      { name: 'top_level_id', label: t('aurion.insp_top_level'), defaultValue: 'level_1' },
      { name: 'location_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'location_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'width_m', label: t('aurion.field_width'), type: 'number', step: '0.1', defaultValue: '1.2' },
      { name: 'steps', label: t('aurion.insp_steps'), type: 'number', step: '1', defaultValue: '16' },
      { name: 'riser_m', label: t('aurion.insp_riser'), type: 'number', step: '0.01', defaultValue: '0.175' },
      { name: 'tread_m', label: t('aurion.editor_floor'), type: 'number', step: '0.01', defaultValue: '0.28' },
      { name: 'rotation_deg', label: t('aurion.stad_rotation_plain'), type: 'number', step: '1', defaultValue: '0' },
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
      t('aurion.vesta_degraus_largura_m_template', undefined, { base: item.base_level_id, top: item.top_level_id, steps: item.steps, width: item.width_m }),
  },
  {
    key: 'ramps',
    label: t('aurion.vesta_rampas'),
    endpoint: '/vesta/ramps',
    idPrefix: 'RAMP',
    description: t('aurion.vesta_rampas_minimas_por_caminho_com_largura_desnivel_e_slope_consiste'),
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'base_level_id', label: t('aurion.insp_base_level'), defaultValue: 'level_0' },
      { name: 'top_level_id', label: t('aurion.insp_top_level'), defaultValue: 'level_1' },
      { name: 'path_start_x', label: 'X1', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'path_start_y', label: 'Y1', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'path_end_x', label: 'X2', type: 'number', step: '0.1', defaultValue: '4' },
      { name: 'path_end_y', label: 'Y2', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'width_m', label: t('aurion.field_width'), type: 'number', step: '0.1', defaultValue: '1.2' },
      { name: 'rise_m', label: t('aurion.insp_level_difference'), type: 'number', step: '0.1', defaultValue: '0.75' },
      { name: 'run_m', label: t('aurion.insp_development'), type: 'number', step: '0.1', defaultValue: '4' },
      { name: 'slope_ratio', label: t('aurion.insp_slope'), type: 'number', step: '0.01', defaultValue: '0.19' },
      { name: 'thickness_m', label: t('aurion.insp_thickness'), type: 'number', step: '0.01', defaultValue: '0.12' },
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
      t('aurion.vesta_slope_rise_m_template', undefined, { base: item.base_level_id, top: item.top_level_id || 'n/a', slope: item.slope_ratio ?? 0, rise: item.rise_m }),
  },
  ]
}

const EMPTY_RESOURCE_ITEMS: any[] = []

function metrics(summary: any, itemsByResource: Record<string, any[]>) {
  const counts = summary?.counts ?? {}
  const quantities = summary?.quantities ?? {}
  const fallbackCount =
    Object.values(itemsByResource).reduce((total, current) => total + (current?.length ?? 0), 0) || 0

  return [
    { label: t('aurion.elements'), value: String(fallbackCount) },
    { label: t('aurion.walls'), value: String(counts.walls ?? itemsByResource.walls?.length ?? 0) },
    { label: t('aurion.bimv_lajes'), value: String(counts.slabs ?? itemsByResource.slabs?.length ?? 0) },
    { label: t('aurion.bimv_forros'), value: String(counts.ceilings ?? itemsByResource.ceilings?.length ?? 0) },
    { label: t('aurion.vesta_telhados'), value: String(counts.roofs ?? itemsByResource.roofs?.length ?? 0) },
    { label: t('aurion.bimv_escadas'), value: String(counts.stairs ?? itemsByResource.stairs?.length ?? 0) },
    { label: t('aurion.vesta_rampas'), value: String(counts.ramps ?? itemsByResource.ramps?.length ?? 0) },
    { label: t('aurion.vesta_area_de_laje'), value: `${Number(quantities.slab_area_m2 ?? 0).toFixed(2)} m2` },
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
    sheetName: String(documentationResult?.sheets?.[0]?.name || documentationResult?.sheet_name || t('aurion.vesta_prancha_principal')),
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
    headline: String(payload?.headline || t('aurion.vesta_revisao_de_consistencia_indisponivel')),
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
  const i18nTick = useI18nTick() // re-render ao trocar idioma/país
  const resources = React.useMemo(() => buildResources(), [i18nTick])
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
    t('aurion.vesta_modo_autoral_ativo_publique_o_vesta_para_gerar_revisao_e_carrega')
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
    (detail: string, friendlyMessage = t('aurion.vesta_erro_ao_carregar_cena')) => {
      setErrorMessage(friendlyMessage)
      logVestaEvent(t('aurion.vesta_scene_load_failed_template', undefined, { detail }), 'error')
    },
    [logVestaEvent]
  )

  useSyncedProjectField(currentProject?.id, setProjectId)

  React.useEffect(() => {
    if (!projectId || lastLoggedProjectRef.current === projectId) {
      return
    }
    lastLoggedProjectRef.current = projectId
    logVestaEvent(t('aurion.vesta_project_loaded_template', undefined, { id: projectId }), 'info')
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
        ? t('aurion.vesta_projeto_alterado_recarregando_uma_cena_limpa_do_vesta')
        : t('aurion.vesta_crie_ou_selecione_um_projeto_para_abrir_a_cena_do_vesta')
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
      setStatusMessage(t('aurion.vesta_crie_ou_selecione_um_projeto_para_abrir_a_cena_do_vesta'))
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
    logVestaEvent(t('aurion.vesta_scene_loaded_template', undefined, { id: projectId }), 'success')
    if (!options?.quiet) {
      setStatusMessage(
        options?.resetExisting
          ? t('aurion.vesta_cena_limpa_e_reiniciada_no_vesta_com_grid_e_origem_visiveis')
          : t('aurion.vesta_cena_default_carregada_no_vesta_com_grid_e_origem_visiveis')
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
    setStatusMessage(t('aurion.vesta_cena_inicial_do_vesta_criada_automaticamente_com_nivel_grids_e_c'))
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
      reportSceneError(response.error, t('aurion.vesta_falha_ao_restaurar_o_modelo_publicado_do_vesta'))
      return
    }

    await loadGeneratedAuthoringData()
    if (workspaceReloadRef.current) {
      await workspaceReloadRef.current()
    }
    logVestaEvent(t('aurion.vesta_published_scene_restored_template', undefined, { id: projectId }), 'success')
    setStatusMessage(t('aurion.vesta_modelo_publicado_do_vesta_restaurado_a_partir_da_revisao_ativa'))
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
      itemLabel: String(selectedAsset.display_name || selectedAsset.asset_id || t('aurion.vesta_vesta_family')),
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
        ? t('aurion.vesta_familia_de_parede_pronta_clique_no_canvas_para_desenhar')
        : t('aurion.vesta_familia_parametricamente_pronta_selecione_a_ferramenta_e_continu'),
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
    logVestaEvent(t('aurion.vesta_catalog_wall_armed_template', undefined, { id: String(preferredWall.asset_id) }), 'info')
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
      setErrorMessage(t('aurion.vesta_selecione_um_asset_da_biblioteca_antes_de_inserir'))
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
    setStatusMessage(t('aurion.vesta_asset_inserido_no_viewer_template', undefined, { name: selectedAsset.display_name }))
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
    setStatusMessage(t('aurion.vesta_instancia_removida_da_biblioteca_bim'))
  }

  const runProjectAction = async (
    action: 'publish' | 'load' | 'federation',
    task: () => Promise<any>,
    successMessage: string
  ) => {
    if (!projectId) {
      setErrorMessage(t('aurion.vesta_informe_um_project_id_para_usar_revisoes_e_federacao'))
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
    setStatusMessage(t('aurion.vesta_contexto_geo_recarregado_do_workspace_compartilhado_de_topos'))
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
      setErrorMessage(response.error || t('aurion.vesta_falha_ao_gerar_edificio_a_partir_da_massa'))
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
    setStatusMessage(t('aurion.vesta_massa_convertida_em_edificio_inicial_navegavel_e_persistido_no_v_template', undefined, { time: formatTiming(response.data?.timing?.duration_ms) }))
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
    setStatusMessage(t('aurion.vesta_documentacao_tecnica_mvp_gerada_em_json_estruturado_e_pdf_tecnic_template', undefined, { time: formatTiming(response.data?.timing?.duration_ms) }))
  }

  const handleImportPendingSeed = React.useCallback(async (reloadWorkspace: () => Promise<void>) => {
    const seed = loadPendingVestaSeed()
    setPendingSeed(seed)
    if (!seed) {
      setStatusMessage(t('aurion.vesta_nenhuma_seed_pendente_do_product_hub_ou_da_small_bim_demo'))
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
    logVestaEvent(t('aurion.vesta_project_loaded_template', undefined, { id: seed.project?.id || 'seed_local' }), 'success')
    logVestaEvent(t('aurion.vesta_scene_loaded_template', undefined, { id: seed.project?.id || projectId || 'seed_local' }), 'success')
    setStatusMessage(
      t('aurion.vesta_importado_como_seed_real_do_vesta_com_paredes_lajes_e_ambientes_template', undefined, { label: seed.label, walls: seed.walls.length, slabs: seed.slabs?.length ?? 0, rooms: seed.rooms?.length ?? 0 })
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
    setStatusMessage(response.data?.cleared ? t('aurion.vesta_massa_gerada_removida_do_projeto_atual_sem_resetar_o_restante_do') : String(response.data?.reason || t('aurion.vesta_nenhuma_massa_gerada_encontrada_para_limpar')))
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
    setStatusMessage(t('aurion.vesta_estado_de_massing_resetado_para_nova_tentativa_tempo_template', undefined, { time: formatTiming(response.data?.timing?.duration_ms) }))
  }

  const toggleDirectConstraint = (
    key: keyof typeof directModelingConstraints
  ) => {
    setDirectModelingConstraints((current) => {
      const next = { ...current, [key]: !current[key] }
      setStatusMessage(t('aurion.vesta_constraint_no_editor_do_vesta_template', undefined, { key, state: next[key] ? t('aurion.vesta_ativada') : t('aurion.vesta_desativada') }))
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
      setStatusMessage(t('aurion.vesta_selecione_uma_parede_para_validar_snap_avancado'))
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
    setStatusMessage(t('aurion.vesta_preview_de_snap_executado_para_template', undefined, { id: wall.id }))
  }

  const moveWallWithGrip = async (
    selectedElement: any,
    reloadWorkspace: () => Promise<void>,
    rawDx: number,
    rawDy: number
  ) => {
    const wall = selectedWallFromElement(selectedElement)
    if (!wall) {
      setStatusMessage(t('aurion.vesta_selecione_uma_parede_para_mover_com_grips'))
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
        ? t('aurion.vesta_grip_move_aplicado_em_com_delta_workspace_consistente_apos_a_edi_template', undefined, { id: wall.id, dx: dx.toFixed(2), dy: dy.toFixed(2) })
        : t('aurion.vesta_grip_move_aplicado_em_revise_consistencia_template', undefined, { id: wall.id, headline: consistency.headline })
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
      setStatusMessage(t('aurion.vesta_selecione_uma_parede_para_editar_vertices'))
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
        ? t('aurion.vesta_vertice_atualizado_em_sem_alertas_de_geometria_template', undefined, { vertex: vertexIndex === 0 ? t('aurion.vesta_inicial') : t('aurion.vesta_final'), id: wall.id })
        : t('aurion.vesta_vertice_atualizado_em_template', undefined, { vertex: vertexIndex === 0 ? t('aurion.vesta_inicial') : t('aurion.vesta_final'), id: wall.id, headline: consistency.headline })
    )
  }

  const createGuideFromWall = async (
    selectedElement: any,
    reloadWorkspace: () => Promise<void>
  ) => {
    const wall = selectedWallFromElement(selectedElement)
    if (!wall) {
      setStatusMessage(t('aurion.vesta_selecione_uma_parede_para_criar_um_guide_persistente'))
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
    setStatusMessage(t('aurion.vesta_guide_persistente_criado_a_partir_da_parede_template', undefined, { id: wall.id }))
  }

  const applyWallRelationConstraint = async (
    selectedElement: any,
    reloadWorkspace: () => Promise<void>,
    type: 'align' | 'parallel' | 'perpendicular'
  ) => {
    const wall = selectedWallFromElement(selectedElement)
    const referenceId = String(referenceWallId || '').trim()
    if (!wall) {
      setStatusMessage(t('aurion.vesta_selecione_uma_parede_antes_de_aplicar_uma_constraint_relacional'))
      return
    }
    if (!referenceId) {
      setStatusMessage(t('aurion.vesta_informe_a_parede_de_referencia_para_aplicar_align_parallel_ou_pe'))
      return
    }
    if (referenceId === wall.id) {
      setStatusMessage(t('aurion.vesta_a_parede_de_referencia_precisa_ser_diferente_da_parede_editada'))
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
        ? t('aurion.vesta_constraint_aplicada_entre_e_com_solver_deterministico_ativo_template', undefined, { type, reference: referenceId, id: wall.id })
        : t('aurion.vesta_constraint_aplicada_mas_o_vesta_ainda_sinaliza_revisao_template', undefined, { type, headline: consistency.headline })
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
      subtitle={t('aurion.vesta_fluxo_arquitetonico_minimo_com_paredes_portas_janelas_lajes_telh')}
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
              logVestaEvent(t('aurion.vesta_scene_loaded_template', undefined, { id: projectId || 'local' }), 'info')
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
                label: t('aurion.vesta_plantas_baixas'),
                items: (documentationResult.floor_plans ?? []).map((item: any, index: number) =>
                  String(item?.name || item?.label || t('aurion.vesta_planta_baixa_template', undefined, { index: index + 1 }))
                ),
              },
              {
                label: t('aurion.vesta_cortes'),
                items: (documentationResult.sections ?? []).map((item: any, index: number) =>
                  String(item?.name || item?.label || t('aurion.vesta_corte_template', undefined, { index: index + 1 }))
                ),
              },
              {
                label: t('aurion.vesta_elevacoes'),
                items: (documentationResult.elevations ?? []).map((item: any, index: number) =>
                  String(item?.name || item?.label || t('aurion.vesta_elevacao_template', undefined, { index: index + 1 }))
                ),
              },
            ]
          : []
        const professionalDocumentationViewGroups = [
          {
            label: t('aurion.vesta_plantas_baixas'),
            items: (professionalDocumentation.views ?? [])
              .filter((view: any) => view.type === 'plan')
              .map((view: any) => String(view.name || view.id)),
          },
          {
            label: t('aurion.vesta_cortes'),
            items: (professionalDocumentation.views ?? [])
              .filter((view: any) => view.type === 'section')
              .map((view: any) => String(view.name || view.id)),
          },
          {
            label: t('aurion.vesta_elevacoes_2'),
            items: (professionalDocumentation.views ?? [])
              .filter((view: any) => view.type === 'elevation')
              .map((view: any) => String(view.name || view.id)),
          },
          {
            label: t('aurion.tables'),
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
                  title: t('aurion.vesta_nenhuma_parede_no_projeto'),
                  detail: t('aurion.vesta_o_vesta_ainda_nao_recebeu_a_primeira_parede_da_revisao_atual'),
                  impact: t('aurion.vesta_sem_paredes_o_projeto_fica_sem_base_para_aberturas_rooms_quantit'),
                  severity: 'high' as const,
                  actionLabel: t('aurion.vesta_iniciar_paredes'),
                  onAction: () => {
                    setEditMode('wall')
                    setStatusMessage(t('aurion.vesta_modo_parede_ativo_por_acao_explicita_clique_no_canvas_se_nenhum'))
                  },
                },
              ]
            : []),
          ...(sceneCounts.walls > 0 && doorCount + windowCount === 0
            ? [
                {
                  title: t('aurion.vesta_paredes_sem_aberturas'),
                  detail: t('aurion.vesta_a_geometria_atual_tem_paredes_mas_ainda_nao_recebeu_portas_ou_ja'),
                  impact: t('aurion.vesta_o_modelo_perde_leitura_funcional_fachada_e_compatibilidade_para'),
                  severity: 'medium' as const,
                  actionLabel: t('aurion.vesta_planejar_aberturas'),
                  onAction: () => {
                    setStatusMessage(t('aurion.vesta_abra_portas_ou_janelas_no_vesta_e_hospede_as_aberturas_nas_pared'))
                  },
                },
              ]
            : []),
          ...(sceneCounts.walls > 0 && roofCount === 0
            ? [
                {
                  title: t('aurion.vesta_cobertura_ausente'),
                  detail: t('aurion.vesta_o_estudo_atual_ainda_nao_recebeu_telhado_ou_fechamento_superior'),
                  impact: t('aurion.vesta_sem_cobertura_custo_volumetria_e_pacote_documental_ficam_incompl'),
                  severity: 'medium' as const,
                  actionLabel: t('aurion.vesta_fechar_cobertura'),
                  onAction: () => {
                    setStatusMessage(t('aurion.vesta_use_o_recurso_de_telhados_para_fechar_a_cobertura_antes_do_publi'))
                  },
                },
              ]
            : []),
          ...(consistencySummary.issues.slice(0, 2).map((issue) => ({
            title: issue.code || t('aurion.vesta_issue_de_consistencia'),
            detail: issue.message,
            impact: t('aurion.vesta_a_issue_atual_pode_comprometer_hosted_elements_documentacao_ou_h'),
            severity: issue.severity === 'error' ? ('high' as const) : ('medium' as const),
          })) || []),
          ...(!consistencySummary.issues.length
            ? [
                {
                  title: t('aurion.vesta_geometria_coerente'),
                  detail: t('aurion.vesta_o_estado_atual_esta_apto_para_abrir_hosted_elements_documentacao'),
                  impact: t('aurion.vesta_o_modelo_ja_sustenta_a_proxima_etapa_do_demo_sem_esconder_lacuna'),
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
                  {t('aurion.vesta_entrada_do_projeto')}
                </h3>
                <p className="mt-1 text-sm text-slate-600">
                  {t('aurion.vesta_fluxo_reduzido_para_modelagem_canvas_2d_sempre_visivel_selecao_i')}
                </p>
              </div>

              <div className="mt-3 rounded-lg border border-slate-200 bg-white p-3 text-sm text-slate-700">
                <div>{t('aurion.vesta_projeto_template', undefined, { id: projectId || 'local' })}</div>
                <div>
                  {t('aurion.vesta_cena_parede_s_room_s_grid_s_nivel_is_template', undefined, { walls: sceneCounts.walls ?? 0, rooms: sceneCounts.rooms ?? rooms.length, grids: sceneCounts.grids ?? grids.length, levels: levels.length })}
                </div>
                <div>{t('aurion.vesta_seed_template', undefined, { seed: summarizeVestaSeed(pendingSeed) })}</div>
                <div>{t('aurion.vesta_modo_padrao_desenhar_parede')}</div>
                <div>{t('aurion.vesta_consistencia_template', undefined, { headline: consistencySummary.headline })}</div>
              </div>

              <div className="mt-3 flex flex-wrap gap-2">
                <Button
                  type="button"
                  onClick={() => void handleImportPendingSeed(reloadWorkspace)}
                  disabled={!pendingSeed || busyAction === 'seed-import'}
                >
                  {busyAction === 'seed-import' ? t('aurion.minerva_importing') : t('aurion.vesta_importar_seed')}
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
                  {busyAction === 'scene-default' ? t('aurion.merc_loading') : t('aurion.vesta_carregar_cena_default')}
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
                  {t('aurion.vesta_limpar_e_reiniciar')}
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  onClick={() =>
                    void reloadWorkspace()
                      .then(async () => {
                        await loadGeneratedAuthoringData()
                        await validateWorkspaceConsistency(selectedWall?.id ?? null)
                        logVestaEvent(t('aurion.vesta_scene_loaded_template', undefined, { id: projectId || 'local' }), 'info')
                        setStatusMessage(t('aurion.vesta_cena_recarregada_no_vesta'))
                      })
                      .catch((error) => {
                        reportSceneError(error instanceof Error ? error.message : String(error))
                      })
                  }
                >
                  {t('aurion.vesta_recarregar_cena')}
                </Button>
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-4">
              <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-700">
                {t('aurion.vesta_selecao_do_canvas')}
              </h3>
              {selectedWall ? (
                <div className="mt-3 space-y-2 text-sm text-slate-700">
                  <div>{t('aurion.vesta_id_template', undefined, { id: selectedWall.id })}</div>
                  <div>{t('aurion.vesta_nivel_template', undefined, { level: selectedWall.level_id })}</div>
                  <div>{t('aurion.vesta_comprimento_m_template', undefined, { value: wallLengthMeters(selectedWall).toFixed(2) })}</div>
                  <div>{t('aurion.vesta_espessura_m_template', undefined, { value: Number(selectedWall.thickness_m ?? 0.15).toFixed(2) })}</div>
                  <div>{t('aurion.vesta_altura_m_template', undefined, { value: Number(selectedWall.height_m ?? 2.8).toFixed(2) })}</div>
                </div>
              ) : (
                <div className="mt-3 text-sm text-slate-600">
                  {t('aurion.vesta_o_editor_ativo_fica_acima_selecione_uma_parede_no_canvas_para_ab')}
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
              {t('aurion.vesta_product_seeds')}
            </summary>
            <div className="mt-4">
            <div className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
              <div>
                <p className="text-sm text-slate-600">
                  {t('aurion.vesta_recebe_templates_reais_e_a_small_bim_demo_via_bridge_seguro_para')}
                </p>
              </div>
              <Button
                type="button"
                variant="outline"
                onClick={() => void handleImportPendingSeed(reloadWorkspace)}
                disabled={busyAction === 'seed-import'}
              >
                {busyAction === 'seed-import' ? t('aurion.vesta_importando_seed') : t('aurion.vesta_importar_seed_pendente')}
              </Button>
            </div>

            <div className="mt-3 rounded-lg border border-slate-200 bg-white p-3 text-sm text-slate-700">
              <div>{t('aurion.vesta_resumo_template', undefined, { seed: summarizeVestaSeed(pendingSeed) })}</div>
              <div>{t('aurion.vesta_source_type_project_template', undefined, { source: pendingSeed?.source_type || 'n/a', project: pendingSeed?.project?.name || 'n/a' })}</div>
              <div>
                {t('aurion.vesta_handoffs_template', undefined, { handoffs: (pendingSeed?.module_handoffs ?? []).map((entry) => entry.module).join(', ') || t('aurion.lares_none') })}
              </div>
              <div>
                {t('aurion.vesta_cost_seed_template', undefined, { seed: pendingSeed?.cost_seed ? `${String(pendingSeed.cost_seed.uf || 'n/a')} / ${String(pendingSeed.cost_seed.month || 'n/a')}` : t('aurion.vesta_nao_anexado') })}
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
              {t('aurion.vesta_advanced_tools')}
            </summary>
            <div className="mt-4 space-y-4">

            <AiUserAssistPanel
              eyebrow="Minerva"
              title={t('aurion.vesta_assistente_operacional_do_vesta')}
              message={t('aurion.vesta_minerva_cruza_editor_consistencia_seed_documentacao_e_publish_pa')}
              contextItems={[
                { label: t('app.project'), value: projectId || 'local', tone: projectId ? 'ready' : 'attention' },
                { label: t('aurion.props_revision'), value: activeRevisionId || 'draft', tone: activeRevisionId ? 'ready' : 'attention' },
                { label: t('aurion.sidebar_selection'), value: selectedWall?.id || t('aurion.disc_none_fem'), tone: selectedWall ? 'ready' : 'neutral' },
                { label: t('aurion.vesta_seed'), value: pendingSeed?.label || t('aurion.disc_none_fem'), tone: pendingSeed ? 'info' : 'neutral' },
                { label: t('aurion.vesta_docs'), value: documentationResult ? documentationUsability.scaleLabel : t('aurion.plat_pending'), tone: documentationResult ? 'ready' : 'attention' },
                { label: t('aurion.vesta_consistencia'), value: consistencySummary.status, tone: consistencySummary.status === 'pass' ? 'ready' : 'attention' },
              ]}
              findings={vestaMinervaFindings}
              statusLabel={
                consistencySummary.status === 'pass'
                  ? selectedWall
                    ? t('aurion.vesta_parede_pronta_para_grips')
                    : pendingSeed
                      ? t('aurion.vesta_seed_pronta_para_importar')
                      : t('aurion.vesta_selecione_um_elemento')
                  : t('aurion.vesta_revisao_de_consistencia_recomendada')
              }
              suggestions={[
                selectedWall
                  ? t('aurion.vesta_use_grips_e_vertex_edit_em_antes_de_abrir_portas_ou_janelas_host_template', undefined, { id: selectedWall.id })
                  : t('aurion.vesta_selecione_uma_parede_no_viewer_para_habilitar_grips_constraints'),
                pendingSeed
                  ? t('aurion.vesta_a_seed_pendente_pode_popular_niveis_rooms_e_grids_rapidamente_template', undefined, { label: pendingSeed.label })
                  : t('aurion.vesta_sem_seed_pendente_gere_massa_ou_use_a_small_bim_demo_para_inicia'),
                documentationResult
                  ? t('aurion.vesta_a_documentacao_atual_ja_exibe_escala_refine_rooms_e_guias_antes_template', undefined, { scale: documentationUsability.scaleLabel })
                  : t('aurion.vesta_gere_planta_cortes_e_prancha_depois_de_nomear_rooms_e_validar_as'),
                consistencySummary.status === 'pass'
                  ? t('aurion.vesta_a_geometria_atual_esta_consistente_para_seguir_com_doors_windows')
                  : consistencySummary.headline,
              ]}
              actions={[
                {
                  label: t('aurion.saturno_refresh_scene'),
                  onClick: () => {
                    void reloadWorkspace()
                      .then(async () => {
                        await loadGeneratedAuthoringData()
                        await validateWorkspaceConsistency(selectedWall?.id ?? null)
                        setStatusMessage(t('aurion.vesta_cena_recarregada_no_vesta'))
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
                        label: t('aurion.vesta_importar_seed'),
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
                        label: t('aurion.vesta_gerar_documentacao'),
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
                        label: t('aurion.vesta_preview_snap'),
                        onClick: () => {
                          void previewWallSnap(selectedWall)
                        },
                        variant: 'outline' as const,
                      },
                    ]
                  : projectId
                    ? [
                        {
                          label: t('aurion.vesta_publish_vesta'),
                          onClick: () => {
                            void runProjectAction(
                              'publish',
                              () => vestaAPI.publishProject(projectId),
                              t('aurion.vesta_vesta_publicado_manualmente_a_federacao_passa_a_refletir_essa_re')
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
                <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-700">{t('aurion.vesta_geo_massing_documentation')}</h3>
                <p className="mt-1 text-sm text-slate-600">
                  {t('aurion.vesta_reaproveita_o_contexto_salvo_em_topos_para_gerar_edificio_inicia')}
                </p>
              </div>
              <Button type="button" variant="outline" onClick={handleRefreshGeoContext}>
                {t('aurion.vesta_recarregar_contexto_geo')}
              </Button>
            </div>

            <div className="mt-3 rounded-lg border border-slate-200 bg-white p-3 text-sm text-slate-700">
              <div>{t('aurion.vesta_contexto_geo_template', undefined, { value: siteGeo ? `${siteGeo.lat.toFixed(5)}, ${siteGeo.lon.toFixed(5)}` : t('aurion.topos_not_loaded') })}</div>
              <div>{t('aurion.vesta_osm_terreno_template', undefined, { osm: siteGeo?.osmContext ? t('aurion.badge_active') : t('aurion.topos_not_loaded'), terrain: siteGeo?.terrainImport?.terrain_mesh ? t('aurion.badge_active') : t('aurion.topos_not_loaded') })}</div>
              <div>{t('aurion.vesta_rooms_persistidos_grids_persistidos_niveis_persistidos_template', undefined, { rooms: rooms.length, grids: grids.length, levels: levels.length })}</div>
              <div>{t('aurion.vesta_orcamento_base_template', undefined, { value: budgetResult?.totals?.cost_subtotal ? `R$ ${Number(budgetResult.totals.cost_subtotal).toFixed(2)}` : t('aurion.plat_pending') })}</div>
              <div>{t('aurion.vesta_regional_visual_template', undefined, { uf: String(budgetResult?.regional_preview?.uf || 'SP'), month: String(budgetResult?.regional_preview?.month || 'n/a'), visual: String(budgetResult?.cost_visual_status || 'pending') })}</div>
            </div>

            <div className="mt-3 grid gap-2 lg:grid-cols-5">
              <Input value={massingDraft.origin_x} onChange={(event) => handleMassingDraftChange('origin_x', event.target.value)} placeholder={t('aurion.lares_field_origin_x')} />
              <Input value={massingDraft.origin_y} onChange={(event) => handleMassingDraftChange('origin_y', event.target.value)} placeholder={t('aurion.lares_field_origin_y')} />
              <Input value={massingDraft.width_m} onChange={(event) => handleMassingDraftChange('width_m', event.target.value)} placeholder={t('aurion.field_width')} />
              <Input value={massingDraft.depth_m} onChange={(event) => handleMassingDraftChange('depth_m', event.target.value)} placeholder={t('aurion.field_depth')} />
              <Input value={massingDraft.floors} onChange={(event) => handleMassingDraftChange('floors', event.target.value)} placeholder={t('aurion.vesta_pavimentos')} />
            </div>
            <div className="mt-3 grid gap-2 lg:grid-cols-[1.2fr_1fr_1fr_1fr]">
              <Input value={massingDraft.use_type} onChange={(event) => handleMassingDraftChange('use_type', event.target.value)} placeholder={t('aurion.catalogpanel_usage')} />
              <Button type="button" variant={massingDraft.structural_grid ? 'default' : 'outline'} onClick={() => handleMassingDraftChange('structural_grid', !massingDraft.structural_grid)}>
                {t('aurion.vesta_grid_estrutural')}
              </Button>
              <Button type="button" variant={massingDraft.electrical ? 'default' : 'outline'} onClick={() => handleMassingDraftChange('electrical', !massingDraft.electrical)}>
                {t('aurion.vesta_pre_eletrica')}
              </Button>
              <Button type="button" variant={massingDraft.hydraulic ? 'default' : 'outline'} onClick={() => handleMassingDraftChange('hydraulic', !massingDraft.hydraulic)}>
                {t('aurion.vesta_pre_hidraulica')}
              </Button>
            </div>
            <div className="mt-3 flex flex-wrap gap-2">
              <Button type="button" onClick={() => void handleGenerateBuilding(reloadWorkspace)} disabled={busyAction === 'massing'}>
                {busyAction === 'massing' ? t('aurion.vesta_gerando_edificio') : t('aurion.vesta_gerar_edificio_da_massa')}
              </Button>
              <Button type="button" variant="outline" onClick={() => void handleClearMassing(reloadWorkspace)} disabled={busyAction === 'massing-clear'}>
                {busyAction === 'massing-clear' ? t('aurion.vesta_limpando') : t('aurion.vesta_limpar_edificio_gerado')}
              </Button>
              <Button type="button" variant="outline" onClick={() => void handleResetMassing(reloadWorkspace)} disabled={busyAction === 'massing-reset'}>
                {busyAction === 'massing-reset' ? t('aurion.vesta_resetando') : t('aurion.vesta_resetar_tentativa')}
              </Button>
              <Button type="button" variant="outline" onClick={() => void handleGenerateDocumentation()} disabled={busyAction === 'documentation'}>
                {busyAction === 'documentation' ? t('aurion.vesta_gerando_documentacao') : t('aurion.vesta_gerar_planta_cortes_fachadas_e_prancha')}
              </Button>
            </div>

            {budgetResult?.items?.length ? (
              <div className="mt-3 rounded-lg border border-slate-200 bg-white p-3 text-sm text-slate-700">
                <div className="font-medium text-slate-900">{t('aurion.vesta_fechamento_visual_de_custo')}</div>
                <div className="mt-1 text-xs text-slate-500">
                  {t('aurion.vesta_uf_mes_fallback_template', undefined, { uf: String(budgetResult?.regional_preview?.uf || 'SP'), month: String(budgetResult?.regional_preview?.month || 'n/a'), fallback: String(budgetResult?.regional_preview?.fallback_mode || 'n/a') })}
                </div>
                <div className="mt-3 grid gap-2 lg:grid-cols-2">
                  <div className="rounded-lg border border-slate-100 bg-slate-50 p-3 text-xs">
                    <div className="uppercase tracking-wide text-slate-500">{t('aurion.saturno_by_category')}</div>
                    <div className="mt-2 space-y-1">
                      {Object.entries((budgetResult?.breakdown?.by_category ?? {}) as Record<string, any>).map(([key, value]) => (
                        <div key={key}>
                          {t('aurion.vesta_r_itens_template', undefined, { key, value: Number(value?.total_cost ?? 0).toFixed(2), items: Number(value?.items ?? 0) })}
                        </div>
                      ))}
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-100 bg-slate-50 p-3 text-xs">
                    <div className="uppercase tracking-wide text-slate-500">{t('aurion.vesta_itens_relevantes')}</div>
                    <div className="mt-2 space-y-2">
                      {(budgetResult.items ?? []).slice(0, 4).map((item: any) => (
                        <div key={String(item.id)} className="rounded-md border border-slate-100 bg-white px-2 py-2">
                          <div className="font-medium text-slate-800">{String(item.name || item.id)}</div>
                          <div className="mt-1 text-slate-500">
                            {t('aurion.vesta_total_r_template', undefined, { code: String(item.sinapi_code || t('aurion.saturno_no_code')), value: Number(item.total ?? 0).toFixed(2) })}
                          </div>
                          {item.composition_code ? (
                            <div className="mt-1 text-slate-500">{t('aurion.vesta_composicao_template_2', undefined, { code: String(item.composition_code) })}</div>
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
                <div>{t('aurion.vesta_plantas_template', undefined, { count: professionalDocumentation.floor_plans?.length ?? 0 })}</div>
                <div>{t('aurion.vesta_cortes_fachadas_template', undefined, { sections: professionalDocumentation.sections?.length ?? 0, elevations: professionalDocumentation.elevations?.length ?? 0 })}</div>
                <div>{t('aurion.vesta_pdf_template', undefined, { url: professionalDocumentation.exports?.pdf_url || 'n/a' })}</div>
                <div>{t('aurion.vesta_json_template', undefined, { url: professionalDocumentation.exports?.json_url || 'n/a' })}</div>
                <div>{t('aurion.vesta_escala_visivel_prancha_template', undefined, { scale: documentationUsability.scaleLabel, sheet: documentationUsability.sheetName })}</div>
                <div>
                  {t('aurion.vesta_rooms_nomeados_sem_nome_template', undefined, { named: documentationUsability.namedRooms.length, total: rooms.length, unnamed: documentationUsability.unnamedRooms })}
                </div>
                <div>
                  {t('aurion.vesta_leitura_da_prancha_vista_s_tecnicas_prancha_s_template', undefined, { views: documentationUsability.readableViews, sheets: documentationUsability.sheetCount })}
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
                    <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.vesta_views_browser')}</div>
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
                              <span className="text-slate-500">{t('aurion.vesta_sem_vistas')}</span>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                    <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.vesta_sheet_browser')}</div>
                    <div className="mt-2 text-xs text-slate-600">
                      <div className="font-medium text-slate-900">{documentationUsability.sheetName}</div>
                      <div className="mt-1">{t('aurion.vesta_prancha_s_gerada_s_template', undefined, { count: documentationUsability.sheetCount })}</div>
                      <div className="mt-1">{t('aurion.vesta_pdf_template_2', undefined, { url: professionalDocumentation.exports?.pdf_url || 'n/a' })}</div>
                      <div className="mt-1">{t('aurion.vesta_json_template_2', undefined, { url: professionalDocumentation.exports?.json_url || 'n/a' })}</div>
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                    <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.vesta_scale_ladder')}</div>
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
                      {t('aurion.vesta_escala_ativa_template', undefined, { scale: documentationUsability.scaleLabel })}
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
                <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-700">{t('aurion.vesta_federacao_e_revisoes')}</h3>
                <p className="mt-1 text-sm text-slate-600">
                  {t('aurion.vesta_publish_manual_do_vesta_para_gerar_revisao_e_a_partir_dela_abrir')}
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
                    t('aurion.vesta_vesta_publicado_manualmente_a_federacao_passa_a_refletir_essa_re')
                  )
                }
                disabled={!projectId || busyAction === 'publish'}
              >
                {busyAction === 'publish' ? t('aurion.merc_publishing') : t('aurion.vesta_publish_vesta')}
              </Button>
              <Button
                type="button"
                variant="outline"
                data-testid="vesta-load-project"
                onClick={() =>
                  void runProjectAction(
                    'load',
                    () => vestaAPI.loadProject(projectId),
                    t('aurion.vesta_carga_vesta_executada_a_partir_do_modelo_central')
                  )
                }
                disabled={!projectId || busyAction === 'load'}
              >
                {busyAction === 'load' ? t('aurion.merc_loading') : t('aurion.vesta_load_vesta')}
              </Button>
              <Button
                type="button"
                variant="outline"
                data-testid="vesta-refresh-federation"
                onClick={() =>
                  void runProjectAction(
                    'federation',
                    () => projectsAPI.getFederation(projectId),
                    t('aurion.vesta_federacao_carregada_manualmente_no_viewer')
                  )
                }
                disabled={!projectId || busyAction === 'federation'}
              >
                {busyAction === 'federation' ? t('aurion.cat_updating') : t('aurion.vesta_atualizar_federacao_manual')}
              </Button>
              <Button
                type="button"
                data-testid="vesta-toggle-federation-view"
                variant={viewerMode === 'federation' ? 'default' : 'outline'}
                onClick={() => setViewerMode((current) => (current === 'federation' ? 'authoring' : 'federation'))}
                disabled={!federation}
              >
                {viewerMode === 'federation' ? t('aurion.vesta_voltar_ao_autoral') : t('aurion.merc_view_federation')}
              </Button>
            </div>

            <div className="mt-3 rounded-lg border border-slate-200 bg-white p-3 text-sm text-slate-700" data-testid="vesta-federation-status">
              <div>{t('aurion.vesta_modo_do_viewer_template', undefined, { mode: viewerMode === 'federation' ? t('aurion.vesta_federado') : t('aurion.vesta_autoral') })}</div>
              <div>{t('aurion.vesta_ultima_revisao_template', undefined, { id: federation?.revision_id ?? revisionHistory.at(-1)?.revision_id ?? 'n/a' })}</div>
              <div>{t('aurion.vesta_timestamp_template', undefined, { value: formatRevisionTimestamp(revisionHistory.at(-1)?.timestamp || revisionHistory.at(-1)?.created_at) })}</div>
              <div>{t('aurion.vesta_elementos_federados_template', undefined, { count: federation?.merged_elements ?? 0 })}</div>
              <div>{t('aurion.vesta_instancias_bim_library_template', undefined, { count: placements.length })}</div>
              <div>{t('aurion.vesta_shared_coordinates_template', undefined, { status: String(federation?.shared_coordinates?.status || 'pending') })}</div>
              <div>{t('aurion.vesta_clashes_abertos_template', undefined, { count: Number(federation?.clash_detection?.open_clashes ?? 0) })}</div>
              <div>{t('aurion.vesta_compliance_vesta_template', undefined, { status: String(federation?.compliance_by_module?.vesta?.compliance_status || 'pending') })}</div>
              <div>{t('aurion.vesta_fluxo_comercial_authoring_em_vesta_publish_manual_mercurio_expor')}</div>
              <div>{t('aurion.vesta_regra_do_produto_viewer_federado_nao_implica_sincronizacao_live')}</div>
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
            <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-700">{t('aurion.vesta_bim_library_picker')}</h3>
            <p className="mt-1 text-sm text-slate-600">
              {t('aurion.vesta_biblioteca_sprint_29_servida_pelo_backend_vesta_e_renderizada_no')}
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
                    {typeof item.lod === 'number' ? <span>{t('aurion.vesta_lod_template', undefined, { lod: item.lod })}</span> : null}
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
                      <div className="mt-1 text-xs text-slate-500">{t('aurion.vesta_ficha_template', undefined, { name: String(selectedAsset.technical_name) })}</div>
                    ) : null}
                    {selectedAsset.manufacturer ? (
                      <div className="mt-1 text-xs text-slate-500">{t('aurion.vesta_fabricante_template', undefined, { name: String(selectedAsset.manufacturer) })}</div>
                    ) : null}
                    <div className="mt-1 text-xs text-slate-500">{t('aurion.vesta_fonte_do_asset_template', undefined, { source: selectedAssetSource })}</div>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {selectedAsset.sinapi_code ? (
                      <span className="rounded-full border border-sky-200 bg-sky-50 px-2 py-1 text-[11px] text-sky-700">
                        {t('aurion.vesta_sinapi_template', undefined, { code: String(selectedAsset.sinapi_code) })}
                      </span>
                    ) : null}
                    {selectedAsset.ifc_class ? (
                      <span className="rounded-full border border-violet-200 bg-violet-50 px-2 py-1 text-[11px] text-violet-700">
                        {t('aurion.vesta_ifc_template', undefined, { code: String(selectedAsset.ifc_class) })}
                      </span>
                    ) : null}
                    {typeof selectedAsset.lod === 'number' ? (
                      <span className="rounded-full border border-blue-200 bg-blue-50 px-2 py-1 text-[11px] text-blue-700">
                        {t('aurion.vesta_lod_template', undefined, { lod: selectedAsset.lod })}
                      </span>
                    ) : null}
                    <span className="rounded-full border border-slate-200 bg-slate-100 px-2 py-1 text-[11px] text-slate-700">
                      {selectedAssetSource}
                    </span>
                  </div>
                </div>

                {selectedAssetProfiles.length ? (
                  <div className="mt-3">
                    <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.catalogpanel_3d_profiles')}</div>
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
                    {t('aurion.vesta_familia_autoral_pronta_use_o_canvas_para_desenhar_posicionar_em')}
                  </div>
                ) : null}

                {selectedAsset.cost_composition?.code ? (
                  <div className="mt-3 rounded-lg border border-slate-100 bg-slate-50 px-3 py-2 text-xs text-slate-600">
                    {t('aurion.vesta_custo_template', undefined, { code: selectedAsset.cost_composition.code })}
                    {selectedAsset.cost_composition.composition_code ? t('aurion.vesta_composicao_template', undefined, { code: selectedAsset.cost_composition.composition_code }) : ''}
                    {selectedAsset.cost_composition.unit ? t('aurion.vesta_unidade_template', undefined, { unit: selectedAsset.cost_composition.unit }) : ''}
                    {selectedAsset.cost_composition.quantity_method ? t('aurion.vesta_metodo_template', undefined, { method: selectedAsset.cost_composition.quantity_method }) : ''}
                    {selectedAsset.cost_composition.confidence ? t('aurion.vesta_confianca_template', undefined, { confidence: selectedAsset.cost_composition.confidence }) : ''}
                  </div>
                ) : null}

                {(selectedAsset.abnt_norms_applicable ?? []).length ? (
                  <div className="mt-3">
                    <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.catalogpanel_abnt_standards')}</div>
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
                  <div className="mt-3 text-xs text-slate-500">{t('aurion.vesta_preview_asset_template', undefined, { path: String(selectedAsset.preview_asset) })}</div>
                ) : null}
                {selectedAsset.technical_spec_path ? (
                  <div className="mt-1 text-xs text-slate-500">{t('aurion.vesta_spec_path_template', undefined, { path: String(selectedAsset.technical_spec_path) })}</div>
                ) : null}
              </div>
            ) : null}

            <div className="mt-3 grid gap-2 lg:grid-cols-5">
              <Input value={placementDraft.x} onChange={(event) => handlePlacementDraftChange('x', event.target.value)} placeholder="X" />
              <Input value={placementDraft.y} onChange={(event) => handlePlacementDraftChange('y', event.target.value)} placeholder="Y" />
              <Input value={placementDraft.z} onChange={(event) => handlePlacementDraftChange('z', event.target.value)} placeholder="Z" />
              <Input value={placementDraft.rotation_deg} onChange={(event) => handlePlacementDraftChange('rotation_deg', event.target.value)} placeholder={t('aurion.vesta_rot')} />
              <Input value={placementDraft.scale} onChange={(event) => handlePlacementDraftChange('scale', event.target.value)} placeholder={t('aurion.scale')} />
            </div>

            <div className="mt-3 flex flex-wrap gap-2">
              <Button
                type="button"
                onClick={handleAddPlacement}
                disabled={!selectedAsset || Boolean(selectedAsset?.authoring_ready) || busyAction === 'library'}
              >
                {busyAction === 'library' ? t('aurion.insp_saving') : t('aurion.vesta_inserir_asset')}
              </Button>
              <Button type="button" variant="outline" onClick={() => void loadPlacements()}>
                {t('aurion.vesta_recarregar_instancias')}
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
                      {t('aurion.vesta_remover')}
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
