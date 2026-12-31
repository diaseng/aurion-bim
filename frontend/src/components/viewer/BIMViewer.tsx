import React, { useRef, useEffect } from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'
import type { MessageKey } from '@/i18n/messages'
import * as THREE from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { clone as cloneSkeleton } from 'three/addons/utils/SkeletonUtils.js'
import { cn } from '@/utils/cn'
import {
  createViewerMetricsCollector,
  shouldEnableViewerMetricsOverlay,
  shouldLogViewerMetrics,
  type ViewerMetricsSnapshot,
} from './viewerMetrics'
import { ViewerMetricsOverlay } from './ViewerMetricsOverlay'
import type { CollaborationSummary } from '@/api/collaboration'
import {
  buildInitialViewerGeoState,
  buildViewerGeoObjects,
  filterElementsForViewer,
} from './viewerGeo'
import { CanvasHUD } from './CanvasHUD'
import { useAppStore } from '@/state/appStore'
import { useViewportStore } from '@/state/viewportStore'
import { useWorkspaceShellStore } from '@/state/workspaceShellStore'

export interface BIMViewerProps extends React.HTMLAttributes<HTMLDivElement> {
  sceneData?: any // IFC scene data will be passed here
  showFirstActionOverlay?: boolean
  canvasHud?: {
    title?: string
    lines?: string[]
    badges?: string[]
    currentTool?: string
    instructions?: string[]
    snapState?: string | null
    gridState?: string | null
    interactionState?: string | null
  } | null
  onElementSelect?: (element: any) => void
  onElementHover?: (element: any) => void
  onResolveFocusedClash?: () => void
  onRequestTransform?: (request: {
    mode: 'move' | 'rotate' | 'scale' | 'align_x' | 'align_y' | 'match_size'
    axis?: 'x' | 'y' | 'z'
    value?: number
  }) => void
  onEditingModeChange?: (mode: 'move' | 'rotate' | 'scale') => void
  editingSurface?: {
    enabled: boolean
    mode: 'move' | 'rotate' | 'scale'
    snapLabel?: string
    constraintLabel?: string
    selectedLabel?: string
  } | null
  selectedElementId?: string | null
  deletingElementId?: string | null
  hoveredElementId?: string | null
  collaboration?: (CollaborationSummary & {
    current_user_id?: string | null
    warning_message?: string
    editing_element_id?: string | null
  }) | null
  review?: {
    active_revision_id?: string | null
    active_review_id?: string | null
    review_status?: string | null
    comment_count: number
    open_comment_count: number
    focused_element_id?: string | null
    highlighted_elements: Array<{
      element_id: string
      status: string
      review_status?: string | null
      discipline?: string | null
    }>
  } | null
  coordination?: {
    active_revision_id?: string | null
    clash_count: number
    open_clash_count: number
    focused_clash_id?: string | null
    focused_severity?: string | null
    focused_status?: string | null
    highlighted_elements: Array<{
      element_id: string
      clash_id: string
      role: 'source' | 'target'
      severity: string
      status: string
      focused?: boolean
    }>
  } | null
  analysis?: {
    discipline?: string | null
    warnings: string[]
    issue_groups?: Array<{
      group: string
      label: string
      severity: string
      count: number
      element_ids: string[]
    }>
    severity_counts?: Record<string, number>
    highlighted_elements: Array<{
      element_id: string
      status: string
      badge: string
      message: string
      discipline?: string
      severity?: string
    }>
  } | null
}

type ViewerQuality = 'high' | 'balanced' | 'low'

const BALANCED_ELEMENT_THRESHOLD = 250
const LOW_QUALITY_ELEMENT_THRESHOLD = 1200
const ACTIVE_RENDER_WINDOW_MS: Record<ViewerQuality, number> = {
  high: 480,
  balanced: 360,
  low: 260,
}
const IDLE_RENDER_DELAY_MS: Record<ViewerQuality, number> = {
  high: 120,
  balanced: 180,
  low: 240,
}
const VIEWER_METRICS_OVERLAY_ENABLED = shouldEnableViewerMetricsOverlay()
const VIEWER_METRICS_LOG_ENABLED = shouldLogViewerMetrics()
const GEO_LAYER_LABELS = {
  osm: 'aurion.bimv_osm',
  satellite: 'aurion.bimv_satelite',
  terrain: 'aurion.terrain',
  trees: 'aurion.bimv_arvores',
  water: 'aurion.bimv_agua',
} as const
const ELEMENT_LAYER_LABELS: Record<string, MessageKey> = {
  'vesta-walls': 'aurion.walls',
  'vesta-openings': 'aurion.bimv_aberturas',
  'vesta-slabs': 'aurion.bimv_lajes',
  'vesta-ceilings': 'aurion.bimv_forros',
  'vesta-roofs': 'aurion.bimv_coberturas',
  'vesta-stairs': 'aurion.bimv_escadas',
  'vesta-rooms': 'aurion.rooms',
  'vesta-guides': 'aurion.bimv_guides',
  'vesta-grids': 'aurion.tree_grids',
  'central-ifc': 'aurion.bimv_modelo_ifc_central',
  'flora-zones': 'aurion.flora_zones',
  'flora-vegetation': 'aurion.flora_vegetation_2',
  'flora-hardscape': 'aurion.tree_hardscape',
  'flora-furniture': 'aurion.flora_furniture',
  'flora-irrigation': 'aurion.flora_irrigation',
  'flora-lighting': 'aurion.bimv_iluminacao_outdoor',
  'naiade-water': 'aurion.bimv_piscinas_e_agua',
  'stadium-courts': 'aurion.stad_courts',
  'stadium-support': 'aurion.bimv_support_zones',
  'stadium-equipment': 'aurion.stad_equipment',
  'stadium-lighting': 'aurion.stad_lighting_plain',
  'stadium-assets': 'aurion.bimv_assets_outdoor',
  'topos-terrain': 'aurion.bimv_terreno_modelado',
  'topos-excavation': 'aurion.bimv_corte_e_aterro',
  'topos-editor': 'aurion.bimv_editor_de_implantacao',
}
const FIRST_ACTION_COPY: Record<string, { title: string; instruction: string }> = {
  lares: {
    title: 'aurion.bimv_insira_um_movel',
    instruction: 'aurion.bimv_arraste_do_catalogo_ou_clique_para_comecar',
  },
  naiade: {
    title: 'aurion.bimv_crie_uma_piscina',
    instruction: 'aurion.bimv_defina_o_formato_no_canvas',
  },
  stadium: {
    title: 'aurion.bimv_insira_elementos_esportivos',
    instruction: 'aurion.bimv_comece_posicionando_no_campo',
  },
}
const GEO_ONLY_LAYER_KEYS = new Set(['osm', 'satellite', 'terrain', 'trees', 'water'])
const sharedGltfLoader = new GLTFLoader()
const assetTemplateCache = new Map<string, Promise<THREE.Object3D>>()

function safeArray(value: unknown): any[] {
  return Array.isArray(value) ? value : []
}

function formatElementLayerLabel(layer: string): string {
  const normalized = String(layer || '').toLowerCase()
  if (ELEMENT_LAYER_LABELS[normalized]) {
    return t(ELEMENT_LAYER_LABELS[normalized])
  }
  return normalized
    .split(/[_-]+/)
    .filter(Boolean)
    .map((chunk) => chunk.charAt(0).toUpperCase() + chunk.slice(1))
    .join(' ')
}

function collectElementLayerDefinitions(sceneData: any): Array<{ key: string; label: string; initialVisible: boolean }> {
  const fromScene = safeArray(sceneData?.viewerLayers)
    .map((item) => ({
      key: String(item?.key || '').toLowerCase(),
      label: String(item?.label || ''),
      initialVisible: item?.initialVisible !== false,
    }))
    .filter((item) => item.key && !GEO_ONLY_LAYER_KEYS.has(item.key))

  const fromElements = safeArray(sceneData?.elements)
    .map((element) => String(element?.layer || element?.properties?.layer || '').toLowerCase())
    .filter((layer) => layer && !GEO_ONLY_LAYER_KEYS.has(layer))

  const definitions = new Map<string, { key: string; label: string; initialVisible: boolean }>()
  fromScene.forEach((item) => {
    definitions.set(item.key, {
      key: item.key,
      label: item.label || formatElementLayerLabel(item.key),
      initialVisible: item.initialVisible,
    })
  })
  fromElements.forEach((layer) => {
    if (!definitions.has(layer)) {
      definitions.set(layer, {
        key: layer,
        label: formatElementLayerLabel(layer),
        initialVisible: true,
      })
    }
  })
  return Array.from(definitions.values())
}

function inferElementCount(sceneData: any): number {
  if (!sceneData || typeof sceneData !== 'object') {
    return 0
  }
  const elements = safeArray(sceneData.elements)
  if (elements.length > 0) {
    return elements.length
  }
  const totalElements = Number(sceneData.totalElements)
  return Number.isFinite(totalElements) && totalElements > 0 ? totalElements : 0
}

function resolveViewerQuality(sceneData: any): ViewerQuality {
  const explicit = String(sceneData?.viewerQuality || '').toLowerCase()
  if (explicit === 'low' || explicit === 'balanced' || explicit === 'high') {
    return explicit
  }
  const count = inferElementCount(sceneData)
  if (count >= LOW_QUALITY_ELEMENT_THRESHOLD) {
    return 'low'
  }
  if (count >= BALANCED_ELEMENT_THRESHOLD) {
    return 'balanced'
  }
  return 'high'
}

function colorForElementType(type: string): number {
  const normalized = String(type || '').toLowerCase()
  if (normalized === 'osm-road') return 0x748091
  if (normalized === 'osm-building') return 0xa5adb8
  if (normalized === 'wall') return 0x8c8c8c
  if (normalized === 'slab' || normalized === 'floor') return 0x9da6b2
  if (normalized === 'ceiling') return 0xd8dee8
  if (normalized === 'column' || normalized === 'beam') return 0x7a868f
  if (normalized === 'door') return 0xb38b5d
  if (normalized === 'window') return 0x6fa7d9
  if (normalized === 'roof') return 0x75696b
  if (normalized === 'stair') return 0x9b8571
  if (normalized === 'furniture') return 0xc28c5a
  if (normalized === 'interior-layout') return 0xe7d7b1
  if (normalized === 'pipe' || normalized === 'reservoir' || normalized === 'pump') return 0x2e8bb8
  if (normalized === 'conduit' || normalized === 'cable' || normalized === 'panel') return 0xe2a53b
  if (normalized === 'outlet' || normalized === 'light' || normalized === 'spda') return 0xf0c14b
  if (normalized === 'electrical-point') return 0xf59e0b
  if (normalized === 'circuit') return 0xd97706
  if (normalized === 'hydraulic-fixture') return 0x38bdf8
  if (normalized === 'pool' || normalized === 'spa' || normalized === 'water_feature') return 0x33a4d8
  if (normalized === 'ornamental-lake') return 0x2a9fd6
  if (normalized === 'solar-roof') return 0x8f826f
  if (normalized === 'solar-panel') return 0x2f5d9c
  if (normalized === 'solar-inverter') return 0x5f6470
  if (normalized.includes('terrain')) return 0x8d7b5c
  if (normalized === 'landscape-path') return 0x8f8260
  if (normalized === 'landscape-lawn') return 0x6e9d58
  if (normalized === 'landscape-zone-planting') return 0x7cb56b
  if (normalized === 'landscape-zone-hardscape') return 0xb6a37c
  if (normalized === 'landscape-zone-irrigation') return 0x5ea9c7
  if (normalized === 'deck') return 0xa9794b
  if (normalized === 'pergola') return 0xc19055
  if (normalized === 'playground') return 0xe2a53b
  if (normalized === 'bench') return 0x9d7147
  if (normalized === 'planter') return 0x8e8f63
  if (normalized === 'streetlight' || normalized === 'signage') return 0xf0cf57
  if (normalized === 'sidewalk' || normalized === 'footbridge') return 0x8e8773
  if (normalized === 'terrain_stair') return 0x9f8d73
  if (normalized === 'fence') return 0x6e6f76
  if (normalized === 'kiosk') return 0xa27e58
  if (normalized === 'bleacher') return 0x8b8b73
  if (normalized === 'retaining-wall') return 0x7f7a72
  if (normalized === 'surface-drainage') return 0x2784ab
  if (normalized === 'drainage') return 0x2784ab
  if (normalized === 'exterior-lighting') return 0xf0cf57
  if (normalized === 'excavation') return 0xa56432
  if (normalized === 'plot') return 0xbfc7a3
  if (normalized === 'zone') return 0xcbd5b1
  if (normalized === 'guide') return 0x38bdf8
  if (normalized === 'reference-line') return 0x1d4ed8
  if (normalized === 'shadow-axis') return 0xf59e0b
  if (normalized === 'project-anchor') return 0x0f766e
  if (normalized === 'grid-line') return 0x475569
  if (normalized === 'urban-building') return 0x6f7d8c
  if (normalized.includes('plant') || normalized === 'canopy') return 0x4b8f4b
  if (normalized === 'irrigation') return 0x2f9cbf
  if (normalized === 'landscape-terrain') return 0x5f8d4e
  if (normalized === 'sports-court') return 0x4f7f4a
  if (normalized === 'sports-equipment') return 0xd67b3f
  if (normalized === 'sports-light') return 0xf0cf57
  if (normalized === 'sports-support') return 0x8b8b73
  if (normalized === 'sports-support-zone') return 0xa6a58a
  if (normalized === 'sports-drainage') return 0x2784ab
  if (normalized === 'ai-issue') return 0xd64b4b
  if (normalized === 'ai-suggestion') return 0xe2a53b
  if (normalized === 'ai-applied') return 0x44a36f
  return 0x8fa3b8
}

