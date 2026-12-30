import React from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'
import { useAppStore } from '@/state/appStore'
import { HydraulicModule } from './HydraulicModule'
import { DisciplineWorkspace, type DisciplineResourceConfig } from './shared/DisciplineWorkspace'
import { buildNetunoBrowserSections } from './shared/disciplineBrowserBuilders'
import { numberValue, point3, textValue } from './shared/configHelpers'
import { boxElement, segmentElement } from './shared/scenePrimitives'

function buildResources(): DisciplineResourceConfig[] {
  return [
  {
    key: 'pipes',
    label: t('aurion.netuno_pipes'),
    endpoint: '/netuno/pipes',
    idPrefix: 'PIPE',
    description: t('aurion.netuno_pipes_desc'),
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: t('aurion.field_level'), defaultValue: 'L1' },
      { name: 'start_x', label: 'X1', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'start_y', label: 'Y1', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'start_z', label: 'Z1', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'end_x', label: 'X2', type: 'number', step: '0.1', defaultValue: '4' },
      { name: 'end_y', label: 'Y2', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'end_z', label: 'Z2', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'diameter_mm', label: t('aurion.field_diameter_mm'), type: 'number', step: '1', defaultValue: '32' },
    ],
    buildPayload: (values) => ({
      id: textValue(values, 'id'),
      level_id: textValue(values, 'level_id', 'L1'),
      start: point3(values, 'start', [0, 0, 0]),
      end: point3(values, 'end', [4, 0, 0]),
      diameter_mm: numberValue(values, 'diameter_mm', 32),
      material: 'pvc',
      system: 'cold_water',
      slope_pct: 0,
      source: 'manual',
    }),
    itemSummary: (item) =>
      t('aurion.jupiter_conduit_summary_template', undefined, { level: String(item.level_id), diameter: String(item.diameter_mm), start: String(item.start?.join(', ')), end: String(item.end?.join(', ')) }),
  },
  {
    key: 'reservoirs',
    label: t('aurion.netuno_reservoirs'),
    endpoint: '/netuno/reservoirs',
    idPrefix: 'RES',
    description: t('aurion.netuno_reservoirs_desc'),
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: t('aurion.field_level'), defaultValue: 'L1' },
      { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'capacity_l', label: t('aurion.netuno_field_capacity_l'), type: 'number', step: '10', defaultValue: '1000' },
      { name: 'width_m', label: t('aurion.field_width'), type: 'number', step: '0.1', defaultValue: '1.2' },
      { name: 'depth_m', label: t('aurion.field_depth'), type: 'number', step: '0.1', defaultValue: '1.2' },
      { name: 'height_m', label: t('aurion.field_height'), type: 'number', step: '0.1', defaultValue: '1.5' },
    ],
    buildPayload: (values) => ({
      id: textValue(values, 'id'),
      level_id: textValue(values, 'level_id', 'L1'),
      position: point3(values, 'position', [0, 0, 0]),
      capacity_l: numberValue(values, 'capacity_l', 1000),
      width_m: numberValue(values, 'width_m', 1.2),
      depth_m: numberValue(values, 'depth_m', 1.2),
      height_m: numberValue(values, 'height_m', 1.5),
      material: 'polyethylene',
      kind: 'upper_tank',
    }),
    itemSummary: (item) =>
      t('aurion.netuno_reservoir_summary_template', undefined, { level: String(item.level_id), capacity: String(item.capacity_l), width: String(item.width_m), depth: String(item.depth_m), height: String(item.height_m) }),
  },
  {
    key: 'pumps',
    label: t('aurion.netuno_pumps'),
    endpoint: '/netuno/pumps',
    idPrefix: 'PMP',
    description: t('aurion.netuno_pumps_desc'),
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: t('aurion.field_level'), defaultValue: 'L1' },
      { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'flow_rate_m3h', label: t('aurion.netuno_field_flow'), type: 'number', step: '0.1', defaultValue: '2' },
      { name: 'head_m', label: t('aurion.netuno_field_head_m'), type: 'number', step: '0.1', defaultValue: '12' },
      { name: 'power_kw', label: t('aurion.netuno_field_power_kw'), type: 'number', step: '0.1', defaultValue: '0.75' },
    ],
    buildPayload: (values) => ({
      id: textValue(values, 'id'),
      level_id: textValue(values, 'level_id', 'L1'),
      position: point3(values, 'position', [0, 0, 0]),
      flow_rate_m3h: numberValue(values, 'flow_rate_m3h', 2),
      head_m: numberValue(values, 'head_m', 12),
      power_kw: numberValue(values, 'power_kw', 0.75),
      pump_type: 'centrifugal',
      material: 'cast_iron',
    }),
    itemSummary: (item) =>
      t('aurion.netuno_pump_summary_template', undefined, { level: String(item.level_id), flow: String(item.flow_rate_m3h), power: String(item.power_kw) }),
  },
  {
    key: 'connections',
    label: t('aurion.netuno_connections'),
    endpoint: '/netuno/connections',
    idPrefix: 'CNX',
    description: t('aurion.netuno_connections_desc'),
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'from_type', label: t('aurion.netuno_field_from_type'), defaultValue: 'reservoir' },
      { name: 'from_id', label: t('aurion.netuno_field_from_id') },
      { name: 'to_type', label: t('aurion.netuno_field_to_type'), defaultValue: 'pump' },
      { name: 'to_id', label: t('aurion.netuno_field_to_id') },
      { name: 'system', label: t('aurion.netuno_field_system'), defaultValue: 'cold_water' },
    ],
    buildPayload: (values) => ({
      id: textValue(values, 'id'),
      from_type: textValue(values, 'from_type', 'reservoir'),
      from_id: textValue(values, 'from_id'),
      to_type: textValue(values, 'to_type', 'pump'),
      to_id: textValue(values, 'to_id'),
      system: textValue(values, 'system', 'cold_water'),
      relation: 'supply',
    }),
    itemSummary: (item) =>
      `${item.from_type}:${item.from_id} -> ${item.to_type}:${item.to_id} | ${item.system}`,
  },
  ]
}

