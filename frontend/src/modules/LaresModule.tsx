import React from 'react'
import { useAppStore } from '@/state/appStore'
import { InteriorModule } from './InteriorModule'
import { DisciplineWorkspace, type DisciplineResourceConfig } from './shared/DisciplineWorkspace'
import { buildLaresBrowserSections } from './shared/disciplineBrowserBuilders'
import { numberValue, point3, textValue } from './shared/configHelpers'
import { buildLaresViewerScene } from './shared/environmentScene'

function safeNumber(value: unknown, fallback = 0): number {
  const numeric = Number(value)
  return Number.isFinite(numeric) ? numeric : fallback
}

function splitRecommendations(value: string): string[] {
  return value
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean)
}

const resources: DisciplineResourceConfig[] = [
  {
    key: 'furniture',
    label: 'Moveis',
    endpoint: '/lares/furniture',
    idPrefix: 'FURN',
    description: 'Cadastro de mobiliario com posicao, dimensoes e material usando o backend real de Lares.',
    allowDelete: true,
    extractItems: (payload) => payload?.furniture ?? [],
    buildFormValues: (item) => {
      const position = Array.isArray(item?.position) ? item.position : [0, 0, 0]
      const dimensions = Array.isArray(item?.dimensions) ? item.dimensions : [1.2, 0.8, 0.9]
      return {
        id: String(item?.id || ''),
        type: String(item?.type || 'sofa'),
        position_x: String(position[0] ?? 0),
        position_y: String(position[1] ?? 0),
        position_z: String(position[2] ?? 0),
        length_m: String(dimensions[0] ?? 1.2),
        depth_m: String(dimensions[1] ?? 0.8),
        height_m: String(dimensions[2] ?? 0.9),
        material: String(item?.material || 'wood'),
      }
    },
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'type', label: 'Tipo', defaultValue: 'sofa' },
      { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'length_m', label: 'Comprimento', type: 'number', step: '0.1', defaultValue: '1.8' },
      { name: 'depth_m', label: 'Profundidade', type: 'number', step: '0.1', defaultValue: '0.9' },
      { name: 'height_m', label: 'Altura', type: 'number', step: '0.1', defaultValue: '0.85' },
      { name: 'material', label: 'Material', defaultValue: 'wood' },
    ],
    buildPayload: (values) => ({
      id: textValue(values, 'id'),
      type: textValue(values, 'type', 'sofa'),
      position: point3(values, 'position', [0, 0, 0]),
      dimensions: [
        numberValue(values, 'length_m', 1.8),
        numberValue(values, 'depth_m', 0.9),
        numberValue(values, 'height_m', 0.85),
      ],
      material: textValue(values, 'material', 'wood'),
    }),
    itemSummary: (item) => {
      const dimensions = Array.isArray(item?.dimensions) ? item.dimensions : []
      return `${item.type} | ${dimensions[0] ?? 0} x ${dimensions[1] ?? 0} x ${dimensions[2] ?? 0} m | ${item.material}`
    },
  },
  {
    key: 'layouts',
    label: 'Layouts',
    endpoint: '/lares/ergonomics',
    idPrefix: 'LAY',
    description: 'Layouts internos salvos no contrato real de ergonomia de Lares, usando `results` como snapshot da composicao do ambiente.',
    allowDelete: true,
    extractItems: (payload) => payload?.analyses ?? [],
    buildFormValues: (item) => {
      const results = item?.results && typeof item.results === 'object' ? item.results : {}
      const origin = Array.isArray((results as any).layout_origin) ? (results as any).layout_origin : [0, 0, 0]
      return {
        id: String(item?.id || ''),
        space_id: String(item?.space_id || ''),
        analysis_type: String(item?.analysis_type || 'circulation'),
        origin_x: String(origin[0] ?? 0),
        origin_y: String(origin[1] ?? 0),
        origin_z: String(origin[2] ?? 0),
        width_m: String((results as any).layout_width_m ?? 6),
        depth_m: String((results as any).layout_depth_m ?? 4),
        circulation_m: String((results as any).circulation_clearance_m ?? 1.2),
        occupancy: String((results as any).occupancy ?? 4),
        recommendations: Array.isArray(item?.recommendations) ? item.recommendations.join(', ') : '',
      }
    },
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'space_id', label: 'Espaco', defaultValue: 'LIVING_01' },
      { name: 'analysis_type', label: 'Tipo analise', defaultValue: 'circulation' },
      { name: 'origin_x', label: 'Origem X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'origin_y', label: 'Origem Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'origin_z', label: 'Origem Z', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'width_m', label: 'Largura layout', type: 'number', step: '0.1', defaultValue: '6' },
      { name: 'depth_m', label: 'Profundidade layout', type: 'number', step: '0.1', defaultValue: '4' },
      { name: 'circulation_m', label: 'Circulacao', type: 'number', step: '0.1', defaultValue: '1.2' },
      { name: 'occupancy', label: 'Ocupacao', type: 'number', step: '1', defaultValue: '4' },
      { name: 'recommendations', label: 'Recomendacoes', defaultValue: 'Garantir faixa livre, validar alcance' },
    ],
    buildPayload: (values) => {
      const width = numberValue(values, 'width_m', 6)
      const depth = numberValue(values, 'depth_m', 4)
      return {
        id: textValue(values, 'id'),
        space_id: textValue(values, 'space_id', 'LIVING_01'),
        analysis_type: textValue(values, 'analysis_type', 'circulation'),
        results: {
          layout_origin: point3(values, 'origin', [0, 0, 0]),
          layout_width_m: width,
          layout_depth_m: depth,
          layout_area_m2: Number((width * depth).toFixed(2)),
          circulation_clearance_m: numberValue(values, 'circulation_m', 1.2),
          occupancy: numberValue(values, 'occupancy', 4),
        },
        recommendations: splitRecommendations(textValue(values, 'recommendations')),
      }
    },
    itemSummary: (item) => {
      const results = item?.results && typeof item.results === 'object' ? item.results : {}
      return `${item.analysis_type} | espaco ${item.space_id} | ${safeNumber((results as any).layout_width_m, 0)} x ${safeNumber((results as any).layout_depth_m, 0)} m`
    },
  },
]

