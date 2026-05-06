import React from 'react'
import { Button } from '@/components/ui'
import { apiClient } from '@/api/client'
import { DisciplineWorkspace, type DisciplineResourceConfig } from './shared/DisciplineWorkspace'
import { numberValue, point3, textValue } from './shared/configHelpers'
import { assetElement, boxElement, resolveCatalogAssetUrl } from './shared/scenePrimitives'

function withNaiadeLayer<T extends { properties?: Record<string, unknown>; layer?: string }>(element: T): T {
  return {
    ...element,
    layer: 'naiade-water',
    properties: {
      ...(element.properties ?? {}),
      layer: 'naiade-water',
    },
  }
}

const resources: DisciplineResourceConfig[] = [
  {
    key: 'pools',
    label: 'Piscinas',
    endpoint: '/naiade/pools',
    idPrefix: 'POOL',
    description: 'Piscinas com tipo, deck, impermeabilizacao e ganchos para Netuno, Jupiter e Saturno.',
    allowDelete: true,
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: 'Nivel', defaultValue: 'L1' },
      { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'length_m', label: 'Comprimento', type: 'number', step: '0.1', defaultValue: '8' },
      { name: 'width_m', label: 'Largura', type: 'number', step: '0.1', defaultValue: '3' },
      { name: 'depth_m', label: 'Profundidade', type: 'number', step: '0.1', defaultValue: '1.4' },
      { name: 'pool_type', label: 'Tipo piscina', defaultValue: 'rectangular_pool' },
      { name: 'deck_integration', label: 'Deck', defaultValue: 'deck_molhado' },
      { name: 'waterproofing_hint', label: 'Impermeabilizacao', defaultValue: 'manta_flexivel' },
      { name: 'hydraulic_hook_id', label: 'Hook Netuno', placeholder: 'pump or connection id' },
      { name: 'electrical_hook_id', label: 'Hook Jupiter', placeholder: 'panel or light id' },
    ],
    buildPayload: (values) => ({
      id: textValue(values, 'id'),
      level_id: textValue(values, 'level_id', 'L1'),
      position: point3(values, 'position', [0, 0, 0]),
      length_m: numberValue(values, 'length_m', 8),
      width_m: numberValue(values, 'width_m', 3),
      depth_m: numberValue(values, 'depth_m', 1.4),
      pool_type: textValue(values, 'pool_type', 'rectangular_pool'),
      finish: 'tile',
      deck_integration: textValue(values, 'deck_integration', 'deck_molhado'),
      waterproofing_hint: textValue(values, 'waterproofing_hint', 'manta_flexivel'),
      hydraulic_hook_id: textValue(values, 'hydraulic_hook_id'),
      electrical_hook_id: textValue(values, 'electrical_hook_id'),
      hydraulic_hooks: [],
      electrical_hooks: [],
      saturno_category: 'pools',
    }),
    itemSummary: (item) =>
      `${item.pool_type || 'pool'} | ${item.length_m} x ${item.width_m} x ${item.depth_m}m | deck ${item.deck_integration || '-'}`,
  },
  {
    key: 'spas',
    label: 'Spas',
    endpoint: '/naiade/spas',
    idPrefix: 'SPA',
    description: 'Spas com tipologia, deck e integracao hidraulica/eletrica mais explicita.',
    allowDelete: true,
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'level_id', label: 'Nivel', defaultValue: 'L1' },
      { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'diameter_m', label: 'Diametro', type: 'number', step: '0.1', defaultValue: '2.4' },
      { name: 'depth_m', label: 'Profundidade', type: 'number', step: '0.1', defaultValue: '0.9' },
      { name: 'seats', label: 'Assentos', type: 'number', step: '1', defaultValue: '6' },
      { name: 'spa_type', label: 'Tipo spa', defaultValue: 'heated_spa' },
      { name: 'deck_integration', label: 'Deck', defaultValue: 'deck_integrado' },
      { name: 'waterproofing_hint', label: 'Impermeabilizacao', defaultValue: 'argamassa_polimerica' },
      { name: 'hydraulic_hook_id', label: 'Hook Netuno', placeholder: 'pump or connection id' },
      { name: 'electrical_hook_id', label: 'Hook Jupiter', placeholder: 'panel or light id' },
    ],
    buildPayload: (values) => ({
      id: textValue(values, 'id'),
      level_id: textValue(values, 'level_id', 'L1'),
      position: point3(values, 'position', [0, 0, 0]),
      diameter_m: numberValue(values, 'diameter_m', 2.4),
      depth_m: numberValue(values, 'depth_m', 0.9),
      seats: numberValue(values, 'seats', 6),
      spa_type: textValue(values, 'spa_type', 'heated_spa'),
      deck_integration: textValue(values, 'deck_integration', 'deck_integrado'),
      waterproofing_hint: textValue(values, 'waterproofing_hint', 'argamassa_polimerica'),
      hydraulic_hook_id: textValue(values, 'hydraulic_hook_id'),
      electrical_hook_id: textValue(values, 'electrical_hook_id'),
      hydraulic_hooks: [],
      electrical_hooks: [],
      saturno_category: 'spa',
    }),
    itemSummary: (item) =>
      `${item.spa_type || 'spa'} | diam ${item.diameter_m}m | ${item.seats} assentos`,
  },
  {
    key: 'waterFeatures',
    label: 'Lagos e Espelhos',
    endpoint: '/naiade/water-features',
    idPrefix: 'WF',
    description: 'Lagos, fontes e espelhos com papel paisagistico e pistas de impermeabilizacao/deck.',
    allowDelete: true,
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'kind', label: 'Tipo', defaultValue: 'lake' },
      { name: 'level_id', label: 'Nivel', defaultValue: 'L1' },
      { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'length_m', label: 'Comprimento', type: 'number', step: '0.1', defaultValue: '6' },
      { name: 'width_m', label: 'Largura', type: 'number', step: '0.1', defaultValue: '4' },
      { name: 'depth_m', label: 'Profundidade', type: 'number', step: '0.1', defaultValue: '0.5' },
      { name: 'deck_integration', label: 'Deck', defaultValue: 'borda_seca' },
      { name: 'waterproofing_hint', label: 'Impermeabilizacao', defaultValue: 'aditivo_cristalizante' },
      { name: 'landscape_role', label: 'Papel paisagistico', defaultValue: 'ornamental_focus' },
      { name: 'hydraulic_hook_id', label: 'Hook Netuno', placeholder: 'pump or connection id' },
      { name: 'electrical_hook_id', label: 'Hook Jupiter', placeholder: 'panel or light id' },
    ],
    buildPayload: (values) => ({
      id: textValue(values, 'id'),
      kind: textValue(values, 'kind', 'lake'),
      level_id: textValue(values, 'level_id', 'L1'),
      position: point3(values, 'position', [0, 0, 0]),
      length_m: numberValue(values, 'length_m', 6),
      width_m: numberValue(values, 'width_m', 4),
      depth_m: numberValue(values, 'depth_m', 0.5),
      deck_integration: textValue(values, 'deck_integration', 'borda_seca'),
      waterproofing_hint: textValue(values, 'waterproofing_hint', 'aditivo_cristalizante'),
      landscape_role: textValue(values, 'landscape_role', 'ornamental_focus'),
      hydraulic_hook_id: textValue(values, 'hydraulic_hook_id'),
      electrical_hook_id: textValue(values, 'electrical_hook_id'),
      hydraulic_hooks: [],
      electrical_hooks: [],
      saturno_category: 'water_feature',
    }),
    itemSummary: (item) =>
      `${item.kind} | ${item.length_m} x ${item.width_m} x ${item.depth_m}m | ${item.landscape_role || '-'}`,
  },
]

