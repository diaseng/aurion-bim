import React from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'
import { Button, Input } from '@/components/ui'
import { apiClient } from '@/api/client'
import { toposAPI } from '@/api/topos'
import { DisciplineWorkspace, type DisciplineResourceConfig, type DisciplineSceneData } from './shared/DisciplineWorkspace'
import { AiUserAssistPanel } from './shared/AiUserAssistPanel'
import { numberValue, textValue } from './shared/configHelpers'
import {
  buildDetectedEnvironmentSceneElements,
  buildOsmContextSceneElements,
  buildToposViewerScene,
  buildViewerGeoContext,
  lonLatToLocalPosition,
  tileXYFromLatLon,
} from './shared/environmentScene'
import { loadSiteGeoContext, saveSiteGeoContext, type SiteGeoContext } from './shared/geoSession'
import { boxElement, segmentElement } from './shared/scenePrimitives'

function safeNumber(value: unknown, fallback = 0): number {
  const numeric = Number(value)
  return Number.isFinite(numeric) ? numeric : fallback
}

function uniqueSorted(values: number[]): number[] {
  return [...new Set(values.map((value) => Number(value.toFixed(3))))].sort((a, b) => a - b)
}

function stableResourceId(prefix: string, raw: unknown, fallbackIndex: number): string {
  const normalized = String(raw ?? fallbackIndex)
    .toUpperCase()
    .replace(/[^A-Z0-9]+/g, '_')
    .replace(/^_+|_+$/g, '')
  return `${prefix}_${normalized || fallbackIndex}`
}

function polygonArea(points: Array<[number, number]>): number {
  let total = 0
  for (let index = 0; index < points.length; index += 1) {
    const current = points[index]
    const next = points[(index + 1) % points.length]
    total += current[0] * next[1]
    total -= next[0] * current[1]
  }
  return Math.abs(total) * 0.5
}

function buildTerrainMesh(values: Record<string, string>) {
  const id = textValue(values, 'id')
  const originX = numberValue(values, 'origin_x', 0)
  const originY = numberValue(values, 'origin_y', 0)
  const cellSize = Math.max(0.5, numberValue(values, 'cell_size', 4))
  const cols = Math.max(1, Math.round(numberValue(values, 'cols', 4)))
  const rows = Math.max(1, Math.round(numberValue(values, 'rows', 4)))
  const baseElevation = numberValue(values, 'base_elevation', 0)
  const slopeX = numberValue(values, 'slope_x', 0.08)
  const slopeY = numberValue(values, 'slope_y', 0.04)

  const points = []
  for (let row = 0; row <= rows; row += 1) {
    for (let column = 0; column <= cols; column += 1) {
      const x = originX + column * cellSize
      const y = originY + row * cellSize
      const elevation = baseElevation + column * cellSize * slopeX + row * cellSize * slopeY
      points.push({ id: `${id || 'TERRAIN'}_P${row}_${column}`, position: [x, y, elevation], elevation })
    }
  }

  const indexOf = (row: number, column: number) => row * (cols + 1) + column
  const triangles: number[][] = []
  for (let row = 0; row < rows; row += 1) {
    for (let column = 0; column < cols; column += 1) {
      const a = indexOf(row, column)
      const b = indexOf(row, column + 1)
      const c = indexOf(row + 1, column)
      const d = indexOf(row + 1, column + 1)
      triangles.push([a, b, d], [a, d, c])
    }
  }

  return { id, points, triangles, area_m2: Number((rows * cols * cellSize * cellSize).toFixed(3)) }
}

function terrainMeshFormValues(mesh: any): Record<string, string> {
  const points = Array.isArray(mesh?.points) ? mesh.points : []
  const xs = uniqueSorted(points.map((point: any) => safeNumber(point?.position?.[0], 0)))
  const ys = uniqueSorted(points.map((point: any) => safeNumber(point?.position?.[1], 0)))
  return {
    id: String(mesh?.id || ''),
    origin_x: String(xs[0] ?? 0),
    origin_y: String(ys[0] ?? 0),
    cell_size: String(xs.length > 1 ? xs[1] - xs[0] : 4),
    cols: String(Math.max(1, xs.length - 1)),
    rows: String(Math.max(1, ys.length - 1)),
    base_elevation: String(safeNumber(points[0]?.elevation, 0)),
    slope_x: '0.08',
    slope_y: '0.04',
  }
}

