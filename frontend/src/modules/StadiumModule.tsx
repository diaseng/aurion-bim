import React from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'
import { Button } from '@/components/ui'
import { apiClient } from '@/api/client'
import { DisciplineWorkspace, type DisciplineResourceConfig } from './shared/DisciplineWorkspace'
import { numberValue, point3, textValue } from './shared/configHelpers'
import { buildStadiumViewerScene } from './shared/environmentScene'

function safeNumber(value: unknown, fallback = 0): number {
  const numeric = Number(value)
  return Number.isFinite(numeric) ? numeric : fallback
}

function buildResources(): DisciplineResourceConfig[] {
  return [
  {
    key: 'courts',
    label: t('aurion.stad_courts'),
    endpoint: '/stadium/courts',
    idPrefix: 'COURT',
    description: t('aurion.stad_courts_desc'),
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
      { name: 'sport_type', label: t('aurion.stad_sport'), defaultValue: 'futsal' },
      { name: 'length_m', label: t('aurion.field_length'), type: 'number', step: '0.1', defaultValue: '28' },
      { name: 'width_m', label: t('aurion.field_width'), type: 'number', step: '0.1', defaultValue: '15' },
      { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'surface_type', label: t('aurion.stad_surface_plain'), defaultValue: 'synthetic' },
      { name: 'court_marking', label: t('aurion.lares_tool_marking'), defaultValue: 'multi_sport' },
      { name: 'spectator_support', label: t('aurion.stad_support'), defaultValue: 'bleacher_light' },
      { name: 'surrounding_zone', label: t('aurion.stad_surrounding'), defaultValue: 'outdoor_sports' },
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
    label: t('aurion.stad_equipment'),
    endpoint: '/stadium/equipment',
    idPrefix: 'EQP',
    description: t('aurion.stad_equipment_desc'),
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
      { name: 'type', label: t('aurion.type'), defaultValue: 'goal' },
      { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'length_m', label: t('aurion.field_length'), type: 'number', step: '0.1', defaultValue: '2' },
      { name: 'depth_m', label: t('aurion.field_depth'), type: 'number', step: '0.1', defaultValue: '0.6' },
      { name: 'height_m', label: t('aurion.field_height'), type: 'number', step: '0.1', defaultValue: '1.2' },
      { name: 'support_zone', label: t('aurion.stad_support_zone'), defaultValue: 'sideline' },
      { name: 'lighting_hook_id', label: t('aurion.stad_lighting_hook'), defaultValue: 'LGT_MAIN' },
      { name: 'drainage_hook_id', label: t('aurion.stad_drainage_hook'), defaultValue: 'DRN_MAIN' },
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
    label: t('aurion.stad_lighting_plain'),
    endpoint: '/stadium/lighting',
    idPrefix: 'LGT',
    description: t('aurion.stad_lighting_desc'),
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
      { name: 'type', label: t('aurion.type'), defaultValue: 'floodlight' },
      { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'power_watts', label: t('aurion.stad_power_plain'), type: 'number', step: '1', defaultValue: '1200' },
      { name: 'coverage_area', label: t('aurion.stad_coverage'), type: 'number', step: '0.1', defaultValue: '120' },
      { name: 'pole_height_m', label: t('aurion.stad_pole_height'), type: 'number', step: '0.1', defaultValue: '12' },
      { name: 'lighting_hook_group', label: t('aurion.stad_group'), defaultValue: 'field_main' },
      { name: 'drainage_hook_id', label: t('aurion.stad_drainage_hook'), defaultValue: 'DRN_MAIN' },
      { name: 'support_zone', label: t('aurion.lares_tool_zone'), defaultValue: 'perimeter' },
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
      t('aurion.stad_lighting_summary_template', undefined, { type: String(item.type), power: String(item.power_watts), group: String(item.lighting_hook_group || '-') }),
  },
  {
    key: 'supportZones',
    label: t('aurion.tree_support_zones'),
    endpoint: '/stadium/support-zones',
    idPrefix: 'SUP',
    description: t('aurion.stad_support_zones_desc'),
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
      { name: 'name', label: t('aurion.stad_name'), defaultValue: 'Support zone' },
      { name: 'zone_type', label: t('aurion.type'), defaultValue: 'support_zone' },
      { name: 'points', label: t('aurion.stad_points_json'), defaultValue: '[[0,0],[8,0],[8,3],[0,3]]' },
      { name: 'sport_type', label: t('aurion.stad_sport'), defaultValue: 'multi_sport' },
      { name: 'spectator_support', label: t('aurion.stad_support'), defaultValue: 'bleacher_light' },
      { name: 'maintenance_hint', label: t('aurion.maintenance'), defaultValue: 'inspecao_trimestral' },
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
      t('aurion.stad_zone_summary_template', undefined, { type: String(item.zone_type), points: (item.points ?? []).length, support: String(item.spectator_support || '-') }),
  },
  {
    key: 'outdoorAssets',
    label: t('aurion.stad_outdoor_assets'),
    endpoint: '/stadium/outdoor-assets',
    idPrefix: 'OUT',
    description: t('aurion.stad_outdoor_assets_desc'),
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
      { name: 'type', label: t('aurion.type'), defaultValue: 'bleacher' },
      { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'width_m', label: t('aurion.field_width'), type: 'number', step: '0.1', defaultValue: '2.4' },
      { name: 'depth_m', label: t('aurion.field_depth'), type: 'number', step: '0.1', defaultValue: '1.2' },
      { name: 'height_m', label: t('aurion.field_height'), type: 'number', step: '0.1', defaultValue: '1.1' },
      { name: 'rotation_deg', label: t('aurion.stad_rotation_plain'), type: 'number', step: '1', defaultValue: '0' },
      { name: 'support_zone', label: t('aurion.stad_support_zone'), defaultValue: 'SUPPORT_01' },
      { name: 'lighting_hook_group', label: t('aurion.tree_lighting'), defaultValue: 'field_main' },
      { name: 'drainage_hook_id', label: t('aurion.stad_drainage'), defaultValue: 'DRN_MAIN' },
      { name: 'maintenance_hint', label: t('aurion.maintenance'), defaultValue: 'inspecao_trimestral' },
      { name: 'sinapi_code', label: t('aurion.sinapi'), defaultValue: '' },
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
      t('aurion.stad_asset_summary_template', undefined, { type: String(item.type), width: String(item.width_m), depth: String(item.depth_m), zone: String(item.support_zone || '-') }),
  },
  ]
}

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
    { label: t('aurion.stad_courts'), value: String(courts.length) },
    { label: t('aurion.tree_support_zones'), value: String(supportZones.length) },
    { label: t('aurion.stad_outdoor_assets'), value: String(outdoorAssets.length) },
    { label: t('aurion.stad_equipment'), value: String(equipmentItems.length) },
    { label: t('aurion.stad_lighting_plain'), value: String(lightingSystems.length) },
    { label: t('aurion.stad_power_plain'), value: `${totalLightingPower.toFixed(0)} W` },
    { label: t('aurion.stad_coverage'), value: `${totalCoverage.toFixed(1)} m2` },
  ]
}

