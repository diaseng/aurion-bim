import React from 'react'
import { useAppStore } from '@/state/appStore'
import { StructuralModule } from './StructuralModule'
import { DisciplineWorkspace, type DisciplineResourceConfig } from './shared/DisciplineWorkspace'
import { buildVulcanoBrowserSections } from './shared/disciplineBrowserBuilders'
import { numberValue, point3, textValue } from './shared/configHelpers'
import { boxElement, segmentElement } from './shared/scenePrimitives'

const resources: DisciplineResourceConfig[] = [
  {
    key: 'columns',
    label: 'Pilares',
    endpoint: '/vulcano/columns',
    idPrefix: 'COL',
    description: 'Pilares estruturais com base, seção e altura reais.',
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: 'Nivel', defaultValue: 'L1' },
      { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'width_m', label: 'Largura', type: 'number', step: '0.01', defaultValue: '0.3' },
      { name: 'depth_m', label: 'Profundidade', type: 'number', step: '0.01', defaultValue: '0.3' },
      { name: 'height_m', label: 'Altura', type: 'number', step: '0.1', defaultValue: '3' },
    ],
    buildPayload: (values) => {
      const [x, y, z] = point3(values, 'position', [0, 0, 0])
      return {
        id: textValue(values, 'id'),
        level_id: textValue(values, 'level_id', 'L1'),
        x_m: x,
        y_m: y,
        z_m: z,
        width_m: numberValue(values, 'width_m', 0.3),
        depth_m: numberValue(values, 'depth_m', 0.3),
        height_m: numberValue(values, 'height_m', 3),
        material: 'concrete',
        source: 'manual',
      }
    },
    itemSummary: (item) =>
      `Nivel ${item.level_id} | ${item.width_m} x ${item.depth_m}m | altura ${item.height_m}m`,
  },
  {
    key: 'beams',
    label: 'Vigas',
    endpoint: '/vulcano/beams',
    idPrefix: 'BEAM',
    description: 'Vigas lineares com seção e vão reais para o fluxo estrutural mínimo.',
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: 'Nivel', defaultValue: 'L1' },
      { name: 'start_x', label: 'X1', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'start_y', label: 'Y1', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'start_z', label: 'Z1', type: 'number', step: '0.1', defaultValue: '3' },
      { name: 'end_x', label: 'X2', type: 'number', step: '0.1', defaultValue: '4' },
      { name: 'end_y', label: 'Y2', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'end_z', label: 'Z2', type: 'number', step: '0.1', defaultValue: '3' },
      { name: 'width_m', label: 'Largura', type: 'number', step: '0.01', defaultValue: '0.25' },
      { name: 'height_m', label: 'Altura', type: 'number', step: '0.01', defaultValue: '0.45' },
    ],
    buildPayload: (values) => ({
      id: textValue(values, 'id'),
      level_id: textValue(values, 'level_id', 'L1'),
      start: point3(values, 'start', [0, 0, 3]),
      end: point3(values, 'end', [4, 0, 3]),
      width_m: numberValue(values, 'width_m', 0.25),
      height_m: numberValue(values, 'height_m', 0.45),
      material: 'concrete',
      source: 'manual',
    }),
    itemSummary: (item) =>
      `Nivel ${item.level_id} | secao ${item.width_m} x ${item.height_m}m | ${item.start?.join(', ')} -> ${item.end?.join(', ')}`,
  },
  {
    key: 'foundations',
    label: 'Fundacoes',
    endpoint: '/vulcano/foundations',
    idPrefix: 'FND',
    description: 'Fundações isoladas mínimas para lançamento e conferência de quantitativos.',
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: 'Nivel', defaultValue: 'L1' },
      { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '-0.6' },
      { name: 'width_m', label: 'Largura', type: 'number', step: '0.1', defaultValue: '1' },
      { name: 'depth_m', label: 'Profundidade', type: 'number', step: '0.1', defaultValue: '1' },
      { name: 'height_m', label: 'Altura', type: 'number', step: '0.1', defaultValue: '0.6' },
    ],
    buildPayload: (values) => {
      const [x, y, z] = point3(values, 'position', [0, 0, -0.6])
      return {
        id: textValue(values, 'id'),
        level_id: textValue(values, 'level_id', 'L1'),
        x_m: x,
        y_m: y,
        z_m: z,
        width_m: numberValue(values, 'width_m', 1),
        depth_m: numberValue(values, 'depth_m', 1),
        height_m: numberValue(values, 'height_m', 0.6),
        kind: 'isolated_footing',
        material: 'concrete',
      }
    },
    itemSummary: (item) =>
      `Nivel ${item.level_id} | ${item.width_m} x ${item.depth_m} x ${item.height_m}m`,
  },
]

