import React from 'react'
import { apiClient } from '@/api/client'
import { Button } from '@/components/ui'
import { DisciplineWorkspace, type DisciplineResourceConfig } from './shared/DisciplineWorkspace'
import { AiUserAssistPanel } from './shared/AiUserAssistPanel'
import { numberValue, point3, textValue } from './shared/configHelpers'
import { buildFloraViewerScene } from './shared/environmentScene'

function safeNumber(value: unknown, fallback = 0): number {
  const numeric = Number(value)
  return Number.isFinite(numeric) ? numeric : fallback
}

function isPermeableTerrain(type: unknown): boolean {
  const normalized = String(type || '').toLowerCase()
  return (
    normalized.includes('lawn') ||
    normalized.includes('garden') ||
    normalized.includes('bosque') ||
    normalized.includes('permeable') ||
    normalized.includes('rain') ||
    normalized.includes('plant')
  )
}

const landscapeTemplates = [
  {
    id: 'residential_garden',
    title: 'Jardim residencial',
    scope: 'canteiros, gramado, irrigacao, deck e iluminacao externa leve',
  },
  {
    id: 'plaza',
    title: 'Praca',
    scope: 'caminhos, areas permeaveis, arborizacao urbana, mobiliario e playground',
  },
  {
    id: 'park',
    title: 'Parque linear',
    scope: 'trilhas, bosques, mobiliario urbano, drenagem superficial e lagos ornamentais',
  },
  {
    id: 'campus_club',
    title: 'Campus / clube',
    scope: 'pergolados, decks, acessos, entorno esportivo e irrigacao setorizada',
  },
]