function metrics(summary: any, itemsByResource: Record<string, any[]>) {
  const counts = summary?.counts ?? {}
  const quantities = summary?.quantities ?? {}
  return [
    { label: t('aurion.netuno_tubes'), value: String(counts.pipes ?? itemsByResource.pipes?.length ?? 0) },
    { label: t('aurion.netuno_reservoirs'), value: String(counts.reservoirs ?? itemsByResource.reservoirs?.length ?? 0) },
    { label: t('aurion.netuno_pumps'), value: String(counts.pumps ?? itemsByResource.pumps?.length ?? 0) },
    { label: t('aurion.field_length'), value: `${Number(quantities.pipe_length_m ?? 0).toFixed(2)} m` },
    { label: t('aurion.netuno_capacity'), value: `${Number(quantities.reservoir_capacity_l ?? 0).toFixed(0)} L` },
  ]
}

function buildScene(itemsByResource: Record<string, any[]>) {
  const pipes = itemsByResource.pipes ?? []
  const reservoirs = itemsByResource.reservoirs ?? []
  const pumps = itemsByResource.pumps ?? []

  const elements = [
    ...pipes.map((item) =>
      segmentElement(
        String(item.id),
        'pipe',
        item.start,
        item.end,
        Math.max(0.05, Number(item.diameter_mm ?? 32) / 1000),
        Math.max(0.05, Number(item.diameter_mm ?? 32) / 1000),
        item
      )
    ),
    ...reservoirs.map((item) =>
      boxElement(
        String(item.id),
        'reservoir',
        [
          Number(item.position?.[0] ?? 0),
          Number(item.position?.[1] ?? 0),
          Number(item.position?.[2] ?? 0) + Number(item.height_m ?? 1.5) * 0.5,
        ],
        [Number(item.width_m ?? 1.2), Number(item.depth_m ?? 1.2), Number(item.height_m ?? 1.5)],
        0,
        item
      )
    ),
    ...pumps.map((item) =>
      boxElement(
        String(item.id),
        'pump',
        [
          Number(item.position?.[0] ?? 0),
          Number(item.position?.[1] ?? 0),
          Number(item.position?.[2] ?? 0) + 0.2,
        ],
        [0.6, 0.6, 0.4],
        0,
        item
      )
    ),
  ]

  return { elements, totalElements: elements.length }
}

const LegacyNetunoWorkspace: React.FC = () => {
  useI18nTick() // re-render ao trocar idioma/país
  return (
  <DisciplineWorkspace
    title="Netuno"
    subtitle={t('aurion.netuno_subtitle')}
    summaryEndpoint="/netuno/hydraulic/summary"
    uiMode="minimal"
    resources={buildResources()}
    authoringKit={{
      createTools: [t('aurion.netuno_tool_pipe'), t('aurion.netuno_tool_reservoir'), t('aurion.netuno_tool_pump')],
      modifyTools: [t('aurion.netuno_tool_move_segment'), t('aurion.netuno_tool_adjust_diameter'), t('aurion.netuno_tool_reorient_network')],
      analyzeTools: [t('aurion.netuno_tool_pressure'), t('aurion.slope'), t('aurion.warnings')],
      defaultMode: t('aurion.netuno_default_mode'),
      spatialEditingHint: t('aurion.netuno_hint'),
    }}
    buildScene={buildScene}
    getMetrics={metrics}
    getBrowserSections={({ summaryPayload, itemsByResource }) =>
      buildNetunoBrowserSections(summaryPayload, itemsByResource)
    }
  />
  )
}

export const NetunoModule: React.FC = () => {
  const currentProject = useAppStore((state) => state.currentProject)
  if (currentProject?.id) {
    return <HydraulicModule />
  }
  return <LegacyNetunoWorkspace />
}