export const StadiumModule: React.FC = () => {
  useI18nTick() // re-render ao trocar idioma/país
  const [toolBusy, setToolBusy] = React.useState('')
  const [toolMessage, setToolMessage] = React.useState(
    t('aurion.stad_tool_initial')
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
    setToolMessage(t('aurion.stad_support_created'))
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
    setToolMessage(t('aurion.stad_asset_created'))
  }

  return (
    <DisciplineWorkspace
      title="Stadium"
      subtitle={t('aurion.stad_subtitle')}
      uiMode="minimal"
      resources={buildResources()}
      authoringKit={{
        createTools: [t('aurion.stad_tool_court'), t('aurion.stad_support_zone'), t('aurion.stad_tool_equipment'), t('aurion.stad_lighting_plain')],
        modifyTools: [t('aurion.stad_tool_move_asset'), t('aurion.stad_tool_snap_zone'), t('aurion.stad_tool_adjust_support'), t('aurion.stad_tool_reposition')],
        analyzeTools: [t('aurion.stad_tool_light_coverage'), t('aurion.stad_tool_sports_support'), t('aurion.stad_tool_drainage_hooks'), t('aurion.warnings')],
        defaultMode: t('aurion.stad_default_mode'),
        spatialEditingHint: t('aurion.stad_spatial_hint'),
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
            <div className="font-medium text-slate-900">{t('aurion.nai_outdoor_tools')}</div>
            <div className="mt-1">{t('aurion.stad_shortcuts_desc')}</div>
            <div className="mt-3 flex flex-wrap gap-2">
              <Button type="button" onClick={() => void createSupportZoneTool(reloadWorkspace)} disabled={toolBusy === 'support'}>
                {toolBusy === 'support' ? t('aurion.stad_creating_support') : t('aurion.stad_support_tool')}
              </Button>
              <Button type="button" variant="outline" onClick={() => void createOutdoorAssetTool(reloadWorkspace)} disabled={toolBusy === 'asset'}>
                {toolBusy === 'asset' ? t('aurion.stad_creating_asset') : t('aurion.stad_asset_tool')}
              </Button>
            </div>
            <div className="mt-3 rounded-lg border border-slate-200 bg-white p-3 text-sm text-slate-700">
              {toolMessage}
            </div>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-4">
            <div className="font-medium text-slate-900">{t('aurion.nai_authoring_confidence_plain')}</div>
            <div className="mt-2">
              {t('aurion.disc_active_selection_plain')}: {selectedViewerElement ? `${String(selectedViewerElement.id)} | ${String(selectedViewerElement.type || t('aurion.disc_element_lower'))}` : t('aurion.disc_none_fem')}.
            </div>
            <div className="mt-2">
              {t('aurion.stad_counts_template', undefined, { courts: itemsByResource.courts?.length ?? 0, zones: itemsByResource.supportZones?.length ?? 0, assets: itemsByResource.outdoorAssets?.length ?? 0 })}
            </div>
            <div className="mt-2">
              {t('aurion.stad_counts2_template', undefined, { equipment: itemsByResource.equipment?.length ?? 0, lighting: itemsByResource.lighting?.length ?? 0 })}
            </div>
          </div>
          <div className="space-y-2 text-sm text-slate-600">
            <div className="font-medium text-slate-900">{t('aurion.stad_schema_title')}</div>
            <div>
              {t('aurion.stad_note')}
            </div>
            <div>
              {t('aurion.stad_loaded_template', undefined, { courts: itemsByResource.courts?.length ?? 0, zones: itemsByResource.supportZones?.length ?? 0, assets: itemsByResource.outdoorAssets?.length ?? 0, equipment: itemsByResource.equipment?.length ?? 0, lighting: itemsByResource.lighting?.length ?? 0 })}
            </div>
          </div>
        </div>
      )}
    />
  )
}
