import React from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'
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

function createLandscapeTemplates() {
  return [
  {
    id: 'residential_garden',
    title: t('aurion.flora_residential_garden'),
    scope: t('aurion.flora_planting_beds_lawn_irrigation_deck_and_light_outdoor'),
  },
  {
    id: 'plaza',
    title: t('aurion.flora_plaza'),
    scope: t('aurion.flora_paths_permeable_areas_urban_tree_planting_furniture_and'),
  },
  {
    id: 'park',
    title: t('aurion.flora_linear_park'),
    scope: t('aurion.flora_trails_groves_urban_furniture_surface_drainage_and_ornamental'),
  },
  {
    id: 'campus_club',
    title: t('aurion.flora_campus_club'),
    scope: t('aurion.flora_pergolas_decks_access_routes_sports_surroundings_and_zoned'),
  },
]
}

function createResources(): DisciplineResourceConfig[] {
  return [
  {
    key: 'plants',
    label: t('aurion.flora_vegetation_and_tree_planting'),
    endpoint: '/flora/plants',
    idPrefix: 'PLANT',
    description:
      t('aurion.flora_trees_clusters_and_tree_planting_with_species_position'),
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
      { name: 'id', label: t('aurion.lares_id') },
      { name: 'species', label: t('aurion.flora_species'), defaultValue: 'ipe_amarelo' },
      { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'height', label: t('aurion.field_height'), type: 'number', step: '0.1', defaultValue: '4.5' },
      { name: 'canopy_radius', label: t('aurion.flora_canopy_radius'), type: 'number', step: '0.1', defaultValue: '1.8' },
      { name: 'zone_id', label: t('aurion.flora_planting_zone'), defaultValue: 'PLANTING_01' },
      { name: 'species_group', label: t('aurion.stad_group'), defaultValue: 'arborizacao_urbana' },
      { name: 'biome', label: t('aurion.flora_biome'), defaultValue: 'mata_atlantica' },
      { name: 'maintenance_hint', label: t('aurion.maintenance'), defaultValue: 'poda_semestral' },
      { name: 'shading_hint', label: t('aurion.flora_shading'), defaultValue: 'sombra_parcial' },
      { name: 'sinapi_code', label: t('aurion.sinapi'), defaultValue: '' },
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
      t('aurion.flora_species_h_height_m_zone_zone_canopy_template', undefined, { species: item.species, height: item.height, zone: item.zone_id || '-', canopy: item.canopy_radius }),
  },
  {
    key: 'zones',
    label: t('aurion.flora_outdoor_zones'),
    endpoint: '/flora/zones',
    idPrefix: 'ZONE',
    description:
      t('aurion.flora_persistent_planting_zones_hardscape_zones_and_irrigation_zones'),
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
      { name: 'id', label: t('aurion.lares_id') },
      { name: 'name', label: t('aurion.stad_name'), defaultValue: 'Zona outdoor' },
      { name: 'zone_type', label: t('aurion.type'), defaultValue: 'planting_zone' },
      { name: 'points', label: t('aurion.stad_points_json'), defaultValue: '[[0,0],[6,0],[6,4],[0,4]]' },
      { name: 'preset', label: t('aurion.preset'), defaultValue: 'park_zone' },
      { name: 'maintenance_hint', label: t('aurion.maintenance'), defaultValue: 'poda_semestral' },
      { name: 'permeability_hint', label: t('aurion.flora_permeability'), defaultValue: 'semi_permeavel' },
      { name: 'shading_hint', label: t('aurion.flora_shade'), defaultValue: 'sombra_parcial' },
      { name: 'species_grouping', label: t('aurion.flora_grouping'), defaultValue: 'arborizacao_brasileira' },
      { name: 'irrigation_hint', label: t('aurion.flora_irrigation'), defaultValue: 'setor_a' },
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
      t('aurion.flora_type_name_count_points_template', undefined, { type: item.zone_type, name: item.name, count: (item.points ?? []).length }),
  },
  {
    key: 'hardscape',
    label: t('aurion.flora_hardscape_authoring'),
    endpoint: '/flora/hardscape',
    idPrefix: 'HARD',
    description:
      t('aurion.flora_insertion_of_paths_sidewalks_decks_pergolas_playgrounds_drainage'),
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
      { name: 'id', label: t('aurion.lares_id') },
      { name: 'type', label: t('aurion.type'), defaultValue: 'sidewalk' },
      { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'width_m', label: t('aurion.field_width'), type: 'number', step: '0.1', defaultValue: '4' },
      { name: 'depth_m', label: t('aurion.field_depth'), type: 'number', step: '0.1', defaultValue: '2.4' },
      { name: 'height_m', label: t('aurion.field_height'), type: 'number', step: '0.01', defaultValue: '0.12' },
      { name: 'rotation_deg', label: t('aurion.stad_rotation_plain'), type: 'number', step: '1', defaultValue: '0' },
      { name: 'zone_id', label: t('aurion.flora_zone'), defaultValue: 'HARDSCAPE_01' },
      { name: 'group_id', label: t('aurion.stad_group'), defaultValue: 'OUTDOOR_SET_01' },
      { name: 'align_to_terrain', label: t('aurion.terrain'), defaultValue: 'true' },
      { name: 'maintenance_hint', label: t('aurion.maintenance'), defaultValue: 'limpeza_mensal' },
      { name: 'permeability_hint', label: t('aurion.flora_permeability'), defaultValue: 'semi_permeavel' },
      { name: 'shading_hint', label: t('aurion.flora_shade'), defaultValue: 'sol_pleno' },
      { name: 'sinapi_code', label: t('aurion.sinapi'), defaultValue: '' },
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
      t('aurion.flora_type_zone_zone_width_depth_template', undefined, { type: item.type, zone: item.zone_id || '-', width: item.width_m, depth: item.depth_m }),
  },
  {
    key: 'furniture',
    label: t('aurion.flora_outdoor_furniture'),
    endpoint: '/flora/furniture',
    idPrefix: 'FURN',
    description:
      t('aurion.flora_insertion_of_benches_planters_posts_signage_and_other'),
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
      { name: 'id', label: t('aurion.lares_id') },
      { name: 'type', label: t('aurion.type'), defaultValue: 'bench' },
      { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'width_m', label: t('aurion.field_width'), type: 'number', step: '0.1', defaultValue: '1.6' },
      { name: 'depth_m', label: t('aurion.field_depth'), type: 'number', step: '0.1', defaultValue: '0.8' },
      { name: 'height_m', label: t('aurion.field_height'), type: 'number', step: '0.1', defaultValue: '1' },
      { name: 'rotation_deg', label: t('aurion.stad_rotation_plain'), type: 'number', step: '1', defaultValue: '0' },
      { name: 'zone_id', label: t('aurion.flora_zone'), defaultValue: 'FURNITURE_01' },
      { name: 'group_id', label: t('aurion.stad_group'), defaultValue: 'OUTDOOR_SET_01' },
      { name: 'maintenance_hint', label: t('aurion.maintenance'), defaultValue: 'inspecao_semestral' },
      { name: 'sinapi_code', label: t('aurion.sinapi'), defaultValue: '' },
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
      t('aurion.flora_type_group_group_width_depth_template', undefined, { type: item.type, group: item.group_id || '-', width: item.width_m, depth: item.depth_m }),
  },
  {
    key: 'irrigation',
    label: t('aurion.flora_irrigation_and_light_drainage'),
    endpoint: '/flora/irrigation',
    idPrefix: 'IRR',
    description:
      t('aurion.flora_irrigation_sectors_support_for_surface_drainage_and_outdoor'),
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
      { name: 'id', label: t('aurion.lares_id') },
      { name: 'type', label: t('aurion.type'), defaultValue: 'sprinkler_park' },
      { name: 'coverage_area', label: t('aurion.flora_coverage_m2'), type: 'number', step: '0.1', defaultValue: '64' },
      { name: 'flow_rate', label: t('aurion.flora_flow_rate'), type: 'number', step: '0.1', defaultValue: '1.5' },
      { name: 'zone_id', label: t('aurion.flora_irrigation_zone'), defaultValue: 'IRR_01' },
      { name: 'network_type', label: t('aurion.flora_network'), defaultValue: 'setorizada' },
      { name: 'schedule_hint', label: t('aurion.flora_schedule'), defaultValue: 'manha_e_tarde' },
      { name: 'maintenance_hint', label: t('aurion.maintenance'), defaultValue: 'limpeza_trimestral' },
      { name: 'permeability_hint', label: t('aurion.flora_permeability'), defaultValue: 'captacao_infiltracao' },
      { name: 'sinapi_code', label: t('aurion.sinapi'), defaultValue: '' },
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
      t('aurion.flora_type_zone_zone_coverage_template', undefined, { type: item.type, zone: item.zone_id || '-', coverage: item.coverage_area }),
  },
  {
    key: 'terrain',
    label: t('aurion.flora_ground_paths_and_site_layout'),
    endpoint: '/flora/terrain',
    idPrefix: 'LAND',
    description:
      t('aurion.flora_outdoor_floors_planting_beds_decks_paths_playgrounds_pergolas'),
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
      { name: 'id', label: t('aurion.lares_id') },
      { name: 'type', label: t('aurion.type'), defaultValue: 'plaza_path' },
      { name: 'area', label: t('aurion.flora_area_m2'), type: 'number', step: '0.1', defaultValue: '36' },
      { name: 'thickness', label: t('aurion.insp_thickness'), type: 'number', step: '0.01', defaultValue: '0.12' },
      { name: 'zone_id', label: t('aurion.flora_zone'), defaultValue: 'HARDSCAPE_01' },
      { name: 'preset', label: t('aurion.preset'), defaultValue: 'plaza_preset' },
      { name: 'permeability_class', label: t('aurion.flora_permeability'), defaultValue: 'semi_permeavel' },
      { name: 'maintenance_hint', label: t('aurion.maintenance'), defaultValue: 'limpeza_mensal' },
      { name: 'shading_hint', label: t('aurion.flora_shading'), defaultValue: 'sol_pleno' },
      { name: 'drainage_role', label: t('aurion.flora_drainage'), defaultValue: 'surface_runoff' },
      { name: 'hardscape_family', label: t('aurion.family'), defaultValue: 'calcada_intertravada' },
      { name: 'sinapi_code', label: t('aurion.sinapi'), defaultValue: '' },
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
      t('aurion.flora_type_zone_zone_area_thickness_template', undefined, { type: item.type, zone: item.zone_id || '-', area: item.area, thickness: item.thickness }),
  },
]
}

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
    { label: t('aurion.flora_vegetation_2'), value: String(plants.length) },
    { label: t('aurion.flora_zones'), value: String(zones.length) },
    { label: t('aurion.tree_hardscape'), value: String(hardscape.length) },
    { label: t('aurion.flora_furniture'), value: String(furniture.length) },
    { label: t('aurion.flora_green_coverage'), value: `${plantedArea.toFixed(1)} m2` },
    { label: t('aurion.flora_irrigation'), value: `${irrigationCoverage.toFixed(1)} m2` },
    { label: t('aurion.flora_site_layout'), value: `${terrainArea.toFixed(1)} m2` },
    { label: t('aurion.flora_permeable_area'), value: `${permeableArea.toFixed(1)} m2` },
  ]
}

