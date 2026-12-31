import React from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'
import { Button, Input } from '@/components/ui'
import type { EngineAnalysisHighlight, RevisionElementUpdatePayload } from '@/api/disciplineEngines'

interface ElementInspectorPanelProps {
  element: any | null
  analysisHighlight?: EngineAnalysisHighlight | null
  saving?: boolean
  onSave?: (payload: RevisionElementUpdatePayload) => void | Promise<void>
  saveLabel?: string
  readOnlyMessage?: string
  emptyStateMessage?: string
}

type ParameterKinds = Record<string, 'text' | 'number'>
type InspectorKind = 'wall' | 'door' | 'window' | 'slab' | 'roof' | 'stair' | 'ramp' | 'unknown'

interface ParametricField {
  key: string
  label: string
  type: 'number' | 'text'
  step?: string
  placeholder?: string
  testId?: string
}

interface DraftState {
  kind: InspectorKind
  mode: 'none' | 'point' | 'segment'
  position: [string, string, string]
  start: [string, string, string]
  end: [string, string, string]
  dimensions: [string, string, string]
  hasDimensions: boolean
  parameters: Record<string, string>
  parameterKinds: ParameterKinds
  parametricValues: Record<string, string>
}

const IGNORED_PARAMETER_KEYS = new Set([
  'id',
  'project_id',
  'revision_id',
  'discipline',
  'shared_element_id',
  'source_module',
  'source_type',
  'source_ref',
  'catalog',
  'catalog_item_id',
  'item_id',
  'family_id',
  'manufacturer',
  'product_line',
  'marketplace_ready',
  'ifc_class',
  'sinapi_code',
  'architecture_element_id',
  'circuit_id',
  'network_id',
  'network_type',
  'hydraulic_hook_id',
  'electrical_hook_id',
  'support_zone',
  'lighting_hook_group',
  'drainage_hook_id',
  'space_id',
  'room_id',
  'collision_count',
  'spectator_support',
  'updated_at',
  'position',
  'origin',
  'start',
  'end',
  'path_start',
  'path_end',
  'dimensions',
  'width_m',
  'depth_m',
  'height_m',
  'length_m',
  'thickness_m',
  'level_id',
  'base_level_id',
  'top_level_id',
  'wall_id',
  'host_id',
  'host_type',
  'offset_m',
  'sill_m',
  'material',
  'slope_ratio',
  'slope_percent',
  'slope_deg',
  'rise_m',
  'run_m',
  'height_offset_m',
  'eave_overhang_m',
  'ridge_axis',
  'pitch_deg',
  'ridge_line',
  'ridge_length_m',
  'span_m',
  'footprint_area_m2',
  'roof_solver_status',
  'roof_solver_mode',
  'base_elevation_m',
  'top_elevation_m',
  'level_integration_status',
  'accessibility_status',
  'riser_m',
  'tread_m',
  'steps',
  'rotation_deg',
  'x1',
  'y1',
  'x2',
  'y2',
  'x',
  'y',
  'wall_cut',
  'frame_m',
])

function safeNumber(value: unknown, fallback = 0): number {
  const numeric = Number(value)
  return Number.isFinite(numeric) ? numeric : fallback
}

function toTriple(value: unknown, fallback: [number, number, number] = [0, 0, 0]): [number, number, number] {
  const source = Array.isArray(value) ? value : fallback
  return [
    safeNumber(source[0], fallback[0]),
    safeNumber(source[1], fallback[1]),
    safeNumber(source[2], fallback[2]),
  ]
}

function toDraftTriple(value: [number, number, number]): [string, string, string] {
  return [String(value[0]), String(value[1]), String(value[2])]
}

function formatNumber(value: unknown, fallback = 0): string {
  const numeric = safeNumber(value, fallback)
  return Number.isInteger(numeric) ? String(numeric) : String(Number(numeric.toFixed(6)))
}

function parseNumberValue(value: string): number | null {
  const trimmed = value.trim()
  if (!trimmed || trimmed === '-' || trimmed === '.' || trimmed === '-.') {
    return null
  }
  const parsed = Number(trimmed)
  return Number.isFinite(parsed) ? parsed : null
}

function parseTriple(values: [string, string, string]): [number, number, number] | null {
  const parsed = values.map((value) => parseNumberValue(value))
  if (parsed.some((value) => value == null)) {
    return null
  }
  return [parsed[0] as number, parsed[1] as number, parsed[2] as number]
}

function infoEntries(entries: Array<[string, unknown]>): Array<[string, string]> {
  return entries
    .map(([label, value]) => [label, Array.isArray(value) ? value.join(', ') : String(value ?? '').trim()] as [string, string])
    .filter(([, value]) => Boolean(value))
}

function toRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === 'object' && !Array.isArray(value) ? (value as Record<string, unknown>) : null
}

function stringList(value: unknown): string[] {
  if (!Array.isArray(value)) {
    return []
  }
  return value.map((entry) => String(entry ?? '').trim()).filter(Boolean)
}

function firstText(...values: unknown[]): string {
  for (const value of values) {
    const text = String(value ?? '').trim()
    if (text) {
      return text
    }
  }
  return ''
}