const resources: DisciplineResourceConfig[] = [
  {
    key: 'plants',
    label: 'Vegetacao e arborizacao',
    endpoint: '/flora/plants',
    idPrefix: 'PLANT',
    description:
      'Arvores, macicos e arborizacao com especie, posicao, altura e raio de copa usando o backend real de Flora.',
    allowDelete: true,
    extractItems: (payload) => payload?.plants ?? [],
    buildFormValues: (item) => ({
      id: String(item?.id || ''),
      species: String(item?.species || ''),
      position_x: String(item?.position?.[0] ?? 0),
      position_y: String(item?.position?.[1] ?? 0),
      position_z: String(item?.position?.[2] ?? 0),
      height: String(item?.height ?? 3.5),
      canopy_radius: String(item?.canopy_radius ?? 1.4),
      zone_id: String(item?.zone_id || 'PLANTING_01'),
      species_group: String(item?.species_group || 'arborizacao_urbana'),
      biome: String(item?.biome || 'mata_atlantica'),
      maintenance_hint: String(item?.maintenance_hint || 'poda_semestral'),
      shading_hint: String(item?.shading_hint || 'sombra_parcial'),
      sinapi_code: String(item?.sinapi_code || ''),
    }),
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'species', label: 'Especie', defaultValue: 'ipe_amarelo' },
      { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'height', label: 'Altura', type: 'number', step: '0.1', defaultValue: '4.5' },
      { name: 'canopy_radius', label: 'Raio copa', type: 'number', step: '0.1', defaultValue: '1.8' },
      { name: 'zone_id', label: 'Planting zone', defaultValue: 'PLANTING_01' },
      { name: 'species_group', label: 'Grupo', defaultValue: 'arborizacao_urbana' },
      { name: 'biome', label: 'Bioma', defaultValue: 'mata_atlantica' },
      { name: 'maintenance_hint', label: 'Manutencao', defaultValue: 'poda_semestral' },
      { name: 'shading_hint', label: 'Sombreamento', defaultValue: 'sombra_parcial' },
      { name: 'sinapi_code', label: 'SINAPI', defaultValue: '' },
    ],
    buildPayload: (values) => ({
      id: textValue(values, 'id'),
      species: textValue(values, 'species', 'ipe_amarelo'),
      position: point3(values, 'position', [0, 0, 0]),
      height: numberValue(values, 'height', 4.5),
      canopy_radius: numberValue(values, 'canopy_radius', 1.8),
      zone_id: textValue(values, 'zone_id', 'PLANTING_01'),
      species_group: textValue(values, 'species_group', 'arborizacao_urbana'),
      biome: textValue(values, 'biome', 'mata_atlantica'),
      maintenance_hint: textValue(values, 'maintenance_hint', 'poda_semestral'),
      shading_hint: textValue(values, 'shading_hint', 'sombra_parcial'),
      sinapi_code: textValue(values, 'sinapi_code'),
    }),
    itemSummary: (item) =>
      `${item.species} | h ${item.height} m | zona ${item.zone_id || '-'} | copa ${item.canopy_radius} m`,
  },
  {
    key: 'zones',
    label: 'Zones outdoor',
    endpoint: '/flora/zones',
    idPrefix: 'ZONE',
    description:
      'Planting zones, hardscape zones e irrigation zones persistentes com hints de manutencao, permeabilidade e sombra.',
    allowDelete: true,
    extractItems: (payload) => payload?.items ?? [],
    buildFormValues: (item) => ({
      id: String(item?.id || ''),
      name: String(item?.name || 'Zona outdoor'),
      zone_type: String(item?.zone_type || 'planting_zone'),
      points: JSON.stringify(item?.points ?? [[0, 0], [6, 0], [6, 4], [0, 4]]),
      preset: String(item?.preset || 'park_zone'),
      maintenance_hint: String(item?.maintenance_hint || 'poda_semestral'),
      permeability_hint: String(item?.permeability_hint || 'semi_permeavel'),
      shading_hint: String(item?.shading_hint || 'sombra_parcial'),
      species_grouping: String(item?.species_grouping || 'arborizacao_brasileira'),
      irrigation_hint: String(item?.irrigation_hint || 'setor_a'),
    }),
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'name', label: 'Nome', defaultValue: 'Zona outdoor' },
      { name: 'zone_type', label: 'Tipo', defaultValue: 'planting_zone' },
      { name: 'points', label: 'Pontos JSON', defaultValue: '[[0,0],[6,0],[6,4],[0,4]]' },
      { name: 'preset', label: 'Preset', defaultValue: 'park_zone' },
      { name: 'maintenance_hint', label: 'Manutencao', defaultValue: 'poda_semestral' },
      { name: 'permeability_hint', label: 'Permeabilidade', defaultValue: 'semi_permeavel' },
      { name: 'shading_hint', label: 'Sombra', defaultValue: 'sombra_parcial' },
      { name: 'species_grouping', label: 'Agrupamento', defaultValue: 'arborizacao_brasileira' },
      { name: 'irrigation_hint', label: 'Irrigacao', defaultValue: 'setor_a' },
    ],
    buildPayload: (values) => {
      let points: Array<Array<number>> = [[0, 0], [6, 0], [6, 4], [0, 4]]
      try {
        const parsed = JSON.parse(String(values.points || '[]'))
        if (Array.isArray(parsed)) {
          points = parsed as Array<Array<number>>
        }
      } catch {
        // keep default footprint
      }
      return {
        id: textValue(values, 'id'),
        name: textValue(values, 'name', 'Zona outdoor'),
        zone_type: textValue(values, 'zone_type', 'planting_zone'),
        points,
        module: 'flora',
        preset: textValue(values, 'preset', 'park_zone'),
        maintenance_hint: textValue(values, 'maintenance_hint', 'poda_semestral'),
        permeability_hint: textValue(values, 'permeability_hint', 'semi_permeavel'),
        shading_hint: textValue(values, 'shading_hint', 'sombra_parcial'),
        species_grouping: textValue(values, 'species_grouping', 'arborizacao_brasileira'),
        irrigation_hint: textValue(values, 'irrigation_hint', 'setor_a'),
      }
    },
    itemSummary: (item) =>
      `${item.zone_type} | ${item.name} | ${(item.points ?? []).length} ponto(s)`,
  },
  {
    key: 'hardscape',
    label: 'Hardscape authoring',
    endpoint: '/flora/hardscape',
    idPrefix: 'HARD',
    description:
      'Insercao de caminhos, calcadas, decks, pergolados, playgrounds, drenagem e outros elementos de implantacao com posicao real.',
    allowDelete: true,
    extractItems: (payload) => payload?.items ?? [],
    buildFormValues: (item) => ({
      id: String(item?.id || ''),
      type: String(item?.type || 'sidewalk'),
      position_x: String(item?.position?.[0] ?? 0),
      position_y: String(item?.position?.[1] ?? 0),
      position_z: String(item?.position?.[2] ?? 0),
      width_m: String(item?.width_m ?? 4),
      depth_m: String(item?.depth_m ?? 2.4),
      height_m: String(item?.height_m ?? 0.12),
      rotation_deg: String(item?.rotation_deg ?? 0),
      zone_id: String(item?.zone_id || 'HARDSCAPE_01'),
      group_id: String(item?.group_id || 'OUTDOOR_SET_01'),
      align_to_terrain: String(item?.align_to_terrain ?? true),
      maintenance_hint: String(item?.maintenance_hint || 'limpeza_mensal'),
      permeability_hint: String(item?.permeability_hint || 'semi_permeavel'),
      shading_hint: String(item?.shading_hint || 'sol_pleno'),
      sinapi_code: String(item?.sinapi_code || ''),
    }),
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'type', label: 'Tipo', defaultValue: 'sidewalk' },
      { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'width_m', label: 'Largura', type: 'number', step: '0.1', defaultValue: '4' },
      { name: 'depth_m', label: 'Profundidade', type: 'number', step: '0.1', defaultValue: '2.4' },
      { name: 'height_m', label: 'Altura', type: 'number', step: '0.01', defaultValue: '0.12' },
      { name: 'rotation_deg', label: 'Rotacao', type: 'number', step: '1', defaultValue: '0' },
      { name: 'zone_id', label: 'Zone', defaultValue: 'HARDSCAPE_01' },
      { name: 'group_id', label: 'Grupo', defaultValue: 'OUTDOOR_SET_01' },
      { name: 'align_to_terrain', label: 'Terreno', defaultValue: 'true' },
      { name: 'maintenance_hint', label: 'Manutencao', defaultValue: 'limpeza_mensal' },
      { name: 'permeability_hint', label: 'Permeabilidade', defaultValue: 'semi_permeavel' },
      { name: 'shading_hint', label: 'Sombra', defaultValue: 'sol_pleno' },
      { name: 'sinapi_code', label: 'SINAPI', defaultValue: '' },
    ],
    buildPayload: (values) => ({
      id: textValue(values, 'id'),
      type: textValue(values, 'type', 'sidewalk'),
      position: point3(values, 'position', [0, 0, 0]),
      width_m: numberValue(values, 'width_m', 4),
      depth_m: numberValue(values, 'depth_m', 2.4),
      height_m: numberValue(values, 'height_m', 0.12),
      rotation_deg: numberValue(values, 'rotation_deg', 0),
      zone_id: textValue(values, 'zone_id', 'HARDSCAPE_01'),
      group_id: textValue(values, 'group_id', 'OUTDOOR_SET_01'),
      align_to_terrain: textValue(values, 'align_to_terrain', 'true') !== 'false',
      maintenance_hint: textValue(values, 'maintenance_hint', 'limpeza_mensal'),
      permeability_hint: textValue(values, 'permeability_hint', 'semi_permeavel'),
      shading_hint: textValue(values, 'shading_hint', 'sol_pleno'),
      sinapi_code: textValue(values, 'sinapi_code'),
    }),
    itemSummary: (item) =>
      `${item.type} | zona ${item.zone_id || '-'} | ${item.width_m} x ${item.depth_m} m`,
  },
  {
    key: 'furniture',
    label: 'Mobiliario outdoor',
    endpoint: '/flora/furniture',
    idPrefix: 'FURN',
    description:
      'Insercao de bancos, floreiras, postes, sinalizacao e outros apoios urbanos com rotacao e agrupamento simples.',
    allowDelete: true,
    extractItems: (payload) => payload?.items ?? [],
    buildFormValues: (item) => ({
      id: String(item?.id || ''),
      type: String(item?.type || 'bench'),
      position_x: String(item?.position?.[0] ?? 0),
      position_y: String(item?.position?.[1] ?? 0),
      position_z: String(item?.position?.[2] ?? 0),
      width_m: String(item?.width_m ?? 1.6),
      depth_m: String(item?.depth_m ?? 0.8),
      height_m: String(item?.height_m ?? 1),
      rotation_deg: String(item?.rotation_deg ?? 0),
      zone_id: String(item?.zone_id || 'FURNITURE_01'),
      group_id: String(item?.group_id || 'OUTDOOR_SET_01'),
      maintenance_hint: String(item?.maintenance_hint || 'inspecao_semestral'),
      sinapi_code: String(item?.sinapi_code || ''),
    }),
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'type', label: 'Tipo', defaultValue: 'bench' },
      { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'width_m', label: 'Largura', type: 'number', step: '0.1', defaultValue: '1.6' },
      { name: 'depth_m', label: 'Profundidade', type: 'number', step: '0.1', defaultValue: '0.8' },
      { name: 'height_m', label: 'Altura', type: 'number', step: '0.1', defaultValue: '1' },
      { name: 'rotation_deg', label: 'Rotacao', type: 'number', step: '1', defaultValue: '0' },
      { name: 'zone_id', label: 'Zone', defaultValue: 'FURNITURE_01' },
      { name: 'group_id', label: 'Grupo', defaultValue: 'OUTDOOR_SET_01' },
      { name: 'maintenance_hint', label: 'Manutencao', defaultValue: 'inspecao_semestral' },
      { name: 'sinapi_code', label: 'SINAPI', defaultValue: '' },
    ],
    buildPayload: (values) => ({
      id: textValue(values, 'id'),
      type: textValue(values, 'type', 'bench'),
      position: point3(values, 'position', [0, 0, 0]),
      width_m: numberValue(values, 'width_m', 1.6),
      depth_m: numberValue(values, 'depth_m', 0.8),
      height_m: numberValue(values, 'height_m', 1),
      rotation_deg: numberValue(values, 'rotation_deg', 0),
      zone_id: textValue(values, 'zone_id', 'FURNITURE_01'),
      group_id: textValue(values, 'group_id', 'OUTDOOR_SET_01'),
      maintenance_hint: textValue(values, 'maintenance_hint', 'inspecao_semestral'),
      sinapi_code: textValue(values, 'sinapi_code'),
    }),
    itemSummary: (item) =>
      `${item.type} | grupo ${item.group_id || '-'} | ${item.width_m} x ${item.depth_m} m`,
  },
  {
    key: 'irrigation',
    label: 'Irrigacao e drenagem leve',
    endpoint: '/flora/irrigation',
    idPrefix: 'IRR',
    description:
      'Setores de irrigacao, apoio para drenagem superficial e cobertura de areas externas sem alterar o contrato backend.',
    allowDelete: true,
    extractItems: (payload) => payload?.systems ?? [],
    buildFormValues: (item) => ({
      id: String(item?.id || ''),
      type: String(item?.type || 'sprinkler_park'),
      coverage_area: String(item?.coverage_area ?? 64),
      flow_rate: String(item?.flow_rate ?? 1.5),
      zone_id: String(item?.zone_id || 'IRR_01'),
      network_type: String(item?.network_type || 'setorizada'),
      schedule_hint: String(item?.schedule_hint || 'manha_e_tarde'),
      maintenance_hint: String(item?.maintenance_hint || 'limpeza_trimestral'),
      permeability_hint: String(item?.permeability_hint || 'captacao_infiltracao'),
      sinapi_code: String(item?.sinapi_code || ''),
    }),
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'type', label: 'Tipo', defaultValue: 'sprinkler_park' },
      { name: 'coverage_area', label: 'Cobertura m2', type: 'number', step: '0.1', defaultValue: '64' },
      { name: 'flow_rate', label: 'Vazao', type: 'number', step: '0.1', defaultValue: '1.5' },
      { name: 'zone_id', label: 'Irrigation zone', defaultValue: 'IRR_01' },
      { name: 'network_type', label: 'Rede', defaultValue: 'setorizada' },
      { name: 'schedule_hint', label: 'Horario', defaultValue: 'manha_e_tarde' },
      { name: 'maintenance_hint', label: 'Manutencao', defaultValue: 'limpeza_trimestral' },
      { name: 'permeability_hint', label: 'Permeabilidade', defaultValue: 'captacao_infiltracao' },
      { name: 'sinapi_code', label: 'SINAPI', defaultValue: '' },
    ],
    buildPayload: (values) => ({
      id: textValue(values, 'id'),
      type: textValue(values, 'type', 'sprinkler_park'),
      coverage_area: numberValue(values, 'coverage_area', 64),
      flow_rate: numberValue(values, 'flow_rate', 1.5),
      zone_id: textValue(values, 'zone_id', 'IRR_01'),
      network_type: textValue(values, 'network_type', 'setorizada'),
      schedule_hint: textValue(values, 'schedule_hint', 'manha_e_tarde'),
      maintenance_hint: textValue(values, 'maintenance_hint', 'limpeza_trimestral'),
      permeability_hint: textValue(values, 'permeability_hint', 'captacao_infiltracao'),
      sinapi_code: textValue(values, 'sinapi_code'),
    }),
    itemSummary: (item) =>
      `${item.type} | zona ${item.zone_id || '-'} | cobertura ${item.coverage_area} m2`,
  },
  {
    key: 'terrain',
    label: 'Solo, caminhos e implantacao',
    endpoint: '/flora/terrain',
    idPrefix: 'LAND',
    description:
      'Pisos externos, canteiros, decks, caminhos, playgrounds, pergolados e hardscape usando o campo `type` do contrato atual.',
    allowDelete: true,
    extractItems: (payload) => payload?.elements ?? [],
    buildFormValues: (item) => ({
      id: String(item?.id || ''),
      type: String(item?.type || 'plaza_path'),
      area: String(item?.area ?? 25),
      thickness: String(item?.thickness ?? 0.12),
      zone_id: String(item?.zone_id || 'HARDSCAPE_01'),
      preset: String(item?.preset || 'plaza_preset'),
      permeability_class: String(item?.permeability_class || 'semi_permeavel'),
      maintenance_hint: String(item?.maintenance_hint || 'limpeza_mensal'),
      shading_hint: String(item?.shading_hint || 'sol_pleno'),
      drainage_role: String(item?.drainage_role || 'surface_runoff'),
      hardscape_family: String(item?.hardscape_family || 'calcada_intertravada'),
      sinapi_code: String(item?.sinapi_code || ''),
    }),
    fields: [
      { name: 'id', label: 'ID' },
      { name: 'type', label: 'Tipo', defaultValue: 'plaza_path' },
      { name: 'area', label: 'Area m2', type: 'number', step: '0.1', defaultValue: '36' },
      { name: 'thickness', label: 'Espessura', type: 'number', step: '0.01', defaultValue: '0.12' },
      { name: 'zone_id', label: 'Zone', defaultValue: 'HARDSCAPE_01' },
      { name: 'preset', label: 'Preset', defaultValue: 'plaza_preset' },
      { name: 'permeability_class', label: 'Permeabilidade', defaultValue: 'semi_permeavel' },
      { name: 'maintenance_hint', label: 'Manutencao', defaultValue: 'limpeza_mensal' },
      { name: 'shading_hint', label: 'Sombreamento', defaultValue: 'sol_pleno' },
      { name: 'drainage_role', label: 'Drenagem', defaultValue: 'surface_runoff' },
      { name: 'hardscape_family', label: 'Familia', defaultValue: 'calcada_intertravada' },
      { name: 'sinapi_code', label: 'SINAPI', defaultValue: '' },
    ],
    buildPayload: (values) => ({
      id: textValue(values, 'id'),
      type: textValue(values, 'type', 'plaza_path'),
      area: numberValue(values, 'area', 36),
      thickness: numberValue(values, 'thickness', 0.12),
      zone_id: textValue(values, 'zone_id', 'HARDSCAPE_01'),
      preset: textValue(values, 'preset', 'plaza_preset'),
      permeability_class: textValue(values, 'permeability_class', 'semi_permeavel'),
      maintenance_hint: textValue(values, 'maintenance_hint', 'limpeza_mensal'),
      shading_hint: textValue(values, 'shading_hint', 'sol_pleno'),
      drainage_role: textValue(values, 'drainage_role', 'surface_runoff'),
      hardscape_family: textValue(values, 'hardscape_family', 'calcada_intertravada'),
      sinapi_code: textValue(values, 'sinapi_code'),
    }),
    itemSummary: (item) =>
      `${item.type} | zona ${item.zone_id || '-'} | area ${item.area} m2 | esp ${item.thickness} m`,
  },
]

