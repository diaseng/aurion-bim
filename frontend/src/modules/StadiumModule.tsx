import React from 'react'
import { Button } from '@/components/ui'
import { apiClient } from '@/api/client'
import { DisciplineWorkspace, type DisciplineResourceConfig } from './shared/DisciplineWorkspace'
import { numberValue, point3, textValue } from './shared/configHelpers'
import { buildStadiumViewerScene } from './shared/environmentScene'

function safeNumber(value: unknown, fallback = 0): number {
  const numeric = Number(value)
  return Number.isFinite(numeric) ? numeric : fallback
}

const resources: DisciplineResourceConfig[] = [
  {
    key: 'courts',
    label: 'Quadras',
    endpoint: '/stadium/courts',
    idPrefix: 'COURT',
    description: 'Quadras esportivas com posicao, marcacao, zonas de apoio e hooks de iluminacao/drenagem.',
    allowDelete: true,
    extractItems: (payload) => payload?.courts ?? [],
    buildFormValues: (item) => {
      const dimensions = Array.isArray(item?.dimensions) ? item.dimensions : [28, 15]
      const position = Array.isArray(item?.position) ? item.position : [0, 0, 0]
      return {
        id: String(item?.id || ''),
        sport_type: String(item?.sport_type || 'futsal'),
        length_m: String(dimensions[0] ?? 28),
        width_m: String(dimensions[1] ?? 15),
        position_x: String(position[0] ?? 0),
        position_y: String(position[1] ?? 0),
        position_z: String(position[2] ?? 0),
        surface_type: String(item?.surface_type || 'synthetic'),
        court_marking: String(item?.court_marking || 'multi_sport'),
        spectator_support: String(item?.spectator_support || 'bleacher_light'),
        surrounding_zone: String(item?.surrounding_zone || 'outdoor_sports'),
      }
    },
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'sport_type', label: 'Esporte', defaultValue: 'futsal' },
      { name: 'length_m', label: 'Comprimento', type: 'number', step: '0.1', defaultValue: '28' },
      { name: 'width_m', label: 'Largura', type: 'number', step: '0.1', defaultValue: '15' },
      { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'surface_type', label: 'Superficie', defaultValue: 'synthetic' },
      { name: 'court_marking', label: 'Marcacao', defaultValue: 'multi_sport' },
      { name: 'spectator_support', label: 'Apoio', defaultValue: 'bleacher_light' },
      { name: 'surrounding_zone', label: 'Entorno', defaultValue: 'outdoor_sports' },
    ],
    buildPayload: (values) => ({
      id: textValue(values, 'id'),
      sport_type: textValue(values, 'sport_type', 'futsal'),
      dimensions: [numberValue(values, 'length_m', 28), numberValue(values, 'width_m', 15)],
      position: point3(values, 'position', [0, 0, 0]),
      surface_type: textValue(values, 'surface_type', 'synthetic'),
      court_marking: textValue(values, 'court_marking', 'multi_sport'),
      spectator_support: textValue(values, 'spectator_support', 'bleacher_light'),
      surrounding_zone: textValue(values, 'surrounding_zone', 'outdoor_sports'),
      lighting_hook_ids: [],
      drainage_hook_ids: [],
    }),
    itemSummary: (item) => {
      const dimensions = Array.isArray(item?.dimensions) ? item.dimensions : []
      return `${item.sport_type} | ${dimensions[0] ?? 0} x ${dimensions[1] ?? 0} m | ${item.court_marking || item.surface_type}`
    },
  },
  {
    key: 'equipment',
    label: 'Equipamentos',
    endpoint: '/stadium/equipment',
    idPrefix: 'EQP',
    description: 'Equipamentos esportivos com zona de apoio e hooks de infraestrutura.',
    allowDelete: true,
    extractItems: (payload) => payload?.equipment ?? [],
    buildFormValues: (item) => {
      const position = Array.isArray(item?.position) ? item.position : [0, 0, 0]
      const dimensions = Array.isArray(item?.dimensions) ? item.dimensions : [2, 0.6, 1.2]
      return {
        id: String(item?.id || ''),
        type: String(item?.type || 'goal'),
        position_x: String(position[0] ?? 0),
        position_y: String(position[1] ?? 0),
        position_z: String(position[2] ?? 0),
        length_m: String(dimensions[0] ?? 2),
        depth_m: String(dimensions[1] ?? 0.6),
        height_m: String(dimensions[2] ?? 1.2),
        support_zone: String(item?.support_zone || 'sideline'),
        lighting_hook_id: String(item?.lighting_hook_id || 'LGT_MAIN'),
        drainage_hook_id: String(item?.drainage_hook_id || 'DRN_MAIN'),
      }
    },
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'type', label: 'Tipo', defaultValue: 'goal' },
      { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'length_m', label: 'Comprimento', type: 'number', step: '0.1', defaultValue: '2' },
      { name: 'depth_m', label: 'Profundidade', type: 'number', step: '0.1', defaultValue: '0.6' },
      { name: 'height_m', label: 'Altura', type: 'number', step: '0.1', defaultValue: '1.2' },
      { name: 'support_zone', label: 'Support zone', defaultValue: 'sideline' },
      { name: 'lighting_hook_id', label: 'Lighting hook', defaultValue: 'LGT_MAIN' },
      { name: 'drainage_hook_id', label: 'Drainage hook', defaultValue: 'DRN_MAIN' },
    ],
    buildPayload: (values) => ({
      id: textValue(values, 'id'),
      type: textValue(values, 'type', 'goal'),
      position: point3(values, 'position', [0, 0, 0]),
      dimensions: [
        numberValue(values, 'length_m', 2),
        numberValue(values, 'depth_m', 0.6),
        numberValue(values, 'height_m', 1.2),
      ],
      support_zone: textValue(values, 'support_zone', 'sideline'),
      lighting_hook_id: textValue(values, 'lighting_hook_id', 'LGT_MAIN'),
      drainage_hook_id: textValue(values, 'drainage_hook_id', 'DRN_MAIN'),
    }),
    itemSummary: (item) => {
      const dimensions = Array.isArray(item?.dimensions) ? item.dimensions : []
      return `${item.type} | ${dimensions[0] ?? 0} x ${dimensions[1] ?? 0} x ${dimensions[2] ?? 0} m`
    },
  },
  {
    key: 'lighting',
    label: 'Iluminacao',
    endpoint: '/stadium/lighting',
    idPrefix: 'LGT',
    description: 'Iluminacao esportiva com grupo, altura do poste e gancho de drenagem.',
    allowDelete: true,
    extractItems: (payload) => payload?.lighting ?? [],
    buildFormValues: (item) => {
      const position = Array.isArray(item?.position) ? item.position : [0, 0, 0]
      return {
        id: String(item?.id || ''),
        type: String(item?.type || 'floodlight'),
        position_x: String(position[0] ?? 0),
        position_y: String(position[1] ?? 0),
        position_z: String(position[2] ?? 0),
        power_watts: String(item?.power_watts ?? 1200),
        coverage_area: String(item?.coverage_area ?? 120),
        pole_height_m: String(item?.pole_height_m ?? 12),
        lighting_hook_group: String(item?.lighting_hook_group || 'field_main'),
        drainage_hook_id: String(item?.drainage_hook_id || 'DRN_MAIN'),
        support_zone: String(item?.support_zone || 'perimeter'),
      }
    },
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'type', label: 'Tipo', defaultValue: 'floodlight' },
      { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'power_watts', label: 'Potencia', type: 'number', step: '1', defaultValue: '1200' },
      { name: 'coverage_area', label: 'Cobertura', type: 'number', step: '0.1', defaultValue: '120' },
      { name: 'pole_height_m', label: 'Altura poste', type: 'number', step: '0.1', defaultValue: '12' },
      { name: 'lighting_hook_group', label: 'Grupo', defaultValue: 'field_main' },
      { name: 'drainage_hook_id', label: 'Drainage hook', defaultValue: 'DRN_MAIN' },
      { name: 'support_zone', label: 'Zona', defaultValue: 'perimeter' },
    ],
    buildPayload: (values) => ({
      id: textValue(values, 'id'),
      type: textValue(values, 'type', 'floodlight'),
      position: point3(values, 'position', [0, 0, 0]),
      power_watts: numberValue(values, 'power_watts', 1200),
      coverage_area: numberValue(values, 'coverage_area', 120),
      pole_height_m: numberValue(values, 'pole_height_m', 12),
      lighting_hook_group: textValue(values, 'lighting_hook_group', 'field_main'),
      drainage_hook_id: textValue(values, 'drainage_hook_id', 'DRN_MAIN'),
      support_zone: textValue(values, 'support_zone', 'perimeter'),
    }),
    itemSummary: (item) =>
      `${item.type} | ${item.power_watts} W | grupo ${item.lighting_hook_group || '-'}`,
  },
  {
    key: 'supportZones',
    label: 'Support zones',
    endpoint: '/stadium/support-zones',
    idPrefix: 'SUP',
    description: 'Zonas de apoio, espectadores e servicos que organizam o entorno esportivo outdoor.',
    allowDelete: true,
    extractItems: (payload) => payload?.items ?? [],
    buildFormValues: (item) => ({
      id: String(item?.id || ''),
      name: String(item?.name || 'Support zone'),
      zone_type: String(item?.zone_type || 'support_zone'),
      points: JSON.stringify(item?.points ?? [[0, 0], [8, 0], [8, 3], [0, 3]]),
      sport_type: String(item?.sport_type || 'multi_sport'),
      spectator_support: String(item?.spectator_support || 'bleacher_light'),
      maintenance_hint: String(item?.maintenance_hint || 'inspecao_trimestral'),
    }),
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'name', label: 'Nome', defaultValue: 'Support zone' },
      { name: 'zone_type', label: 'Tipo', defaultValue: 'support_zone' },
      { name: 'points', label: 'Pontos JSON', defaultValue: '[[0,0],[8,0],[8,3],[0,3]]' },
      { name: 'sport_type', label: 'Esporte', defaultValue: 'multi_sport' },
      { name: 'spectator_support', label: 'Apoio', defaultValue: 'bleacher_light' },
      { name: 'maintenance_hint', label: 'Manutencao', defaultValue: 'inspecao_trimestral' },
    ],
    buildPayload: (values) => {
      let points: Array<Array<number>> = [[0, 0], [8, 0], [8, 3], [0, 3]]
      try {
        const parsed = JSON.parse(String(values.points || '[]'))
        if (Array.isArray(parsed)) {
          points = parsed as Array<Array<number>>
        }
      } catch {
        // keep default polygon
      }
      return {
        id: textValue(values, 'id'),
        name: textValue(values, 'name', 'Support zone'),
        zone_type: textValue(values, 'zone_type', 'support_zone'),
        points,
        sport_type: textValue(values, 'sport_type', 'multi_sport'),
        spectator_support: textValue(values, 'spectator_support', 'bleacher_light'),
        maintenance_hint: textValue(values, 'maintenance_hint', 'inspecao_trimestral'),
      }
    },
    itemSummary: (item) =>
      `${item.zone_type} | ${(item.points ?? []).length} ponto(s) | ${item.spectator_support || '-'}`,
  },
  {
    key: 'outdoorAssets',
    label: 'Outdoor assets',
    endpoint: '/stadium/outdoor-assets',
    idPrefix: 'OUT',
    description: 'Arquibancadas leves, sinalizacao, mobiliario e apoios outdoor integrados ao viewer e ao catalogo.',
    allowDelete: true,
    extractItems: (payload) => payload?.items ?? [],
    buildFormValues: (item) => ({
      id: String(item?.id || ''),
      type: String(item?.type || 'bleacher'),
      position_x: String(item?.position?.[0] ?? 0),
      position_y: String(item?.position?.[1] ?? 0),
      position_z: String(item?.position?.[2] ?? 0),
      width_m: String(item?.width_m ?? 2.4),
      depth_m: String(item?.depth_m ?? 1.2),
      height_m: String(item?.height_m ?? 1.1),
      rotation_deg: String(item?.rotation_deg ?? 0),
      support_zone: String(item?.support_zone || 'SUPPORT_01'),
      lighting_hook_group: String(item?.lighting_hook_group || 'field_main'),
      drainage_hook_id: String(item?.drainage_hook_id || 'DRN_MAIN'),
      maintenance_hint: String(item?.maintenance_hint || 'inspecao_trimestral'),
      sinapi_code: String(item?.sinapi_code || ''),
    }),
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'type', label: 'Tipo', defaultValue: 'bleacher' },
      { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'width_m', label: 'Largura', type: 'number', step: '0.1', defaultValue: '2.4' },
      { name: 'depth_m', label: 'Profundidade', type: 'number', step: '0.1', defaultValue: '1.2' },
      { name: 'height_m', label: 'Altura', type: 'number', step: '0.1', defaultValue: '1.1' },
      { name: 'rotation_deg', label: 'Rotacao', type: 'number', step: '1', defaultValue: '0' },
      { name: 'support_zone', label: 'Support zone', defaultValue: 'SUPPORT_01' },
      { name: 'lighting_hook_group', label: 'Lighting', defaultValue: 'field_main' },
      { name: 'drainage_hook_id', label: 'Drainage', defaultValue: 'DRN_MAIN' },
      { name: 'maintenance_hint', label: 'Manutencao', defaultValue: 'inspecao_trimestral' },
      { name: 'sinapi_code', label: 'SINAPI', defaultValue: '' },
    ],
    buildPayload: (values) => ({
      id: textValue(values, 'id'),
      type: textValue(values, 'type', 'bleacher'),
      position: point3(values, 'position', [0, 0, 0]),
      width_m: numberValue(values, 'width_m', 2.4),
      depth_m: numberValue(values, 'depth_m', 1.2),
      height_m: numberValue(values, 'height_m', 1.1),
      rotation_deg: numberValue(values, 'rotation_deg', 0),
      support_zone: textValue(values, 'support_zone', 'SUPPORT_01'),
      lighting_hook_group: textValue(values, 'lighting_hook_group', 'field_main'),
      drainage_hook_id: textValue(values, 'drainage_hook_id', 'DRN_MAIN'),
      maintenance_hint: textValue(values, 'maintenance_hint', 'inspecao_trimestral'),
      sinapi_code: textValue(values, 'sinapi_code'),
    }),
    itemSummary: (item) =>
      `${item.type} | ${item.width_m} x ${item.depth_m} m | zona ${item.support_zone || '-'}`,
  },
]