function technicalEntries(record: Record<string, unknown> | null | undefined): Array<[string, string]> {
  if (!record) {
    return []
  }
  return Object.entries(record)
    .filter(([, value]) => value !== undefined && value !== null && value !== '')
    .slice(0, 6)
    .map(([key, value]) => [key, Array.isArray(value) ? value.join(', ') : String(value)])
}

function formatInspectorLabel(value: unknown): string {
  const normalized = String(value ?? '')
    .split(/[_-]+/)
    .filter(Boolean)
    .map((chunk) => chunk.charAt(0).toUpperCase() + chunk.slice(1))
    .join(' ')

  return normalized || t('aurion.element')
}

function resolveElementState(analysisHighlight?: EngineAnalysisHighlight | null) {
  if (
    analysisHighlight?.severity === 'high' ||
    analysisHighlight?.status === 'error' ||
    analysisHighlight?.status === 'warning'
  ) {
    return {
      label: 'conflito',
      classes: 'border-rose-200 bg-rose-50 text-rose-700',
    }
  }

  if (analysisHighlight?.severity === 'medium') {
    return {
      label: 'atencao',
      classes: 'border-amber-200 bg-amber-50 text-amber-700',
    }
  }

  return {
    label: 'valido',
    classes: 'border-emerald-200 bg-emerald-50 text-emerald-700',
  }
}

function resolveInspectorKind(element: any, properties: Record<string, unknown>): InspectorKind {
  const raw = String(element?.type || properties.type || '').toLowerCase()
  if (raw.includes('wall')) return 'wall'
  if (raw.includes('door')) return 'door'
  if (raw.includes('window')) return 'window'
  if (raw.includes('slab')) return 'slab'
  if (raw.includes('roof')) return 'roof'
  if (raw.includes('stair')) return 'stair'
  if (raw.includes('ramp')) return 'ramp'
  return 'unknown'
}

function resolveWallSegment(
  element: any,
  properties: Record<string, unknown>
): { start: [number, number, number]; end: [number, number, number]; length: number } {
  const x1 = Number(properties.x1)
  const y1 = Number(properties.y1)
  const x2 = Number(properties.x2)
  const y2 = Number(properties.y2)
  if ([x1, y1, x2, y2].every((value) => Number.isFinite(value))) {
    const length = Math.hypot(x2 - x1, y2 - y1)
    return {
      start: [x1, y1, 0],
      end: [x2, y2, 0],
      length,
    }
  }

  const position = toTriple(element?.geometry?.position)
  const scale = toTriple(element?.geometry?.scale, [1, 0.15, 2.8])
  const rotation = toTriple(element?.geometry?.rotation)
  const halfLength = Math.max(0.05, scale[0]) * 0.5
  const dx = Math.cos(rotation[2]) * halfLength
  const dy = Math.sin(rotation[2]) * halfLength
  return {
    start: [position[0] - dx, position[1] - dy, 0],
    end: [position[0] + dx, position[1] + dy, 0],
    length: Math.max(0.05, scale[0]),
  }
}

function parametricFieldsFor(kind: InspectorKind): ParametricField[] {
  if (kind === 'wall') {
    return [
      { key: 'length', label: t('aurion.field_length'), type: 'number', step: '0.01', testId: 'inspector-param-wall-length' },
      { key: 'height_m', label: t('aurion.field_height'), type: 'number', step: '0.01', testId: 'inspector-param-wall-height' },
      { key: 'thickness_m', label: t('aurion.insp_thickness'), type: 'number', step: '0.01', testId: 'inspector-param-wall-thickness' },
      { key: 'base_level', label: t('aurion.insp_base_level'), type: 'text', placeholder: 'L1', testId: 'inspector-param-wall-base-level' },
    ]
  }
  if (kind === 'door' || kind === 'window') {
    return [
      { key: 'width_m', label: t('aurion.field_width'), type: 'number', step: '0.01', testId: 'inspector-param-opening-width' },
      { key: 'height_m', label: t('aurion.field_height'), type: 'number', step: '0.01', testId: 'inspector-param-opening-height' },
      { key: 'sill_m', label: t('aurion.insp_sill'), type: 'number', step: '0.01', testId: 'inspector-param-opening-sill-height' },
      { key: 'host_wall_id', label: t('aurion.insp_host_wall'), type: 'text', placeholder: 'W_...', testId: 'inspector-param-opening-host-wall' },
      { key: 'offset_m', label: t('aurion.insp_wall_offset'), type: 'number', step: '0.01', testId: 'inspector-param-opening-offset' },
    ]
  }
  if (kind === 'slab') {
    return [
      { key: 'thickness_m', label: t('aurion.insp_thickness'), type: 'number', step: '0.01', testId: 'inspector-param-slab-thickness' },
      { key: 'material', label: t('aurion.material'), type: 'text', testId: 'inspector-param-slab-material' },
    ]
  }
  if (kind === 'roof') {
    return [
      { key: 'height_m', label: t('aurion.insp_base_height'), type: 'number', step: '0.01', testId: 'inspector-param-roof-height' },
      { key: 'slope_ratio', label: t('aurion.insp_slope'), type: 'number', step: '0.01', testId: 'inspector-param-roof-slope' },
      { key: 'height_offset_m', label: t('aurion.insp_height_offset'), type: 'number', step: '0.01', testId: 'inspector-param-roof-height-offset' },
      { key: 'ridge_axis', label: t('aurion.insp_ridge_axis'), type: 'text', placeholder: 'x | y', testId: 'inspector-param-roof-ridge-axis' },
      { key: 'eave_overhang_m', label: t('aurion.insp_eave'), type: 'number', step: '0.01', testId: 'inspector-param-roof-overhang' },
    ]
  }
  if (kind === 'stair') {
    return [
      { key: 'width_m', label: t('aurion.field_width'), type: 'number', step: '0.01', testId: 'inspector-param-stair-width' },
      { key: 'riser_m', label: t('aurion.insp_riser'), type: 'number', step: '0.001', testId: 'inspector-param-stair-riser' },
      { key: 'tread_m', label: t('aurion.editor_floor'), type: 'number', step: '0.001', testId: 'inspector-param-stair-tread' },
      { key: 'steps', label: t('aurion.insp_steps'), type: 'number', step: '1', testId: 'inspector-param-stair-steps' },
      { key: 'rotation_deg', label: t('aurion.stad_rotation_plain'), type: 'number', step: '1', testId: 'inspector-param-stair-rotation' },
    ]
  }
  if (kind === 'ramp') {
    return [
      { key: 'width_m', label: t('aurion.field_width'), type: 'number', step: '0.01', testId: 'inspector-param-ramp-width' },
      { key: 'rise_m', label: t('aurion.insp_level_difference'), type: 'number', step: '0.01', testId: 'inspector-param-ramp-rise' },
      { key: 'run_m', label: t('aurion.insp_development'), type: 'number', step: '0.01', testId: 'inspector-param-ramp-run' },
      { key: 'slope_ratio', label: t('aurion.insp_slope'), type: 'number', step: '0.001', testId: 'inspector-param-ramp-slope' },
      { key: 'base_level_id', label: t('aurion.insp_base_level'), type: 'text', placeholder: 'L1', testId: 'inspector-param-ramp-base-level' },
      { key: 'top_level_id', label: t('aurion.insp_top_level'), type: 'text', placeholder: 'L2', testId: 'inspector-param-ramp-top-level' },
    ]
  }
  return []
}