function createResources(): DisciplineResourceConfig[] {
  return [
  {
    key: 'terrain',
    label: t('aurion.topos_terrains'),
    endpoint: '/topos/terrain',
    idPrefix: 'TOPO',
    description: t('aurion.topos_safe_parametric_topographic_mesh_in_the_real_topos'),
    allowDelete: false,
    extractItems: (payload) => payload?.terrain ?? [],
    buildFormValues: terrainMeshFormValues,
    fields: [
      { name: 'id', label: t('aurion.lares_id') },
      { name: 'origin_x', label: t('aurion.lares_field_origin_x'), type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'origin_y', label: t('aurion.lares_field_origin_y'), type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'cell_size', label: t('aurion.topos_cell_m'), type: 'number', step: '0.1', defaultValue: '4' },
      { name: 'cols', label: t('aurion.topos_columns'), type: 'number', step: '1', defaultValue: '4' },
      { name: 'rows', label: t('aurion.topos_rows'), type: 'number', step: '1', defaultValue: '4' },
      { name: 'base_elevation', label: t('aurion.topos_base_elevation'), type: 'number', step: '0.1', defaultValue: '0' },
      { name: 'slope_x', label: t('aurion.topos_slope_x'), type: 'number', step: '0.01', defaultValue: '0.08' },
      { name: 'slope_y', label: t('aurion.topos_slope_y'), type: 'number', step: '0.01', defaultValue: '0.04' },
    ],
    buildPayload: (values) => buildTerrainMesh(values),
    itemSummary: (item) => t('aurion.topos_points_triangles_template', undefined, { points: item.points?.length ?? 0, triangles: item.triangles?.length ?? 0 }),
  },
  {
    key: 'excavation',
    label: t('aurion.topos_excavations'),
    endpoint: '/topos/excavation',
    idPrefix: 'EXC',
    description: t('aurion.topos_cut_fill_plans_in_the_canonical_flow'),
    allowDelete: false,
    extractItems: (payload) => payload?.plans ?? [],
    buildFormValues: (item) => ({
      id: String(item?.id || ''),
      cut_volume: String(item?.cut_volume ?? 0),
      fill_volume: String(item?.fill_volume ?? 0),
      sinapi_code: String(item?.sinapi_code || ''),
    }),
    fields: [
      { name: 'id', label: t('aurion.lares_id') },
      { name: 'cut_volume', label: t('aurion.topos_cut_m3'), type: 'number', step: '0.1', defaultValue: '24' },
      { name: 'fill_volume', label: t('aurion.topos_fill_m3'), type: 'number', step: '0.1', defaultValue: '8' },
      { name: 'sinapi_code', label: t('aurion.sinapi'), defaultValue: '' },
    ],
    buildPayload: (values) => {
      const cutVolume = numberValue(values, 'cut_volume', 24)
      const fillVolume = numberValue(values, 'fill_volume', 8)
      return { id: textValue(values, 'id'), cut_volume: cutVolume, fill_volume: fillVolume, net_volume: Number((fillVolume - cutVolume).toFixed(3)), sinapi_code: textValue(values, 'sinapi_code') }
    },
    itemSummary: (item) => t('aurion.topos_cut_fill_template', undefined, { cut: item.cut_volume, fill: item.fill_volume }),
  },
]
}

function metrics(_: any, itemsByResource: Record<string, any[]>) {
  const terrainItems = itemsByResource.terrain ?? []
  const excavationItems = itemsByResource.excavation ?? []
  return [
    { label: t('aurion.topos_terrains'), value: String(terrainItems.length) },
    { label: t('aurion.topos_area'), value: `${terrainItems.reduce((sum, item) => sum + safeNumber(item?.area_m2, 0), 0).toFixed(1)} m2` },
    { label: t('aurion.elec_points'), value: String(terrainItems.reduce((sum, item) => sum + (Array.isArray(item?.points) ? item.points.length : 0), 0)) },
    { label: t('aurion.topos_excavations'), value: String(excavationItems.length) },
  ]
}

function buildEnvironmentPayload(lat: number, lon: number, radius: number, zoom: number, provider: string) {
  const latOffset = radius / 111_111
  const lonOffset = radius / (111_111 * Math.max(Math.cos((lat * Math.PI) / 180), 0.0001))
  const tile = tileXYFromLatLon(lat, lon, zoom)
  return {
    satellite_tile: { provider, z: zoom, x: tile.x, y: tile.y },
    bbox: { min_lat: lat - latOffset, min_lon: lon - lonOffset, max_lat: lat + latOffset, max_lon: lon + lonOffset },
  }
}

function buildSolarStudySummary(siteGeo: SiteGeoContext | null, editorState: {
  rotationDeg: string
  studyHour: string
}) {
  const rotationDeg = Number(siteGeo?.projectRotationDeg ?? safeNumber(editorState.rotationDeg, 0))
  const studyHour = Number(siteGeo?.shadowPreview?.studyHour ?? safeNumber(editorState.studyHour, 15))
  const solarAzimuthDeg = Number(siteGeo?.shadowPreview?.solarAzimuthDeg ?? rotationDeg + 135)
  const orientationHint = (siteGeo?.environmentDetection?.orientation_hint as Record<string, unknown> | undefined) ?? {}
  const shadowPreview = siteGeo?.shadowPreview
  const builtMasses = Number(siteGeo?.environmentDetection?.built_masses?.length ?? 0)
  const trees = Number(siteGeo?.environmentDetection?.trees?.length ?? 0)
  const morningAzimuthDeg = (rotationDeg + 95) % 360
  const afternoonAzimuthDeg = (rotationDeg + 255) % 360
  const morningShadowRatio = Math.min(0.9, 0.18 + builtMasses * 0.04 + trees * 0.015)
  const afternoonShadowRatio = Math.min(0.9, 0.22 + builtMasses * 0.05 + trees * 0.01)
  const dominantPeriod = morningShadowRatio >= afternoonShadowRatio ? 'manha' : 'tarde'
  const implantationImpact =
    dominantPeriod === 'manha'
      ? t('aurion.topos_prioritize_main_openings_and_outdoor_staying_for_the')
      : t('aurion.topos_prioritize_brise_soleils_tree_planting_and_solar_protection')

  return {
    enabled: shadowPreview?.enabled !== false,
    studyHour,
    rotationDeg,
    solarAzimuthDeg,
    morningAzimuthDeg,
    afternoonAzimuthDeg,
    shadowMap: {
      morning: Number((morningShadowRatio * 100).toFixed(0)),
      afternoon: Number((afternoonShadowRatio * 100).toFixed(0)),
      dominantPeriod,
    },
    recommendedFacade: String(
      shadowPreview?.recommendedFacade ||
      orientationHint.preferred_facade_exposure ||
      t('aurion.plat_pending')
    ),
    solarStrategy: String(
      shadowPreview?.solarStrategy ||
      orientationHint.solar_note ||
      t('aurion.topos_use_the_solar_study_to_validate_shade_openings')
    ),
    orientationStory: String(
      shadowPreview?.orientationStory ||
      shadowPreview?.summary ||
      orientationHint.facade_strategy ||
      t('aurion.topos_orientation_not_run_yet')
    ),
    implantationImpact,
  }
}