function metrics(_: any, itemsByResource: Record<string, any[]>) {
  const plants = itemsByResource.plants ?? []
  const zones = itemsByResource.zones ?? []
  const hardscape = itemsByResource.hardscape ?? []
  const furniture = itemsByResource.furniture ?? []
  const irrigationSystems = itemsByResource.irrigation ?? []
  const terrainElements = itemsByResource.terrain ?? []
  const plantedArea = plants.reduce(
    (sum, item) => sum + Math.PI * Math.pow(safeNumber(item?.canopy_radius, 0), 2),
    0
  )
  const terrainArea =
    terrainElements.reduce((sum, item) => sum + safeNumber(item?.area, 0), 0) +
    hardscape.reduce((sum, item) => sum + safeNumber(item?.width_m, 0) * safeNumber(item?.depth_m, 0), 0)
  const irrigationCoverage = irrigationSystems.reduce(
    (sum, item) => sum + safeNumber(item?.coverage_area, 0),
    0
  )
  const permeableArea = terrainElements.reduce(
    (sum, item) => sum + (isPermeableTerrain(item?.type) ? safeNumber(item?.area, 0) : 0),
    0
  )

  return [
    { label: 'Vegetacao', value: String(plants.length) },
    { label: 'Zones', value: String(zones.length) },
    { label: 'Hardscape', value: String(hardscape.length) },
    { label: 'Mobiliario', value: String(furniture.length) },
    { label: 'Cobertura verde', value: `${plantedArea.toFixed(1)} m2` },
    { label: 'Irrigacao', value: `${irrigationCoverage.toFixed(1)} m2` },
    { label: 'Implantacao', value: `${terrainArea.toFixed(1)} m2` },
    { label: 'Area permeavel', value: `${permeableArea.toFixed(1)} m2` },
  ]
}

