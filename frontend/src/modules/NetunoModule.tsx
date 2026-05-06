import React from 'react'
import { useAppStore } from '@/state/appStore'
import { HydraulicModule } from './HydraulicModule'
import { DisciplineWorkspace, type DisciplineResourceConfig } from './shared/DisciplineWorkspace'
import { buildNetunoBrowserSections } from './shared/disciplineBrowserBuilders'
import { numberValue, point3, textValue } from './shared/configHelpers'
import { boxElement, segmentElement } from './shared/scenePrimitives'

const resources: DisciplineResourceConfig[] = [
  {
    key: 'pipes',
    label: 'Tubulacoes',
    endpoint: '/netuno/pipes',
    idPrefix: 'PIPE',
    description: 'Tubulações hidráulicas com ponto inicial, final e diâmetro real.',
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: 'Nivel', defaultValue: 'L1' },
      { name: 'start_x', label: 'X1', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'start_y', label: 'Y1', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'start_z', label: 'Z1', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'end_x', label: 'X2', type: 'number', step: '0.1', defaultValue: '4' },
      { name: 'end_y', label: 'Y2', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'end_z', label: 'Z2', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'diameter_mm', label: 'Diametro mm', type: 'number', step: '1', defaultValue: '32' },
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
      `Nivel ${item.level_id} | diam ${item.diameter_mm}mm | ${item.start?.join(', ')} -> ${item.end?.join(', ')}`,
  },
  {
    key: 'reservoirs',
    label: 'Reservatorios',
    endpoint: '/netuno/reservoirs',
    idPrefix: 'RES',
    description: 'Reservatórios superiores ou inferiores com capacidade e dimensões paramétricas.',
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: 'Nivel', defaultValue: 'L1' },
      { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'capacity_l', label: 'Capacidade L', type: 'number', step: '10', defaultValue: '1000' },
      { name: 'width_m', label: 'Largura', type: 'number', step: '0.1', defaultValue: '1.2' },
      { name: 'depth_m', label: 'Profundidade', type: 'number', step: '0.1', defaultValue: '1.2' },
      { name: 'height_m', label: 'Altura', type: 'number', step: '0.1', defaultValue: '1.5' },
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
      `Nivel ${item.level_id} | ${item.capacity_l}L | ${item.width_m} x ${item.depth_m} x ${item.height_m}m`,
  },
  {
    key: 'pumps',
    label: 'Bombas',
    endpoint: '/netuno/pumps',
    idPrefix: 'PMP',
    description: 'Bombas hidráulicas com potência, vazão e altura manométrica.',
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: 'Nivel', defaultValue: 'L1' },
      { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'flow_rate_m3h', label: 'Vazao m3/h', type: 'number', step: '0.1', defaultValue: '2' },
      { name: 'head_m', label: 'Altura m', type: 'number', step: '0.1', defaultValue: '12' },
      { name: 'power_kw', label: 'Potencia kW', type: 'number', step: '0.1', defaultValue: '0.75' },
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
      `Nivel ${item.level_id} | ${item.flow_rate_m3h} m3/h | ${item.power_kw} kW`,
  },
  {
    key: 'connections',
    label: 'Conexoes',
    endpoint: '/netuno/connections',
    idPrefix: 'CNX',
    description: 'Conexões lógicas entre reservatórios, bombas, tubulações e elementos de água.',
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'from_type', label: 'Origem tipo', defaultValue: 'reservoir' },
      { name: 'from_id', label: 'Origem ID' },
      { name: 'to_type', label: 'Destino tipo', defaultValue: 'pump' },
      { name: 'to_id', label: 'Destino ID' },
      { name: 'system', label: 'Sistema', defaultValue: 'cold_water' },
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

function metrics(summary: any, itemsByResource: Record<string, any[]>) {
  const counts = summary?.counts ?? {}
  const quantities = summary?.quantities ?? {}
  return [
    { label: 'Tubos', value: String(counts.pipes ?? itemsByResource.pipes?.length ?? 0) },
    { label: 'Reservatorios', value: String(counts.reservoirs ?? itemsByResource.reservoirs?.length ?? 0) },
    { label: 'Bombas', value: String(counts.pumps ?? itemsByResource.pumps?.length ?? 0) },
    { label: 'Comprimento', value: `${Number(quantities.pipe_length_m ?? 0).toFixed(2)} m` },
    { label: 'Capacidade', value: `${Number(quantities.reservoir_capacity_l ?? 0).toFixed(0)} L` },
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

const LegacyNetunoWorkspace: React.FC = () => (
  <DisciplineWorkspace
    title="Netuno"
    subtitle="Fluxo hidráulico mínimo com tubulação, reservatórios, bombas e conexões usando o engine oficial."
    summaryEndpoint="/netuno/hydraulic/summary"
    uiMode="minimal"
    resources={resources}
    authoringKit={{
      createTools: ['Tubulacao', 'Reservatorio', 'Bomba'],
      modifyTools: ['Mover trecho', 'Ajustar diametro', 'Reorientar rede'],
      analyzeTools: ['Pressao', 'Declividade', 'Warnings'],
      defaultMode: 'lancar rede hidraulica',
      spatialEditingHint: 'Netuno agora explicita create/modify/analyze para empurrar o modulo para authoring espacial, nao apenas cadastro.',
    }}
    buildScene={buildScene}
    getMetrics={metrics}
    getBrowserSections={({ summaryPayload, itemsByResource }) =>
      buildNetunoBrowserSections(summaryPayload, itemsByResource)
    }
  />
)

export const NetunoModule: React.FC = () => {
  const currentProject = useAppStore((state) => state.currentProject)
  if (currentProject?.id) {
    return <HydraulicModule />
  }
  return <LegacyNetunoWorkspace />
}