function metrics(summary: any, itemsByResource: Record<string, any[]>) {
  const counts = summary?.counts ?? {}
  const quantities = summary?.quantities ?? {}
  const linkedItems =
    [...(itemsByResource.pools ?? []), ...(itemsByResource.spas ?? []), ...(itemsByResource.waterFeatures ?? [])]
      .filter((item) => item.hydraulic_hook_id || item.electrical_hook_id).length

  return [
    { label: 'Piscinas', value: String(counts.pools ?? itemsByResource.pools?.length ?? 0) },
    { label: 'Spas', value: String(counts.spas ?? itemsByResource.spas?.length ?? 0) },
    { label: 'Lagos/Espelhos', value: String(counts.water_features ?? itemsByResource.waterFeatures?.length ?? 0) },
    { label: 'Volume', value: `${Number((quantities.pool_volume_m3 ?? 0) + (quantities.spa_volume_m3 ?? 0) + (quantities.water_feature_volume_m3 ?? 0)).toFixed(1)} m3` },
    { label: 'Links infra', value: String(linkedItems) },
  ]
}

function buildScene(itemsByResource: Record<string, any[]>) {
  const pools = itemsByResource.pools ?? []
  const spas = itemsByResource.spas ?? []
  const waterFeatures = itemsByResource.waterFeatures ?? []

  const elements = [
    ...pools.map((item) =>
      (() => {
        const assetUrl = resolveCatalogAssetUrl(item)
        const center: [number, number, number] = [
          Number(item.position?.[0] ?? 0),
          Number(item.position?.[1] ?? 0),
          Number(item.position?.[2] ?? 0) + Number(item.depth_m ?? 1.4) * 0.5,
        ]
        const scale: [number, number, number] = [
          Number(item.length_m ?? 8),
          Number(item.width_m ?? 3),
          Number(item.depth_m ?? 1.4),
        ]
        return assetUrl
          ? withNaiadeLayer(assetElement(String(item.id), 'pool', assetUrl, center, scale, Number(item.rotation_deg ?? 0) * (Math.PI / 180), item))
          : withNaiadeLayer(boxElement(String(item.id), 'pool', center, scale, Number(item.rotation_deg ?? 0) * (Math.PI / 180), item))
      })()
    ),
    ...spas.map((item) =>
      (() => {
        const assetUrl = resolveCatalogAssetUrl(item)
        const center: [number, number, number] = [
          Number(item.position?.[0] ?? 0),
          Number(item.position?.[1] ?? 0),
          Number(item.position?.[2] ?? 0) + Number(item.depth_m ?? 0.9) * 0.5,
        ]
        const scale: [number, number, number] = [
          Number(item.diameter_m ?? 2.4),
          Number(item.diameter_m ?? 2.4),
          Number(item.depth_m ?? 0.9),
        ]
        return assetUrl
          ? withNaiadeLayer(assetElement(String(item.id), 'spa', assetUrl, center, scale, Number(item.rotation_deg ?? 0) * (Math.PI / 180), item))
          : withNaiadeLayer(boxElement(String(item.id), 'spa', center, scale, Number(item.rotation_deg ?? 0) * (Math.PI / 180), item))
      })()
    ),
    ...waterFeatures.map((item) =>
      (() => {
        const assetUrl = resolveCatalogAssetUrl(item)
        const type = item.kind === 'lake' ? 'ornamental-lake' : 'water_feature'
        const center: [number, number, number] = [
          Number(item.position?.[0] ?? 0),
          Number(item.position?.[1] ?? 0),
          Number(item.position?.[2] ?? 0) + Number(item.depth_m ?? 0.5) * 0.5,
        ]
        const scale: [number, number, number] = [
          Number(item.length_m ?? 6),
          Number(item.width_m ?? 4),
          Number(item.depth_m ?? 0.5),
        ]
        return assetUrl
          ? withNaiadeLayer(assetElement(String(item.id), type, assetUrl, center, scale, Number(item.rotation_deg ?? 0) * (Math.PI / 180), item))
          : withNaiadeLayer(boxElement(String(item.id), type, center, scale, Number(item.rotation_deg ?? 0) * (Math.PI / 180), item))
      })()
    ),
  ]

  return { elements, totalElements: elements.length }
}