function deriveParametricValues(
  kind: InspectorKind,
  element: any,
  properties: Record<string, unknown>
): Record<string, string> {
  if (kind === 'wall') {
    const segment = resolveWallSegment(element, properties)
    return {
      length: formatNumber(segment.length, 1),
      height_m: formatNumber(properties.height_m, safeNumber(element?.geometry?.scale?.[2], 2.8)),
      thickness_m: formatNumber(properties.thickness_m, safeNumber(element?.geometry?.scale?.[1], 0.15)),
      base_level: String(properties.level_id || 'L1'),
    }
  }

  if (kind === 'door' || kind === 'window') {
    return {
      width_m: formatNumber(properties.width_m, safeNumber(element?.geometry?.scale?.[0], kind === 'door' ? 0.9 : 1.2)),
      height_m: formatNumber(properties.height_m, safeNumber(element?.geometry?.scale?.[2], kind === 'door' ? 2.1 : 1)),
      sill_m: formatNumber(properties.sill_m, kind === 'door' ? 0 : 1.1),
      host_wall_id: String(properties.wall_id || properties.host_id || ''),
      offset_m: formatNumber(properties.offset_m, kind === 'door' ? 1 : 1.2),
    }
  }

  if (kind === 'slab') {
    return {
      thickness_m: formatNumber(properties.thickness_m, safeNumber(element?.geometry?.scale?.[2], 0.12)),
      material: String(properties.material || 'Concrete'),
    }
  }

  if (kind === 'roof') {
    return {
      height_m: formatNumber(properties.height_m, 1.2),
      slope_ratio: formatNumber(properties.slope_ratio, 0.15),
      height_offset_m: formatNumber(properties.height_offset_m, 0),
      ridge_axis: String(properties.ridge_axis || 'x'),
      eave_overhang_m: formatNumber(properties.eave_overhang_m, 0),
    }
  }

  if (kind === 'stair') {
    return {
      width_m: formatNumber(properties.width_m, safeNumber(element?.geometry?.scale?.[1], 1.2)),
      riser_m: formatNumber(properties.riser_m, 0.175),
      tread_m: formatNumber(properties.tread_m, 0.28),
      steps: formatNumber(properties.steps, 16),
      rotation_deg: formatNumber(properties.rotation_deg, 0),
    }
  }

  if (kind === 'ramp') {
    const start = Array.isArray(properties.path_start) ? properties.path_start : [0, 0]
    const end = Array.isArray(properties.path_end) ? properties.path_end : [4, 0]
    const fallbackRun = Math.hypot(
      safeNumber(end[0], 4) - safeNumber(start[0], 0),
      safeNumber(end[1], 0) - safeNumber(start[1], 0)
    )
    return {
      width_m: formatNumber(properties.width_m, safeNumber(element?.geometry?.scale?.[1], 1.2)),
      rise_m: formatNumber(properties.rise_m, 0.75),
      run_m: formatNumber(properties.run_m, fallbackRun || 4),
      slope_ratio: formatNumber(properties.slope_ratio, 0.15),
      base_level_id: String(properties.base_level_id || 'L1'),
      top_level_id: String(properties.top_level_id || ''),
    }
  }

  return {}
}