function metrics(_: any, itemsByResource: Record<string, any[]>) {
  const furnitureItems = itemsByResource.furniture ?? []
  const layouts = itemsByResource.layouts ?? []
  const furnitureFootprint = furnitureItems.reduce((sum, item) => {
    const dimensions = Array.isArray(item?.dimensions) ? item.dimensions : []
    return sum + safeNumber(dimensions[0], 0) * safeNumber(dimensions[1], 0)
  }, 0)
  const averageClearance = layouts.length
    ? layouts.reduce((sum, item) => {
        const results = item?.results && typeof item.results === 'object' ? item.results : {}
        return sum + safeNumber((results as any).circulation_clearance_m, 0)
      }, 0) / layouts.length
    : 0
  const recommendationCount = layouts.reduce(
    (sum, item) => sum + (Array.isArray(item?.recommendations) ? item.recommendations.length : 0),
    0
  )

  return [
    { label: 'Moveis', value: String(furnitureItems.length) },
    { label: 'Layouts', value: String(layouts.length) },
    { label: 'Area ocupada', value: `${furnitureFootprint.toFixed(1)} m2` },
    { label: 'Circulacao', value: `${averageClearance.toFixed(2)} m` },
    { label: 'Recomendacoes', value: String(recommendationCount) },
  ]
}

const LegacyLaresWorkspace: React.FC = () => (
  <DisciplineWorkspace
    title="Lares"
    subtitle="Fluxo minimo de interiores com mobiliario, layouts e resumo ergonomico usando apenas os contratos reais de Lares."
    uiMode="minimal"
    resources={resources}
    authoringKit={{
      createTools: ['Movel', 'Layout', 'Zona', 'Marcacao'],
      modifyTools: ['Mover', 'Rotate', 'Scale', 'Snap contextual'],
      analyzeTools: ['Ergonomia', 'Colisao', 'Ocupacao', 'Proveniencia'],
      defaultMode: 'editar layout por ambiente',
      spatialEditingHint: 'Mesmo no fluxo legado, Lares usa o viewer compartilhado como superficie de edicao para posicionar mobiliario e validar ergonomia.',
    }}
    buildScene={(itemsByResource) =>
      buildLaresViewerScene(itemsByResource.furniture ?? [], itemsByResource.layouts ?? [])
    }
    getMetrics={metrics}
    getBrowserSections={({ summaryPayload, itemsByResource }) =>
      buildLaresBrowserSections(summaryPayload, itemsByResource)
    }
    renderAuxPanel={({ itemsByResource }) => (
      <div className="space-y-2 text-sm text-slate-600">
        <div className="font-medium text-slate-900">Notas do fluxo Lares</div>
        <div>
          O backend canonico de Lares preserva `/lares/ergonomics` para compatibilidade e agora expoe `/lares/layouts` e `/lares/layout-context` para leitura consolidada do ambiente.
        </div>
        <div>
          O viewer usa proxies geometricos para mobiliario e zonas de layout porque a biblioteca BIM atual ainda nao traz catalogo canonico de moveis.
        </div>
        <div>
          Itens carregados: {itemsByResource.furniture?.length ?? 0} moveis e {itemsByResource.layouts?.length ?? 0} layouts/analises.
        </div>
      </div>
    )}
  />
)

export const LaresModule: React.FC = () => {
  const currentProject = useAppStore((state) => state.currentProject)
  if (currentProject?.id) {
    return <InteriorModule />
  }
  return <LegacyLaresWorkspace />
}
