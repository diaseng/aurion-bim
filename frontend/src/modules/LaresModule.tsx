import React from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'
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

function buildResources(): DisciplineResourceConfig[] {
  return [
  {
    key: 'furniture',
    label: t('aurion.lares_furniture'),
    endpoint: '/lares/furniture',
    idPrefix: 'FURN',
    description: t('aurion.lares_furniture_desc'),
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
      { name: 'type', label: t('aurion.type'), defaultValue: 'sofa' },
      { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'length_m', label: t('aurion.field_length'), type: 'number', step: '0.1', defaultValue: '1.8' },
      { name: 'depth_m', label: t('aurion.field_depth'), type: 'number', step: '0.1', defaultValue: '0.9' },
      { name: 'height_m', label: t('aurion.field_height'), type: 'number', step: '0.1', defaultValue: '0.85' },
      { name: 'material', label: t('aurion.material'), defaultValue: 'wood' },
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
    label: t('aurion.lares_layouts'),
    endpoint: '/lares/ergonomics',
    idPrefix: 'LAY',
    description: t('aurion.lares_layouts_desc'),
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
      { name: 'space_id', label: t('aurion.lares_field_space'), defaultValue: 'LIVING_01' },
      { name: 'analysis_type', label: t('aurion.lares_field_analysis_type'), defaultValue: 'circulation' },
      { name: 'origin_x', label: t('aurion.lares_field_origin_x'), type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'origin_y', label: t('aurion.lares_field_origin_y'), type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'origin_z', label: t('aurion.lares_field_origin_z'), type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'width_m', label: t('aurion.lares_field_layout_width'), type: 'number', step: '0.1', defaultValue: '6' },
      { name: 'depth_m', label: t('aurion.lares_field_layout_depth'), type: 'number', step: '0.1', defaultValue: '4' },
      { name: 'circulation_m', label: t('aurion.lares_field_circulation'), type: 'number', step: '0.1', defaultValue: '1.2' },
      { name: 'occupancy', label: t('aurion.lares_field_occupancy'), type: 'number', step: '1', defaultValue: '4' },
      { name: 'recommendations', label: t('aurion.lares_field_recommendations'), defaultValue: 'Garantir faixa livre, validar alcance' },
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
      return t('aurion.lares_layout_summary_template', undefined, { type: String(item.analysis_type), space: String(item.space_id), width: safeNumber((results as any).layout_width_m, 0), depth: safeNumber((results as any).layout_depth_m, 0) })
    },
  },
  ]
}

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
    { label: t('aurion.lares_furniture'), value: String(furnitureItems.length) },
    { label: t('aurion.lares_layouts'), value: String(layouts.length) },
    { label: t('aurion.lares_occupied_area'), value: `${furnitureFootprint.toFixed(1)} m2` },
    { label: t('aurion.lares_field_circulation'), value: `${averageClearance.toFixed(2)} m` },
    { label: t('aurion.lares_field_recommendations'), value: String(recommendationCount) },
  ]
}

const LegacyLaresWorkspace: React.FC = () => {
  useI18nTick() // re-render ao trocar idioma/país
  return (
  <DisciplineWorkspace
    title="Lares"
    subtitle={t('aurion.lares_subtitle')}
    uiMode="minimal"
    resources={buildResources()}
    authoringKit={{
      createTools: [t('aurion.lares_tool_furniture'), t('aurion.toolbar_layout'), t('aurion.lares_tool_zone'), t('aurion.lares_tool_marking')],
      modifyTools: [t('aurion.cmd_mod_mover'), t('aurion.lares_tool_rotate'), t('aurion.lares_tool_scale'), t('aurion.lares_tool_context_snap')],
      analyzeTools: [t('aurion.lares_tool_ergonomics'), t('aurion.lares_tool_collision'), t('aurion.lares_field_occupancy'), t('aurion.lares_tool_provenance')],
      defaultMode: t('aurion.lares_default_mode'),
      spatialEditingHint: t('aurion.lares_hint'),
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
        <div className="font-medium text-slate-900">{t('aurion.lares_notes_title')}</div>
        <div>
          {t('aurion.lares_notes_backend')}
        </div>
        <div>
          {t('aurion.lares_notes_viewer')}
        </div>
        <div>
          {t('aurion.lares_items_loaded_template', undefined, { furniture: itemsByResource.furniture?.length ?? 0, layouts: itemsByResource.layouts?.length ?? 0 })}
        </div>
      </div>
    )}
  />
  )
}

export const LaresModule: React.FC = () => {
  const currentProject = useAppStore((state) => state.currentProject)
  if (currentProject?.id) {
    return <InteriorModule />
  }
  return <LegacyLaresWorkspace />
}