function deriveDraft(element: any | null): DraftState {
  if (!element) {
    return {
      kind: 'unknown',
      mode: 'none',
      position: ['0', '0', '0'],
      start: ['0', '0', '0'],
      end: ['0', '0', '0'],
      dimensions: ['1', '1', '1'],
      hasDimensions: false,
      parameters: {},
      parameterKinds: {},
      parametricValues: {},
    }
  }

  const properties = element?.properties && typeof element.properties === 'object' ? element.properties : {}
  const kind = resolveInspectorKind(element, properties)
  const start = properties.path_start ?? properties.start
  const end = properties.path_end ?? properties.end
  const position = properties.position ?? properties.origin ?? element?.geometry?.position

  let dimensions: [number, number, number] = [1, 1, 1]
  let hasDimensions = false
  if (Array.isArray(properties.dimensions)) {
    dimensions = toTriple(properties.dimensions, [1.2, 0.8, 0.9])
    hasDimensions = true
  } else if (
    properties.width_m !== undefined ||
    properties.depth_m !== undefined ||
    properties.height_m !== undefined
  ) {
    dimensions = [
      safeNumber(properties.width_m, 1),
      safeNumber(properties.depth_m, safeNumber(properties.width_m, 1)),
      safeNumber(properties.height_m, safeNumber(properties.width_m, 1)),
    ]
    hasDimensions = true
  } else if (properties.thickness_m !== undefined && properties.height_m !== undefined) {
    dimensions = [
      safeNumber(element?.geometry?.scale?.[0], 1),
      safeNumber(properties.thickness_m, 0.15),
      safeNumber(properties.height_m, 2.8),
    ]
    hasDimensions = true
  }

  const parameters: Record<string, string> = {}
  const parameterKinds: ParameterKinds = {}
  Object.entries(properties).forEach(([key, value]) => {
    if (IGNORED_PARAMETER_KEYS.has(key)) {
      return
    }
    if (typeof value !== 'string' && typeof value !== 'number') {
      return
    }
    parameters[key] = String(value)
    parameterKinds[key] = typeof value === 'number' ? 'number' : 'text'
  })

  const inferredSegment = kind === 'wall' ? resolveWallSegment(element, properties) : null

  return {
    kind,
    mode: inferredSegment ? 'segment' : Array.isArray(start) && Array.isArray(end) ? 'segment' : 'point',
    position: toDraftTriple(toTriple(position)),
    start: toDraftTriple(inferredSegment?.start ?? toTriple(start)),
    end: toDraftTriple(inferredSegment?.end ?? toTriple(end)),
    dimensions: toDraftTriple(dimensions),
    hasDimensions,
    parameters,
    parameterKinds,
    parametricValues: deriveParametricValues(kind, element, properties),
  }
}