function colorForDiscipline(discipline: string): number {
  const normalized = String(discipline || '').toLowerCase()
  if (normalized === 'electrical') return 0xe8b44b
  if (normalized === 'hydraulic') return 0x43a4d8
  if (normalized === 'structural') return 0x7d8894
  if (normalized === 'interior') return 0xbc9562
  return 0x8fa3b8
}

function colorForMaterialPreset(materialPreset: string): number | null {
  const normalized = String(materialPreset || '').toLowerCase()
  if (!normalized) return null
  if (normalized.includes('offwhite') || normalized.includes('plaster')) return 0xe7e0d2
  if (normalized.includes('masonry')) return 0xc98d5e
  if (normalized.includes('wood') || normalized.includes('oak') || normalized.includes('mdf')) return 0xb8895c
  if (normalized.includes('glass') || normalized.includes('aluminum')) return 0x8fb2c8
  if (normalized.includes('concrete')) return 0x9fa4a9
  if (normalized.includes('ceramic')) return 0xf4f5f0
  if (normalized.includes('polymer')) return 0xece8df
  return null
}

function colorForSceneElement(element: any): number {
  const materialPreset = String(
    element?.properties?.material_preset ||
      element?.properties?.catalog?.generation_metadata?.material_preset?.material_id ||
      element?.properties?.catalog?.default_parameters?.material_preset ||
      element?.material ||
      ''
  )
  const materialColor = colorForMaterialPreset(materialPreset)
  if (materialColor !== null) {
    return materialColor
  }
  const discipline = String(element?.discipline || element?.properties?.discipline || '')
  if (discipline) {
    return colorForDiscipline(discipline)
  }
  return colorForElementType(String(element?.type || 'generic'))
}

function colorForReviewHighlight(status: string, reviewStatus?: string | null, focused = false): number {
  if (focused) return 0x0284c7
  if (String(reviewStatus || '').toLowerCase() === 'changes_requested') return 0xdc2626
  if (String(status || '').toLowerCase() === 'resolved') return 0x059669
  if (String(reviewStatus || '').toLowerCase() === 'approved') return 0x0f766e
  return 0xd97706
}

function colorForCoordinationHighlight(
  severity: string,
  status: string,
  role: 'source' | 'target',
  focused = false
): number {
  const normalizedStatus = String(status || '').toLowerCase()
  const normalizedSeverity = String(severity || '').toLowerCase()

  if (normalizedStatus === 'resolved') {
    return role === 'source' ? 0x059669 : 0x10b981
  }
  if (normalizedStatus === 'ignored') {
    return role === 'source' ? 0x64748b : 0x94a3b8
  }
  if (focused && normalizedSeverity === 'high') {
    return role === 'source' ? 0xb91c1c : 0xf97316
  }
  if (focused && normalizedSeverity === 'medium') {
    return role === 'source' ? 0xb45309 : 0xf59e0b
  }
  if (focused) {
    return role === 'source' ? 0x1d4ed8 : 0x38bdf8
  }
  if (normalizedSeverity === 'high') {
    return role === 'source' ? 0xdc2626 : 0xfb7185
  }
  if (normalizedSeverity === 'medium') {
    return role === 'source' ? 0xd97706 : 0xfbbf24
  }
  return role === 'source' ? 0x0284c7 : 0x7dd3fc
}

function colorForAnalysisHighlight(status: string, severity: string, focused = false): number {
  const normalizedStatus = String(status || 'warning').toLowerCase()
  const normalizedSeverity = String(severity || 'medium').toLowerCase()
  if (focused && normalizedSeverity === 'high') return 0x991b1b
  if (focused && normalizedSeverity === 'medium') return 0xb45309
  if (focused) return 0x0369a1
  if (normalizedStatus === 'error' || normalizedSeverity === 'high') return 0xea580c
  if (normalizedSeverity === 'medium') return 0xf59e0b
  return 0xeab308
}

function colorForSelectionState(selected = false, hovered = false): number {
  if (selected) return 0x0f766e
  if (hovered) return 0x14b8a6
  return 0x8fa3b8
}

function colorForDeleteState(): number {
  return 0xdc2626
}

function resolveAssetUrl(element: any): string {
  return String(element?.assetUrl || element?.properties?.assetUrl || element?.properties?.glb_public_url || '')
}

function cloneAssetTemplate(object: THREE.Object3D): THREE.Object3D {
  try {
    return cloneSkeleton(object)
  } catch {
    return object.clone(true)
  }
}

function loadAssetTemplate(assetUrl: string): Promise<THREE.Object3D> {
  const existing = assetTemplateCache.get(assetUrl)
  if (existing) {
    return existing
  }
  const request = new Promise<THREE.Object3D>((resolve, reject) => {
    sharedGltfLoader.load(
      assetUrl,
      (gltf: { scene: THREE.Object3D }) => resolve(gltf.scene),
      undefined,
      reject
    )
  }).catch((error) => {
    assetTemplateCache.delete(assetUrl)
    throw error
  })
  assetTemplateCache.set(assetUrl, request)
  return request
}

function applyElementTransform(object: THREE.Object3D, element: any): void {
  const position = safeArray(element?.geometry?.position)
  const rotation = safeArray(element?.geometry?.rotation)
  const scale = safeArray(element?.geometry?.scale)
  object.position.set(
    Number(position[0] ?? 0),
    Number(position[1] ?? 0),
    Number(position[2] ?? 0)
  )
  object.rotation.set(
    Number(rotation[0] ?? 0),
    Number(rotation[1] ?? 0),
    Number(rotation[2] ?? 0)
  )
  object.scale.set(
    Math.max(0.05, Number(scale[0] ?? 1)),
    Math.max(0.05, Number(scale[1] ?? 1)),
    Math.max(0.05, Number(scale[2] ?? 1))
  )
}

function createAssetFallback(element: any, colorOverride?: number): THREE.Mesh {
  const geometry = new THREE.BoxGeometry(1, 1, 1)
  const material = new THREE.MeshStandardMaterial({
    color: colorOverride ?? colorForSceneElement(element),
    opacity: 0.35,
    transparent: true,
  })
  const mesh = new THREE.Mesh(geometry, material)
  mesh.name = `AssetFallback_${String(element?.id || 'asset')}`
  applyElementTransform(mesh, element)
  return mesh
}

function createIssueBadge(element: any, severity: string, badge: string): THREE.Mesh {
  const geometry = new THREE.SphereGeometry(0.14, 12, 12)
  const material = new THREE.MeshStandardMaterial({
    color:
      String(severity).toLowerCase() === 'high'
        ? 0xdc2626
        : String(severity).toLowerCase() === 'low'
        ? 0x0284c7
        : 0xf59e0b,
    emissive:
      String(severity).toLowerCase() === 'high'
        ? 0x7f1d1d
        : String(severity).toLowerCase() === 'low'
        ? 0x0c4a6e
        : 0x92400e,
    emissiveIntensity: 0.45,
  })
  const mesh = new THREE.Mesh(geometry, material)
  const position = safeArray(element?.geometry?.position)
  const scale = safeArray(element?.geometry?.scale)
  mesh.position.set(
    Number(position[0] ?? 0),
    Number(position[1] ?? 0),
    Number(position[2] ?? 0) + Math.max(Number(scale[2] ?? 1) * 0.6, 0.55)
  )
  mesh.name = `IssueBadge_${String(badge || 'warning')}_${String(element?.id || 'element')}`
  mesh.userData = {
    badgeOnly: true,
  }
  return mesh
}

function disposeMaterial(material: THREE.Material | THREE.Material[]): void {
  const list = Array.isArray(material) ? material : [material]
  list.forEach((mat) => {
    const asRecord = mat as unknown as Record<string, unknown>
    Object.keys(asRecord).forEach((key) => {
      const value = asRecord[key]
      if (value && typeof value === 'object' && 'isTexture' in (value as Record<string, unknown>)) {
        ;(value as THREE.Texture).dispose()
      }
    })
    mat.dispose()
  })
}

function disposeObject3D(object: THREE.Object3D): void {
  object.traverse((child) => {
    const meshLike = child as THREE.Mesh
    if (meshLike.geometry) {
      meshLike.geometry.dispose()
    }
    if (meshLike.material) {
      disposeMaterial(meshLike.material)
    }
  })
}

function applyReviewTint(object: THREE.Object3D, colorValue: number): void {
  const tint = new THREE.Color(colorValue)
  object.traverse((child) => {
    const meshLike = child as THREE.Mesh
    if (!meshLike.isMesh || !meshLike.material) {
      return
    }

    const materials = Array.isArray(meshLike.material) ? meshLike.material : [meshLike.material]
    materials.forEach((material) => {
      const candidate = material as THREE.MeshStandardMaterial
      if ('color' in candidate && candidate.color) {
        candidate.color.lerp(tint, 0.35)
      }
      if ('emissive' in candidate && candidate.emissive) {
        candidate.emissive.copy(tint)
        candidate.emissiveIntensity = 0.3
      }
    })
  })
}

type PreviewToolIntent = 'select' | 'wall' | 'door' | 'window' | 'measure' | 'move' | 'linear' | 'placement' | 'area'

function resolvePreviewToolIntent(label?: string | null): PreviewToolIntent {
  const normalized = String(label || '').toLowerCase()
  if (normalized.includes('parede') || normalized.includes('wall')) return 'wall'
  if (normalized.includes('porta') || normalized.includes('door')) return 'door'
  if (normalized.includes('janela') || normalized.includes('window')) return 'window'
  if (normalized.includes('cota') || normalized.includes('measure') || normalized.includes('ruler')) return 'measure'
  if (normalized.includes('move') || normalized.includes('mover')) return 'move'
  if (
    [
      'tubo',
      'pipe',
      'rede',
      'conduit',
      'eletroduto',
      'cabo',
      'cable',
      'circuit',
      'viga',
      'beam',
      'string',
      'ligacao',
      'ligação',
      'path',
      'caminho',
    ].some((marker) => normalized.includes(marker))
  ) {
    return 'linear'
  }
  if (
    ['terreno', 'terrain', 'quadra', 'court', 'campo', 'zone', 'zona', 'layout', 'patamar', 'cut/fill'].some((marker) =>
      normalized.includes(marker)
    )
  ) {
    return 'area'
  }
  if (
    [
      'pilar',
      'column',
      'funda',
      'sapata',
      'reservatorio',
      'reservatório',
      'bomba',
      'pump',
      'panel',
      'painel',
      'movel',
      'móvel',
      'arvore',
      'árvore',
      'plant',
      'piscina',
      'pool',
      'spa',
      'lago',
      'goal',
      'trave',
      'poste',
      'refletor',
      'inversor',
      'sistema',
      'array',
    ].some((marker) => normalized.includes(marker))
  ) {
    return 'placement'
  }
  return 'select'
}