export const FloraModule: React.FC = () => {
  const [plantDatabase, setPlantDatabase] = React.useState<any[]>([])
  const [toolBusy, setToolBusy] = React.useState('')
  const [toolMessage, setToolMessage] = React.useState(
    'Use os atalhos de authoring para pintar vegetacao, criar trilhas e definir zones outdoor.'
  )

  React.useEffect(() => {
    let active = true
    void apiClient.get<any>('/flora/plant-database').then((response) => {
      if (!active || response.error) {
        return
      }
      setPlantDatabase(response.data?.plants ?? [])
    })
    return () => {
      active = false
    }
  }, [])

  const paintVegetation = async (reloadWorkspace: () => Promise<void>) => {
    setToolBusy('vegetation')
    const fallbackSpecies = ['ipe_amarelo', 'jabuticabeira', 'palmeira_real', 'agapanto']
    const cluster = (plantDatabase.slice(0, 4).map((item) => String(item?.name || item?.species || item?.id)) || []).filter(Boolean)
    const speciesList = cluster.length ? cluster : fallbackSpecies
    for (const [index, species] of speciesList.entries()) {
      const response = await apiClient.post('/flora/plants', {
        id: `PAINT_PLANT_${Date.now().toString(36).toUpperCase()}_${index + 1}`,
        species,
        position: [2 + index * 2.4, 4 + (index % 2) * 1.6, 0],
        height: 3.5 + index * 0.4,
        canopy_radius: 1.2 + index * 0.15,
        zone_id: 'PAINTED_VEGETATION',
        species_group: 'paint_cluster',
        biome: 'mata_atlantica',
        maintenance_hint: 'irrigacao_inicial_e_poda_leve',
        shading_hint: 'sombra_parcial',
      })
      if (response.error) {
        setToolBusy('')
        setToolMessage(response.error)
        return
      }
    }
    setToolBusy('')
    await reloadWorkspace()
    setToolMessage('Paint vegetation aplicou um cluster vegetal inicial com especies brasileiras.')
  }

  const createPathTool = async (reloadWorkspace: () => Promise<void>) => {
    setToolBusy('path')
    const response = await apiClient.post('/flora/hardscape', {
      id: `PATH_${Date.now().toString(36).toUpperCase()}`,
      type: 'landscape_path',
      position: [6, 2, 0],
      width_m: 6.5,
      depth_m: 1.8,
      height_m: 0.12,
      rotation_deg: 12,
      zone_id: 'PATH_ZONE_01',
      group_id: 'OUTDOOR_PATHS',
      align_to_terrain: true,
      maintenance_hint: 'varricao_semanal',
      permeability_hint: 'semi_permeavel',
      shading_hint: 'sol_pleno',
    })
    setToolBusy('')
    if (response.error) {
      setToolMessage(response.error)
      return
    }
    await reloadWorkspace()
    setToolMessage('Path tool criou uma trilha/calcada inicial pronta para viewer, custo e documentacao.')
  }

  const paintZone = async (reloadWorkspace: () => Promise<void>) => {
    setToolBusy('zone')
    const response = await apiClient.post('/flora/zones', {
      id: `ZONE_${Date.now().toString(36).toUpperCase()}`,
      name: 'Zona de implantacao paisagistica',
      zone_type: 'planting_zone',
      points: [[0, 0], [8, 0], [8, 5], [0, 5]],
      module: 'flora',
      preset: 'park_zone',
      maintenance_hint: 'poda_semestral',
      permeability_hint: 'alta_permeabilidade',
      shading_hint: 'sombra_mista',
      species_grouping: 'arborizacao_brasileira',
      irrigation_hint: 'setor_a',
    })
    setToolBusy('')
    if (response.error) {
      setToolMessage(response.error)
      return
    }
    await reloadWorkspace()
    setToolMessage('Zone painting registrou uma zona outdoor persistente para o fluxo de paisagismo.')
  }

  return (
    <DisciplineWorkspace
      title="Flora"
      subtitle="Flora Pro em SAFE MODE: paisagismo, implantacao e urbanismo leve com zones, hardscape, mobiliario outdoor, vegetacao, irrigacao e handoff real para viewer, catalogo e custo."
      uiMode="minimal"
      resources={resources}
      authoringKit={{
        createTools: ['Vegetacao', 'Zone outdoor', 'Hardscape', 'Mobiliario'],
        modifyTools: ['Mover asset', 'Agrupar outdoor', 'Alinhar ao terreno'],
        analyzeTools: ['Sombra', 'Drenagem', 'Manutencao'],
        defaultMode: 'implantar ambiente externo',
        spatialEditingHint: 'Flora explicita authoring espacial no viewer para reduzir a leitura de formulario e reforcar implantacao em contexto.',
      }}
      buildScene={(itemsByResource) =>
        buildFloraViewerScene(
          itemsByResource.plants ?? [],
          itemsByResource.irrigation ?? [],
          [...(itemsByResource.terrain ?? []), ...(itemsByResource.hardscape ?? [])],
          itemsByResource.zones ?? [],
          itemsByResource.furniture ?? []
        )
      }
      getMetrics={metrics}
      renderAuxPanel={({ itemsByResource, reloadWorkspace }) => {
        const zones = itemsByResource.zones ?? []
        const plants = itemsByResource.plants ?? []
        const hardscape = itemsByResource.hardscape ?? []
        const furniture = itemsByResource.furniture ?? []
        const irrigation = itemsByResource.irrigation ?? []
        const lightingCount = furniture.filter((item) => {
          const type = String(item?.type || '').toLowerCase()
          return type.includes('light') || type.includes('lamp') || type.includes('post') || type.includes('pole')
        }).length
        const costReadyCount = [...plants, ...hardscape, ...furniture, ...irrigation].filter((item) => String(item?.sinapi_code || '').trim()).length
        const workflowStatus = {
          zonesReady: zones.length > 0,
          vegetationReady: plants.length > 0,
          furnitureReady: furniture.length + hardscape.length > 0,
          lightingReady: lightingCount > 0,
          costReady: costReadyCount > 0,
        }
        const nextStep = !workflowStatus.zonesReady
          ? 'Defina uma zone outdoor antes de pintar vegetacao e distribuir mobiliario.'
          : !workflowStatus.vegetationReady
            ? 'Aplique paint vegetation para iniciar massa vegetal e sombra.'
            : !workflowStatus.furnitureReady
              ? 'Insira hardscape e mobiliario para fechar o uso do espaco.'
              : !workflowStatus.lightingReady
                ? 'Adicione postes ou luminarias para fechar o workflow outdoor noturno.'
                : !workflowStatus.costReady
                  ? 'Ligue familias outdoor ao custo com bindings SINAPI quando houver.'
                  : 'Fluxo outdoor completo para seguir a viewer, custo e documentacao.'
        return (
        <div className="space-y-4 text-sm text-slate-600">
          <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
            <div className="font-medium text-slate-900">Outdoor tools</div>
            <div className="mt-1">
              Ferramentas reais para authoring outdoor rapido no frontend: paint vegetation, path tool e zone painting.
            </div>
            <div className="mt-3 flex flex-wrap gap-2">
              <Button type="button" onClick={() => void paintVegetation(reloadWorkspace)} disabled={toolBusy === 'vegetation'}>
                {toolBusy === 'vegetation' ? 'Pintando vegetacao...' : 'Paint vegetation'}
              </Button>
              <Button type="button" variant="outline" onClick={() => void createPathTool(reloadWorkspace)} disabled={toolBusy === 'path'}>
                {toolBusy === 'path' ? 'Criando trilha...' : 'Path tool'}
              </Button>
              <Button type="button" variant="outline" onClick={() => void paintZone(reloadWorkspace)} disabled={toolBusy === 'zone'}>
                {toolBusy === 'zone' ? 'Pintando zone...' : 'Zone painting'}
              </Button>
            </div>
            <div className="mt-3 rounded-lg border border-slate-200 bg-white p-3 text-sm text-slate-700">
              {toolMessage}
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <div className="font-medium text-slate-900">Outdoor workflow closure</div>
                  <div className="mt-1 text-sm text-slate-600">
                  Fechamento seguro do fluxo zones para vegetation, furniture, lighting e cost.
                  </div>
                </div>
              <span
                className={`rounded-full px-3 py-1 text-xs font-medium ${
                  workflowStatus.costReady
                    ? 'border border-emerald-200 bg-emerald-50 text-emerald-700'
                    : 'border border-amber-200 bg-amber-50 text-amber-700'
                }`}
              >
                {workflowStatus.costReady ? 'workflow pronto' : 'workflow em consolidacao'}
              </span>
            </div>
            <div className="mt-3 grid gap-2 lg:grid-cols-5">
              {[
                ['Zones', workflowStatus.zonesReady, `${zones.length} zone(s)`],
                ['Vegetation', workflowStatus.vegetationReady, `${plants.length} planta(s)`],
                ['Furniture', workflowStatus.furnitureReady, `${furniture.length + hardscape.length} item(ns)`],
                ['Lighting', workflowStatus.lightingReady, `${lightingCount} ponto(s)`],
                ['Cost', workflowStatus.costReady, `${costReadyCount} binding(s)`],
              ].map(([label, ready, detail]) => (
                <div
                  key={String(label)}
                  className={`rounded-lg border px-3 py-3 text-xs ${
                    ready
                      ? 'border-emerald-200 bg-emerald-50 text-emerald-700'
                      : 'border-slate-200 bg-slate-50 text-slate-600'
                  }`}
                >
                  <div className="uppercase tracking-wide">{label}</div>
                  <div className="mt-1 font-semibold">{String(ready ? 'ok' : 'pendente')}</div>
                  <div className="mt-1">{String(detail)}</div>
                </div>
              ))}
            </div>
            <div className="mt-3 rounded-lg border border-slate-200 bg-slate-50 px-3 py-3 text-sm text-slate-700">
              {nextStep}
            </div>
          </div>

          <div>
            <div className="font-medium text-slate-900">Flora Pro scope</div>
            <div className="mt-1">
              O modulo agora assume explicitamente jardins residenciais, condominios, pracas, parques,
              campus, clubes e entorno de equipamentos esportivos sem quebrar os contratos reais do backend.
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
            <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">
              Biblioteca vegetal brasileira
            </div>
            <div className="mt-2 text-sm text-slate-900">
              {plantDatabase.length} especies carregadas em `/flora/plant-database`
            </div>
            <div className="mt-2 flex flex-wrap gap-2">
              {plantDatabase.slice(0, 6).map((plant) => (
                <span
                  key={String(plant?.id || plant?.name)}
                  className="rounded-full border border-slate-200 bg-white px-3 py-1 text-xs text-slate-700"
                >
                  {String(plant?.name || plant?.species || plant?.id)}
                </span>
              ))}
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-3">
            <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">
              Templates de implantacao
            </div>
            <div className="mt-2 space-y-2">
              {landscapeTemplates.map((template) => (
                <div key={template.id} className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                  <div className="font-medium text-slate-900">{template.title}</div>
                  <div className="mt-1 text-xs text-slate-500">{template.scope}</div>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-3">
            <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">
              Cobertura funcional
            </div>
            <div className="mt-2 grid gap-2 text-xs text-slate-600">
              <div>Zones: planting, hardscape e irrigation zones persistentes via `/flora/zones`.</div>
              <div>Hardscape: caminhos, calcadas, decks, pergolados, playgrounds e drenagem via `/flora/hardscape`.</div>
              <div>Mobiliario: bancos, floreiras, postes e sinalizacao via `/flora/furniture`.</div>
              <div>Vegetacao: arvore urbana, bosque, macicos e arborizacao brasileira via `/flora/plants`.</div>
              <div>Irrigacao: setores, cobertura e drenagem superficial leve via `/flora/irrigation`.</div>
            <div>Integracoes: Topos, Urban, Stadium, Naiade e Saturno continuam por handoff seguro.</div>
          </div>
          </div>

          <AiUserAssistPanel
            title="Sugestoes guiadas para o outdoor"
            message="A UX assistiva agora ajuda a fechar o loop de paisagismo sem depender so do formulario."
            statusLabel={workflowStatus.costReady ? 'fluxo outdoor completo' : 'proximo passo guiado'}
            suggestions={[
              workflowStatus.zonesReady ? 'As zones outdoor ja permitem controlar plantio, hardscape e irrigacao por area.' : 'Crie uma zone de implantacao primeiro para organizar plantio e percurso.',
              workflowStatus.vegetationReady ? 'A vegetacao ja cria leitura espacial; distribua sombra e manutencao por grupo.' : 'Use paint vegetation para iniciar arborizacao e macicos rapidamente.',
              workflowStatus.furnitureReady ? 'Com hardscape e mobiliario presentes, feche a leitura de uso e permanencia.' : 'Insira trilhas, decks, bancos ou floreiras para dar uso real ao espaco.',
              workflowStatus.lightingReady ? 'Os pontos de iluminacao ja ajudam viewer e narrativa noturna do projeto.' : 'Adicione postes ou luminarias externas para fechar o uso noturno e aproximar custo.',
            ]}
          />

          <div>
            Itens carregados: {itemsByResource.zones?.length ?? 0} zones,{' '}
            {itemsByResource.hardscape?.length ?? 0} hardscapes,{' '}
            {itemsByResource.furniture?.length ?? 0} itens de mobiliario,{' '}
            {itemsByResource.plants?.length ?? 0} plantas,{' '}
            {itemsByResource.irrigation?.length ?? 0} sistemas de irrigacao e{' '}
            {itemsByResource.terrain?.length ?? 0} elementos de solo/implantacao.
          </div>
        </div>
      )}}
    />
  )
}