function buildPayload(element: any, draft: DraftState): RevisionElementUpdatePayload | null {
  if (!element) {
    return null
  }

  const properties = element?.properties && typeof element.properties === 'object' ? element.properties : {}
  const discipline = String(element?.discipline || properties.discipline || '')
  const payload: RevisionElementUpdatePayload = {
    element_id: String(element.id),
    discipline,
  }

  if (draft.kind === 'wall') {
    const length = parseNumberValue(draft.parametricValues.length)
    const height = parseNumberValue(draft.parametricValues.height_m)
    const thickness = parseNumberValue(draft.parametricValues.thickness_m)
    if (length == null || height == null || thickness == null) {
      return null
    }
    const start = parseTriple(draft.start)
    const end = parseTriple(draft.end)
    if (!start || !end) {
      return null
    }
    const dx = end[0] - start[0]
    const dy = end[1] - start[1]
    const currentLength = Math.hypot(dx, dy)
    const ux = currentLength > 0.000001 ? dx / currentLength : 1
    const uy = currentLength > 0.000001 ? dy / currentLength : 0
    const center: [number, number, number] = [
      (start[0] + end[0]) * 0.5,
      (start[1] + end[1]) * 0.5,
      (start[2] + end[2]) * 0.5,
    ]
    payload.start = [
      Number((center[0] - ux * length * 0.5).toFixed(6)),
      Number((center[1] - uy * length * 0.5).toFixed(6)),
      start[2],
    ]
    payload.end = [
      Number((center[0] + ux * length * 0.5).toFixed(6)),
      Number((center[1] + uy * length * 0.5).toFixed(6)),
      end[2],
    ]
    payload.parameters = {
      height_m: height,
      thickness_m: thickness,
      level_id: draft.parametricValues.base_level.trim() || String(properties.level_id || 'L1'),
      material: String(properties.material || 'Generic'),
    }
    return payload
  }

  if (draft.kind === 'door' || draft.kind === 'window') {
    const width = parseNumberValue(draft.parametricValues.width_m)
    const height = parseNumberValue(draft.parametricValues.height_m)
    const sill = parseNumberValue(draft.parametricValues.sill_m)
    const offset = parseNumberValue(draft.parametricValues.offset_m)
    const hostWallId = draft.parametricValues.host_wall_id.trim()
    if (width == null || height == null || sill == null || offset == null || !hostWallId) {
      return null
    }
    payload.dimensions = [
      width,
      safeNumber(properties.thickness_m, draft.kind === 'door' ? 0.04 : 0.04),
      height,
    ]
    payload.parameters = {
      width_m: width,
      height_m: height,
      sill_m: sill,
      offset_m: offset,
      wall_id: hostWallId,
      host_id: hostWallId,
      host_type: 'wall',
    }
    return payload
  }

  if (draft.kind === 'slab') {
    const thickness = parseNumberValue(draft.parametricValues.thickness_m)
    if (thickness == null) {
      return null
    }
    payload.parameters = {
      thickness_m: thickness,
      material: draft.parametricValues.material.trim() || String(properties.material || 'Concrete'),
    }
    return payload
  }

  if (draft.kind === 'roof') {
    const height = parseNumberValue(draft.parametricValues.height_m)
    const slopeRatio = parseNumberValue(draft.parametricValues.slope_ratio)
    const heightOffset = parseNumberValue(draft.parametricValues.height_offset_m)
    const overhang = parseNumberValue(draft.parametricValues.eave_overhang_m)
    const ridgeAxis = draft.parametricValues.ridge_axis.trim().toLowerCase()
    if (height == null || slopeRatio == null || heightOffset == null || overhang == null) {
      return null
    }
    payload.parameters = {
      height_m: height,
      slope_ratio: slopeRatio,
      height_offset_m: heightOffset,
      ridge_axis: ridgeAxis === 'y' ? 'y' : 'x',
      eave_overhang_m: overhang,
    }
    return payload
  }

  if (draft.kind === 'stair') {
    const width = parseNumberValue(draft.parametricValues.width_m)
    const riser = parseNumberValue(draft.parametricValues.riser_m)
    const tread = parseNumberValue(draft.parametricValues.tread_m)
    const steps = parseNumberValue(draft.parametricValues.steps)
    const rotation = parseNumberValue(draft.parametricValues.rotation_deg)
    if (width == null || riser == null || tread == null || steps == null || rotation == null) {
      return null
    }
    payload.parameters = {
      width_m: width,
      riser_m: riser,
      tread_m: tread,
      steps,
      rotation_deg: rotation,
    }
    return payload
  }

  if (draft.kind === 'ramp') {
    const width = parseNumberValue(draft.parametricValues.width_m)
    const rise = parseNumberValue(draft.parametricValues.rise_m)
    const run = parseNumberValue(draft.parametricValues.run_m)
    const slopeRatio = parseNumberValue(draft.parametricValues.slope_ratio)
    const start = parseTriple(draft.start)
    const end = parseTriple(draft.end)
    if (!start || !end || width == null || rise == null || run == null || slopeRatio == null) {
      return null
    }
    payload.start = start
    payload.end = end
    payload.parameters = {
      width_m: width,
      rise_m: rise,
      run_m: run,
      slope_ratio: slopeRatio,
      base_level_id: draft.parametricValues.base_level_id.trim() || String(properties.base_level_id || 'L1'),
      top_level_id: draft.parametricValues.top_level_id.trim() || String(properties.top_level_id || ''),
    }
    return payload
  }

  payload.position = draft.mode === 'point' ? parseTriple(draft.position) ?? undefined : undefined
  payload.start = draft.mode === 'segment' ? parseTriple(draft.start) ?? undefined : undefined
  payload.end = draft.mode === 'segment' ? parseTriple(draft.end) ?? undefined : undefined
  payload.dimensions = draft.hasDimensions ? parseTriple(draft.dimensions) ?? undefined : undefined
  payload.parameters = Object.fromEntries(
    Object.entries(draft.parameters).map(([key, value]) => [
      key,
      draft.parameterKinds[key] === 'number' ? Number(value || 0) : value,
    ])
  )
  return payload
}

function buildElementSignature(element: any | null): string {
  if (!element) {
    return 'empty'
  }

  try {
    return JSON.stringify({
      id: element.id ?? '',
      type: element.type ?? '',
      discipline: element.discipline ?? '',
      position: element.position ?? null,
      scale: element.scale ?? null,
      rotation: element.rotation ?? null,
      properties: element.properties ?? null,
    })
  } catch {
    return String(element?.id || 'unknown')
  }
}

