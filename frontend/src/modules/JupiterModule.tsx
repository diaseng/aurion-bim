import React from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'
import { useAppStore } from '@/state/appStore'
import { ElectricalModule } from './ElectricalModule'
import { DisciplineWorkspace, type DisciplineResourceConfig } from './shared/DisciplineWorkspace'
import { buildJupiterBrowserSections } from './shared/disciplineBrowserBuilders'
import { numberValue, point3, textValue } from './shared/configHelpers'
import { boxElement, segmentElement } from './shared/scenePrimitives'

function buildResources(): DisciplineResourceConfig[] {
  return [
  {
    key: 'conduits',
    label: t('aurion.jupiter_conduits'),
    endpoint: '/jupiter/conduits',
    idPrefix: 'CDT',
    description: t('aurion.jupiter_conduits_desc'),
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: t('aurion.field_level'), defaultValue: 'L1' },
      { name: 'start_x', label: 'X1', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'start_y', label: 'Y1', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'start_z', label: 'Z1', type: 'number', step: '0.1', defaultValue: '2.6' },
      { name: 'end_x', label: 'X2', type: 'number', step: '0.1', defaultValue: '3' },
      { name: 'end_y', label: 'Y2', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'end_z', label: 'Z2', type: 'number', step: '0.1', defaultValue: '2.6' },
      { name: 'diameter_mm', label: t('aurion.field_diameter_mm'), type: 'number', step: '1', defaultValue: '25' },
    ],
    buildPayload: (values) => ({
      id: textValue(values, 'id'),
      level_id: textValue(values, 'level_id', 'L1'),
      start: point3(values, 'start', [0, 0, 2.6]),
      end: point3(values, 'end', [3, 0, 2.6]),
      diameter_mm: numberValue(values, 'diameter_mm', 25),
      material: 'pvc',
      circuit: 'C1',
    }),
    itemSummary: (item) =>
      t('aurion.jupiter_conduit_summary_template', undefined, { level: String(item.level_id), diameter: String(item.diameter_mm), start: String(item.start?.join(', ')), end: String(item.end?.join(', ')) }),
  },
  {
    key: 'cables',
    label: t('aurion.jupiter_cables'),
    endpoint: '/jupiter/cables',
    idPrefix: 'CBL',
    description: t('aurion.jupiter_cables_desc'),
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: t('aurion.field_level'), defaultValue: 'L1' },
      { name: 'start_x', label: 'X1', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'start_y', label: 'Y1', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'start_z', label: 'Z1', type: 'number', step: '0.1', defaultValue: '2.6' },
      { name: 'end_x', label: 'X2', type: 'number', step: '0.1', defaultValue: '3' },
      { name: 'end_y', label: 'Y2', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'end_z', label: 'Z2', type: 'number', step: '0.1', defaultValue: '2.6' },
      { name: 'section_mm2', label: t('aurion.jupiter_field_section_mm2'), type: 'number', step: '0.5', defaultValue: '2.5' },
    ],
    buildPayload: (values) => ({
      id: textValue(values, 'id'),
      level_id: textValue(values, 'level_id', 'L1'),
      start: point3(values, 'start', [0, 0, 2.6]),
      end: point3(values, 'end', [3, 0, 2.6]),
      section_mm2: numberValue(values, 'section_mm2', 2.5),
      material: 'copper',
      circuit: 'C1',
    }),
    itemSummary: (item) =>
      t('aurion.jupiter_cable_summary_template', undefined, { level: String(item.level_id), section: String(item.section_mm2), circuit: String(item.circuit) }),
  },
  {
    key: 'panels',
    label: t('aurion.jupiter_panels'),
    endpoint: '/jupiter/panels',
    idPrefix: 'QDG',
    description: t('aurion.jupiter_panels_desc'),
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: t('aurion.field_level'), defaultValue: 'L1' },
      { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '1.5' },
      { name: 'phases', label: t('aurion.phases'), type: 'number', step: '1', defaultValue: '3' },
      { name: 'breakers', label: t('aurion.jupiter_field_breakers'), type: 'number', step: '1', defaultValue: '12' },
      { name: 'voltage_v', label: t('aurion.jupiter_field_voltage'), type: 'number', step: '1', defaultValue: '220' },
    ],
    buildPayload: (values) => ({
      id: textValue(values, 'id'),
      level_id: textValue(values, 'level_id', 'L1'),
      position: point3(values, 'position', [0, 0, 1.5]),
      phases: numberValue(values, 'phases', 3),
      breakers: numberValue(values, 'breakers', 12),
      voltage_v: numberValue(values, 'voltage_v', 220),
      panel_type: 'distribution',
    }),
    itemSummary: (item) =>
      t('aurion.jupiter_panel_summary_template', undefined, { level: String(item.level_id), breakers: String(item.breakers), voltage: String(item.voltage_v) }),
  },
  {
    key: 'outlets',
    label: t('aurion.jupiter_outlets'),
    endpoint: '/jupiter/outlets',
    idPrefix: 'TOM',
    description: t('aurion.jupiter_outlets_desc'),
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: t('aurion.field_level'), defaultValue: 'L1' },
      { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '0.3' },
      { name: 'power_w', label: t('aurion.jupiter_field_power_w'), type: 'number', step: '10', defaultValue: '100' },
      { name: 'voltage_v', label: t('aurion.jupiter_field_voltage'), type: 'number', step: '1', defaultValue: '127' },
    ],
    buildPayload: (values) => ({
      id: textValue(values, 'id'),
      level_id: textValue(values, 'level_id', 'L1'),
      position: point3(values, 'position', [0, 0, 0.3]),
      power_w: numberValue(values, 'power_w', 100),
      voltage_v: numberValue(values, 'voltage_v', 127),
      outlet_type: 'general',
    }),
    itemSummary: (item) =>
      t('aurion.jupiter_outlet_summary_template', undefined, { level: String(item.level_id), power: String(item.power_w), voltage: String(item.voltage_v) }),
  },
  {
    key: 'lights',
    label: t('aurion.jupiter_lights'),
    endpoint: '/jupiter/lights',
    idPrefix: 'LGT',
    description: t('aurion.jupiter_lights_desc'),
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: t('aurion.field_level'), defaultValue: 'L1' },
      { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '2.8' },
      { name: 'power_w', label: t('aurion.jupiter_field_power_w'), type: 'number', step: '1', defaultValue: '18' },
      { name: 'luminous_flux_lm', label: t('aurion.jupiter_field_flux_lm'), type: 'number', step: '10', defaultValue: '1600' },
    ],
    buildPayload: (values) => ({
      id: textValue(values, 'id'),
      level_id: textValue(values, 'level_id', 'L1'),
      position: point3(values, 'position', [0, 0, 2.8]),
      power_w: numberValue(values, 'power_w', 18),
      luminous_flux_lm: numberValue(values, 'luminous_flux_lm', 1600),
      light_type: 'led_panel',
    }),
    itemSummary: (item) =>
      t('aurion.jupiter_light_summary_template', undefined, { level: String(item.level_id), power: String(item.power_w), flux: String(item.luminous_flux_lm) }),
  },
  {
    key: 'spda',
    label: t('aurion.jupiter_spda'),
    endpoint: '/jupiter/spda',
    idPrefix: 'SPDA',
    description: t('aurion.jupiter_spda_desc'),
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: t('aurion.field_level'), defaultValue: 'ROOF' },
      { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '6' },
      { name: 'height_m', label: t('aurion.field_height'), type: 'number', step: '0.1', defaultValue: '1.5' },
      { name: 'protection_radius_m', label: t('aurion.jupiter_field_radius'), type: 'number', step: '0.1', defaultValue: '10' },
    ],
    buildPayload: (values) => ({
      id: textValue(values, 'id'),
      level_id: textValue(values, 'level_id', 'ROOF'),
      position: point3(values, 'position', [0, 0, 6]),
      height_m: numberValue(values, 'height_m', 1.5),
      protection_radius_m: numberValue(values, 'protection_radius_m', 10),
      conductor_section_mm2: 50,
      spda_type: 'franklin_rod',
    }),
    itemSummary: (item) =>
      t('aurion.jupiter_spda_summary_template', undefined, { level: String(item.level_id), height: String(item.height_m), radius: String(item.protection_radius_m) }),
  },
  ]
}