function isPreviewToolActive(toolIntent: PreviewToolIntent, interactionState?: string | null): boolean {
  if (interactionState === 'tool_selected' || interactionState === 'drawing') {
    return toolIntent !== 'select'
  }
  return (
    toolIntent === 'wall' ||
    toolIntent === 'door' ||
    toolIntent === 'window' ||
    toolIntent === 'measure' ||
    toolIntent === 'linear' ||
    toolIntent === 'placement' ||
    toolIntent === 'area'
  )
}

function previewWorldPointFromClient(
  clientX: number,
  clientY: number,
  rect: DOMRect
): [number, number, number] {
  const normalizedX = rect.width > 0 ? (clientX - rect.left) / rect.width : 0.5
  const normalizedY = rect.height > 0 ? (clientY - rect.top) / rect.height : 0.5
  const span = 20
  return [
    (normalizedX - 0.5) * span,
    (0.5 - normalizedY) * span,
    0,
  ]
}

function snapPreviewPoint(
  point: [number, number, number],
  elements: any[]
): {
  snappedWorld: [number, number, number]
  label: string
  snappedToElement: boolean
} {
  let bestElement: any | null = null
  let bestDistance = Number.POSITIVE_INFINITY

  elements.forEach((element) => {
    const position = safeArray(element?.geometry?.position)
    const candidate: [number, number, number] = [
      Number(position[0] ?? 0),
      Number(position[1] ?? 0),
      Number(position[2] ?? 0),
    ]
    const distance = Math.hypot(candidate[0] - point[0], candidate[1] - point[1])
    if (distance < bestDistance && distance <= 1.2) {
      bestDistance = distance
      bestElement = candidate
    }
  })

  if (!bestElement) {
    return {
      snappedWorld: [
        Math.round(point[0] / 0.5) * 0.5,
        Math.round(point[1] / 0.5) * 0.5,
        0,
      ],
      label: 'snap: grid 0.5m',
      snappedToElement: false,
    }
  }

  const snappedWorld: [number, number, number] = [
    Math.abs(bestElement[0] - point[0]) <= 0.75 ? bestElement[0] : Math.round(point[0] / 0.5) * 0.5,
    Math.abs(bestElement[1] - point[1]) <= 0.75 ? bestElement[1] : Math.round(point[1] / 0.5) * 0.5,
    0,
  ]

  return {
    snappedWorld,
    label: t('aurion.bimv_snap_host_template', undefined, { x: snappedWorld[0].toFixed(1), y: snappedWorld[1].toFixed(1) }),
    snappedToElement: true,
  }
}

function projectPreviewWorldToScreen(
  world: [number, number, number],
  camera: THREE.PerspectiveCamera,
  rect: DOMRect
): { x: number; y: number } {
  const projected = new THREE.Vector3(world[0], world[1], world[2]).project(camera)
  return {
    x: ((projected.x + 1) / 2) * rect.width,
    y: ((-projected.y + 1) / 2) * rect.height,
  }
}

function previewDistanceLabel(start: [number, number, number], end: [number, number, number]): string {
  return `${Math.hypot(end[0] - start[0], end[1] - start[1]).toFixed(2)} m`
}

