import React from 'react'
import { useAppStore } from '@/state/appStore'
import { ElectricalModule } from './ElectricalModule'
import { DisciplineWorkspace, type DisciplineResourceConfig } from './shared/DisciplineWorkspace'
import { buildJupiterBrowserSections } from './shared/disciplineBrowserBuilders'
import { numberValue, point3, textValue } from './shared/configHelpers'
import { boxElement, segmentElement } from './shared/scenePrimitives'

const resources: DisciplineResourceConfig[] = [
  {
    key: 'conduits',
    label: 'Eletrodutos',
    endpoint: '/jupiter/conduits',
    idPrefix: 'CDT',
    description: 'Eletrodutos com geometria linear real e diâmetro de projeto.',
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: 'Nivel', defaultValue: 'L1' },
      { name: 'start_x', label: 'X1', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'start_y', label: 'Y1', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'start_z', label: 'Z1', type: 'number', step: '0.1', defaultValue: '2.6' },
      { name: 'end_x', label: 'X2', type: 'number', step: '0.1', defaultValue: '3' },
      { name: 'end_y', label: 'Y2', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'end_z', label: 'Z2', type: 'number', step: '0.1', defaultValue: '2.6' },
      { name: 'diameter_mm', label: 'Diametro mm', type: 'number', step: '1', defaultValue: '25' },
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
      `Nivel ${item.level_id} | diam ${item.diameter_mm}mm | ${item.start?.join(', ')} -> ${item.end?.join(', ')}`,
  },
  {
    key: 'cables',
    label: 'Cabos',
    endpoint: '/jupiter/cables',
    idPrefix: 'CBL',
    description: 'Cabos elétricos associados a circuitos para o fluxo mínimo de lançamento.',
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: 'Nivel', defaultValue: 'L1' },
      { name: 'start_x', label: 'X1', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'start_y', label: 'Y1', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'start_z', label: 'Z1', type: 'number', step: '0.1', defaultValue: '2.6' },
      { name: 'end_x', label: 'X2', type: 'number', step: '0.1', defaultValue: '3' },
      { name: 'end_y', label: 'Y2', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'end_z', label: 'Z2', type: 'number', step: '0.1', defaultValue: '2.6' },
      { name: 'section_mm2', label: 'Secao mm2', type: 'number', step: '0.5', defaultValue: '2.5' },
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
      `Nivel ${item.level_id} | ${item.section_mm2} mm2 | circuito ${item.circuit}`,
  },
  {
    key: 'panels',
    label: 'Quadros',
    endpoint: '/jupiter/panels',
    idPrefix: 'QDG',
    description: 'Quadros de distribuição com fases, disjuntores e tensão nominal.',
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: 'Nivel', defaultValue: 'L1' },
      { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '1.5' },
      { name: 'phases', label: 'Fases', type: 'number', step: '1', defaultValue: '3' },
      { name: 'breakers', label: 'Disjuntores', type: 'number', step: '1', defaultValue: '12' },
      { name: 'voltage_v', label: 'Tensao', type: 'number', step: '1', defaultValue: '220' },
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
      `Nivel ${item.level_id} | ${item.breakers} disjuntores | ${item.voltage_v}V`,
  },
  {
    key: 'outlets',
    label: 'Tomadas',
    endpoint: '/jupiter/outlets',
    idPrefix: 'TOM',
    description: 'Tomadas de uso geral ou específico com posição e potência mínima.',
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: 'Nivel', defaultValue: 'L1' },
      { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '0.3' },
      { name: 'power_w', label: 'Potencia W', type: 'number', step: '10', defaultValue: '100' },
      { name: 'voltage_v', label: 'Tensao', type: 'number', step: '1', defaultValue: '127' },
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
      `Nivel ${item.level_id} | ${item.power_w}W | ${item.voltage_v}V`,
  },
  {
    key: 'lights',
    label: 'Luminarias',
    endpoint: '/jupiter/lights',
    idPrefix: 'LGT',
    description: 'Luminárias com fluxo luminoso e potência mínima para o ambiente.',
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: 'Nivel', defaultValue: 'L1' },
      { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '2.8' },
      { name: 'power_w', label: 'Potencia W', type: 'number', step: '1', defaultValue: '18' },
      { name: 'luminous_flux_lm', label: 'Fluxo lm', type: 'number', step: '10', defaultValue: '1600' },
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
      `Nivel ${item.level_id} | ${item.power_w}W | ${item.luminous_flux_lm} lm`,
  },
  {
    key: 'spda',
    label: 'SPDA',
    endpoint: '/jupiter/spda',
    idPrefix: 'SPDA',
    description: 'Captores e proteção básica contra descargas atmosféricas para cobertura.',
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: 'Nivel', defaultValue: 'ROOF' },
      { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '6' },
      { name: 'height_m', label: 'Altura', type: 'number', step: '0.1', defaultValue: '1.5' },
      { name: 'protection_radius_m', label: 'Raio', type: 'number', step: '0.1', defaultValue: '10' },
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
      `Nivel ${item.level_id} | altura ${item.height_m}m | raio ${item.protection_radius_m}m`,
  },
]

function metrics(summary: any, itemsByResource: Record<string, any[]>) {
  const counts = summary?.counts ?? {}
  const quantities = summary?.quantities ?? {}
  return [
    { label: 'Eletrodutos', value: String(counts.conduits ?? itemsByResource.conduits?.length ?? 0) },
    { label: 'Cabos', value: String(counts.cables ?? itemsByResource.cables?.length ?? 0) },
    { label: 'Quadros', value: String(counts.panels ?? itemsByResource.panels?.length ?? 0) },
    { label: 'Carga instalada', value: `${Number(quantities.installed_power_w ?? 0).toFixed(0)} W` },
    { label: 'SPDA', value: String(counts.spda ?? itemsByResource.spda?.length ?? 0) },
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

const LegacyJupiterWorkspace: React.FC = () => (
  <DisciplineWorkspace
    title="Jupiter"
    subtitle="Fluxo elétrico e SPDA mínimo com eletrodutos, cabos, quadros, tomadas, luminárias e proteção."
    summaryEndpoint="/jupiter/electrical/summary"
    uiMode="minimal"
    resources={resources}
    authoringKit={{
      createTools: ['Eletroduto', 'Quadro', 'Tomada', 'Luminaria'],
      modifyTools: ['Mover ponto', 'Reorientar circuito', 'Ajustar bitola'],
      analyzeTools: ['Queda de tensao', 'SPDA', 'Warnings'],
      defaultMode: 'lancar rede eletrica',
      spatialEditingHint: 'A leitura do modulo passa a priorizar pontos e segmentos no espaco, com analise tecnica depois da selecao.',
    }}
    buildScene={buildScene}
    getMetrics={metrics}
    getBrowserSections={({ summaryPayload, itemsByResource }) =>
      buildJupiterBrowserSections(summaryPayload, itemsByResource)
    }
  />
)

export const JupiterModule: React.FC = () => {
  const currentProject = useAppStore((state) => state.currentProject)
  if (currentProject?.id) {
    return <ElectricalModule />
  }
  return <LegacyJupiterWorkspace />
}