export const ToposModule: React.FC = () => {
  const i18nTick = useI18nTick() // re-render ao trocar idioma/país
  const resources = React.useMemo(() => createResources(), [i18nTick])
  const saved = React.useMemo(() => loadSiteGeoContext(), [])
  const [siteForm, setSiteForm] = React.useState({
    lat: String(saved?.lat ?? -23.5505),
    lon: String(saved?.lon ?? -46.6333),
    radius: String(saved?.radius ?? 500),
    zoom: String(saved?.tileZoom ?? 18),
    provider: String(saved?.tileProvider ?? 'google'),
  })
  const [editorState, setEditorState] = React.useState({
    projectId: 'TOPOS_EDITOR_DEMO',
    rotationDeg: String(saved?.projectRotationDeg ?? 0),
    anchorX: String(saved?.projectAnchor?.[0] ?? 0),
    anchorY: String(saved?.projectAnchor?.[1] ?? 0),
    shadowEnabled: saved?.shadowPreview?.enabled !== false,
    studyHour: String(saved?.shadowPreview?.studyHour ?? 15),
  })
  const [siteGeo, setSiteGeo] = React.useState<SiteGeoContext | null>(saved)
  const [geoBusy, setGeoBusy] = React.useState('')
  const [geoMessage, setGeoMessage] = React.useState(t('aurion.topos_load_geo_context_to_see_osm_satellite_terrain'))
  const [geoError, setGeoError] = React.useState('')

  const siteNumbers = React.useMemo(
    () => ({
      lat: safeNumber(siteForm.lat, -23.5505),
      lon: safeNumber(siteForm.lon, -46.6333),
      radius: Math.max(100, safeNumber(siteForm.radius, 500)),
      zoom: Math.max(14, Math.round(safeNumber(siteForm.zoom, 18))),
      provider: siteForm.provider || 'google',
    }),
    [siteForm]
  )

  const persistGeo = React.useCallback((patch: Partial<SiteGeoContext>) => {
    const next = saveSiteGeoContext({
      lat: patch.lat ?? siteGeo?.lat ?? siteNumbers.lat,
      lon: patch.lon ?? siteGeo?.lon ?? siteNumbers.lon,
      radius: patch.radius ?? siteGeo?.radius ?? siteNumbers.radius,
      tileZoom: patch.tileZoom ?? siteGeo?.tileZoom ?? siteNumbers.zoom,
      tileProvider: patch.tileProvider ?? siteGeo?.tileProvider ?? siteNumbers.provider,
      projectRotationDeg: patch.projectRotationDeg ?? siteGeo?.projectRotationDeg ?? safeNumber(editorState.rotationDeg, 0),
      projectAnchor: patch.projectAnchor ?? siteGeo?.projectAnchor ?? [safeNumber(editorState.anchorX, 0), safeNumber(editorState.anchorY, 0), 0],
      shadowPreview:
        patch.shadowPreview ??
        siteGeo?.shadowPreview ?? {
          enabled: editorState.shadowEnabled,
          studyHour: safeNumber(editorState.studyHour, 15),
          summary: null,
          solarAzimuthDeg: null,
          orientationStory: null,
          recommendedFacade: null,
          solarStrategy: null,
        },
      osmContext: patch.osmContext ?? siteGeo?.osmContext ?? null,
      terrainImport: patch.terrainImport ?? siteGeo?.terrainImport ?? null,
      environmentDetection: patch.environmentDetection ?? siteGeo?.environmentDetection ?? null,
    })
    setSiteGeo(next)
    return next
  }, [editorState.anchorX, editorState.anchorY, editorState.rotationDeg, editorState.shadowEnabled, editorState.studyHour, siteGeo, siteNumbers])

  const buildScene = React.useCallback((itemsByResource: Record<string, any[]>): DisciplineSceneData => {
    const base = buildToposViewerScene(itemsByResource.terrain ?? [], itemsByResource.excavation ?? [])
    if (!siteGeo) {
      return base
    }
    const osmElements = buildOsmContextSceneElements(siteGeo.osmContext, siteGeo.lat, siteGeo.lon)
    const envElements = buildDetectedEnvironmentSceneElements(siteGeo.environmentDetection, siteGeo.lat, siteGeo.lon)
    const anchor = Array.isArray(siteGeo.projectAnchor) ? siteGeo.projectAnchor : [0, 0, 0]
    const rotationDeg = safeNumber(siteGeo.projectRotationDeg, 0)
    const rotationRad = (rotationDeg * Math.PI) / 180
    const axisLength = 12
    const axisEnd: [number, number, number] = [
      Number((anchor[0] + Math.cos(rotationRad) * axisLength).toFixed(3)),
      Number((anchor[1] + Math.sin(rotationRad) * axisLength).toFixed(3)),
      0.08,
    ]
    const shadowAzimuthDeg = safeNumber(siteGeo.shadowPreview?.solarAzimuthDeg, rotationDeg + 135)
    const shadowRad = (shadowAzimuthDeg * Math.PI) / 180
    const morningShadowRad = ((rotationDeg + 95) * Math.PI) / 180
    const afternoonShadowRad = ((rotationDeg + 255) * Math.PI) / 180
    const shadowEnd: [number, number, number] = [
      Number((anchor[0] + Math.cos(shadowRad) * 8).toFixed(3)),
      Number((anchor[1] + Math.sin(shadowRad) * 8).toFixed(3)),
      0.08,
    ]
    const morningShadowEnd: [number, number, number] = [
      Number((anchor[0] + Math.cos(morningShadowRad) * 6).toFixed(3)),
      Number((anchor[1] + Math.sin(morningShadowRad) * 6).toFixed(3)),
      0.08,
    ]
    const afternoonShadowEnd: [number, number, number] = [
      Number((anchor[0] + Math.cos(afternoonShadowRad) * 6).toFixed(3)),
      Number((anchor[1] + Math.sin(afternoonShadowRad) * 6).toFixed(3)),
      0.08,
    ]
    const editorElements = [
      boxElement('TOPO_PROJECT_ANCHOR', 'project-anchor', [Number(anchor[0] ?? 0), Number(anchor[1] ?? 0), 0.22], [0.7, 0.7, 0.45], 0, {
        label: t('aurion.topos_project_anchor'),
        projectRotationDeg: rotationDeg,
        layer: 'topos-editor',
      }),
      segmentElement('TOPO_PROJECT_AXIS', 'guide', [Number(anchor[0] ?? 0), Number(anchor[1] ?? 0), 0.08], axisEnd, 0.05, 0.1, {
        label: t('aurion.topos_project_axis'),
        projectRotationDeg: rotationDeg,
        layer: 'topos-editor',
      }),
      ...(siteGeo.shadowPreview?.enabled === false
        ? []
        : [
            segmentElement('TOPO_SHADOW_AXIS', 'shadow-axis', [Number(anchor[0] ?? 0), Number(anchor[1] ?? 0), 0.08], shadowEnd, 0.04, 0.08, {
              label: t('aurion.topos_shadow_preview'),
              studyHour: siteGeo.shadowPreview?.studyHour ?? 15,
              layer: 'topos-editor',
            }),
            segmentElement('TOPO_MORNING_SHADOW_AXIS', 'shadow-axis', [Number(anchor[0] ?? 0), Number(anchor[1] ?? 0), 0.08], morningShadowEnd, 0.03, 0.06, {
              label: t('aurion.topos_morning_shadow'),
              studyHour: 9,
              layer: 'topos-editor',
            }),
            segmentElement('TOPO_AFTERNOON_SHADOW_AXIS', 'shadow-axis', [Number(anchor[0] ?? 0), Number(anchor[1] ?? 0), 0.08], afternoonShadowEnd, 0.03, 0.06, {
              label: t('aurion.topos_afternoon_shadow'),
              studyHour: 15,
              layer: 'topos-editor',
            }),
          ]),
    ]
    const tile = tileXYFromLatLon(siteGeo.lat, siteGeo.lon, siteGeo.tileZoom)
    return {
      elements: [...base.elements, ...editorElements, ...osmElements, ...envElements],
      totalElements: base.totalElements + editorElements.length + osmElements.length + envElements.length,
      viewerQuality: 'balanced',
      viewerGeo: buildViewerGeoContext({
        lat: siteGeo.lat,
        lon: siteGeo.lon,
        note: t('aurion.topos_geo_layer_note_template', undefined, { rotation: rotationDeg.toFixed(1), x: Number(anchor[0] ?? 0).toFixed(1), y: Number(anchor[1] ?? 0).toFixed(1) }),
        tileUrl: toposAPI.buildTileUrl({ provider: siteGeo.tileProvider, z: siteGeo.tileZoom, x: tile.x, y: tile.y }),
        tileProvider: siteGeo.tileProvider,
        tileZoom: siteGeo.tileZoom,
        terrainImport: siteGeo.terrainImport,
        hasOsm: osmElements.length > 0,
        hasTrees: Boolean(siteGeo.environmentDetection?.trees?.length),
        hasWater: Boolean(siteGeo.environmentDetection?.water_bodies?.length),
      }),
      }
  }, [siteGeo, i18nTick])

  const applyProjectEditorState = () => {
    persistGeo({
      projectRotationDeg: safeNumber(editorState.rotationDeg, 0),
      projectAnchor: [safeNumber(editorState.anchorX, 0), safeNumber(editorState.anchorY, 0), 0],
      shadowPreview: {
        enabled: editorState.shadowEnabled,
        studyHour: safeNumber(editorState.studyHour, 15),
        summary: siteGeo?.shadowPreview?.summary ?? null,
        solarAzimuthDeg: siteGeo?.shadowPreview?.solarAzimuthDeg ?? null,
        orientationStory: siteGeo?.shadowPreview?.orientationStory ?? null,
        recommendedFacade:
          siteGeo?.shadowPreview?.recommendedFacade ??
          String(((siteGeo?.environmentDetection?.orientation_hint as Record<string, unknown> | undefined)?.preferred_facade_exposure as string | undefined) || ''),
        solarStrategy:
          siteGeo?.shadowPreview?.solarStrategy ??
          String(((siteGeo?.environmentDetection?.orientation_hint as Record<string, unknown> | undefined)?.solar_note as string | undefined) || ''),
      },
    })
    setGeoMessage(t('aurion.topos_project_rotation_and_site_layout_anchor_applied_to'))
  }

  const refreshShadowPreview = async () => {
    setGeoBusy('shadow'); setGeoError('')
    const params = new URLSearchParams({
      project_id: editorState.projectId || 'TOPOS_EDITOR_DEMO',
      latitude: String(siteNumbers.lat),
    })
    const response = await apiClient.get<any>(`/topos/site/context-shadow-preview?${params.toString()}`)
    setGeoBusy('')
    if (response.error) return setGeoError(response.error)
    const summary =
      String(response.data?.orientation_story || response.data?.shadow_context_summary?.shadow_note || response.data?.shadow_context_summary?.alignment_note || '').trim() ||
      t('aurion.topos_basic_shadow_updated_for_the_project')
    persistGeo({
      shadowPreview: {
        enabled: editorState.shadowEnabled,
        studyHour: safeNumber(editorState.studyHour, 15),
        summary,
        solarAzimuthDeg: safeNumber(response.data?.facade_axis_relative_to_true_north_deg, response.data?.facade_axis ?? 135),
        orientationStory: String(response.data?.orientation_story || summary),
        recommendedFacade: String(response.data?.shadow_context_summary?.recommended_primary_facade || ''),
        solarStrategy: String(response.data?.shadow_context_summary?.solar_strategy || ''),
      },
    })
    setGeoMessage(summary)
  }

  const loadOsm = async () => {
    setGeoBusy('osm'); setGeoError('')
    const response = await toposAPI.getOsmContext(siteNumbers.lat, siteNumbers.lon, siteNumbers.radius)
    setGeoBusy('')
    if (response.error) return setGeoError(response.error)
    persistGeo({ osmContext: response.data ?? null })
    if (response.data?.status === 'fallback') {
      setGeoMessage(t('aurion.topos_osm_fallback_template', undefined, { reason: response.data.reason || t('aurion.topos_minimal_layers_loaded') }))
      return
    }
    setGeoMessage(t('aurion.topos_osm_loaded_with_roads_buildings_and_boundaries'))
  }

  const importTerrain = async () => {
    setGeoBusy('terrain'); setGeoError('')
    const response = await toposAPI.importTerrain(siteNumbers.lat, siteNumbers.lon)
    setGeoBusy('')
    if (response.error) return setGeoError(response.error)
    persistGeo({ terrainImport: response.data ?? null })
    if (response.data?.status === 'fallback') {
      setGeoMessage(t('aurion.topos_terrain_fallback_template', undefined, { reason: response.data.reason || t('aurion.topos_safe_procedural_mesh_active') }))
      return
    }
    setGeoMessage(t('aurion.topos_terrain_imported_for_visualization_with_opacity_and_wireframe'))
  }

  const detectEnvironment = async () => {
    setGeoBusy('environment'); setGeoError('')
    const response = await toposAPI.detectEnvironment(buildEnvironmentPayload(siteNumbers.lat, siteNumbers.lon, siteNumbers.radius, siteNumbers.zoom, siteNumbers.provider))
    setGeoBusy('')
    if (response.error) return setGeoError(response.error)
    persistGeo({ environmentDetection: response.data ?? null })
    const guidance = (response.data?.site_guidance as Record<string, unknown> | undefined)?.implantation_strategy
    const facadeStrategy = (response.data?.orientation_hint as Record<string, unknown> | undefined)?.facade_strategy
    const summaryNote = String(guidance || facadeStrategy || '').trim()
    if (response.data?.status === 'fallback') {
      setGeoMessage(t('aurion.topos_environment_fallback_template', undefined, { reason: response.data.reason || response.data.note || t('aurion.topos_partial_result'), note: summaryNote ? ` ${summaryNote}` : '' }))
      return
    }
    setGeoMessage(summaryNote ? t('aurion.topos_environment_ready_note_template', undefined, { note: summaryNote }) : t('aurion.topos_environment_detected_and_ready_for_conversion_in_flora'))
  }

  const convertTrees = async (reloadWorkspace: () => Promise<void>) => {
    if (!siteGeo?.environmentDetection?.trees?.length) return setGeoError(t('aurion.topos_no_tree_detected'))
    setGeoBusy('flora'); setGeoError('')
    for (const [index, tree] of siteGeo.environmentDetection.trees.slice(0, 24).entries()) {
      const [x, y] = lonLatToLocalPosition(safeNumber(tree.position?.[0], siteGeo.lon), safeNumber(tree.position?.[1], siteGeo.lat), siteGeo.lat, siteGeo.lon, 0)
      const response = await apiClient.post('/flora/plants', {
        id: stableResourceId('TREE_AUTO', tree.id, index),
        species: tree.species || 'arvore detectada',
        position: [x, y, 0],
        height: 4,
        canopy_radius: 1.6,
        sinapi_code: '',
      })
      if (response.error) { setGeoBusy(''); return setGeoError(response.error) }
    }
    setGeoBusy(''); await reloadWorkspace(); setGeoMessage(t('aurion.topos_detected_trees_converted_into_basic_landscaping'))
  }

  const convertWater = async (reloadWorkspace: () => Promise<void>) => {
    if (!siteGeo?.environmentDetection?.water_bodies?.length) return setGeoError(t('aurion.topos_no_water_body_detected'))
    setGeoBusy('naiade'); setGeoError('')
    for (const [index, body] of siteGeo.environmentDetection.water_bodies.slice(0, 8).entries()) {
      const local = (body.polygon ?? []).map((point) => {
        const [x, y] = lonLatToLocalPosition(safeNumber(point?.[0], siteGeo.lon), safeNumber(point?.[1], siteGeo.lat), siteGeo.lat, siteGeo.lon, 0)
        return [x, y] as [number, number]
      })
      const xs = local.map((point) => point[0]); const ys = local.map((point) => point[1]); const area = polygonArea(local)
      const minX = xs.length ? Math.min(...xs) : 0; const maxX = xs.length ? Math.max(...xs) : 6
      const minY = ys.length ? Math.min(...ys) : 0; const maxY = ys.length ? Math.max(...ys) : 4
      const response = await apiClient.post('/naiade/water-features', {
        id: stableResourceId('WF_AUTO', body.id, index),
        kind: area > 80 ? 'lake' : 'reflecting_pool',
        level_id: 'L1',
        position: [Number(((minX + maxX) * 0.5).toFixed(3)), Number(((minY + maxY) * 0.5).toFixed(3)), 0],
        length_m: Number(Math.max(2, maxX - minX).toFixed(3)),
        width_m: Number(Math.max(2, maxY - minY).toFixed(3)),
        depth_m: area > 80 ? 1.2 : 0.6,
        hydraulic_hook_id: '',
        electrical_hook_id: '',
        saturno_category: 'water_feature',
      })
      if (response.error) { setGeoBusy(''); return setGeoError(response.error) }
    }
    setGeoBusy(''); await reloadWorkspace(); setGeoMessage(t('aurion.topos_detected_water_bodies_converted_into_suggestions_for_naiade'))
  }

  return (
    <DisciplineWorkspace
      title="Topos"
      subtitle={t('aurion.topos_terrain_osm_context_satellite_environmental_detection_and_excavation')}
      uiMode="minimal"
      resources={resources}
      authoringKit={{
        createTools: [t('aurion.terrain'), t('aurion.topos_excavation'), t('aurion.topos_terrace')],
        modifyTools: [t('aurion.toolbar_cutfill'), t('aurion.topos_anchor'), t('aurion.topos_section_box')],
        analyzeTools: [t('aurion.insp_slope'), t('aurion.tree_solar'), t('aurion.topos_hydrology')],
        defaultMode: t('aurion.topos_edit_terrain'),
        spatialEditingHint: t('aurion.topos_topos_now_clearly_exposes_create_modify_analyze_to'),
      }}
      buildScene={buildScene}
      getMetrics={metrics}
      renderAuxPanel={({ itemsByResource, reloadWorkspace }) => {
        const solarStudy = buildSolarStudySummary(siteGeo, editorState)
        return (
        <div className="space-y-4">
          <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
            <div className="text-sm font-semibold uppercase tracking-wide text-slate-700">{t('aurion.topos_geo_integration_layer')}</div>
            <p className="mt-1 text-sm text-slate-600">{t('aurion.topos_loads_osm_satellite_imported_terrain_and_environmental_detection')}</p>
            <div className="mt-3 grid gap-2 lg:grid-cols-5">
              <Input value={siteForm.lat} onChange={(event) => setSiteForm((current) => ({ ...current, lat: event.target.value }))} placeholder={t('aurion.topos_latitude')} />
              <Input value={siteForm.lon} onChange={(event) => setSiteForm((current) => ({ ...current, lon: event.target.value }))} placeholder={t('aurion.topos_longitude')} />
              <Input value={siteForm.radius} onChange={(event) => setSiteForm((current) => ({ ...current, radius: event.target.value }))} placeholder={t('aurion.topos_radius_m')} />
              <Input value={siteForm.zoom} onChange={(event) => setSiteForm((current) => ({ ...current, zoom: event.target.value }))} placeholder={t('aurion.topos_zoom')} />
              <Input value={siteForm.provider} onChange={(event) => setSiteForm((current) => ({ ...current, provider: event.target.value }))} placeholder={t('aurion.topos_provider')} />
            </div>
            <div className="mt-3 flex flex-wrap gap-2">
              <Button type="button" variant="outline" onClick={() => void loadOsm()} disabled={geoBusy === 'osm'}>{geoBusy === 'osm' ? t('aurion.topos_loading_osm') : t('aurion.topos_load_osm')}</Button>
              <Button type="button" variant="outline" onClick={() => void importTerrain()} disabled={geoBusy === 'terrain'}>{geoBusy === 'terrain' ? t('aurion.topos_importing_terrain') : t('aurion.topos_import_terrain')}</Button>
              <Button type="button" variant="outline" onClick={() => void detectEnvironment()} disabled={geoBusy === 'environment'}>{geoBusy === 'environment' ? t('aurion.topos_detecting_environment') : t('aurion.topos_detect_environment')}</Button>
            </div>
            <div className="mt-3 rounded-lg border border-slate-200 bg-white p-3 text-sm text-slate-700">
              <div>OSM: {siteGeo?.osmContext ? t('aurion.badge_active') : t('aurion.topos_not_loaded')}</div>
              <div>{t('aurion.topos_imported_terrain_status_template', undefined, { status: siteGeo?.terrainImport?.terrain_mesh ? t('aurion.badge_active') : t('aurion.topos_not_loaded') })}</div>
              <div>{t('aurion.topos_detected_trees_count_template', undefined, { count: siteGeo?.environmentDetection?.trees?.length ?? 0 })}</div>
              <div>{t('aurion.topos_detected_water_bodies_count_template', undefined, { count: siteGeo?.environmentDetection?.water_bodies?.length ?? 0 })}</div>
              <div>{t('aurion.topos_detected_built_masses_count_template', undefined, { count: siteGeo?.environmentDetection?.built_masses?.length ?? 0 })}</div>
              <div>
                {t('aurion.topos_recommended_facade')}{' '}
                {String(((siteGeo?.environmentDetection?.orientation_hint as Record<string, unknown> | undefined)?.preferred_facade_exposure as string | undefined) || t('aurion.plat_pending'))}
              </div>
              <div>
                {t('aurion.topos_site_layout')}{' '}
                {String(((siteGeo?.environmentDetection?.site_guidance as Record<string, unknown> | undefined)?.implantation_strategy as string | undefined) || t('aurion.plat_pending'))}
              </div>
            </div>
            <div className="mt-3 flex flex-wrap gap-2">
              <Button type="button" onClick={() => void convertTrees(reloadWorkspace)} disabled={!siteGeo?.environmentDetection?.trees?.length || geoBusy === 'flora'}>{geoBusy === 'flora' ? t('aurion.merc_converting') : t('aurion.topos_convert_detected_trees_into_landscaping')}</Button>
              <Button type="button" variant="outline" onClick={() => void convertWater(reloadWorkspace)} disabled={!siteGeo?.environmentDetection?.water_bodies?.length || geoBusy === 'naiade'}>{geoBusy === 'naiade' ? t('aurion.merc_converting') : t('aurion.topos_use_water_body_as_the_naiade_project_base')}</Button>
            </div>
            <div className="mt-3 text-sm text-slate-600">{geoMessage}</div>
            {geoError ? <div className="mt-1 text-sm text-rose-700">{geoError}</div> : null}
          </div>

          <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
            <div className="text-sm font-semibold uppercase tracking-wide text-slate-700">{t('aurion.topos_topos_editor')}</div>
            <p className="mt-1 text-sm text-slate-600">{t('aurion.topos_rotate_the_project_reposition_the_anchor_on_the')}</p>
            <div className="mt-3 grid gap-2 lg:grid-cols-5">
              <Input value={editorState.projectId} onChange={(event) => setEditorState((current) => ({ ...current, projectId: event.target.value }))} placeholder={t('aurion.topos_project_id')} />
              <Input value={editorState.rotationDeg} onChange={(event) => setEditorState((current) => ({ ...current, rotationDeg: event.target.value }))} placeholder={t('aurion.topos_rotation_deg')} />
              <Input value={editorState.anchorX} onChange={(event) => setEditorState((current) => ({ ...current, anchorX: event.target.value }))} placeholder={t('aurion.topos_anchor_x')} />
              <Input value={editorState.anchorY} onChange={(event) => setEditorState((current) => ({ ...current, anchorY: event.target.value }))} placeholder={t('aurion.topos_anchor_y')} />
              <Input value={editorState.studyHour} onChange={(event) => setEditorState((current) => ({ ...current, studyHour: event.target.value }))} placeholder={t('aurion.topos_shadow_hour')} />
            </div>
            <div className="mt-3 flex flex-wrap gap-2">
              <Button type="button" onClick={applyProjectEditorState}>{t('aurion.topos_apply_rotation_and_positioning')}</Button>
              <Button type="button" variant={editorState.shadowEnabled ? 'default' : 'outline'} onClick={() => setEditorState((current) => ({ ...current, shadowEnabled: !current.shadowEnabled }))}>
                {editorState.shadowEnabled ? t('aurion.topos_shadow_on') : t('aurion.topos_shadow_off')}
              </Button>
              <Button type="button" variant="outline" onClick={() => void refreshShadowPreview()} disabled={geoBusy === 'shadow'}>
                {geoBusy === 'shadow' ? t('aurion.topos_updating_shadow') : t('aurion.topos_update_basic_shadow')}
              </Button>
            </div>
            <div className="mt-3 rounded-lg border border-slate-200 bg-white p-3 text-sm text-slate-700">
              <div>{t('aurion.topos_current_rotation_degrees_degrees_template', undefined, { degrees: Number(siteGeo?.projectRotationDeg ?? safeNumber(editorState.rotationDeg, 0)).toFixed(1) })}</div>
              <div>
                {t('aurion.topos_anchor_x_y_template', undefined, { x: Number(siteGeo?.projectAnchor?.[0] ?? safeNumber(editorState.anchorX, 0)).toFixed(1), y: Number(siteGeo?.projectAnchor?.[1] ?? safeNumber(editorState.anchorY, 0)).toFixed(1) })}
              </div>
              <div>{t('aurion.topos_shadow_summary_template', undefined, { summary: siteGeo?.shadowPreview?.summary || t('aurion.topos_not_calculated_yet') })}</div>
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <div className="text-sm font-semibold uppercase tracking-wide text-slate-700">{t('aurion.topos_simple_solar_study')}</div>
                <p className="mt-1 text-sm text-slate-600">{t('aurion.topos_safe_visual_feedback_to_guide_main_facade_basic')}</p>
              </div>
              <span
                className={`rounded-full px-3 py-1 text-xs font-medium ${
                  solarStudy.enabled
                    ? 'border border-amber-200 bg-amber-50 text-amber-700'
                    : 'border border-slate-200 bg-slate-50 text-slate-600'
                }`}
              >
                {solarStudy.enabled ? t('aurion.topos_solar_active') : t('aurion.topos_solar_paused')}
              </span>
            </div>
            <div className="mt-3 grid gap-2 lg:grid-cols-3">
              <div className="rounded-lg border border-slate-100 bg-slate-50 px-3 py-3 text-sm text-slate-700">
                <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.topos_study_hour')}</div>
                <div className="mt-1 font-semibold text-slate-900">{solarStudy.studyHour}:00</div>
                <div className="mt-1 text-xs text-slate-500">{t('aurion.topos_azimuth_degrees_degrees_template', undefined, { degrees: solarStudy.solarAzimuthDeg.toFixed(1) })}</div>
              </div>
              <div className="rounded-lg border border-slate-100 bg-slate-50 px-3 py-3 text-sm text-slate-700">
                <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.topos_suggested_facade')}</div>
                <div className="mt-1 font-semibold text-slate-900">{solarStudy.recommendedFacade}</div>
                <div className="mt-1 text-xs text-slate-500">{t('aurion.topos_current_rotation_degrees_degrees_template_2', undefined, { degrees: solarStudy.rotationDeg.toFixed(1) })}</div>
              </div>
              <div className="rounded-lg border border-slate-100 bg-slate-50 px-3 py-3 text-sm text-slate-700">
                <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.topos_strategy')}</div>
                <div className="mt-1 text-xs text-slate-600">{solarStudy.solarStrategy}</div>
              </div>
            </div>
            <div className="mt-3 grid gap-2 lg:grid-cols-3">
              <div className="rounded-lg border border-slate-100 bg-slate-50 px-3 py-3 text-sm text-slate-700">
                <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.topos_morning')}</div>
                <div className="mt-1 font-semibold text-slate-900">{t('aurion.topos_percent_shade_template', undefined, { percent: solarStudy.shadowMap.morning })}</div>
                <div className="mt-1 text-xs text-slate-500">{t('aurion.topos_azimuth_degrees_degrees_template', undefined, { degrees: solarStudy.morningAzimuthDeg.toFixed(1) })}</div>
              </div>
              <div className="rounded-lg border border-slate-100 bg-slate-50 px-3 py-3 text-sm text-slate-700">
                <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.topos_afternoon')}</div>
                <div className="mt-1 font-semibold text-slate-900">{t('aurion.topos_percent_shade_template', undefined, { percent: solarStudy.shadowMap.afternoon })}</div>
                <div className="mt-1 text-xs text-slate-500">{t('aurion.topos_azimuth_degrees_degrees_template', undefined, { degrees: solarStudy.afternoonAzimuthDeg.toFixed(1) })}</div>
              </div>
              <div className="rounded-lg border border-slate-100 bg-slate-50 px-3 py-3 text-sm text-slate-700">
                <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.topos_dominant')}</div>
                <div className="mt-1 font-semibold text-slate-900">{solarStudy.shadowMap.dominantPeriod === 'manha' ? t('aurion.topos_morning') : t('aurion.topos_afternoon')}</div>
                <div className="mt-1 text-xs text-slate-500">{t('aurion.topos_simplified_shadow_map_for_site_layout')}</div>
              </div>
            </div>
            <div className="mt-3 rounded-lg border border-slate-200 bg-slate-50 px-3 py-3 text-sm text-slate-700">
              {solarStudy.orientationStory}
            </div>
            <div className="mt-3 rounded-lg border border-sky-200 bg-sky-50 px-3 py-3 text-sm text-sky-800">
              {solarStudy.implantationImpact}
            </div>
          </div>

          <AiUserAssistPanel
            title={t('aurion.topos_guided_site_layout_suggestions')}
            message={t('aurion.topos_the_topos_ux_now_responds_to_the_site')}
            statusLabel={solarStudy.enabled ? t('aurion.topos_solar_study_active') : siteGeo?.environmentDetection ? t('aurion.topos_context_detected') : t('aurion.topos_waiting_for_geo')}
            suggestions={[
              siteGeo?.osmContext ? t('aurion.topos_use_the_project_anchor_to_align_the_site') : t('aurion.topos_load_osm_before_positioning_the_project_on_the'),
              siteGeo?.terrainImport?.terrain_mesh ? t('aurion.topos_apply_the_project_rotation_after_validating_the_relief') : t('aurion.topos_import_the_terrain_to_validate_cuts_slopes_and'),
              siteGeo?.environmentDetection?.built_masses?.length ? t('aurion.topos_review_shade_and_setbacks_because_the_built_surroundings') : t('aurion.topos_with_more_open_surroundings_test_site_layout_and'),
              t('aurion.topos_use_facade_reference_template', undefined, { facade: solarStudy.recommendedFacade, azimuth: solarStudy.solarAzimuthDeg.toFixed(0) }),
            ]}
          />

          <div className="space-y-2 text-sm text-slate-600">
            <div className="font-medium text-slate-900">{t('aurion.topos_topos_flow_notes')}</div>
            <div>{t('aurion.topos_terrains_and_excavations_remain_in_the_existing_contract')}</div>
            <div>{t('aurion.topos_shared_geo_context_saved_locally_for_vesta_to')}</div>
            <div>{t('aurion.topos_loaded_terrains_terrain_loaded_excavations_excavation_template', undefined, { terrain: itemsByResource.terrain?.length ?? 0, excavation: itemsByResource.excavation?.length ?? 0 })}</div>
          </div>
        </div>
      )}}
    />
  )
}