function metrics(summary: any, itemsByResource: Record<string, any[]>) {
  const counts = summary?.counts ?? {}
  const quantities = summary?.quantities ?? {}
  return [
    { label: t('aurion.jupiter_conduits'), value: String(counts.conduits ?? itemsByResource.conduits?.length ?? 0) },
    { label: t('aurion.jupiter_cables'), value: String(counts.cables ?? itemsByResource.cables?.length ?? 0) },
    { label: t('aurion.jupiter_panels'), value: String(counts.panels ?? itemsByResource.panels?.length ?? 0) },
    { label: t('aurion.jupiter_installed_load'), value: `${Number(quantities.installed_power_w ?? 0).toFixed(0)} W` },
    { label: t('aurion.jupiter_spda'), value: String(counts.spda ?? itemsByResource.spda?.length ?? 0) },
  ]
}

function buildScene(itemsByResource: Record<string, any[]>) {
  const conduits = itemsByResource.conduits ?? []
  const cables = itemsByResource.cables ?? []
  const panels = itemsByResource.panels ?? []
  const outlets = itemsByResource.outlets ?? []
  const lights = itemsByResource.lights ?? []
  const spdaItems = itemsByResource.spda ?? []

  const elements = [
    ...conduits.map((item) =>
      segmentElement(
        String(item.id),
        'conduit',
        item.start,
        item.end,
        Math.max(0.05, Number(item.diameter_mm ?? 25) / 1000),
        Math.max(0.05, Number(item.diameter_mm ?? 25) / 1000),
        item
      )
    ),
    ...cables.map((item) =>
      segmentElement(
        String(item.id),
        'cable',
        item.start,
        item.end,
        0.05,
        0.05,
        item
      )
    ),
    ...panels.map((item) =>
      boxElement(
        String(item.id),
        'panel',
        [
          Number(item.position?.[0] ?? 0),
          Number(item.position?.[1] ?? 0),
          Number(item.position?.[2] ?? 0),
        ],
        [0.5, 0.2, 0.8],
        0,
        item
      )
    ),
    ...outlets.map((item) =>
      boxElement(
        String(item.id),
        'outlet',
        [
          Number(item.position?.[0] ?? 0),
          Number(item.position?.[1] ?? 0),
          Number(item.position?.[2] ?? 0),
        ],
        [0.12, 0.08, 0.12],
        0,
        item
      )
    ),
    ...lights.map((item) =>
      boxElement(
        String(item.id),
        'light',
        [
          Number(item.position?.[0] ?? 0),
          Number(item.position?.[1] ?? 0),
          Number(item.position?.[2] ?? 0),
        ],
        [0.4, 0.4, 0.08],
        0,
        item
      )
    ),
    ...spdaItems.map((item) =>
      boxElement(
        String(item.id),
        'spda',
        [
          Number(item.position?.[0] ?? 0),
          Number(item.position?.[1] ?? 0),
          Number(item.position?.[2] ?? 0),
        ],
        [0.08, 0.08, Number(item.height_m ?? 1.5)],
        0,
        item
      )
    ),
  ]

  return { elements, totalElements: elements.length }
}