export const ElementInspectorPanel: React.FC<ElementInspectorPanelProps> = ({
  element,
  analysisHighlight,
  saving = false,
  onSave,
  saveLabel = t('aurion.insp_update_element'),
  readOnlyMessage = '',
  emptyStateMessage = t('aurion.insp_select_an_element_in_the_viewer_to'),
}) => {
  const i18nTick = useI18nTick() // re-render ao trocar idioma/país
  const [draft, setDraft] = React.useState<DraftState>(() => deriveDraft(element))
  const [dirty, setDirty] = React.useState(false)
  const lastAppliedSignatureRef = React.useRef<string | null>(null)
  const elementSignature = React.useMemo(() => buildElementSignature(element), [element])

  React.useEffect(() => {
    if (dirty || saving) {
      return
    }
    const nextDraft = deriveDraft(element)
    setDraft(nextDraft)
    setDirty(false)
    lastAppliedSignatureRef.current = null
  }, [dirty, element, elementSignature, saving])

  const properties = element?.properties && typeof element.properties === 'object' ? element.properties : {}
  const catalogReference = toRecord(properties.catalog)
  const catalogMaterialProfile = toRecord(catalogReference?.material_profile)
  const catalogCostComposition = toRecord(catalogReference?.cost_composition)
  const catalogDimensions = toRecord(catalogReference?.dimensions)
  const catalogPerformance = toRecord(catalogReference?.performance_fields)
  const catalogMaintenance = toRecord(catalogReference?.maintenance_data)
  const abntNorms = stringList(catalogReference?.abnt_norms_applicable)
  const ruleTags = stringList(catalogReference?.rules_applicable)
  const discipline = String(element?.discipline || properties.discipline || '')
  const elementType = String(element?.type || properties.type || 'element')
  const elementLabel = formatInspectorLabel(
    properties.display_name || element?.name || properties.family_name || properties.category || elementType
  )
  const parametricFields = React.useMemo(() => parametricFieldsFor(draft.kind), [draft.kind, i18nTick])
  const payload = React.useMemo(() => buildPayload(element, draft), [draft, element])
  const payloadSignature = React.useMemo(() => (payload ? JSON.stringify(payload) : null), [payload])

  const submitDraft = React.useCallback(
    async (force = false) => {
      if (!onSave || !payload || !payloadSignature) {
        return
      }
      if (!force && !dirty) {
        return
      }
      if (!force && payloadSignature === lastAppliedSignatureRef.current) {
        return
      }
      await onSave(payload)
      lastAppliedSignatureRef.current = payloadSignature
      setDirty(false)
    },
    [dirty, onSave, payload, payloadSignature]
  )

  React.useEffect(() => {
    if (!onSave || !dirty || saving || draft.kind === 'unknown' || !payloadSignature) {
      return
    }
    const timeoutId = window.setTimeout(() => {
      void submitDraft(false)
    }, 380)
    return () => window.clearTimeout(timeoutId)
  }, [dirty, draft.kind, onSave, payloadSignature, saving, submitDraft])

  if (!element) {
    return (
      <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-sm text-slate-500">
        {emptyStateMessage}
      </div>
    )
  }

  const stateBadge = resolveElementState(analysisHighlight)
  const trustMessage = analysisHighlight?.message || t('aurion.insp_make_the_necessary_changes_below')

  const selectionEntries = infoEntries([
    [t('aurion.discipline'), discipline || t('aurion.pipeline_na')],
    [t('aurion.type'), elementType],
    [t('aurion.family'), firstText(properties.family_id, catalogReference?.family_id)],
    [t('aurion.insp_family_type'), firstText(properties.family_type, catalogReference?.family_type)],
    [t('aurion.category'), firstText(properties.category, catalogReference?.category)],
    [t('aurion.field_level'), properties.level_id || properties.base_level_id],
    [t('aurion.sbd_host'), properties.host_id || properties.wall_id],
    [t('aurion.netuno_field_system'), properties.system || properties.network_type || properties.circuit_id],
    [t('aurion.material'), properties.material],
    [t('aurion.ifc'), firstText(properties.ifc_class, catalogReference?.ifc_class)],
    [t('aurion.merc_shared'), properties.shared_element_id],
  ])
  const classificationEntries = infoEntries([
    [t('aurion.insp_manufacturer'), catalogReference?.manufacturer],
    [t('aurion.insp_line'), catalogReference?.product_line],
    [t('verilastro.risk_class'), catalogReference?.performance_class],
    [t('aurion.sinapi'), firstText(properties.sinapi_code, catalogReference?.sinapi_code)],
    [t('aurion.insp_composition'), firstText(catalogCostComposition?.code, catalogCostComposition?.composition_code)],
    [t('aurion.insp_unit'), catalogCostComposition?.unit],
  ])
  const materialEntries = infoEntries([
    [t('aurion.insp_profile'), firstText(catalogMaterialProfile?.label, catalogMaterialProfile?.material_id, properties.material)],
    [t('aurion.finishes'), catalogMaterialProfile?.finish],
    [t('aurion.insp_base_color'), catalogMaterialProfile?.base_color],
  ])
  const dimensionEntries = infoEntries([
    [t('aurion.field_width'), firstText(properties.width_m, catalogDimensions?.width)],
    [t('aurion.field_height'), firstText(properties.height_m, catalogDimensions?.height)],
    [t('aurion.field_depth'), firstText(properties.depth_m, catalogDimensions?.depth)],
    [t('aurion.insp_thickness'), firstText(properties.thickness_m, catalogDimensions?.thickness)],
    [t('aurion.nai_diameter_plain'), catalogDimensions?.diameter],
  ])
  const performanceEntries = [
    ...technicalEntries(catalogPerformance),
    ...technicalEntries(catalogMaintenance),
  ].slice(0, 6)

  const wallSegment = draft.kind === 'wall' ? resolveWallSegment(element, properties) : null

  const updateTripleField = (
    section: 'position' | 'start' | 'end' | 'dimensions',
    index: number,
    value: string
  ) => {
    setDraft((current) => {
      const next = [...current[section]] as [string, string, string]
      next[index] = value
      return { ...current, [section]: next }
    })
    setDirty(true)
  }

  const updateParameterField = (key: string, value: string) => {
    setDraft((current) => ({
      ...current,
      parameters: {
        ...current.parameters,
        [key]: value,
      },
    }))
    setDirty(true)
  }

  const updateParametricField = (key: string, value: string) => {
    setDraft((current) => {
      const nextValues = {
        ...current.parametricValues,
        [key]: value,
      }
      if (current.kind === 'ramp') {
        const run = parseNumberValue(key === 'run_m' ? value : nextValues.run_m)
        const rise = parseNumberValue(key === 'rise_m' ? value : nextValues.rise_m)
        const slope = parseNumberValue(key === 'slope_ratio' ? value : nextValues.slope_ratio)
        if (key === 'slope_ratio' && run != null && slope != null) {
          nextValues.rise_m = formatNumber(run * slope, 0)
        } else if (key === 'rise_m' && run != null && rise != null) {
          nextValues.slope_ratio = formatNumber(run > 0 ? rise / run : 0, 0)
        } else if (key === 'run_m' && run != null && slope != null) {
          nextValues.rise_m = formatNumber(run * slope, 0)
        }
      }
      return {
        ...current,
        parametricValues: nextValues,
      }
    })
    setDirty(true)
  }

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm" data-testid="viewer-element-inspector">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="text-lg font-semibold text-slate-950">{elementLabel}</div>
          <div className="mt-1 text-xs text-slate-500">
            {draft.kind === 'unknown' ? t('aurion.insp_generic_editor') : t('aurion.insp_parametric_editor')}
          </div>
        </div>

        {stateBadge.label !== 'valido' ? (
          <div className="flex flex-wrap gap-2">
            <span
              className={`rounded-full border px-3 py-1 text-xs font-medium ${stateBadge.classes}`}
              data-testid="viewer-element-state-badge"
            >
              {stateBadge.label}
            </span>
          </div>
        ) : null}
      </div>

      <div className="mt-4 rounded-2xl border border-slate-200 bg-slate-50/70 p-4">
        <div className="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-3">{t('aurion.insp_edit_element')}</div>
        <div className="mt-2 text-sm text-slate-600">{trustMessage}</div>

        {parametricFields.length ? (
          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            {parametricFields.map((field) => (
              <label key={field.key} className="block space-y-1">
                <span className="text-xs font-medium uppercase tracking-wide text-slate-500">{field.label}</span>
                <Input
                  type={field.type}
                  step={field.step}
                  placeholder={field.placeholder}
                  data-testid={field.testId}
                  value={draft.parametricValues[field.key] ?? ''}
                  onChange={(event) => updateParametricField(field.key, event.target.value)}
                />
              </label>
            ))}
          </div>
        ) : null}

        {draft.kind === 'wall' && wallSegment ? (
          <div className="mt-4 grid gap-2 sm:grid-cols-3">
            <div className="rounded-xl border border-slate-200 bg-white px-3 py-3">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.minerva_start')}</div>
              <div className="mt-1 text-sm text-slate-700">
                {wallSegment.start[0].toFixed(2)}, {wallSegment.start[1].toFixed(2)}
              </div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white px-3 py-3">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.lares_end')}</div>
              <div className="mt-1 text-sm text-slate-700">
                {wallSegment.end[0].toFixed(2)}, {wallSegment.end[1].toFixed(2)}
              </div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white px-3 py-3">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.insp_current_length')}</div>
              <div className="mt-1 text-sm font-semibold text-slate-900">{wallSegment.length.toFixed(2)} m</div>
            </div>
          </div>
        ) : null}
      </div>

      <div className="mt-4 grid gap-3 xl:grid-cols-3">
        <section className="rounded-2xl border border-slate-200 bg-white p-4">
          <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">{t('aurion.insp_bim_identity')}</div>
          <div className="mt-3 space-y-2 text-sm text-slate-700">
            {selectionEntries.map(([label, value]) => (
              <div key={label} className="flex items-start justify-between gap-3 border-b border-slate-100 pb-2 last:border-b-0 last:pb-0">
                <span className="text-slate-500">{label}</span>
                <span className="text-right text-slate-900">{value}</span>
              </div>
            ))}
          </div>
        </section>

        <section className="rounded-2xl border border-slate-200 bg-white p-4">
          <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">{t('aurion.insp_technical_classification')}</div>
          <div className="mt-3 space-y-2 text-sm text-slate-700">
            {classificationEntries.length ? (
              classificationEntries.map(([label, value]) => (
                <div key={label} className="flex items-start justify-between gap-3 border-b border-slate-100 pb-2 last:border-b-0 last:pb-0">
                  <span className="text-slate-500">{label}</span>
                  <span className="text-right text-slate-900">{value}</span>
                </div>
              ))
            ) : (
              <div className="text-slate-500">{t('aurion.insp_no_additional_data')}</div>
            )}
          </div>
          {abntNorms.length ? (
            <div className="mt-3 flex flex-wrap gap-2">
              {abntNorms.slice(0, 4).map((norm) => (
                <span key={norm} className="rounded-full border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] text-slate-600">
                  {norm}
                </span>
              ))}
            </div>
          ) : null}
          {ruleTags.length ? (
            <div className="mt-2 flex flex-wrap gap-2">
              {ruleTags.slice(0, 3).map((rule) => (
                <span key={rule} className="rounded-full border border-rose-200 bg-rose-50 px-2 py-1 text-[11px] text-rose-700">
                  {rule}
                </span>
              ))}
            </div>
          ) : null}
        </section>

        <section className="rounded-2xl border border-slate-200 bg-white p-4">
          <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">{t('aurion.insp_material_and_performance')}</div>
          <div className="mt-3 space-y-2 text-sm text-slate-700">
            {[...materialEntries, ...dimensionEntries].slice(0, 6).map(([label, value]) => (
              <div key={label} className="flex items-start justify-between gap-3 border-b border-slate-100 pb-2 last:border-b-0 last:pb-0">
                <span className="text-slate-500">{label}</span>
                <span className="text-right text-slate-900">{value}</span>
              </div>
            ))}
            {!materialEntries.length && !dimensionEntries.length ? (
              <div className="text-slate-500">{t('aurion.insp_no_complementary_data')}</div>
            ) : null}
          </div>
          {performanceEntries.length ? (
            <div className="mt-3 grid gap-2 sm:grid-cols-2">
              {performanceEntries.slice(0, 4).map(([label, value], index) => (
                <div key={`${label}_${index}`} className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2">
                  <div className="text-[11px] uppercase tracking-wide text-slate-500">{label}</div>
                  <div className="mt-1 text-sm text-slate-700">{value}</div>
                </div>
              ))}
            </div>
          ) : null}
        </section>
      </div>

      {draft.kind === 'unknown' ? (
        <div className="mt-4 space-y-4">
          <section className="rounded-2xl border border-slate-200 bg-white p-4">
            <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">{t('aurion.insp_positioning')}</div>
            <div className="mt-3 grid gap-3 sm:grid-cols-3">
              {draft.mode === 'segment' ? (
                <>
                  {(['start', 'end'] as const).map((section) =>
                    draft[section].map((value, index) => {
                      const labels = ['X', 'Y', 'Z']
                      const sectionLabel = section === 'start' ? t('aurion.insp_start') : t('aurion.insp_end')
                      return (
                        <label key={`${section}-${index}`} className="block space-y-1">
                          <span className="text-xs font-medium text-slate-500">
                            {sectionLabel} {labels[index]}
                          </span>
                          <Input
                            type="number"
                            step="0.1"
                            value={value}
                            onChange={(event) => updateTripleField(section, index, event.target.value)}
                          />
                        </label>
                      )
                    })
                  )}
                </>
              ) : (
                draft.position.map((value, index) => (
                  <label key={`position-${index}`} className="block space-y-1">
                    <span className="text-xs font-medium text-slate-500">
                      Posição {'XYZ'[index]}
                    </span>
                    <Input
                      type="number"
                      step="0.1"
                      value={value}
                      onChange={(event) => updateTripleField('position', index, event.target.value)}
                    />
                  </label>
                ))
              )}
            </div>

            {draft.hasDimensions ? (
              <div className="mt-4 grid gap-3 sm:grid-cols-3">
                {draft.dimensions.map((value, index) => {
                  const dimLabels = [t('aurion.field_width'), t('aurion.field_depth'), t('aurion.field_height')]
                  return (
                    <label key={`dimension-${index}`} className="block space-y-1">
                      <span className="text-xs font-medium text-slate-500">
                        {dimLabels[index]}
                      </span>
                      <Input
                        type="number"
                        step="0.1"
                        value={value}
                        onChange={(event) => updateTripleField('dimensions', index, event.target.value)}
                      />
                    </label>
                  )
                })}
              </div>
            ) : null}
          </section>

          {Object.keys(draft.parameters).length ? (
            <section className="rounded-2xl border border-slate-200 bg-white p-4">
              <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">{t('aurion.insp_type_parameters')}</div>
              <div className="mt-3 grid gap-3 sm:grid-cols-2">
                {Object.entries(draft.parameters).map(([key, value]) => (
                  <label key={key} className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">{key}</span>
                    <Input
                      type={draft.parameterKinds[key] === 'number' ? 'number' : 'text'}
                      step={draft.parameterKinds[key] === 'number' ? '0.1' : undefined}
                      value={value}
                      onChange={(event) => updateParameterField(key, event.target.value)}
                    />
                  </label>
                ))}
              </div>
            </section>
          ) : null}
        </div>
      ) : null}

      {onSave ? (
        <div className="mt-4 flex flex-wrap items-center gap-2">
          <Button
            type="button"
            data-testid="viewer-element-save"
            onClick={() => void submitDraft(true)}
            disabled={saving || !payload}
          >
            {saving ? t('aurion.insp_saving') : saveLabel}
          </Button>
          {dirty ? (
            <div className="text-xs text-slate-500">{t('aurion.insp_pending_changes')}</div>
          ) : (
            <div className="text-xs text-slate-500">{t('aurion.insp_saved')}</div>
          )}
        </div>
      ) : readOnlyMessage ? (
        <div className="mt-4 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-600">
          {readOnlyMessage}
        </div>
      ) : null}
    </div>
  )
}