function metrics(_: any, itemsByResource: Record<string, any[]>) {
  const courts = itemsByResource.courts ?? []
  const equipmentItems = itemsByResource.equipment ?? []
  const lightingSystems = itemsByResource.lighting ?? []
  const supportZones = itemsByResource.supportZones ?? []
  const outdoorAssets = itemsByResource.outdoorAssets ?? []
  const totalLightingPower = lightingSystems.reduce(
    (sum, item) => sum + safeNumber(item?.power_watts, 0),
    0
  )
  const totalCoverage = lightingSystems.reduce(
    (sum, item) => sum + safeNumber(item?.coverage_area, 0),
    0
  )

  return [
    { label: 'Quadras', value: String(courts.length) },
    { label: 'Support zones', value: String(supportZones.length) },
    { label: 'Outdoor assets', value: String(outdoorAssets.length) },
    { label: 'Equipamentos', value: String(equipmentItems.length) },
    { label: 'Iluminacao', value: String(lightingSystems.length) },
    { label: 'Potencia', value: `${totalLightingPower.toFixed(0)} W` },
    { label: 'Cobertura', value: `${totalCoverage.toFixed(1)} m2` },
  ]
}

export const StadiumModule: React.FC = () => {
  const [toolBusy, setToolBusy] = React.useState('')
  const [toolMessage, setToolMessage] = React.useState(
    'Use os atalhos para criar support zones e ativos outdoor sem sair do fluxo esportivo.'
  )

  const createSupportZoneTool = async (reloadWorkspace: () => Promise<void>) => {
    setToolBusy('support')
    const response = await apiClient.post('/stadium/support-zones', {
      id: `SUP_TOOL_${Date.now().toString(36).toUpperCase()}`,
      name: 'Zona de apoio espectadores',
      zone_type: 'spectator_support_zone',
      points: [[0, 0], [10, 0], [10, 3.2], [0, 3.2]],
      sport_type: 'multi_sport',
      spectator_support: 'bleacher_light',
      maintenance_hint: 'inspecao_trimestral',
    })
    setToolBusy('')
    if (response.error) {
      setToolMessage(response.error)
      return
    }
    await reloadWorkspace()
    setToolMessage('Support zone criada para arquibancada leve e apoio do entorno esportivo.')
  }

  const createOutdoorAssetTool = async (reloadWorkspace: () => Promise<void>) => {
    setToolBusy('asset')
    const response = await apiClient.post('/stadium/outdoor-assets', {
      id: `OUT_TOOL_${Date.now().toString(36).toUpperCase()}`,
      type: 'bleacher',
      position: [4.2, 7.8, 0],
      width_m: 3.2,
      depth_m: 1.6,
      height_m: 1.4,
      rotation_deg: 0,
      support_zone: 'SUPPORT_01',
      lighting_hook_group: 'field_main',
      drainage_hook_id: 'DRN_MAIN',
      maintenance_hint: 'inspecao_trimestral',
    })
    setToolBusy('')
    if (response.error) {
      setToolMessage(response.error)
      return
    }
    await reloadWorkspace()
    setToolMessage('Outdoor asset criado para apoio esportivo e showcase do viewer.')
  }

  return (
    <DisciplineWorkspace
      title="Stadium"
      subtitle="Fluxo outdoor esportivo com quadras, support zones, equipamentos, ativos de apoio, iluminacao e entorno integrado ao catalogo."
      uiMode="minimal"
      resources={resources}
      authoringKit={{
        createTools: ['Quadra', 'Support zone', 'Equipamento', 'Iluminacao'],
        modifyTools: ['Mover ativo', 'Snap por zona', 'Ajustar suporte', 'Reposicionar entorno'],
        analyzeTools: ['Cobertura de luz', 'Apoio esportivo', 'Hooks drenagem', 'Warnings'],
        defaultMode: 'editar quadra e zonas de apoio com ativos posicionados',
        spatialEditingHint: 'Stadium usa o viewer para editar quadra, suporte e iluminacao em conjunto, deixando o fluxo esportivo mais proximo de authoring do que de cadastro isolado.',
      }}
      buildScene={(itemsByResource) =>
        buildStadiumViewerScene(
          itemsByResource.courts ?? [],
          itemsByResource.equipment ?? [],
          itemsByResource.lighting ?? [],
          itemsByResource.supportZones ?? [],
          itemsByResource.outdoorAssets ?? []
        )
      }
      getMetrics={metrics}
      renderAuxPanel={({ itemsByResource, reloadWorkspace, selectedViewerElement }) => (
        <div className="space-y-4 text-sm text-slate-600">
          <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
            <div className="font-medium text-slate-900">Outdoor tools</div>
            <div className="mt-1">Atalhos para support zones e ativos outdoor no fluxo esportivo.</div>
            <div className="mt-3 flex flex-wrap gap-2">
              <Button type="button" onClick={() => void createSupportZoneTool(reloadWorkspace)} disabled={toolBusy === 'support'}>
                {toolBusy === 'support' ? 'Criando support zone...' : 'Support zone tool'}
              </Button>
              <Button type="button" variant="outline" onClick={() => void createOutdoorAssetTool(reloadWorkspace)} disabled={toolBusy === 'asset'}>
                {toolBusy === 'asset' ? 'Criando asset outdoor...' : 'Outdoor asset tool'}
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
              Quadras: {itemsByResource.courts?.length ?? 0} | support zones: {itemsByResource.supportZones?.length ?? 0} | assets:{' '}
              {itemsByResource.outdoorAssets?.length ?? 0}
            </div>
            <div className="mt-2">
              Equipamentos: {itemsByResource.equipment?.length ?? 0} | iluminacao: {itemsByResource.lighting?.length ?? 0}
            </div>
          </div>
          <div className="space-y-2 text-sm text-slate-600">
            <div className="font-medium text-slate-900">Outdoor schema Stadium</div>
            <div>
              Quadras agora aceitam posicao real, marcacao, zonas de apoio, hooks de iluminacao/drenagem e
              melhor leitura do entorno esportivo.
            </div>
            <div>
              Itens carregados: {itemsByResource.courts?.length ?? 0} quadras, {itemsByResource.supportZones?.length ?? 0} support zones,{' '}
              {itemsByResource.outdoorAssets?.length ?? 0} assets outdoor, {itemsByResource.equipment?.length ?? 0} equipamentos e{' '}
              {itemsByResource.lighting?.length ?? 0} sistemas de iluminacao.
            </div>
          </div>
        </div>
      )}
    />
  )
}