const LegacyJupiterWorkspace: React.FC = () => {
  useI18nTick() // re-render ao trocar idioma/país
  return (
  <DisciplineWorkspace
    title="Jupiter"
    subtitle={t('aurion.jupiter_subtitle')}
    summaryEndpoint="/jupiter/electrical/summary"
    uiMode="minimal"
    resources={buildResources()}
    authoringKit={{
      createTools: [t('aurion.conduit'), t('aurion.jupiter_tool_panel'), t('aurion.jupiter_tool_outlet'), t('aurion.jupiter_tool_light')],
      modifyTools: [t('aurion.jupiter_tool_move_point'), t('aurion.jupiter_tool_reorient_circuit'), t('aurion.jupiter_tool_adjust_gauge')],
      analyzeTools: [t('aurion.jupiter_tool_voltage_drop'), t('aurion.jupiter_spda'), t('aurion.warnings')],
      defaultMode: t('aurion.jupiter_default_mode'),
      spatialEditingHint: t('aurion.jupiter_hint'),
    }}
    buildScene={buildScene}
    getMetrics={metrics}
    getBrowserSections={({ summaryPayload, itemsByResource }) =>
      buildJupiterBrowserSections(summaryPayload, itemsByResource)
    }
  />
  )
}

export const JupiterModule: React.FC = () => {
  const currentProject = useAppStore((state) => state.currentProject)
  if (currentProject?.id) {
    return <ElectricalModule />
  }
  return <LegacyJupiterWorkspace />
}