export const FloraModule: React.FC = () => {
  const i18nTick = useI18nTick() // re-render ao trocar idioma/país
  const resources = React.useMemo(() => createResources(), [i18nTick])
  const [plantDatabase, setPlantDatabase] = React.useState<any[]>([])
  const [toolBusy, setToolBusy] = React.useState('')
  const [toolMessage, setToolMessage] = React.useState(
    t('aurion.flora_use_the_authoring_shortcuts_to_paint_vegetation_create')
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
    setToolMessage(t('aurion.flora_paint_vegetation_applied_an_initial_vegetation_cluster_with'))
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
    setToolMessage(t('aurion.flora_path_tool_created_an_initial_trail_sidewalk_ready'))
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
    setToolMessage(t('aurion.flora_zone_painting_registered_a_persistent_outdoor_zone_for'))
  }

  return (
    <DisciplineWorkspace
      title="Flora"
      subtitle={t('aurion.flora_flora_pro_in_safe_mode_landscaping_site_layout')}
      uiMode="minimal"
      resources={resources}
      authoringKit={{
        createTools: [t('aurion.flora_vegetation_2'), t('aurion.flora_outdoor_zone'), t('aurion.tree_hardscape'), t('aurion.flora_furniture')],
        modifyTools: [t('aurion.flora_move_asset'), t('aurion.flora_group_outdoor'), t('aurion.flora_align_to_terrain')],
        analyzeTools: [t('aurion.flora_shade'), t('aurion.flora_drainage'), t('aurion.maintenance')],
        defaultMode: t('aurion.flora_lay_out_outdoor_environment'),
        spatialEditingHint: t('aurion.flora_flora_makes_spatial_authoring_explicit_in_the_viewer'),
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
          ? t('aurion.flora_define_an_outdoor_zone_before_painting_vegetation_and')
          : !workflowStatus.vegetationReady
            ? t('aurion.flora_apply_paint_vegetation_to_start_vegetation_mass_and')
            : !workflowStatus.furnitureReady
              ? t('aurion.flora_insert_hardscape_and_furniture_to_complete_the_use')
              : !workflowStatus.lightingReady
                ? t('aurion.flora_add_posts_or_luminaires_to_complete_the_night')
                : !workflowStatus.costReady
                  ? t('aurion.flora_link_outdoor_families_to_cost_with_sinapi_bindings')
                  : t('aurion.flora_complete_outdoor_flow_to_proceed_to_viewer_cost')
        return (
        <div className="space-y-4 text-sm text-slate-600">
          <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
            <div className="font-medium text-slate-900">{t('aurion.nai_outdoor_tools')}</div>
            <div className="mt-1">{t('aurion.flora_real_tools_for_fast_outdoor_authoring_in_the')}</div>
            <div className="mt-3 flex flex-wrap gap-2">
              <Button type="button" onClick={() => void paintVegetation(reloadWorkspace)} disabled={toolBusy === 'vegetation'}>
                {toolBusy === 'vegetation' ? t('aurion.flora_painting_vegetation') : t('aurion.flora_paint_vegetation')}
              </Button>
              <Button type="button" variant="outline" onClick={() => void createPathTool(reloadWorkspace)} disabled={toolBusy === 'path'}>
                {toolBusy === 'path' ? t('aurion.flora_creating_trail') : t('aurion.flora_path_tool')}
              </Button>
              <Button type="button" variant="outline" onClick={() => void paintZone(reloadWorkspace)} disabled={toolBusy === 'zone'}>
                {toolBusy === 'zone' ? t('aurion.flora_painting_zone') : t('aurion.flora_zone_painting')}
              </Button>
            </div>
            <div className="mt-3 rounded-lg border border-slate-200 bg-white p-3 text-sm text-slate-700">
              {toolMessage}
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <div className="font-medium text-slate-900">{t('aurion.flora_outdoor_workflow_closure')}</div>
                  <div className="mt-1 text-sm text-slate-600">{t('aurion.flora_safe_closure_of_the_zones_flow_to_vegetation')}</div>
                </div>
              <span
                className={`rounded-full px-3 py-1 text-xs font-medium ${
                  workflowStatus.costReady
                    ? 'border border-emerald-200 bg-emerald-50 text-emerald-700'
                    : 'border border-amber-200 bg-amber-50 text-amber-700'
                }`}
              >
                {workflowStatus.costReady ? t('aurion.flora_workflow_ready') : t('aurion.flora_workflow_consolidating')}
              </span>
            </div>
            <div className="mt-3 grid gap-2 lg:grid-cols-5">
              {[
                [t('aurion.flora_zones'), workflowStatus.zonesReady, t('aurion.flora_count_zones_template', undefined, { count: zones.length })],
                [t('aurion.flora_vegetation'), workflowStatus.vegetationReady, t('aurion.flora_count_plants_template', undefined, { count: plants.length })],
                [t('aurion.tree_furniture'), workflowStatus.furnitureReady, t('aurion.flora_count_items_template', undefined, { count: furniture.length + hardscape.length })],
                [t('aurion.tree_lighting'), workflowStatus.lightingReady, t('aurion.flora_count_points_template', undefined, { count: lightingCount })],
                [t('aurion.flora_cost'), workflowStatus.costReady, t('aurion.flora_count_bindings_template', undefined, { count: costReadyCount })],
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
                  <div className="mt-1 font-semibold">{String(ready ? t('aurion.flora_ok') : 'pendente')}</div>
                  <div className="mt-1">{String(detail)}</div>
                </div>
              ))}
            </div>
            <div className="mt-3 rounded-lg border border-slate-200 bg-slate-50 px-3 py-3 text-sm text-slate-700">
              {nextStep}
            </div>
          </div>

          <div>
            <div className="font-medium text-slate-900">{t('aurion.flora_flora_pro_scope')}</div>
            <div className="mt-1">{t('aurion.flora_the_module_now_explicitly_covers_residential_gardens_condominiums')}</div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
            <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">{t('aurion.flora_brazilian_plant_library')}</div>
            <div className="mt-2 text-sm text-slate-900">
              {t('aurion.flora_count_species_loaded_template', undefined, { count: plantDatabase.length })}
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
            <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">{t('aurion.flora_site_layout_templates')}</div>
            <div className="mt-2 space-y-2">
              {createLandscapeTemplates().map((template) => (
                <div key={template.id} className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                  <div className="font-medium text-slate-900">{template.title}</div>
                  <div className="mt-1 text-xs text-slate-500">{template.scope}</div>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-3">
            <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">{t('aurion.flora_functional_coverage')}</div>
            <div className="mt-2 grid gap-2 text-xs text-slate-600">
              <div>{t('aurion.flora_zones_persistent_planting_hardscape_and_irrigation_zones_via')}</div>
              <div>{t('aurion.flora_hardscape_paths_sidewalks_decks_pergolas_playgrounds_and_drainage')}</div>
              <div>{t('aurion.flora_furniture_benches_planters_posts_and_signage_via_flora')}</div>
              <div>{t('aurion.flora_vegetation_urban_tree_grove_clusters_and_brazilian_tree')}</div>
              <div>{t('aurion.flora_irrigation_sectors_coverage_and_light_surface_drainage_via')}</div>
            <div>{t('aurion.flora_integrations_topos_urban_stadium_naiade_and_saturno_continue')}</div>
          </div>
          </div>

          <AiUserAssistPanel
            title={t('aurion.flora_guided_suggestions_for_the_outdoors')}
            message={t('aurion.flora_the_assistive_ux_now_helps_close_the_landscaping')}
            statusLabel={workflowStatus.costReady ? t('aurion.flora_complete_outdoor_flow') : t('aurion.flora_guided_next_step')}
            suggestions={[
              workflowStatus.zonesReady ? t('aurion.flora_outdoor_zones_already_allow_controlling_planting_hardscape_and') : t('aurion.flora_create_a_site_layout_zone_first_to_organize'),
              workflowStatus.vegetationReady ? t('aurion.flora_vegetation_already_creates_spatial_reading_distribute_shade_and') : t('aurion.flora_use_paint_vegetation_to_start_tree_planting_and'),
              workflowStatus.furnitureReady ? t('aurion.flora_with_hardscape_and_furniture_present_complete_the_reading') : t('aurion.flora_insert_trails_decks_benches_or_planters_to_give'),
              workflowStatus.lightingReady ? t('aurion.flora_lighting_points_already_help_the_viewer_and_the') : t('aurion.flora_add_outdoor_posts_or_luminaires_to_complete_night'),
            ]}
          />

          <div>
            {t('aurion.flora_loaded_items_zones_zones_hardscape_hardscapes_furniture_furniture_template', undefined, { zones: itemsByResource.zones?.length ?? 0, hardscape: itemsByResource.hardscape?.length ?? 0, furniture: itemsByResource.furniture?.length ?? 0, plants: itemsByResource.plants?.length ?? 0, irrigation: itemsByResource.irrigation?.length ?? 0, terrain: itemsByResource.terrain?.length ?? 0 })}
          </div>
        </div>
      )}}
    />
  )
}