export const BIMViewer: React.FC<BIMViewerProps> = ({
  className,
  sceneData,
  showFirstActionOverlay = true,
  canvasHud,
  onElementSelect,
  onElementHover,
  onResolveFocusedClash,
  onRequestTransform,
  onEditingModeChange,
  editingSurface,
  selectedElementId,
  deletingElementId,
  hoveredElementId,
  collaboration,
  review,
  coordination,
  analysis,
  ...props
}) => {
  const i18nTick = useI18nTick() // re-render ao trocar idioma/país
  const [viewerMetricsSnapshot, setViewerMetricsSnapshot] = React.useState<ViewerMetricsSnapshot | null>(null)
  const [geoState, setGeoState] = React.useState(() => buildInitialViewerGeoState(sceneData?.viewerGeo))
  const [elementLayerVisibility, setElementLayerVisibility] = React.useState<Record<string, boolean>>({})
  const elementLayerVisibilityRef = useRef<Record<string, boolean>>({})
  const [federationDisciplineFilter, setFederationDisciplineFilter] = React.useState<string>('all')
  const [clickFeedback, setClickFeedback] = React.useState<{ x: number; y: number; opacity: number } | null>(null)
  const clickFeedbackTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const [hoverGlow, setHoverGlow] = React.useState<{ x: number; y: number; radius: number; opacity: number } | null>(null)
  const hoverGlowTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const [showFirstAction, setShowFirstAction] = React.useState(true)
  const mountRef = useRef<HTMLDivElement>(null)
  const sceneRef = useRef<THREE.Scene>()
  const rendererRef = useRef<THREE.WebGLRenderer>()
  const cameraRef = useRef<THREE.PerspectiveCamera>()
  const controlsRef = useRef<OrbitControls>()
  const directionalLightRef = useRef<THREE.DirectionalLight>()
  const animationFrameRef = useRef<number | null>(null)
  const idleTimerRef = useRef<number | null>(null)
  const resizeObserverRef = useRef<ResizeObserver | null>(null)
  const qualityLevelRef = useRef<ViewerQuality>('high')
  const viewerMetricsCollectorRef = useRef<ReturnType<typeof createViewerMetricsCollector> | null>(null)
  const sceneLoadTokenRef = useRef(0)
  const raycasterRef = useRef(new THREE.Raycaster())
  const pointerRef = useRef(new THREE.Vector2())
  const hoveredElementIdRef = useRef<string | null>(null)
  const sceneDirtyRef = useRef(true)
  const lastInteractionAtRef = useRef(0)
  const [drawAnchor, setDrawAnchor] = React.useState<[number, number, number] | null>(null)
  const [pointerPreview, setPointerPreview] = React.useState<{
    world: [number, number, number]
    screen: { x: number; y: number }
    snapLabel: string
  } | null>(null)
  const shellHud = useWorkspaceShellStore((state) => state.hud)
  const shellInteractionState = useWorkspaceShellStore((state) => state.interactionState)
  const activeRibbonAction = useWorkspaceShellStore((state) => state.activeRibbonAction)
  const setShellSelectionSummary = useWorkspaceShellStore((state) => state.setSelectionSummary)
  const setShellInteractionState = useWorkspaceShellStore((state) => state.setInteractionState)
  const showGrid = useAppStore((state) => state.showGrid)
  const snapToGrid = useAppStore((state) => state.snapToGrid)
  const snapToVertices = useAppStore((state) => state.snapToVertices)
  const activeScaleLabel = useAppStore((state) => state.activeScaleLabel)
  const selectElements = useAppStore((state) => state.selectElements)
  const clearSelection = useAppStore((state) => state.clearSelection)
  const activeModule = useAppStore((state) => state.activeModule)
  const viewportCamera = useViewportStore((state) => state.camera)
  const setViewportCamera = useViewportStore((state) => state.setCamera)

  const hudShouldBeVisible = React.useMemo(() => {
    const state = canvasHud?.interactionState || shellInteractionState || ''
    const visibleStates = ['tool_selected', 'drawing', 'editing', 'inspecting', 'transforming', 'measuring']
    return visibleStates.some(s => state.toLowerCase().includes(s.toLowerCase()))
  }, [canvasHud?.interactionState, shellInteractionState])

  const fallbackCanvasHud = React.useMemo(
    () => ({
      title: t('aurion.bimv_canvas_hud'),
      currentTool: shellHud.toolLabel || activeRibbonAction || t('aurion.select'),
      interactionState: shellInteractionState,
      instructions: [shellHud.hint || t('aurion.bimv_selecione_uma_ferramenta_para_continuar_no_canvas')],
      snapState: shellHud.snap || (snapToGrid || snapToVertices ? t('aurion.bimv_snap_contextual') : t('aurion.bimv_snap_livre')),
      gridState: `${showGrid ? t('aurion.bimv_grid_on') : t('aurion.bimv_grid_off')} | ${activeScaleLabel}`,
      lines: [shellHud.hint || t('aurion.bimv_selecione_uma_ferramenta_para_continuar_no_canvas')],
      badges: [
        t('aurion.bimv_tool_template', undefined, { tool: shellHud.toolLabel || activeRibbonAction || t('aurion.select') }),
        t('aurion.bimv_elements_template', undefined, { count: safeArray(sceneData?.elements).length }),
      ],
    }),
    [
      activeRibbonAction,
      activeScaleLabel,
      sceneData?.elements,
      shellHud.hint,
      shellHud.snap,
      shellHud.toolLabel,
      shellInteractionState,
      showGrid,
      snapToGrid,
      snapToVertices,
      i18nTick,
    ]
  )
  const effectiveCanvasHud = React.useMemo(
    () => ({
      title: canvasHud?.title || fallbackCanvasHud.title,
      lines: canvasHud?.lines || fallbackCanvasHud.lines,
      badges: canvasHud?.badges || fallbackCanvasHud.badges,
      currentTool: canvasHud?.currentTool || fallbackCanvasHud.currentTool,
      instructions: canvasHud?.instructions || fallbackCanvasHud.instructions,
      snapState: canvasHud?.snapState || fallbackCanvasHud.snapState,
      gridState: canvasHud?.gridState || fallbackCanvasHud.gridState,
      interactionState: canvasHud?.interactionState || fallbackCanvasHud.interactionState,
      visible: hudShouldBeVisible,
    }),
    [canvasHud, fallbackCanvasHud, hudShouldBeVisible]
  )

  useEffect(() => {
    setGeoState(buildInitialViewerGeoState(sceneData?.viewerGeo))
  }, [sceneData?.viewerGeo])

  useEffect(() => {
    hoveredElementIdRef.current = hoveredElementId ? String(hoveredElementId) : null
  }, [hoveredElementId])

  const availableElementLayers = React.useMemo(
    () => collectElementLayerDefinitions(sceneData),
    [sceneData, i18nTick]
  )
  const showElementLayersPanel = React.useMemo(() => {
    if (!availableElementLayers.length) {
      return false
    }
    if (selectedElementId || hoveredElementId) {
      return true
    }
    return availableElementLayers.some((layer) => !['vesta-grids', 'vesta-guides', 'vesta-rooms'].includes(layer.key))
  }, [availableElementLayers, hoveredElementId, selectedElementId])
  const federationOverlay = sceneData?.federationOverlay
  const shouldShowFederationOverlay =
    Boolean(federationOverlay?.clashSummary) ||
    (Array.isArray(federationOverlay?.complianceSummary) && federationOverlay.complianceSummary.length > 0) ||
    (Array.isArray(federationOverlay?.linkedModels) && federationOverlay.linkedModels.length > 0)
  const federationDisciplines = React.useMemo(() => {
    const disciplines = new Set<string>()
    safeArray(sceneData?.elements).forEach((element) => {
      const discipline = String(element?.discipline || element?.properties?.discipline || '').toLowerCase()
      if (discipline) {
        disciplines.add(discipline)
      }
    })
    return Array.from(disciplines).sort()
  }, [sceneData?.elements])
  const filteredCoordinationHighlights = React.useMemo(() => {
    if (!coordination?.highlighted_elements?.length || federationDisciplineFilter === 'all') {
      return coordination?.highlighted_elements ?? []
    }
    const allowedElementIds = new Set(
      safeArray(sceneData?.elements)
        .filter((element) => {
          const discipline = String(element?.discipline || element?.properties?.discipline || '').toLowerCase()
          return discipline === federationDisciplineFilter
        })
        .map((element) => String(element?.id || ''))
    )
    return (coordination?.highlighted_elements ?? []).filter((item) => allowedElementIds.has(String(item.element_id || '')))
  }, [coordination?.highlighted_elements, federationDisciplineFilter, sceneData?.elements])
  const previewToolIntent = React.useMemo(
    () => resolvePreviewToolIntent(effectiveCanvasHud.currentTool || effectiveCanvasHud.title || editingSurface?.mode),
    [effectiveCanvasHud.currentTool, effectiveCanvasHud.title, editingSurface?.mode]
  )
  const showLivePreview = React.useMemo(
    () => isPreviewToolActive(previewToolIntent, effectiveCanvasHud.interactionState),
    [effectiveCanvasHud.interactionState, previewToolIntent]
  )

  useEffect(() => {
    elementLayerVisibilityRef.current = elementLayerVisibility
  }, [elementLayerVisibility])

  useEffect(() => {
    const current = elementLayerVisibilityRef.current
    const next: Record<string, boolean> = {}
    availableElementLayers.forEach((layer) => {
      next[layer.key] = Object.prototype.hasOwnProperty.call(current, layer.key)
        ? Boolean(current[layer.key])
        : layer.initialVisible
    })
    const currentKeys = Object.keys(current)
    const nextKeys = Object.keys(next)
    const unchanged =
      currentKeys.length === nextKeys.length &&
      nextKeys.every((key) => Object.prototype.hasOwnProperty.call(current, key) && current[key] === next[key])
    if (!unchanged) {
      setElementLayerVisibility(next)
    }
  }, [availableElementLayers])

  useEffect(() => {
    if (showLivePreview) {
      return
    }
    setDrawAnchor(null)
    setPointerPreview(null)
  }, [showLivePreview, previewToolIntent])

  const clearDynamicSceneObjects = React.useCallback(() => {
    if (!sceneRef.current) return
    const scene = sceneRef.current
    const objectsToRemove = scene.children.filter(
      (obj) =>
        obj.type !== 'GridHelper' &&
        obj.type !== 'AxesHelper' &&
        obj.type !== 'AmbientLight' &&
        obj.type !== 'DirectionalLight'
    )
    objectsToRemove.forEach((obj) => {
      scene.remove(obj)
      disposeObject3D(obj)
    })
  }, [])

  const markSceneDirty = React.useCallback(() => {
    sceneDirtyRef.current = true
    lastInteractionAtRef.current =
      typeof performance !== 'undefined' ? performance.now() : Date.now()
  }, [])

  const persistOrbitCamera = React.useCallback(() => {
    const camera = cameraRef.current
    const controls = controlsRef.current
    if (!camera || !controls) {
      return
    }
    setViewportCamera({
      position: [
        Number(camera.position.x.toFixed(3)),
        Number(camera.position.y.toFixed(3)),
        Number(camera.position.z.toFixed(3)),
      ],
      target: [
        Number(controls.target.x.toFixed(3)),
        Number(controls.target.y.toFixed(3)),
        Number(controls.target.z.toFixed(3)),
      ],
    })
  }, [setViewportCamera])

  useEffect(() => {
    const camera = cameraRef.current
    const controls = controlsRef.current
    if (!camera || !controls) {
      return
    }
    camera.position.set(...viewportCamera.position)
    controls.target.set(...viewportCamera.target)
    camera.lookAt(controls.target)
    camera.updateProjectionMatrix()
    controls.update()
    markSceneDirty()
  }, [markSceneDirty, viewportCamera])

  const applyQualityProfile = React.useCallback((quality: ViewerQuality) => {
    const renderer = rendererRef.current
    const directionalLight = directionalLightRef.current
    if (!renderer || !directionalLight) {
      return
    }

    if (quality === 'low') {
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1))
      renderer.shadowMap.enabled = false
      directionalLight.castShadow = false
      return
    }

    if (quality === 'balanced') {
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.25))
      renderer.shadowMap.enabled = true
      directionalLight.castShadow = true
      directionalLight.shadow.mapSize.width = 1024
      directionalLight.shadow.mapSize.height = 1024
      return
    }

    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.75))
    renderer.shadowMap.enabled = true
    directionalLight.castShadow = true
    directionalLight.shadow.mapSize.width = 1536
    directionalLight.shadow.mapSize.height = 1536
  }, [])

  const resolveIntersectedElement = React.useCallback((clientX: number, clientY: number) => {
    const renderer = rendererRef.current
    const camera = cameraRef.current
    const scene = sceneRef.current
    if (!renderer || !camera || !scene) {
      return null
    }

    const rect = renderer.domElement.getBoundingClientRect()
    if (!rect.width || !rect.height) {
      return null
    }

    pointerRef.current.x = ((clientX - rect.left) / rect.width) * 2 - 1
    pointerRef.current.y = -((clientY - rect.top) / rect.height) * 2 + 1
    raycasterRef.current.setFromCamera(pointerRef.current, camera)

    const intersections = raycasterRef.current.intersectObjects(scene.children, true)
    for (const intersection of intersections) {
      const hitObject = intersection.object as THREE.Object3D & {
        userData?: {
          elementData?: any
          elements?: any[]
        }
      }
      const instanceId = intersection.instanceId
      if (typeof instanceId === 'number' && Array.isArray(hitObject.userData?.elements)) {
        return hitObject.userData.elements[instanceId] ?? null
      }

      let current: (THREE.Object3D & { userData?: { elementData?: any } }) | null = hitObject
      while (current) {
        if (current.userData?.elementData) {
          return current.userData.elementData
        }
        current = current.parent as typeof current
      }
    }

    return null
  }, [])

  const resolvePreviewFromClient = React.useCallback(
    (clientX: number, clientY: number) => {
      const renderer = rendererRef.current
      const camera = cameraRef.current
      if (!renderer || !camera) {
        return null
      }

      const rect = renderer.domElement.getBoundingClientRect()
      if (!rect.width || !rect.height) {
        return null
      }

      const world = previewWorldPointFromClient(clientX, clientY, rect)
      const snapped = snapPreviewPoint(world, safeArray(sceneData?.elements))
      return {
        world: snapped.snappedWorld,
        screen: projectPreviewWorldToScreen(snapped.snappedWorld, camera, rect),
        snapLabel: snapped.label,
      }
    },
    [sceneData?.elements]
  )

  useEffect(() => {
    if (!mountRef.current) return

    const qualityProfile = resolveViewerQuality(sceneData)
    qualityLevelRef.current = qualityProfile
    viewerMetricsCollectorRef.current = createViewerMetricsCollector({
      sampleEveryFrames: 20,
      maxFrameSamples: 120,
      logToConsole: VIEWER_METRICS_LOG_ENABLED,
    })
    setViewerMetricsSnapshot(null)

    // Scene setup
    const scene = new THREE.Scene()
    scene.background = new THREE.Color(0xf0f0f0)
    sceneRef.current = scene

    // Camera setup
    const camera = new THREE.PerspectiveCamera(
      75,
      mountRef.current.clientWidth / mountRef.current.clientHeight,
      0.1,
      1000
    )
    camera.position.set(...viewportCamera.position)
    camera.lookAt(new THREE.Vector3(...viewportCamera.target))
    cameraRef.current = camera

    // Renderer setup
    const renderer = new THREE.WebGLRenderer({
      antialias: qualityProfile !== 'low',
      powerPreference: 'high-performance',
      preserveDrawingBuffer: false,
    })
    renderer.outputColorSpace = THREE.SRGBColorSpace
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5))
    renderer.setSize(mountRef.current.clientWidth, mountRef.current.clientHeight)
    renderer.shadowMap.enabled = true
    renderer.shadowMap.type = THREE.PCFSoftShadowMap
    mountRef.current.appendChild(renderer.domElement)
    rendererRef.current = renderer

    // Controls setup
    const controls = new OrbitControls(camera, renderer.domElement)
    controls.enableDamping = true
    controls.target.set(...viewportCamera.target)
    controls.dampingFactor = 0.05
    controls.screenSpacePanning = false
    controls.minDistance = 1
    controls.maxDistance = 500
    controls.maxPolarAngle = Math.PI / 2
    controlsRef.current = controls

    // Lighting setup
    const ambientLight = new THREE.AmbientLight(0x404040, 0.4)
    scene.add(ambientLight)

    const directionalLight = new THREE.DirectionalLight(0xffffff, 0.8)
    directionalLight.position.set(10, 10, 5)
    directionalLight.castShadow = true
    directionalLight.shadow.mapSize.width = 1536
    directionalLight.shadow.mapSize.height = 1536
    scene.add(directionalLight)
    directionalLightRef.current = directionalLight

    // Grid helper
    const gridHelper = new THREE.GridHelper(20, 20)
    scene.add(gridHelper)

    // Axes helper
    const axesHelper = new THREE.AxesHelper(5)
    scene.add(axesHelper)

    applyQualityProfile(qualityProfile)

    const handlePointerMove = (event: PointerEvent) => {
      const element = resolveIntersectedElement(event.clientX, event.clientY)
      const nextHoveredId = element?.id ? String(element.id) : null
      renderer.domElement.style.cursor = nextHoveredId ? 'pointer' : showLivePreview ? 'crosshair' : 'default'
      if (showLivePreview) {
        setPointerPreview(resolvePreviewFromClient(event.clientX, event.clientY))
      }
      if (hoveredElementIdRef.current === nextHoveredId) {
        if (showLivePreview) {
          markSceneDirty()
        }
        return
      }
      if (nextHoveredId) {
        showHoverGlow(event.clientX, event.clientY)
      } else {
        hideHoverGlow()
      }
      hoveredElementIdRef.current = nextHoveredId
      onElementHover?.(element)
      markSceneDirty()
    }

    const handlePointerLeave = () => {
      if (showLivePreview) {
        setPointerPreview(null)
      }
      hideHoverGlow()
      hoveredElementIdRef.current = null
      onElementHover?.(null)
      renderer.domElement.style.cursor = 'default'
      markSceneDirty()
    }

    const showClickFeedback = (clientX: number, clientY: number) => {
      const rect = renderer?.domElement.getBoundingClientRect()
      if (!rect) return
      setClickFeedback({ x: clientX - rect.left, y: clientY - rect.top, opacity: 1 })
      if (clickFeedbackTimeoutRef.current) clearTimeout(clickFeedbackTimeoutRef.current)
      
      let frame = 0
      const animateFrame = () => {
        frame++
        const opacity = Math.max(0, 1 - frame / 25)
        setClickFeedback((current) => (current ? { ...current, opacity } : null))
        if (frame < 25) {
          clickFeedbackTimeoutRef.current = setTimeout(animateFrame, 16)
        } else {
          setClickFeedback(null)
        }
      }
      clickFeedbackTimeoutRef.current = setTimeout(animateFrame, 16)
    }

    const showHoverGlow = (clientX: number, clientY: number) => {
      const rect = renderer?.domElement.getBoundingClientRect()
      if (!rect) return
      setHoverGlow({ x: clientX - rect.left, y: clientY - rect.top, radius: 24, opacity: 1 })
      if (hoverGlowTimeoutRef.current) clearTimeout(hoverGlowTimeoutRef.current)
    }

    const hideHoverGlow = () => {
      if (hoverGlowTimeoutRef.current) clearTimeout(hoverGlowTimeoutRef.current)
      let frame = 0
      const fadeOut = () => {
        frame++
        const opacity = Math.max(0, 1 - frame / 15)
        setHoverGlow((current) => (current ? { ...current, opacity } : null))
        if (frame < 15) {
          hoverGlowTimeoutRef.current = setTimeout(fadeOut, 16)
        } else {
          setHoverGlow(null)
        }
      }
      hoverGlowTimeoutRef.current = setTimeout(fadeOut, 16)
    }

    const handleClick = (event: MouseEvent) => {
      setShowFirstAction(false)
      showClickFeedback(event.clientX, event.clientY)
      const resolvedElement = resolveIntersectedElement(event.clientX, event.clientY)
      if (showLivePreview) {
        const preview = resolvePreviewFromClient(event.clientX, event.clientY)
        if (preview && !resolvedElement) {
          setDrawAnchor((current) => (current ? null : preview.world))
          setPointerPreview(preview)
        }
      }
      if (resolvedElement?.id) {
        selectElements([String(resolvedElement.id)])
        setShellSelectionSummary({
          title: String(resolvedElement.name || resolvedElement.id),
          subtitle: String(resolvedElement.type || resolvedElement.discipline || t('aurion.bimv_elemento_selecionado')),
          badges: [String(resolvedElement.type || 'element'), String(resolvedElement.discipline || 'workspace')],
          fields: [
            {
              label: 'Tipo',
              value: String(resolvedElement.type || 'element'),
            },
            {
              label: 'Disciplina',
              value: String(resolvedElement.discipline || resolvedElement.properties?.discipline || 'workspace'),
              tone: 'info',
            },
            {
              label: 'Elemento',
              value: String(resolvedElement.id),
              tone: 'ready',
            },
          ],
        })
        if (shellInteractionState === 'idle') {
          setShellInteractionState('inspecting')
        }
      } else {
        clearSelection()
        setShellSelectionSummary(null)
        if (shellInteractionState === 'inspecting') {
          setShellInteractionState('idle')
        }
      }
      onElementSelect?.(resolvedElement)
      markSceneDirty()
    }

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape' || event.key === 'Enter') {
        setDrawAnchor(null)
      }
    }

    const handleVisibilityChange = () => {
      if (document.visibilityState === 'visible') {
        markSceneDirty()
      }
    }

    renderer.domElement.addEventListener('pointermove', handlePointerMove)
    renderer.domElement.addEventListener('pointerleave', handlePointerLeave)
    renderer.domElement.addEventListener('click', handleClick)
    document.addEventListener('visibilitychange', handleVisibilityChange)
    window.addEventListener('keydown', handleKeyDown)
    controls.addEventListener('start', markSceneDirty)
    controls.addEventListener('change', markSceneDirty)
    const handleControlsEnd = () => {
      markSceneDirty()
      persistOrbitCamera()
    }
    controls.addEventListener('end', handleControlsEnd)

    const scheduleNextFrame = (timestamp: number) => {
      if (idleTimerRef.current !== null) {
        window.clearTimeout(idleTimerRef.current)
        idleTimerRef.current = null
      }

      const quality = qualityLevelRef.current
      const activeWindow = ACTIVE_RENDER_WINDOW_MS[quality]
      const idleDelay = IDLE_RENDER_DELAY_MS[quality]
      const recentlyInteractive = timestamp - lastInteractionAtRef.current < activeWindow
      if (sceneDirtyRef.current || recentlyInteractive) {
        animationFrameRef.current = requestAnimationFrame(animate)
        return
      }

      idleTimerRef.current = window.setTimeout(() => {
        animationFrameRef.current = requestAnimationFrame(animate)
      }, idleDelay)
    }

    // Animation loop
    const animate = (timestamp: number) => {
      if (document.visibilityState === 'hidden') {
        scheduleNextFrame(timestamp)
        return
      }

      const controlsChanged = controls.update()
      if (sceneDirtyRef.current || controlsChanged) {
        renderer.render(scene, camera)
        sceneDirtyRef.current = false
        const snapshot = viewerMetricsCollectorRef.current?.capture({
          renderer,
          scene,
          qualityLevel: qualityLevelRef.current,
        })
        if (snapshot && VIEWER_METRICS_OVERLAY_ENABLED) {
          setViewerMetricsSnapshot(snapshot)
        }
      }
      scheduleNextFrame(timestamp)
    }
    markSceneDirty()
    scheduleNextFrame(
      typeof performance !== 'undefined' ? performance.now() : Date.now()
    )

    // Handle resize
    const handleResize = () => {
      if (!mountRef.current) return
      camera.aspect = mountRef.current.clientWidth / mountRef.current.clientHeight
      camera.updateProjectionMatrix()
      renderer.setSize(mountRef.current.clientWidth, mountRef.current.clientHeight)
      markSceneDirty()
    }

    window.addEventListener('resize', handleResize, { passive: true })
    if (typeof ResizeObserver !== 'undefined') {
      resizeObserverRef.current = new ResizeObserver(() => handleResize())
      resizeObserverRef.current.observe(mountRef.current)
    }

    return () => {
      renderer.domElement.removeEventListener('pointermove', handlePointerMove)
      renderer.domElement.removeEventListener('pointerleave', handlePointerLeave)
      renderer.domElement.removeEventListener('click', handleClick)
      document.removeEventListener('visibilitychange', handleVisibilityChange)
      window.removeEventListener('keydown', handleKeyDown)
      controls.removeEventListener('start', markSceneDirty)
      controls.removeEventListener('change', markSceneDirty)
      controls.removeEventListener('end', handleControlsEnd)
      window.removeEventListener('resize', handleResize)
      if (resizeObserverRef.current) {
        resizeObserverRef.current.disconnect()
        resizeObserverRef.current = null
      }
      if (animationFrameRef.current !== null) {
        cancelAnimationFrame(animationFrameRef.current)
      }
      if (idleTimerRef.current !== null) {
        window.clearTimeout(idleTimerRef.current)
        idleTimerRef.current = null
      }
      controls.dispose()
      clearDynamicSceneObjects()
      scene.traverse((obj) => {
        if (obj.type === 'GridHelper' || obj.type === 'AxesHelper') {
          disposeObject3D(obj)
        }
      })
      if (mountRef.current && renderer.domElement) {
        mountRef.current.removeChild(renderer.domElement)
      }
      renderer.renderLists.dispose()
      renderer.forceContextLoss()
      renderer.dispose()
      viewerMetricsCollectorRef.current?.reset()
      viewerMetricsCollectorRef.current = null
    }
  }, [
    applyQualityProfile,
    clearSelection,
    clearDynamicSceneObjects,
    markSceneDirty,
    onElementHover,
    onElementSelect,
    persistOrbitCamera,
    resolveIntersectedElement,
    resolvePreviewFromClient,
    selectElements,
    setShellInteractionState,
    setShellSelectionSummary,
    shellInteractionState,
    showLivePreview,
  ])

  // Load scene data when it changes
  useEffect(() => {
    if (!sceneData || !sceneRef.current) return

    const loadToken = sceneLoadTokenRef.current + 1
    sceneLoadTokenRef.current = loadToken
    const nextQuality = resolveViewerQuality(sceneData)
    qualityLevelRef.current = nextQuality
    applyQualityProfile(nextQuality)
    clearDynamicSceneObjects()
    markSceneDirty()

    const scene = sceneRef.current
    const allElements = safeArray(sceneData.elements)
    const elements = filterElementsForViewer(allElements, geoState, elementLayerVisibility)
    const activeHoveredElementId = hoveredElementIdRef.current
    const coordinationHighlightMap = new Map<
      string,
      { severity: string; status: string; role: 'source' | 'target'; focused: boolean }
    >()
    ;(coordination?.highlighted_elements ?? []).forEach((highlight) => {
      const elementId = String(highlight?.element_id || '').trim()
      if (!elementId) {
        return
      }
      coordinationHighlightMap.set(elementId, {
        severity: String(highlight?.severity || 'medium'),
        status: String(highlight?.status || 'open'),
        role: highlight?.role === 'target' ? 'target' : 'source',
        focused: Boolean(highlight?.focused),
      })
    })

    const reviewHighlightMap = new Map<
      string,
      { status: string; reviewStatus?: string | null; focused: boolean }
    >()
    ;(review?.highlighted_elements ?? []).forEach((highlight) => {
      const elementId = String(highlight?.element_id || '').trim()
      if (!elementId) {
        return
      }
      reviewHighlightMap.set(elementId, {
        status: String(highlight?.status || 'open'),
        reviewStatus: highlight?.review_status ?? null,
        focused: elementId === String(review?.focused_element_id || ''),
      })
    })
    if (review?.focused_element_id && !reviewHighlightMap.has(String(review.focused_element_id))) {
      reviewHighlightMap.set(String(review.focused_element_id), {
        status: 'open',
        reviewStatus: review.review_status ?? null,
        focused: true,
      })
    }

    const analysisHighlightMap = new Map<
      string,
      { status: string; badge: string; message: string; severity: string; focused: boolean }
    >()
    ;(analysis?.highlighted_elements ?? []).forEach((highlight) => {
      const elementId = String(highlight?.element_id || '').trim()
      if (!elementId) {
        return
      }
      analysisHighlightMap.set(elementId, {
        status: String(highlight?.status || 'warning'),
        badge: String(highlight?.badge || 'warning'),
        message: String(highlight?.message || ''),
        severity: String(highlight?.severity || 'medium'),
        focused: elementId === String(selectedElementId || ''),
      })
    })

    buildViewerGeoObjects(sceneData?.viewerGeo, geoState).forEach((object) => {
      scene.add(object)
    })

    if (elements.length === 0 && !sceneData?.viewerGeo) {
      return
    }

    const buckets = new Map<string, any[]>()
    const assetElements: any[] = []
    elements.forEach((element) => {
      const assetUrl = resolveAssetUrl(element)
      if (assetUrl) {
        assetElements.push(element)
        return
      }
      const type = String(element?.type || 'generic')
      const bucket = buckets.get(type)
      if (bucket) {
        bucket.push(element)
      } else {
        buckets.set(type, [element])
      }
    })

    buckets.forEach((bucket, type) => {
      const geometry = new THREE.BoxGeometry(1, 1, 1)
      const material = new THREE.MeshStandardMaterial({
        color: colorForElementType(type),
        vertexColors: true,
      })
      const instanced = new THREE.InstancedMesh(geometry, material, bucket.length)
      instanced.name = `Proxy_${type}`
      instanced.castShadow = bucket.length < BALANCED_ELEMENT_THRESHOLD
      instanced.receiveShadow = bucket.length < LOW_QUALITY_ELEMENT_THRESHOLD
      const matrix = new THREE.Matrix4()
      const quaternion = new THREE.Quaternion()
      bucket.forEach((item, index) => {
        const coordinationHighlight = coordinationHighlightMap.get(String(item?.id || ''))
        const reviewHighlight = reviewHighlightMap.get(String(item?.id || ''))
        const analysisHighlight = analysisHighlightMap.get(String(item?.id || ''))
        const localIssueHighlight =
          !analysisHighlight && item?.properties && typeof item.properties === 'object'
            ? (item.properties.issue_highlight as
                | { status?: string; badge?: string; message?: string; severity?: string }
                | undefined)
            : undefined
        const isSelected = String(item?.id || '') === String(selectedElementId || '')
        const isDeleting = String(item?.id || '') === String(deletingElementId || '')
        const isHovered = String(item?.id || '') === String(activeHoveredElementId || '')
        const position = safeArray(item?.geometry?.position)
        const rotation = safeArray(item?.geometry?.rotation)
        const scale = safeArray(item?.geometry?.scale)
        const px = Number(position[0] ?? 0)
        const py = Number(position[1] ?? 0)
        const pz = Number(position[2] ?? 0)
        const rx = Number(rotation[0] ?? 0)
        const ry = Number(rotation[1] ?? 0)
        const rz = Number(rotation[2] ?? 0)
        const sx = Math.max(0.05, Number(scale[0] ?? 1))
        const sy = Math.max(0.05, Number(scale[1] ?? 1))
        const sz = Math.max(0.05, Number(scale[2] ?? 1))

        quaternion.setFromEuler(new THREE.Euler(rx, ry, rz))
        matrix.compose(
          new THREE.Vector3(px, py, pz),
          quaternion,
          new THREE.Vector3(sx, sy, sz)
        )
        instanced.setMatrixAt(index, matrix)
        instanced.setColorAt(
          index,
          new THREE.Color(
            coordinationHighlight
              ? colorForCoordinationHighlight(
                  coordinationHighlight.severity,
                  coordinationHighlight.status,
                  coordinationHighlight.role,
                  coordinationHighlight.focused
                )
              : isDeleting
              ? colorForDeleteState()
              : reviewHighlight
              ? colorForReviewHighlight(
                  reviewHighlight.status,
                  reviewHighlight.reviewStatus,
                  reviewHighlight.focused
                )
              : isSelected || isHovered
              ? colorForSelectionState(isSelected, isHovered)
              : analysisHighlight
              ? colorForAnalysisHighlight(analysisHighlight.status, analysisHighlight.severity, analysisHighlight.focused)
              : localIssueHighlight
              ? colorForAnalysisHighlight(
                  String(localIssueHighlight.status || 'warning'),
                  String(localIssueHighlight.severity || 'medium'),
                  false
                )
              : colorForSceneElement(item)
          )
        )
      })
      instanced.instanceMatrix.needsUpdate = true
      if (instanced.instanceColor) {
        instanced.instanceColor.needsUpdate = true
      }
      instanced.userData = {
        ...(instanced.userData || {}),
        elements: bucket,
      }
      scene.add(instanced)
    })

    elements.forEach((element) => {
      const analysisHighlight =
        analysisHighlightMap.get(String(element?.id || '')) ??
        (element?.properties && typeof element.properties === 'object'
          ? (element.properties.issue_highlight as
              | { status?: string; badge?: string; message?: string; severity?: string }
              | undefined)
          : undefined)
      if (!analysisHighlight) {
        return
      }
      scene.add(
        createIssueBadge(
          element,
          String(analysisHighlight.severity || 'medium'),
          String(analysisHighlight.badge || 'warning')
        )
      )
    })

    if (assetElements.length === 0) {
      return
    }

    assetElements.forEach((element) => {
      const assetUrl = resolveAssetUrl(element)
      if (!assetUrl) {
        return
      }
      const coordinationHighlight = coordinationHighlightMap.get(String(element?.id || ''))
      const reviewHighlight = reviewHighlightMap.get(String(element?.id || ''))
      const analysisHighlight = analysisHighlightMap.get(String(element?.id || ''))
      const localIssueHighlight =
        !analysisHighlight && element?.properties && typeof element.properties === 'object'
          ? (element.properties.issue_highlight as
              | { status?: string; badge?: string; message?: string; severity?: string }
              | undefined)
          : undefined
      const isSelected = String(element?.id || '') === String(selectedElementId || '')
      const isDeleting = String(element?.id || '') === String(deletingElementId || '')
      const isHovered = String(element?.id || '') === String(activeHoveredElementId || '')
      const highlightColor = coordinationHighlight
              ? colorForCoordinationHighlight(
                  coordinationHighlight.severity,
                  coordinationHighlight.status,
                  coordinationHighlight.role,
                  coordinationHighlight.focused
                )
        : isDeleting
        ? colorForDeleteState()
        : reviewHighlight
        ? colorForReviewHighlight(reviewHighlight.status, reviewHighlight.reviewStatus, reviewHighlight.focused)
        : isSelected || isHovered
        ? colorForSelectionState(isSelected, isHovered)
        : analysisHighlight
        ? colorForAnalysisHighlight(analysisHighlight.status, analysisHighlight.severity, analysisHighlight.focused)
        : localIssueHighlight
        ? colorForAnalysisHighlight(
            String(localIssueHighlight.status || 'warning'),
            String(localIssueHighlight.severity || 'medium'),
            false
          )
        : undefined

      const fallback = createAssetFallback(element, highlightColor)
      fallback.userData = {
        ...(fallback.userData || {}),
        elementData: element,
      }
      scene.add(fallback)

      loadAssetTemplate(assetUrl)
        .then((templateScene) => {
          if (sceneLoadTokenRef.current !== loadToken) {
            return
          }

          const assetRoot = cloneAssetTemplate(templateScene)
          assetRoot.name = `Asset_${String(element?.id || element?.type || 'glb')}`
          assetRoot.userData = {
            ...(assetRoot.userData || {}),
            elementData: element,
          }
          assetRoot.traverse((child: THREE.Object3D) => {
            const meshLike = child as THREE.Mesh
            if (meshLike.isMesh) {
              meshLike.castShadow = true
              meshLike.receiveShadow = true
            }
            ;(child as THREE.Object3D & { userData?: Record<string, unknown> }).userData = {
              ...((child as THREE.Object3D & { userData?: Record<string, unknown> }).userData || {}),
              elementData: element,
            }
          })
          applyElementTransform(assetRoot, element)
          if (highlightColor !== undefined) {
            applyReviewTint(assetRoot, highlightColor)
          }
          scene.remove(fallback)
          disposeObject3D(fallback)
          scene.add(assetRoot)
          markSceneDirty()
        })
        .catch(() => {
          scene.remove(fallback)
          disposeObject3D(fallback)
          markSceneDirty()
        })
    })
  }, [
    analysis,
    applyQualityProfile,
    clearDynamicSceneObjects,
    coordination,
    geoState,
    elementLayerVisibility,
    markSceneDirty,
    review,
    sceneData,
    deletingElementId,
    selectedElementId,
  ])

  const drawAnchorScreen = React.useMemo(() => {
    const renderer = rendererRef.current
    const camera = cameraRef.current
    if (!drawAnchor || !renderer || !camera) {
      return null
    }
    const rect = renderer.domElement.getBoundingClientRect()
    if (!rect.width || !rect.height) {
      return null
    }
    return projectPreviewWorldToScreen(drawAnchor, camera, rect)
  }, [drawAnchor, pointerPreview])

  const ghostLineStyle = React.useMemo(() => {
    if (!drawAnchorScreen || !pointerPreview) {
      return null
    }
    const dx = pointerPreview.screen.x - drawAnchorScreen.x
    const dy = pointerPreview.screen.y - drawAnchorScreen.y
    const length = Math.hypot(dx, dy)
    const angle = (Math.atan2(dy, dx) * 180) / Math.PI
    return {
      left: `${drawAnchorScreen.x}px`,
      top: `${drawAnchorScreen.y}px`,
      width: `${length}px`,
      transform: `translateY(-50%) rotate(${angle}deg)`,
    }
  }, [drawAnchorScreen, pointerPreview])

  const resolvedHudInstructions = React.useMemo(() => {
    const base = effectiveCanvasHud.instructions?.filter(Boolean) ?? effectiveCanvasHud.lines?.filter(Boolean) ?? []
    if (!showLivePreview) {
      return base
    }
    if (previewToolIntent === 'wall') {
      return drawAnchor
        ? [t('aurion.bimv_arraste_para_definir_o_comprimento'), t('aurion.bimv_clique_de_novo_ou_enter_para_confirmar'), t('aurion.bimv_esc_cancela')]
        : [t('aurion.bimv_clique_para_iniciar_a_parede'), t('aurion.bimv_mova_o_cursor_para_prever'), t('aurion.bimv_snap_visivel')]
    }
    if (previewToolIntent === 'door') {
      return [t('aurion.bimv_passe_sobre_uma_parede'), t('aurion.bimv_clique_para_inserir_a_porta'), t('aurion.bimv_esc_cancela')]
    }
    if (previewToolIntent === 'window') {
      return [t('aurion.bimv_passe_sobre_uma_parede'), t('aurion.bimv_clique_para_inserir_a_janela'), t('aurion.bimv_esc_cancela')]
    }
    if (previewToolIntent === 'measure') {
      return drawAnchor
        ? [t('aurion.bimv_arraste_para_medir'), t('aurion.bimv_clique_de_novo_ou_enter_para_confirmar'), t('aurion.bimv_esc_cancela')]
        : [t('aurion.bimv_clique_para_medir'), t('aurion.bimv_mova_o_cursor_para_prever'), t('aurion.bimv_snap_visivel')]
    }
    if (previewToolIntent === 'linear') {
      return drawAnchor
        ? [t('aurion.bimv_arraste_para_definir_o_caminho'), t('aurion.bimv_clique_de_novo_ou_enter_para_confirmar'), t('aurion.bimv_esc_cancela')]
        : [t('aurion.bimv_mova_o_cursor_para_prever'), t('aurion.bimv_clique_para_ancorar'), t('aurion.bimv_snap_visivel')]
    }
    if (previewToolIntent === 'placement') {
      return [t('aurion.bimv_mova_o_cursor_para_prever'), t('aurion.bimv_clique_para_posicionar'), t('aurion.bimv_esc_cancela')]
    }
    if (previewToolIntent === 'area') {
      return [t('aurion.bimv_mova_o_cursor_para_prever'), t('aurion.bimv_clique_para_ancorar'), t('aurion.bimv_esc_cancela')]
    }
    return base
  }, [drawAnchor, effectiveCanvasHud.instructions, effectiveCanvasHud.lines, previewToolIntent, showLivePreview, i18nTick])

  const resolvedHudSnapState = pointerPreview?.snapLabel || effectiveCanvasHud.snapState || null
  const resolvedHudBadges = React.useMemo(() => {
    const badges = [...(effectiveCanvasHud.badges ?? [])]
    if (drawAnchor && pointerPreview && (previewToolIntent === 'wall' || previewToolIntent === 'measure' || previewToolIntent === 'linear')) {
      badges.unshift(previewDistanceLabel(drawAnchor, pointerPreview.world))
    }
    return badges
  }, [drawAnchor, effectiveCanvasHud.badges, pointerPreview, previewToolIntent])

  return (
    <div
      ref={mountRef}
      data-testid="bim-viewer"
      className={cn('w-full h-full relative', className)}
      {...props}
    >
      {collaboration || review || coordination ? (
        <div className="pointer-events-none absolute left-3 top-3 z-10 max-w-[340px] space-y-2">
          {collaboration ? (
            <div className="rounded-xl border border-slate-200/80 bg-white/95 px-3 py-2 shadow-sm backdrop-blur">
              <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                {t('aurion.bimv_colaboracao')}
              </div>
              <div className="mt-1 text-sm text-slate-700">
                {collaboration.active_user_count > 0
                  ? t('aurion.bimv_usuarios_ativos_template', undefined, { users: collaboration.active_users.slice(0, 4).map((user) => user.user_name || user.user_id).join(', ') })
                  : t('aurion.bimv_nenhum_usuario_ativo_no_projeto')}
              </div>
              <div className="mt-1 text-xs text-slate-500">
                {t('aurion.bimv_locks_ativos_template', undefined, { count: collaboration.lock_count })}
              </div>
              <div className="mt-1 text-xs text-slate-500">
                {t('aurion.bimv_ultimo_editor')}{' '}
                {collaboration.last_editor
                  ? t('aurion.bimv_em_template', undefined, { user: collaboration.last_editor.user_name || collaboration.last_editor.user_id, module: collaboration.last_editor.active_module })
                  : 'n/a'}
              </div>
              {collaboration.editing_element_id ? (
                <div className="mt-1 text-xs text-amber-700">
                  {t('aurion.bimv_editando_template', undefined, { id: collaboration.editing_element_id })}
                </div>
              ) : null}
            </div>
          ) : null}

          {coordination ? (
            <div className="rounded-xl border border-slate-200/80 bg-white/95 px-3 py-2 shadow-sm backdrop-blur">
              <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                {t('aurion.bimv_coordination')}
              </div>
              <div className="mt-1 text-sm text-slate-700">
                {t('aurion.bimv_clashes_abertos_template', undefined, { count: coordination.clash_count, open: coordination.open_clash_count })}
              </div>
              <div className="mt-1 text-xs text-slate-500">
                {t('aurion.bimv_revisao_template', undefined, { id: coordination.active_revision_id || 'n/a' })}
              </div>
              {coordination.focused_clash_id ? (
                <div className="mt-1 text-xs text-slate-500">
                  {t('aurion.bimv_clash_template', undefined, { id: coordination.focused_clash_id })}
                </div>
              ) : null}
              {coordination.focused_severity ? (
                <div className="mt-1 text-xs text-rose-700">
                  {t('aurion.bimv_severidade_status_template', undefined, { severity: coordination.focused_severity, status: coordination.focused_status || 'open' })}
                </div>
              ) : null}
            </div>
          ) : null}

          {review ? (
            <div className="rounded-xl border border-slate-200/80 bg-white/95 px-3 py-2 shadow-sm backdrop-blur">
              <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                {t('aurion.tree_review')}
              </div>
              <div className="mt-1 text-sm text-slate-700">
                {review.review_status ? t('aurion.bimv_status_template', undefined, { status: review.review_status }) : t('aurion.bimv_sem_review_selecionado')}
              </div>
              <div className="mt-1 text-xs text-slate-500">
                {t('aurion.bimv_comentarios_abertos_template', undefined, { count: review.comment_count, open: review.open_comment_count })}
              </div>
              <div className="mt-1 text-xs text-slate-500">
                {t('aurion.bimv_revisao_template', undefined, { id: review.active_revision_id || 'n/a' })}
              </div>
              {review.focused_element_id ? (
                <div className="mt-1 text-xs text-sky-700">
                  {t('aurion.bimv_highlight_template', undefined, { id: review.focused_element_id })}
                </div>
              ) : null}
            </div>
          ) : null}

          {analysis ? (
            <div className="rounded-xl border border-slate-200/80 bg-white/95 px-3 py-2 shadow-sm backdrop-blur">
              <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                {t('aurion.bimv_analysis')}
              </div>
              <div className="mt-1 text-sm text-slate-700">
                {t('aurion.bimv_warnings_highlights_template', undefined, { warnings: analysis.warnings.length, highlights: analysis.highlighted_elements.length })}
              </div>
              <div className="mt-1 text-xs text-slate-500">
                {t('aurion.bimv_high_medium_groups_template', undefined, { high: Number(analysis.severity_counts?.high ?? 0), medium: Number(analysis.severity_counts?.medium ?? 0), groups: analysis.issue_groups?.length ?? 0 })}
              </div>
              <div className="mt-1 text-xs text-slate-500">
                {t('aurion.bimv_disciplina_template', undefined, { discipline: analysis.discipline || 'n/a' })}
              </div>
              {selectedElementId ? (
                <div className="mt-1 text-xs text-teal-700">{t('aurion.bimv_selecionado_template', undefined, { id: selectedElementId } )}</div>
              ) : null}
            </div>
          ) : null}

          {collaboration?.warning_message ? (
            <div className="rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-sm text-amber-900 shadow-sm">
              {collaboration.warning_message}
            </div>
          ) : null}
        </div>
      ) : null}
      {deletingElementId ? (
        <div className="pointer-events-none absolute left-1/2 top-4 z-[13] -translate-x-1/2">
          <div className="rounded-full border border-rose-200 bg-rose-50/95 px-3 py-2 text-xs font-semibold uppercase tracking-[0.18em] text-rose-700 shadow-sm">
            {t('aurion.bimv_removendo_template', undefined, { id: deletingElementId })}
          </div>
        </div>
      ) : null}
      {showLivePreview && pointerPreview ? (
        <div className="pointer-events-none absolute inset-0 z-[12]">
          {(previewToolIntent === 'door' || previewToolIntent === 'window') ? (
            <div
              className={`absolute h-6 w-12 -translate-x-1/2 -translate-y-1/2 rounded-lg border ${
                previewToolIntent === 'door'
                  ? 'border-amber-400 bg-amber-200/25'
                  : 'border-sky-400 bg-sky-200/25'
              } shadow-sm`}
              style={{
                left: `${pointerPreview.screen.x}px`,
                top: `${pointerPreview.screen.y}px`,
              }}
            />
          ) : null}
          {(previewToolIntent === 'placement' || previewToolIntent === 'area') ? (
            <div
              className={`absolute -translate-x-1/2 -translate-y-1/2 rounded-2xl border border-dashed shadow-sm ${
                previewToolIntent === 'area'
                  ? 'h-14 w-20 border-sky-400 bg-sky-200/15'
                  : 'h-12 w-12 border-emerald-400 bg-emerald-200/15'
              }`}
              style={{
                left: `${pointerPreview.screen.x}px`,
                top: `${pointerPreview.screen.y}px`,
              }}
            />
          ) : null}
          {previewToolIntent === 'linear' && !ghostLineStyle ? (
            <div
              className="absolute h-[3px] w-14 -translate-x-1/2 -translate-y-1/2 rounded-full bg-cyan-500/75"
              style={{
                left: `${pointerPreview.screen.x}px`,
                top: `${pointerPreview.screen.y}px`,
              }}
            />
          ) : null}
          {ghostLineStyle ? (
            <>
              <div
                className={`absolute h-[3px] origin-left rounded-full ${
                  previewToolIntent === 'measure'
                    ? 'bg-sky-500/80'
                    : previewToolIntent === 'linear'
                      ? 'bg-cyan-500/80'
                      : 'bg-emerald-500/80'
                }`}
                style={ghostLineStyle}
              />
              {drawAnchorScreen ? (
                <div
                  className="absolute h-3 w-3 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-white bg-slate-900"
                  style={{
                    left: `${drawAnchorScreen.x}px`,
                    top: `${drawAnchorScreen.y}px`,
                  }}
                />
              ) : null}
            </>
          ) : null}
          <div
            className={`absolute h-4 w-4 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 ${
              previewToolIntent === 'measure'
                ? 'border-sky-500 bg-sky-200/30'
                : previewToolIntent === 'linear'
                  ? 'border-cyan-500 bg-cyan-200/30'
                  : previewToolIntent === 'placement' || previewToolIntent === 'area'
                    ? 'border-emerald-500 bg-emerald-200/30'
                : previewToolIntent === 'move'
                  ? 'border-violet-500 bg-violet-200/30'
                  : 'border-emerald-500 bg-emerald-200/30'
            }`}
            style={{
              left: `${pointerPreview.screen.x}px`,
              top: `${pointerPreview.screen.y}px`,
            }}
          />
          <div
            className="absolute -translate-x-1/2 rounded-full border border-slate-200 bg-white/95 px-2 py-1 text-[11px] font-medium text-slate-700 shadow-sm"
            style={{
              left: `${pointerPreview.screen.x}px`,
              top: `${Math.max(18, pointerPreview.screen.y - 28)}px`,
            }}
          >
            {pointerPreview.snapLabel}
          </div>
        </div>
      ) : null}
      {editingSurface?.enabled && selectedElementId ? (
        <div className="absolute bottom-3 left-3 z-10 w-[280px] rounded-xl border border-slate-200/90 bg-white/95 p-3 shadow-sm backdrop-blur">
          <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">{t('aurion.bimv_viewer_editor')}</div>
          <div className="mt-1 text-sm font-semibold text-slate-900">
            {editingSurface.selectedLabel || String(selectedElementId)}
          </div>
          <div className="mt-1 text-xs text-slate-500">
            {t('aurion.bimv_gizmo_seguro_template', undefined, { mode: editingSurface.mode, snap: editingSurface.snapLabel || t('aurion.bimv_snap_0_5m') })}
          </div>
          <div className="mt-2 flex flex-wrap gap-2 text-[11px]">
            <span className="rounded-full border border-sky-200 bg-sky-50 px-2 py-1 text-sky-700">
              {editingSurface.snapLabel || t('aurion.bimv_snap_0_5m')}
            </span>
            {editingSurface.constraintLabel ? (
              <span className="rounded-full border border-violet-200 bg-violet-50 px-2 py-1 text-violet-700">
                {editingSurface.constraintLabel}
              </span>
            ) : (
              <span className="rounded-full border border-slate-200 bg-slate-50 px-2 py-1 text-slate-600">
                {t('aurion.bimv_sem_constraints_destacadas')}
              </span>
            )}
          </div>
          <div className="mt-3 flex flex-wrap gap-2">
            {(['move', 'rotate', 'scale'] as const).map((mode) => (
              <button
                key={mode}
                type="button"
                className={`rounded-full border px-2 py-1 text-xs font-medium transition-colors ${
                  editingSurface.mode === mode
                    ? 'border-slate-900 bg-slate-900 text-white'
                    : 'border-slate-200 bg-white text-slate-600'
                }`}
                onClick={() => onEditingModeChange?.(mode)}
              >
                {mode}
              </button>
            ))}
          </div>
          <div className="mt-3 grid grid-cols-3 gap-2">
            <button type="button" className="rounded-lg border border-slate-200 bg-white px-2 py-2 text-xs font-medium text-slate-700" onClick={() => onRequestTransform?.({ mode: 'move', axis: 'x', value: -0.5 })}>
              X-
            </button>
            <button type="button" className="rounded-lg border border-slate-200 bg-white px-2 py-2 text-xs font-medium text-slate-700" onClick={() => onRequestTransform?.({ mode: 'move', axis: 'y', value: 0.5 })}>
              Y+
            </button>
            <button type="button" className="rounded-lg border border-slate-200 bg-white px-2 py-2 text-xs font-medium text-slate-700" onClick={() => onRequestTransform?.({ mode: 'move', axis: 'z', value: 0.25 })}>
              Z+
            </button>
            <button type="button" className="rounded-lg border border-slate-200 bg-white px-2 py-2 text-xs font-medium text-slate-700" onClick={() => onRequestTransform?.({ mode: 'move', axis: 'y', value: -0.5 })}>
              Y-
            </button>
            <button type="button" className="rounded-lg border border-slate-900 bg-slate-900 px-2 py-2 text-xs font-medium text-white" onClick={() => onRequestTransform?.({ mode: editingSurface.mode, axis: editingSurface.mode === 'move' ? 'x' : undefined, value: editingSurface.mode === 'move' ? 0.5 : editingSurface.mode === 'rotate' ? 15 : 1.1 })}>
              {editingSurface.mode === 'move'
                ? t('aurion.bimv_mover_0_5m')
                : editingSurface.mode === 'rotate'
                  ? t('aurion.bimv_rot_15')
                  : t('aurion.bimv_scale_10')}
            </button>
            <button type="button" className="rounded-lg border border-slate-200 bg-white px-2 py-2 text-xs font-medium text-slate-700" onClick={() => onRequestTransform?.({ mode: 'move', axis: 'x', value: 0.5 })}>
              X+
            </button>
            <button type="button" className="rounded-lg border border-slate-200 bg-white px-2 py-2 text-xs font-medium text-slate-700" onClick={() => onRequestTransform?.({ mode: 'rotate', value: -15 })}>
              Rot-
            </button>
            <button type="button" className="rounded-lg border border-slate-200 bg-white px-2 py-2 text-xs font-medium text-slate-700" onClick={() => onRequestTransform?.({ mode: 'scale', value: 0.9 })}>
              Scale-
            </button>
            <button type="button" className="rounded-lg border border-slate-200 bg-white px-2 py-2 text-xs font-medium text-slate-700" onClick={() => onRequestTransform?.({ mode: 'rotate', value: 15 })}>
              Rot+
            </button>
          </div>
          <div className="mt-3 flex flex-wrap gap-2">
            <button type="button" className="rounded-full border border-sky-200 bg-sky-50 px-3 py-1 text-xs font-medium text-sky-700" onClick={() => onRequestTransform?.({ mode: 'align_x' })}>
              {t('aurion.bimv_align_x')}
            </button>
            <button type="button" className="rounded-full border border-sky-200 bg-sky-50 px-3 py-1 text-xs font-medium text-sky-700" onClick={() => onRequestTransform?.({ mode: 'align_y' })}>
              {t('aurion.bimv_align_y')}
            </button>
            <button type="button" className="rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-700" onClick={() => onRequestTransform?.({ mode: 'match_size' })}>
              {t('aurion.bimv_match_size')}
            </button>
          </div>
          <div className="mt-3 rounded-lg border border-slate-200 bg-slate-50 px-2 py-2 text-[11px] text-slate-600">
            {t('aurion.bimv_edicao_3d_em_safe_mode_selecao_destacada_snap_previsivel_e_inter')}
          </div>
        </div>
      ) : null}
      <CanvasHUD
        title={effectiveCanvasHud.visible ? effectiveCanvasHud.title : undefined}
        currentTool={effectiveCanvasHud.visible ? (effectiveCanvasHud.currentTool || editingSurface?.selectedLabel || effectiveCanvasHud.title) : undefined}
        interactionState={effectiveCanvasHud.visible ? effectiveCanvasHud.interactionState : undefined}
        instructions={effectiveCanvasHud.visible ? resolvedHudInstructions : []}
        snapState={effectiveCanvasHud.visible ? resolvedHudSnapState : null}
        gridState={effectiveCanvasHud.visible ? effectiveCanvasHud.gridState : null}
        badges={effectiveCanvasHud.visible ? resolvedHudBadges : []}
      />
      {clickFeedback ? (
        <svg
          className="pointer-events-none absolute inset-0 z-[20]"
          width="100%"
          height="100%"
          style={{ overflow: 'visible' }}
        >
          <circle
            cx={clickFeedback.x}
            cy={clickFeedback.y}
            r={8}
            fill="none"
            stroke="#06b6d4"
            strokeWidth={2}
            opacity={clickFeedback.opacity}
          />
          <circle
            cx={clickFeedback.x}
            cy={clickFeedback.y}
            r={4}
            fill="#06b6d4"
            opacity={clickFeedback.opacity * 0.6}
          />
        </svg>
      ) : null}
      {hoverGlow ? (
        <svg
          className="pointer-events-none absolute inset-0 z-[19]"
          width="100%"
          height="100%"
          style={{ overflow: 'visible' }}
        >
          <circle
            cx={hoverGlow.x}
            cy={hoverGlow.y}
            r={hoverGlow.radius}
            fill="none"
            stroke="#06b6d4"
            strokeWidth={2}
            opacity={hoverGlow.opacity * 0.4}
          />
          <circle
            cx={hoverGlow.x}
            cy={hoverGlow.y}
            r={hoverGlow.radius * 0.6}
            fill="none"
            stroke="#06b6d4"
            strokeWidth={1.5}
            opacity={hoverGlow.opacity * 0.25}
            strokeDasharray="4,4"
          />
          <circle
            cx={hoverGlow.x}
            cy={hoverGlow.y}
            r={6}
            fill="#06b6d4"
            opacity={hoverGlow.opacity * 0.5}
          />
        </svg>
      ) : null}
      {showFirstActionOverlay && showFirstAction && !sceneData?.elements?.length && activeModule ? (
        <div className="absolute inset-0 z-[15] flex items-center justify-center bg-black/0 pointer-events-auto">
          <div className="rounded-lg border border-slate-200 bg-white shadow-lg p-6 max-w-xs text-center">
            <h3 className="text-lg font-semibold text-slate-900 mb-2">
              {FIRST_ACTION_COPY[activeModule.toLowerCase()] ? t(FIRST_ACTION_COPY[activeModule.toLowerCase()].title as MessageKey) : t('aurion.bimv_comece_agora')}
            </h3>
            <p className="text-sm text-slate-600 mb-4">
              {FIRST_ACTION_COPY[activeModule.toLowerCase()] ? t(FIRST_ACTION_COPY[activeModule.toLowerCase()].instruction as MessageKey) : t('aurion.bimv_clique_no_canvas_para_comecar')}
            </p>
            <div className="text-xs text-slate-500 italic">
              {t('aurion.bimv_primavera_acao')}
            </div>
          </div>
        </div>
      ) : null}
      {shouldShowFederationOverlay ? (
        <div className="absolute right-3 top-3 z-10 w-[280px] rounded-xl border border-slate-200/90 bg-white/95 p-3 shadow-sm backdrop-blur">
          <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">{t('aurion.tree_federation')}</div>
          {federationDisciplines.length ? (
            <div className="mt-2 flex flex-wrap gap-2">
              {['all', ...federationDisciplines].map((discipline) => (
                <button
                  key={discipline}
                  type="button"
                  className={`rounded-full border px-2 py-1 text-[11px] font-medium ${
                    federationDisciplineFilter === discipline
                      ? 'border-slate-900 bg-slate-900 text-white'
                      : 'border-slate-200 bg-white text-slate-600'
                  }`}
                  onClick={() => setFederationDisciplineFilter(discipline)}
                >
                  {discipline === 'all' ? t('aurion.fed_all_fem') : discipline}
                </button>
              ))}
            </div>
          ) : null}
          {federationOverlay?.clashSummary ? (
            <div className="mt-2 rounded-lg border border-slate-200 bg-slate-50 p-2">
              <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">{t('aurion.bimv_clash_overlay')}</div>
              <div className="mt-1 text-sm text-slate-700">
                {t('aurion.bimv_totais_abertos_template', undefined, { total: Number(federationOverlay.clashSummary.total_clashes ?? 0), open: Number(federationOverlay.clashSummary.open_clashes ?? 0) })}
              </div>
              <div className="mt-1 text-xs text-slate-500">
                {t('aurion.bimv_revisao_template', undefined, { id: String(federationOverlay.clashSummary.revision_id || 'n/a') })}
              </div>
              {coordination ? (
                <div className="mt-1 text-xs text-slate-500">
                  {t('aurion.bimv_filtro_viewer_elemento_s_destacados_template', undefined, { count: filteredCoordinationHighlights.length })}
                </div>
              ) : null}
              {coordination?.focused_clash_id && onResolveFocusedClash ? (
                <button
                  type="button"
                  className="mt-2 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-700"
                  onClick={onResolveFocusedClash}
                >
                  {t('aurion.bimv_resolve_clash')}
                </button>
              ) : null}
            </div>
          ) : null}
          {Array.isArray(federationOverlay?.complianceSummary) && federationOverlay.complianceSummary.length ? (
            <div className="mt-2 rounded-lg border border-slate-200 bg-slate-50 p-2">
              <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">{t('aurion.bimv_compliance_overlay')}</div>
              <div className="mt-2 space-y-1">
                {federationOverlay.complianceSummary.slice(0, 4).map((entry: any) => (
                  <div key={entry.moduleId} className="rounded-md border border-slate-200 bg-white px-2 py-1 text-xs text-slate-600">
                    <span className="font-semibold text-slate-800">{entry.moduleId}</span>: {entry.complianceStatus || 'pending'} | ABNT{' '}
                    {Number(entry.abntRuleCount || 0)} | ISO {Number(entry.isoRuleCount || 0)}
                  </div>
                ))}
              </div>
            </div>
          ) : null}
          {Array.isArray(federationOverlay?.linkedModels) && federationOverlay.linkedModels.length ? (
            <div className="mt-2 rounded-lg border border-slate-200 bg-slate-50 p-2">
              <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">{t('aurion.bimv_linked_models')}</div>
              <div className="mt-2 space-y-1">
                {federationOverlay.linkedModels.slice(0, 4).map((item: any) => (
                  <div key={item.importId} className="rounded-md border border-slate-200 bg-white px-2 py-1 text-xs text-slate-600">
                    <div className="font-semibold text-slate-800">{item.modelName || item.importId}</div>
                    <div>
                      {item.discipline || 'mixed'} | {item.coordinateSystem || 'shared_project_base'}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ) : null}
        </div>
      ) : null}
      {sceneData?.viewerGeo?.availableLayers?.length ? (
        <div
          className={cn(
            'absolute right-3 z-10 w-[260px] rounded-xl border border-slate-200/90 bg-white/95 p-3 shadow-sm backdrop-blur',
            shouldShowFederationOverlay ? 'top-[250px]' : 'top-3'
          )}
        >
          <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">{t('aurion.bimv_geo')}</div>
          <div className="mt-2 flex flex-wrap gap-2">
            {sceneData.viewerGeo.availableLayers.map((layer: keyof typeof GEO_LAYER_LABELS) => (
              <button
                key={layer}
                type="button"
                className={`rounded-full border px-2 py-1 text-xs font-medium transition ${
                  geoState.visibility[layer]
                    ? 'border-slate-900 bg-slate-900 text-white'
                    : 'border-slate-200 bg-white text-slate-600'
                }`}
                onClick={() =>
                  setGeoState((current) => ({
                    ...current,
                    visibility: {
                      ...current.visibility,
                      [layer]: !current.visibility[layer],
                    },
                  }))
                }
              >
                {t(GEO_LAYER_LABELS[layer] as MessageKey)}
              </button>
            ))}
          </div>
          {sceneData.viewerGeo.terrain ? (
            <div className="mt-3 rounded-lg border border-slate-200 bg-slate-50 p-2">
              <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">{t('aurion.terrain')}</div>
              <div className="mt-2 flex flex-wrap gap-2">
                {(['solid', 'wireframe', 'both'] as const).map((mode) => (
                  <button
                    key={mode}
                    type="button"
                    className={`rounded-full border px-2 py-1 text-xs font-medium ${
                      geoState.terrainMode === mode
                        ? 'border-emerald-600 bg-emerald-600 text-white'
                        : 'border-slate-200 bg-white text-slate-600'
                    }`}
                    onClick={() => setGeoState((current) => ({ ...current, terrainMode: mode }))}
                  >
                    {mode === 'solid' ? t('aurion.bimv_solid') : mode === 'wireframe' ? t('aurion.bimv_wireframe') : t('aurion.bimv_ambos')}
                  </button>
                ))}
              </div>
              <label className="mt-2 block text-xs text-slate-600">
                {t('aurion.bimv_opacidade_template', undefined, { value: Math.round(geoState.terrainOpacity * 100) })}
                <input
                  type="range"
                  min={15}
                  max={100}
                  value={Math.round(geoState.terrainOpacity * 100)}
                  className="mt-1 w-full"
                  onChange={(event) =>
                    setGeoState((current) => ({
                      ...current,
                      terrainOpacity: Number(event.target.value) / 100,
                    }))
                  }
                />
              </label>
            </div>
          ) : null}
          {sceneData.viewerGeo.note ? (
            <div className="mt-2 text-xs text-slate-500">{sceneData.viewerGeo.note}</div>
          ) : null}
        </div>
      ) : null}
      {showElementLayersPanel ? (
        <div className="absolute bottom-3 right-3 z-10 w-[260px] rounded-xl border border-slate-200/90 bg-white/95 p-3 shadow-sm backdrop-blur">
          <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">{t('aurion.bimv_layers')}</div>
          <div className="mt-2 flex flex-wrap gap-2">
            {availableElementLayers.map((layer) => (
              <button
                key={layer.key}
                type="button"
                className={`rounded-full border px-2 py-1 text-xs font-medium transition ${
                  elementLayerVisibility[layer.key]
                    ? 'border-slate-900 bg-slate-900 text-white'
                    : 'border-slate-200 bg-white text-slate-600'
                }`}
                onClick={() =>
                  setElementLayerVisibility((current) => ({
                    ...current,
                    [layer.key]: !current[layer.key],
                  }))
                }
              >
                {layer.label}
              </button>
            ))}
          </div>
          <div className="mt-2 text-xs text-slate-500">
            {t('aurion.bimv_viewer_compartilhado_entre_vesta_vulcano_jupiter_netuno_lares_na')}
          </div>
        </div>
      ) : null}
      {VIEWER_METRICS_OVERLAY_ENABLED && viewerMetricsSnapshot ? (
        <ViewerMetricsOverlay snapshot={viewerMetricsSnapshot} />
      ) : null}
    </div>
  )
}