function metrics(summary: any, itemsByResource: Record<string, any[]>) {
  const counts = summary?.counts ?? {}
  const quantities = summary?.quantities ?? {}
  return [
    { label: 'Pilares', value: String(counts.columns ?? itemsByResource.columns?.length ?? 0) },
    { label: 'Vigas', value: String(counts.beams ?? itemsByResource.beams?.length ?? 0) },
    { label: 'Fundacoes', value: String(counts.foundations ?? itemsByResource.foundations?.length ?? 0) },
    { label: 'Volume total', value: `${Number(quantities.total_structural_volume_m3 ?? 0).toFixed(2)} m3` },
  ]
}

function buildScene(itemsByResource: Record<string, any[]>) {
  const columns = itemsByResource.columns ?? []
  const beams = itemsByResource.beams ?? []
  const foundations = itemsByResource.foundations ?? []

  const elements = [
    ...columns.map((item) =>
      boxElement(
        String(item.id),
        'column',
        [
          Number(item.x_m ?? 0),
          Number(item.y_m ?? 0),
          Number(item.z_m ?? 0) + Number(item.height_m ?? 3) * 0.5,
        ],
        [Number(item.width_m ?? 0.3), Number(item.depth_m ?? 0.3), Number(item.height_m ?? 3)],
        0,
        item
      )
    ),
    ...beams.map((item) =>
      segmentElement(
        String(item.id),
        'beam',
        item.start,
        item.end,
        Number(item.width_m ?? 0.25),
        Number(item.height_m ?? 0.45),
        item
      )
    ),
    ...foundations.map((item) =>
      boxElement(
        String(item.id),
        'slab',
        [
          Number(item.x_m ?? 0),
          Number(item.y_m ?? 0),
          Number(item.z_m ?? 0) + Number(item.height_m ?? 0.6) * 0.5,
        ],
        [Number(item.width_m ?? 1), Number(item.depth_m ?? 1), Number(item.height_m ?? 0.6)],
        0,
        item
      )
    ),
  ]

  return { elements, totalElements: elements.length }
}

const LegacyVulcanoWorkspace: React.FC = () => (
  <DisciplineWorkspace
    title="Vulcano"
    subtitle="Fluxo estrutural mínimo com pilares, vigas e fundações usando o engine oficial."
    summaryEndpoint="/vulcano/structural/summary"
    uiMode="minimal"
    resources={resources}
    authoringKit={{
      createTools: ['Pilar', 'Viga', 'Fundacao'],
      modifyTools: ['Mover eixo', 'Alinhar apoio', 'Copiar nivel'],
      analyzeTools: ['Precheck', 'Load path', 'Warnings'],
      defaultMode: 'modelar estrutura',
      spatialEditingHint: 'Use o viewer como base espacial do lancamento, deixando o formulario como apoio e nao como entrada principal.',
    }}
    buildScene={buildScene}
    getMetrics={metrics}
    getBrowserSections={({ summaryPayload, itemsByResource }) =>
      buildVulcanoBrowserSections(summaryPayload, itemsByResource)
    }
  />
)

export const VulcanoModule: React.FC = () => {
  const currentProject = useAppStore((state) => state.currentProject)
  if (currentProject?.id) {
    return <StructuralModule />
  }
  return <LegacyVulcanoWorkspace />
}