export const NaiadeModule: React.FC = () => {
  const [toolBusy, setToolBusy] = React.useState(false)
  const [toolMessage, setToolMessage] = React.useState(
    'Use o water tool para iniciar rapidamente espelhos d agua, fontes e bordas de piscina.'
  )

  const createWaterTool = async (reloadWorkspace: () => Promise<void>) => {
    setToolBusy(true)
    const response = await apiClient.post('/naiade/water-features', {
      id: `WF_TOOL_${Date.now().toString(36).toUpperCase()}`,
      kind: 'reflecting_pool',
      level_id: 'L1',
      position: [3.2, 2.8, 0],
      length_m: 5.4,
      width_m: 2.6,
      depth_m: 0.45,
      deck_integration: 'borda_seca',
      waterproofing_hint: 'argamassa_polimerica',
      landscape_role: 'ornamental_focus',
      water_leisure_zone: 'WATER_01',
      maintenance_hint: 'limpeza_semanal',
    })
    setToolBusy(false)
    if (response.error) {
      setToolMessage(response.error)
      return
    }
    await reloadWorkspace()
    setToolMessage('Water tool criou um espelho d agua inicial pronto para viewer e integracao outdoor.')
  }

  return (
    <DisciplineWorkspace
      title="Naiade"
      subtitle="Fluxo minimo para piscinas, spas e lagos/espelhos d agua com tipos, deck, impermeabilizacao e ganchos de infraestrutura."
      summaryEndpoint="/naiade/water/summary"
      uiMode="minimal"
      resources={resources}
      authoringKit={{
        createTools: ['Piscina', 'Spa', 'Espelho d agua'],
        modifyTools: ['Mover bacia', 'Snap no deck', 'Ajustar profundidade', 'Refinar hook tecnico'],
        analyzeTools: ['Impermeabilizacao', 'Hooks Netuno/Jupiter', 'Volume', 'Warnings'],
        defaultMode: 'editar bacias e bordas com infraestrutura visivel',
        spatialEditingHint: 'Naiade passa a tratar piscina, spa e espelho d agua como authoring espacial com deck, waterproofing e hooks tecnicos legiveis no viewer.',
      }}
      buildScene={buildScene}
      getMetrics={metrics}
      renderAuxPanel={({ itemsByResource, reloadWorkspace, selectedViewerElement, summaryPayload }) => (
        <div className="space-y-4 text-sm text-slate-600">
          <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
            <div className="font-medium text-slate-900">Outdoor tools</div>
            <div className="mt-1">Water tool rapido para authoring de espelhos d agua, fontes e bordas molhadas.</div>
            <div className="mt-3 flex flex-wrap gap-2">
              <Button type="button" onClick={() => void createWaterTool(reloadWorkspace)} disabled={toolBusy}>
                {toolBusy ? 'Criando water feature...' : 'Water tool'}
              </Button>
            </div>
            <div className="mt-3 rounded-lg border border-slate-200 bg-white p-3 text-sm text-slate-700">
              {toolMessage}
            </div>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-4">
            <div className="font-medium text-slate-900">Confianca de authoring</div>
            <div className="mt-2">
              Selecao ativa: {selectedViewerElement ? `${String(selectedViewerElement.id)} | ${String(selectedViewerElement.type || 'elemento')}` : 'nenhuma'}.
            </div>
            <div className="mt-2">
              Volume total: {Number(
                (summaryPayload?.quantities?.pool_volume_m3 ?? 0) +
                (summaryPayload?.quantities?.spa_volume_m3 ?? 0) +
                (summaryPayload?.quantities?.water_feature_volume_m3 ?? 0)
              ).toFixed(1)} m3
            </div>
            <div className="mt-2">
              Hooks ativos: {[
                ...(itemsByResource.pools ?? []),
                ...(itemsByResource.spas ?? []),
                ...(itemsByResource.waterFeatures ?? []),
              ].filter((item) => item.hydraulic_hook_id || item.electrical_hook_id).length}
            </div>
          </div>
          <div className="space-y-2 text-sm text-slate-600">
            <div className="font-medium text-slate-900">Outdoor schema Naiade</div>
            <div>
              Piscinas, spas e elementos d agua agora carregam `pool_type/spa_type`, integracao com deck,
              hints de impermeabilizacao e hooks multiplos para Netuno e Jupiter.
            </div>
            <div>
              Itens carregados: {itemsByResource.pools?.length ?? 0} piscinas, {itemsByResource.spas?.length ?? 0} spas e{' '}
              {itemsByResource.waterFeatures?.length ?? 0} elementos aquaticos.
            </div>
          </div>
        </div>
      )}
    />
  )
}
