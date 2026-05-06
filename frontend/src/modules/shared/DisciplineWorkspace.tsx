import React from 'react'
import { flushSync } from 'react-dom'
import { BIMViewer, CanvasHeroCard } from '@/components/viewer'
import { Button, Input } from '@/components/ui'
import { catalogAPI, type CatalogItem } from '@/api/catalog'
import { apiClient } from '@/api/client'
import { vestaAPI, type LibraryCatalogItem } from '@/api/vesta'
import { collaborationAPI, type CollaborationLockState, type CollaborationSummary } from '@/api/collaboration'
import {
  disciplineEnginesAPI,
  type EngineAnalysisHighlight,
  type EngineAnalysisResponse,
  type RevisionElementUpdatePayload,
} from '@/api/disciplineEngines'
import {
  coordinationAPI,
  type CoordinationBounds,
  type CoordinationClash,
  type CoordinationClashMutationResponse,
  type CoordinationSummary,
} from '@/api/coordination'
import { reviewsAPI, type ProjectReviewSummary, type ReviewComment, type ReviewEntry } from '@/api/reviews'
import { useAppStore } from '@/state/appStore'
import {
  getProjectSceneSnapshot,
  mergeProjectStoreIntoResources,
  useProjectStore,
} from '@/state/projectStore'
import { buildIsoCameraForElements, normalizeBimLevelId, useViewportStore } from '@/state/viewportStore'
import { useRuntimeFeedbackStore } from '@/state/runtimeFeedbackStore'
import { useWorkspaceShellStore } from '@/state/workspaceShellStore'
import { resolveWorkflowMode } from '@/app/workspaceExperience'
import {
  isWorkspaceDrawingAction,
  isWorkspaceEditingAction,
  isWorkspaceMeasureAction,
} from '@/app/workspaceTooling'
import { CatalogPanel } from '@/modules/catalog/CatalogPanel'
import {
  catalogFamilyKey,
  catalogStateReducer,
  createCatalogState,
  deriveCatalogState,
} from '@/modules/catalog/catalogState'
import {
  generateCatalogPlaceholderDataUri,
  resolveCatalogPreviewImageSrc,
} from '@/modules/catalog/catalogAssetFallback'
import { ElementInspectorPanel } from '@/modules/viewer/ElementInspectorPanel'
import {
  AiUserAssistPanel,
  type AiAssistContextItem,
  type AiAssistFinding,
} from './AiUserAssistPanel'
import {
  catalogDisciplineForModule,
  loadCatalogExperienceState,
  persistCatalogExperienceState,
  rememberCatalogInsertion,
  rememberCatalogSelection,
  resolveCatalogContextSummary,
  toggleCatalogFavoriteItem,
  type CatalogExperienceState,
} from './catalogExperience'
import {
  DisciplineBrowserPanel,
  buildDefaultBrowserSections,
  type DisciplineBrowserItem,
  type DisciplineBrowserSection,
} from './DisciplineBrowserPanel'
import {
  WorkspaceStatePanel,
  classifyWorkspaceError,
  isProductSurfaceTechnicalErrorMessage,
  type WorkspaceStateDescriptor,
} from './WorkspaceStatePanel'
import { WorkspaceNoticeStrip, type WorkspaceNoticeItem } from './WorkspaceNoticeStrip'
import { boxElement } from './scenePrimitives'
import type { ViewerGeoContext } from './environmentScene'
import { buildVestaProxyScene } from './vestaScene'
import {
  fitBoundsToViewport,
  projectViewportPoint,
  unprojectViewportPoint,
  type ViewportBounds,
  type ViewportTransform,
} from './viewportManager'
import { isPublicDemoMode } from '@/app/publicDemoMode'

export interface DisciplineFieldConfig {
  name: string
  label: string
  type?: 'text' | 'number'
  placeholder?: string
  step?: string
  defaultValue?: string
}

export interface DisciplineResourceConfig {
  key: string
  label: string
  endpoint: string
  idPrefix: string
  description: string
  fields: DisciplineFieldConfig[]
  buildPayload: (values: Record<string, string>) => Record<string, unknown>
  itemSummary: (item: any) => string
  allowDelete?: boolean
  extractItems?: (payload: any) => any[]
  buildFormValues?: (item: any) => Record<string, string>
}

export interface DisciplineMetric {
  label: string
  value: string
}

export interface AuthoringKit {
  createTools: string[]
  modifyTools: string[]
  analyzeTools: string[]
  defaultMode?: string
  spatialEditingHint?: string
}

export interface DisciplineSceneData {
  elements: any[]
  totalElements: number
  viewerGeo?: ViewerGeoContext
  viewerQuality?: 'high' | 'balanced' | 'low'
  note?: string
}

export interface DisciplineWorkspaceProps {
  title: string
  subtitle: string
  projectId?: string
  revisionId?: string
  summaryEndpoint?: string
  uiMode?: 'standard' | 'minimal'
  workspaceReady?: boolean
  workspaceDisabledReason?: string
  workspaceState?: WorkspaceStateDescriptor | null
  resources: DisciplineResourceConfig[]
  authoringKit?: AuthoringKit
  buildScene: (itemsByResource: Record<string, any[]>) => DisciplineSceneData
  getMetrics: (summary: any, itemsByResource: Record<string, any[]>) => DisciplineMetric[]
  renderAuxPanel?: (context: {
    itemsByResource: Record<string, any[]>
    summaryPayload: any
    sceneData: DisciplineSceneData
    loading: boolean
    activeResourceKey: string
    selectedViewerElement: any | null
    hoveredViewerElementId: string | null
    reloadWorkspace: () => Promise<void>
  }) => React.ReactNode
  getBrowserSections?: (context: {
    itemsByResource: Record<string, any[]>
    summaryPayload: any
    sceneData: DisciplineSceneData
    loading: boolean
    activeResourceKey: string
    selectedViewerElement: any | null
    hoveredViewerElementId: string | null
    reloadWorkspace: () => Promise<void>
  }) => DisciplineBrowserSection[]
  renderViewerOverlay?: (context: {
    itemsByResource: Record<string, any[]>
    summaryPayload: any
    sceneData: DisciplineSceneData
    loading: boolean
    activeResourceKey: string
    selectedViewerElement: any | null
    hoveredViewerElementId: string | null
    clarityLockInitial: boolean
    reloadWorkspace: () => Promise<void>
    selectViewerElement: (element: any | null) => void
  }) => React.ReactNode
}

const MINIMAL_VIEW_CHOICES = [
  { kind: 'floor_plan', label: 'Planta baixa' },
  { kind: '3d', label: '3D' },
  { kind: 'section', label: 'Corte' },
  { kind: 'elevation', label: 'Elevação' },
] as const

const MINIMAL_SCALE_PRESETS = [
  { label: '1:25', ratio: 25 },
  { label: '1:50', ratio: 50 },
  { label: '1:75', ratio: 75 },
  { label: '1:100', ratio: 100 },
  { label: '1:200', ratio: 200 },
] as const

const MODULE_HERO_COPY: Record<
  string,
  {
    title: string
    detail: string
    outcome: string
    actionLabel: string
    ambientLabel: string
  }
> = {
  vesta: {
    title: 'Planta Terreo ativa',
    detail: 'Use o ribbon ou os atalhos WA, DR e WN.',
    outcome: 'Authoring BIM ativo',
    actionLabel: 'Parede',
    ambientLabel: 'authoring de planta',
  },
  structural: {
    title: 'Basear na arquitetura',
    detail: 'Use o modelo base para iniciar pilares e apoios sem abrir checks ou formularios antes da primeira leitura espacial.',
    outcome: 'Estrutura-base aparecendo no viewer',
    actionLabel: 'Basear na arquitetura',
    ambientLabel: 'estrutura-base guiada',
  },
  electrical: {
    title: 'Criar circuito base',
    detail: 'Arme o primeiro quadro ou circuito e deixe pontos, condutos e warnings para depois da leitura inicial.',
    outcome: 'Circuito inicial visivel no canvas',
    actionLabel: 'Criar circuito base',
    ambientLabel: 'circuito pronto para lancamento',
  },
  hydraulic: {
    title: 'Lancar rede base',
    detail: 'Comece pela rede principal e use o catalogo para inserir fixtures e reservatorios no mesmo fluxo visual.',
    outcome: 'Rede inicial visivel no viewer',
    actionLabel: 'Lancar rede base',
    ambientLabel: 'infraestrutura hidraulica pronta',
  },
  interior: {
    title: 'Escolha um movel e clique no canvas',
    detail: 'O item demo ja esta selecionado. Mova o cursor para ver o preview e clique para inserir.',
    outcome: 'Primeiro item no ambiente',
    actionLabel: 'Escolher movel',
    ambientLabel: 'catalogo de interiores',
  },
  naiade: {
    title: 'Escolha a piscina e clique no canvas',
    detail: 'A piscina demo ja esta selecionada. Mova o cursor para ver o preview e clique para inserir.',
    outcome: 'Piscina visivel no canvas',
    actionLabel: 'Criar piscina',
    ambientLabel: 'biblioteca de piscinas',
  },
  stadium: {
    title: 'Inserir arquibancada',
    detail: 'Use a arquibancada como gesto hero e deixe zonas, equipamentos e iluminacao como sequencia natural do fluxo.',
    outcome: 'Ativo esportivo surgindo no canvas',
    actionLabel: 'Inserir arquibancada',
    ambientLabel: 'ativo esportivo pronto para inserir',
  },
  flora: {
    title: 'Inserir paisagismo',
    detail: 'Comece por vegetacao, hardscape ou mobiliario outdoor para dar uso e atmosfera ao espaco antes dos detalhes tecnicos.',
    outcome: 'Composicao outdoor visivel no viewer',
    actionLabel: 'Inserir paisagismo',
    ambientLabel: 'outdoor pronto para compor',
  },
  topos: {
    title: 'Carregar terreno',
    detail: 'Abra o sitio primeiro, com leitura de terreno e implantacao, antes de expor parametros de origem e fornecedor.',
    outcome: 'Contexto do sitio visivel no viewer',
    actionLabel: 'Carregar terreno',
    ambientLabel: 'sitio pronto para implantacao',
  },
  apolo: {
    title: 'Inserir painel',
    detail: 'Use o primeiro painel ou array para abrir a leitura espacial do sistema solar antes do calculo detalhado.',
    outcome: 'Sistema solar visivel no viewer',
    actionLabel: 'Inserir painel',
    ambientLabel: 'arranjo solar pronto',
  },
}

function resolveModuleHeroCopy(moduleId: string, fallbackTitle: string) {
  return (
    MODULE_HERO_COPY[moduleId] || {
      title: `Iniciar ${fallbackTitle}`,
      detail: 'Comece pela acao principal do modulo e mantenha o resultado visivel no canvas antes de abrir paineis tecnicos.',
      outcome: 'Primeiro resultado visivel no viewer',
      actionLabel: `Iniciar ${fallbackTitle}`,
      ambientLabel: 'workspace pronto para a primeira acao',
    }
  )
}

function buildInitialValues(resource: DisciplineResourceConfig): Record<string, string> {
  return resource.fields.reduce<Record<string, string>>((accumulator, field) => {
    accumulator[field.name] = field.defaultValue ?? ''
    return accumulator
  }, {})
}

function recordValue(value: unknown): Record<string, unknown> | null {
  if (!value || typeof value !== 'object' || Array.isArray(value)) {
    return null
  }
  return value as Record<string, unknown>
}

function firstStringValue(...values: unknown[]): string | null {
  for (const value of values) {
    if (typeof value === 'string' && value.trim()) {
      return value.trim()
    }
    if (typeof value === 'number' && Number.isFinite(value)) {
      return String(value)
    }
  }
  return null
}

function firstNumericValue(...values: unknown[]): number | null {
  for (const value of values) {
    if (typeof value === 'number' && Number.isFinite(value)) {
      return value
    }
    if (typeof value === 'string') {
      const normalized = Number(value)
      if (Number.isFinite(normalized)) {
        return normalized
      }
    }
  }
  return null
}

function makeAutoId(prefix: string): string {
  return `${prefix}_${Date.now().toString(36).toUpperCase()}`
}

function defaultItemsFromResponse(payload: any): any[] {
  if (Array.isArray(payload)) {
    return payload
  }
  if (!payload || typeof payload !== 'object') {
    return []
  }
  if (Array.isArray(payload.items)) {
    return payload.items
  }
  const arrayKeys = Object.keys(payload).filter((key) => Array.isArray(payload[key]))
  if (arrayKeys.length === 1) {
    return payload[arrayKeys[0]] as any[]
  }
  return []
}

function resolveCollaborationIdentity(currentUser?: { id?: string; name?: string }): {
  userId: string
  userName: string
} {
  if (currentUser?.id) {
    return {
      userId: currentUser.id,
      userName: currentUser.name || currentUser.id,
    }
  }

  if (typeof window === 'undefined') {
    return { userId: 'local_user', userName: 'Operador local' }
  }

  let userId = window.localStorage.getItem('aurion.collaboration.user_id') || ''
  let userName = window.localStorage.getItem('aurion.collaboration.user_name') || ''

  if (!userId) {
    userId = `local_${Date.now().toString(36).toUpperCase()}`
    userName = 'Operador local'
    window.localStorage.setItem('aurion.collaboration.user_id', userId)
    window.localStorage.setItem('aurion.collaboration.user_name', userName)
  }

  return { userId, userName: userName || 'Operador local' }
}

function lockOwnerName(lock?: CollaborationLockState | null): string {
  return String(lock?.user_name || lock?.user_id || 'outro usuario')
}

function reviewStatusLabel(status?: string | null): string {
  const normalized = String(status || 'pending').toLowerCase()
  if (normalized === 'approved') {
    return 'Aprovada'
  }
  if (normalized === 'changes_requested') {
    return 'Com mudancas'
  }
  return 'Pendente'
}

function reviewStatusClasses(status?: string | null): string {
  const normalized = String(status || 'pending').toLowerCase()
  if (normalized === 'approved') {
    return 'border-emerald-200 bg-emerald-50 text-emerald-700'
  }
  if (normalized === 'changes_requested') {
    return 'border-rose-200 bg-rose-50 text-rose-700'
  }
  return 'border-amber-200 bg-amber-50 text-amber-700'
}

function reviewSummaryText(review: ReviewEntry): string {
  return `${review.discipline} | ${review.revision_id} | ${review.comment_count} comentarios`
}

function coordinationStatusLabel(status?: string | null): string {
  const normalized = String(status || 'open').toLowerCase()
  if (normalized === 'resolved') {
    return 'Resolvido'
  }
  if (normalized === 'ignored') {
    return 'Ignorado'
  }
  if (normalized === 'reviewed') {
    return 'Em review'
  }
  return 'Aberto'
}

function coordinationStatusClasses(status?: string | null): string {
  const normalized = String(status || 'open').toLowerCase()
  if (normalized === 'resolved') {
    return 'border-emerald-200 bg-emerald-50 text-emerald-700'
  }
  if (normalized === 'ignored') {
    return 'border-slate-200 bg-slate-100 text-slate-600'
  }
  if (normalized === 'reviewed') {
    return 'border-sky-200 bg-sky-50 text-sky-700'
  }
  return 'border-amber-200 bg-amber-50 text-amber-700'
}

function coordinationSeverityClasses(severity?: string | null): string {
  const normalized = String(severity || 'low').toLowerCase()
  if (normalized === 'high') {
    return 'border-rose-200 bg-rose-50 text-rose-700'
  }
  if (normalized === 'medium') {
    return 'border-amber-200 bg-amber-50 text-amber-700'
  }
  return 'border-sky-200 bg-sky-50 text-sky-700'
}

function analysisSeverityClasses(severity?: string | null): string {
  const normalized = String(severity || 'medium').toLowerCase()
  if (normalized === 'high') {
    return 'border-rose-200 bg-rose-50 text-rose-700'
  }
  if (normalized === 'medium') {
    return 'border-amber-200 bg-amber-50 text-amber-700'
  }
  return 'border-sky-200 bg-sky-50 text-sky-700'
}

function trustLevelClasses(level?: string | null): string {
  const normalized = String(level || 'guarded').toLowerCase()
  if (normalized === 'high' || normalized === 'stable' || normalized === 'ready') {
    return 'border-emerald-200 bg-emerald-50 text-emerald-700'
  }
  if (normalized === 'blocked' || normalized === 'low' || normalized === 'warning') {
    return 'border-rose-200 bg-rose-50 text-rose-700'
  }
  return 'border-amber-200 bg-amber-50 text-amber-700'
}

function buildCoordinationProxyElement(
  elementId: string,
  elementType: string,
  discipline: string,
  bounds?: CoordinationBounds | null
) {
  if (!bounds) {
    return null
  }

  const center = Array.isArray(bounds.center) ? bounds.center : [0, 0, 0]
  const size = Array.isArray(bounds.size) ? bounds.size : [1, 1, 1]
  return {
    ...boxElement(
      elementId,
      elementType || 'coordination-proxy',
      [
        Number(center[0] ?? 0),
        Number(center[1] ?? 0),
        Number(center[2] ?? 0),
      ],
      [
        Math.max(0.05, Number(size[0] ?? 1)),
        Math.max(0.05, Number(size[1] ?? 1)),
        Math.max(0.05, Number(size[2] ?? 1)),
      ],
      0,
      {
        coordinationProxy: true,
        discipline,
      }
    ),
    discipline,
  }
}

function snapValue(value: number, increment = 0.5): number {
  return Math.round(value / increment) * increment
}

function isCanvasDrawingTool(label: string): boolean {
  return isWorkspaceDrawingAction(label) || isWorkspaceMeasureAction(label)
}

function scenePositionOf(element: any): [number, number, number] {
  const position = Array.isArray(element?.geometry?.position) ? element.geometry.position : [0, 0, 0]
  return [
    Number(position[0] ?? 0),
    Number(position[1] ?? 0),
    Number(position[2] ?? 0),
  ]
}

function alignToNearbyElement(
  position: [number, number, number],
  elements: any[],
  selectedElementId?: string | null
): [number, number, number] {
  let bestMatch: [number, number, number] | null = null
  let bestDistance = Number.POSITIVE_INFINITY

  elements.forEach((element) => {
    if (!element || String(element.id || '') === String(selectedElementId || '')) {
      return
    }
    const candidate = scenePositionOf(element)
    const distance = Math.hypot(candidate[0] - position[0], candidate[1] - position[1])
    if (distance < bestDistance && distance <= 1.25) {
      bestDistance = distance
      bestMatch = candidate
    }
  })

  if (!bestMatch) {
    return [snapValue(position[0]), snapValue(position[1]), snapValue(position[2], 0.1)]
  }

  return [
    snapValue(Math.abs(bestMatch[0] - position[0]) <= 0.75 ? bestMatch[0] : position[0]),
    snapValue(Math.abs(bestMatch[1] - position[1]) <= 0.75 ? bestMatch[1] : position[1]),
    snapValue(Math.abs(bestMatch[2] - position[2]) <= 0.5 ? bestMatch[2] : position[2], 0.1),
  ]
}

function viewerDropToWorldPosition(
  event: Pick<React.DragEvent<HTMLDivElement>, 'clientX' | 'clientY'>,
  element: HTMLDivElement,
  fallbackZ = 0
): [number, number, number] {
  const rect = element.getBoundingClientRect()
  const normalizedX = rect.width > 0 ? (event.clientX - rect.left) / rect.width : 0.5
  const normalizedY = rect.height > 0 ? (event.clientY - rect.top) / rect.height : 0.5
  const span = 20
  return [
    (normalizedX - 0.5) * span,
    (0.5 - normalizedY) * span,
    fallbackZ,
  ]
}

function sameWorldPosition(
  left: [number, number, number],
  right: [number, number, number],
  tolerance = 0.001
): boolean {
  return (
    Math.abs(left[0] - right[0]) <= tolerance &&
    Math.abs(left[1] - right[1]) <= tolerance &&
    Math.abs(left[2] - right[2]) <= tolerance
  )
}

const PLAN_CANVAS_SIZE = { width: 960, height: 620 }
const PLAN_VIEWPORT_OPTIONS = {
  minScale: 18,
  maxScale: 150,
  paddingPx: 82,
  minWorldWidth: 8,
  minWorldHeight: 6,
  minVisiblePx: 96,
}
const DEMO_CATALOG_ITEM_LIMIT = 6

export const DEMO_FALLBACK_ITEMS: CatalogItem[] = [
  {
    id: 'fallback-vesta-wall-14cm',
    item_id: 'fallback-vesta-wall-14cm',
    name: 'Parede alvenaria 14cm',
    category: 'wall',
    discipline: 'vesta',
    family_type: 'wall_brick_14cm',
    version: 'fallback',
    proxy_type: 'wall',
    default_parameters: { length_m: 4, height_m: 2.8, thickness_m: 0.14, material: 'Concrete Block' },
    asset_representations: {},
    tags: ['vesta', 'wall'],
    source_type: 'product_fallback',
    placeholder: false,
    generation_metadata: {},
    family_id: 'wall_brick_14cm',
    ifc_class: 'IfcWall',
    sinapi_code: 'DEMO-SINAPI-WALL',
    lod: 300,
    dimensions: { width: 4, depth: 0.14, height: 2.8 },
  },
  {
    id: 'fallback-vesta-door-90cm',
    item_id: 'fallback-vesta-door-90cm',
    name: 'Porta madeira 90cm',
    category: 'door',
    discipline: 'vesta',
    family_type: 'door_wood_90cm',
    version: 'fallback',
    proxy_type: 'door',
    default_parameters: { width_m: 0.9, height_m: 2.1, sill_m: 0, material: 'Wood' },
    asset_representations: {},
    tags: ['vesta', 'door'],
    source_type: 'product_fallback',
    placeholder: false,
    generation_metadata: {},
    family_id: 'door_wood_90cm',
    ifc_class: 'IfcDoor',
    dimensions: { width: 0.9, depth: 0.04, height: 2.1 },
  },
  {
    id: 'fallback-vesta-window-120cm',
    item_id: 'fallback-vesta-window-120cm',
    name: 'Janela aluminio 120cm',
    category: 'window',
    discipline: 'vesta',
    family_type: 'window_aluminum_120cm',
    version: 'fallback',
    proxy_type: 'window',
    default_parameters: { width_m: 1.2, height_m: 1, sill_m: 1.1, material: 'Aluminum' },
    asset_representations: {},
    tags: ['vesta', 'window'],
    source_type: 'product_fallback',
    placeholder: false,
    generation_metadata: {},
    family_id: 'window_aluminum_120cm',
    ifc_class: 'IfcWindow',
    dimensions: { width: 1.2, depth: 0.04, height: 1 },
  },
  {
    id: 'fallback-lares-sofa',
    item_id: 'fallback-lares-sofa',
    name: 'Sofa compacto',
    category: 'furniture',
    discipline: 'interior',
    family_type: 'sofa_compact',
    version: 'fallback',
    proxy_type: 'sofa',
    default_parameters: { furniture_type: 'sofa', dimensions: [1.8, 0.9, 0.85], material: 'fabric' },
    asset_representations: {},
    tags: ['lares', 'interior', 'furniture'],
    source_type: 'product_fallback',
    placeholder: false,
    generation_metadata: {},
    family_id: 'sofa_compact',
    ifc_class: 'IfcFurniture',
    lod: 200,
    dimensions: { width: 1.8, depth: 0.9, height: 0.85 },
  },
  {
    id: 'fallback-lares-table',
    item_id: 'fallback-lares-table',
    name: 'Mesa de jantar',
    category: 'furniture',
    discipline: 'interior',
    family_type: 'dining_table',
    version: 'fallback',
    proxy_type: 'table',
    default_parameters: { furniture_type: 'table', dimensions: [1.6, 0.9, 0.76], material: 'wood' },
    asset_representations: {},
    tags: ['lares', 'interior', 'furniture'],
    source_type: 'product_fallback',
    placeholder: false,
    generation_metadata: {},
    family_id: 'dining_table',
    ifc_class: 'IfcFurniture',
    lod: 200,
    dimensions: { width: 1.6, depth: 0.9, height: 0.76 },
  },
  {
    id: 'fallback-lares-bed',
    item_id: 'fallback-lares-bed',
    name: 'Cama casal',
    category: 'furniture',
    discipline: 'interior',
    family_type: 'double_bed',
    version: 'fallback',
    proxy_type: 'bed',
    default_parameters: { furniture_type: 'bed', dimensions: [2, 1.5, 0.55], material: 'wood' },
    asset_representations: {},
    tags: ['lares', 'interior', 'furniture', 'bed'],
    source_type: 'product_fallback',
    placeholder: false,
    generation_metadata: {},
    family_id: 'double_bed',
    ifc_class: 'IfcFurniture',
    lod: 200,
    dimensions: { width: 2, depth: 1.5, height: 0.55 },
  },
  {
    id: 'fallback-naiade-pool',
    item_id: 'fallback-naiade-pool',
    name: 'Piscina retangular',
    category: 'pool',
    discipline: 'naiade',
    family_type: 'rectangular_pool',
    version: 'fallback',
    proxy_type: 'pool',
    default_parameters: { length_m: 8, width_m: 3, depth_m: 1.4, pool_type: 'rectangular_pool' },
    asset_representations: {},
    tags: ['naiade', 'pool'],
    source_type: 'product_fallback',
    placeholder: false,
    generation_metadata: {},
    family_id: 'rectangular_pool',
    ifc_class: 'IfcElementAssembly',
    lod: 200,
    dimensions: { width: 8, depth: 3, height: 1.4 },
  },
]

function fallbackCatalogItemsForDiscipline(discipline: string): CatalogItem[] {
  const target = String(discipline || '').toLowerCase()
  return DEMO_FALLBACK_ITEMS.filter((item) => catalogItemBelongsToDiscipline(item, target))
}

async function loadDemoCatalogFileItems(discipline: string): Promise<CatalogItem[]> {
  if (typeof fetch === 'undefined') {
    return []
  }

  try {
    const response = await fetch('/data/demo_catalog.json', { cache: 'no-store' })
    if (!response.ok) {
      return []
    }
    const payload = await response.json()
    const rawItems = Array.isArray(payload) ? payload : Array.isArray(payload?.items) ? payload.items : []
    const items = rawItems
      .filter((item: unknown): item is Record<string, unknown> => Boolean(item && typeof item === 'object'))
      .map((item) => {
        const id = String(item.id || item.item_id || item.catalog_item_id || item.asset_id || '').trim()
        return {
          ...item,
          id,
          item_id: String(item.item_id || item.catalog_item_id || id),
          name: String(item.name || item.display_name || item.family_type || id),
          dimensions:
            item.dimensions && typeof item.dimensions === 'object'
              ? item.dimensions
              : item.dimensions_m && typeof item.dimensions_m === 'object'
                ? {
                    width: (item.dimensions_m as Record<string, unknown>).width ?? (item.dimensions_m as Record<string, unknown>).length,
                    depth: (item.dimensions_m as Record<string, unknown>).depth ?? (item.dimensions_m as Record<string, unknown>).width,
                    height: (item.dimensions_m as Record<string, unknown>).height,
                  }
                : undefined,
        } as CatalogItem
      })
      .filter((item) => Boolean(item.id))
    const scopedItems = items.filter((item) => catalogItemBelongsToDiscipline(item, discipline))
    return scopedItems.length ? scopedItems : items
  } catch {
    return []
  }
}

function planElementLabel(element: any): string {
  return String(
    element?.properties?.display_name ||
      element?.properties?.name ||
      element?.name ||
      element?.id ||
      element?.type ||
      'elemento'
  )
}

function planElementTone(element: any): { fill: string; stroke: string } {
  const type = String(element?.type || element?.properties?.type || '').toLowerCase()
  if (type.includes('pool') || type.includes('water') || type.includes('spa')) {
    return { fill: 'rgba(56,189,248,0.28)', stroke: '#0284c7' }
  }
  if (type.includes('plant') || type.includes('vegetation') || type.includes('tree') || type.includes('flora')) {
    return { fill: 'rgba(34,197,94,0.24)', stroke: '#15803d' }
  }
  if (type.includes('furniture') || type.includes('sofa') || type.includes('chair') || type.includes('table')) {
    return { fill: 'rgba(245,158,11,0.22)', stroke: '#b45309' }
  }
  if (type.includes('door')) {
    return { fill: 'rgba(248,250,252,0.9)', stroke: '#0f172a' }
  }
  if (type.includes('window')) {
    return { fill: 'rgba(219,234,254,0.8)', stroke: '#2563eb' }
  }
  return { fill: 'rgba(148,163,184,0.22)', stroke: '#334155' }
}

function eventPointInSvg(event: React.MouseEvent<SVGSVGElement>): { x: number; y: number } {
  const rect = event.currentTarget.getBoundingClientRect()
  const x = rect.width > 0 ? ((event.clientX - rect.left) / rect.width) * PLAN_CANVAS_SIZE.width : PLAN_CANVAS_SIZE.width * 0.5
  const y = rect.height > 0 ? ((event.clientY - rect.top) / rect.height) * PLAN_CANVAS_SIZE.height : PLAN_CANVAS_SIZE.height * 0.5
  return { x, y }
}

function PlanProjectionCanvas(props: {
  sceneData: DisciplineSceneData
  title: string
  activeViewLabel: string
  selectedElementId?: string | null
  hoveredElementId?: string | null
  insertionPreviewItem?: CatalogItem | null
  onInsertionConfirm?: (position: [number, number, number]) => void
  onElementSelect: (element: any | null) => void
  onElementHover: (element: any | null) => void
}) {
  const elements = React.useMemo(
    () => (Array.isArray(props.sceneData?.elements) ? props.sceneData.elements : []),
    [props.sceneData]
  )
  const [clickFeedback, setClickFeedback] = React.useState<{ x: number; y: number; opacity: number } | null>(null)
  const [insertionPreviewPoint, setInsertionPreviewPoint] = React.useState<{ x: number; y: number } | null>(null)
  const feedbackTimerRef = React.useRef<ReturnType<typeof setTimeout> | null>(null)
  const viewportZoom = useViewportStore((state) => state.zoom)
  const viewportPanX = useViewportStore((state) => state.panX)
  const viewportPanY = useViewportStore((state) => state.panY)
  const viewportHasPlanTransform = useViewportStore((state) => state.hasPlanTransform)
  const setViewportPlanTransform = useViewportStore((state) => state.setPlanTransform)

  React.useEffect(
    () => () => {
      if (feedbackTimerRef.current) {
        clearTimeout(feedbackTimerRef.current)
      }
    },
    []
  )

  const planItems = React.useMemo(() => {
    return elements.map((element) => {
      const segment = segmentEndpointsOf(element)
      const position = scenePositionOf(element)
      const scale = sceneScaleOf(element)
      const rotation = sceneRotationZOf(element)
      const tone = planElementTone(element)
      if (segment) {
        return {
          element,
          kind: 'segment' as const,
          start: segment.start,
          end: segment.end,
          center: [
            (segment.start[0] + segment.end[0]) * 0.5,
            (segment.start[1] + segment.end[1]) * 0.5,
            (segment.start[2] + segment.end[2]) * 0.5,
          ] as [number, number, number],
          width: Math.max(0.12, scale[1]),
          depth: Math.max(0.12, scale[1]),
          rotation,
          tone,
        }
      }
      return {
        element,
        kind: 'box' as const,
        start: position,
        end: position,
        center: position,
        width: Math.max(0.35, Math.abs(scale[0])),
        depth: Math.max(0.35, Math.abs(scale[1])),
        rotation,
        tone,
      }
    })
  }, [elements])

  const bounds = React.useMemo(() => {
    const points = planItems.flatMap((item) => [item.start, item.end, item.center])
    const xs = points.map((point) => Number(point[0] ?? 0)).concat([0])
    const ys = points.map((point) => Number(point[1] ?? 0)).concat([0])
    const minX = Math.min(...xs)
    const maxX = Math.max(...xs)
    const minY = Math.min(...ys)
    const maxY = Math.max(...ys)
    const spanX = Math.max(4, maxX - minX)
    const spanY = Math.max(4, maxY - minY)
    const padX = Math.max(1.2, spanX * 0.16)
    const padY = Math.max(1.2, spanY * 0.16)
    return {
      minX: minX - padX,
      maxX: maxX + padX,
      minY: minY - padY,
      maxY: maxY + padY,
    }
  }, [planItems])

  const fitTransform = React.useMemo<ViewportTransform>(
    () =>
      fitBoundsToViewport(bounds, PLAN_CANVAS_SIZE, PLAN_VIEWPORT_OPTIONS),
    [bounds]
  )
  const planTransform = React.useMemo<ViewportTransform>(
    () =>
      viewportHasPlanTransform
        ? {
            scale: viewportZoom,
            translateX: viewportPanX,
            translateY: viewportPanY,
          }
        : fitTransform,
    [fitTransform, viewportHasPlanTransform, viewportPanX, viewportPanY, viewportZoom]
  )

  React.useEffect(() => {
    if (!viewportHasPlanTransform) {
      setViewportPlanTransform(fitTransform)
    }
  }, [fitTransform, setViewportPlanTransform, viewportHasPlanTransform])

  const toScreen = React.useCallback(
    (point: [number, number, number] | [number, number]) => {
      return projectViewportPoint(planTransform, {
        x: Number(point[0] ?? 0),
        y: Number(point[1] ?? 0),
      })
    },
    [planTransform]
  )

  const fromScreen = React.useCallback(
    (point: { x: number; y: number }, fallbackZ = 0): [number, number, number] => {
      const world = unprojectViewportPoint(planTransform, point)
      return [
        snapValue(world.x),
        snapValue(world.y),
        snapValue(fallbackZ, 0.1),
      ]
    },
    [planTransform]
  )

  const findNearestItem = React.useCallback(
    (point: { x: number; y: number }) => {
      return (
        planItems
          .map((item) => {
            const center = toScreen(item.center)
            return {
              item,
              distance: Math.hypot(center.x - point.x, center.y - point.y),
            }
          })
          .sort((left, right) => left.distance - right.distance)
          .find((candidate) => candidate.distance <= 52)?.item ?? null
      )
    },
    [planItems, toScreen]
  )

  const showClickFeedback = React.useCallback((point: { x: number; y: number }) => {
    if (feedbackTimerRef.current) {
      clearTimeout(feedbackTimerRef.current)
    }
    setClickFeedback({ ...point, opacity: 1 })
    feedbackTimerRef.current = window.setTimeout(() => {
      setClickFeedback((current) => (current ? { ...current, opacity: 0 } : null))
    }, 260)
  }, [])

  const gridLines = React.useMemo(() => {
    const lines: React.ReactNode[] = []
    const step = 1
    const startX = Math.floor(bounds.minX / step) * step
    const endX = Math.ceil(bounds.maxX / step) * step
    const startY = Math.floor(bounds.minY / step) * step
    const endY = Math.ceil(bounds.maxY / step) * step
    for (let x = startX; x <= endX; x += step) {
      const screen = toScreen([x, 0])
      lines.push(
        <line
          key={`x-${x}`}
          x1={screen.x}
          y1={0}
          x2={screen.x}
          y2={PLAN_CANVAS_SIZE.height}
          stroke={Math.abs(x) < 0.001 ? '#94a3b8' : '#dbe3ef'}
          strokeWidth={Math.abs(x) < 0.001 ? 1.4 : 0.8}
        />
      )
    }
    for (let y = startY; y <= endY; y += step) {
      const screen = toScreen([0, y])
      lines.push(
        <line
          key={`y-${y}`}
          x1={0}
          y1={screen.y}
          x2={PLAN_CANVAS_SIZE.width}
          y2={screen.y}
          stroke={Math.abs(y) < 0.001 ? '#94a3b8' : '#dbe3ef'}
          strokeWidth={Math.abs(y) < 0.001 ? 1.4 : 0.8}
        />
      )
    }
    return lines
  }, [bounds, toScreen])

  const insertionPreview = React.useMemo(() => {
    const item = props.insertionPreviewItem
    if (!item || !insertionPreviewPoint) {
      return null
    }
    const name = String(item.name || item.item_id || item.id || 'Item demo')
    const width = Number((item as any).default_parameters?.width ?? (item as any).dimensions?.width ?? 1.6)
    const depth = Number((item as any).default_parameters?.depth ?? (item as any).dimensions?.depth ?? 0.9)
    const previewElement = {
      type: item.discipline === 'naiade' ? 'pool' : 'furniture',
      properties: { display_name: name },
    }
    const tone = planElementTone(previewElement)
    return {
      name,
      tone,
      width: Math.max(28, Math.max(0.7, width) * planTransform.scale),
      depth: Math.max(28, Math.max(0.7, depth) * planTransform.scale),
    }
  }, [insertionPreviewPoint, planTransform.scale, props.insertionPreviewItem])

  return (
    <div className="absolute inset-0 z-10 bg-[#f8fafc]" data-testid="plan-projection-surface">
      <div className="pointer-events-none absolute left-4 top-4 z-10 rounded-lg border border-slate-200 bg-white/94 px-3 py-2 shadow-sm">
        <div className="text-[10px] font-semibold uppercase tracking-[0.18em] text-slate-500">2D editavel</div>
        <div className="mt-0.5 text-sm font-semibold text-slate-900">{props.title}</div>
        <div className="mt-0.5 text-xs text-slate-500">{props.activeViewLabel}</div>
      </div>
      <svg
        viewBox={`0 0 ${PLAN_CANVAS_SIZE.width} ${PLAN_CANVAS_SIZE.height}`}
        className="h-full w-full cursor-crosshair"
        data-testid="main-canvas"
        data-canvas-testid="generic-plan-canvas"
        onClick={(event) => {
          const point = eventPointInSvg(event)
          showClickFeedback(point)
          if (props.insertionPreviewItem && props.onInsertionConfirm) {
            const currentPreview = insertionPreviewPoint
            if (
              !currentPreview ||
              Math.hypot(currentPreview.x - point.x, currentPreview.y - point.y) > 48
            ) {
              setInsertionPreviewPoint(point)
              return
            }
            const z = Number(props.insertionPreviewItem.default_parameters?.position?.[2] ?? 0)
            props.onInsertionConfirm(fromScreen(point, z))
            return
          }
          const hit = findNearestItem(point)
          props.onElementSelect(hit?.element ?? null)
        }}
        onMouseMove={(event) => {
          const point = eventPointInSvg(event)
          if (props.insertionPreviewItem) {
            setInsertionPreviewPoint(point)
          }
          const hit = findNearestItem(point)
          props.onElementHover(hit?.element ?? null)
        }}
        onMouseLeave={() => {
          setInsertionPreviewPoint(null)
          props.onElementHover(null)
        }}
      >
        <rect width={PLAN_CANVAS_SIZE.width} height={PLAN_CANVAS_SIZE.height} fill="#f8fafc" />
        {gridLines}
        {planItems.map((item) => {
          const selected = String(props.selectedElementId || '') === String(item.element?.id || '')
          const hovered = String(props.hoveredElementId || '') === String(item.element?.id || '')
          const center = toScreen(item.center)
          if (item.kind === 'segment') {
            const start = toScreen(item.start)
            const end = toScreen(item.end)
            return (
              <g
                key={String(item.element?.id || planElementLabel(item.element))}
                data-testid="canvas-element"
                data-element-id={String(item.element?.id || '')}
              >
                <line
                  x1={start.x}
                  y1={start.y}
                  x2={end.x}
                  y2={end.y}
                  stroke={selected ? '#0f766e' : hovered ? '#0284c7' : item.tone.stroke}
                  strokeWidth={selected ? 9 : hovered ? 8 : 6}
                  strokeLinecap="round"
                />
                <text x={center.x + 10} y={center.y - 8} fontSize="12" fill="#334155">
                  {planElementLabel(item.element)}
                </text>
              </g>
            )
          }
          const screenWidth = Math.max(22, item.width * planTransform.scale)
          const screenDepth = Math.max(22, item.depth * planTransform.scale)
          return (
            <g
              key={String(item.element?.id || planElementLabel(item.element))}
              data-testid="canvas-element"
              data-element-id={String(item.element?.id || '')}
              transform={`translate(${center.x} ${center.y}) rotate(${-item.rotation * 180 / Math.PI})`}
            >
              <rect
                x={-screenWidth * 0.5}
                y={-screenDepth * 0.5}
                width={screenWidth}
                height={screenDepth}
                rx={6}
                fill={item.tone.fill}
                stroke={selected ? '#0f766e' : hovered ? '#0284c7' : item.tone.stroke}
                strokeWidth={selected ? 3 : hovered ? 2.4 : 1.6}
              />
              <text x={0} y={4} textAnchor="middle" fontSize="11" fill="#0f172a">
                {planElementLabel(item.element).slice(0, 18)}
              </text>
            </g>
          )
        })}
        {insertionPreview && insertionPreviewPoint ? (
          <g
            data-testid="canvas-insertion-preview"
            transform={`translate(${insertionPreviewPoint.x} ${insertionPreviewPoint.y})`}
            opacity={0.86}
          >
            <rect
              x={-insertionPreview.width * 0.5}
              y={-insertionPreview.depth * 0.5}
              width={insertionPreview.width}
              height={insertionPreview.depth}
              rx={7}
              fill={insertionPreview.tone.fill}
              stroke={insertionPreview.tone.stroke}
              strokeWidth={2}
              strokeDasharray="7 5"
            />
            <line x1={-12} y1={0} x2={12} y2={0} stroke={insertionPreview.tone.stroke} strokeWidth={1.8} />
            <line x1={0} y1={-12} x2={0} y2={12} stroke={insertionPreview.tone.stroke} strokeWidth={1.8} />
            <text x={0} y={-insertionPreview.depth * 0.5 - 8} textAnchor="middle" fontSize="11" fill="#0f172a">
              Preview: {insertionPreview.name.slice(0, 24)}
            </text>
          </g>
        ) : null}
        {clickFeedback ? (
          <g opacity={clickFeedback.opacity}>
            <circle cx={clickFeedback.x} cy={clickFeedback.y} r={10} fill="none" stroke="#06b6d4" strokeWidth={2.5} />
            <circle cx={clickFeedback.x} cy={clickFeedback.y} r={4} fill="#06b6d4" opacity={0.55} />
          </g>
        ) : null}
      </svg>
    </div>
  )
}

function firstActionResultLabel(moduleId: string, title: string): string {
  const normalized = String(moduleId || '').toLowerCase()
  if (normalized === 'vesta') return 'primeira parede visivel no canvas'
  if (normalized === 'structural') return 'base estrutural visivel no viewer'
  if (normalized === 'electrical') return 'circuito ou ponto ativo com leitura tecnica'
  if (normalized === 'hydraulic') return 'rede inicial com scheme e fixture visiveis'
  if (normalized === 'interior') return 'layout com mobiliario e circulacao legiveis'
  if (normalized === 'topos') return 'contexto do sitio visivel para implantacao'
  if (normalized === 'naiade') return 'bacia ou deck inicial no ambiente outdoor'
  if (normalized === 'stadium') return 'zona esportiva inicial com suporte visivel'
  if (normalized === 'flora') return 'paisagismo inicial visivel no terreno'
  if (normalized === 'apolo') return 'painel ou string inicial visivel na cobertura'
  return `primeiro resultado util em ${title}`
}

function sceneScaleOf(element: any): [number, number, number] {
  const scale = Array.isArray(element?.geometry?.scale) ? element.geometry.scale : [1, 1, 1]
  return [
    Number(scale[0] ?? 1),
    Number(scale[1] ?? 1),
    Number(scale[2] ?? 1),
  ]
}

function sceneRotationZOf(element: any): number {
  const rotation = Array.isArray(element?.geometry?.rotation) ? element.geometry.rotation : [0, 0, 0]
  return Number(rotation[2] ?? 0)
}

function segmentEndpointsOf(element: any): { start: [number, number, number]; end: [number, number, number]; startKey: string; endKey: string } | null {
  const source = element?.properties && typeof element.properties === 'object' ? element.properties : element
  if (
    Number.isFinite(Number(source?.x1)) &&
    Number.isFinite(Number(source?.y1)) &&
    Number.isFinite(Number(source?.x2)) &&
    Number.isFinite(Number(source?.y2))
  ) {
    return {
      start: [Number(source.x1), Number(source.y1), 0],
      end: [Number(source.x2), Number(source.y2), 0],
      startKey: 'wall_xy_start',
      endKey: 'wall_xy_end',
    }
  }
  if (Array.isArray(source?.start) && Array.isArray(source?.end)) {
    return {
      start: [Number(source.start[0] ?? 0), Number(source.start[1] ?? 0), Number(source.start[2] ?? 0)],
      end: [Number(source.end[0] ?? 0), Number(source.end[1] ?? 0), Number(source.end[2] ?? 0)],
      startKey: 'start',
      endKey: 'end',
    }
  }
  if (Array.isArray(source?.path_start) && Array.isArray(source?.path_end)) {
    return {
      start: [Number(source.path_start[0] ?? 0), Number(source.path_start[1] ?? 0), Number(source.path_start[2] ?? 0)],
      end: [Number(source.path_end[0] ?? 0), Number(source.path_end[1] ?? 0), Number(source.path_end[2] ?? 0)],
      startKey: 'path_start',
      endKey: 'path_end',
    }
  }
  return null
}

function nearestSceneReference(elements: any[], selectedElementId: string | null, position: [number, number, number]): any | null {
  let bestElement: any | null = null
  let bestDistance = Number.POSITIVE_INFINITY

  elements.forEach((element) => {
    if (!element || String(element.id || '') === String(selectedElementId || '')) {
      return
    }
    const candidate = scenePositionOf(element)
    const distance = Math.hypot(candidate[0] - position[0], candidate[1] - position[1], candidate[2] - position[2])
    if (distance < bestDistance) {
      bestDistance = distance
      bestElement = element
    }
  })

  return bestElement
}

function countAuthoringSceneElements(elements: any[], moduleId: string): number {
  if (moduleId !== 'vesta') {
    return elements.length
  }

  return elements.filter((element) => {
    const type = String(element?.type || '').toLowerCase()
    const layer = String(element?.layer || element?.properties?.layer || '').toLowerCase()
    return !['grid-line', 'guide', 'zone'].includes(type) && !['vesta-grids', 'vesta-guides', 'vesta-rooms'].includes(layer)
  }).length
}

function isEditableTarget(target: EventTarget | null): boolean {
  if (!(target instanceof HTMLElement)) {
    return false
  }
  const tagName = target.tagName.toLowerCase()
  return target.isContentEditable || tagName === 'input' || tagName === 'textarea' || tagName === 'select'
}

function appendEndpointSegment(endpoint: string, segment: string): string {
  const [path, query] = endpoint.split('?')
  const nextPath = `${path.replace(/\/$/, '')}/${encodeURIComponent(segment)}`
  return query ? `${nextPath}?${query}` : nextPath
}

function distancePointToSegment2d(
  point: [number, number, number],
  start: [number, number, number],
  end: [number, number, number]
): number {
  const vx = end[0] - start[0]
  const vy = end[1] - start[1]
  const wx = point[0] - start[0]
  const wy = point[1] - start[1]
  const segmentLengthSq = vx * vx + vy * vy || 1
  const t = Math.max(0, Math.min(1, (wx * vx + wy * vy) / segmentLengthSq))
  const px = start[0] + t * vx
  const py = start[1] + t * vy
  return Math.hypot(point[0] - px, point[1] - py)
}

function projectPointOnSegment2d(
  point: [number, number, number],
  start: [number, number, number],
  end: [number, number, number]
): { offset: number; length: number } {
  const vx = end[0] - start[0]
  const vy = end[1] - start[1]
  const length = Math.hypot(vx, vy) || 1
  const t = Math.max(0, Math.min(1, ((point[0] - start[0]) * vx + (point[1] - start[1]) * vy) / (length * length)))
  return {
    offset: Number((length * t).toFixed(3)),
    length: Number(length.toFixed(3)),
  }
}

function catalogKindForVesta(item: CatalogItem): string | null {
  const blob = [
    item.category,
    item.proxy_type,
    item.family_type,
    item.name,
    item.technical_name,
  ]
    .map((value) => String(value || '').toLowerCase())
    .join(' ')

  if (blob.includes('wall') || blob.includes('parede')) return 'walls'
  if (blob.includes('door') || blob.includes('porta')) return 'doors'
  if (blob.includes('window') || blob.includes('janela')) return 'windows'
  if (blob.includes('slab') || blob.includes('laje')) return 'slabs'
  if (blob.includes('ceiling') || blob.includes('forro')) return 'ceilings'
  if (blob.includes('roof') || blob.includes('telhado') || blob.includes('cobertura')) return 'roofs'
  if (blob.includes('stair') || blob.includes('escada')) return 'stairs'
  if (blob.includes('ramp') || blob.includes('rampa')) return 'ramps'
  return null
}

function resolveVestaHostWall(
  sceneElements: any[],
  selectedViewerElement: any | null,
  position: [number, number, number]
): any | null {
  const selectedSegment = segmentEndpointsOf(selectedViewerElement)
  if (selectedSegment) {
    const selectedType = String(selectedViewerElement?.type || selectedViewerElement?.properties?.type || '').toLowerCase()
    if (selectedType === 'wall' || selectedType === 'walls') {
      return selectedViewerElement
    }
  }

  const selectedHostId = String(
    selectedViewerElement?.properties?.wall_id ||
      selectedViewerElement?.properties?.host_id ||
      selectedViewerElement?.wall_id ||
      selectedViewerElement?.host_id ||
      ''
  ).trim()
  if (selectedHostId) {
    const hostMatch = sceneElements.find((element) => String(element?.id || '') === selectedHostId)
    if (hostMatch) {
      return hostMatch
    }
  }

  let bestWall: any | null = null
  let bestDistance = Number.POSITIVE_INFINITY
  sceneElements.forEach((element) => {
    const segment = segmentEndpointsOf(element)
    if (!segment) {
      return
    }
    const type = String(element?.type || element?.properties?.type || '').toLowerCase()
    if (type !== 'wall' && type !== 'walls') {
      return
    }
    const distance = distancePointToSegment2d(position, segment.start, segment.end)
    if (distance < bestDistance) {
      bestDistance = distance
      bestWall = element
    }
  })
  return bestDistance <= 1.5 ? bestWall : null
}

export function buildVestaCatalogPlacement(
  item: CatalogItem,
  position: [number, number, number],
  sceneElements: any[],
  selectedViewerElement: any | null
): { endpoint: string; payload: Record<string, unknown> } | null {
  const params = item.default_parameters ?? {}
  const catalog = buildCatalogSnapshotReference(item)
  const kind = catalogKindForVesta(item)
  const itemIdSuffix = Date.now().toString(36).toUpperCase()

  if (kind === 'walls') {
    const wallLength = Number(params.length_m ?? item.dimensions?.width ?? 4)
    const halfLength = Math.max(0.6, wallLength * 0.5)
    return {
      endpoint: '/vesta/walls',
      payload: {
        id: `W_${itemIdSuffix}`,
        level_id: normalizeBimLevelId(params.level_id || 'level_0'),
        x1: Number((position[0] - halfLength).toFixed(3)),
        y1: Number(position[1].toFixed(3)),
        x2: Number((position[0] + halfLength).toFixed(3)),
        y2: Number(position[1].toFixed(3)),
        height_m: Number(params.height_m ?? item.dimensions?.height ?? 2.8),
        thickness_m: Number(params.thickness_m ?? item.dimensions?.depth ?? 0.15),
        material: String(params.material || item.material_profile?.label || 'Concrete Block'),
        catalog,
      },
    }
  }

  if (kind === 'doors' || kind === 'windows') {
    const hostWall = resolveVestaHostWall(sceneElements, selectedViewerElement, position)
    if (!hostWall) {
      throw new Error('Selecione uma parede ou aproxime a insercao de uma parede para posicionar a abertura.')
    }
    const segment = segmentEndpointsOf(hostWall)
    if (!segment) {
      throw new Error('A parede selecionada nao pode receber aberturas neste momento.')
    }
    const projection = projectPointOnSegment2d(position, segment.start, segment.end)
    const wallId = String(hostWall?.properties?.id || hostWall?.id || '')
    const defaultWidth = kind === 'doors' ? 0.9 : 1.2
    const defaultHeight = kind === 'doors' ? 2.1 : 1
    return {
      endpoint: kind === 'doors' ? '/vesta/doors' : '/vesta/windows',
      payload: {
        id: `${kind === 'doors' ? 'D' : 'WIN'}_${itemIdSuffix}`,
        level_id: normalizeBimLevelId(hostWall?.properties?.level_id || hostWall?.level_id || params.level_id || 'level_0'),
        wall_id: wallId,
        host_id: wallId,
        host_type: 'wall',
        offset_m: Number(Math.max(0.15, Math.min(projection.offset, Math.max(0.15, projection.length - 0.15))).toFixed(3)),
        sill_m: Number(params.sill_m ?? (kind === 'doors' ? 0 : 1.1)),
        width_m: Number(params.width_m ?? item.dimensions?.width ?? defaultWidth),
        height_m: Number(params.height_m ?? item.dimensions?.height ?? defaultHeight),
        thickness_m: Number(params.thickness_m ?? 0.04),
        frame_m: Number(params.frame_m ?? 0.06),
        material: String(params.material || (kind === 'doors' ? 'Wood' : 'Aluminum')),
        catalog,
      },
    }
  }

  if (kind === 'slabs') {
    const width = Number(params.width_m ?? item.dimensions?.width ?? 6)
    const depth = Number(params.depth_m ?? item.dimensions?.depth ?? 4)
    return {
      endpoint: '/vesta/slabs',
      payload: {
        id: `SLAB_${itemIdSuffix}`,
        level_id: normalizeBimLevelId(params.level_id || 'level_0'),
        polygon: [
          [position[0] - width * 0.5, position[1] - depth * 0.5],
          [position[0] + width * 0.5, position[1] - depth * 0.5],
          [position[0] + width * 0.5, position[1] + depth * 0.5],
          [position[0] - width * 0.5, position[1] + depth * 0.5],
        ],
        thickness_m: Number(params.thickness_m ?? item.dimensions?.height ?? 0.12),
        material: String(params.material || 'Concrete'),
        catalog,
      },
    }
  }

  if (kind === 'ceilings') {
    const width = Number(params.width_m ?? item.dimensions?.width ?? 6)
    const depth = Number(params.depth_m ?? item.dimensions?.depth ?? 4)
    return {
      endpoint: '/vesta/ceilings',
      payload: {
        id: `CEIL_${itemIdSuffix}`,
        level_id: normalizeBimLevelId(params.level_id || 'level_0'),
        polygon: [
          [position[0] - width * 0.5, position[1] - depth * 0.5],
          [position[0] + width * 0.5, position[1] - depth * 0.5],
          [position[0] + width * 0.5, position[1] + depth * 0.5],
          [position[0] - width * 0.5, position[1] + depth * 0.5],
        ],
        height_m: Number(params.height_m ?? item.dimensions?.height ?? 2.8),
        thickness_m: Number(params.thickness_m ?? 0.04),
        material: String(params.material || 'Gypsum'),
        catalog,
      },
    }
  }

  if (kind === 'roofs') {
    const width = Number(params.width_m ?? item.dimensions?.width ?? 6)
    const depth = Number(params.depth_m ?? item.dimensions?.depth ?? 4)
    return {
      endpoint: '/vesta/roofs',
      payload: {
        id: `ROOF_${itemIdSuffix}`,
        level_id: normalizeBimLevelId(params.level_id || 'level_0'),
        footprint: [
          [position[0] - width * 0.5, position[1] - depth * 0.5],
          [position[0] + width * 0.5, position[1] - depth * 0.5],
          [position[0] + width * 0.5, position[1] + depth * 0.5],
          [position[0] - width * 0.5, position[1] + depth * 0.5],
        ],
        height_m: Number(params.height_m ?? item.dimensions?.height ?? 1.2),
        slope_ratio: Number(params.slope_ratio ?? 0.15),
        ridge_axis: String(params.ridge_axis || 'x'),
        height_offset_m: Number(params.height_offset_m ?? 0),
        eave_overhang_m: Number(params.eave_overhang_m ?? 0.2),
        thickness_m: Number(params.thickness_m ?? 0.08),
        material: String(params.material || 'Ceramic Tile'),
        catalog,
      },
    }
  }

  if (kind === 'stairs') {
    return {
      endpoint: '/vesta/stairs',
      payload: {
        id: `STAIR_${itemIdSuffix}`,
        base_level_id: normalizeBimLevelId(params.base_level_id || 'level_0'),
        top_level_id: normalizeBimLevelId(params.top_level_id || 'level_1'),
        location_xy: [position[0], position[1]],
        width_m: Number(params.width_m ?? item.dimensions?.width ?? 1.2),
        steps: Number(params.steps ?? 16),
        riser_m: Number(params.riser_m ?? 0.175),
        tread_m: Number(params.tread_m ?? 0.28),
        rotation_deg: Number(params.rotation_deg ?? 0),
        material: String(params.material || 'Concrete'),
        catalog,
      },
    }
  }

  if (kind === 'ramps') {
    const run = Number(params.run_m ?? item.dimensions?.width ?? 4)
    return {
      endpoint: '/vesta/ramps',
      payload: {
        id: `RAMP_${itemIdSuffix}`,
        base_level_id: normalizeBimLevelId(params.base_level_id || 'level_0'),
        top_level_id: normalizeBimLevelId(params.top_level_id || 'level_1'),
        path_start: [position[0] - run * 0.5, position[1]],
        path_end: [position[0] + run * 0.5, position[1]],
        width_m: Number(params.width_m ?? item.dimensions?.depth ?? 1.2),
        rise_m: Number(params.rise_m ?? 0.75),
        run_m: run,
        slope_ratio: Number(params.slope_ratio ?? 0.19),
        thickness_m: Number(params.thickness_m ?? 0.12),
        material: String(params.material || 'Concrete'),
        catalog,
      },
    }
  }

  return null
}

function mergeViewerTransformIntoItem(
  item: Record<string, any>,
  update: {
    position?: [number, number, number]
    dimensions?: [number, number, number]
    start?: [number, number, number]
    end?: [number, number, number]
    parameters?: Record<string, unknown>
  }
): Record<string, any> {
  const nextItem: Record<string, any> = { ...item }
  const segment =
    Number.isFinite(Number(nextItem.x1)) &&
    Number.isFinite(Number(nextItem.y1)) &&
    Number.isFinite(Number(nextItem.x2)) &&
    Number.isFinite(Number(nextItem.y2))
      ? { startKey: 'wall_xy_start', endKey: 'wall_xy_end' }
      : Array.isArray(nextItem.start) && Array.isArray(nextItem.end)
        ? { startKey: 'start', endKey: 'end' }
        : Array.isArray(nextItem.path_start) && Array.isArray(nextItem.path_end)
          ? { startKey: 'path_start', endKey: 'path_end' }
          : null

  if (update.start && update.end && segment) {
    if (segment.startKey === 'wall_xy_start') {
      nextItem.x1 = update.start[0]
      nextItem.y1 = update.start[1]
      nextItem.x2 = update.end[0]
      nextItem.y2 = update.end[1]
    } else {
      nextItem[segment.startKey] = update.start
      nextItem[segment.endKey] = update.end
    }
  }

  if (update.position) {
    if (Array.isArray(nextItem.position)) {
      nextItem.position = update.position
    } else if (Array.isArray(nextItem.origin)) {
      nextItem.origin = update.position
    } else {
      if ('x_m' in nextItem) nextItem.x_m = update.position[0]
      if ('y_m' in nextItem) nextItem.y_m = update.position[1]
      if ('z_m' in nextItem) nextItem.z_m = update.position[2]
      if (!('x_m' in nextItem) && !('position' in nextItem)) {
        nextItem.position = update.position
      }
    }
  }

  if (update.dimensions) {
    if (Array.isArray(nextItem.dimensions)) {
      nextItem.dimensions = update.dimensions
    }
    if (
      Number.isFinite(Number(nextItem.x1)) &&
      Number.isFinite(Number(nextItem.y1)) &&
      Number.isFinite(Number(nextItem.x2)) &&
      Number.isFinite(Number(nextItem.y2))
    ) {
      nextItem.thickness_m = update.dimensions[1] ?? nextItem.thickness_m
      nextItem.height_m = update.dimensions[2] ?? nextItem.height_m
    }
    if ('width_m' in nextItem) nextItem.width_m = update.dimensions[0]
    if ('depth_m' in nextItem) nextItem.depth_m = update.dimensions[1] ?? update.dimensions[0]
    if ('thickness_m' in nextItem) nextItem.thickness_m = update.dimensions[1] ?? update.dimensions[0]
    if ('height_m' in nextItem) nextItem.height_m = update.dimensions[2] ?? update.dimensions[0]
    if ('diameter_mm' in nextItem) {
      nextItem.diameter_mm = Math.max(16, Number((update.dimensions[1] ?? update.dimensions[0]) * 1000))
    }
  }

  Object.entries(update.parameters ?? {}).forEach(([key, value]) => {
    nextItem[key] = value
  })

  return nextItem
}

function toNumberOr<T>(value: unknown, fallback: T): number | T {
  const numeric = Number(value)
  return Number.isFinite(numeric) ? numeric : fallback
}

function buildAuthoringUpdateRequest(
  resourceKey: string,
  item: Record<string, any>,
  update: RevisionElementUpdatePayload,
  options: { applySnapping?: boolean } = {}
): { method: 'post' | 'put'; endpoint: string; payload: Record<string, unknown> } | null {
  const normalizedUpdate = {
    position:
      Array.isArray(update.position) && update.position.length >= 3
        ? [Number(update.position[0] ?? 0), Number(update.position[1] ?? 0), Number(update.position[2] ?? 0)] as [
            number,
            number,
            number,
          ]
        : undefined,
    dimensions:
      Array.isArray(update.dimensions) && update.dimensions.length >= 3
        ? [
            Number(update.dimensions[0] ?? 0),
            Number(update.dimensions[1] ?? 0),
            Number(update.dimensions[2] ?? 0),
          ] as [number, number, number]
        : undefined,
    start:
      Array.isArray(update.start) && update.start.length >= 3
        ? [Number(update.start[0] ?? 0), Number(update.start[1] ?? 0), Number(update.start[2] ?? 0)] as [
            number,
            number,
            number,
          ]
        : undefined,
    end:
      Array.isArray(update.end) && update.end.length >= 3
        ? [Number(update.end[0] ?? 0), Number(update.end[1] ?? 0), Number(update.end[2] ?? 0)] as [
            number,
            number,
            number,
          ]
        : undefined,
    parameters: update.parameters,
  }
  const merged = mergeViewerTransformIntoItem(item, normalizedUpdate)
  const itemId = String(item?.id || update.element_id || '').trim()
  if (!itemId) {
    return null
  }

  if (resourceKey === 'walls') {
    const start = update.start ?? [toNumberOr(merged.x1, 0), toNumberOr(merged.y1, 0), 0]
    const end = update.end ?? [toNumberOr(merged.x2, 0), toNumberOr(merged.y2, 0), 0]
    return {
      method: 'post',
      endpoint: '/vesta/walls/update',
      payload: {
        id: itemId,
        x1: toNumberOr(start[0], 0),
        y1: toNumberOr(start[1], 0),
        x2: toNumberOr(end[0], 0),
        y2: toNumberOr(end[1], 0),
        level_id: normalizeBimLevelId(merged.level_id ?? item.level_id ?? 'level_0'),
        height_m: toNumberOr(merged.height_m, 2.8),
        thickness_m: toNumberOr(merged.thickness_m, 0.15),
        material: String(merged.material ?? item.material ?? 'Generic'),
        apply_snapping: options.applySnapping === true,
      },
    }
  }

  if (resourceKey === 'doors') {
    return {
      method: 'put',
      endpoint: `/vesta/doors/${encodeURIComponent(itemId)}`,
      payload: {
        id: itemId,
        level_id: normalizeBimLevelId(merged.level_id ?? item.level_id ?? 'level_0'),
        wall_id: String(merged.wall_id ?? merged.host_id ?? item.wall_id ?? item.host_id ?? ''),
        host_id: String(merged.host_id ?? merged.wall_id ?? item.host_id ?? item.wall_id ?? ''),
        host_type: String(merged.host_type ?? item.host_type ?? 'wall'),
        offset_m: toNumberOr(merged.offset_m, 1),
        sill_m: toNumberOr(merged.sill_m, 0),
        width_m: toNumberOr(merged.width_m, 0.9),
        height_m: toNumberOr(merged.height_m, 2.1),
        thickness_m: toNumberOr(merged.thickness_m, 0.04),
        frame_m: toNumberOr(merged.frame_m, 0.06),
        material: String(merged.material ?? item.material ?? 'Wood'),
        sinapi_code: String(merged.sinapi_code ?? item.sinapi_code ?? ''),
      },
    }
  }

  if (resourceKey === 'windows') {
    return {
      method: 'put',
      endpoint: `/vesta/windows/${encodeURIComponent(itemId)}`,
      payload: {
        id: itemId,
        level_id: normalizeBimLevelId(merged.level_id ?? item.level_id ?? 'level_0'),
        wall_id: String(merged.wall_id ?? merged.host_id ?? item.wall_id ?? item.host_id ?? ''),
        host_id: String(merged.host_id ?? merged.wall_id ?? item.host_id ?? item.wall_id ?? ''),
        host_type: String(merged.host_type ?? item.host_type ?? 'wall'),
        offset_m: toNumberOr(merged.offset_m, 1.2),
        sill_m: toNumberOr(merged.sill_m, 1.1),
        width_m: toNumberOr(merged.width_m, 1.2),
        height_m: toNumberOr(merged.height_m, 1),
        thickness_m: toNumberOr(merged.thickness_m, 0.04),
        frame_m: toNumberOr(merged.frame_m, 0.06),
        material: String(merged.material ?? item.material ?? 'Aluminum'),
        sinapi_code: String(merged.sinapi_code ?? item.sinapi_code ?? ''),
      },
    }
  }

  if (resourceKey === 'slabs') {
    return {
      method: 'put',
      endpoint: `/vesta/slabs/${encodeURIComponent(itemId)}`,
      payload: {
        ...item,
        ...merged,
        id: itemId,
        level_id: normalizeBimLevelId(merged.level_id ?? item.level_id ?? 'level_0'),
        polygon: Array.isArray(merged.polygon) ? merged.polygon : item.polygon,
        thickness_m: toNumberOr(merged.thickness_m, 0.12),
        material: String(merged.material ?? item.material ?? 'Concrete'),
      },
    }
  }

  if (resourceKey === 'ceilings') {
    return {
      method: 'put',
      endpoint: `/vesta/ceilings/${encodeURIComponent(itemId)}`,
      payload: {
        ...item,
        ...merged,
        id: itemId,
        level_id: normalizeBimLevelId(merged.level_id ?? item.level_id ?? 'level_0'),
        polygon: Array.isArray(merged.polygon) ? merged.polygon : item.polygon,
        height_m: toNumberOr(merged.height_m, 2.8),
        thickness_m: toNumberOr(merged.thickness_m, 0.04),
        material: String(merged.material ?? item.material ?? 'Gypsum'),
      },
    }
  }

  if (resourceKey === 'roofs') {
    return {
      method: 'put',
      endpoint: `/vesta/roofs/${encodeURIComponent(itemId)}`,
      payload: {
        ...item,
        ...merged,
        id: itemId,
        level_id: normalizeBimLevelId(merged.level_id ?? item.level_id ?? 'level_0'),
        footprint: Array.isArray(merged.footprint) ? merged.footprint : item.footprint,
        height_m: toNumberOr(merged.height_m, 1.2),
        slope_ratio: toNumberOr(merged.slope_ratio, 0.15),
        height_offset_m: toNumberOr(merged.height_offset_m, 0),
        ridge_axis: String(merged.ridge_axis ?? item.ridge_axis ?? 'x'),
        eave_overhang_m: toNumberOr(merged.eave_overhang_m, 0),
        thickness_m: toNumberOr(merged.thickness_m, 0.08),
        material: String(merged.material ?? item.material ?? 'Ceramic Tile'),
      },
    }
  }

  if (resourceKey === 'stairs') {
    return {
      method: 'put',
      endpoint: `/vesta/stairs/${encodeURIComponent(itemId)}`,
      payload: {
        ...item,
        ...merged,
        id: itemId,
        base_level_id: normalizeBimLevelId(merged.base_level_id ?? item.base_level_id ?? 'level_0'),
        top_level_id: normalizeBimLevelId(merged.top_level_id ?? item.top_level_id ?? 'level_1'),
        location_xy: Array.isArray(merged.location_xy) ? merged.location_xy : item.location_xy,
        width_m: toNumberOr(merged.width_m, 1.2),
        riser_m: toNumberOr(merged.riser_m, 0.175),
        tread_m: toNumberOr(merged.tread_m, 0.28),
        steps: toNumberOr(merged.steps, 16),
        rotation_deg: toNumberOr(merged.rotation_deg, 0),
        material: String(merged.material ?? item.material ?? 'Concrete'),
      },
    }
  }

  if (resourceKey === 'ramps') {
    return {
      method: 'put',
      endpoint: `/vesta/ramps/${encodeURIComponent(itemId)}`,
      payload: {
        ...item,
        ...merged,
        id: itemId,
        base_level_id: normalizeBimLevelId(merged.base_level_id ?? item.base_level_id ?? 'level_0'),
        top_level_id: String(merged.top_level_id ?? item.top_level_id ?? ''),
        path_start: Array.isArray(merged.path_start) ? merged.path_start.slice(0, 2) : item.path_start,
        path_end: Array.isArray(merged.path_end) ? merged.path_end.slice(0, 2) : item.path_end,
        width_m: toNumberOr(merged.width_m, 1.2),
        rise_m: toNumberOr(merged.rise_m, 0.75),
        run_m: toNumberOr(merged.run_m, 4),
        slope_ratio: toNumberOr(merged.slope_ratio, 0.15),
        thickness_m: toNumberOr(merged.thickness_m, 0.12),
        material: String(merged.material ?? item.material ?? 'Concrete'),
      },
    }
  }

  return null
}

function makeStructuralQuickItem(): CatalogItem {
  return {
    id: 'structural-column-guided',
    item_id: 'structural-column-guided',
    name: 'Pilar Estrutural',
    category: 'column',
    discipline: 'structural',
    family_type: 'guided',
    version: 'v1',
    proxy_type: 'column',
    default_parameters: {
      width_m: 0.3,
      depth_m: 0.3,
      height_m: 3,
      foundation_width_m: 1.2,
      foundation_depth_m: 1.2,
      foundation_height_m: 0.6,
      position: [0, 0, 0],
    },
    asset_representations: {},
    preview_asset: null,
    tags: ['structural', 'column', 'guided'],
    source_type: 'native',
    source_ref: 'frontend/src/modules/shared/DisciplineWorkspace.tsx',
    placeholder: true,
    generation_metadata: {
      safe_mode: true,
      guided: true,
    },
  }
}

function buildCatalogSnapshotReference(item: CatalogItem): Record<string, unknown> {
  return {
    item_id: item.item_id || item.id,
    catalog_item_id: item.catalog_item_id || item.item_id || item.id,
    family_id: item.family_id || item.family_type || item.item_id || item.id,
    name: item.name,
    category: item.category,
    discipline: item.discipline,
    family_type: item.family_type,
    version: item.version,
    source_type: item.source_type,
    source_ref: item.source_ref ?? null,
    preview_asset: item.preview_asset ?? null,
    thumbnail: item.thumbnail ?? null,
    description: item.description ?? null,
    placeholder: item.placeholder,
    marketplace_ready: item.marketplace_ready ?? false,
    lod: item.lod ?? null,
    ifc_class: item.ifc_class ?? null,
    ifc_properties: item.ifc_properties ?? {},
    ifc_compatible: item.ifc_compatible ?? false,
    sinapi_code: item.sinapi_code ?? null,
    cost_composition: item.cost_composition ?? null,
    material_profile: item.material_profile ?? null,
    manufacturer: item.manufacturer ?? null,
    product_line: item.product_line ?? null,
    performance_class: item.performance_class ?? null,
    technical_name: item.technical_name ?? null,
    technical_spec_path: item.technical_spec_path ?? null,
    dimensions: item.dimensions ?? null,
    performance_fields: item.performance_fields ?? null,
    maintenance_data: item.maintenance_data ?? null,
    abnt_norms_applicable: item.abnt_norms_applicable ?? [],
    rules_applicable: item.rules_applicable ?? [],
    tags: item.tags ?? [],
    geometry_ref: item.geometry_ref ?? null,
    asset_representations: item.asset_representations ?? {},
    generation_metadata: item.generation_metadata ?? {},
  }
}

function catalogTemplateChildren(item: CatalogItem): Array<Record<string, unknown>> {
  const metadata = item.generation_metadata && typeof item.generation_metadata === 'object' ? item.generation_metadata : {}
  return Array.isArray(metadata.template_children) ? (metadata.template_children as Array<Record<string, unknown>>) : []
}

function cloneCatalogItem(
  baseItem: CatalogItem,
  overrides: Record<string, unknown>
): CatalogItem {
  return {
    ...baseItem,
    default_parameters: {
      ...(baseItem.default_parameters ?? {}),
      ...overrides,
    },
    generation_metadata: {
      ...(baseItem.generation_metadata ?? {}),
    },
  }
}

function mapVestaLibraryItemToCatalogItem(item: LibraryCatalogItem): CatalogItem {
  const profileUrls = item.profile_urls ?? {}
  const familyId = String(item.family_id || item.technical_name || item.category || item.asset_id || 'family')
  const familyType = String(item.family_type || item.technical_name || item.category || item.asset_id || 'type')
  const familyKind = String(item.family_kind || item.category || 'library_asset')
  return {
    id: String(item.asset_id || ''),
    item_id: String(item.asset_id || ''),
    name: String(item.display_name || item.technical_name || item.asset_id || 'Vesta asset'),
    category: String(item.category || 'library'),
    discipline: String(item.discipline || 'vesta'),
    family_type: familyType,
    version: 'vesta-library',
    proxy_type: familyKind,
    default_parameters: item.default_parameters ?? {},
    asset_representations: {
      proxy_glb: profileUrls.proxy ?? null,
      full_glb: profileUrls.full ?? null,
      hero_glb: profileUrls.hero ?? null,
    },
    preview_asset: item.preview_asset ?? null,
    tags: [],
    source_type: item.source_type ?? 'vesta_library',
    placeholder: Boolean(item.placeholder),
    generation_metadata: item.generation_metadata ?? {},
    description: item.technical_name ?? null,
    thumbnail: null,
    family_id: familyId,
    catalog_item_id: String(item.asset_id || ''),
    lod: typeof item.lod === 'number' ? item.lod : null,
    ifc_class: item.ifc_class ?? null,
    ifc_properties: undefined,
    sinapi_code: item.sinapi_code ?? null,
    cost_composition: item.cost_composition ?? null,
    material_profile: item.material_profile ?? null,
    geometry_ref: null,
    ifc_compatible: Boolean(item.ifc_class),
    marketplace_ready: !item.placeholder,
    manufacturer: item.manufacturer ?? null,
    product_line: null,
    performance_class: null,
    maintenance_data: null,
    technical_name: item.technical_name ?? null,
    technical_spec_path: item.technical_spec_path ?? null,
    dimensions: item.dimensions ?? null,
    performance_fields: null,
    rules_applicable: item.rules_applicable ?? [],
    abnt_norms_applicable: item.abnt_norms_applicable ?? [],
  }
}

function mergeCatalogItems(primaryItems: CatalogItem[], extraItems: CatalogItem[]): CatalogItem[] {
  const deduped = new Map<string, CatalogItem>()
  ;[...primaryItems, ...extraItems].forEach((item) => {
    const id = String(item.id || item.item_id || '').trim()
    if (!id) {
      return
    }
    deduped.set(id, item)
  })
  return Array.from(deduped.values())
}

function catalogPreviewSource(item?: CatalogItem | null): string | null {
  if (!item) {
    return null
  }
  return resolveCatalogPreviewImageSrc(item)
}

function catalogItemMatchesResource(item: CatalogItem, resourceKey: string): boolean {
  const normalizedResourceKey = String(resourceKey || '').toLowerCase()
  const category = String(item.category || '').toLowerCase()
  const proxyType = String(item.proxy_type || '').toLowerCase()
  const familyType = String(item.family_type || '').toLowerCase()
  const blob = [category, proxyType, familyType, String(item.name || '').toLowerCase()].join(' ')

  if (normalizedResourceKey === 'walls') return blob.includes('wall') || blob.includes('parede')
  if (normalizedResourceKey === 'doors') return blob.includes('door') || blob.includes('porta')
  if (normalizedResourceKey === 'windows') return blob.includes('window') || blob.includes('janela')
  if (normalizedResourceKey === 'roofs') return blob.includes('roof') || blob.includes('telhado')
  if (normalizedResourceKey === 'slabs') return blob.includes('slab') || blob.includes('laje')
  if (normalizedResourceKey === 'circuits') return blob.includes('circuit') || blob.includes('quadro')
  if (normalizedResourceKey === 'points') return blob.includes('outlet') || blob.includes('light') || blob.includes('tomada') || blob.includes('luminaria')
  if (normalizedResourceKey === 'conduits') return blob.includes('conduit') || blob.includes('eletroduto')
  if (normalizedResourceKey === 'networks') return blob.includes('network') || blob.includes('pipe') || blob.includes('fixture') || blob.includes('hidraulic')
  if (normalizedResourceKey === 'analyses') return blob.includes('column') || blob.includes('beam') || blob.includes('foundation') || blob.includes('pilar') || blob.includes('viga')
  if (normalizedResourceKey === 'layouts') return blob.includes('layout') || blob.includes('furniture') || blob.includes('movel') || blob.includes('cabinet')
  return blob.includes(normalizedResourceKey)
}

function catalogItemBelongsToDiscipline(item: CatalogItem, discipline: string): boolean {
  const itemDiscipline = String(item.discipline || '').toLowerCase()
  const target = String(discipline || '').toLowerCase()
  if (!target || itemDiscipline === target) {
    return true
  }
  return (
    (target === 'interior' && itemDiscipline === 'lares') ||
    (target === 'lares' && itemDiscipline === 'interior') ||
    (target === 'electrical' && itemDiscipline === 'jupiter') ||
    (target === 'hydraulic' && itemDiscipline === 'netuno') ||
    (target === 'structural' && itemDiscipline === 'vulcano')
  )
}

function formatCatalogFamilyLabel(value: string): string {
  return String(value || '')
    .split(/[_-]+/)
    .filter(Boolean)
    .map((chunk) => chunk.charAt(0).toUpperCase() + chunk.slice(1))
    .join(' ')
}

function buildCatalogPlacement(
  moduleContext: string,
  projectId: string,
  revisionId: string,
  item: CatalogItem,
  position: [number, number, number],
  options: {
    sceneElements?: any[]
    selectedViewerElement?: any | null
  } = {}
): { endpoint: string; payload: Record<string, unknown> } {
  const params = item.default_parameters ?? {}
  const normalizedDiscipline = String(item.discipline || '').toLowerCase()
  const normalizedCategory = String(item.category || '').toLowerCase()
  const activeModule = String(moduleContext || '').toLowerCase()
  const catalog = buildCatalogSnapshotReference(item)
  const catalogBlob = [
    item.category,
    item.name,
    item.family_id,
    item.family_type,
    item.proxy_type,
    item.technical_name,
    ...(Array.isArray(item.tags) ? item.tags : []),
  ]
    .map((value) => String(value || '').toLowerCase())
    .join(' ')

  if (activeModule === 'vesta') {
    const vestaPlacement = buildVestaCatalogPlacement(
      item,
      position,
      Array.isArray(options.sceneElements) ? options.sceneElements : [],
      options.selectedViewerElement ?? null
    )
    if (vestaPlacement) {
      return vestaPlacement
    }
    throw new Error('O item selecionado nao e compativel com o fluxo atual do Vesta.')
  }

  if (activeModule === 'flora' || normalizedDiscipline === 'flora') {
    if (normalizedCategory === 'vegetation') {
      return {
        endpoint: '/flora/plants',
        payload: {
          id: `PLANT_${Date.now().toString(36).toUpperCase()}`,
          species: String(params.species || item.family_type || item.name),
          position,
          height: Number(params.height ?? item.dimensions?.height ?? 4.5),
          canopy_radius: Number(params.canopy_radius ?? item.dimensions?.width ?? 1.8) * 0.5,
          zone_id: String(params.zone_id || 'PLANTING_01'),
          species_group: String(params.species_group || 'paisagismo_brasileiro'),
          biome: typeof params.biome === 'string' ? params.biome : undefined,
          maintenance_hint: typeof params.maintenance_hint === 'string' ? params.maintenance_hint : undefined,
          shading_hint: typeof params.shading_hint === 'string' ? params.shading_hint : undefined,
          sinapi_code: item.sinapi_code ?? undefined,
          catalog,
        },
      }
    }

    if (['bench', 'planter', 'streetlight', 'signage', 'street_furniture'].includes(normalizedCategory)) {
      return {
        endpoint: '/flora/furniture',
        payload: {
          id: `FURN_${Date.now().toString(36).toUpperCase()}`,
          type: String(params.furniture_type || item.family_type || normalizedCategory || 'outdoor_furniture'),
          position,
          width_m: Number(params.width_m ?? item.dimensions?.width ?? 1.4),
          depth_m: Number(params.depth_m ?? item.dimensions?.depth ?? 0.8),
          height_m: Number(params.height_m ?? item.dimensions?.height ?? 1.0),
          rotation_deg: Number(params.rotation_deg ?? 0),
          zone_id: typeof params.zone_id === 'string' ? params.zone_id : 'FURNITURE_01',
          group_id: typeof params.group_id === 'string' ? params.group_id : 'OUTDOOR_SET_01',
          maintenance_hint: typeof params.maintenance_hint === 'string' ? params.maintenance_hint : undefined,
          sinapi_code: item.sinapi_code ?? undefined,
          catalog,
        },
      }
    }

    return {
      endpoint: '/flora/hardscape',
      payload: {
        id: `HARD_${Date.now().toString(36).toUpperCase()}`,
        type: String(params.hardscape_family || item.family_type || normalizedCategory || 'hardscape'),
        position,
        width_m: Number(params.width_m ?? item.dimensions?.width ?? 2.4),
        depth_m: Number(params.depth_m ?? item.dimensions?.depth ?? 2.4),
        height_m: Number(params.height_m ?? item.dimensions?.height ?? item.dimensions?.thickness ?? 0.12),
        rotation_deg: Number(params.rotation_deg ?? 0),
        zone_id: typeof params.zone_id === 'string' ? params.zone_id : 'HARDSCAPE_01',
        group_id: typeof params.group_id === 'string' ? params.group_id : 'OUTDOOR_SET_01',
        align_to_terrain: Boolean(params.align_to_terrain ?? true),
        maintenance_hint: typeof params.maintenance_hint === 'string' ? params.maintenance_hint : undefined,
        permeability_hint: typeof params.permeability_hint === 'string' ? params.permeability_hint : undefined,
        shading_hint: typeof params.shading_hint === 'string' ? params.shading_hint : undefined,
        sinapi_code: item.sinapi_code ?? undefined,
        catalog,
      },
    }
  }

  if (activeModule === 'naiade' || normalizedDiscipline === 'naiade') {
    const isPoolCatalogItem =
      normalizedCategory === 'pool' ||
      catalogBlob.includes('pool') ||
      catalogBlob.includes('piscina')
    const isSpaCatalogItem = normalizedCategory === 'spa' || catalogBlob.includes('spa')

    if (isPoolCatalogItem) {
      return {
        endpoint: '/naiade/pools',
        payload: {
          id: `POOL_${Date.now().toString(36).toUpperCase()}`,
          level_id: 'level_0',
          position,
          length_m: Number(params.length_m ?? item.dimensions?.width ?? 8),
          width_m: Number(params.width_m ?? item.dimensions?.depth ?? 3),
          depth_m: Number(params.depth_m ?? item.dimensions?.height ?? 1.4),
          pool_type: String(params.pool_type || item.family_type || 'rectangular_pool'),
          deck_integration: typeof params.deck_integration === 'string' ? params.deck_integration : undefined,
          waterproofing_hint: typeof params.waterproofing_hint === 'string' ? params.waterproofing_hint : undefined,
          water_leisure_zone: typeof params.water_leisure_zone === 'string' ? params.water_leisure_zone : undefined,
          maintenance_hint: typeof params.maintenance_hint === 'string' ? params.maintenance_hint : undefined,
          rotation_deg: Number(params.rotation_deg ?? 0),
          saturno_category: 'pools',
          catalog,
        },
      }
    }

    if (isSpaCatalogItem) {
      return {
        endpoint: '/naiade/spas',
        payload: {
          id: `SPA_${Date.now().toString(36).toUpperCase()}`,
          level_id: 'level_0',
          position,
          diameter_m: Number(params.diameter_m ?? item.dimensions?.width ?? 2.4),
          depth_m: Number(params.depth_m ?? item.dimensions?.height ?? 0.9),
          seats: Number(params.seats ?? 6),
          spa_type: String(params.spa_type || item.family_type || 'heated_spa'),
          deck_integration: typeof params.deck_integration === 'string' ? params.deck_integration : undefined,
          waterproofing_hint: typeof params.waterproofing_hint === 'string' ? params.waterproofing_hint : undefined,
          water_leisure_zone: typeof params.water_leisure_zone === 'string' ? params.water_leisure_zone : undefined,
          maintenance_hint: typeof params.maintenance_hint === 'string' ? params.maintenance_hint : undefined,
          rotation_deg: Number(params.rotation_deg ?? 0),
          saturno_category: 'spa',
          catalog,
        },
      }
    }

    return {
      endpoint: '/naiade/water-features',
      payload: {
        id: `WF_${Date.now().toString(36).toUpperCase()}`,
        level_id: 'level_0',
        position,
        length_m: Number(params.length_m ?? item.dimensions?.width ?? 4.8),
        width_m: Number(params.width_m ?? item.dimensions?.depth ?? 3.2),
        depth_m: Number(params.depth_m ?? item.dimensions?.height ?? 0.5),
        kind: String(params.kind || item.family_type || normalizedCategory || 'water_feature'),
        deck_integration: typeof params.deck_integration === 'string' ? params.deck_integration : undefined,
        waterproofing_hint: typeof params.waterproofing_hint === 'string' ? params.waterproofing_hint : undefined,
        landscape_role: typeof params.landscape_role === 'string' ? params.landscape_role : 'ornamental_focus',
        water_leisure_zone: typeof params.water_leisure_zone === 'string' ? params.water_leisure_zone : 'WATER_01',
        maintenance_hint: typeof params.maintenance_hint === 'string' ? params.maintenance_hint : undefined,
        rotation_deg: Number(params.rotation_deg ?? 0),
        saturno_category: 'water_feature',
        catalog,
      },
    }
  }

  if (activeModule === 'lares') {
    return {
      endpoint: '/lares/furniture',
      payload: {
        id: `FURN_${Date.now().toString(36).toUpperCase()}`,
        type: String(params.furniture_type || item.family_type || item.proxy_type || 'furniture'),
        position,
        dimensions: Array.isArray(params.dimensions)
          ? params.dimensions
          : [
              Number(params.length_m ?? item.dimensions?.width ?? 1.8),
              Number(params.depth_m ?? item.dimensions?.depth ?? 0.9),
              Number(params.height_m ?? item.dimensions?.height ?? 0.85),
            ],
        material: String(params.material || 'wood'),
        catalog,
      },
    }
  }

  if (activeModule === 'stadium' || normalizedDiscipline === 'stadium') {
    if (normalizedCategory === 'court') {
      return {
        endpoint: '/stadium/courts',
        payload: {
          id: `COURT_${Date.now().toString(36).toUpperCase()}`,
          sport_type: String(params.sport_type || 'multi_sport'),
          dimensions: [
            Number(params.length_m ?? item.dimensions?.width ?? 28),
            Number(params.width_m ?? item.dimensions?.depth ?? 15),
          ],
          surface_type: String(params.surface_type || 'synthetic'),
          position,
          court_marking: String(params.court_marking || 'multi_sport'),
          spectator_support: typeof params.spectator_support === 'string' ? params.spectator_support : undefined,
          surrounding_zone: typeof params.surrounding_zone === 'string' ? params.surrounding_zone : 'outdoor_sports',
          sinapi_code: item.sinapi_code ?? undefined,
          catalog,
        },
      }
    }

    if (normalizedCategory === 'streetlight') {
      return {
        endpoint: '/stadium/lighting',
        payload: {
          id: `LGT_${Date.now().toString(36).toUpperCase()}`,
          type: String(params.type || item.family_type || 'streetlight'),
          position,
          power_watts: Number(params.power_watts ?? 240),
          coverage_area: Number(params.coverage_area ?? 54),
          pole_height_m: Number(params.height_m ?? item.dimensions?.height ?? 4.5),
          lighting_hook_group: String(params.lighting_hook_group || 'outdoor_perimeter'),
          drainage_hook_id: typeof params.drainage_hook_id === 'string' ? params.drainage_hook_id : undefined,
          support_zone: typeof params.support_zone === 'string' ? params.support_zone : 'SUPPORT_01',
          sinapi_code: item.sinapi_code ?? undefined,
          catalog,
        },
      }
    }

    if (normalizedCategory === 'sports_equipment') {
      return {
        endpoint: '/stadium/equipment',
        payload: {
          id: `EQP_${Date.now().toString(36).toUpperCase()}`,
          type: String(params.type || item.family_type || 'sports_equipment'),
          position,
          dimensions: [
            Number(params.width_m ?? item.dimensions?.width ?? 2.0),
            Number(params.depth_m ?? item.dimensions?.depth ?? 0.8),
            Number(params.height_m ?? item.dimensions?.height ?? 1.2),
          ],
          support_zone: typeof params.support_zone === 'string' ? params.support_zone : 'SUPPORT_01',
          lighting_hook_id: typeof params.lighting_hook_id === 'string' ? params.lighting_hook_id : undefined,
          drainage_hook_id: typeof params.drainage_hook_id === 'string' ? params.drainage_hook_id : undefined,
          sinapi_code: item.sinapi_code ?? undefined,
          catalog,
        },
      }
    }

    return {
      endpoint: '/stadium/outdoor-assets',
      payload: {
        id: `OUT_${Date.now().toString(36).toUpperCase()}`,
        type: String(params.type || item.family_type || normalizedCategory || 'outdoor_asset'),
        position,
        width_m: Number(params.width_m ?? item.dimensions?.width ?? 2.2),
        depth_m: Number(params.depth_m ?? item.dimensions?.depth ?? 1.0),
        height_m: Number(params.height_m ?? item.dimensions?.height ?? 1.2),
        rotation_deg: Number(params.rotation_deg ?? 0),
        support_zone: typeof params.support_zone === 'string' ? params.support_zone : 'SUPPORT_01',
        lighting_hook_group: typeof params.lighting_hook_group === 'string' ? params.lighting_hook_group : 'field_main',
        drainage_hook_id: typeof params.drainage_hook_id === 'string' ? params.drainage_hook_id : undefined,
        maintenance_hint: typeof params.maintenance_hint === 'string' ? params.maintenance_hint : undefined,
        sinapi_code: item.sinapi_code ?? undefined,
        catalog,
      },
    }
  }

  if (!projectId || !revisionId) {
    throw new Error('Defina project_id e revision_id antes de inserir itens deste dominio.')
  }

  if (item.discipline === 'electrical') {
    return {
      endpoint: `/projects/${projectId}/revisions/${revisionId}/electrical/points`,
      payload: {
        id: `PNT_${Date.now().toString(36).toUpperCase()}`,
        floor: 'level_0',
        point_type: String(params.point_type || (item.category === 'light' ? 'light' : 'outlet')),
        power_w: Number(params.power_w ?? 100),
        voltage_v: Number(params.voltage_v ?? 127),
        circuit_id: String(params.circuit_id || 'CIR_MAIN'),
        position,
        material_preset: typeof params.material_preset === 'string' ? params.material_preset : undefined,
        catalog,
      },
    }
  }

  if (item.discipline === 'hydraulic') {
    const networkId = `HYD_${Date.now().toString(36).toUpperCase()}`
    const isPump = item.category === 'pump'
    const isPool = item.category === 'pool'
    return {
      endpoint: `/projects/${projectId}/revisions/${revisionId}/hydraulic/network`,
      payload: {
        id: networkId,
        floor: 'level_0',
        network_type: String(params.network_type || 'cold_water'),
        segments: [
          {
            id: `${networkId}_PIPE`,
            start: [position[0] - 0.6, position[1], position[2]],
            end: [position[0] + 0.6, position[1], position[2]],
            diameter_mm: Number(params.diameter_mm ?? 32),
            flow_lpm: Number(params.flow_lpm ?? 6),
            material_preset: typeof params.material_preset === 'string' ? params.material_preset : undefined,
            catalog,
          },
        ],
        reservoirs: [],
        pumps: isPump
          ? [
              {
                id: `${networkId}_PUMP`,
                position,
                flow_rate_m3h: Number(params.flow_rate_m3h ?? 2),
                head_m: Number(params.head_m ?? 12),
                power_kw: Number(params.power_kw ?? 0.75),
                material_preset: typeof params.material_preset === 'string' ? params.material_preset : undefined,
                catalog,
              },
            ]
          : [],
        fixtures: [
          {
            id: `${networkId}_FXT`,
            fixture_type: String(params.fixture_type || (isPool ? 'pool' : 'tap')),
            position,
            flow_lpm: Number(params.flow_lpm ?? (isPool ? 25 : 6)),
            material_preset: typeof params.material_preset === 'string' ? params.material_preset : undefined,
            catalog,
          },
        ],
      },
    }
  }

  if (item.discipline === 'structural') {
    const analysisId = `STR_${Date.now().toString(36).toUpperCase()}`
    const isBeam = item.category === 'beam'
    const beamLength = Number(params.beam_length_m ?? 6)
    return {
      endpoint: `/projects/${projectId}/revisions/${revisionId}/structural/analysis`,
      payload: {
        id: analysisId,
        floor: 'level_0',
        columns: isBeam
          ? []
          : [
              {
                id: `${analysisId}_COL`,
                position,
                width_m: Number(params.width_m ?? 0.3),
                depth_m: Number(params.depth_m ?? 0.3),
                height_m: Number(params.height_m ?? 3),
                material_preset: typeof params.material_preset === 'string' ? params.material_preset : undefined,
                catalog,
              },
            ],
        beams: isBeam
          ? [
              {
                id: `${analysisId}_BEAM`,
                start: [
                  Number((params.start as number[] | undefined)?.[0] ?? position[0] - beamLength * 0.5),
                  Number((params.start as number[] | undefined)?.[1] ?? position[1]),
                  Number((params.start as number[] | undefined)?.[2] ?? position[2]),
                ],
                end: [
                  Number((params.end as number[] | undefined)?.[0] ?? position[0] + beamLength * 0.5),
                  Number((params.end as number[] | undefined)?.[1] ?? position[1]),
                  Number((params.end as number[] | undefined)?.[2] ?? position[2]),
                ],
                width_m: Number(params.width_m ?? 0.24),
                height_m: Number(params.height_m ?? 0.45),
                material_preset: typeof params.material_preset === 'string' ? params.material_preset : undefined,
                catalog,
              },
            ]
          : [],
        foundations: [
          {
            id: `${analysisId}_FND`,
            position: [position[0], position[1], position[2] - Number(params.foundation_height_m ?? 0.6)],
            width_m: Number(params.foundation_width_m ?? 1.2),
            depth_m: Number(params.foundation_depth_m ?? 1.2),
            height_m: Number(params.foundation_height_m ?? 0.6),
            material_preset: typeof params.material_preset === 'string' ? params.material_preset : undefined,
            catalog,
          },
        ],
      },
    }
  }

  const layoutId = `INT_${Date.now().toString(36).toUpperCase()}`
  const zoneWidth = Number(params.zone_width_m ?? 5)
  const zoneDepth = Number(params.zone_depth_m ?? 4)
  return {
    endpoint: `/projects/${projectId}/revisions/${revisionId}/interior/layout`,
    payload: {
      id: layoutId,
      space_id: String(params.space_id || 'INT_SPACE'),
      layout_type: String(params.layout_type || 'furniture_layout'),
      furniture: [
        {
          id: `${layoutId}_ITEM`,
          type: String(params.furniture_type || item.proxy_type || 'furniture'),
          position,
          dimensions: Array.isArray(params.dimensions) ? params.dimensions : [1.2, 0.8, 0.9],
          material: String(params.material || 'mdf'),
          material_preset: typeof params.material_preset === 'string' ? params.material_preset : undefined,
          wall_layers: Array.isArray(params.wall_layers) ? params.wall_layers : undefined,
          roof_slope_ratio: typeof params.roof_slope_ratio === 'number' ? params.roof_slope_ratio : undefined,
          host_preference: typeof params.host_preference === 'string' ? params.host_preference : undefined,
          catalog,
        },
      ],
      zones: [
        {
          id: `${layoutId}_ZONE`,
          name: String(params.space_id || 'INT_SPACE'),
          origin: [position[0] - zoneWidth * 0.5, position[1] - zoneDepth * 0.5, 0],
          width_m: zoneWidth,
          depth_m: zoneDepth,
        },
      ],
      recommendations: [`Item ${item.name} inserido via catalog unificado.`],
    },
  }
}

function buildTemplatePlacements(
  moduleContext: string,
  projectId: string,
  revisionId: string,
  item: CatalogItem,
  origin: [number, number, number],
  catalogIndex: Map<string, CatalogItem>,
  options: {
    sceneElements?: any[]
    selectedViewerElement?: any | null
  } = {}
): Array<{ endpoint: string; payload: Record<string, unknown> }> {
  const children = catalogTemplateChildren(item)
  if (!children.length) {
    return [buildCatalogPlacement(moduleContext, projectId, revisionId, item, origin, options)]
  }

  const placements: Array<{ endpoint: string; payload: Record<string, unknown> }> = []
  children.forEach((child, childIndex) => {
    const catalogItemId = String(child.catalog_item_id || '')
    const baseItem = catalogIndex.get(catalogItemId)
    if (!baseItem) {
      return
    }
    const relative = Array.isArray(child.relative_position) ? child.relative_position : [0, 0, 0]
    const childItem = cloneCatalogItem(
      baseItem,
      typeof child.parameter_overrides === 'object' && child.parameter_overrides
        ? (child.parameter_overrides as Record<string, unknown>)
        : {}
    )
    const quantity = Math.max(1, Number(child.quantity ?? 1))
    for (let index = 0; index < quantity; index += 1) {
      const childPosition: [number, number, number] = [
        origin[0] + Number(relative[0] ?? 0) + index * 0.9,
        origin[1] + Number(relative[1] ?? 0),
        origin[2] + Number(relative[2] ?? 0),
      ]
      placements.push(buildCatalogPlacement(moduleContext, projectId, revisionId, childItem, childPosition, options))
    }
    if (!quantity) {
      const childPosition: [number, number, number] = [
        origin[0] + Number(relative[0] ?? 0),
        origin[1] + Number(relative[1] ?? 0),
        origin[2] + Number(relative[2] ?? 0),
      ]
      placements.push(buildCatalogPlacement(moduleContext, projectId, revisionId, childItem, childPosition, options))
    }
    if (childIndex === 0 && item.discipline === 'interior' && !placements.length) {
      placements.push(buildCatalogPlacement(moduleContext, projectId, revisionId, item, origin, options))
    }
  })

  return placements.length ? placements : [buildCatalogPlacement(moduleContext, projectId, revisionId, item, origin, options)]
}

function describeViewerElement(element: any | null): string {
  if (!element) {
    return 'elemento'
  }
  return String(element?.properties?.display_name || element?.properties?.space_id || element?.id || 'elemento')
}

export function resolveWorkspaceSelectionTarget(params: {
  resources: DisciplineResourceConfig[]
  itemsByResource: Record<string, any[]>
  activeResource?: DisciplineResourceConfig
  selectedViewerElement: any | null
}): { resource: DisciplineResourceConfig; itemId: string; elementId: string; label: string } | null {
  const { resources, itemsByResource, activeResource, selectedViewerElement } = params
  const elementId = String(selectedViewerElement?.id || '').trim()
  if (!elementId) {
    return null
  }

  const findMatch = (candidateId: string) => {
    if (!candidateId) {
      return null
    }
    for (const resource of resources) {
      const item = (itemsByResource[resource.key] ?? []).find((entry) => String(entry?.id || '') === candidateId)
      if (item) {
        return {
          resource,
          itemId: candidateId,
          elementId,
          label: String(item?.name || item?.space_id || item?.id || describeViewerElement(selectedViewerElement)),
        }
      }
    }
    return null
  }

  const directMatch = findMatch(elementId)
  if (directMatch) {
    return directMatch
  }

  const properties =
    selectedViewerElement?.properties && typeof selectedViewerElement.properties === 'object'
      ? selectedViewerElement.properties
      : {}
  const fallbackIds = [
    String(properties.layout_id || ''),
    String(properties.id || ''),
    String(properties.host_layout_id || ''),
  ].filter(Boolean)
  for (const candidateId of fallbackIds) {
    const match = findMatch(candidateId)
    if (match) {
      return match
    }
  }

  if (activeResource) {
    return {
      resource: activeResource,
      itemId: elementId,
      elementId,
      label: describeViewerElement(selectedViewerElement),
    }
  }

  return null
}

function resolveDeletionTarget(params: {
  resources: DisciplineResourceConfig[]
  itemsByResource: Record<string, any[]>
  activeResource?: DisciplineResourceConfig
  selectedViewerElement: any | null
}) {
  return resolveWorkspaceSelectionTarget(params)
}

function pushUniqueSelectionId(ids: string[], candidate: unknown) {
  const normalized = String(candidate || '').trim()
  if (normalized && !ids.includes(normalized)) {
    ids.push(normalized)
  }
}

function collectPreferredSelectionIdsFromPlacements(
  placements: Array<{ endpoint: string; payload: Record<string, unknown> }>
): string[] {
  const ids: string[] = []

  placements.forEach((placement) => {
    const endpoint = String(placement.endpoint || '').toLowerCase()
    const payload = placement.payload ?? {}

    if (endpoint.includes('/vesta/doors') || endpoint.includes('/vesta/windows')) {
      pushUniqueSelectionId(ids, payload.wall_id ?? payload.host_id)
      return
    }

    if (endpoint.includes('/interior/layout')) {
      const furniture = Array.isArray(payload.furniture) ? payload.furniture : []
      furniture.forEach((item) => pushUniqueSelectionId(ids, item?.id))
      pushUniqueSelectionId(ids, payload.id)
      return
    }

    pushUniqueSelectionId(ids, payload.id)
  })

  return ids
}

function buildOptimisticSelectionFromPlacements(
  placements: Array<{ endpoint: string; payload: Record<string, unknown> }>,
  moduleContext: string
) {
  for (const placement of placements) {
    const endpoint = String(placement.endpoint || '').toLowerCase()
    const payload = placement.payload ?? {}
    if (endpoint.includes('/interior/layout')) {
      const furniture = Array.isArray(payload.furniture) ? payload.furniture[0] : null
      if (furniture?.id) {
        return {
          id: String(furniture.id),
          type: String(furniture.type || 'furniture'),
          discipline: 'interior',
          properties: {
            ...furniture,
            id: String(furniture.id),
            layout_id: String(payload.id || ''),
            display_name: String(furniture.type || furniture.id),
          },
        }
      }
    }

    if (payload.id) {
      return {
        id: String(payload.id),
        type: String(payload.type || payload.kind || payload.pool_type || payload.spa_type || moduleContext || 'element'),
        discipline: moduleContext,
        properties: {
          ...payload,
          id: String(payload.id),
          display_name: String(payload.type || payload.kind || payload.pool_type || payload.spa_type || payload.id),
        },
      }
    }
  }

  return null
}

function projectResourceKeyFromEndpoint(endpoint: string): string | null {
  const normalized = String(endpoint || '').toLowerCase()
  if (normalized.includes('/vesta/walls')) return 'walls'
  if (normalized.includes('/vesta/doors')) return 'doors'
  if (normalized.includes('/vesta/windows')) return 'windows'
  if (normalized.includes('/vesta/slabs')) return 'slabs'
  if (normalized.includes('/vesta/ceilings')) return 'ceilings'
  if (normalized.includes('/vesta/roofs')) return 'roofs'
  if (normalized.includes('/vesta/stairs')) return 'stairs'
  if (normalized.includes('/vesta/ramps')) return 'ramps'
  if (normalized.includes('/vesta/rooms')) return 'rooms'
  if (normalized.includes('/vesta/guides')) return 'guides'
  if (normalized.includes('/lares/furniture')) return 'furniture'
  if (normalized.includes('/lares/ergonomics') || normalized.includes('/interior/layout')) return 'layouts'
  if (normalized.includes('/topos/terrain') || normalized.includes('/flora/terrain')) return 'terrain'
  if (normalized.includes('/naiade/pools')) return 'pools'
  if (normalized.includes('/naiade/spas')) return 'spas'
  if (normalized.includes('/naiade/water-features')) return 'waterFeatures'
  return null
}

function collectProjectItemsFromPlacement(
  placement: { endpoint: string; payload: Record<string, unknown> },
  responseData: any
): Array<{ resourceKey: string; item: Record<string, any> }> {
  const items: Array<{ resourceKey: string; item: Record<string, any> }> = []
  const endpoint = String(placement.endpoint || '').toLowerCase()
  const responseItem =
    responseData?.item && typeof responseData.item === 'object' && !Array.isArray(responseData.item)
      ? responseData.item
      : null
  const payload = placement.payload ?? {}
  const primaryItem = responseItem ?? payload
  const primaryResource = projectResourceKeyFromEndpoint(placement.endpoint)

  if (endpoint.includes('/interior/layout')) {
    if (payload.id) {
      items.push({ resourceKey: 'layouts', item: payload as Record<string, any> })
    }
    const furniture = Array.isArray(payload.furniture) ? payload.furniture : []
    furniture.forEach((entry) => {
      if (entry?.id) {
        items.push({ resourceKey: 'furniture', item: entry })
      }
    })
    return items
  }

  if (primaryResource && primaryItem && typeof primaryItem === 'object' && !Array.isArray(primaryItem)) {
    items.push({ resourceKey: primaryResource, item: primaryItem as Record<string, any> })
  }
  return items
}

function selectionElementSignature(element: any | null | undefined): string {
  if (!element) {
    return ''
  }
  let propertiesSignature = ''
  try {
    propertiesSignature = JSON.stringify(element.properties ?? {})
  } catch {
    propertiesSignature = String(element.properties ?? '')
  }
  return [
    String(element.id || ''),
    String(element.type || ''),
    String(element.discipline || ''),
    String(element.layer || ''),
    propertiesSignature,
  ].join('|')
}

export const DisciplineWorkspace: React.FC<DisciplineWorkspaceProps> = ({
  title,
  subtitle,
  projectId,
  revisionId,
  summaryEndpoint,
  uiMode = 'standard',
  workspaceReady = true,
  workspaceDisabledReason = '',
  workspaceState = null,
  resources,
  authoringKit,
  buildScene,
  getMetrics,
  renderAuxPanel,
  getBrowserSections,
  renderViewerOverlay,
}) => {
  const currentProject = useAppStore((state) => state.currentProject)
  const currentUser = useAppStore((state) => state.currentUser)
  const activeModule = useAppStore((state) => state.activeModule)
  const viewMode = useAppStore((state) => state.viewMode)
  const showGrid = useAppStore((state) => state.showGrid)
  const snapToGrid = useAppStore((state) => state.snapToGrid)
  const activeWorkspaceViewKind = useAppStore((state) => state.activeWorkspaceViewKind)
  const activeScaleLabel = useAppStore((state) => state.activeScaleLabel)
  const setActiveWorkspaceViewKind = useAppStore((state) => state.setActiveWorkspaceViewKind)
  const setWorkspaceScale = useAppStore((state) => state.setWorkspaceScale)
  const setCamera = useAppStore((state) => state.setCamera)
  const catalogAuthoringSelection = useAppStore((state) => state.catalogAuthoringSelection)
  const setCatalogAuthoringSelection = useAppStore((state) => state.setCatalogAuthoringSelection)
  const viewportViewType = useViewportStore((state) => state.viewType)
  const viewportHasCameraTransform = useViewportStore((state) => state.hasCameraTransform)
  const setViewportViewType = useViewportStore((state) => state.setViewType)
  const setViewportCamera = useViewportStore((state) => state.setCamera)
  const normalizedActiveModule = React.useMemo(() => catalogDisciplineForModule(activeModule), [activeModule])
  const clarityLockStorageKey = React.useMemo(
    () => `aurion.clarity-lock.released.${normalizedActiveModule}`,
    [normalizedActiveModule]
  )
  const [activeResourceKey, setActiveResourceKey] = React.useState(resources[0]?.key ?? '')
  const [itemsByResource, setItemsByResource] = React.useState<Record<string, any[]>>({})
  const [summaryPayload, setSummaryPayload] = React.useState<any>(null)
  const [formValues, setFormValues] = React.useState<Record<string, string>>(
    buildInitialValues(resources[0])
  )
  const [statusMessage, setStatusMessage] = React.useState('')
  const [errorMessage, setErrorMessage] = React.useState('')
  const [warningMessage, setWarningMessage] = React.useState('')
  const [mutationHighlights, setMutationHighlights] = React.useState<EngineAnalysisHighlight[]>([])
  const [lastMutationSummary, setLastMutationSummary] = React.useState<{
    label: string
    detail: string
    affectedCount: number
  } | null>(null)
  const [loading, setLoading] = React.useState(true)
  const [catalogLoading, setCatalogLoading] = React.useState(false)
  const [catalogItems, setCatalogItems] = React.useState<CatalogItem[]>([])
  const [catalogState, dispatchCatalogState] = React.useReducer(
    catalogStateReducer,
    createCatalogState({
      filters: {
        discipline: catalogDisciplineForModule(activeModule),
      },
    })
  )
  const catalogQuery = catalogState.search
  const selectedCatalogItemId = catalogState.item
  const [catalogExperience, setCatalogExperience] = React.useState<CatalogExperienceState>(() =>
    loadCatalogExperienceState()
  )
  const [analysisPayload, setAnalysisPayload] = React.useState<EngineAnalysisResponse | null>(null)
  const [selectedViewerElement, setSelectedViewerElement] = React.useState<any | null>(null)
  const [hoveredViewerElementId, setHoveredViewerElementId] = React.useState<string | null>(null)
  const [pendingViewerSelectionIds, setPendingViewerSelectionIds] = React.useState<string[]>([])
  const [deletingElementId, setDeletingElementId] = React.useState<string | null>(null)
  const [updatingElement, setUpdatingElement] = React.useState(false)
  const [editingElementId, setEditingElementId] = React.useState<string | null>(null)
  const [collaborationSummary, setCollaborationSummary] = React.useState<CollaborationSummary | null>(null)
  const [collaborationNotice, setCollaborationNotice] = React.useState('')
  const [coordinationSummary, setCoordinationSummary] = React.useState<CoordinationSummary | null>(null)
  const [coordinationNotice, setCoordinationNotice] = React.useState('')
  const [coordinationStatusMessage, setCoordinationStatusMessage] = React.useState('')
  const [coordinationFilterDiscipline, setCoordinationFilterDiscipline] = React.useState('all')
  const [coordinationFilterSeverity, setCoordinationFilterSeverity] = React.useState('all')
  const [coordinationFilterStatus, setCoordinationFilterStatus] = React.useState('all')
  const [showWorkflowDeck, setShowWorkflowDeck] = React.useState(false)
  const [minimalBrowserVisible, setMinimalBrowserVisible] = React.useState(true)
  const [minimalPropertiesVisible, setMinimalPropertiesVisible] = React.useState(false)
  const [clarityLockReleased, setClarityLockReleased] = React.useState(false)
  const [workspaceShellWidth, setWorkspaceShellWidth] = React.useState(0)
  const [selectedClashId, setSelectedClashId] = React.useState<string | null>(null)
  const [reviewSummary, setReviewSummary] = React.useState<ProjectReviewSummary | null>(null)
  const [reviewNotice, setReviewNotice] = React.useState('')
  const pushLog = useRuntimeFeedbackStore((state) => state.pushLog)
  const pushToast = useRuntimeFeedbackStore((state) => state.pushToast)
  const toasts = useRuntimeFeedbackStore((state) => state.toasts)
  const dismissToast = useRuntimeFeedbackStore((state) => state.dismissToast)
  const setShellHud = useWorkspaceShellStore((state) => state.setHud)
  const setShellSelectionSummary = useWorkspaceShellStore((state) => state.setSelectionSummary)
  const setShellWorkflowMode = useWorkspaceShellStore((state) => state.setWorkflowMode)
  const setShellInteractionState = useWorkspaceShellStore((state) => state.setInteractionState)
  const setShellFocusMode = useWorkspaceShellStore((state) => state.setFocusMode)
  const shellFocusMode = useWorkspaceShellStore((state) => state.focusMode)
  const mergeProjectItemsByResource = useProjectStore((state) => state.mergeItemsByResource)
  const projectRevision = useProjectStore((state) => state.revision)
  const activeRibbonAction = useWorkspaceShellStore((state) => state.activeRibbonAction)
  const interactionState = useWorkspaceShellStore((state) => state.interactionState)
  const [reviewStatusMessage, setReviewStatusMessage] = React.useState('')
  const [propagationSummary, setPropagationSummary] = React.useState<any | null>(null)
  const [propagationNotice, setPropagationNotice] = React.useState('')
  const [viewerTransformMode, setViewerTransformMode] = React.useState<'move' | 'rotate' | 'scale'>('move')
  const [reviewFilterDiscipline, setReviewFilterDiscipline] = React.useState('all')
  const [selectedReviewId, setSelectedReviewId] = React.useState<string | null>(null)
  const [selectedCommentId, setSelectedCommentId] = React.useState<string | null>(null)
  const [reviewFormValues, setReviewFormValues] = React.useState<{
    revisionId: string
    discipline: string
    elementId: string
    message: string
    assignedTo: string
    reviewer: string
  }>({
    revisionId: '',
    discipline: activeModule,
    elementId: '',
    message: '',
    assignedTo: '',
    reviewer: '',
  })
  const [collaborationIdentity, setCollaborationIdentity] = React.useState(() =>
    resolveCollaborationIdentity(currentUser)
  )
  const [, startTransition] = React.useTransition()
  const viewerDropRef = React.useRef<HTMLDivElement>(null)
  const workspaceShellRef = React.useRef<HTMLDivElement>(null)
  const [viewerCatalogDragPreview, setViewerCatalogDragPreview] = React.useState<null | {
    itemId: string
    itemLabel: string
    screenX: number
    screenY: number
    world: [number, number, number]
    snapLabel: string
  }>(null)
  const workspaceLoadSequenceRef = React.useRef(0)
  const catalogLoadSequenceRef = React.useRef(0)
  const hiddenTechnicalIssueRef = React.useRef<string | null>(null)
  const surfacedStatusToastRef = React.useRef<string | null>(null)
  const surfacedWarningToastRef = React.useRef<string | null>(null)
  const surfacedErrorToastRef = React.useRef<string | null>(null)
  const minimalMode = uiMode === 'minimal'
  const publicDemo = isPublicDemoMode()
  const collaborationProjectId = projectId || currentProject?.id || ''
  const coordinationRevisionId = revisionId || ''
  const focusViewerSurface = React.useCallback(() => {
    viewerDropRef.current?.focus()
  }, [])
  const releaseClarityLock = React.useCallback(() => {
    if (typeof window !== 'undefined') {
      window.sessionStorage.setItem(clarityLockStorageKey, '1')
    }
    setClarityLockReleased(true)
    setMinimalBrowserVisible(true)
  }, [clarityLockStorageKey])
  const clarityLockInitialActive =
    minimalMode &&
    !publicDemo &&
    !clarityLockReleased &&
    !selectedViewerElement?.id

  const activeResource = React.useMemo(
    () => resources.find((resource) => resource.key === activeResourceKey) ?? resources[0],
    [activeResourceKey, resources]
  )
  const guidedCatalogItems = React.useMemo(
    () => (activeModule === 'structural' ? [makeStructuralQuickItem()] : []),
    [activeModule]
  )
  const catalogDiscipline = React.useMemo(() => catalogDisciplineForModule(activeModule), [activeModule])
  const setCatalogQuery = React.useCallback((value: string) => {
    dispatchCatalogState({ type: 'setSearch', value })
  }, [])
  const handleClearCatalogSelection = React.useCallback(() => {
    dispatchCatalogState({ type: 'setItem', value: null })
  }, [])

  React.useEffect(() => {
    dispatchCatalogState({
      type: 'replaceState',
      state: createCatalogState({
        filters: {
          discipline: catalogDiscipline,
        },
      }),
    })
  }, [catalogDiscipline])

  React.useLayoutEffect(() => {
    const node = workspaceShellRef.current
    if (!node || typeof ResizeObserver === 'undefined') {
      return
    }

    const observer = new ResizeObserver((entries) => {
      const rect = entries[0]?.contentRect
      if (!rect) {
        return
      }
      setWorkspaceShellWidth(Math.round(rect.width))
    })
    observer.observe(node)
    return () => observer.disconnect()
  }, [])
  const visibleCatalogItems = React.useMemo(() => {
    const loadedItems = [...catalogItems, ...guidedCatalogItems]
    const fallbackItems = fallbackCatalogItemsForDiscipline(catalogDiscipline)
    const hasDisciplineMatch = loadedItems.some((item) => catalogItemBelongsToDiscipline(item, catalogDiscipline))
    const items = loadedItems.length
      ? hasDisciplineMatch
        ? loadedItems
        : mergeCatalogItems(loadedItems, fallbackItems)
      : fallbackItems
    const deduped = new Map<string, CatalogItem>()
    items.forEach((item) => {
      deduped.set(String(item.id), item)
    })
    return Array.from(deduped.values())
  }, [catalogDiscipline, catalogItems, guidedCatalogItems])
  const catalogIndex = React.useMemo(() => {
    const index = new Map<string, CatalogItem>()
    visibleCatalogItems.forEach((item) => {
      index.set(String(item.item_id || item.id), item)
      index.set(String(item.id), item)
    })
    return index
  }, [visibleCatalogItems])
  const commitCatalogExperience = React.useCallback((updater: (state: CatalogExperienceState) => CatalogExperienceState) => {
    setCatalogExperience((current) => {
      const next = updater(current)
      persistCatalogExperienceState(next)
      return next
    })
  }, [])
  const favoriteCatalogItemIds = React.useMemo(
    () => catalogExperience.favoriteItemIds.filter((itemId) => catalogIndex.has(itemId)),
    [catalogExperience.favoriteItemIds, catalogIndex]
  )
  const recentCatalogItemIds = React.useMemo(
    () => catalogExperience.recentItemIds.filter((itemId) => catalogIndex.has(itemId)),
    [catalogExperience.recentItemIds, catalogIndex]
  )
  const selectedCatalogItem = React.useMemo(
    () => (selectedCatalogItemId ? catalogIndex.get(selectedCatalogItemId) ?? null : null),
    [catalogIndex, selectedCatalogItemId]
  )
  const directCatalogItems = React.useMemo(
    () => {
      const items = visibleCatalogItems.filter((item) => catalogItemBelongsToDiscipline(item, catalogDiscipline))
      return publicDemo ? items.slice(0, DEMO_CATALOG_ITEM_LIMIT) : items
    },
    [catalogDiscipline, publicDemo, visibleCatalogItems]
  )
  const moduleCatalogItems = React.useMemo(
    () => {
      const items = directCatalogItems.length ? directCatalogItems : visibleCatalogItems
      return publicDemo ? items.slice(0, DEMO_CATALOG_ITEM_LIMIT) : items
    },
    [directCatalogItems, publicDemo, visibleCatalogItems]
  )
  const moduleCatalogFallbackActive = React.useMemo(
    () => !directCatalogItems.length && Boolean(catalogDiscipline) && visibleCatalogItems.length > 0,
    [catalogDiscipline, directCatalogItems.length, visibleCatalogItems.length]
  )
  const catalogContextSummary = React.useMemo(
    () =>
      resolveCatalogContextSummary({
        items: moduleCatalogItems,
        moduleId: activeModule,
        viewKind: activeWorkspaceViewKind,
        workflowMode: resolveWorkflowMode(activeModule),
        selectedElementType: String(selectedViewerElement?.type || ''),
        activeResourceKey: activeResource?.key || '',
      }),
    [activeModule, activeResource?.key, activeWorkspaceViewKind, moduleCatalogItems, selectedViewerElement?.type]
  )
  const catalogDerived = React.useMemo(
    () =>
      deriveCatalogState({
        items: moduleCatalogItems,
        state: catalogState,
        defaultDiscipline: catalogDiscipline,
        priorityItemIds: catalogContextSummary.priorityItemIds,
        favoriteItemIds: favoriteCatalogItemIds,
        recentItemIds: recentCatalogItemIds,
      }),
    [
      catalogContextSummary.priorityItemIds,
      catalogDiscipline,
      catalogState,
      favoriteCatalogItemIds,
      moduleCatalogItems,
      recentCatalogItemIds,
    ]
  )
  const minimalCatalogItems = React.useMemo(() => {
    if (!minimalMode) {
      return []
    }
    const sourceItems = catalogDerived.visibleItems.length ? catalogDerived.visibleItems : moduleCatalogItems
    const orderedItems = [...sourceItems].sort((left, right) => {
      const leftSelected = left.id === selectedCatalogItemId ? 1 : 0
      const rightSelected = right.id === selectedCatalogItemId ? 1 : 0
      if (leftSelected !== rightSelected) {
        return rightSelected - leftSelected
      }
      const leftReal = left.placeholder ? 0 : 1
      const rightReal = right.placeholder ? 0 : 1
      if (leftReal !== rightReal) {
        return rightReal - leftReal
      }
      return String(left.name || left.id).localeCompare(String(right.name || right.id), 'pt-BR')
    })
    return orderedItems.slice(0, 10)
  }, [catalogDerived.visibleItems, minimalMode, moduleCatalogItems, selectedCatalogItemId])
  const handleSelectCatalogItem = React.useCallback(
    (
      item: CatalogItem,
      options: {
        trackRecent?: boolean
        silent?: boolean
      } = {}
    ) => {
      if (minimalMode) {
        releaseClarityLock()
        setMinimalBrowserVisible(true)
      }
      dispatchCatalogState({
        type: 'armItem',
        item,
      })
      commitCatalogExperience((current) =>
        options.trackRecent
          ? rememberCatalogInsertion(current, activeModule, item.id)
          : rememberCatalogSelection(current, activeModule, item.id)
      )

      const matchedResource = resources.find((resource) => catalogItemMatchesResource(item, resource.key))
      if (matchedResource && matchedResource.key !== activeResourceKey) {
        setActiveResourceKey(matchedResource.key)
      }

      setShellInteractionState('tool_selected')
      setShellHud({
        toolLabel: item.name || item.family_type || item.category || 'Catalog',
        hint: matchedResource
          ? `${matchedResource.label} pronto com ${item.name}.`
          : `${item.name} armado no catalogo para o fluxo atual.`,
      })

      if (!options.silent) {
        setStatusMessage(
          matchedResource
            ? `${item.name} preparado no catalogo. Recurso ${matchedResource.label} pronto para authoring.`
            : `${item.name} preparado no catalogo para o contexto atual.`
        )
      }
    },
    [
      activeModule,
      activeResourceKey,
      commitCatalogExperience,
      minimalMode,
      releaseClarityLock,
      resources,
      setShellHud,
      setShellInteractionState,
      setMinimalBrowserVisible,
    ]
  )
  const handleCatalogBackLevel = React.useCallback(() => {
    dispatchCatalogState({ type: 'backLevel' })
  }, [])
  const handleSelectCatalogCategory = React.useCallback((category: string | null) => {
    dispatchCatalogState({ type: 'setCategory', value: category })
  }, [])
  const handleSelectCatalogSubcategory = React.useCallback((subcategory: string | null) => {
    dispatchCatalogState({ type: 'setSubcategory', value: subcategory })
  }, [])
  const handleSelectCatalogFamily = React.useCallback(
    (family: string | null) => {
      dispatchCatalogState({ type: 'setFamily', value: family })
      if (!family) {
        return
      }
      const sampleItem =
        catalogDerived.familyItems.find((item) => catalogFamilyKey(item) === family) ??
        moduleCatalogItems.find((item) => catalogFamilyKey(item) === family) ??
        null
      if (sampleItem) {
        handleSelectCatalogItem(sampleItem, { silent: true })
      }
    },
    [catalogDerived.familyItems, handleSelectCatalogItem, moduleCatalogItems]
  )
  const handleToggleCatalogFavorite = React.useCallback(
    (item: CatalogItem) => {
      commitCatalogExperience((current) => toggleCatalogFavoriteItem(current, item.id))
      setStatusMessage(
        favoriteCatalogItemIds.includes(item.id)
          ? `${item.name} removido dos favoritos do catalogo.`
          : `${item.name} salvo nos favoritos do catalogo.`
      )
    },
    [commitCatalogExperience, favoriteCatalogItemIds]
  )
  const focusCatalogResource = React.useCallback(
    (resourceKey: string, message: string, suggestedQuery?: string) => {
      const resource = resources.find((entry) => entry.key === resourceKey)
      if (resource) {
        setActiveResourceKey(resource.key)
      }
      if (suggestedQuery) {
        setCatalogQuery(suggestedQuery)
      }
      setShellInteractionState('tool_selected')
      setStatusMessage(message)
    },
    [resources, setShellInteractionState]
  )
  const armPriorityCatalogItem = React.useCallback(
    (itemId: string, message: string) => {
      const item = catalogIndex.get(itemId)
      if (!item) {
        setStatusMessage(message)
        return
      }
      handleSelectCatalogItem(item, { silent: true })
      setStatusMessage(message)
    },
    [catalogIndex, handleSelectCatalogItem]
  )
  const activeCatalogItems = React.useMemo(
    () => (catalogDerived.visibleItems.length ? catalogDerived.visibleItems : catalogDerived.filteredItems),
    [catalogDerived.filteredItems, catalogDerived.visibleItems]
  )
  const catalogFamilyCoverage = React.useMemo(() => {
    const groups = new Map<
      string,
      { key: string; label: string; count: number; sampleItemId: string; categories: Set<string> }
    >()
    activeCatalogItems.forEach((item) => {
      const key = catalogFamilyKey(item).trim()
      if (!key) {
        return
      }
      const current = groups.get(key) ?? {
        key,
        label: formatCatalogFamilyLabel(key),
        count: 0,
        sampleItemId: String(item.id),
        categories: new Set<string>(),
      }
      current.count += 1
      if (item.category) {
        current.categories.add(String(item.category))
      }
      groups.set(key, current)
    })
    return Array.from(groups.values())
      .sort((left, right) => right.count - left.count || left.label.localeCompare(right.label, 'pt-BR'))
      .slice(0, 8)
      .map((group) => ({
        ...group,
        categoryLabel: Array.from(group.categories).slice(0, 2).join(' | '),
      }))
  }, [activeCatalogItems])
  const catalogCategoryCoverage = React.useMemo(() => {
    const groups = new Map<string, number>()
    catalogDerived.filteredItems.forEach((item) => {
      const key = String(item.category || '').trim()
      if (!key) {
        return
      }
      groups.set(key, (groups.get(key) ?? 0) + 1)
    })
    return Array.from(groups.entries())
      .sort((left, right) => right[1] - left[1] || left[0].localeCompare(right[0], 'pt-BR'))
      .slice(0, 6)
  }, [catalogDerived.filteredItems])
  const catalogCoverageMetrics = React.useMemo(
    () => ({
      items: activeCatalogItems.length,
      families: new Set(activeCatalogItems.map((item) => catalogFamilyKey(item))).size,
      categories: new Set(activeCatalogItems.map((item) => String(item.category || item.proxy_type || item.id))).size,
      sinapi: activeCatalogItems.filter((item) => Boolean(item.sinapi_code)).length,
      abnt: activeCatalogItems.filter((item) => (item.abnt_norms_applicable ?? []).length > 0).length,
      ifc: activeCatalogItems.filter((item) => Boolean(item.ifc_class)).length,
      marketplace: activeCatalogItems.filter((item) => Boolean(item.marketplace_ready)).length,
      real: activeCatalogItems.filter((item) => !item.placeholder).length,
      manufacturers: activeCatalogItems.filter((item) => Boolean(item.manufacturer)).length,
      costHooks: activeCatalogItems.filter((item) => Boolean(item.cost_composition?.code || item.cost_composition?.composition_code)).length,
    }),
    [activeCatalogItems]
  )

  React.useEffect(() => {
    if (!selectedCatalogItemId) {
      return
    }
    if (catalogDerived.visibleItems.some((item) => item.id === selectedCatalogItemId)) {
      return
    }
    handleClearCatalogSelection()
  }, [catalogDerived.visibleItems, handleClearCatalogSelection, selectedCatalogItemId])

  const mergedAnalysisHighlights = React.useMemo(() => {
    const map = new Map<string, EngineAnalysisHighlight>()
    mutationHighlights.forEach((highlight) => {
      map.set(String(highlight.element_id), highlight)
    })
    ;(analysisPayload?.highlighted_elements ?? []).forEach((highlight) => {
      map.set(String(highlight.element_id), highlight)
    })
    return Array.from(map.values())
  }, [analysisPayload?.highlighted_elements, mutationHighlights])
  const analysisHighlightMap = React.useMemo(() => {
    const map = new Map<string, EngineAnalysisHighlight>()
    mergedAnalysisHighlights.forEach((highlight) => {
      map.set(String(highlight.element_id), highlight)
    })
    return map
  }, [mergedAnalysisHighlights])

  React.useEffect(() => {
    if (!mutationHighlights.length && !lastMutationSummary) {
      return
    }
    const timeoutId = window.setTimeout(() => {
      setMutationHighlights([])
      setLastMutationSummary(null)
    }, 5200)
    return () => window.clearTimeout(timeoutId)
  }, [lastMutationSummary, mutationHighlights])

  React.useEffect(() => {
    setCollaborationIdentity(resolveCollaborationIdentity(currentUser))
  }, [currentUser?.id, currentUser?.name])

  React.useEffect(() => {
    setReviewFormValues((current) => ({
      ...current,
      discipline: current.discipline || activeModule,
      reviewer: current.reviewer || collaborationIdentity.userId,
      revisionId: current.revisionId || coordinationRevisionId || reviewSummary?.latest_revision_id || '',
      elementId: current.elementId || editingElementId || '',
    }))
  }, [
    activeModule,
    collaborationIdentity.userId,
    coordinationRevisionId,
    editingElementId,
    reviewSummary?.latest_revision_id,
  ])

  React.useEffect(() => {
    if (!selectedViewerElement?.id) {
      return
    }
    setReviewFormValues((current) => ({
      ...current,
      discipline:
        current.discipline ||
        String(selectedViewerElement?.discipline || selectedViewerElement?.properties?.discipline || activeModule),
      elementId: String(selectedViewerElement.id),
    }))
  }, [activeModule, selectedViewerElement])

  const loadCollaborationSummary = React.useCallback(async () => {
    if (!collaborationProjectId) {
      setCollaborationSummary(null)
      return null
    }

    const response = await collaborationAPI.getSummary(collaborationProjectId)
    if (response.error) {
      setCollaborationNotice(response.error)
      return null
    }
    setCollaborationSummary(response.data ?? null)
    return response.data ?? null
  }, [collaborationProjectId])

  const loadReviewSummary = React.useCallback(async () => {
    if (!collaborationProjectId) {
      setReviewSummary(null)
      setReviewNotice('')
      return null
    }

    const response = await reviewsAPI.getSummary(collaborationProjectId)
    if (response.error) {
      setReviewNotice(response.error)
      return null
    }

    const nextSummary = response.data ?? null
    setReviewSummary(nextSummary)
    setReviewNotice('')
    setReviewFormValues((current) => ({
      ...current,
      revisionId: current.revisionId || coordinationRevisionId || nextSummary?.latest_revision_id || '',
      discipline: current.discipline || activeModule,
      reviewer: current.reviewer || collaborationIdentity.userId,
      elementId: current.elementId || editingElementId || '',
    }))
    return nextSummary
  }, [
    activeModule,
    collaborationIdentity.userId,
    collaborationProjectId,
    coordinationRevisionId,
    editingElementId,
  ])

  const loadCatalogItems = React.useCallback(async () => {
    if (!workspaceReady || !activeModule) {
      setCatalogItems([])
      return []
    }

    const requestId = catalogLoadSequenceRef.current + 1
    catalogLoadSequenceRef.current = requestId
    const discipline = catalogDisciplineForModule(activeModule)
    setCatalogLoading(true)
    let response = await catalogAPI.getMarketplace({ discipline })
    if (response.error || !(response.data?.items?.length ?? 0)) {
      response = await catalogAPI.listItems({ discipline })
    }
    if (response.error || !(response.data?.items?.length ?? 0)) {
      response = await catalogAPI.getMarketplace()
    }
    if (response.error || !(response.data?.items?.length ?? 0)) {
      response = await catalogAPI.listItems()
    }
    if (requestId !== catalogLoadSequenceRef.current) {
      return []
    }
    setCatalogLoading(false)
    let items = response.error ? [] : (response.data?.items ?? [])
    const fileItems = await loadDemoCatalogFileItems(discipline)
    if (requestId !== catalogLoadSequenceRef.current) {
      return []
    }
    const disciplineFallback = fallbackCatalogItemsForDiscipline(discipline)
    if (!items.length) {
      items = fileItems.length ? fileItems : disciplineFallback.length ? disciplineFallback : DEMO_FALLBACK_ITEMS
    } else if (
      disciplineFallback.length &&
      !items.some((item) => catalogItemBelongsToDiscipline(item, discipline))
    ) {
      items = mergeCatalogItems(items, fileItems.length ? fileItems : disciplineFallback)
    } else if (fileItems.length) {
      items = mergeCatalogItems(items, fileItems)
    }
    if (!items.length) {
      if (response.error) {
        setErrorMessage(response.error)
      }
      items = disciplineFallback.length ? disciplineFallback : DEMO_FALLBACK_ITEMS
    }
    setCatalogItems(items)
    if (discipline === 'vesta') {
      const vestaLibraryResponse = await vestaAPI.getLibraryCatalog()
      if (requestId !== catalogLoadSequenceRef.current) {
        return items
      }
      if (!vestaLibraryResponse.error) {
        const libraryItems = (vestaLibraryResponse.data?.items ?? []).map(mapVestaLibraryItemToCatalogItem)
        items = mergeCatalogItems(libraryItems, mergeCatalogItems(items, disciplineFallback))
        setCatalogItems(items)
      }
    }
    return items
  }, [activeModule, workspaceReady])

  const loadAnalysisSummary = React.useCallback(async () => {
    if (!workspaceReady || !projectId || !revisionId) {
      setAnalysisPayload(null)
      return null
    }

    let response
    if (activeModule === 'electrical') {
      response = await disciplineEnginesAPI.getElectricalAnalysis(projectId, revisionId)
    } else if (activeModule === 'hydraulic') {
      response = await disciplineEnginesAPI.getHydraulicAnalysis(projectId, revisionId)
    } else if (activeModule === 'structural') {
      response = await disciplineEnginesAPI.getStructuralAnalysis(projectId, revisionId)
    } else if (activeModule === 'interior') {
      response = await disciplineEnginesAPI.getInteriorAnalysis(projectId, revisionId)
    } else {
      setAnalysisPayload(null)
      return null
    }

    if (response.error) {
      setAnalysisPayload(null)
      setErrorMessage(response.error)
      return null
    }

    setAnalysisPayload(response.data ?? null)
    return response.data ?? null
  }, [activeModule, projectId, revisionId, workspaceReady])

  const loadCoordinationSummary = React.useCallback(async () => {
    if (!collaborationProjectId || !coordinationRevisionId) {
      setCoordinationSummary(null)
      setCoordinationNotice('')
      return null
    }

    const response = await coordinationAPI.getClashes(collaborationProjectId, coordinationRevisionId)
    if (response.error) {
      setCoordinationNotice(response.error)
      return null
    }

    setCoordinationSummary(response.data ?? null)
    setCoordinationNotice('')
    return response.data ?? null
  }, [collaborationProjectId, coordinationRevisionId])

  const loadPropagationSummary = React.useCallback(async () => {
    if (!collaborationProjectId) {
      setPropagationSummary(null)
      setPropagationNotice('')
      return null
    }

    const query = coordinationRevisionId ? `?revision_id=${encodeURIComponent(coordinationRevisionId)}` : ''
    const response = await apiClient.get<any>(`/core/propagation/${encodeURIComponent(collaborationProjectId)}${query}`)
    if (response.error || response.data?.ok === false) {
      setPropagationSummary(null)
      setPropagationNotice(response.error || String(response.data?.error || 'Propagation indisponivel'))
      return null
    }

    setPropagationSummary(response.data ?? null)
    setPropagationNotice('')
    return response.data ?? null
  }, [collaborationProjectId, coordinationRevisionId])

  const heartbeatSession = React.useCallback(async () => {
    if (!collaborationProjectId) {
      return null
    }

    const response = await collaborationAPI.upsertSession(collaborationProjectId, {
      user_id: collaborationIdentity.userId,
      user_name: collaborationIdentity.userName,
      active_module: activeModule,
      active_element_id: editingElementId,
    })
    if (response.error) {
      setCollaborationNotice(response.error)
      return null
    }
    setCollaborationSummary(response.data ?? null)
    return response.data ?? null
  }, [
    activeModule,
    collaborationIdentity.userId,
    collaborationIdentity.userName,
    collaborationProjectId,
    editingElementId,
  ])

  const loadWorkspace = React.useCallback(async () => {
    const requestId = workspaceLoadSequenceRef.current + 1
    workspaceLoadSequenceRef.current = requestId
    setLoading(true)
    setErrorMessage('')
    setWarningMessage('')

    if (!workspaceReady) {
      if (requestId !== workspaceLoadSequenceRef.current) {
        return
      }
      setItemsByResource(Object.fromEntries(resources.map((resource) => [resource.key, []])))
      setSummaryPayload(null)
      setLoading(false)
      return
    }

    const resourceResults = await Promise.allSettled(
      resources.map(async (resource) => {
        if (!resource.endpoint) {
          return [resource.key, []] as const
        }
        const response = await apiClient.get<any>(resource.endpoint)
        if (response.error) {
          throw new Error(response.error)
        }
        const items = resource.extractItems
          ? resource.extractItems(response.data)
          : defaultItemsFromResponse(response.data)
        return [resource.key, items] as const
      })
    )

    if (requestId !== workspaceLoadSequenceRef.current) {
      return
    }

    const resourceErrors: string[] = []
    const resourceEntries = resourceResults.map((result, index) => {
      const resource = resources[index]
      if (result.status === 'fulfilled') {
        return result.value
      }
      const detail = result.reason instanceof Error ? result.reason.message : String(result.reason)
      resourceErrors.push(`${resource.label}: ${detail}`)
      return [resource.key, []] as const
    })

    let nextSummary: any = null
    let summaryWarning = ''
    if (summaryEndpoint) {
      const response = await apiClient.get<any>(summaryEndpoint)
      if (requestId !== workspaceLoadSequenceRef.current) {
        return
      }
      if (response.error) {
        summaryWarning = `Resumo: ${response.error}`
      } else {
        nextSummary = response.data ?? null
      }
    }

    const nextItemsByResource = mergeProjectStoreIntoResources(
      Object.fromEntries(resourceEntries),
      resources.map((resource) => resource.key)
    )
    const hasStoreBackedItems = Object.values(nextItemsByResource).some((items) => Array.isArray(items) && items.length > 0)
    if (resourceErrors.length === resources.length && !nextSummary && !hasStoreBackedItems) {
      throw new Error(resourceErrors.join(' | ') || summaryWarning || `Falha ao carregar ${title}.`)
    }
    mergeProjectItemsByResource(nextItemsByResource)
    const nextWarning = [...resourceErrors.slice(0, 3), summaryWarning].filter(Boolean).join(' | ')
    if (requestId !== workspaceLoadSequenceRef.current) {
      return
    }
    setItemsByResource(nextItemsByResource)
    setSummaryPayload(nextSummary)
    setWarningMessage(nextWarning ? `Workspace carregado com lacunas: ${nextWarning}` : '')
    setLoading(false)
  }, [mergeProjectItemsByResource, resources, summaryEndpoint, title, workspaceReady])

  React.useEffect(() => {
    let active = true

    const run = async () => {
      try {
        await loadWorkspace()
      } catch (error) {
        if (!active) {
          return
        }
        setErrorMessage(error instanceof Error ? error.message : 'Falha ao carregar modulo.')
        setLoading(false)
      }
    }

    void run()
    return () => {
      active = false
    }
  }, [loadWorkspace])

  React.useEffect(() => {
    setItemsByResource((current) =>
      mergeProjectStoreIntoResources(
        current,
        resources.map((resource) => resource.key)
      )
    )
  }, [projectRevision, resources])

  React.useEffect(() => {
    let active = true

    const run = async () => {
      const nextAnalysis = await loadAnalysisSummary()
      if (!active) {
        return
      }
      if (!nextAnalysis) {
        setAnalysisPayload(null)
      }
    }

    void run()
    return () => {
      active = false
    }
  }, [loadAnalysisSummary])

  React.useEffect(() => {
    let active = true

    const run = async () => {
      const items = await loadCatalogItems()
      if (!active) {
        return
      }
      const storedItemId =
        catalogExperience.lastSelectedByModule[activeModule] ||
        catalogExperience.lastSelectedByModule[catalogDisciplineForModule(activeModule)]
      const contextualPriorityIds = resolveCatalogContextSummary({
        items,
        moduleId: activeModule,
        viewKind: activeWorkspaceViewKind,
        workflowMode: resolveWorkflowMode(activeModule),
        selectedElementType: String(selectedViewerElement?.type || ''),
        activeResourceKey: activeResource?.key || '',
      }).priorityItemIds
      const preferredItem =
        (storedItemId ? items.find((item) => item.id === storedItemId) : null) ??
        contextualPriorityIds.map((itemId) => items.find((item) => item.id === itemId) ?? null).find(Boolean) ??
        (activeModule === 'vesta'
          ? items.find((item) => ['wall', 'walls', 'parede', 'paredes'].includes(String(item.category || '').toLowerCase()))
          : null) ??
        items.find((item) => item.discipline === catalogDisciplineForModule(activeModule)) ??
        items.find((item) => item.discipline === 'structural') ??
        items[0]
      if (publicDemo && minimalMode && normalizedActiveModule === 'vesta') {
        return
      }
      if (minimalMode && !publicDemo && clarityLockInitialActive && !selectedCatalogItemId) {
        return
      }
      if ((!selectedCatalogItemId || !items.some((item) => item.id === selectedCatalogItemId)) && preferredItem?.id) {
        handleSelectCatalogItem(preferredItem, { silent: true })
      }
    }

    void run()
    return () => {
      active = false
    }
  }, [
    activeModule,
    activeResource?.key,
    activeWorkspaceViewKind,
    catalogExperience.lastSelectedByModule,
    clarityLockInitialActive,
    handleSelectCatalogItem,
    loadCatalogItems,
    minimalMode,
    normalizedActiveModule,
    publicDemo,
    selectedCatalogItemId,
    selectedViewerElement?.type,
  ])

  React.useEffect(() => {
    if (activeResource) {
      setFormValues(buildInitialValues(activeResource))
    }
  }, [activeResource])

  React.useEffect(() => {
    if (!publicDemo || !minimalMode || normalizedActiveModule !== 'vesta') {
      return
    }
    releaseClarityLock()
    handleClearCatalogSelection()
    setMinimalBrowserVisible(false)
    setMinimalPropertiesVisible(false)
  }, [handleClearCatalogSelection, minimalMode, normalizedActiveModule, publicDemo, releaseClarityLock])

  React.useEffect(() => {
    if (!publicDemo || !minimalMode || !['interior', 'naiade'].includes(normalizedActiveModule)) {
      return
    }
    setClarityLockReleased(true)
    setMinimalBrowserVisible(true)
    setMinimalPropertiesVisible(false)
    if (!selectedCatalogItemId && moduleCatalogItems[0]?.id) {
      handleSelectCatalogItem(moduleCatalogItems[0], { silent: true })
    }
  }, [handleSelectCatalogItem, minimalMode, moduleCatalogItems, normalizedActiveModule, publicDemo, selectedCatalogItemId])

  React.useEffect(() => {
    if (!selectedCatalogItem) {
      setCatalogAuthoringSelection(null)
      return
    }

    const dimensions = recordValue(selectedCatalogItem.dimensions)
    const defaultParameters = recordValue(selectedCatalogItem.default_parameters)
    const materialProfile = recordValue(selectedCatalogItem.material_profile)

    setCatalogAuthoringSelection({
      moduleId: activeModule,
      itemId: selectedCatalogItem.id,
      itemLabel: String(selectedCatalogItem.name || selectedCatalogItem.item_id || selectedCatalogItem.id),
      familyLabel: String(
        selectedCatalogItem.family_id ||
          selectedCatalogItem.family_type ||
          selectedCatalogItem.category ||
          selectedCatalogItem.name ||
          selectedCatalogItem.id
      ),
      typeLabel: String(
        selectedCatalogItem.family_type ||
          selectedCatalogItem.technical_name ||
          selectedCatalogItem.name ||
          selectedCatalogItem.item_id ||
          selectedCatalogItem.id
      ),
      categoryLabel: String(selectedCatalogItem.category || ''),
      sourceLabel: String(
        selectedCatalogItem.source_type || selectedCatalogItem.manufacturer || 'catalog'
      ),
      ifcClass: firstStringValue(selectedCatalogItem.ifc_class),
      sinapiCode: firstStringValue(selectedCatalogItem.sinapi_code),
      lodLabel: firstStringValue(selectedCatalogItem.lod),
      materialLabel: firstStringValue(
        materialProfile?.label,
        materialProfile?.material_label,
        materialProfile?.material_id,
        defaultParameters?.material_preset
      ),
      heightM: firstNumericValue(
        dimensions?.height,
        defaultParameters?.height_m,
        defaultParameters?.wall_height_m
      ),
      thicknessM: firstNumericValue(
        dimensions?.thickness,
        defaultParameters?.thickness_m,
        defaultParameters?.wall_thickness_m
      ),
      catalogSnapshot: {
        family_id: selectedCatalogItem.family_id || null,
        family_type: selectedCatalogItem.family_type || null,
        category: selectedCatalogItem.category || null,
        ifc_class: selectedCatalogItem.ifc_class || null,
        sinapi_code: selectedCatalogItem.sinapi_code || null,
        lod: selectedCatalogItem.lod ?? null,
        manufacturer: selectedCatalogItem.manufacturer || null,
        technical_name: selectedCatalogItem.technical_name || null,
        technical_spec_path: selectedCatalogItem.technical_spec_path || null,
        source_type: selectedCatalogItem.source_type || null,
        material_profile: selectedCatalogItem.material_profile || null,
        cost_composition: selectedCatalogItem.cost_composition || null,
        dimensions: selectedCatalogItem.dimensions || null,
        performance_fields: selectedCatalogItem.performance_fields || null,
        maintenance_data: selectedCatalogItem.maintenance_data || null,
        abnt_norms_applicable: selectedCatalogItem.abnt_norms_applicable || [],
        rules_applicable: selectedCatalogItem.rules_applicable || [],
        preview_asset: selectedCatalogItem.preview_asset || null,
        thumbnail: selectedCatalogItem.thumbnail || null,
      },
      placementHint:
        activeModule === 'vesta'
          ? 'Selecione a familia/tipo no catalogo e desenhe no canvas.'
          : 'Selecione a familia/tipo e insira no workspace ativo.',
      readyToDraw: workspaceReady,
    })
  }, [activeModule, selectedCatalogItem, setCatalogAuthoringSelection, workspaceReady])

  React.useEffect(() => {
    if (!collaborationProjectId) {
      setCollaborationSummary(null)
      setCollaborationNotice('')
      return
    }

    let active = true
    const intervalId = window.setInterval(() => {
      if (active) {
        void heartbeatSession()
      }
    }, 15000)

    void heartbeatSession()
    return () => {
      active = false
      window.clearInterval(intervalId)
      void collaborationAPI.leaveSession(collaborationProjectId, collaborationIdentity.userId)
    }
  }, [collaborationIdentity.userId, collaborationProjectId, heartbeatSession])

  React.useEffect(() => {
    if (!collaborationProjectId) {
      return
    }
    void heartbeatSession()
  }, [collaborationProjectId, heartbeatSession])

  React.useEffect(() => {
    void loadCollaborationSummary()
  }, [loadCollaborationSummary])

  React.useEffect(() => {
    void loadReviewSummary()
  }, [loadReviewSummary])

  React.useEffect(() => {
    void loadCoordinationSummary()
  }, [loadCoordinationSummary])

  React.useEffect(() => {
    void loadPropagationSummary()
  }, [loadPropagationSummary])

  const reviewDisciplines = React.useMemo(() => {
    const disciplines = new Set<string>()
    ;(reviewSummary?.reviews ?? []).forEach((review) => {
      if (review.discipline) {
        disciplines.add(review.discipline)
      }
    })
    return ['all', ...Array.from(disciplines).sort()]
  }, [reviewSummary?.reviews])

  const visibleReviews = React.useMemo(() => {
    const reviews = reviewSummary?.reviews ?? []
    if (reviewFilterDiscipline === 'all') {
      return reviews
    }
    return reviews.filter((review) => review.discipline === reviewFilterDiscipline)
  }, [reviewFilterDiscipline, reviewSummary?.reviews])

  React.useEffect(() => {
    if (!visibleReviews.length) {
      setSelectedReviewId(null)
      setSelectedCommentId(null)
      return
    }

    const stillSelected = visibleReviews.some((review) => review.review_id === selectedReviewId)
    if (!stillSelected) {
      setSelectedReviewId(visibleReviews[0].review_id)
      setSelectedCommentId(visibleReviews[0].comments[0]?.comment_id ?? null)
    }
  }, [selectedReviewId, visibleReviews])

  const selectedReview = React.useMemo(
    () => visibleReviews.find((review) => review.review_id === selectedReviewId) ?? visibleReviews[0] ?? null,
    [selectedReviewId, visibleReviews]
  )

  React.useEffect(() => {
    if (!selectedReview) {
      setSelectedCommentId(null)
      return
    }

    const commentStillSelected = selectedReview.comments.some(
      (comment) => comment.comment_id === selectedCommentId
    )
    if (!commentStillSelected) {
      setSelectedCommentId(selectedReview.comments[0]?.comment_id ?? null)
    }
  }, [selectedCommentId, selectedReview])

  const selectedComment = React.useMemo(
    () =>
      selectedReview?.comments.find((comment) => comment.comment_id === selectedCommentId) ??
      selectedReview?.comments[0] ??
      null,
    [selectedCommentId, selectedReview]
  )

  const coordinationDisciplines = React.useMemo(() => {
    const disciplines = new Set<string>()
    ;(coordinationSummary?.clashes ?? []).forEach((clash) => {
      if (clash.source_discipline) {
        disciplines.add(clash.source_discipline)
      }
      if (clash.target_discipline) {
        disciplines.add(clash.target_discipline)
      }
    })
    return ['all', ...Array.from(disciplines).sort()]
  }, [coordinationSummary?.clashes])

  const visibleClashes = React.useMemo(() => {
    return (coordinationSummary?.clashes ?? []).filter((clash) => {
      const disciplineMatch =
        coordinationFilterDiscipline === 'all' ||
        clash.source_discipline === coordinationFilterDiscipline ||
        clash.target_discipline === coordinationFilterDiscipline
      const severityMatch =
        coordinationFilterSeverity === 'all' || clash.severity === coordinationFilterSeverity
      const statusMatch = coordinationFilterStatus === 'all' || clash.status === coordinationFilterStatus
      return disciplineMatch && severityMatch && statusMatch
    })
  }, [
    coordinationFilterDiscipline,
    coordinationFilterSeverity,
    coordinationFilterStatus,
    coordinationSummary?.clashes,
  ])

  React.useEffect(() => {
    if (!visibleClashes.length) {
      setSelectedClashId(null)
      return
    }

    const stillSelected = visibleClashes.some((clash) => clash.clash_id === selectedClashId)
    if (!stillSelected) {
      setSelectedClashId(visibleClashes[0].clash_id)
    }
  }, [selectedClashId, visibleClashes])

  const selectedClash = React.useMemo(
    () => visibleClashes.find((clash) => clash.clash_id === selectedClashId) ?? visibleClashes[0] ?? null,
    [selectedClashId, visibleClashes]
  )

  const metrics = React.useMemo(
    () => getMetrics(summaryPayload, itemsByResource),
    [getMetrics, itemsByResource, summaryPayload]
  )
  const baseSceneData = React.useMemo(
    () => buildScene(itemsByResource),
    [buildScene, itemsByResource]
  )
  const centralBimSceneData = React.useMemo(() => {
    if (normalizedActiveModule === 'vesta') {
      return { elements: [], totalElements: 0 }
    }
    const snapshot = getProjectSceneSnapshot()
    const central = buildVestaProxyScene(snapshot)
    const elements = (central.elements ?? []).map((element) => ({
      ...element,
      layer: element.layer || 'central-ifc',
      discipline: element.discipline || 'architecture',
      properties: {
        ...(element.properties ?? {}),
        layer: element.layer || 'central-ifc',
        central_ifc: true,
      },
    }))
    return {
      ...central,
      elements,
      totalElements: elements.length,
    }
  }, [normalizedActiveModule, projectRevision])
  const sceneData = React.useMemo(() => {
    const rawBaseElements = Array.isArray(baseSceneData?.elements) ? baseSceneData.elements : []
    const centralElements = Array.isArray(centralBimSceneData?.elements) ? centralBimSceneData.elements : []
    const existingBaseIds = new Set(rawBaseElements.map((element) => String(element?.id || '')))
    const baseElements = [
      ...centralElements.filter((element) => !existingBaseIds.has(String(element?.id || ''))),
      ...rawBaseElements,
    ]
    const baseWithCentral =
      centralElements.length > 0
        ? {
            ...baseSceneData,
            elements: baseElements,
            totalElements: baseElements.length,
          }
        : baseSceneData
    if (!selectedClash) {
      return baseWithCentral
    }

    const existingIds = new Set(baseElements.map((element) => String(element?.id || '')))
    const coordinationElements = [
      buildCoordinationProxyElement(
        selectedClash.source_element_id,
        selectedClash.source_element_type || 'coordination-proxy',
        selectedClash.source_discipline,
        selectedClash.source_bounds
      ),
      buildCoordinationProxyElement(
        selectedClash.target_element_id,
        selectedClash.target_element_type || 'coordination-proxy',
        selectedClash.target_discipline,
        selectedClash.target_bounds
      ),
    ].filter((element): element is NonNullable<typeof element> => {
      if (!element) {
        return false
      }
      return !existingIds.has(String(element.id))
    })

    return {
      ...baseWithCentral,
      elements: [...baseElements, ...coordinationElements],
      totalElements: baseElements.length + coordinationElements.length,
    }
  }, [baseSceneData, centralBimSceneData, selectedClash])
  const sceneElements = React.useMemo(
    () => (Array.isArray(sceneData?.elements) ? sceneData.elements : []),
    [sceneData]
  )
  const sceneAuthoringElementCount = React.useMemo(
    () => countAuthoringSceneElements(sceneElements, normalizedActiveModule),
    [normalizedActiveModule, sceneElements]
  )
  React.useEffect(() => {
    if (!selectedViewerElement?.id) {
      return
    }
    const matched = sceneElements.find((element) => String(element?.id || '') === String(selectedViewerElement.id))
    if (!matched) {
      setEditingElementId((current) => (current === String(selectedViewerElement.id) ? null : current))
      setHoveredViewerElementId((current) => (current === String(selectedViewerElement.id) ? null : current))
      setSelectedViewerElement(null)
      return
    }
    if (selectionElementSignature(matched) !== selectionElementSignature(selectedViewerElement)) {
      setSelectedViewerElement(matched)
    }
  }, [sceneElements, selectedViewerElement])
  React.useEffect(() => {
    if (!hoveredViewerElementId) {
      return
    }
    const stillVisible = sceneElements.some((element) => String(element?.id || '') === hoveredViewerElementId)
    if (!stillVisible) {
      setHoveredViewerElementId(null)
    }
  }, [hoveredViewerElementId, sceneElements])
  React.useEffect(() => {
    if (!pendingViewerSelectionIds.length) {
      return
    }

    const matched = pendingViewerSelectionIds
      .map((id) => sceneElements.find((element) => String(element?.id || '') === id) ?? null)
      .find((element): element is any => Boolean(element))

    if (!matched) {
      return
    }

    setSelectedViewerElement(matched)
    if (minimalMode) {
      setMinimalBrowserVisible(false)
      setMinimalPropertiesVisible(true)
    }
    const matchedElementId = String(matched?.id || '')
    const selectionTarget = resolveWorkspaceSelectionTarget({
      resources,
      itemsByResource,
      activeResource,
      selectedViewerElement: matched,
    })
    if (selectionTarget && selectionTarget.resource.key !== activeResourceKey) {
      setActiveResourceKey(selectionTarget.resource.key)
    }
    setEditingElementId(matchedElementId || null)
    setReviewFormValues((current) => ({
      ...current,
      discipline: current.discipline || String(matched?.discipline || matched?.properties?.discipline || activeModule),
      elementId: matchedElementId,
    }))
    focusViewerSurface()
    setPendingViewerSelectionIds([])
  }, [
    activeModule,
    activeResource,
    activeResourceKey,
    focusViewerSurface,
    itemsByResource,
    minimalMode,
    pendingViewerSelectionIds,
    resources,
    sceneElements,
  ])
  const activeItems = activeResource ? itemsByResource[activeResource.key] ?? [] : []
  const locksByElementId = React.useMemo(() => {
    const map = new Map<string, CollaborationLockState>()
    ;(collaborationSummary?.locks ?? []).forEach((lock) => {
      map.set(String(lock.element_id), lock)
    })
    return map
  }, [collaborationSummary?.locks])
  const viewerCollaboration = React.useMemo(() => {
    if (!collaborationSummary && !collaborationProjectId) {
      return null
    }
    return {
      ...(collaborationSummary ?? {
        project_id: collaborationProjectId,
        updated_at: '',
        active_users: [],
        active_user_count: 0,
        locks: [],
        lock_count: 0,
        last_editor: null,
      }),
      current_user_id: collaborationIdentity.userId,
      warning_message: collaborationNotice || undefined,
      editing_element_id: editingElementId,
    }
  }, [
    collaborationIdentity.userId,
    collaborationNotice,
    collaborationProjectId,
    collaborationSummary,
    editingElementId,
  ])
  const viewerCoordination = React.useMemo(() => {
    if (!coordinationSummary) {
      return null
    }

    return {
      active_revision_id: coordinationSummary.revision_id,
      clash_count: coordinationSummary.clash_count,
      open_clash_count: coordinationSummary.status_counts?.open ?? 0,
      focused_clash_id: selectedClash?.clash_id ?? null,
      focused_severity: selectedClash?.severity ?? null,
      focused_status: selectedClash?.status ?? null,
      highlighted_elements: selectedClash
        ? [
            {
              element_id: selectedClash.source_element_id,
              clash_id: selectedClash.clash_id,
              role: 'source' as const,
              severity: selectedClash.severity,
              status: selectedClash.status,
              focused: true,
            },
            {
              element_id: selectedClash.target_element_id,
              clash_id: selectedClash.clash_id,
              role: 'target' as const,
              severity: selectedClash.severity,
              status: selectedClash.status,
              focused: true,
            },
          ]
        : [],
    }
  }, [coordinationSummary, selectedClash])
  const viewerReview = React.useMemo(() => {
    if (!reviewSummary) {
      return null
    }

    return {
      active_revision_id: selectedReview?.revision_id ?? reviewSummary.latest_revision_id ?? null,
      active_review_id: selectedReview?.review_id ?? null,
      review_status: selectedReview?.status ?? null,
      comment_count: reviewSummary.comment_count,
      open_comment_count: reviewSummary.open_comment_count,
      focused_element_id:
        selectedComment?.element_id ??
        selectedReview?.highlighted_element_ids?.[0] ??
        (reviewFormValues.elementId || null),
      highlighted_elements: reviewSummary.reviews.flatMap((review) =>
        review.comments
          .filter((comment) => comment.highlightable && comment.element_id)
          .map((comment) => ({
            element_id: String(comment.element_id),
            status: comment.status,
            review_status: review.status,
            discipline: review.discipline,
          }))
      ),
    }
  }, [
    reviewFormValues.elementId,
    reviewSummary,
    selectedComment?.element_id,
    selectedReview?.highlighted_element_ids,
    selectedReview?.review_id,
    selectedReview?.revision_id,
    selectedReview?.status,
  ])
  const viewerAnalysis = React.useMemo(() => {
    if (!analysisPayload) {
      return mutationHighlights.length
        ? {
            discipline: activeModule,
            warnings: [],
            issue_groups: [],
            severity_counts: {},
            highlighted_elements: mutationHighlights,
          }
        : null
    }
    return {
      discipline: analysisPayload.discipline,
      warnings: analysisPayload.warnings ?? [],
      issue_groups: analysisPayload.issue_groups ?? [],
      severity_counts: analysisPayload.severity_counts ?? {},
      highlighted_elements: mergedAnalysisHighlights,
    }
  }, [activeModule, analysisPayload, mergedAnalysisHighlights, mutationHighlights])
  const selectedAnalysisHighlight = React.useMemo(
    () =>
      selectedViewerElement?.id
        ? analysisHighlightMap.get(String(selectedViewerElement.id)) ?? null
        : null,
    [analysisHighlightMap, selectedViewerElement?.id]
  )
  const propagationRelationships = React.useMemo(
    () => (Array.isArray(propagationSummary?.relationships) ? propagationSummary.relationships : []),
    [propagationSummary?.relationships]
  )
  const propagationModules = React.useMemo(() => {
    const modules = new Set<string>()
    propagationRelationships.forEach((relationship) => {
      modules.add(String(relationship?.source_module || 'vesta'))
      modules.add(String(relationship?.target_module || 'unknown'))
    })
    return Array.from(modules).sort()
  }, [propagationRelationships])
  const complianceSummary = React.useMemo(
    () =>
      summaryPayload?.compliance && typeof summaryPayload.compliance === 'object'
        ? summaryPayload.compliance
        : null,
    [summaryPayload?.compliance]
  )
  const sharedModelSummary = React.useMemo(
    () =>
      summaryPayload?.shared_model && typeof summaryPayload.shared_model === 'object'
        ? summaryPayload.shared_model
        : null,
    [summaryPayload?.shared_model]
  )
  const trustIndicators = React.useMemo(() => {
    const highSeverity = Number(analysisPayload?.severity_counts?.high ?? 0)
    const mediumSeverity = Number(analysisPayload?.severity_counts?.medium ?? 0)
    const warnings = Array.isArray(analysisPayload?.warnings) ? analysisPayload.warnings.length : 0
    const complianceStatus = String(
      summaryPayload?.summary?.compliance_status ||
        complianceSummary?.compliance_status ||
        'pending'
    ).toLowerCase()
    const sharedModelStatus = String(
      summaryPayload?.summary?.shared_model_status ||
        sharedModelSummary?.shared_model_status ||
        ''
    ).toLowerCase()
    const propagationStatuses = propagationRelationships.map((relationship) =>
      String(relationship?.status || '').toLowerCase()
    )

    const solverConfidence =
      !workspaceReady
        ? { label: 'Solver confidence', level: 'blocked', detail: 'workspace bloqueado para edicao real' }
        : highSeverity > 0
          ? { label: 'Solver confidence', level: 'low', detail: `${highSeverity} highlight(s) critic(o/a)s ativos` }
          : mediumSeverity > 0 || warnings > 0
            ? { label: 'Solver confidence', level: 'guarded', detail: `${mediumSeverity || warnings} alerta(s) pedem revisao` }
            : { label: 'Solver confidence', level: 'high', detail: 'analysis sem bloqueio critico no estado atual' }

    const constraintStability =
      sharedModelStatus.includes('missing') || highSeverity > 0
        ? { label: 'Constraint stability', level: 'blocked', detail: sharedModelStatus || 'constraints com conflito ativo' }
        : sharedModelStatus.includes('partial') || mediumSeverity > 0
          ? { label: 'Constraint stability', level: 'guarded', detail: sharedModelStatus || 'constraints com atencao' }
          : { label: 'Constraint stability', level: 'stable', detail: 'shared_model e highlights sem instabilidade critica' }

    const moduleReadiness =
      !workspaceReady
        ? { label: 'Module readiness', level: 'blocked', detail: workspaceDisabledReason || 'contexto incompleto' }
        : complianceStatus === 'ready' || complianceStatus === 'compliant'
          ? { label: 'Module readiness', level: 'ready', detail: `compliance ${complianceStatus}` }
          : complianceStatus === 'pending' || complianceStatus === 'warning'
            ? { label: 'Module readiness', level: 'guarded', detail: `compliance ${complianceStatus}` }
            : { label: 'Module readiness', level: 'blocked', detail: `compliance ${complianceStatus || 'indisponivel'}` }

    const propagationState =
      propagationStatuses.some((status) => status === 'blocked' || status === 'stale')
        ? { label: 'Propagation status', level: 'blocked', detail: `${propagationRelationships.length} relacao(oes) com bloqueio` }
        : propagationRelationships.length > 0
          ? { label: 'Propagation status', level: 'stable', detail: `${propagationRelationships.length} relacao(oes) entre modulos` }
          : { label: 'Propagation status', level: 'guarded', detail: propagationNotice || 'sem relacao ativa carregada' }

    const editFeedback = lastMutationSummary
      ? {
          label: 'Edit feedback',
          level: lastMutationSummary.affectedCount > 1 ? 'stable' : 'guarded',
          detail: lastMutationSummary.detail,
        }
      : {
          label: 'Edit feedback',
          level: 'guarded',
          detail: 'sem mutacao recente persistida no canvas compartilhado',
        }

    return [solverConfidence, constraintStability, moduleReadiness, propagationState, editFeedback]
  }, [
    analysisPayload?.severity_counts?.high,
    analysisPayload?.severity_counts?.medium,
    analysisPayload?.warnings,
    complianceSummary?.compliance_status,
    lastMutationSummary,
    propagationNotice,
    propagationRelationships,
    sharedModelSummary?.shared_model_status,
    summaryPayload?.summary?.compliance_status,
    summaryPayload?.summary?.shared_model_status,
    workspaceDisabledReason,
    workspaceReady,
  ])
  const viewerEditingSurface = React.useMemo(
    () =>
      selectedViewerElement?.id
        ? {
            enabled: true,
            mode: viewerTransformMode,
            snapLabel: 'snap 0.5m + alinhamento contextual',
            constraintLabel: authoringKit?.modifyTools?.length
              ? `Constraints basicas: ${authoringKit.modifyTools.slice(0, 2).join(' | ')}`
              : 'Move, rotate, scale e align seguros',
            selectedLabel: `${title} | ${String(selectedViewerElement.id)}`,
          }
        : null,
    [authoringKit?.modifyTools, selectedViewerElement?.id, title, viewerTransformMode]
  )
  const workflowNextActions = React.useMemo(() => {
    const actions: string[] = []
    ;(analysisPayload?.issue_groups ?? []).forEach((group) => {
      ;(group.next_actions ?? []).forEach((action) => {
        if (action && !actions.includes(action)) {
          actions.push(action)
        }
      })
    })
    return actions.slice(0, 4)
  }, [analysisPayload?.issue_groups])
  const workflowPresetSuggestions = React.useMemo(() => {
    const suggestions: CatalogItem[] = []
    const pushById = (itemId: string) => {
      const item = catalogIndex.get(itemId)
      if (item && !suggestions.find((entry) => entry.id === item.id)) {
        suggestions.push(item)
      }
    }

    if (activeModule === 'interior') {
      pushById('preset-wall-layered-br')
      pushById('preset-door-standard-br')
      pushById('preset-window-standard-br')
      pushById('template-kitchen-complete-br')
    }
    if (activeModule === 'electrical') {
      pushById('template-electrical-circuit-basic')
    }
    if (activeModule === 'hydraulic') {
      pushById('template-hydraulic-network-basic')
      pushById('template-bathroom-complete-br')
    }
    if (selectedViewerElement?.properties?.host_id == null && String(selectedViewerElement?.type || '').toLowerCase() === 'door') {
      pushById('preset-wall-layered-br')
    }
    if (selectedViewerElement?.properties?.host_id == null && String(selectedViewerElement?.type || '').toLowerCase() === 'window') {
      pushById('preset-wall-layered-br')
    }
    return suggestions.slice(0, 4)
  }, [activeModule, catalogIndex, selectedViewerElement?.properties?.host_id, selectedViewerElement?.type])
  const workflowCommands = React.useMemo(() => {
    const commands: Array<{ label: string; item: CatalogItem }> = []
    const push = (label: string, itemId: string) => {
      const item = catalogIndex.get(itemId)
      if (item && !commands.find((entry) => entry.item.id === item.id)) {
        commands.push({ label, item })
      }
    }

    if (activeModule === 'electrical') {
      push('Inserir tomada', 'electrical-fixture-outlet')
      push('Criar circuito automaticamente', 'template-electrical-circuit-basic')
    }
    if (activeModule === 'hydraulic') {
      push('Gerar rede hidraulica', 'template-hydraulic-network-basic')
      push('Inserir fixture hidraulico', 'hydraulic-fixture-tap')
    }
    if (activeModule === 'structural') {
      push('Criar pilar guiado', 'structural-column-guided')
    }
    if (activeModule === 'interior') {
      push('Criar parede com composicao', 'preset-wall-layered-br')
      push('Inserir porta padrao', 'preset-door-standard-br')
      push('Inserir janela padrao', 'preset-window-standard-br')
    }

    return commands.slice(0, 4)
  }, [activeModule, catalogIndex])
  const predictableUxActions = React.useMemo(
    () => [
      {
        label: 'Selecionar',
        detail: selectedViewerElement?.id ? `ativo em ${String(selectedViewerElement.id)}` : 'use o viewer para focar um elemento',
      },
      {
        label: 'Editar',
        detail: selectedViewerElement?.id ? 'inspector a direita pronto para salvar' : 'o inspector abre quando houver selecao',
      },
      {
        label: 'Inserir',
        detail: activeResource?.label ? `formulario + ${activeResource.label}` : 'formulario do recurso ativo',
      },
      {
        label: 'Catalogo',
        detail: 'arraste para o viewer ou insira com um clique',
      },
    ],
    [activeResource?.label, selectedViewerElement?.id]
  )
  const genericWorkspaceState = React.useMemo<WorkspaceStateDescriptor | null>(() => {
    if (loading) {
      return {
        kind: 'loading',
        title: `Carregando ${title}`,
        detail: 'Sincronizando canvas, browser e palette com os contratos ativos do workspace.',
      }
    }

    if (!workspaceReady) {
      return {
        kind: 'needs_publish_revision',
        title: `${title} aguardando contexto valido`,
        detail:
          workspaceDisabledReason ||
          'Defina um contexto real de projeto e revisao antes de liberar edicao, analise e persistencia.',
        emphasis: 'O bloqueio permanece explicito para evitar fallback oculto.',
      }
    }

    if (errorMessage) {
      return classifyWorkspaceError(title, errorMessage)
    }

    if (warningMessage && sceneAuthoringElementCount === 0) {
      return {
        kind: 'validation_warning',
        title: `${title} carregado com atencao`,
        detail: warningMessage,
        emphasis: 'O workspace manteve a leitura explicita da lacuna em vez de esconder contratos incompletos.',
      }
    }

    if (minimalMode && !publicDemo && normalizedActiveModule === 'vesta' && !selectedCatalogItem) {
      return {
        kind: 'needs_catalog_selection',
        title: 'Escolha um tipo no catalogo para desenhar',
        detail: 'O Vesta esta pronto para o fluxo catalog-first.',
        emphasis: 'Escolha um item do catalogo e depois desenhe no canvas.',
        actions: catalogContextSummary.priorityItemIds[0]
          ? [
              {
                label: 'Armar catalogo',
                onClick: () =>
                  armPriorityCatalogItem(
                    catalogContextSummary.priorityItemIds[0],
                    'Catalogo armado para iniciar a primeira parede no Vesta.'
                  ),
                variant: 'default',
              },
            ]
          : undefined,
      }
    }

    if (sceneAuthoringElementCount === 0) {
      if (publicDemo && minimalMode && ['interior', 'naiade'].includes(normalizedActiveModule)) {
        const demoHeroCopy = resolveModuleHeroCopy(normalizedActiveModule, title)
        return {
          kind: 'ready_to_author',
          title: demoHeroCopy.title,
          detail: selectedCatalogItem
            ? 'Mova o cursor no canvas para ver o preview. Clique para confirmar.'
            : demoHeroCopy.detail,
          emphasis: selectedCatalogItem
            ? `Item ativo: ${String(selectedCatalogItem.name || selectedCatalogItem.family_id || selectedCatalogItem.id)}.`
            : 'Escolha um item no catalogo e posicione no canvas.',
        }
      }
      return {
        kind: 'ready_to_author',
        title: `${title} pronto para o primeiro elemento`,
        detail: 'Canvas limpo, browser sincronizado e palette pronta para modelagem real.',
        emphasis:
          minimalMode && normalizedActiveModule === 'vesta'
            ? 'Clique no canvas para iniciar a primeira parede.'
            : 'Use o formulario, o catalogo ou a ferramenta do modulo para inserir o primeiro elemento.',
        actions: catalogContextSummary.priorityItemIds[0]
          ? [
              {
                label: 'Usar tipo sugerido',
                onClick: () =>
                  armPriorityCatalogItem(
                    catalogContextSummary.priorityItemIds[0],
                    `Catalogo armado com o tipo sugerido para ${title}.`
                  ),
                variant: 'default',
              },
            ]
          : undefined,
      }
    }

    if (!selectedViewerElement) {
      return {
        kind: 'no_selection',
        title: 'Nenhum elemento selecionado',
        detail: 'Selecione um item no canvas ou no browser para editar parametros, relacoes e metadata BIM.',
        actions: [
          {
            label: 'Focar catalogo',
            onClick: () => setStatusMessage(`Catalogo contextual ativo para ${title}. Selecione um tipo ou um elemento no canvas.`),
            variant: 'outline',
          },
        ],
      }
    }

    return null
  }, [
    errorMessage,
    loading,
    minimalMode,
    normalizedActiveModule,
    publicDemo,
    sceneAuthoringElementCount,
    selectedCatalogItem,
    selectedViewerElement,
    title,
    warningMessage,
    workspaceDisabledReason,
    workspaceReady,
    armPriorityCatalogItem,
    catalogContextSummary.priorityItemIds,
  ])
  const effectiveWorkspaceState = workspaceState ?? genericWorkspaceState
  const hiddenTechnicalMessage = errorMessage || warningMessage || effectiveWorkspaceState?.detail || ''
  const hiddenTechnicalIssue =
    minimalMode &&
    (Boolean(errorMessage) ||
      Boolean(warningMessage) ||
      effectiveWorkspaceState?.kind === 'backend_unavailable' ||
      effectiveWorkspaceState?.kind === 'real_error') &&
    isProductSurfaceTechnicalErrorMessage(hiddenTechnicalMessage)
  const visibleWorkspaceState = hiddenTechnicalIssue ? null : effectiveWorkspaceState
  const clarityLockInitialState = clarityLockInitialActive && sceneAuthoringElementCount === 0
  const minimalCanvasErrorState =
    minimalMode &&
    visibleWorkspaceState != null &&
    ['backend_unavailable', 'real_error'].includes(visibleWorkspaceState.kind)
  const showCanvasWorkspaceState =
    visibleWorkspaceState != null &&
    !clarityLockInitialState &&
    !minimalCanvasErrorState &&
    (workspaceState != null || visibleWorkspaceState.kind !== 'ready_to_author' || sceneAuthoringElementCount === 0)
  const showWorkflowWorkspaceState =
    visibleWorkspaceState != null &&
    !clarityLockInitialState &&
    (workspaceState != null ||
      ['loading', 'needs_publish_revision', 'needs_catalog_selection', 'backend_unavailable', 'validation_warning', 'real_error'].includes(
        visibleWorkspaceState.kind
      ) ||
      sceneAuthoringElementCount === 0)
  const showBrowserWorkspaceState =
    visibleWorkspaceState != null &&
    !clarityLockInitialState &&
    ['loading', 'needs_publish_revision', 'needs_catalog_selection', 'backend_unavailable', 'validation_warning', 'real_error'].includes(
      visibleWorkspaceState.kind
    )
  const showPaletteWorkspaceState =
    visibleWorkspaceState != null &&
    (showBrowserWorkspaceState || visibleWorkspaceState.kind === 'no_selection')

  React.useEffect(() => {
    if (!minimalMode) {
      setMinimalBrowserVisible(true)
      setMinimalPropertiesVisible(true)
      setClarityLockReleased(true)
      return
    }
    setClarityLockReleased(false)
    setMinimalBrowserVisible(true)
    setMinimalPropertiesVisible(false)
  }, [clarityLockStorageKey, minimalMode, normalizedActiveModule])

  React.useEffect(() => {
    if (!minimalMode || !selectedViewerElement?.id || minimalPropertiesVisible) {
      return
    }
    setMinimalPropertiesVisible(true)
  }, [minimalMode, minimalPropertiesVisible, selectedViewerElement?.id])

  React.useEffect(() => {
    const message = hiddenTechnicalIssue ? hiddenTechnicalMessage : ''
    if (!message) {
      hiddenTechnicalIssueRef.current = null
      return
    }
    if (hiddenTechnicalIssueRef.current === message) {
      return
    }
    hiddenTechnicalIssueRef.current = message
    pushLog({
      source: `${title} debug`,
      level: 'warning',
      message,
    })
  }, [hiddenTechnicalIssue, hiddenTechnicalMessage, pushLog, title])

  React.useEffect(() => {
    if (!minimalMode || !hiddenTechnicalIssue) {
      return
    }
    toasts
      .filter((toast) => toast.source === title)
      .forEach((toast) => dismissToast(toast.id))
  }, [dismissToast, hiddenTechnicalIssue, minimalMode, title, toasts])

  React.useEffect(() => {
    if (!minimalMode) {
      surfacedStatusToastRef.current = null
      surfacedWarningToastRef.current = null
      surfacedErrorToastRef.current = null
      return
    }

    const statusMessageIsContextual = /catalogo armado|preparado no catalogo|preparado para o contexto|priorizado para iniciar|browser sincronizado/i.test(
      statusMessage
    )
    const warningMessageIsTechnical = isProductSurfaceTechnicalErrorMessage(warningMessage)

    if (statusMessage && !statusMessageIsContextual && surfacedStatusToastRef.current !== statusMessage) {
      surfacedStatusToastRef.current = statusMessage
      pushToast({
        source: title,
        level: 'success',
        message: statusMessage,
      })
    }

    if (
      warningMessage &&
      !clarityLockInitialState &&
      !hiddenTechnicalIssue &&
      !warningMessageIsTechnical &&
      surfacedWarningToastRef.current !== warningMessage
    ) {
      surfacedWarningToastRef.current = warningMessage
      pushToast({
        source: title,
        level: 'warning',
        message: warningMessage,
      })
    }

    if (errorMessage && !clarityLockInitialState && !hiddenTechnicalIssue && surfacedErrorToastRef.current !== errorMessage) {
      surfacedErrorToastRef.current = errorMessage
      pushToast({
        source: title,
        level: 'error',
        message: errorMessage,
      })
    }
  }, [clarityLockInitialState, errorMessage, hiddenTechnicalIssue, minimalMode, pushToast, statusMessage, title, warningMessage])

  const shouldShowSharedMinervaPanel = React.useMemo(
    () => ['electrical', 'hydraulic', 'structural', 'interior', 'naiade', 'stadium', 'flora', 'topos', 'apolo'].includes(normalizedActiveModule),
    [normalizedActiveModule]
  )
  const sharedMinervaMessage = React.useMemo(() => {
    const circuitCount = Array.isArray(itemsByResource.circuits) ? itemsByResource.circuits.length : 0
    const networkCount = Array.isArray(itemsByResource.networks) ? itemsByResource.networks.length : 0
    const analysisCount = Array.isArray(itemsByResource.analyses) ? itemsByResource.analyses.length : 0
    const layoutCount = Array.isArray(itemsByResource.layouts) ? itemsByResource.layouts.length : 0
    if (normalizedActiveModule === 'electrical') {
      return circuitCount
        ? `Jupiter abriu com ${circuitCount} circuito(s); Minerva agora acompanha pontos, condutos e revisao para sugerir o proximo fechamento real.`
        : 'Jupiter abriu sem circuitos ativos; Minerva recomenda iniciar o quadro/circuito antes de seguir para pontos e condutos.'
    }
    if (normalizedActiveModule === 'hydraulic') {
      return networkCount
        ? `Netuno abriu com ${networkCount} rede(s); Minerva prioriza fixtures, segmentos e publish de revisao para manter a leitura hidraulica confiavel.`
        : 'Netuno abriu sem rede ativa; Minerva recomenda iniciar a rede e o fixture de consumo antes da validacao de pressao.'
    }
    if (normalizedActiveModule === 'structural') {
      return analysisCount
        ? `Vulcano abriu com ${analysisCount} analise(s); Minerva resume precheck, apoio e proxima acao estrutural a partir do estado atual.`
        : 'Vulcano abriu sem analise estrutural; Minerva recomenda lancar pilar/viga antes de rodar precheck e handoff.'
    }
    if (normalizedActiveModule === 'interior') {
      return layoutCount
        ? `Lares abriu com ${layoutCount} layout(s); Minerva ajuda a fechar replace, ergonomia e acabamento sem sair do workspace.`
        : 'Lares abriu sem layout ativo; Minerva recomenda iniciar o ambiente antes de revisar ergonomia ou marcenaria.'
    }
    if (normalizedActiveModule === 'naiade') {
      return 'Minerva conecta agua, deck, impermeabilizacao e custo para o fluxo de piscinas continuar orientado por contexto.'
    }
    if (normalizedActiveModule === 'stadium') {
      return 'Minerva reforca equipamento, circulacao e suporte esportivo com foco em mover, revisar e publicar sem drift.'
    }
    if (normalizedActiveModule === 'flora') {
      return 'Minerva prioriza especies, zonas e hardscape para manter o paisagismo coerente com implantacao e custo.'
    }
    if (normalizedActiveModule === 'topos') {
      return 'Minerva acompanha contexto, terreno e implantacao para o Topos seguir com leitura espacial clara.'
    }
    if (normalizedActiveModule === 'apolo') {
      return 'Minerva conecta cobertura, arranjo solar e handoff de custo para o Apolo continuar orientado por contexto.'
    }
    return 'Minerva contextual acompanha selecao, revisao e o proximo handoff seguro do modulo com base no estado real do workspace.'
  }, [itemsByResource.analyses, itemsByResource.circuits, itemsByResource.layouts, itemsByResource.networks, normalizedActiveModule])
  const sharedMinervaSuggestions = React.useMemo(() => {
    const suggestions: string[] = []
    const push = (value?: string | null) => {
      const text = String(value || '').trim()
      if (text && !suggestions.includes(text)) {
        suggestions.push(text)
      }
    }

    workflowNextActions.slice(0, 2).forEach((action) => push(action))
    if (selectedAnalysisHighlight?.message) {
      push(`Issue ativa: ${selectedAnalysisHighlight.message}`)
    }
    if (selectedViewerElement?.id) {
      push(`Elemento em foco: ${String(selectedViewerElement.id)} pronto para move, snap e review.`)
    }

    if (normalizedActiveModule === 'electrical') {
      push('Revise circuito, quadro e queda de tensao antes de publicar a revisao.')
      push('Use o viewer para alinhar eletrodutos e pontos ao elemento hospedeiro mais proximo.')
    }
    if (normalizedActiveModule === 'hydraulic') {
      push('Cheque rede ativa, fixture hospedeiro e warnings de declividade antes do publish.')
      push('Reposicione o trecho no viewer e use o inspector para salvar sem perder rastreabilidade.')
    }
    if (normalizedActiveModule === 'structural') {
      push('Confirme apoio, alinhamento e precheck do elemento selecionado antes do handoff.')
      push('Crie pilar ou viga guiada pelo catalogo para manter o fluxo espacial consistente.')
    }
    if (normalizedActiveModule === 'interior') {
      push('Priorize replace rapido e alinhamento do layout antes de ampliar a biblioteca.')
      push('Aplique presets de parede, porta e janela para manter o ambiente coerente com o host.')
    }
    if (normalizedActiveModule === 'naiade') {
      push('Valide deck, borda e ligacao com Netuno/Jupiter antes do custo.')
      push('Publique a revisao quando a implantacao estiver estavel no viewer.')
    }
    if (normalizedActiveModule === 'stadium') {
      push('Confirme quadra, suporte e circulacao antes de rodar coordenacao.')
      push('Use o catalogo para inserir equipamento e mobiliario com provenance visivel.')
    }
    if (normalizedActiveModule === 'flora') {
      push('Valide especies, zonas e hardscape antes de fechar a implantacao.')
      push('Use o catalogo para manter families reais e provenance visivel no paisagismo.')
    }
    if (normalizedActiveModule === 'topos') {
      push('Confirme terreno, contexto e orientacao antes de publicar a implantacao.')
      push('Mantenha a mesma vista e escala para reduzir drift entre browser, canvas e inspector.')
    }
    if (normalizedActiveModule === 'apolo') {
      push('Valide cobertura, orientacao e arranjo antes do handoff de custo.')
      push('Selecione o elemento de cobertura para revisar o encaixe do sistema solar.')
    }

    return suggestions.slice(0, 4)
  }, [normalizedActiveModule, selectedAnalysisHighlight?.message, selectedViewerElement?.id, workflowNextActions])
  const sharedMinervaContextItems = React.useMemo<AiAssistContextItem[]>(
    () => [
      {
        label: 'Modulo',
        value: title,
        tone: 'info',
      },
      {
        label: 'Projeto',
        value: collaborationProjectId || 'local',
        tone: collaborationProjectId ? 'ready' : 'attention',
      },
      {
        label: 'Revisao',
        value: coordinationRevisionId || currentProject?.revisionId || 'draft',
        tone: coordinationRevisionId || currentProject?.revisionId ? 'ready' : 'attention',
      },
      {
        label: 'Selecao',
        value: selectedViewerElement?.id ? String(selectedViewerElement.id) : 'nenhuma',
        tone: selectedViewerElement?.id ? 'ready' : 'neutral',
      },
      {
        label: 'Compliance',
        value: String(summaryPayload?.summary?.compliance_status || complianceSummary?.compliance_status || 'pending'),
        tone:
          String(summaryPayload?.summary?.compliance_status || complianceSummary?.compliance_status || '')
            .toLowerCase()
            .includes('ready')
            ? 'ready'
            : 'attention',
      },
      {
        label: 'Workspace',
        value: visibleWorkspaceState ? visibleWorkspaceState.kind.replaceAll('_', ' ') : 'ready',
        tone:
          visibleWorkspaceState &&
          ['backend_unavailable', 'needs_publish_revision', 'real_error', 'validation_warning'].includes(
            visibleWorkspaceState.kind
          )
            ? 'attention'
            : 'info',
      },
    ],
    [
      collaborationProjectId,
      complianceSummary?.compliance_status,
      coordinationRevisionId,
      currentProject?.revisionId,
      visibleWorkspaceState,
      selectedViewerElement?.id,
      summaryPayload?.summary?.compliance_status,
      title,
    ]
  )
  const sharedMinervaFindings = React.useMemo<AiAssistFinding[]>(() => {
    const findings: AiAssistFinding[] = []
    const pushFinding = (finding: AiAssistFinding) => {
      if (!findings.find((entry) => entry.title === finding.title && entry.detail === finding.detail)) {
        findings.push(finding)
      }
    }
    const primaryContextAction = visibleWorkspaceState?.actions?.[0]
    const primaryPriorityItemId = catalogContextSummary.priorityItemIds[0]
    const electricalCircuits = Array.isArray(itemsByResource.circuits) ? itemsByResource.circuits.length : 0
    const electricalPoints = Array.isArray(itemsByResource.points) ? itemsByResource.points.length : 0
    const electricalConduits = Array.isArray(itemsByResource.conduits) ? itemsByResource.conduits.length : 0
    const hydraulicNetworks = Array.isArray(itemsByResource.networks) ? itemsByResource.networks.length : 0
    const hydraulicSegments = (Array.isArray(itemsByResource.networks) ? itemsByResource.networks : []).reduce(
      (sum, network) => sum + (Array.isArray(network?.segments) ? network.segments.length : 0),
      0
    )
    const hydraulicFixtures = (Array.isArray(itemsByResource.networks) ? itemsByResource.networks : []).reduce(
      (sum, network) => sum + (Array.isArray(network?.fixtures) ? network.fixtures.length : 0),
      0
    )
    const structuralAnalyses = Array.isArray(itemsByResource.analyses) ? itemsByResource.analyses.length : 0
    const interiorLayouts = Array.isArray(itemsByResource.layouts) ? itemsByResource.layouts.length : 0

    if (normalizedActiveModule === 'electrical' && electricalCircuits === 0) {
      pushFinding({
        title: 'Nenhum circuito definido',
        detail: 'Jupiter abriu sem circuitos ativos na revisao corrente.',
        impact: 'Sem circuito, o quadro nao fecha o fluxo e os pontos perdem rastreabilidade tecnica.',
        severity: 'high',
        actionLabel: 'Abrir circuitos',
        onAction: () => {
          focusCatalogResource('circuits', 'Fluxo de circuitos armado no Jupiter.', 'circuito')
          if (primaryPriorityItemId) {
            armPriorityCatalogItem(primaryPriorityItemId, 'Tipo priorizado no catalogo para iniciar o circuito.')
          }
        },
      })
    }

    if (normalizedActiveModule === 'electrical' && electricalCircuits > 0 && electricalPoints === 0) {
      pushFinding({
        title: 'Circuitos sem pontos',
        detail: 'A revisao tem circuitos, mas ainda nao recebeu tomadas ou luminarias.',
        impact: 'A carga instalada e o percurso ficam incompletos para validacao e custo.',
        severity: 'medium',
        actionLabel: 'Abrir pontos',
        onAction: () => focusCatalogResource('points', 'Fluxo de pontos eletricos aberto.', 'tomada'),
      })
    }

    if (normalizedActiveModule === 'electrical' && electricalPoints > 0 && electricalConduits === 0) {
      pushFinding({
        title: 'Pontos sem condutos',
        detail: 'Ha pontos eletricos lancados, mas nenhum conduto foi modelado.',
        impact: 'O trajeto tecnico fica sem leitura espacial para compatibilizacao.',
        severity: 'medium',
        actionLabel: 'Abrir condutos',
        onAction: () => focusCatalogResource('conduits', 'Fluxo de condutos aberto para completar o trajeto.', 'conduit'),
      })
    }

    if (normalizedActiveModule === 'hydraulic' && hydraulicNetworks === 0) {
      pushFinding({
        title: 'Nenhuma rede hidraulica definida',
        detail: 'Netuno ainda nao encontrou redes ativas na revisao corrente.',
        impact: 'Sem rede, nao ha leitura de pressao, fixture ou coluna vertical para o projeto.',
        severity: 'high',
        actionLabel: 'Abrir redes',
        onAction: () => {
          focusCatalogResource('networks', 'Fluxo de redes aberto no Netuno.', 'rede')
          if (primaryPriorityItemId) {
            armPriorityCatalogItem(primaryPriorityItemId, 'Tipo priorizado no catalogo para iniciar a rede.')
          }
        },
      })
    }

    if (normalizedActiveModule === 'hydraulic' && hydraulicNetworks > 0 && hydraulicSegments === 0) {
      pushFinding({
        title: 'Rede sem trechos',
        detail: 'Existe contexto de rede, mas nenhum segmento foi persistido.',
        impact: 'O calculo hidraulico perde percurso, declividade e conexao com o viewer.',
        severity: 'medium',
        actionLabel: 'Completar rede',
        onAction: () => focusCatalogResource('networks', 'Netuno preparado para completar segmentos e fixtures.', 'pipe'),
      })
    }

    if (normalizedActiveModule === 'hydraulic' && hydraulicNetworks > 0 && hydraulicFixtures === 0) {
      pushFinding({
        title: 'Rede sem fixtures',
        detail: 'A rede atual nao possui fixture de consumo conectado.',
        impact: 'Sem fixture, a demanda e a leitura de ponta da rede ficam incompletas.',
        severity: 'medium',
        actionLabel: 'Adicionar fixture',
        onAction: () => focusCatalogResource('networks', 'Contexto orientado para adicionar fixture hidraulico.', 'fixture'),
      })
    }

    if (normalizedActiveModule === 'structural' && structuralAnalyses === 0) {
      pushFinding({
        title: 'Nenhum elemento estrutural lançado',
        detail: 'Vulcano ainda nao recebeu analise com pilares, vigas ou fundacoes.',
        impact: 'Sem lancamento estrutural nao ha precheck, apoio nem closeout confiavel.',
        severity: 'high',
        actionLabel: 'Abrir estrutural',
        onAction: () => {
          focusCatalogResource('analyses', 'Fluxo estrutural aberto para pilar, viga e fundacao.', 'pilar')
          if (primaryPriorityItemId) {
            armPriorityCatalogItem(primaryPriorityItemId, 'Catalogo estrutural priorizado para o lancamento.')
          }
        },
      })
    }

    if (normalizedActiveModule === 'interior' && interiorLayouts === 0) {
      pushFinding({
        title: 'Nenhum layout interno criado',
        detail: 'Lares abriu sem layout persistido para o ambiente atual.',
        impact: 'Sem layout, ergonomia, marcenaria e acabamento ficam sem base para decisao.',
        severity: 'high',
        actionLabel: primaryPriorityItemId ? 'Armar catalogo' : 'Gerar layout',
        onAction: () => {
          if (primaryPriorityItemId) {
            armPriorityCatalogItem(primaryPriorityItemId, 'Catalogo priorizado para iniciar o ambiente.')
            return
          }
          focusCatalogResource('layouts', 'Fluxo de layout aberto no Lares.', 'layout')
        },
      })
    }

    if (selectedAnalysisHighlight?.message) {
      pushFinding({
        title: selectedAnalysisHighlight.badge || 'Issue ativa',
        detail: selectedAnalysisHighlight.message,
        impact: 'A issue atual pode bloquear handoff, custo ou publicacao se ficar sem tratamento.',
        severity:
          selectedAnalysisHighlight.severity === 'high' || selectedAnalysisHighlight.status === 'error'
            ? 'high'
            : selectedAnalysisHighlight.severity === 'medium'
              ? 'medium'
              : 'low',
      })
    }

    if (
      visibleWorkspaceState &&
      visibleWorkspaceState.kind !== 'ready_to_author' &&
      visibleWorkspaceState.kind !== 'no_selection'
    ) {
      pushFinding({
        title: visibleWorkspaceState.title,
        detail: visibleWorkspaceState.detail,
        impact:
          visibleWorkspaceState.kind === 'needs_publish_revision'
            ? 'Sem projeto ou revisao valida o workspace nao consegue fechar autoria, analise e federacao.'
            : 'O contexto atual reduz a confianca operacional do modulo.',
        severity:
          visibleWorkspaceState.kind === 'backend_unavailable' || visibleWorkspaceState.kind === 'real_error'
            ? 'high'
            : 'medium',
        actionLabel: primaryContextAction?.label,
        onAction: primaryContextAction?.onClick,
        actionDisabled: primaryContextAction?.disabled,
      })
    }

    if (warningMessage) {
      pushFinding({
        title: 'Contexto parcial',
        detail: warningMessage,
        impact: 'A leitura parcial pode esconder dependencias entre recursos e revisao.',
        severity: 'medium',
      })
    }

    if (!selectedViewerElement?.id && sceneAuthoringElementCount > 0) {
      pushFinding({
        title: 'Nenhuma selecao ativa',
        detail: 'Selecione um elemento no viewer ou no browser para editar parametros, revisar analises e persistir com contexto.',
        impact: 'Sem selecao, inspector e Minerva nao conseguem aplicar ajustes pontuais com precisao.',
        severity: 'low',
      })
    }

    if (sceneAuthoringElementCount === 0 && primaryPriorityItemId) {
      pushFinding({
        title: 'Workspace pronto para o primeiro passo',
        detail: 'O canvas esta vazio e o catalogo ja priorizou o proximo tipo mais seguro para o modulo.',
        impact: 'Comecar pelo tipo priorizado reduz retrabalho e acelera a demonstracao comercial do fluxo.',
        severity: 'low',
        actionLabel: 'Armar catalogo',
        onAction: () => armPriorityCatalogItem(primaryPriorityItemId, 'Catalogo armado para iniciar o primeiro elemento.'),
      })
    }

    return findings.slice(0, 4)
  }, [
    armPriorityCatalogItem,
    catalogContextSummary.priorityItemIds,
    visibleWorkspaceState,
    focusCatalogResource,
    itemsByResource.analyses,
    itemsByResource.circuits,
    itemsByResource.conduits,
    itemsByResource.layouts,
    itemsByResource.networks,
    itemsByResource.points,
    normalizedActiveModule,
    sceneAuthoringElementCount,
    selectedAnalysisHighlight,
    selectedViewerElement?.id,
    warningMessage,
  ])
  const workspaceNoticeItems = React.useMemo<WorkspaceNoticeItem[]>(
    () => {
      if (minimalMode && clarityLockInitialState) {
        return []
      }

      return [
        warningMessage ? { tone: 'warning', message: warningMessage } : null,
        statusMessage ? { tone: 'success', message: statusMessage } : null,
        errorMessage && !hiddenTechnicalIssue ? { tone: 'error', message: errorMessage } : null,
        !workspaceReady && workspaceDisabledReason
          ? { tone: 'warning', message: workspaceDisabledReason }
          : null,
        collaborationNotice ? { tone: 'warning', message: collaborationNotice } : null,
        coordinationStatusMessage ? { tone: 'info', message: coordinationStatusMessage } : null,
        coordinationNotice ? { tone: 'warning', message: coordinationNotice } : null,
        reviewStatusMessage ? { tone: 'info', message: reviewStatusMessage } : null,
        reviewNotice ? { tone: 'warning', message: reviewNotice } : null,
      ].filter((item): item is WorkspaceNoticeItem => Boolean(item))
    },
    [
      clarityLockInitialState,
      collaborationNotice,
      coordinationNotice,
      coordinationStatusMessage,
      errorMessage,
      hiddenTechnicalIssue,
      minimalMode,
      reviewNotice,
      reviewStatusMessage,
      statusMessage,
      warningMessage,
      workspaceDisabledReason,
      workspaceReady,
    ]
  )
  const viewerCanvasHud = React.useMemo(
    () => {
      const heroCanvasCopy = resolveModuleHeroCopy(normalizedActiveModule, title)
      const editingToolActive = isWorkspaceEditingAction(activeRibbonAction)
      const currentTool = selectedViewerElement?.id
        ? editingToolActive
          ? `Edit ${viewerTransformMode}`
          : `Inspect ${String(selectedViewerElement.id)}`
        : (minimalMode ? heroCanvasCopy.title : '') || activeRibbonAction || activeResource?.label || title
      const instructions = selectedViewerElement?.id
        ? editingToolActive
          ? [
              'Arraste para ajustar',
              'Use os controles seguros',
              'Esc limpa a selecao',
            ]
          : [
              'Veja o contexto no rail',
              'Continue pelo canvas',
              'Esc limpa o foco',
            ]
        : isCanvasDrawingTool(currentTool)
          ? [
              currentTool.toLowerCase().includes('parede') || currentTool.toLowerCase().includes('wall')
                ? 'Clique para iniciar a parede'
                : currentTool.toLowerCase().includes('porta') || currentTool.toLowerCase().includes('door')
                  ? 'Clique numa parede para inserir porta'
                  : currentTool.toLowerCase().includes('janela') || currentTool.toLowerCase().includes('window')
                    ? 'Clique numa parede para inserir janela'
                    : 'Clique para comecar',
              currentTool.toLowerCase().includes('cota') || currentTool.toLowerCase().includes('measure')
                ? 'Arraste para medir'
                : isWorkspaceMeasureAction(currentTool)
                  ? 'Arraste para medir'
                  : 'Mova o cursor para prever',
              'Enter confirma',
            ]
          : isWorkspaceDrawingAction(currentTool)
            ? [
                `Previsualize ${currentTool.toLowerCase()}`,
                'Clique para posicionar',
                'Os paineis voltam apos a acao',
              ]
          : [
              heroCanvasCopy.detail,
              'Clique em um item do catalogo ou arraste para o canvas',
              hiddenTechnicalIssue
                ? 'O modo local continua utilizavel sem exibir erros internos'
                : 'O rail direito confirma contexto e proximo passo apos cada acao',
            ]

      return {
        title: `${title} canvas`,
        currentTool,
        interactionState,
        instructions,
        snapState: snapToGrid ? 'snap: grid 0.5m' : 'snap: livre',
        gridState: `${showGrid ? 'grid on' : 'grid off'} | ${activeScaleLabel}`,
        lines: instructions,
        badges: [
          selectedViewerElement?.id ? `Selecionado ${String(selectedViewerElement.id)}` : 'Selecao livre',
          `Projeto ${collaborationProjectId || currentProject?.id || 'local'}`,
          `Elementos ${sceneAuthoringElementCount}`,
          `Recurso ${activeResource?.label || title}`,
          minimalMode ? heroCanvasCopy.outcome : null,
          ...trustIndicators.slice(0, 2).map((item) => `${item.label}: ${item.level}`),
        ].filter((item): item is string => Boolean(item)),
      }
    },
    [
      activeRibbonAction,
      activeResource?.label,
      activeScaleLabel,
      collaborationProjectId,
      currentProject?.id,
      hiddenTechnicalIssue,
      interactionState,
      minimalMode,
      normalizedActiveModule,
      sceneAuthoringElementCount,
      selectedViewerElement?.id,
      showGrid,
      snapToGrid,
      title,
      trustIndicators,
      viewMode,
      viewerTransformMode,
    ]
  )

  const showHeroCard = React.useMemo(() => {
    if (!minimalMode) return false
    if (selectedViewerElement?.id) return false
    if (publicDemo && normalizedActiveModule === 'vesta' && sceneAuthoringElementCount === 0) return true
    if (activeRibbonAction && !['Select', 'Selecionar', 'Inspect', 'Inspecionar', 'Default'].includes(activeRibbonAction)) return false
    if (interactionState && interactionState !== 'idle') return false
    return true
  }, [minimalMode, selectedViewerElement?.id, publicDemo, normalizedActiveModule, sceneAuthoringElementCount, activeRibbonAction, interactionState])

  const heroCanvasCopy = resolveModuleHeroCopy(normalizedActiveModule, title)

  const auxPanel = renderAuxPanel
    ? renderAuxPanel({
        itemsByResource,
        summaryPayload,
        sceneData,
        loading,
        activeResourceKey,
        selectedViewerElement,
        hoveredViewerElementId,
        reloadWorkspace: loadWorkspace,
      })
    : null

  React.useEffect(() => {
    setShellWorkflowMode(resolveWorkflowMode(activeModule))
  }, [activeModule, setShellWorkflowMode])

  React.useEffect(() => {
    const currentToolLabel = selectedViewerElement?.id
      ? isWorkspaceEditingAction(activeRibbonAction)
        ? viewerTransformMode
        : `Inspect ${String(selectedViewerElement.id)}`
      : activeRibbonAction || activeResource?.label || title
    const measurementValue =
      selectedViewerElement?.properties?.width_m !== undefined && selectedViewerElement?.properties?.height_m !== undefined
        ? `${selectedViewerElement.properties.width_m} x ${selectedViewerElement.properties.height_m} m`
        : Array.isArray(selectedViewerElement?.properties?.dimensions)
          ? selectedViewerElement.properties.dimensions.join(' x ')
          : null

    setShellHud({
      toolLabel: currentToolLabel,
      modeLabel: `${title} / ${viewMode.toUpperCase()}`,
      measurement: measurementValue,
      constraint:
        selectedAnalysisHighlight?.badge ||
        (authoringKit?.modifyTools?.length ? authoringKit.modifyTools.slice(0, 2).join(' | ') : null),
      snap: viewerCanvasHud.snapState || (workspaceReady ? 'ativo' : null),
      hint:
        selectedAnalysisHighlight?.message ||
        (selectedViewerElement?.id && !isWorkspaceEditingAction(activeRibbonAction)
          ? `Elemento ${String(selectedViewerElement.id)} em foco para leitura contextual.`
          : null) ||
        statusMessage ||
        workflowNextActions[0] ||
        `Recurso ativo: ${activeResource?.label || title}`,
    })
  }, [
    activeResource?.label,
    activeRibbonAction,
    authoringKit?.modifyTools,
    currentProject?.id,
    selectedAnalysisHighlight?.badge,
    selectedAnalysisHighlight?.message,
    selectedViewerElement?.id,
    selectedViewerElement?.properties,
    setShellHud,
    statusMessage,
    title,
    viewMode,
    viewerCanvasHud.snapState,
    viewerTransformMode,
    workflowNextActions,
    workspaceReady,
  ])

  React.useEffect(() => {
    const hasArmedTool = Boolean(
      selectedCatalogItem?.id ||
      (activeRibbonAction && !['Select', 'Selecionar'].includes(activeRibbonAction) && isCanvasDrawingTool(activeRibbonAction))
    )
    const editingToolActive = isWorkspaceEditingAction(activeRibbonAction)
    setShellInteractionState(
      selectedViewerElement?.id
        ? editingToolActive
          ? 'editing'
          : 'inspecting'
        : hasArmedTool && workspaceReady
          ? 'tool_selected'
          : 'idle'
    )
  }, [activeRibbonAction, selectedCatalogItem?.id, selectedViewerElement?.id, setShellInteractionState, workspaceReady])

  React.useEffect(() => {
    if (!selectedViewerElement) {
      setShellSelectionSummary(null)
      return
    }
    if (normalizedActiveModule === 'vesta') {
      return
    }

    const properties =
      selectedViewerElement.properties && typeof selectedViewerElement.properties === 'object'
        ? selectedViewerElement.properties
        : {}
    const costLink =
      properties.cost_link && typeof properties.cost_link === 'object'
        ? (properties.cost_link as Record<string, unknown>)
        : {}
    const catalog =
      properties.catalog && typeof properties.catalog === 'object'
        ? (properties.catalog as Record<string, unknown>)
        : {}
    const fields = [
      {
        label: 'Disciplina',
        value: String(selectedViewerElement.discipline || properties.discipline || activeModule),
        tone: 'info' as const,
      },
      {
        label: 'Tipo',
        value: String(selectedViewerElement.type || properties.type || activeResource?.label || title),
        tone: 'neutral' as const,
      },
      {
        label: 'Material',
        value: String(
          (catalog.material_profile && typeof catalog.material_profile === 'object'
            ? (catalog.material_profile as Record<string, unknown>).label ||
              (catalog.material_profile as Record<string, unknown>).material_id
            : null) ||
          properties.finish_label ||
            properties.finish_preset ||
            properties.material_preset ||
            properties.material ||
            'n/a'
        ),
        tone: 'neutral' as const,
      },
      {
        label: 'Constraint',
        value: String(
          selectedAnalysisHighlight?.badge ||
            properties.constraint_status ||
            properties.clearance_status ||
            viewerCanvasHud.badges[0] ||
            'sem alerta'
        ),
        tone: selectedAnalysisHighlight ? ('attention' as const) : ('neutral' as const),
      },
      {
        label: 'Custo',
        value: String(
          costLink.budget_group ||
            properties.saturno_scope ||
            properties.sinapi_code ||
            properties.cost_group ||
            'n/a'
        ),
        tone: costLink.budget_group || properties.saturno_scope ? ('ready' as const) : ('neutral' as const),
      },
      {
        label: 'Compliance',
        value: String(
          properties.compliance_status ||
            summaryPayload?.summary?.compliance_status ||
            'guarded'
        ),
        tone:
          String(properties.compliance_status || summaryPayload?.summary?.compliance_status || '')
            .toLowerCase()
            .includes('ready')
            ? ('ready' as const)
            : ('attention' as const),
      },
      {
        label: 'Familia',
        value: String(
          properties.family_id ||
            catalog.family_id ||
            properties.family_type ||
            catalog.family_type ||
            properties.category ||
            catalog.category ||
            'n/a'
        ),
        tone: 'neutral' as const,
      },
      {
        label: 'IFC',
        value: String(properties.ifc_class || catalog.ifc_class || 'n/a'),
        tone: properties.ifc_class || catalog.ifc_class ? ('info' as const) : ('neutral' as const),
      },
      {
        label: 'SINAPI',
        value: String(properties.sinapi_code || catalog.sinapi_code || 'n/a'),
        tone:
          properties.sinapi_code || catalog.sinapi_code ? ('ready' as const) : ('neutral' as const),
      },
      {
        label: 'LOD',
        value: String(properties.lod || catalog.lod || 'n/a'),
        tone: properties.lod || catalog.lod ? ('info' as const) : ('neutral' as const),
      },
      {
        label: 'ABNT',
        value: Array.isArray(properties.abnt_norms_applicable)
          ? properties.abnt_norms_applicable.slice(0, 2).join(' | ') || 'n/a'
          : Array.isArray(catalog.abnt_norms_applicable)
            ? catalog.abnt_norms_applicable.slice(0, 2).join(' | ') || 'n/a'
            : 'n/a',
        tone:
          Array.isArray(properties.abnt_norms_applicable) || Array.isArray(catalog.abnt_norms_applicable)
            ? ('info' as const)
            : ('neutral' as const),
      },
    ]

    setShellSelectionSummary({
      title: String(selectedViewerElement.id),
      subtitle: `${String(selectedViewerElement.type || properties.type || 'element')} | ${String(
        selectedViewerElement.discipline || properties.discipline || activeModule
      )}`,
      badges: [
        String(activeResource?.label || title),
        String(selectedViewerElement.layer || properties.zone_type || 'viewer'),
        selectedAnalysisHighlight?.badge || 'stable',
      ],
      fields,
    })
  }, [
    activeModule,
    activeResource?.label,
    normalizedActiveModule,
    selectedAnalysisHighlight,
    selectedViewerElement,
    setShellSelectionSummary,
    summaryPayload?.summary?.compliance_status,
    title,
    viewerCanvasHud.badges,
  ])
  const browserSections = React.useMemo(() => {
    if (getBrowserSections) {
      return getBrowserSections({
        itemsByResource,
        summaryPayload,
        sceneData,
        loading,
        activeResourceKey,
        selectedViewerElement,
        hoveredViewerElementId,
        reloadWorkspace: loadWorkspace,
      })
    }

    return buildDefaultBrowserSections({
      title,
      resources,
      itemsByResource,
      activeResourceKey,
      selectedViewerElement,
    })
  }, [
    activeResourceKey,
    getBrowserSections,
    hoveredViewerElementId,
    itemsByResource,
    loadWorkspace,
    loading,
    resources,
    sceneData,
    selectedViewerElement,
    summaryPayload,
    title,
  ])
  const selectedBrowserItemId = selectedViewerElement?.id
    ? String(selectedViewerElement.id)
    : activeResourceKey
      ? `resource:${activeResourceKey}`
      : null
  const selectedDeleteTarget = React.useMemo(
    () =>
      resolveDeletionTarget({
        resources,
        itemsByResource,
        activeResource,
        selectedViewerElement,
      }),
    [activeResource, itemsByResource, resources, selectedViewerElement]
  )

  const handleFieldChange = (fieldName: string, value: string) => {
    setFormValues((current) => ({ ...current, [fieldName]: value }))
  }

  const handleReviewFieldChange = (fieldName: string, value: string) => {
    setReviewFormValues((current) => ({ ...current, [fieldName]: value }))
  }

  const applyReviewMutation = React.useCallback(
    (
      payload: {
        summary?: ProjectReviewSummary | null
        review?: ReviewEntry | null
        comment?: ReviewComment | null
      } | null | undefined,
      successMessage: string
    ) => {
      setReviewSummary(payload?.summary ?? null)
      setReviewStatusMessage(successMessage)
      setReviewNotice('')
      if (payload?.review?.review_id) {
        setSelectedReviewId(payload.review.review_id)
      }
      if (payload?.comment?.comment_id) {
        setSelectedCommentId(payload.comment.comment_id)
      }
      setReviewFormValues((current) => ({
        ...current,
        revisionId: current.revisionId || payload?.summary?.latest_revision_id || '',
        message: '',
      }))
    },
    []
  )

  const applyCoordinationMutation = React.useCallback(
    (
      payload: CoordinationClashMutationResponse | null | undefined,
      successMessage: string
    ) => {
      setCoordinationSummary(payload?.coordination ?? null)
      setCoordinationStatusMessage(successMessage)
      setCoordinationNotice('')
      if (payload?.clash?.clash_id) {
        setSelectedClashId(payload.clash.clash_id)
        setReviewFormValues((current) => ({
          ...current,
          revisionId: current.revisionId || payload.clash.revision_id,
          discipline: current.discipline || 'coordination',
          elementId: payload.clash.source_element_id || current.elementId,
        }))
      }
      if (payload?.summary) {
        setReviewSummary(payload.summary)
      }
      if (payload?.review?.review_id) {
        setSelectedReviewId(payload.review.review_id)
        setReviewFilterDiscipline(payload.review.discipline || 'all')
      }
      if (payload?.comment?.comment_id) {
        setSelectedCommentId(payload.comment.comment_id)
      }
    },
    []
  )

  const handleRunCoordination = React.useCallback(async () => {
    if (!collaborationProjectId || !coordinationRevisionId) {
      setCoordinationNotice('Defina project_id e revision_id antes de executar a coordenacao.')
      return
    }

    const response = await coordinationAPI.run(collaborationProjectId, coordinationRevisionId, {
      requested_by: collaborationIdentity.userId,
    })
    if (response.error) {
      setCoordinationNotice(response.error)
      return
    }

    setCoordinationSummary(response.data ?? null)
    setCoordinationStatusMessage(`Coordination / Clashes executada para a revisao ${coordinationRevisionId}.`)
    setCoordinationNotice('')
  }, [
    collaborationIdentity.userId,
    collaborationProjectId,
    coordinationRevisionId,
  ])

  const handleOpenClashInReview = React.useCallback(
    async (clash?: CoordinationClash | null) => {
      const targetClash = clash ?? selectedClash
      if (!collaborationProjectId || !coordinationRevisionId || !targetClash) {
        setCoordinationNotice('Selecione um clash valido para abrir no review.')
        return
      }

      const response = await coordinationAPI.openInReview(
        collaborationProjectId,
        coordinationRevisionId,
        targetClash.clash_id,
        {
          author: collaborationIdentity.userId,
          author_name: collaborationIdentity.userName,
          reviewer: reviewFormValues.reviewer || collaborationIdentity.userId,
          assigned_to: reviewFormValues.assignedTo || undefined,
          message: reviewFormValues.message || undefined,
        }
      )
      if (response.error) {
        setCoordinationNotice(response.error)
        return
      }
      applyCoordinationMutation(response.data, 'Clash encaminhado para review.')
    },
    [
      applyCoordinationMutation,
      collaborationIdentity.userId,
      collaborationIdentity.userName,
      collaborationProjectId,
      coordinationRevisionId,
      reviewFormValues.assignedTo,
      reviewFormValues.message,
      reviewFormValues.reviewer,
      selectedClash,
    ]
  )

  const handleResolveClash = React.useCallback(
    async (clash?: CoordinationClash | null) => {
      const targetClash = clash ?? selectedClash
      if (!collaborationProjectId || !coordinationRevisionId || !targetClash) {
        setCoordinationNotice('Selecione um clash valido para resolver.')
        return
      }

      const response = await coordinationAPI.resolveClash(
        collaborationProjectId,
        coordinationRevisionId,
        targetClash.clash_id,
        {
          actor: collaborationIdentity.userId,
          actor_name: collaborationIdentity.userName,
          message: reviewFormValues.message || 'Clash resolvido no workspace compartilhado.',
        }
      )
      if (response.error) {
        setCoordinationNotice(response.error)
        return
      }
      applyCoordinationMutation(response.data, 'Clash marcado como resolvido.')
    },
    [
      applyCoordinationMutation,
      collaborationIdentity.userId,
      collaborationIdentity.userName,
      collaborationProjectId,
      coordinationRevisionId,
      reviewFormValues.message,
      selectedClash,
    ]
  )

  const handleIgnoreClash = React.useCallback(
    async (clash?: CoordinationClash | null) => {
      const targetClash = clash ?? selectedClash
      if (!collaborationProjectId || !coordinationRevisionId || !targetClash) {
        setCoordinationNotice('Selecione um clash valido para ignorar.')
        return
      }

      const response = await coordinationAPI.ignoreClash(
        collaborationProjectId,
        coordinationRevisionId,
        targetClash.clash_id,
        {
          actor: collaborationIdentity.userId,
          actor_name: collaborationIdentity.userName,
          message: reviewFormValues.message || 'Clash ignorado na coordenacao.',
        }
      )
      if (response.error) {
        setCoordinationNotice(response.error)
        return
      }
      applyCoordinationMutation(response.data, 'Clash marcado como ignorado.')
    },
    [
      applyCoordinationMutation,
      collaborationIdentity.userId,
      collaborationIdentity.userName,
      collaborationProjectId,
      coordinationRevisionId,
      reviewFormValues.message,
      selectedClash,
    ]
  )

  const handleCreateReviewComment = React.useCallback(async () => {
    if (!collaborationProjectId) {
      setReviewNotice('Selecione um projeto para revisar.')
      return
    }

    const response = await reviewsAPI.createComment(collaborationProjectId, {
      revision_id: reviewFormValues.revisionId || reviewSummary?.latest_revision_id || undefined,
      discipline: reviewFormValues.discipline || activeModule,
      element_id: reviewFormValues.elementId || undefined,
      author: collaborationIdentity.userId,
      author_name: collaborationIdentity.userName,
      assigned_to: reviewFormValues.assignedTo || undefined,
      reviewer: reviewFormValues.reviewer || collaborationIdentity.userId,
      message: reviewFormValues.message,
    })
    if (response.error) {
      setReviewNotice(response.error)
      return
    }
    applyReviewMutation(response.data, 'Comentario de revisao registrado.')
  }, [
    activeModule,
    applyReviewMutation,
    collaborationIdentity.userId,
    collaborationIdentity.userName,
    collaborationProjectId,
    reviewFormValues.assignedTo,
    reviewFormValues.discipline,
    reviewFormValues.elementId,
    reviewFormValues.message,
    reviewFormValues.reviewer,
    reviewFormValues.revisionId,
    reviewSummary?.latest_revision_id,
  ])

  const handleAssignReview = React.useCallback(
    async (review?: ReviewEntry | null) => {
      if (!collaborationProjectId) {
        setReviewNotice('Selecione um projeto para revisar.')
        return
      }

      const targetReview = review ?? selectedReview
      const response = await reviewsAPI.assignReview(collaborationProjectId, {
        revision_id:
          targetReview?.revision_id || reviewFormValues.revisionId || reviewSummary?.latest_revision_id || undefined,
        discipline: targetReview?.discipline || reviewFormValues.discipline || activeModule,
        assigned_to: reviewFormValues.assignedTo || undefined,
        reviewer: reviewFormValues.reviewer || collaborationIdentity.userId,
        status: targetReview?.status || 'pending',
      })
      if (response.error) {
        setReviewNotice(response.error)
        return
      }
      applyReviewMutation(response.data, 'Revisao atribuida com sucesso.')
    },
    [
      activeModule,
      applyReviewMutation,
      collaborationIdentity.userId,
      collaborationProjectId,
      reviewFormValues.assignedTo,
      reviewFormValues.discipline,
      reviewFormValues.reviewer,
      reviewFormValues.revisionId,
      reviewSummary?.latest_revision_id,
      selectedReview,
    ]
  )

  const handleApproveReview = React.useCallback(
    async (review?: ReviewEntry | null) => {
      if (!collaborationProjectId) {
        setReviewNotice('Selecione um projeto para revisar.')
        return
      }

      const targetReview = review ?? selectedReview
      const response = await reviewsAPI.approveReview(collaborationProjectId, {
        revision_id:
          targetReview?.revision_id || reviewFormValues.revisionId || reviewSummary?.latest_revision_id || undefined,
        discipline: targetReview?.discipline || reviewFormValues.discipline || activeModule,
        reviewer: reviewFormValues.reviewer || collaborationIdentity.userId,
        reviewer_name: collaborationIdentity.userName,
        message: reviewFormValues.message || `Aprovado por ${collaborationIdentity.userName}`,
      })
      if (response.error) {
        setReviewNotice(response.error)
        return
      }
      applyReviewMutation(response.data, 'Revisao aprovada.')
    },
    [
      activeModule,
      applyReviewMutation,
      collaborationIdentity.userId,
      collaborationIdentity.userName,
      collaborationProjectId,
      reviewFormValues.discipline,
      reviewFormValues.message,
      reviewFormValues.reviewer,
      reviewFormValues.revisionId,
      reviewSummary?.latest_revision_id,
      selectedReview,
    ]
  )

  const handleRequestChanges = React.useCallback(
    async (review?: ReviewEntry | null) => {
      if (!collaborationProjectId) {
        setReviewNotice('Selecione um projeto para revisar.')
        return
      }

      const targetReview = review ?? selectedReview
      const response = await reviewsAPI.requestChanges(collaborationProjectId, {
        revision_id:
          targetReview?.revision_id || reviewFormValues.revisionId || reviewSummary?.latest_revision_id || undefined,
        discipline: targetReview?.discipline || reviewFormValues.discipline || activeModule,
        reviewer: reviewFormValues.reviewer || collaborationIdentity.userId,
        reviewer_name: collaborationIdentity.userName,
        message: reviewFormValues.message || 'Mudancas solicitadas na revisao.',
      })
      if (response.error) {
        setReviewNotice(response.error)
        return
      }
      applyReviewMutation(response.data, 'Mudancas solicitadas para a revisao.')
    },
    [
      activeModule,
      applyReviewMutation,
      collaborationIdentity.userId,
      collaborationIdentity.userName,
      collaborationProjectId,
      reviewFormValues.discipline,
      reviewFormValues.message,
      reviewFormValues.reviewer,
      reviewFormValues.revisionId,
      reviewSummary?.latest_revision_id,
      selectedReview,
    ]
  )

  const handleResolveComment = React.useCallback(
    async (review: ReviewEntry, comment: ReviewComment) => {
      if (!collaborationProjectId) {
        setReviewNotice('Selecione um projeto para revisar.')
        return
      }

      const response = await reviewsAPI.resolveComment(collaborationProjectId, {
        revision_id: review.revision_id,
        discipline: review.discipline,
        author: collaborationIdentity.userId,
        author_name: collaborationIdentity.userName,
        reviewer: reviewFormValues.reviewer || collaborationIdentity.userId,
        message: reviewFormValues.message || 'Resolvido no workspace compartilhado.',
        comment_id: comment.comment_id,
      })
      if (response.error) {
        setReviewNotice(response.error)
        return
      }
      applyReviewMutation(response.data, 'Comentario resolvido.')
    },
    [
      applyReviewMutation,
      collaborationIdentity.userId,
      collaborationIdentity.userName,
      collaborationProjectId,
      reviewFormValues.message,
      reviewFormValues.reviewer,
    ]
  )

  const acquireLockForItem = React.useCallback(
    async (itemId: string, elementType?: string) => {
      if (!collaborationProjectId) {
        return true
      }

      const currentLock = locksByElementId.get(itemId)
      if (currentLock?.user_id === collaborationIdentity.userId) {
        return true
      }

      const response = await collaborationAPI.lockElement(collaborationProjectId, {
        element_id: itemId,
        element_type: elementType || activeResource?.key || 'bim_element',
        user_id: collaborationIdentity.userId,
        user_name: collaborationIdentity.userName,
        active_module: activeModule,
      })
      if (response.error || !response.data?.ok) {
        setCollaborationNotice(response.error || `Elemento ${itemId} bloqueado por outro usuario.`)
        await loadCollaborationSummary()
        return false
      }
      setCollaborationSummary(response.data.summary)
      setCollaborationNotice('')
      return true
    },
    [
      activeModule,
      activeResource?.key,
      collaborationIdentity.userId,
      collaborationIdentity.userName,
      collaborationProjectId,
      loadCollaborationSummary,
      locksByElementId,
    ]
  )

  const releaseLockForItem = React.useCallback(
    async (itemId: string) => {
      if (!collaborationProjectId) {
        return true
      }

      const response = await collaborationAPI.unlockElement(
        collaborationProjectId,
        itemId,
        collaborationIdentity.userId
      )
      if (response.error) {
        setCollaborationNotice(response.error)
        await loadCollaborationSummary()
        return false
      }
      setCollaborationSummary(response.data?.summary ?? null)
      if (editingElementId === itemId) {
        setEditingElementId(null)
      }
      setCollaborationNotice('')
      return true
    },
    [
      collaborationIdentity.userId,
      collaborationProjectId,
      editingElementId,
      loadCollaborationSummary,
    ]
  )

  const handleViewerSelect = React.useCallback((element: any) => {
    setSelectedViewerElement(element ?? null)
    if (!element?.id) {
      setEditingElementId(null)
      setReviewFormValues((current) => ({
        ...current,
        elementId: '',
      }))
      return
    }
    if (minimalMode) {
      releaseClarityLock()
      setMinimalBrowserVisible(false)
      setMinimalPropertiesVisible(true)
    }
    const elementId = String(element.id)
    const selectionTarget = resolveWorkspaceSelectionTarget({
      resources,
      itemsByResource,
      activeResource,
      selectedViewerElement: element,
    })
    if (selectionTarget && selectionTarget.resource.key !== activeResourceKey) {
      setActiveResourceKey(selectionTarget.resource.key)
    }
    setEditingElementId(elementId)
    setReviewFormValues((current) => ({
      ...current,
      discipline: current.discipline || String(element?.discipline || element?.properties?.discipline || activeModule),
      elementId,
    }))
  }, [activeModule, activeResource, activeResourceKey, itemsByResource, minimalMode, releaseClarityLock, resources])

  const handleViewerHover = React.useCallback((element: any) => {
    setHoveredViewerElementId(element?.id ? String(element.id) : null)
  }, [])

  const patchAuthoringResourceItems = React.useCallback(
    (resourceKey: string, nextItems: any[]) => {
      if (!nextItems.length) {
        return
      }
      useProjectStore.getState().upsertMany(resourceKey, nextItems)
      startTransition(() => {
        setItemsByResource((current) => {
          const currentItems = current[resourceKey] ?? []
          const merged = [...currentItems]
          nextItems.forEach((item) => {
            const itemId = String(item?.id || '')
            if (!itemId) {
              return
            }
            const existingIndex = merged.findIndex((candidate) => String(candidate?.id || '') === itemId)
            if (existingIndex >= 0) {
              merged[existingIndex] = item
            } else {
              merged.push(item)
            }
          })
          return {
            ...current,
            [resourceKey]: merged,
          }
        })
      })
    },
    [startTransition]
  )

  const persistAuthoringElementUpdate = React.useCallback(
    async (
      payload: RevisionElementUpdatePayload,
      options: { applySnapping?: boolean; successMessage?: string } = {}
    ) => {
      const elementId = String(payload.element_id || '').trim()
      if (!workspaceReady || !elementId) {
        setErrorMessage(workspaceDisabledReason || 'Workspace indisponivel para edicao autoral.')
        return false
      }

      const matchingResource = resources.find((resource) =>
        (itemsByResource[resource.key] ?? []).some((item) => String(item?.id || '') === elementId)
      )
      const sourceItem =
        matchingResource
          ? (itemsByResource[matchingResource.key] ?? []).find((item) => String(item?.id || '') === elementId)
          : null

      if (!matchingResource || !sourceItem) {
        setErrorMessage('Nao foi possivel localizar o elemento autoral para persistir a edicao.')
        return false
      }

      const request = buildAuthoringUpdateRequest(matchingResource.key, sourceItem, payload, {
        applySnapping: options.applySnapping,
      })
      if (!request) {
        setErrorMessage('Nao foi possivel montar a atualizacao parametricamente segura para este elemento.')
        return false
      }

      const response =
        request.method === 'put'
          ? await apiClient.put<any>(request.endpoint, request.payload)
          : await apiClient.post<any>(request.endpoint, request.payload)
      if (response.error) {
        setErrorMessage(response.error)
        return false
      }

      const primaryItem =
        response.data?.item && typeof response.data.item === 'object'
          ? response.data.item
          : response.data && typeof response.data === 'object'
            ? response.data
            : null
      if (primaryItem) {
        patchAuthoringResourceItems(matchingResource.key, [primaryItem])
      }

      const hostedDoors = Array.isArray(response.data?.hosted_updates?.doors) ? response.data.hosted_updates.doors : []
      const hostedWindows = Array.isArray(response.data?.hosted_updates?.windows)
        ? response.data.hosted_updates.windows
        : []
      if (hostedDoors.length) {
        patchAuthoringResourceItems('doors', hostedDoors)
      }
      if (hostedWindows.length) {
        patchAuthoringResourceItems('windows', hostedWindows)
      }

      const joinUpdatedWallIds = Array.isArray(response.data?.join_hardening?.updated_wall_ids)
        ? response.data.join_hardening.updated_wall_ids.map((item: unknown) => String(item))
        : []
      const affectedIds = Array.from(
        new Set(
          [
            elementId,
            ...joinUpdatedWallIds,
            ...hostedDoors.map((item: any) => String(item?.id || '')),
            ...hostedWindows.map((item: any) => String(item?.id || '')),
          ].filter(Boolean)
        )
      )
      if (affectedIds.length) {
        const hostedCount = hostedDoors.length + hostedWindows.length
        const detailParts = [`${affectedIds.length} elemento(s) sincronizados`]
        if (joinUpdatedWallIds.length > 1) {
          detailParts.push(`${joinUpdatedWallIds.length} parede(s) na cadeia de join`)
        }
        if (hostedCount > 0) {
          detailParts.push(`${hostedCount} hosted update(s)`)
        }
        setMutationHighlights(
          affectedIds.map((affectedId) => ({
            element_id: affectedId,
            status: 'warning',
            badge: 'edited',
            message: `Atualizacao recente em ${detailParts.join(' | ')}.`,
            severity: 'low',
            discipline: activeModule,
          }))
        )
        setLastMutationSummary({
          label: elementId,
          detail: detailParts.join(' | '),
          affectedCount: affectedIds.length,
        })
      }

      setEditingElementId(elementId)
      setStatusMessage(
        options.successMessage ||
          (affectedIds.length > 1
            ? `Elemento ${elementId} atualizado com sucesso. ${affectedIds.length} elemento(s) afetados.`
            : `Elemento ${elementId} atualizado com sucesso.`)
      )
      void loadCollaborationSummary()
      void loadCoordinationSummary()
      void loadPropagationSummary()
      void loadReviewSummary()
      return true
    },
    [
      itemsByResource,
      loadCollaborationSummary,
      loadCoordinationSummary,
      loadPropagationSummary,
      loadReviewSummary,
      patchAuthoringResourceItems,
      activeModule,
      resources,
      workspaceDisabledReason,
      workspaceReady,
    ]
  )

  const handleBrowserItemSelect = React.useCallback((item: DisciplineBrowserItem) => {
    if (item.resourceKey) {
      setActiveResourceKey(item.resourceKey)
    }

    if (item.elementId) {
      const matched = sceneElements.find((element) => String(element?.id || '') === String(item.elementId))
      if (matched) {
        handleViewerSelect(matched)
        return
      }
    }

    if (item.resourceKey) {
      setStatusMessage(`Browser sincronizado com ${item.label}.`)
    }
  }, [handleViewerSelect, sceneElements])

  const handleViewerTransformRequest = React.useCallback(
    async (request: {
      mode: 'move' | 'rotate' | 'scale' | 'align_x' | 'align_y' | 'match_size'
      axis?: 'x' | 'y' | 'z'
      value?: number
    }) => {
      if (!selectedViewerElement?.id) {
        setErrorMessage('Selecione um elemento no viewer antes de editar.')
        return
      }

      const elementId = String(selectedViewerElement.id)
      const position = scenePositionOf(selectedViewerElement)
      const dimensions = sceneScaleOf(selectedViewerElement)
      const rotationZ = sceneRotationZOf(selectedViewerElement)
      const segment = segmentEndpointsOf(selectedViewerElement)
      const referenceElement = nearestSceneReference(sceneElements, elementId, position)
      const referencePosition = referenceElement ? scenePositionOf(referenceElement) : null
      const referenceDimensions = referenceElement ? sceneScaleOf(referenceElement) : null

      let update: {
        position?: [number, number, number]
        dimensions?: [number, number, number]
        start?: [number, number, number]
        end?: [number, number, number]
        parameters?: Record<string, unknown>
      } = { parameters: { viewer_edit_mode: request.mode } }

      if (request.mode === 'move') {
        const delta = Number(request.value ?? 0.5)
        const axis = request.axis || 'x'
        const nextPosition: [number, number, number] = [...position]
        if (axis === 'x') nextPosition[0] += delta
        if (axis === 'y') nextPosition[1] += delta
        if (axis === 'z') nextPosition[2] += delta
        const snapped = alignToNearbyElement(nextPosition, sceneElements, elementId)
        if (segment) {
          const currentCenter: [number, number, number] = [
            (segment.start[0] + segment.end[0]) * 0.5,
            (segment.start[1] + segment.end[1]) * 0.5,
            (segment.start[2] + segment.end[2]) * 0.5,
          ]
          const dx = snapped[0] - currentCenter[0]
          const dy = snapped[1] - currentCenter[1]
          const dz = snapped[2] - currentCenter[2]
          update = {
            ...update,
            start: [segment.start[0] + dx, segment.start[1] + dy, segment.start[2] + dz],
            end: [segment.end[0] + dx, segment.end[1] + dy, segment.end[2] + dz],
          }
        } else {
          update = { ...update, position: snapped }
        }
      } else if (request.mode === 'rotate') {
        const deltaRad = ((request.value ?? 15) * Math.PI) / 180
        if (segment) {
          const center: [number, number, number] = [
            (segment.start[0] + segment.end[0]) * 0.5,
            (segment.start[1] + segment.end[1]) * 0.5,
            (segment.start[2] + segment.end[2]) * 0.5,
          ]
          const length = Math.hypot(segment.end[0] - segment.start[0], segment.end[1] - segment.start[1], segment.end[2] - segment.start[2])
          const baseAngle = Math.atan2(segment.end[1] - segment.start[1], segment.end[0] - segment.start[0])
          const nextAngle = baseAngle + deltaRad
          const half = length * 0.5
          update = {
            ...update,
            start: [center[0] - Math.cos(nextAngle) * half, center[1] - Math.sin(nextAngle) * half, center[2]],
            end: [center[0] + Math.cos(nextAngle) * half, center[1] + Math.sin(nextAngle) * half, center[2]],
          }
        } else {
          update = {
            ...update,
            parameters: {
              ...update.parameters,
              rotation_z: rotationZ + deltaRad,
              rotation_deg: ((rotationZ + deltaRad) * 180) / Math.PI,
            },
          }
        }
      } else if (request.mode === 'scale') {
        const factor = Number(request.value ?? 1.1)
        update = {
          ...update,
          dimensions: [
            Math.max(0.12, dimensions[0] * factor),
            Math.max(0.12, dimensions[1] * factor),
            Math.max(0.12, dimensions[2] * factor),
          ],
        }
      } else if (request.mode === 'align_x' || request.mode === 'align_y') {
        if (!referencePosition) {
          setErrorMessage('Nao ha elemento de referencia proximo para alinhamento.')
          return
        }
        const nextPosition: [number, number, number] = [...position]
        if (request.mode === 'align_x') nextPosition[0] = snapValue(referencePosition[0])
        if (request.mode === 'align_y') nextPosition[1] = snapValue(referencePosition[1])
        if (segment) {
          const currentCenter: [number, number, number] = [
            (segment.start[0] + segment.end[0]) * 0.5,
            (segment.start[1] + segment.end[1]) * 0.5,
            (segment.start[2] + segment.end[2]) * 0.5,
          ]
          const dx = nextPosition[0] - currentCenter[0]
          const dy = nextPosition[1] - currentCenter[1]
          update = {
            ...update,
            start: [segment.start[0] + dx, segment.start[1] + dy, segment.start[2]],
            end: [segment.end[0] + dx, segment.end[1] + dy, segment.end[2]],
          }
        } else {
          update = { ...update, position: alignToNearbyElement(nextPosition, sceneElements, elementId) }
        }
      } else if (request.mode === 'match_size') {
        if (!referenceDimensions) {
          setErrorMessage('Nao ha referencia proxima para match size.')
          return
        }
        update = {
          ...update,
          dimensions: [referenceDimensions[0], referenceDimensions[1], referenceDimensions[2]],
        }
      }

      if (['structural', 'electrical', 'hydraulic', 'interior'].includes(normalizedActiveModule) && projectId && revisionId) {
        setUpdatingElement(true)
        const lockReady = await acquireLockForItem(
          elementId,
          String(selectedViewerElement?.type || activeResource?.key || 'bim_element')
        )
        if (!lockReady) {
          setUpdatingElement(false)
          return
        }

        const response = await disciplineEnginesAPI.updateRevisionElement(projectId, revisionId, {
          element_id: elementId,
          discipline: normalizedActiveModule,
          position: update.position,
          dimensions: update.dimensions,
          start: update.start,
          end: update.end,
          parameters: update.parameters,
        })
        setUpdatingElement(false)
        if (response.error) {
          setErrorMessage(response.error)
          return
        }

        setEditingElementId(elementId)
        setStatusMessage(`Viewer editor aplicou ${request.mode} em ${elementId}.`)
        await loadWorkspace()
        await loadAnalysisSummary()
        await loadCollaborationSummary()
        await loadCoordinationSummary()
        await loadPropagationSummary()
        await loadReviewSummary()
        return
      }

      await persistAuthoringElementUpdate(
        {
          element_id: elementId,
          discipline: String(selectedViewerElement?.discipline || selectedViewerElement?.properties?.discipline || activeModule),
          position: update.position,
          dimensions: update.dimensions,
          start: update.start,
          end: update.end,
          parameters: update.parameters,
        },
        {
          applySnapping: request.mode === 'move',
          successMessage: `Viewer editor aplicou ${request.mode} em ${elementId}.`,
        }
      )
    },
    [
      acquireLockForItem,
      activeResource?.key,
      activeModule,
      loadAnalysisSummary,
      loadCollaborationSummary,
      loadCoordinationSummary,
      loadPropagationSummary,
      loadReviewSummary,
      loadWorkspace,
      normalizedActiveModule,
      persistAuthoringElementUpdate,
      projectId,
      revisionId,
      sceneElements,
      selectedViewerElement,
    ]
  )

  const handleUpdateElement = React.useCallback(
    async (payload: RevisionElementUpdatePayload) => {
      if (!workspaceReady) {
        setErrorMessage(workspaceDisabledReason || 'Workspace indisponivel para edicao.')
        return
      }

      setUpdatingElement(true)
      const lockReady = await acquireLockForItem(
        String(payload.element_id),
        String(selectedViewerElement?.type || activeResource?.key || 'bim_element')
      )
      if (!lockReady) {
        setUpdatingElement(false)
        return
      }

      const usesRevisionElementUpdate = ['electrical', 'hydraulic', 'structural', 'interior'].includes(
        normalizedActiveModule
      )

      if (!projectId || !revisionId || !usesRevisionElementUpdate) {
        const persisted = await persistAuthoringElementUpdate(payload)
        setUpdatingElement(false)
        if (!persisted) {
          return
        }
        return
      }

      const response = await disciplineEnginesAPI.updateRevisionElement(projectId, revisionId, payload)
      setUpdatingElement(false)
      if (response.error) {
        setErrorMessage(response.error)
        return
      }

      setStatusMessage(`Elemento ${payload.element_id} atualizado com sucesso.`)
      setEditingElementId(String(payload.element_id))
      await loadWorkspace()
      await loadAnalysisSummary()
      await loadCollaborationSummary()
      await loadCoordinationSummary()
      await loadPropagationSummary()
      await loadReviewSummary()
    },
    [
      acquireLockForItem,
      activeResource?.key,
      loadAnalysisSummary,
      loadCollaborationSummary,
      loadCoordinationSummary,
      loadPropagationSummary,
      loadReviewSummary,
      loadWorkspace,
      persistAuthoringElementUpdate,
      projectId,
      revisionId,
      normalizedActiveModule,
      selectedViewerElement?.type,
      workspaceDisabledReason,
      workspaceReady,
    ]
  )

  const handleInsertCatalogItem = React.useCallback(
    async (item: CatalogItem, dropPosition?: [number, number, number]) => {
      if (minimalMode) {
        releaseClarityLock()
      }
      if (!workspaceReady) {
        setErrorMessage(workspaceDisabledReason || 'Workspace indisponivel para inserir elementos.')
        return
      }

      try {
        handleSelectCatalogItem(item, { silent: true })
        const effectiveProjectId = projectId || currentProject?.id || ''
        const effectiveRevisionId = revisionId || 'r0001'
        const preferredPosition = dropPosition ?? [0, 0, Number(item.default_parameters?.position?.[2] ?? 0)]
        const snappedPosition = alignToNearbyElement(preferredPosition, sceneElements, selectedViewerElement?.id)
        const placements = buildTemplatePlacements(
          activeModule,
          effectiveProjectId,
          effectiveRevisionId,
          item,
          snappedPosition,
          catalogIndex,
          {
            sceneElements,
            selectedViewerElement,
          }
        )
        placements.forEach((placement) => {
          collectProjectItemsFromPlacement(placement, { item: placement.payload }).forEach(({ resourceKey, item: projectItem }) => {
            useProjectStore.getState().upsertItem(resourceKey, projectItem)
          })
        })
        let insertedWithLocalFallback = false
        for (const placement of placements) {
          const response = await apiClient.post<any>(placement.endpoint, placement.payload)
          const responseData = response.error ? { item: placement.payload } : response.data
          if (response.error) {
            insertedWithLocalFallback = true
          }
          collectProjectItemsFromPlacement(placement, responseData).forEach(({ resourceKey, item: projectItem }) => {
            useProjectStore.getState().upsertItem(resourceKey, projectItem)
          })
        }
        if (insertedWithLocalFallback) {
          setErrorMessage('')
          setWarningMessage('Backend do modulo indisponivel; item preservado no ProjectStore local.')
        }

        const preferredSelectionIds = collectPreferredSelectionIdsFromPlacements(placements)
        setPendingViewerSelectionIds(preferredSelectionIds)
        const optimisticSelection =
          buildOptimisticSelectionFromPlacements(placements, normalizedActiveModule) ??
          (preferredSelectionIds[0]
            ? {
                id: preferredSelectionIds[0],
                type: normalizedActiveModule === 'interior' ? 'furniture' : 'element',
                discipline: normalizedActiveModule,
                properties: {
                  id: preferredSelectionIds[0],
                  layout_id: String(
                    placements.find((placement) => String(placement.endpoint || '').toLowerCase().includes('/interior/layout'))?.payload.id || ''
                  ),
                  display_name: preferredSelectionIds[0],
                },
              }
            : null)
        if (optimisticSelection?.id) {
          setSelectedViewerElement(optimisticSelection)
          setEditingElementId(String(optimisticSelection.id))
          setReviewFormValues((current) => ({
            ...current,
            discipline: current.discipline || String(optimisticSelection.discipline || activeModule),
            elementId: String(optimisticSelection.id),
          }))
          if (minimalMode) {
            setMinimalBrowserVisible(false)
            setMinimalPropertiesVisible(true)
          }
        }
        commitCatalogExperience((current) => rememberCatalogInsertion(current, activeModule, item.id))
        const openingHostId =
          placements.find(
            (placement) =>
              String(placement.endpoint || '').toLowerCase().includes('/vesta/doors') ||
              String(placement.endpoint || '').toLowerCase().includes('/vesta/windows')
          )?.payload.wall_id ?? null
        const insertedInteriorLayout = placements.some((placement) =>
          String(placement.endpoint || '').toLowerCase().includes('/interior/layout')
        )
        setStatusMessage(
          openingHostId
            ? `${item.name} inserido. Host ativo ${String(openingHostId)} mantido para a proxima abertura.`
            : insertedInteriorLayout
              ? `${item.name} inserido. Selecao e remocao continuam disponiveis sem perder o contexto.`
              : normalizedActiveModule === 'naiade'
                ? `${item.name} inserido. Clique no item para selecionar; Delete ou Remover apaga o elemento.`
              : placements.length > 1
                ? `${item.name} inserido como template com ${placements.length} bloco(s).`
                : `${item.name} inserido no workspace.`
        )
        await loadWorkspace()
        await loadAnalysisSummary()
        await loadCollaborationSummary()
        await loadCoordinationSummary()
        await loadPropagationSummary()
        await loadReviewSummary()
      } catch (error) {
        setErrorMessage(error instanceof Error ? error.message : 'Falha ao inserir item de catalogo.')
      }
    },
    [
      activeModule,
      commitCatalogExperience,
      handleSelectCatalogItem,
      loadAnalysisSummary,
      loadCollaborationSummary,
      loadCoordinationSummary,
      loadPropagationSummary,
      loadReviewSummary,
      loadWorkspace,
      catalogIndex,
      currentProject?.id,
      minimalMode,
      normalizedActiveModule,
      projectId,
      releaseClarityLock,
      revisionId,
      sceneElements,
      selectedViewerElement?.id,
      workspaceDisabledReason,
      workspaceReady,
    ]
  )
  const handleCatalogDragStart = React.useCallback((event: React.DragEvent<HTMLElement>, item: CatalogItem) => {
    event.dataTransfer.effectAllowed = 'copy'
    event.dataTransfer.setData('application/aurion-catalog-item', item.id)
    setViewerCatalogDragPreview(null)
    handleSelectCatalogItem(item, { silent: true })
  }, [handleSelectCatalogItem])

  const handleViewerDrop = React.useCallback(
    async (event: React.DragEvent<HTMLDivElement>) => {
      event.preventDefault()
      setViewerCatalogDragPreview(null)
      const itemId = event.dataTransfer.getData('application/aurion-catalog-item')
      if (!itemId) {
        return
      }

      const item = visibleCatalogItems.find((candidate) => candidate.id === itemId)
      if (!item || !viewerDropRef.current) {
        return
      }

      const fallbackZ = Number(item.default_parameters?.position?.[2] ?? 0)
      const dropPosition = viewerDropToWorldPosition(event, viewerDropRef.current, fallbackZ)
      await handleInsertCatalogItem(item, dropPosition)
    },
    [handleInsertCatalogItem, visibleCatalogItems]
  )
  const clearViewerCatalogDragPreview = React.useCallback(() => {
    setViewerCatalogDragPreview(null)
  }, [])
  const handleViewerDragOver = React.useCallback(
    (event: React.DragEvent<HTMLDivElement>) => {
      event.preventDefault()
      const itemId = event.dataTransfer.getData('application/aurion-catalog-item')
      if (!itemId || !viewerDropRef.current) {
        clearViewerCatalogDragPreview()
        return
      }

      const item = visibleCatalogItems.find((candidate) => candidate.id === itemId)
      if (!item) {
        clearViewerCatalogDragPreview()
        return
      }

      const fallbackZ = Number(item.default_parameters?.position?.[2] ?? 0)
      const rawWorld = viewerDropToWorldPosition(event, viewerDropRef.current, fallbackZ)
      const gridWorld: [number, number, number] = [
        snapValue(rawWorld[0]),
        snapValue(rawWorld[1]),
        snapValue(rawWorld[2], 0.1),
      ]
      const snappedWorld = alignToNearbyElement(rawWorld, sceneElements, selectedViewerElement?.id)
      const rect = viewerDropRef.current.getBoundingClientRect()

      setViewerCatalogDragPreview({
        itemId: item.id,
        itemLabel: String(item.name || item.item_id || item.id),
        screenX: event.clientX - rect.left,
        screenY: event.clientY - rect.top,
        world: snappedWorld,
        snapLabel: sameWorldPosition(snappedWorld, gridWorld) ? 'grade 0.5 m' : 'alinhamento contextual',
      })
    },
    [clearViewerCatalogDragPreview, sceneElements, selectedViewerElement?.id, visibleCatalogItems]
  )
  const handleViewerDragLeave = React.useCallback(
    (event: React.DragEvent<HTMLDivElement>) => {
      const relatedTarget = event.relatedTarget as Node | null
      if (relatedTarget && event.currentTarget.contains(relatedTarget)) {
        return
      }
      clearViewerCatalogDragPreview()
    },
    [clearViewerCatalogDragPreview]
  )
  const viewerFirstAction = React.useMemo(() => {
    if (!minimalMode) {
      return null
    }
    if (sceneAuthoringElementCount > 0 && workspaceReady) {
      return null
    }

    const actionableFinding = sharedMinervaFindings.find(
      (finding) => Boolean(finding.onAction) && Boolean(finding.actionLabel)
    )
    if (actionableFinding?.onAction && actionableFinding.actionLabel) {
      return {
        title: actionableFinding.title,
        detail: actionableFinding.detail,
        label: actionableFinding.actionLabel,
        onClick: actionableFinding.onAction,
        disabled: Boolean(actionableFinding.actionDisabled),
        outcome: firstActionResultLabel(normalizedActiveModule, title),
      }
    }

    const primaryWorkspaceAction = visibleWorkspaceState?.actions?.[0]
    if (visibleWorkspaceState && primaryWorkspaceAction) {
      return {
        title: visibleWorkspaceState.title,
        detail: visibleWorkspaceState.detail,
        label: primaryWorkspaceAction.label,
        onClick: primaryWorkspaceAction.onClick,
        disabled: Boolean(primaryWorkspaceAction.disabled),
        outcome: firstActionResultLabel(normalizedActiveModule, title),
      }
    }

    const primaryWorkflowCommand = workflowCommands[0]
    if (primaryWorkflowCommand) {
      return {
        title: `${title} pronto para acao direta`,
        detail: 'O fluxo ja possui um comando real para iniciar o primeiro passo sem abrir formularios longos.',
        label: primaryWorkflowCommand.label,
        onClick: () => {
          handleSelectCatalogItem(primaryWorkflowCommand.item, { silent: true })
          void handleInsertCatalogItem(primaryWorkflowCommand.item)
        },
        disabled: loading,
        outcome: firstActionResultLabel(normalizedActiveModule, title),
      }
    }

    const primaryPriorityItem = catalogIndex.get(String(catalogContextSummary.priorityItemIds[0] || ''))
    if (primaryPriorityItem) {
      return {
        title: `${title} pronto para o primeiro elemento`,
        detail: 'O catalogo ja priorizou o tipo inicial mais seguro para este modulo.',
        label: `Usar ${String(primaryPriorityItem.name || primaryPriorityItem.id)}`,
        onClick: () => {
          handleSelectCatalogItem(primaryPriorityItem, { silent: true })
          void handleInsertCatalogItem(primaryPriorityItem)
        },
        disabled: loading,
        outcome: firstActionResultLabel(normalizedActiveModule, title),
      }
    }

      return null
  }, [
    catalogContextSummary.priorityItemIds,
    catalogIndex,
    visibleWorkspaceState,
    handleInsertCatalogItem,
    handleSelectCatalogItem,
    loading,
    minimalMode,
    normalizedActiveModule,
    sceneAuthoringElementCount,
    sharedMinervaFindings,
    title,
    workflowCommands,
    workspaceReady,
  ])
  const minimalCatalogRailItems = React.useMemo(() => {
    return minimalCatalogItems.slice(0, 10)
  }, [minimalCatalogItems])
  const minimalSurfaceContext = React.useMemo(() => {
    const selectedElementCatalog = recordValue(selectedViewerElement?.properties?.catalog)
    const selectedElementLabel = String(selectedViewerElement?.properties?.display_name || selectedViewerElement?.id || '')
    const selectedElementCatalogPreview = selectedElementCatalog
      ? resolveCatalogPreviewImageSrc({
          preview_asset: firstStringValue(selectedElementCatalog.preview_asset),
          thumbnail: firstStringValue(selectedElementCatalog.thumbnail),
          category: firstStringValue(selectedElementCatalog.category, selectedViewerElement?.type),
          discipline: firstStringValue(selectedElementCatalog.discipline, selectedViewerElement?.discipline, activeModule),
          family_type: firstStringValue(selectedElementCatalog.family_type, selectedViewerElement?.type),
          name: firstStringValue(selectedElementCatalog.display_name, selectedElementCatalog.name, selectedElementLabel),
        })
      : selectedViewerElement?.id
        ? generateCatalogPlaceholderDataUri({
            name: selectedElementLabel,
            category: String(selectedViewerElement.type || selectedViewerElement.properties?.type || ''),
            discipline: String(selectedViewerElement.discipline || selectedViewerElement.properties?.discipline || activeModule),
          })
        : null

    if (selectedViewerElement?.id) {
      return {
        eyebrow: 'Produto ativo',
        title: selectedElementLabel,
        detail: `${String(selectedViewerElement.type || selectedViewerElement.properties?.type || 'elemento')} | ${String(
          selectedViewerElement.discipline || selectedViewerElement.properties?.discipline || activeModule
        )}`,
        helper:
          selectedAnalysisHighlight?.message ||
          'Ajuste as propriedades ou continue no canvas.',
        previewSrc: selectedElementCatalogPreview,
      }
    }

    if (selectedCatalogItem) {
      return {
        eyebrow: 'Catalogo armado',
        title: String(selectedCatalogItem.name || selectedCatalogItem.family_id || selectedCatalogItem.id),
        detail: `${String(selectedCatalogItem.family_id || selectedCatalogItem.category || 'familia')} | ${String(
          selectedCatalogItem.family_type || selectedCatalogItem.technical_name || 'tipo'
        )}`,
        helper: publicDemo && ['interior', 'naiade'].includes(normalizedActiveModule)
          ? 'Mova o cursor no canvas para ver o preview. Clique para confirmar.'
          : workspaceReady
            ? 'Arraste para o canvas ou insira agora.'
            : 'Item preparado. Continue pelo canvas.',
        previewSrc: catalogPreviewSource(selectedCatalogItem),
      }
    }

    if (minimalMode && sceneAuthoringElementCount > 0) {
      return {
        eyebrow: 'Edicao ativa',
        title: 'Continue editando a planta',
        detail: `${sceneAuthoringElementCount} elemento${sceneAuthoringElementCount === 1 ? '' : 's'} no modelo`,
        helper: 'Selecione um elemento no canvas ou escolha outro item do catalogo.',
        previewSrc: null,
      }
    }

    if (minimalMode) {
      const heroCopy = resolveModuleHeroCopy(normalizedActiveModule, title)
      return {
        eyebrow: 'Primeiro gesto',
        title: heroCopy.title,
        detail: heroCopy.outcome,
        helper: hiddenTechnicalIssue
          ? heroCopy.detail
          : heroCopy.detail,
        previewSrc: null,
      }
    }

    return {
      eyebrow: 'Workspace',
      title: title,
      detail: catalogContextSummary.title,
      helper: catalogContextSummary.detail,
      previewSrc: null,
    }
  }, [
    activeModule,
    catalogContextSummary.detail,
    catalogContextSummary.title,
    selectedAnalysisHighlight?.message,
    selectedCatalogItem,
    selectedViewerElement,
    sceneAuthoringElementCount,
    title,
    hiddenTechnicalIssue,
    minimalMode,
    normalizedActiveModule,
    publicDemo,
    workspaceReady,
  ])
  const moduleHeroCopy = React.useMemo(
    () => resolveModuleHeroCopy(normalizedActiveModule, title),
    [normalizedActiveModule, title]
  )
  const moduleSupportsPlanInsertion = ['interior', 'naiade'].includes(normalizedActiveModule)
  const viewerHeroCard = React.useMemo(() => {
    const priorityItem = catalogIndex.get(String(catalogContextSummary.priorityItemIds[0] || '')) || null
    const suggestedItem = selectedCatalogItem || priorityItem || minimalCatalogRailItems[0] || null
    const selectedItemLabel = suggestedItem
      ? String(suggestedItem.name || suggestedItem.family_id || suggestedItem.family_type || suggestedItem.id)
      : ''

    if (selectedCatalogItem) {
      return {
        title: moduleHeroCopy.title,
        detail: `Pronto para posicionar: ${selectedItemLabel}.`,
        outcome: moduleHeroCopy.outcome,
        label: moduleSupportsPlanInsertion ? 'Ver preview' : 'Inserir agora',
        onClick: () => {
          if (moduleSupportsPlanInsertion) {
            releaseClarityLock()
            focusViewerSurface()
            return
          }
          void handleInsertCatalogItem(selectedCatalogItem)
        },
        disabled: !workspaceReady || loading,
        ambientLabel: selectedItemLabel,
      }
    }

    if (viewerFirstAction) {
      return {
        title: moduleHeroCopy.title,
        detail: hiddenTechnicalIssue
          ? moduleHeroCopy.detail
          : moduleHeroCopy.detail,
        outcome: moduleHeroCopy.outcome,
        label: publicDemo && normalizedActiveModule === 'vesta' ? 'Clique no canvas' : moduleHeroCopy.actionLabel,
        onClick: viewerFirstAction.onClick,
        disabled: viewerFirstAction.disabled,
        ambientLabel: selectedItemLabel || moduleHeroCopy.ambientLabel,
      }
    }

    if (suggestedItem) {
      return {
        title: moduleHeroCopy.title,
        detail: hiddenTechnicalIssue
          ? moduleHeroCopy.detail
          : moduleHeroCopy.detail,
        outcome: moduleHeroCopy.outcome,
        label: moduleHeroCopy.actionLabel,
        onClick: () => {
          handleSelectCatalogItem(suggestedItem, { silent: true })
          if (moduleSupportsPlanInsertion) {
            releaseClarityLock()
            focusViewerSurface()
            return
          }
          if (workspaceReady) {
            void handleInsertCatalogItem(suggestedItem)
          }
        },
        disabled: loading,
        ambientLabel: selectedItemLabel || moduleHeroCopy.ambientLabel,
      }
    }

    return {
      title: moduleHeroCopy.title,
      detail: hiddenTechnicalIssue
        ? moduleHeroCopy.detail
        : moduleHeroCopy.detail,
      outcome: moduleHeroCopy.outcome,
      label: moduleHeroCopy.actionLabel,
      onClick: () => {
        void loadWorkspace()
      },
      disabled: loading,
      ambientLabel: moduleHeroCopy.ambientLabel,
    }
  }, [
    catalogContextSummary.priorityItemIds,
    catalogIndex,
    handleInsertCatalogItem,
    handleSelectCatalogItem,
    hiddenTechnicalIssue,
    focusViewerSurface,
    loadWorkspace,
    loading,
    minimalCatalogRailItems,
    moduleHeroCopy.actionLabel,
    moduleHeroCopy.ambientLabel,
    moduleHeroCopy.detail,
    moduleHeroCopy.outcome,
    moduleHeroCopy.title,
    normalizedActiveModule,
    moduleSupportsPlanInsertion,
    publicDemo,
    releaseClarityLock,
    selectedCatalogItem,
    viewerFirstAction,
    workspaceReady,
  ])
  const viewerBackdropPreviewSrc = React.useMemo(
    () => (selectedViewerElement?.id ? minimalSurfaceContext.previewSrc : null),
    [minimalSurfaceContext.previewSrc, selectedViewerElement?.id]
  )
  const handleClarityHeroAction = React.useCallback(() => {
    flushSync(() => {
      releaseClarityLock()
      focusViewerSurface()
    })
    if (typeof window === 'undefined') {
      viewerHeroCard.onClick()
      return
    }
    window.setTimeout(() => {
      viewerHeroCard.onClick()
    }, 0)
  }, [focusViewerSurface, releaseClarityLock, viewerHeroCard])
  const showMinimalViewerHero =
    minimalMode && clarityLockInitialState
  const showMinimalViewerChrome = minimalMode && !clarityLockInitialState
  const publicDemoVestaHero = publicDemo && normalizedActiveModule === 'vesta'
  const planInsertionEnabled = moduleSupportsPlanInsertion
  const showPublicDemoCanvasGuide =
    planInsertionEnabled &&
    sceneAuthoringElementCount === 0
  const publicDemoCanvasInsertionItem =
    planInsertionEnabled
      ? selectedCatalogItem ?? moduleCatalogItems[0] ?? null
      : null
  const handlePublicDemoPlanInsertion = React.useCallback(
    (position: [number, number, number]) => {
      if (!publicDemoCanvasInsertionItem) {
        return
      }
      void handleInsertCatalogItem(publicDemoCanvasInsertionItem, position)
    },
    [handleInsertCatalogItem, publicDemoCanvasInsertionItem]
  )
  const effectiveMinimalLayout = React.useMemo(() => {
    if (clarityLockInitialState) {
      return {
        showBrowser: false,
        showProperties: false,
        browserAutoCollapsed: false,
        propertiesAutoCollapsed: false,
      }
    }

    const requestedBrowser = minimalBrowserVisible && !shellFocusMode
    const requestedProperties = minimalPropertiesVisible && !shellFocusMode
    let showBrowser = requestedBrowser
    let showProperties = requestedProperties

    if (selectedViewerElement?.id && showProperties) {
      showBrowser = false
    }

    if (workspaceShellWidth > 0) {
      if (showBrowser && showProperties && workspaceShellWidth < 1420) {
        showProperties = false
      }
      if (showBrowser && workspaceShellWidth < 1100) {
        showBrowser = false
      }
      if (showProperties && workspaceShellWidth < 1080) {
        showProperties = false
      }
    }

    return {
      showBrowser,
      showProperties,
      browserAutoCollapsed: requestedBrowser && !showBrowser,
      propertiesAutoCollapsed: requestedProperties && !showProperties,
    }
  }, [clarityLockInitialState, minimalBrowserVisible, minimalPropertiesVisible, selectedViewerElement?.id, shellFocusMode, workspaceShellWidth])
  const minimalGridColumns = React.useMemo(() => {
    if (!minimalMode) {
      return 'lg:grid-cols-[minmax(0,1fr)_336px]'
    }
    if (effectiveMinimalLayout.showBrowser && effectiveMinimalLayout.showProperties) {
      return 'lg:grid-cols-[300px_minmax(820px,1fr)_300px]'
    }
    if (effectiveMinimalLayout.showBrowser) {
      return 'lg:grid-cols-[300px_minmax(820px,1fr)]'
    }
    if (effectiveMinimalLayout.showProperties) {
      return 'lg:grid-cols-[minmax(820px,1fr)_300px]'
    }
    return 'lg:grid-cols-[minmax(0,1fr)]'
  }, [effectiveMinimalLayout.showBrowser, effectiveMinimalLayout.showProperties, minimalMode])
  const pureViewMode: '2D' | '3D' = viewMode === '3d' || activeWorkspaceViewKind === '3d' || viewportViewType === '3d' ? '3D' : '2D'
  const planModeActive = pureViewMode === '2D'
  const activeViewLabel =
    MINIMAL_VIEW_CHOICES.find((item) => item.kind === activeWorkspaceViewKind)?.label || activeWorkspaceViewKind
  const showThreeViewerSurface = pureViewMode === '3D'
  const showGenericPlanSurface = planModeActive && !renderViewerOverlay
  const handlePureViewModeChange = React.useCallback(
    (mode: '2D' | '3D') => {
      setActiveWorkspaceViewKind(mode === '3D' ? '3d' : 'floor_plan')
      setViewportViewType(mode === '3D' ? '3d' : 'plan')
      if (mode === '3D' && !viewportHasCameraTransform) {
        const isoCamera = buildIsoCameraForElements(sceneElements)
        setViewportCamera(isoCamera)
        setCamera({ position: isoCamera.position, target: isoCamera.target, zoom: 1 })
      }
      setStatusMessage(mode === '3D' ? 'Visualizacao 3D isolada ativa.' : 'Edicao 2D isolada ativa.')
      setShellInteractionState(mode === '3D' ? 'inspecting' : 'tool_selected')
    },
    [sceneElements, setActiveWorkspaceViewKind, setCamera, setShellInteractionState, setViewportCamera, setViewportViewType, viewportHasCameraTransform]
  )
  const renderViewModeToggle = React.useCallback(
    (tone: 'light' | 'dark' = 'dark') => {
      const dark = tone === 'dark'
      return (
        <div
          className={`inline-flex overflow-hidden rounded-md border ${
            dark ? 'border-white/15 bg-slate-950/52' : 'border-slate-200 bg-white/92 shadow-sm'
          }`}
          data-testid="view-mode-toggle"
          aria-label="Modo de visualizacao"
        >
          {(['2D', '3D'] as const).map((mode) => {
            const active = pureViewMode === mode
            return (
              <button
                key={mode}
                type="button"
                data-testid={mode === '2D' ? 'view-mode-2d' : 'view-mode-3d'}
                className={`h-8 min-w-10 px-3 text-xs font-semibold transition ${
                  active
                    ? dark
                      ? 'bg-white text-slate-950'
                      : 'bg-slate-900 text-white'
                    : dark
                      ? 'text-slate-100 hover:bg-white/10'
                      : 'text-slate-600 hover:bg-slate-100'
                }`}
                aria-pressed={active}
                onClick={() => handlePureViewModeChange(mode)}
              >
                {mode}
              </button>
            )
          })}
        </div>
      )
    },
    [handlePureViewModeChange, pureViewMode]
  )

  const handleCreate = async (event: React.FormEvent) => {
    event.preventDefault()
    if (!activeResource) {
      return
    }
    if (!workspaceReady || !activeResource.endpoint) {
      setErrorMessage(workspaceDisabledReason || 'Defina project_id e revision_id antes de criar itens.')
      return
    }

    try {
      const payload = activeResource.buildPayload(formValues)
      if (!payload.id) {
        payload.id = makeAutoId(activeResource.idPrefix)
      }
      const payloadId = String(payload.id)
      const existingItem = activeItems.find((item) => String(item.id) === payloadId)
      if (existingItem) {
        const lockReady = await acquireLockForItem(payloadId, activeResource.key)
        if (!lockReady) {
          return
        }
      }
      const response = await apiClient.post(activeResource.endpoint, payload)
      if (response.error) {
        throw new Error(response.error)
      }
      collectProjectItemsFromPlacement(
        { endpoint: activeResource.endpoint, payload },
        response.data
      ).forEach(({ resourceKey, item }) => {
        useProjectStore.getState().upsertItem(resourceKey, item)
      })
      setPendingViewerSelectionIds(
        collectPreferredSelectionIdsFromPlacements([{ endpoint: activeResource.endpoint, payload }])
      )
      setStatusMessage(`${activeResource.label} criado com sucesso.`)
      setCollaborationNotice('')
      setFormValues(buildInitialValues(activeResource))
      setReviewFormValues((current) => ({
        ...current,
        discipline: current.discipline || activeModule,
        elementId: payloadId,
      }))
      if (existingItem) {
        setEditingElementId(payloadId)
      }
      await loadWorkspace()
      await loadCollaborationSummary()
      await loadCoordinationSummary()
      await loadPropagationSummary()
      await loadReviewSummary()
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : 'Falha ao criar item.')
    }
  }

  const handleDelete = React.useCallback(async (
    itemId: string,
    options: {
      resource?: DisciplineResourceConfig
      elementId?: string
      label?: string
    } = {}
  ) => {
    const targetResource = options.resource ?? activeResource
    if (!targetResource) {
      return
    }
    if (!workspaceReady || !targetResource.endpoint) {
      setErrorMessage(workspaceDisabledReason || 'Defina project_id e revision_id antes de remover itens.')
      return
    }

    const elementId = String(options.elementId || itemId)
    const label = options.label || itemId

    try {
      setDeletingElementId(elementId)
      setStatusMessage(`Removendo ${label}...`)
      await new Promise((resolve) => window.setTimeout(resolve, 160))
      const lockReady = await acquireLockForItem(itemId, targetResource.key)
      if (!lockReady) {
        setDeletingElementId(null)
        return
      }
      const response = await apiClient.delete(appendEndpointSegment(targetResource.endpoint, itemId))
      if (response.error) {
        throw new Error(response.error)
      }
      useProjectStore.getState().removeItem(targetResource.key, itemId)
      if (String(selectedViewerElement?.id || '') === elementId) {
        setSelectedViewerElement(null)
        setHoveredViewerElementId(null)
      }
      setStatusMessage(`${label} removido com sucesso.`)
      await loadWorkspace()
      await releaseLockForItem(itemId)
      await loadCollaborationSummary()
      await loadCoordinationSummary()
      await loadReviewSummary()
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : 'Falha ao remover item.')
    } finally {
      setDeletingElementId(null)
    }
  }, [
    activeResource,
    acquireLockForItem,
    loadCollaborationSummary,
    loadCoordinationSummary,
    loadReviewSummary,
    loadWorkspace,
    releaseLockForItem,
    selectedViewerElement?.id,
    workspaceDisabledReason,
    workspaceReady,
  ])

  const handleDeleteSelection = React.useCallback(async () => {
    focusViewerSurface()
    const target = resolveDeletionTarget({
      resources,
      itemsByResource,
      activeResource,
      selectedViewerElement,
    })
    if (!target) {
      setErrorMessage('Nenhum elemento selecionado')
      setStatusMessage('Nenhum elemento selecionado')
      return
    }
    if (target.resource.allowDelete === false) {
      setErrorMessage('O elemento selecionado nao pode ser removido neste contexto.')
      return
    }
    await handleDelete(target.itemId, {
      resource: target.resource,
      elementId: target.elementId,
      label: target.label,
    })
  }, [activeResource, focusViewerSurface, handleDelete, itemsByResource, resources, selectedViewerElement])

  React.useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key !== 'Delete' || isEditableTarget(event.target)) {
        return
      }
      if (loading || updatingElement || deletingElementId) {
        return
      }
      event.preventDefault()
      void handleDeleteSelection()
    }

      window.addEventListener('keydown', handleKeyDown)
    return () => {
      window.removeEventListener('keydown', handleKeyDown)
    }
  }, [deletingElementId, handleDeleteSelection, loading, updatingElement])

  const handleEdit = async (item: any) => {
    if (!activeResource?.buildFormValues) {
      return
    }
    const itemId = String(item.id)
    const lockReady = await acquireLockForItem(itemId, activeResource.key)
    if (!lockReady) {
      return
    }
    setEditingElementId(itemId)
    setReviewFormValues((current) => ({
      ...current,
      discipline: activeModule,
      elementId: itemId,
    }))
    setFormValues(activeResource.buildFormValues(item))
    setStatusMessage(`Editando ${activeResource.label}. Reenvie o mesmo ID para atualizar o item.`)
    setErrorMessage('')
    setCollaborationNotice('')
  }

  const handleToggleLock = async (itemId: string) => {
    const currentLock = locksByElementId.get(itemId)
    if (currentLock?.user_id === collaborationIdentity.userId) {
      const released = await releaseLockForItem(itemId)
      if (released) {
        setStatusMessage(`Lock liberado para ${itemId}.`)
      }
      return
    }

    const acquired = await acquireLockForItem(itemId, activeResource?.key)
    if (acquired) {
      setEditingElementId(itemId)
      setReviewFormValues((current) => ({
        ...current,
        discipline: activeModule,
        elementId: itemId,
      }))
      setStatusMessage(`Lock adquirido para ${itemId}.`)
    }
  }

  return (
    <div ref={workspaceShellRef} className="h-full flex flex-col bg-slate-50">
      {!minimalMode ? (
        <div className="border-b border-slate-200 bg-white px-5 py-4">
          <div className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
            <div>
              <h2 className="text-xl font-semibold text-slate-900">{title}</h2>
              <p className="text-sm text-slate-600">{subtitle}</p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <Button
                type="button"
                size="sm"
                variant={showWorkflowDeck ? 'default' : 'outline'}
                onClick={() => setShowWorkflowDeck((current) => !current)}
              >
                {showWorkflowDeck ? 'Ocultar workflow' : 'Mostrar workflow'}
              </Button>
              {metrics.map((metric) => (
                <div
                  key={metric.label}
                  className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2"
                >
                  <div className="text-[11px] uppercase tracking-wide text-slate-500">{metric.label}</div>
                  <div className="text-sm font-semibold text-slate-900">{metric.value}</div>
                </div>
              ))}
            </div>
          </div>
          <WorkspaceNoticeStrip items={workspaceNoticeItems} className="mt-3" />
        </div>
      ) : null}

      {!minimalMode && showWorkflowDeck ? (
      <div className="border-b border-slate-200 bg-stone-50 px-5 py-3">
        <div className="grid gap-3 lg:grid-cols-[1.35fr_0.85fr]">
          <div className="grid gap-3 sm:grid-cols-4">
            {[
              {
                label: 'Modelar',
                tone: 'border-sky-200 bg-sky-50 text-sky-700',
                value: `${sceneElements.length} elemento(s)`,
              },
              {
                label: 'Analisar',
                tone: 'border-amber-200 bg-amber-50 text-amber-700',
                value: analysisPayload ? `${analysisPayload.issue_groups?.length ?? 0} grupo(s)` : 'pronto para rodar',
              },
              {
                label: 'Revisar',
                tone: 'border-violet-200 bg-violet-50 text-violet-700',
                value: `${reviewSummary?.review_count ?? 0} review(s)`,
              },
              {
                label: 'Corrigir',
                tone: 'border-emerald-200 bg-emerald-50 text-emerald-700',
                value: selectedViewerElement?.id ? String(selectedViewerElement.id) : 'selecione um elemento',
              },
            ].map((step) => (
              <div key={step.label} className={`rounded-xl border px-3 py-3 ${step.tone}`}>
                <div className="text-[11px] font-medium uppercase tracking-wide">{step.label}</div>
                <div className="mt-1 text-sm font-semibold">{step.value}</div>
              </div>
            ))}
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <div className="text-sm font-semibold text-slate-900">Fluxo Continuo</div>
                <div className="mt-1 text-xs text-slate-500">
                  Sugestoes contextuais baseadas em conhecimento, analise e elemento selecionado.
                </div>
              </div>
              <div className="flex flex-wrap gap-2">
                {workspaceReady && projectId && revisionId && ['electrical', 'hydraulic', 'structural', 'interior'].includes(normalizedActiveModule) ? (
                  <Button type="button" size="sm" variant="outline" onClick={() => void loadAnalysisSummary()}>
                    Analisar projeto
                  </Button>
                ) : null}
                {selectedAnalysisHighlight ? (
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    onClick={() => {
                      setStatusMessage(`Sugestao pronta para ${selectedAnalysisHighlight.element_id}: ${selectedAnalysisHighlight.message}`)
                    }}
                  >
                    Corrigir com sugestao
                  </Button>
                ) : null}
                {selectedViewerElement?.id ? (
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    onClick={() => {
                      setReviewFormValues((current) => ({
                        ...current,
                        discipline: current.discipline || activeModule,
                        elementId: String(selectedViewerElement.id),
                      }))
                      setStatusMessage(`Problema preparado para revisao em ${String(selectedViewerElement.id)}.`)
                    }}
                  >
                    Revisar problema
                  </Button>
                ) : null}
              </div>
            </div>
            {showWorkflowWorkspaceState && effectiveWorkspaceState ? (
              <div className="mt-3">
                <WorkspaceStatePanel state={effectiveWorkspaceState} surface="workflow" />
              </div>
            ) : null}
            {workflowNextActions.length ? (
              <div className="mt-3 flex flex-wrap gap-2">
                {workflowNextActions.map((action) => (
                  <span
                    key={action}
                    className="rounded-full border border-slate-200 bg-slate-50 px-2 py-1 text-xs text-slate-600"
                  >
                    {action}
                  </span>
                ))}
              </div>
            ) : null}
            {workflowCommands.length ? (
              <div className="mt-3 flex flex-wrap gap-2">
                {workflowCommands.map((command) => (
                  <Button
                    key={`${command.label}-${command.item.id}`}
                    type="button"
                    size="sm"
                    variant="outline"
                    onClick={() => {
                      handleSelectCatalogItem(command.item, { silent: true })
                      void handleInsertCatalogItem(command.item)
                    }}
                  >
                    {command.label}
                  </Button>
                ))}
              </div>
            ) : null}
            {workflowPresetSuggestions.length ? (
              <div className="mt-3 flex flex-wrap gap-2">
                {workflowPresetSuggestions.map((item) => (
                  <Button
                    key={item.id}
                    type="button"
                    size="sm"
                    variant="outline"
                    onClick={() => {
                      handleSelectCatalogItem(item, { silent: true })
                      void handleInsertCatalogItem(item)
                    }}
                  >
                    Sugerir: {item.name}
                  </Button>
                ))}
              </div>
            ) : null}
            {shouldShowSharedMinervaPanel ? (
              <div className="mt-3">
                <AiUserAssistPanel
                  eyebrow="Minerva"
                  title={`Assistente contextual | ${title}`}
                  message={sharedMinervaMessage}
                  contextItems={sharedMinervaContextItems}
                  findings={sharedMinervaFindings}
                  suggestions={sharedMinervaSuggestions}
                  actions={[
                    {
                      label: 'Atualizar contexto',
                      onClick: () => {
                        void loadWorkspace()
                      },
                      disabled: loading,
                      variant: 'outline' as const,
                    },
                    ...(workflowCommands[0]
                      ? [
                          {
                            label: workflowCommands[0].label,
                            onClick: () => {
                              handleSelectCatalogItem(workflowCommands[0].item, { silent: true })
                              void handleInsertCatalogItem(workflowCommands[0].item)
                            },
                            disabled: loading,
                            variant: 'default' as const,
                          },
                        ]
                      : []),
                    ...(workflowPresetSuggestions[0]
                      ? [
                          {
                            label: `Sugerir ${String(
                              workflowPresetSuggestions[0].name || workflowPresetSuggestions[0].family_id || 'preset'
                            )}`,
                            onClick: () => {
                              handleSelectCatalogItem(workflowPresetSuggestions[0], { silent: true })
                              void handleInsertCatalogItem(workflowPresetSuggestions[0])
                            },
                            disabled: loading,
                            variant: 'outline' as const,
                          },
                        ]
                      : []),
                  ].slice(0, 3)}
                  statusLabel={
                    selectedAnalysisHighlight
                      ? 'issue ativa'
                      : selectedViewerElement?.id
                        ? 'elemento em foco'
                        : 'contexto pronto'
                  }
                />
              </div>
            ) : null}
            <div className="mt-4 rounded-xl border border-slate-200 bg-slate-50 p-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <div className="text-sm font-semibold text-slate-900">
                    {authoringKit ? 'AuthoringKit' : 'Padrao de operacao'}
                  </div>
                  <div className="mt-1 text-xs text-slate-500">
                    {authoringKit
                      ? 'Create, modify e analyze ficam visiveis no mesmo bloco para reduzir sensacao de CRUD e reforcar edicao espacial.'
                      : 'Mantem a mesma leitura de UX entre modulos: selecionar, editar, inserir e revisar.'}
                  </div>
                </div>
                <span className="rounded-full border border-slate-200 bg-white px-2 py-1 text-[11px] text-slate-600">
                  {authoringKit?.defaultMode ? `modo ${authoringKit.defaultMode}` : 'comportamento previsivel'}
                </span>
              </div>
              {authoringKit ? (
                <div className="mt-3 grid gap-2 lg:grid-cols-3">
                  {[
                    { label: 'Create', items: authoringKit.createTools },
                    { label: 'Modify', items: authoringKit.modifyTools },
                    { label: 'Analyze', items: authoringKit.analyzeTools },
                  ].map((group) => (
                    <div key={group.label} className="rounded-lg border border-slate-200 bg-white px-3 py-3 text-xs text-slate-600">
                      <div className="font-medium uppercase tracking-wide text-slate-500">{group.label}</div>
                      <div className="mt-2 flex flex-wrap gap-2">
                        {group.items.map((item) => (
                          <span key={item} className="rounded-full border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] text-slate-700">
                            {item}
                          </span>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              ) : null}
              {authoringKit?.spatialEditingHint ? (
                <div className="mt-3 rounded-lg border border-sky-200 bg-sky-50 px-3 py-3 text-xs text-sky-800">
                  {authoringKit.spatialEditingHint}
                </div>
              ) : null}
              <div className="mt-3 grid gap-2 sm:grid-cols-2 xl:grid-cols-4">
                {trustIndicators.map((indicator) => (
                  <div key={indicator.label} className={`rounded-lg border px-3 py-3 text-xs ${trustLevelClasses(indicator.level)}`}>
                    <div className="font-medium uppercase tracking-wide">{indicator.label}</div>
                    <div className="mt-1 text-sm">{indicator.level}</div>
                    <div className="mt-1">{indicator.detail}</div>
                  </div>
                ))}
              </div>
              <div className="mt-3 grid gap-2 sm:grid-cols-2 xl:grid-cols-4">
                {predictableUxActions.map((action) => (
                  <div key={action.label} className="rounded-lg border border-slate-200 bg-white px-3 py-3 text-xs text-slate-600">
                    <div className="font-medium uppercase tracking-wide text-slate-500">{action.label}</div>
                    <div className="mt-1 text-slate-900">{action.detail}</div>
                  </div>
                ))}
              </div>
              <div className="mt-3 rounded-xl border border-slate-200 bg-white p-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <div className="text-sm font-semibold text-slate-900">Catalogo visivel no workflow</div>
                    <div className="mt-1 text-xs text-slate-500">
                      {moduleCatalogFallbackActive
                        ? 'Catalogo demo disponivel para continuar o fluxo no canvas.'
                        : 'Families, tipos e classificacao tecnica ficam acessiveis no mesmo fluxo do viewer, browser e inspector.'}
                    </div>
                  </div>
                  <span className="rounded-full border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] text-slate-600">
                    {catalogCoverageMetrics.items} item(ns)
                  </span>
                </div>

                <div className="mt-3 grid gap-2 sm:grid-cols-4">
                  <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-3">
                    <div className="text-[11px] uppercase tracking-wide text-slate-500">Familias</div>
                    <div className="mt-1 text-sm font-semibold text-slate-900">
                      {catalogCoverageMetrics.families} familias | {catalogCoverageMetrics.categories} categorias
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-3">
                    <div className="text-[11px] uppercase tracking-wide text-slate-500">Standards</div>
                    <div className="mt-1 text-sm font-semibold text-slate-900">
                      SINAPI {catalogCoverageMetrics.sinapi} | ABNT {catalogCoverageMetrics.abnt} | IFC {catalogCoverageMetrics.ifc}
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-3">
                    <div className="text-[11px] uppercase tracking-wide text-slate-500">Comercial</div>
                    <div className="mt-1 text-sm font-semibold text-slate-900">
                      reais {catalogCoverageMetrics.real} | marketplace {catalogCoverageMetrics.marketplace}
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-3">
                    <div className="text-[11px] uppercase tracking-wide text-slate-500">Fabricante e custo</div>
                    <div className="mt-1 text-sm font-semibold text-slate-900">
                      fabricante {catalogCoverageMetrics.manufacturers} | custo {catalogCoverageMetrics.costHooks}
                    </div>
                  </div>
                </div>

                {catalogFamilyCoverage.length ? (
                  <div className="mt-3">
                    <div className="text-[11px] font-medium uppercase tracking-wide text-slate-500">Browser de familias</div>
                    <div className="mt-2 flex flex-wrap gap-2">
                      {catalogFamilyCoverage.map((family) => (
                        <button
                          key={family.key}
                          type="button"
                          className="rounded-full border border-slate-200 bg-white px-3 py-1.5 text-xs text-slate-700 transition hover:border-slate-300 hover:bg-slate-50"
                          onClick={() => handleSelectCatalogFamily(family.key)}
                        >
                          {family.label} | {family.count}
                          {family.categoryLabel ? ` | ${family.categoryLabel}` : ''}
                        </button>
                      ))}
                    </div>
                  </div>
                ) : null}

                {catalogCategoryCoverage.length ? (
                  <div className="mt-3 flex flex-wrap gap-2">
                    {catalogCategoryCoverage.map(([category, count]) => (
                      <span
                        key={category}
                        className="rounded-full border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] text-slate-600"
                      >
                        {category} | {count}
                      </span>
                    ))}
                  </div>
                ) : null}
              </div>
            </div>
          </div>
        </div>
      </div>
      ) : null}

      <div
        className={`grid flex-1 gap-0 ${minimalGridColumns} ${
          minimalMode ? 'h-[calc(100vh-4.5rem)] min-h-[620px] max-h-[calc(100vh-4.5rem)] overflow-hidden' : ''
        }`}
      >
        {!minimalMode ? (
        <div
          ref={viewerDropRef}
          tabIndex={-1}
          className="relative min-h-[74vh] border-r border-slate-200 bg-white"
          onDragOver={handleViewerDragOver}
          onDragLeave={handleViewerDragLeave}
          onDrop={(event) => {
            void handleViewerDrop(event)
          }}
        >
          {showThreeViewerSurface ? (
            <BIMViewer
              sceneData={sceneData}
              collaboration={viewerCollaboration}
              coordination={viewerCoordination}
              review={viewerReview}
              analysis={viewerAnalysis}
              showFirstActionOverlay={false}
              onElementSelect={handleViewerSelect}
              onElementHover={handleViewerHover}
              onRequestTransform={(request) => {
                void handleViewerTransformRequest(request)
              }}
              onEditingModeChange={setViewerTransformMode}
              editingSurface={viewerEditingSurface}
              canvasHud={viewerCanvasHud}
              onResolveFocusedClash={() => {
                void handleResolveClash(selectedClash)
              }}
              selectedElementId={selectedViewerElement?.id ? String(selectedViewerElement.id) : null}
              deletingElementId={deletingElementId}
              hoveredElementId={hoveredViewerElementId}
              className="h-full w-full"
            />
          ) : showGenericPlanSurface ? (
            <PlanProjectionCanvas
              sceneData={sceneData}
              title={title}
              activeViewLabel={activeViewLabel}
              selectedElementId={selectedViewerElement?.id ? String(selectedViewerElement.id) : null}
              hoveredElementId={hoveredViewerElementId}
              insertionPreviewItem={publicDemoCanvasInsertionItem}
              onInsertionConfirm={handlePublicDemoPlanInsertion}
              onElementSelect={handleViewerSelect}
              onElementHover={handleViewerHover}
            />
          ) : (
            <div className="pointer-events-none absolute inset-0 bg-[#f8fafc]" aria-hidden="true" />
          )}
          {!clarityLockInitialState ? (
            <div className="pointer-events-auto absolute right-4 bottom-4 z-30">
              {renderViewModeToggle('light')}
            </div>
          ) : null}
          {showHeroCard && (
            <CanvasHeroCard
              visible={showHeroCard}
              title={heroCanvasCopy.title}
              detail={heroCanvasCopy.detail}
              actionLabel={publicDemo && normalizedActiveModule === 'vesta' ? 'Clique no canvas' : heroCanvasCopy.actionLabel}
              outcome={heroCanvasCopy.outcome}
              nonInteractive={publicDemo && normalizedActiveModule === 'vesta'}
              onAction={() => {
                workspaceShellRef.current?.scrollIntoView({ behavior: 'smooth', block: 'center' })
              }}
            />
          )}
          {viewerCatalogDragPreview ? (
            <div
              className="pointer-events-none absolute z-[21]"
              style={{
                left: `${viewerCatalogDragPreview.screenX}px`,
                top: `${viewerCatalogDragPreview.screenY}px`,
                transform: 'translate(18px, -18px)',
              }}
            >
              <div className="rounded-2xl border border-emerald-200 bg-white/96 px-3 py-3 shadow-lg backdrop-blur">
                <div className="text-[10px] font-semibold uppercase tracking-[0.18em] text-emerald-700">
                  Solte para inserir
                </div>
                <div className="mt-1 text-sm font-semibold text-slate-900">
                  {viewerCatalogDragPreview.itemLabel}
                </div>
                <div className="mt-1 text-xs text-slate-600">
                  Preview de drop com {viewerCatalogDragPreview.snapLabel}.
                </div>
                <div className="mt-2 rounded-full border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] text-slate-600">
                  [{viewerCatalogDragPreview.world[0].toFixed(1)}, {viewerCatalogDragPreview.world[1].toFixed(1)},{' '}
                  {viewerCatalogDragPreview.world[2].toFixed(1)}]
                </div>
              </div>
            </div>
          ) : null}
          {!minimalMode && showWorkflowDeck && (propagationSummary || propagationNotice) ? (
            <div className="pointer-events-auto absolute left-4 top-4 z-20 w-[320px] rounded-2xl border border-slate-200 bg-white/95 p-4 shadow-sm">
              <div className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-500">Propagation</div>
              <div className="mt-1 text-sm font-semibold text-slate-900">
                {propagationSummary
                  ? `${Number(propagationSummary.relationship_count ?? 0)} relacao(oes) entre modulos`
                  : 'Propagation indisponivel'}
              </div>
              <div className="mt-2 text-xs text-slate-600">
                {propagationSummary
                  ? `Modulos afetados: ${propagationModules.join(', ') || 'n/a'}`
                  : propagationNotice}
              </div>
              {propagationSummary?.relationships?.length ? (
                <div className="mt-3 space-y-2">
                  {propagationSummary.relationships.slice(0, 3).map((relationship: any) => (
                    <div key={`${relationship.source_module}_${relationship.target_module}_${relationship.shared_element_id}`} className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-600">
                      <div className="font-semibold text-slate-900">
                        {relationship.source_module} {'->'} {relationship.target_module}
                      </div>
                      <div className="mt-1">
                        elemento compartilhado: {relationship.shared_element_id} | status {relationship.status}
                      </div>
                    </div>
                  ))}
                </div>
              ) : null}
            </div>
          ) : null}
          {showCanvasWorkspaceState && visibleWorkspaceState && !hiddenTechnicalIssue ? (
            <div className="pointer-events-none absolute left-4 top-4 z-20 max-w-md">
              <div className="pointer-events-auto">
                <WorkspaceStatePanel state={visibleWorkspaceState} surface="canvas" />
              </div>
            </div>
          ) : null}
          {!minimalMode && showWorkflowDeck ? (
            <div className="pointer-events-auto absolute right-4 top-4 z-20 w-[320px] rounded-2xl border border-slate-200 bg-white/95 p-4 shadow-sm">
            <div className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-500">UX Trust Layer</div>
            <div className="mt-1 text-sm font-semibold text-slate-900">
              Confiança operacional do editor compartilhado
            </div>
            <div className="mt-3 grid gap-2">
              {trustIndicators.map((indicator) => (
                <div key={indicator.label} className={`rounded-xl border px-3 py-3 text-xs ${trustLevelClasses(indicator.level)}`}>
                  <div className="font-medium uppercase tracking-wide">{indicator.label}</div>
                  <div className="mt-1 text-sm">{indicator.level}</div>
                  <div className="mt-1">{indicator.detail}</div>
                </div>
              ))}
            </div>
            </div>
          ) : null}
          {renderViewerOverlay ? (
            <div className="aurion-overlay-safe absolute inset-0 z-10">
              {renderViewerOverlay({
                itemsByResource,
                summaryPayload,
                sceneData,
                loading,
                activeResourceKey,
                selectedViewerElement,
                hoveredViewerElementId,
                clarityLockInitial: clarityLockInitialState,
                reloadWorkspace: loadWorkspace,
                selectViewerElement: handleViewerSelect,
              })}
            </div>
          ) : null}
        </div>
        ) : null}

        {minimalMode ? (
          <>
            {effectiveMinimalLayout.showBrowser ? (
              <div
                className="hidden h-full flex-col overflow-hidden border-r border-slate-800/80 bg-[linear-gradient(180deg,#0f1d42_0%,#152b59_100%)] text-white lg:flex"
                data-testid="catalog-panel"
                data-catalog-testid="minimal-catalog-browser"
              >
                <div className="border-b border-white/10 px-4 py-3">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="text-[11px] font-semibold uppercase tracking-[0.2em] text-slate-300">
                        Biblioteca
                      </div>
                      <div className="mt-1 text-lg font-semibold text-white">Catalogo real</div>
                      <div className="mt-1 text-sm text-slate-200">
                        {hiddenTechnicalIssue
                          ? 'Itens locais continuam disponiveis para selecao e drop.'
                          : 'Filtre, selecione e arraste para o canvas quando entrar em acao.'}
                      </div>
                    </div>
                    <span className="rounded-full border border-white/15 bg-white/10 px-2 py-1 text-[11px] text-slate-100">
                      {moduleCatalogItems.length} itens
                    </span>
                  </div>

                  <Input
                    value={catalogQuery}
                    placeholder="Buscar produto"
                    data-testid="catalog-search-input"
                    className="mt-4 h-11 border-white/10 bg-white/95 text-slate-900 placeholder:text-slate-400"
                    onChange={(event) => setCatalogQuery(event.target.value)}
                  />

                  {hiddenTechnicalIssue ? (
                    <div className="mt-3 rounded-[22px] border border-emerald-200/25 bg-emerald-300/10 px-3 py-3 text-xs text-emerald-50">
                      Modo local ativo. Continue pelo canvas e pelo catalogo.
                    </div>
                  ) : moduleCatalogFallbackActive ? (
                    <div className="mt-3 rounded-[22px] border border-amber-200/30 bg-amber-300/10 px-3 py-3 text-xs text-amber-50">
                      Catalogo demo pronto. Escolha um item e posicione no canvas.
                    </div>
                  ) : null}

                  <div className="mt-4 rounded-[24px] border border-white/10 bg-white/8 px-3 py-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div>
                        <div className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-300">
                          Navegacao
                        </div>
                      </div>
                      <div className="flex flex-wrap gap-2">
                        <button
                          type="button"
                          className="rounded-full border border-white/15 bg-white/8 px-3 py-1.5 text-[11px] text-white transition hover:bg-white/14"
                          onClick={() => handleCatalogBackLevel()}
                        >
                          Voltar nivel
                        </button>
                        <button
                          type="button"
                          className="rounded-full border border-white/15 bg-white/8 px-3 py-1.5 text-[11px] text-white transition hover:bg-white/14"
                          onClick={() => {
                            dispatchCatalogState({ type: 'clearSelection' })
                            handleClearCatalogSelection()
                          }}
                        >
                          Limpar
                        </button>
                      </div>
                    </div>

                    {catalogDerived.breadcrumb.length ? (
                      <div className="mt-3 flex flex-wrap gap-2">
                        {catalogDerived.breadcrumb.map((item) => (
                          <button
                            key={`${item.level}-${item.key}`}
                            type="button"
                            className="rounded-full border border-cyan-200/40 bg-cyan-300/12 px-3 py-1.5 text-[11px] text-cyan-100 transition hover:bg-cyan-300/18"
                            onClick={() => {
                              if (item.level === 'category') {
                                handleSelectCatalogCategory(item.key)
                                return
                              }
                              if (item.level === 'subcategory') {
                                handleSelectCatalogSubcategory(item.key)
                                return
                              }
                              if (item.level === 'family') {
                                handleSelectCatalogFamily(item.key)
                                return
                              }
                              const targetItem = catalogIndex.get(item.key)
                              if (targetItem) {
                                handleSelectCatalogItem(targetItem, { silent: true })
                              }
                            }}
                          >
                            {item.label}
                          </button>
                        ))}
                      </div>
                    ) : null}

                    <div className="mt-3 flex flex-wrap gap-2">
                      <button
                        type="button"
                        className={`rounded-full border px-3 py-1.5 text-xs transition ${
                          !catalogState.category
                            ? 'border-cyan-200/60 bg-cyan-300/18 text-cyan-50'
                            : 'border-white/15 bg-white/8 text-white hover:bg-white/14'
                        }`}
                        onClick={() => handleSelectCatalogCategory(null)}
                      >
                        Todas
                      </button>
                      {catalogDerived.categories.slice(0, 8).map((category) => (
                        <button
                          key={category.key}
                          type="button"
                          className={`rounded-full border px-3 py-1.5 text-xs transition ${
                            catalogState.category === category.key
                              ? 'border-cyan-200/60 bg-cyan-300/18 text-cyan-50'
                              : 'border-white/15 bg-white/8 text-white hover:bg-white/14'
                          }`}
                          onClick={() => handleSelectCatalogCategory(category.key)}
                        >
                          {category.label} | {category.count}
                        </button>
                      ))}
                    </div>

                    {catalogState.category && catalogDerived.subcategories.length > 1 ? (
                      <div className="mt-3 flex flex-wrap gap-2">
                        <button
                          type="button"
                          className={`rounded-full border px-3 py-1.5 text-xs transition ${
                            !catalogState.subcategory
                              ? 'border-emerald-200/60 bg-emerald-300/16 text-emerald-50'
                              : 'border-white/15 bg-white/8 text-white hover:bg-white/14'
                          }`}
                          onClick={() => handleSelectCatalogSubcategory(null)}
                        >
                          Todas as subcategorias
                        </button>
                        {catalogDerived.subcategories.slice(0, 8).map((subcategory) => (
                          <button
                            key={subcategory.key}
                            type="button"
                            className={`rounded-full border px-3 py-1.5 text-xs transition ${
                              catalogState.subcategory === subcategory.key
                                ? 'border-emerald-200/60 bg-emerald-300/16 text-emerald-50'
                                : 'border-white/15 bg-white/8 text-white hover:bg-white/14'
                            }`}
                            onClick={() => handleSelectCatalogSubcategory(subcategory.key)}
                          >
                            {subcategory.label} | {subcategory.count}
                          </button>
                        ))}
                      </div>
                    ) : null}
                  </div>
                </div>

                <div className="flex-1 overflow-auto px-4 py-4">
                  <div className="grid gap-4">
                    {minimalCatalogRailItems.length ? (
                      minimalCatalogRailItems.map((item) => {
                        const previewSrc = catalogPreviewSource(item)
                        const selected = selectedCatalogItemId === item.id
                        return (
                          <article
                            key={item.id}
                            data-testid="catalog-item"
                            data-catalog-item-id={item.id}
                            className={`rounded-lg border p-3 transition ${
                              selected
                                ? '-translate-y-1 border-cyan-100/95 bg-[linear-gradient(180deg,rgba(255,255,255,0.36)_0%,rgba(34,211,238,0.22)_100%)] shadow-[0_26px_64px_rgba(8,47,73,0.42)] ring-2 ring-cyan-200/80'
                                : 'border-white/10 bg-white/8 shadow-[0_14px_34px_rgba(2,6,23,0.16)] hover:-translate-y-0.5 hover:border-cyan-100/45 hover:bg-white/12'
                            }`}
                          >
                            <button
                              type="button"
                              draggable
                              data-testid={`catalog-item-${item.id}`}
                              className="block w-full text-left"
                              onClick={() => handleSelectCatalogItem(item)}
                              onDragStart={(event) => handleCatalogDragStart(event, item)}
                            >
                              <div className="relative overflow-hidden rounded-md border border-white/10 bg-[linear-gradient(180deg,rgba(255,255,255,0.16)_0%,rgba(255,255,255,0.06)_100%)]">
                                {previewSrc ? (
                                  <img
                                    src={previewSrc}
                                    alt={String(item.name || item.id)}
                                    className={`${selected ? 'h-80' : 'h-48'} w-full object-cover`}
                                    onError={(event) => {
                                      event.currentTarget.src = generateCatalogPlaceholderDataUri(item)
                                    }}
                                  />
                                ) : (
                                  <div className={`flex ${selected ? 'h-80' : 'h-48'} items-end bg-[radial-gradient(circle_at_top,rgba(255,255,255,0.18)_0%,rgba(15,23,42,0.12)_62%,rgba(15,23,42,0.32)_100%)] p-4 text-sm font-semibold text-white`}>
                                    {String(item.family_type || item.category || item.name || item.id)}
                                  </div>
                                )}
                                {selected ? (
                                  <span className="absolute left-3 top-3 rounded-md border border-cyan-100 bg-white/95 px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.14em] text-cyan-700 shadow-sm">
                                    Ativo
                                  </span>
                                ) : null}
                              </div>
                              <div className="mt-3 text-base font-semibold text-white">
                                {String(item.name || item.family_id || item.family_type || item.id)}
                              </div>
                              <div className="mt-1 text-xs text-slate-200">
                                {String(item.family_id || item.category || 'familia')} | {String(
                                  item.family_type || item.technical_name || 'tipo'
                                )}
                              </div>
                              <div className="mt-3 flex flex-wrap gap-2 text-[11px]">
                                <span
                                  className={`rounded-full border px-2 py-1 ${
                                    item.placeholder
                                      ? 'border-amber-200/40 bg-amber-300/10 text-amber-50'
                                      : 'border-emerald-200/40 bg-emerald-300/10 text-emerald-50'
                                  }`}
                                >
                                  {item.placeholder ? 'placeholder' : 'real'}
                                </span>
                                {item.ifc_class ? (
                                  <span className="rounded-full border border-white/15 bg-white/8 px-2 py-1 text-slate-100">
                                    IFC {item.ifc_class}
                                  </span>
                                ) : null}
                                {typeof item.lod === 'number' ? (
                                  <span className="rounded-full border border-white/15 bg-white/8 px-2 py-1 text-slate-100">
                                    LOD {item.lod}
                                  </span>
                                ) : null}
                              </div>
                            </button>

                            <div className="mt-3 flex items-center gap-2">
                              <button
                                type="button"
                                  className="rounded-md border border-white/15 bg-white px-3 py-1.5 text-xs font-medium text-slate-900 transition hover:bg-slate-100"
                                onClick={() => {
                                  handleSelectCatalogItem(item, { silent: true })
                                  if (planInsertionEnabled) {
                                    focusViewerSurface()
                                    return
                                  }
                                  void handleInsertCatalogItem(item)
                                }}
                              >
                                {planInsertionEnabled ? 'Ver preview' : 'Inserir'}
                              </button>
                              <button
                                type="button"
                                  className="rounded-md border border-white/15 bg-transparent px-3 py-1.5 text-xs font-medium text-white transition hover:bg-white/10"
                                onClick={() => handleSelectCatalogItem(item)}
                              >
                                Preparar
                              </button>
                            </div>
                          </article>
                        )
                      })
                    ) : (
                      <div className="rounded-[24px] border border-dashed border-white/20 bg-white/8 px-4 py-5 text-sm text-slate-200">
                        Sem resultados. Limpe os filtros ou volte um nivel.
                      </div>
                    )}
                  </div>
                </div>
              </div>
            ) : null}

            <div
              ref={viewerDropRef}
              tabIndex={-1}
              className={`relative h-full min-h-0 overflow-hidden ${effectiveMinimalLayout.showProperties ? 'border-r border-slate-200' : ''} bg-slate-950`}
              onDragOver={handleViewerDragOver}
              onDragLeave={handleViewerDragLeave}
              onDrop={(event) => {
                void handleViewerDrop(event)
              }}
            >
              {showThreeViewerSurface ? (
                <BIMViewer
                  sceneData={sceneData}
                  collaboration={viewerCollaboration}
                  coordination={viewerCoordination}
                  review={viewerReview}
                  analysis={viewerAnalysis}
                  showFirstActionOverlay={false}
                  onElementSelect={handleViewerSelect}
                  onElementHover={handleViewerHover}
                  onRequestTransform={(request) => {
                    void handleViewerTransformRequest(request)
                  }}
                  onEditingModeChange={setViewerTransformMode}
                  editingSurface={viewerEditingSurface}
                  canvasHud={viewerCanvasHud}
                  onResolveFocusedClash={() => {
                    void handleResolveClash(selectedClash)
                  }}
                  selectedElementId={selectedViewerElement?.id ? String(selectedViewerElement.id) : null}
                  deletingElementId={deletingElementId}
                  hoveredElementId={hoveredViewerElementId}
                  className="h-full w-full"
                />
              ) : showGenericPlanSurface ? (
                <PlanProjectionCanvas
                  sceneData={sceneData}
                  title={title}
                  activeViewLabel={activeViewLabel}
                  selectedElementId={selectedViewerElement?.id ? String(selectedViewerElement.id) : null}
                  hoveredElementId={hoveredViewerElementId}
                  insertionPreviewItem={publicDemoCanvasInsertionItem}
                  onInsertionConfirm={handlePublicDemoPlanInsertion}
                  onElementSelect={handleViewerSelect}
                  onElementHover={handleViewerHover}
                />
              ) : (
                <div className="pointer-events-none absolute inset-0 bg-[#f8fafc]" aria-hidden="true" />
              )}
              {showThreeViewerSurface ? (
                <div className="pointer-events-none absolute inset-0 overflow-hidden">
                  <div className="absolute inset-0 bg-[linear-gradient(180deg,rgba(15,23,42,0.10)_0%,rgba(2,6,23,0.28)_100%)]" />
                  {viewerBackdropPreviewSrc ? (
                    <img
                      src={viewerBackdropPreviewSrc}
                      alt=""
                      className="absolute inset-y-0 right-0 h-full w-[46%] object-cover opacity-[0.12] blur-[2px] saturate-75"
                      onError={(event) => {
                        event.currentTarget.src = generateCatalogPlaceholderDataUri({ name: minimalSurfaceContext.title })
                      }}
                    />
                  ) : null}
                  <div className="absolute inset-x-0 bottom-0 h-40 bg-[linear-gradient(180deg,rgba(15,23,42,0)_0%,rgba(8,15,31,0.18)_52%,rgba(8,15,31,0.82)_100%)]" />
                  {sceneAuthoringElementCount === 0 && !showMinimalViewerHero && !clarityLockInitialState ? (
                    <div className="absolute bottom-24 left-16 h-48 w-72 rounded-lg border border-emerald-200/55 bg-emerald-200/10 shadow-[0_0_0_1px_rgba(167,243,208,0.18),0_36px_60px_rgba(2,6,23,0.28)] backdrop-blur-sm">
                      <div className="absolute inset-4 rounded-lg border border-emerald-100/55" />
                      <div className="absolute inset-x-8 bottom-8 h-20 rounded-lg border border-emerald-100/40" />
                    </div>
                  ) : null}
                </div>
              ) : null}
              {showMinimalViewerChrome ? (
                <>
                  <div className="pointer-events-auto absolute right-4 top-4 z-30 flex flex-wrap justify-end gap-2">
                    {renderViewModeToggle('dark')}
                    <button
                      type="button"
                      data-testid="minimal-toggle-browser"
                      className={`rounded-full border px-3 py-1.5 text-xs font-medium transition ${
                        effectiveMinimalLayout.showBrowser
                          ? 'border-cyan-200/40 bg-cyan-300/14 text-cyan-50'
                          : effectiveMinimalLayout.browserAutoCollapsed
                            ? 'border-amber-200/40 bg-amber-200/14 text-amber-50'
                            : 'border-white/10 bg-slate-950/52 text-slate-100 hover:border-white/16 hover:bg-slate-900/60'
                      }`}
                      onClick={() => setMinimalBrowserVisible((current) => !current)}
                    >
                      {effectiveMinimalLayout.browserAutoCollapsed ? 'Catalogo auto' : 'Catalogo'}
                    </button>
                    <button
                      type="button"
                      data-testid="minimal-toggle-info"
                      className={`rounded-full border px-3 py-1.5 text-xs font-medium transition ${
                        effectiveMinimalLayout.showProperties
                          ? 'border-cyan-200/40 bg-cyan-300/14 text-cyan-50'
                          : effectiveMinimalLayout.propertiesAutoCollapsed
                            ? 'border-amber-200/40 bg-amber-200/14 text-amber-50'
                            : 'border-white/10 bg-slate-950/52 text-slate-100 hover:border-white/16 hover:bg-slate-900/60'
                      }`}
                      onClick={() => setMinimalPropertiesVisible((current) => !current)}
                    >
                      {effectiveMinimalLayout.propertiesAutoCollapsed ? 'Info auto' : 'Info'}
                    </button>
                    <button
                      type="button"
                      data-testid="minimal-toggle-focus"
                      className={`rounded-full border px-3 py-1.5 text-xs font-medium transition ${
                        shellFocusMode
                          ? 'border-cyan-200/40 bg-cyan-300/14 text-cyan-50'
                          : 'border-white/10 bg-slate-950/52 text-slate-100 hover:border-white/16 hover:bg-slate-900/60'
                      }`}
                      onClick={() => setShellFocusMode(!shellFocusMode)}
                    >
                      {shellFocusMode ? 'Canvas' : 'Tela cheia'}
                    </button>
                  </div>
                </>
              ) : null}
              {showMinimalViewerHero ? (
                <div
                  className={`absolute left-1/2 top-1/2 z-20 w-[min(560px,calc(100%-2rem))] -translate-x-1/2 -translate-y-1/2 rounded-[32px] border border-white/80 bg-[linear-gradient(135deg,rgba(255,255,255,0.98)_0%,rgba(240,253,250,0.95)_100%)] p-6 shadow-[0_32px_80px_rgba(15,23,42,0.24)] backdrop-blur ${
                    publicDemoVestaHero ? 'pointer-events-none' : 'pointer-events-auto'
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div className="text-[10px] font-semibold uppercase tracking-[0.18em] text-emerald-700">
                      Comece aqui
                    </div>
                    <span className="rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-[11px] text-emerald-700">
                      {viewerHeroCard.outcome}
                    </span>
                  </div>
                  <h1 className="mt-3 text-4xl font-semibold leading-tight text-slate-950">{viewerHeroCard.title}</h1>
                  <div className="mt-3 text-base leading-7 text-slate-600">{viewerHeroCard.detail}</div>
                  {publicDemoVestaHero ? (
                    <div
                      data-testid="clarity-hero-action"
                      className="mt-5 inline-flex h-12 items-center rounded-xl border border-emerald-200 bg-white px-6 text-sm font-semibold text-emerald-800 shadow-sm"
                    >
                      {viewerHeroCard.label}
                    </div>
                  ) : (
                    <div className="mt-5">
                      <Button
                        type="button"
                        size="sm"
                        data-testid="clarity-hero-action"
                        className="h-12 rounded-xl px-6 text-sm"
                        onClick={handleClarityHeroAction}
                      >
                        {viewerHeroCard.label}
                      </Button>
                    </div>
                  )}
                </div>
              ) : null}
              {showPublicDemoCanvasGuide ? (
                <div
                  className="pointer-events-none absolute left-1/2 top-16 z-20 w-[min(520px,calc(100%-2rem))] -translate-x-1/2 rounded-2xl border border-cyan-100 bg-white/92 px-5 py-4 text-center shadow-[0_20px_48px_rgba(15,23,42,0.18)] backdrop-blur"
                  data-testid="public-demo-canvas-guide"
                >
                  <div className="text-[10px] font-semibold uppercase tracking-[0.18em] text-cyan-700">Proximo passo</div>
                  <h2 className="mt-1 text-xl font-semibold text-slate-950">{moduleHeroCopy.title}</h2>
                  <div className="mt-1 text-sm text-slate-600">
                    {selectedCatalogItem
                      ? 'Mova o cursor para ver o preview. Clique para inserir.'
                      : moduleHeroCopy.detail}
                  </div>
                </div>
              ) : null}
              {viewerCatalogDragPreview ? (
                <div
                  className="pointer-events-none absolute z-[21]"
                  style={{
                    left: `${viewerCatalogDragPreview.screenX}px`,
                    top: `${viewerCatalogDragPreview.screenY}px`,
                    transform: 'translate(18px, -18px)',
                  }}
                >
                  <div className="rounded-[24px] border border-emerald-200 bg-[linear-gradient(135deg,rgba(236,253,245,0.96)_0%,rgba(255,255,255,0.9)_100%)] px-4 py-4 shadow-[0_22px_48px_rgba(15,23,42,0.18)] backdrop-blur">
                    <div className="text-[10px] font-semibold uppercase tracking-[0.18em] text-emerald-700">
                      Solte para inserir
                    </div>
                    <div className="mt-1 text-sm font-semibold text-slate-900">
                      {viewerCatalogDragPreview.itemLabel}
                    </div>
                    <div className="mt-1 text-xs text-slate-600">
                      Preview de drop com {viewerCatalogDragPreview.snapLabel}.
                    </div>
                    <div className="mt-2 rounded-full border border-slate-200 bg-white px-2 py-1 text-[11px] text-slate-600">
                      [{viewerCatalogDragPreview.world[0].toFixed(1)}, {viewerCatalogDragPreview.world[1].toFixed(1)},{' '}
                      {viewerCatalogDragPreview.world[2].toFixed(1)}]
                    </div>
                  </div>
                </div>
              ) : null}
              {showCanvasWorkspaceState && visibleWorkspaceState && !hiddenTechnicalIssue ? (
                <div className="pointer-events-none absolute bottom-4 left-4 z-20 max-w-[320px]">
                  <div className="pointer-events-auto">
                    <WorkspaceStatePanel state={visibleWorkspaceState} surface="canvas" />
                  </div>
                </div>
              ) : null}
              {renderViewerOverlay ? (
                <div className="aurion-overlay-safe absolute inset-0 z-10">
                  {renderViewerOverlay({
                    itemsByResource,
                    summaryPayload,
                    sceneData,
                    loading,
                    activeResourceKey,
                    selectedViewerElement,
                    hoveredViewerElementId,
                    clarityLockInitial: clarityLockInitialState,
                    reloadWorkspace: loadWorkspace,
                    selectViewerElement: handleViewerSelect,
                  })}
                </div>
              ) : null}
            </div>

            {effectiveMinimalLayout.showProperties ? (
              <div className="flex h-full flex-col overflow-hidden bg-[#f8fafc]">
                <div className="border-b border-slate-200 bg-white px-4 py-4">
                  <div className="text-[11px] font-semibold uppercase tracking-[0.2em] text-slate-500">
                    Info
                  </div>
                  <div className="mt-1 text-lg font-semibold text-slate-900">
                    {selectedViewerElement?.id ? `Selecionado: ${String(selectedViewerElement.id)}` : 'Nada selecionado'}
                  </div>
                  <div className="mt-1 text-sm text-slate-500">
                    {selectedViewerElement?.id ? 'Edite ou revise o item ativo.' : 'Clique no canvas ou escolha no catalogo.'}
                  </div>
                  {showWorkflowWorkspaceState && visibleWorkspaceState ? (
                    <div className="mt-3">
                      <WorkspaceStatePanel state={visibleWorkspaceState} surface="workflow" />
                    </div>
                  ) : null}
                </div>

                <div className="border-b border-slate-200 bg-slate-50/70 p-4">
                  <div className="overflow-hidden rounded-[28px] border border-slate-200 bg-white shadow-sm">
                    {minimalSurfaceContext.previewSrc ? (
                      <img
                        src={minimalSurfaceContext.previewSrc}
                        alt={minimalSurfaceContext.title}
                        className="h-36 w-full object-cover"
                        onError={(event) => {
                          event.currentTarget.src = generateCatalogPlaceholderDataUri({ name: minimalSurfaceContext.title })
                        }}
                      />
                    ) : (
                      <div className="flex h-36 items-end bg-[radial-gradient(circle_at_top,rgba(37,99,235,0.12)_0%,rgba(15,23,42,0.02)_55%,rgba(15,23,42,0.10)_100%)] p-4">
                        <div>
                          <div className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-500">
                            {minimalSurfaceContext.eyebrow}
                          </div>
                          <div className="mt-2 text-xl font-semibold text-slate-900">{minimalSurfaceContext.title}</div>
                        </div>
                      </div>
                    )}
                    <div className="p-4">
                      {!minimalSurfaceContext.previewSrc ? null : (
                        <div className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-500">
                          {minimalSurfaceContext.eyebrow}
                        </div>
                      )}
                      {minimalSurfaceContext.previewSrc ? (
                        <div className="mt-2 text-xl font-semibold text-slate-900">{minimalSurfaceContext.title}</div>
                      ) : null}
                      <div className="mt-1 text-sm font-medium text-slate-700">{minimalSurfaceContext.detail}</div>
                      <div className="mt-2 text-sm text-slate-500">{minimalSurfaceContext.helper}</div>
                      {hiddenTechnicalIssue ? (
                        <div className="mt-3 rounded-2xl border border-slate-200 bg-slate-50 px-3 py-3 text-xs text-slate-600">
                          Nenhum item real sincronizado ainda. A demonstracao continua com catalogo, viewer e CTA de produto.
                        </div>
                      ) : null}
                      <div className="mt-4 flex flex-wrap gap-2">
                        <Button
                          type="button"
                          size="sm"
                          onClick={viewerHeroCard.onClick}
                          disabled={viewerHeroCard.disabled}
                        >
                          {viewerHeroCard.label}
                        </Button>
                        <Button
                          type="button"
                          size="sm"
                          variant="outline"
                          onClick={() => {
                            void loadWorkspace()
                          }}
                          disabled={loading}
                        >
                          Atualizar
                        </Button>
                      </div>
                    </div>
                  </div>
                </div>

                <div className="border-b border-slate-200 bg-slate-50/70 p-4">
                  {selectedViewerElement ? (
                    <div className="space-y-3">
                      <ElementInspectorPanel
                        element={selectedViewerElement}
                        analysisHighlight={selectedAnalysisHighlight}
                        saving={updatingElement}
                        onSave={handleUpdateElement}
                      />
                      {selectedDeleteTarget && selectedDeleteTarget.resource.allowDelete !== false ? (
                        <div className="rounded-2xl border border-rose-200 bg-rose-50 p-3">
                          <div className="text-xs text-rose-800">
                            Delete ou o botao abaixo removem {selectedDeleteTarget.label} com confirmacao visual no viewer.
                          </div>
                          <div className="mt-2">
                            <Button
                              type="button"
                              size="sm"
                              variant="outline"
                              data-testid="delete-button"
                              onClick={() => void handleDeleteSelection()}
                              disabled={Boolean(deletingElementId)}
                            >
                              {deletingElementId === selectedDeleteTarget.elementId ? 'Removendo...' : 'Remover'}
                            </Button>
                          </div>
                        </div>
                      ) : null}
                    </div>
                  ) : (
                    <div className="rounded-2xl border border-slate-200 bg-white p-4">
                      <div className="text-sm font-semibold text-slate-900">Nada selecionado</div>
                      <div className="mt-1 text-sm text-slate-500">Clique no canvas ou escolha no catalogo.</div>
                    </div>
                  )}
                </div>

                {(selectedViewerElement || selectedCatalogItem) ? (
                <div className="border-b border-slate-200 bg-slate-50/70 p-4">
                  <div className="rounded-2xl border border-slate-200 bg-white p-4">
                    <div className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-500">
                      Vista e escala
                    </div>
                    <div className="mt-1 text-sm font-semibold text-slate-900">
                      Vista ativa: {MINIMAL_VIEW_CHOICES.find((item) => item.kind === activeWorkspaceViewKind)?.label || activeWorkspaceViewKind}
                    </div>
                    <div className="mt-1 text-xs text-slate-500">
                      Escala atual {activeScaleLabel}. O rail mostra apenas o necessario para manter o fluxo claro.
                    </div>

                    <div className="mt-3 flex flex-wrap gap-2">
                      {MINIMAL_VIEW_CHOICES.map((choice) => (
                        <Button
                          key={choice.kind}
                          type="button"
                          size="sm"
                          variant={activeWorkspaceViewKind === choice.kind ? 'default' : 'outline'}
                          data-testid={`inspector-view-${choice.kind}`}
                          onClick={() => {
                            setActiveWorkspaceViewKind(choice.kind)
                            setViewportViewType(choice.kind === '3d' ? '3d' : 'plan')
                            if (choice.kind === '3d' && !viewportHasCameraTransform) {
                              const isoCamera = buildIsoCameraForElements(sceneElements)
                              setViewportCamera(isoCamera)
                              setCamera({ position: isoCamera.position, target: isoCamera.target, zoom: 1 })
                            }
                          }}
                        >
                          {choice.label}
                        </Button>
                      ))}
                    </div>

                    <div className="mt-3 flex flex-wrap gap-2">
                      {MINIMAL_SCALE_PRESETS.map((presetScale) => (
                        <Button
                          key={presetScale.label}
                          type="button"
                          size="sm"
                          variant={activeScaleLabel === presetScale.label ? 'default' : 'outline'}
                          data-testid={`inspector-scale-${presetScale.label.replace(':', '_')}`}
                          onClick={() => setWorkspaceScale(presetScale.label, presetScale.ratio)}
                        >
                          {presetScale.label}
                        </Button>
                      ))}
                    </div>
                  </div>
                </div>
                ) : null}

                <div className="border-b border-slate-200 bg-slate-50/70 p-4 lg:hidden">
                  <div className="rounded-2xl border border-slate-200 bg-white p-4">
                    <div className="flex items-center justify-between gap-3">
                      <div>
                        <div className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-500">
                          Catalogo rapido
                        </div>
                        <div className="mt-1 text-sm font-semibold text-slate-900">
                          Arraste ou selecione o primeiro item visivel
                        </div>
                      </div>
                      <span className="rounded-full border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] text-slate-600">
                        {minimalCatalogRailItems.length}
                      </span>
                    </div>
                    <div className="mt-3 flex flex-wrap gap-2">
                      <Button type="button" size="sm" variant="outline" onClick={() => handleCatalogBackLevel()}>
                        Voltar nivel
                      </Button>
                      <Button
                        type="button"
                        size="sm"
                        variant="outline"
                        onClick={() => {
                          dispatchCatalogState({ type: 'clearSelection' })
                          handleClearCatalogSelection()
                        }}
                      >
                        Limpar
                      </Button>
                    </div>
                    <div className="mt-3 flex flex-wrap gap-2">
                      <button
                        type="button"
                        className={`rounded-full border px-3 py-1.5 text-xs ${
                          !catalogState.category
                            ? 'border-slate-900 bg-slate-900 text-white'
                            : 'border-slate-200 bg-slate-50 text-slate-700'
                        }`}
                        onClick={() => handleSelectCatalogCategory(null)}
                      >
                        Todas
                      </button>
                      {catalogDerived.categories.slice(0, 4).map((category) => (
                        <button
                          key={`mobile-category-${category.key}`}
                          type="button"
                          className={`rounded-full border px-3 py-1.5 text-xs ${
                            catalogState.category === category.key
                              ? 'border-slate-900 bg-slate-900 text-white'
                              : 'border-slate-200 bg-slate-50 text-slate-700'
                          }`}
                          onClick={() => handleSelectCatalogCategory(category.key)}
                        >
                          {category.label}
                        </button>
                      ))}
                    </div>
                    {catalogDerived.breadcrumb.length ? (
                      <div className="mt-3 flex flex-wrap gap-2">
                        {catalogDerived.breadcrumb.map((item) => (
                          <span
                            key={`mobile-breadcrumb-${item.level}-${item.key}`}
                            className="rounded-full border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] text-slate-600"
                          >
                            {item.label}
                          </span>
                        ))}
                      </div>
                    ) : null}
                    <div className="mt-3 space-y-2">
                      {minimalCatalogRailItems.slice(0, 4).map((item) => (
                        <button
                          key={`mobile-${item.id}`}
                          type="button"
                          className={`block w-full rounded-xl border px-3 py-3 text-left transition ${
                            selectedCatalogItemId === item.id
                              ? 'border-slate-900 bg-slate-900 text-white'
                              : 'border-slate-200 bg-slate-50 text-slate-700'
                          }`}
                          onClick={() => handleSelectCatalogItem(item)}
                        >
                          <div className="text-sm font-semibold">{String(item.name || item.id)}</div>
                          <div className={selectedCatalogItemId === item.id ? 'mt-1 text-xs text-slate-300' : 'mt-1 text-xs text-slate-500'}>
                            {String(item.family_id || item.category || 'familia')} | {String(item.family_type || 'tipo')}
                          </div>
                        </button>
                      ))}
                    </div>
                  </div>
                </div>

                {shouldShowSharedMinervaPanel ? (
                  <div className="border-b border-slate-200 bg-slate-50/70 p-4">
                    <AiUserAssistPanel
                      eyebrow="Minerva inline"
                      title={`Assistente contextual | ${title}`}
                      message={sharedMinervaMessage}
                      contextItems={sharedMinervaContextItems}
                      findings={sharedMinervaFindings}
                      suggestions={sharedMinervaSuggestions}
                      actions={[
                        {
                          label: 'Atualizar contexto',
                          onClick: () => {
                            void loadWorkspace()
                          },
                          disabled: loading,
                          variant: 'outline' as const,
                        },
                        ...(workflowCommands[0]
                          ? [
                              {
                                label: workflowCommands[0].label,
                                onClick: () => {
                                  handleSelectCatalogItem(workflowCommands[0].item, { silent: true })
                                  void handleInsertCatalogItem(workflowCommands[0].item)
                                },
                                disabled: loading,
                                variant: 'default' as const,
                              },
                            ]
                          : []),
                      ].slice(0, 2)}
                      statusLabel={
                        selectedAnalysisHighlight
                          ? 'issue ativa'
                          : selectedViewerElement?.id
                            ? 'elemento em foco'
                            : 'contexto pronto'
                      }
                    />
                  </div>
                ) : null}

                <div className="flex-1 overflow-auto p-4">
                  {auxPanel ? (
                    auxPanel
                  ) : (
                    <div className="rounded-2xl border border-slate-200 bg-white p-4 text-sm text-slate-600">
                      Selecione um elemento no viewer ou arme um item do catalogo para continuar a edicao.
                    </div>
                  )}
                </div>
              </div>
            ) : null}
          </>
        ) : (
        <div className="flex h-full flex-col overflow-hidden bg-white">
          <div className="border-b border-slate-200 px-4 py-3">
            <div className="flex flex-wrap gap-2">
              {resources.map((resource) => (
                <Button
                  key={resource.key}
                  variant={resource.key === activeResourceKey ? 'default' : 'outline'}
                  size="sm"
                  onClick={() => setActiveResourceKey(resource.key)}
                  type="button"
                >
                  {resource.label}
                </Button>
              ))}
            </div>
            <p className="mt-3 text-sm text-slate-600">{activeResource?.description}</p>
            {collaborationProjectId ? (
              <p className="mt-2 text-xs text-slate-500">
                Projeto: {collaborationProjectId} | usuario: {collaborationIdentity.userName}
              </p>
            ) : (
              <p className="mt-2 text-xs text-slate-500">
                Colaboracao ativa quando houver `project_id` no contexto.
              </p>
            )}
            {collaborationSummary?.last_editor ? (
              <p className="mt-2 text-xs text-slate-500">
                Ultimo editor: {collaborationSummary.last_editor.user_name || collaborationSummary.last_editor.user_id} em{' '}
                {collaborationSummary.last_editor.active_module} ({collaborationSummary.last_editor.edited_at})
              </p>
            ) : null}
            <WorkspaceNoticeStrip items={workspaceNoticeItems} className="mt-3" />
            {showWorkflowWorkspaceState && effectiveWorkspaceState ? (
              <div className="mt-3">
                <WorkspaceStatePanel state={effectiveWorkspaceState} surface="workflow" />
              </div>
            ) : null}
            <div className="mt-3 flex flex-wrap gap-2 text-xs">
              <span className="rounded-full border border-slate-200 bg-slate-50 px-2 py-1 text-slate-600">
                Selecao: {selectedViewerElement?.id ? String(selectedViewerElement.id) : 'nenhuma'}
              </span>
              <span className="rounded-full border border-slate-200 bg-slate-50 px-2 py-1 text-slate-600">
                Hover: {hoveredViewerElementId || 'livre'}
              </span>
              <span className="rounded-full border border-sky-200 bg-sky-50 px-2 py-1 text-sky-700">
                Snap: grade 0.5 m + alinhamento contextual
              </span>
              <span className="rounded-full border border-violet-200 bg-violet-50 px-2 py-1 text-violet-700">
                Recurso ativo: {activeResource?.label || title}
              </span>
              <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2 py-1 text-emerald-700">
                Edicao: {editingElementId || 'insercao direta'}
              </span>
            </div>
          </div>

          <div className="border-b border-slate-200 bg-slate-50/60 p-4">
            {showBrowserWorkspaceState && effectiveWorkspaceState ? (
              <div className="mb-3">
                <WorkspaceStatePanel state={effectiveWorkspaceState} surface="browser" />
              </div>
            ) : null}
            <DisciplineBrowserPanel
              sections={browserSections}
              selectedItemId={selectedBrowserItemId}
              onSelectItem={handleBrowserItemSelect}
            />
          </div>

          <div className="border-b border-slate-200 bg-slate-50/60 p-4">
            {showPaletteWorkspaceState && effectiveWorkspaceState ? (
              <div className="mb-3">
                <WorkspaceStatePanel state={effectiveWorkspaceState} surface="palette" />
              </div>
            ) : null}
            <div className="space-y-3">
              <ElementInspectorPanel
                element={selectedViewerElement}
                analysisHighlight={selectedAnalysisHighlight}
                saving={updatingElement}
                onSave={handleUpdateElement}
              />
              {selectedDeleteTarget && selectedDeleteTarget.resource.allowDelete !== false ? (
                <div className="rounded-xl border border-rose-200 bg-rose-50 p-3">
                  <div className="text-xs text-rose-800">
                    Delete remove o elemento em foco sem precisar voltar para a lista.
                  </div>
                  <div className="mt-2">
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      data-testid="delete-button"
                      onClick={() => void handleDeleteSelection()}
                      disabled={Boolean(deletingElementId)}
                    >
                      {deletingElementId === selectedDeleteTarget.elementId ? 'Removendo...' : 'Remover'}
                    </Button>
                  </div>
                </div>
              ) : null}
            </div>
          </div>

          <div className="grid flex-1 gap-0 overflow-hidden lg:grid-cols-[1fr_1fr]">
            <div className="overflow-auto border-r border-slate-200 p-4">
              <form className="space-y-3" onSubmit={handleCreate}>
                {activeResource?.fields.map((field) => (
                  <label key={field.name} className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">
                      {field.label}
                    </span>
                    <Input
                      type={field.type ?? 'text'}
                      value={formValues[field.name] ?? ''}
                      placeholder={field.placeholder}
                      step={field.step}
                      onChange={(event) => handleFieldChange(field.name, event.target.value)}
                    />
                  </label>
                ))}

                <div className="flex gap-2 pt-2">
                  <Button type="submit" disabled={loading}>
                    Inserir
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => activeResource && setFormValues(buildInitialValues(activeResource))}
                  >
                    Limpar
                  </Button>
                </div>
              </form>

              <div className="mt-6 rounded-xl border border-slate-200 bg-slate-50 p-4">
                <CatalogPanel
                  items={visibleCatalogItems}
                  loading={catalogLoading}
                  selectedItemId={selectedCatalogItemId}
                  query={catalogQuery}
                  defaultDiscipline={catalogDiscipline}
                  priorityItemIds={catalogContextSummary.priorityItemIds}
                  favoriteItemIds={favoriteCatalogItemIds}
                  recentItemIds={recentCatalogItemIds}
                  contextSummary={catalogContextSummary}
                  onQueryChange={setCatalogQuery}
                  onSelectItem={handleSelectCatalogItem}
                  onInsertItem={(item) => {
                    void handleInsertCatalogItem(item)
                  }}
                  onToggleFavorite={handleToggleCatalogFavorite}
                  onClearSelection={handleClearCatalogSelection}
                />
              </div>
            </div>

            <div className="overflow-auto p-4">
              {loading ? (
                <p className="text-sm text-slate-500">Carregando...</p>
              ) : activeItems.length === 0 ? (
                <p className="text-sm text-slate-500">Nenhum item cadastrado ainda.</p>
              ) : (
                <div className="space-y-3">
                  {activeItems.map((item) => (
                    <div
                      key={item.id}
                      className="rounded-lg border border-slate-200 p-3"
                      onClick={() => {
                        const matched = sceneElements.find((element) => String(element?.id || '') === String(item.id))
                        if (matched) {
                          handleViewerSelect(matched)
                        }
                      }}
                    >
                      <div className="flex items-start justify-between gap-3">
                        <div>
                          <div className="font-mono text-sm text-slate-900">{item.id}</div>
                          <div className="mt-1 text-sm text-slate-600">{activeResource?.itemSummary(item)}</div>
                          {(() => {
                            const itemId = String(item.id)
                            const lock = locksByElementId.get(itemId)
                            if (!collaborationProjectId) {
                              return null
                            }
                            if (!lock) {
                              return (
                                <div className="mt-2 text-xs text-slate-500">
                                  Sem lock ativo.
                                </div>
                              )
                            }
                            if (lock.user_id === collaborationIdentity.userId) {
                              return (
                                <div className="mt-2 text-xs text-emerald-700">
                                  Lock ativo por voce.
                                </div>
                              )
                            }
                            return (
                              <div className="mt-2 text-xs text-rose-700">
                                Bloqueado por {lockOwnerName(lock)}.
                              </div>
                            )
                          })()}
                        </div>
                        <div className="flex gap-2">
                          {collaborationProjectId ? (
                            <Button
                              type="button"
                              size="sm"
                              variant="outline"
                              onClick={() => void handleToggleLock(String(item.id))}
                            >
                              {locksByElementId.get(String(item.id))?.user_id === collaborationIdentity.userId
                                ? 'Unlock'
                                : 'Lock'}
                            </Button>
                          ) : null}
                          {activeResource?.buildFormValues ? (
                            <Button
                              type="button"
                              size="sm"
                              variant="outline"
                              onClick={() => void handleEdit(item)}
                              disabled={locksByElementId.get(String(item.id))?.user_id
                                ? locksByElementId.get(String(item.id))?.user_id !== collaborationIdentity.userId
                                : false}
                            >
                              Editar
                            </Button>
                          ) : null}
                          {activeResource?.allowDelete === false ? null : (
                            <Button
                              type="button"
                              size="sm"
                              variant="outline"
                              data-testid="delete-button"
                              onClick={() => handleDelete(String(item.id))}
                              disabled={locksByElementId.get(String(item.id))?.user_id
                                ? locksByElementId.get(String(item.id))?.user_id !== collaborationIdentity.userId
                                : false}
                            >
                              Remover
                            </Button>
                          )}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          <div className="border-t border-slate-200 bg-slate-50/70">
            <div className="border-b border-slate-200 px-4 py-3">
              <div className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
                <div>
                  <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-700">Analysis</h3>
                  <p className="text-sm text-slate-600">
                    Leitura leve das engines com warnings visuais, highlights seguros e valor visivel no viewer.
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  {Object.entries(analysisPayload?.metrics ?? {}).slice(0, 4).map(([key, value]) => (
                    <div key={key} className="rounded-lg border border-slate-200 bg-white px-3 py-2">
                      <div className="text-[11px] uppercase tracking-wide text-slate-500">{key}</div>
                      <div className="text-sm font-semibold text-slate-900">{String(value)}</div>
                    </div>
                  ))}
                  {analysisPayload ? (
                    <>
                      <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2">
                        <div className="text-[11px] uppercase tracking-wide text-rose-500">High</div>
                        <div className="text-sm font-semibold text-rose-700">
                          {Number(analysisPayload.severity_counts?.high ?? 0)}
                        </div>
                      </div>
                      <div className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2">
                        <div className="text-[11px] uppercase tracking-wide text-amber-500">Medium</div>
                        <div className="text-sm font-semibold text-amber-700">
                          {Number(analysisPayload.severity_counts?.medium ?? 0)}
                        </div>
                      </div>
                      <div className="rounded-lg border border-sky-200 bg-sky-50 px-3 py-2">
                        <div className="text-[11px] uppercase tracking-wide text-sky-500">Low</div>
                        <div className="text-sm font-semibold text-sky-700">
                          {Number(analysisPayload.severity_counts?.low ?? 0)}
                        </div>
                      </div>
                      <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
                        <div className="text-[11px] uppercase tracking-wide text-slate-500">Info</div>
                        <div className="text-sm font-semibold text-slate-700">
                          {
                            (analysisPayload.issue_groups ?? []).filter(
                              (group) => String(group.status || '').toLowerCase() === 'info'
                            ).length
                          }
                        </div>
                      </div>
                    </>
                  ) : null}
                </div>
              </div>
            </div>

            <div className="grid gap-0 border-b border-slate-200 lg:grid-cols-[1fr_1.2fr]">
              <div className="border-r border-slate-200 p-4">
                {!analysisPayload ? (
                  <p className="text-sm text-slate-500">
                    Analise visivel disponivel para eletrica, hidraulica e estrutural quando houver revisao ativa.
                  </p>
                ) : (
                  <div className="space-y-4">
                    {!analysisPayload.issue_groups?.length ? (
                      <p className="text-sm text-emerald-700">
                        Nenhum issue agrupado ativo no envelope SAFE MODE desta disciplina.
                      </p>
                    ) : (
                      <div className="space-y-2">
                        {analysisPayload.issue_groups.map((group) => (
                          <div key={group.group} className="rounded-xl border border-slate-200 bg-white p-3">
                            <div className="flex items-start justify-between gap-3">
                              <div>
                                <div className="text-sm font-semibold text-slate-900">{group.label}</div>
                                <div className="mt-1 text-xs text-slate-500">
                                  {group.count} issue(s) | {group.element_ids.length} elemento(s)
                                </div>
                              </div>
                              <span
                                className={`rounded-full border px-2 py-1 text-xs font-medium ${analysisSeverityClasses(group.severity)}`}
                              >
                                {group.severity}
                              </span>
                            </div>
                            {group.messages?.[0] ? (
                              <div className="mt-2 text-sm text-slate-600">{group.messages[0]}</div>
                            ) : null}
                            {group.next_actions?.length ? (
                              <div className="mt-3 flex flex-wrap gap-2">
                                {group.next_actions.slice(0, 3).map((action) => (
                                  <span
                                    key={`${group.group}-${action}`}
                                    className="rounded-full border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] text-slate-600"
                                  >
                                    {action}
                                  </span>
                                ))}
                              </div>
                            ) : null}
                            {group.knowledge_refs?.length ? (
                              <div className="mt-2 text-[11px] text-slate-500">
                                Base: {group.knowledge_refs.join(', ')}
                              </div>
                            ) : null}
                          </div>
                        ))}
                      </div>
                    )}

                    {!analysisPayload.warnings.length ? null : (
                      <div className="space-y-2">
                        {analysisPayload.warnings.map((warning, index) => (
                          <div key={`${warning}-${index}`} className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900">
                            {warning}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>

              <div className="overflow-auto p-4">
                {!analysisPayload?.highlighted_elements?.length ? (
                  <p className="text-sm text-slate-500">Nenhum highlight de analise ativo no momento.</p>
                ) : (
                  <div className="space-y-3">
                    {analysisPayload.highlighted_elements.map((highlight) => (
                      <div
                        key={`${highlight.element_id}-${highlight.badge}`}
                        className={`rounded-xl border p-3 ${
                          selectedViewerElement?.id === highlight.element_id
                            ? 'border-slate-400 bg-white shadow-sm'
                            : 'border-slate-200 bg-white'
                        }`}
                        onClick={() => {
                          const matched = sceneElements.find(
                            (element) => String(element?.id || '') === String(highlight.element_id)
                          )
                          if (matched) {
                            handleViewerSelect(matched)
                          }
                        }}
                      >
                        <div className="flex flex-wrap items-start justify-between gap-3">
                          <div>
                            <div className="font-mono text-sm text-slate-900">{highlight.element_id}</div>
                            <div className="mt-1 text-sm text-slate-600">{highlight.message}</div>
                          </div>
                          <span
                            className={`rounded-full border px-2 py-1 text-xs font-medium ${
                              analysisSeverityClasses(highlight.severity || (highlight.status === 'error' ? 'high' : 'medium'))
                            }`}
                          >
                            {highlight.badge} {highlight.severity ? `| ${highlight.severity}` : ''}
                          </span>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>

          <div className="border-t border-slate-200 bg-slate-50/70">
            <div className="border-b border-slate-200 px-4 py-3">
              <div className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
                <div>
                  <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-700">
                    Coordination / Clashes
                  </h3>
                  <p className="text-sm text-slate-600">
                    Deteccao SAFE MODE por envelopes revision-aware, com severidade, foco no viewer e ponte para review.
                  </p>
                  <p className="mt-1 text-xs text-slate-500">
                    Revisao ativa: {coordinationRevisionId || 'defina project_id + revision_id para coordenar'}
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <div className="rounded-lg border border-slate-200 bg-white px-3 py-2">
                    <div className="text-[11px] uppercase tracking-wide text-slate-500">Clashes</div>
                    <div className="text-sm font-semibold text-slate-900">{coordinationSummary?.clash_count ?? 0}</div>
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-white px-3 py-2">
                    <div className="text-[11px] uppercase tracking-wide text-slate-500">Abertos</div>
                    <div className="text-sm font-semibold text-slate-900">
                      {coordinationSummary?.status_counts?.open ?? 0}
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-white px-3 py-2">
                    <div className="text-[11px] uppercase tracking-wide text-slate-500">Alta</div>
                    <div className="text-sm font-semibold text-slate-900">
                      {coordinationSummary?.severity_counts?.high ?? 0}
                    </div>
                  </div>
                  <Button
                    type="button"
                    size="sm"
                    onClick={() => void handleRunCoordination()}
                    disabled={!collaborationProjectId || !coordinationRevisionId}
                  >
                    Run Coordination
                  </Button>
                </div>
              </div>
            </div>

            <div className="grid gap-0 border-b border-slate-200 lg:grid-cols-[1fr_1.2fr]">
              <div className="border-r border-slate-200 p-4">
                <div className="grid gap-3 sm:grid-cols-3">
                  <label className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">Disciplina</span>
                    <select
                      value={coordinationFilterDiscipline}
                      onChange={(event) => setCoordinationFilterDiscipline(event.target.value)}
                      className="w-full rounded-md border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 shadow-sm outline-none transition focus:border-slate-400"
                    >
                      {coordinationDisciplines.map((discipline) => (
                        <option key={discipline} value={discipline}>
                          {discipline}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">Severidade</span>
                    <select
                      value={coordinationFilterSeverity}
                      onChange={(event) => setCoordinationFilterSeverity(event.target.value)}
                      className="w-full rounded-md border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 shadow-sm outline-none transition focus:border-slate-400"
                    >
                      {['all', 'high', 'medium', 'low'].map((severity) => (
                        <option key={severity} value={severity}>
                          {severity}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">Status</span>
                    <select
                      value={coordinationFilterStatus}
                      onChange={(event) => setCoordinationFilterStatus(event.target.value)}
                      className="w-full rounded-md border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 shadow-sm outline-none transition focus:border-slate-400"
                    >
                      {['all', 'open', 'reviewed', 'resolved', 'ignored'].map((status) => (
                        <option key={status} value={status}>
                          {status}
                        </option>
                      ))}
                    </select>
                  </label>
                </div>

                <div className="mt-4 rounded-xl border border-slate-200 bg-white p-4">
                  {selectedClash ? (
                    <div className="space-y-3">
                      <div className="flex flex-wrap items-start justify-between gap-3">
                        <div>
                          <div className="font-mono text-sm text-slate-900">{selectedClash.clash_id}</div>
                          <div className="mt-1 text-sm text-slate-600">{selectedClash.message}</div>
                        </div>
                        <div className="flex flex-wrap gap-2">
                          <span className={`rounded-full border px-2 py-1 text-xs font-medium ${coordinationSeverityClasses(selectedClash.severity)}`}>
                            {selectedClash.severity}
                          </span>
                          <span className={`rounded-full border px-2 py-1 text-xs font-medium ${coordinationStatusClasses(selectedClash.status)}`}>
                            {coordinationStatusLabel(selectedClash.status)}
                          </span>
                        </div>
                      </div>

                      <div className="text-sm text-slate-600">
                        <div>
                          Source: {selectedClash.source_discipline} / {selectedClash.source_element_id}
                        </div>
                        <div>
                          Target: {selectedClash.target_discipline} / {selectedClash.target_element_id}
                        </div>
                        <div>
                          Overlap: {selectedClash.overlap_volume.toFixed(3)} m3 | ratio {selectedClash.overlap_ratio.toFixed(3)}
                        </div>
                      </div>

                      <div className="flex flex-wrap gap-2">
                        <Button type="button" size="sm" onClick={() => void handleOpenClashInReview(selectedClash)}>
                          Open in Review
                        </Button>
                        <Button type="button" size="sm" variant="outline" onClick={() => void handleResolveClash(selectedClash)}>
                          Resolve
                        </Button>
                        <Button type="button" size="sm" variant="outline" onClick={() => void handleIgnoreClash(selectedClash)}>
                          Ignore
                        </Button>
                      </div>
                    </div>
                  ) : !coordinationRevisionId ? (
                    <p className="text-sm text-slate-500">
                      A coordenacao fica ativa quando houver `project_id` e `revision_id` validos.
                    </p>
                  ) : (
                    <p className="text-sm text-slate-500">
                      Nenhum clash filtrado. Execute `Run Coordination` ou ajuste os filtros.
                    </p>
                  )}
                </div>

                {coordinationSummary?.warnings?.length ? (
                  <div className="mt-3 rounded-xl border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900">
                    {coordinationSummary.warnings.join(' | ')}
                  </div>
                ) : null}
              </div>

              <div className="overflow-auto p-4">
                {!visibleClashes.length ? (
                  <p className="text-sm text-slate-500">Nenhum clash encontrado para os filtros atuais.</p>
                ) : (
                  <div className="space-y-3">
                    {visibleClashes.map((clash) => (
                      <div
                        key={clash.clash_id}
                        className={`rounded-xl border p-3 transition ${
                          selectedClash?.clash_id === clash.clash_id
                            ? 'border-slate-400 bg-white shadow-sm'
                            : 'border-slate-200 bg-white'
                        }`}
                        onClick={() => {
                          setSelectedClashId(clash.clash_id)
                          setReviewFormValues((current) => ({
                            ...current,
                            revisionId: clash.revision_id,
                            discipline: 'coordination',
                            elementId: clash.source_element_id,
                          }))
                        }}
                      >
                        <div className="flex flex-wrap items-start justify-between gap-3">
                          <div>
                            <div className="font-mono text-sm text-slate-900">{clash.clash_id}</div>
                            <div className="mt-1 text-sm text-slate-600">{clash.message}</div>
                            <div className="mt-2 flex flex-wrap gap-2 text-xs text-slate-500">
                              <span>{clash.source_discipline} {'->'} {clash.target_discipline}</span>
                              <span>{clash.source_element_id} x {clash.target_element_id}</span>
                            </div>
                          </div>
                          <div className="flex flex-wrap gap-2">
                            <span className={`rounded-full border px-2 py-1 text-xs font-medium ${coordinationSeverityClasses(clash.severity)}`}>
                              {clash.severity}
                            </span>
                            <span className={`rounded-full border px-2 py-1 text-xs font-medium ${coordinationStatusClasses(clash.status)}`}>
                              {coordinationStatusLabel(clash.status)}
                            </span>
                          </div>
                        </div>

                        <div className="mt-3 flex flex-wrap gap-2">
                          <Button
                            type="button"
                            size="sm"
                            variant="outline"
                            onClick={(event) => {
                              event.stopPropagation()
                              void handleOpenClashInReview(clash)
                            }}
                          >
                            Open in Review
                          </Button>
                          <Button
                            type="button"
                            size="sm"
                            variant="outline"
                            onClick={(event) => {
                              event.stopPropagation()
                              void handleResolveClash(clash)
                            }}
                          >
                            Resolve
                          </Button>
                          <Button
                            type="button"
                            size="sm"
                            variant="outline"
                            onClick={(event) => {
                              event.stopPropagation()
                              void handleIgnoreClash(clash)
                            }}
                          >
                            Ignore
                          </Button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

            <div className="border-b border-slate-200 px-4 py-3">
              <div className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
                <div>
                  <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-700">
                    Collaborative Review
                  </h3>
                  <p className="text-sm text-slate-600">
                    Comentarios, aprovacoes e atribuicoes ligados a revisoes reais do projeto.
                  </p>
                  <p className="mt-1 text-xs text-slate-500">
                    Revisao ativa: {reviewSummary?.latest_revision_id || 'publique uma revisao para iniciar'}
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <div className="rounded-lg border border-slate-200 bg-white px-3 py-2">
                    <div className="text-[11px] uppercase tracking-wide text-slate-500">Reviews</div>
                    <div className="text-sm font-semibold text-slate-900">{reviewSummary?.review_count ?? 0}</div>
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-white px-3 py-2">
                    <div className="text-[11px] uppercase tracking-wide text-slate-500">Comentarios</div>
                    <div className="text-sm font-semibold text-slate-900">{reviewSummary?.comment_count ?? 0}</div>
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-white px-3 py-2">
                    <div className="text-[11px] uppercase tracking-wide text-slate-500">Pendentes</div>
                    <div className="text-sm font-semibold text-slate-900">{reviewSummary?.open_comment_count ?? 0}</div>
                  </div>
                </div>
              </div>
            </div>

            <div className="grid gap-0 lg:grid-cols-[1fr_1.2fr]">
              <div className="border-r border-slate-200 p-4">
                <div className="grid gap-3 sm:grid-cols-2">
                  <label className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">Revision ID</span>
                    <Input
                      value={reviewFormValues.revisionId}
                      placeholder={reviewSummary?.latest_revision_id || 'r0001'}
                      onChange={(event) => handleReviewFieldChange('revisionId', event.target.value)}
                    />
                  </label>
                  <label className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">Disciplina</span>
                    <Input
                      value={reviewFormValues.discipline}
                      placeholder={activeModule}
                      onChange={(event) => handleReviewFieldChange('discipline', event.target.value)}
                    />
                  </label>
                  <label className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">Elemento</span>
                    <Input
                      value={reviewFormValues.elementId}
                      placeholder={editingElementId || 'W_001'}
                      onChange={(event) => handleReviewFieldChange('elementId', event.target.value)}
                    />
                  </label>
                  <label className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">Reviewer</span>
                    <Input
                      value={reviewFormValues.reviewer}
                      placeholder={collaborationIdentity.userId}
                      onChange={(event) => handleReviewFieldChange('reviewer', event.target.value)}
                    />
                  </label>
                  <label className="block space-y-1 sm:col-span-2">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">Assigned To</span>
                    <Input
                      value={reviewFormValues.assignedTo}
                      placeholder="usuario_responsavel"
                      onChange={(event) => handleReviewFieldChange('assignedTo', event.target.value)}
                    />
                  </label>
                  <label className="block space-y-1 sm:col-span-2">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">Mensagem</span>
                    <textarea
                      value={reviewFormValues.message}
                      placeholder="Descreva a issue, feedback ou decisao da revisao."
                      onChange={(event) => handleReviewFieldChange('message', event.target.value)}
                      className="min-h-[96px] w-full rounded-md border border-slate-200 px-3 py-2 text-sm text-slate-900 shadow-sm outline-none transition focus:border-slate-400"
                    />
                  </label>
                </div>

                <div className="mt-4 flex flex-wrap gap-2">
                  <Button type="button" onClick={() => void handleCreateReviewComment()}>
                    Comentar
                  </Button>
                  <Button type="button" variant="outline" onClick={() => void handleAssignReview()}>
                    Atribuir
                  </Button>
                  <Button type="button" variant="outline" onClick={() => void handleApproveReview()}>
                    Aprovar
                  </Button>
                  <Button type="button" variant="outline" onClick={() => void handleRequestChanges()}>
                    Pedir mudancas
                  </Button>
                </div>

                {!collaborationProjectId ? (
                  <p className="mt-3 text-sm text-slate-500">
                    A revisao colaborativa fica ativa quando houver `project_id` no contexto.
                  </p>
                ) : !reviewSummary?.latest_revision_id ? (
                  <p className="mt-3 text-sm text-slate-500">
                    Ainda nao existe revisao publicada para este projeto. Crie ou publique uma revisao antes de aprovar.
                  </p>
                ) : null}
              </div>

              <div className="overflow-auto p-4">
                <div className="mb-3 flex flex-wrap gap-2">
                  {reviewDisciplines.map((discipline) => (
                    <Button
                      key={discipline}
                      type="button"
                      size="sm"
                      variant={reviewFilterDiscipline === discipline ? 'default' : 'outline'}
                      onClick={() => setReviewFilterDiscipline(discipline)}
                    >
                      {discipline}
                    </Button>
                  ))}
                </div>

                {!visibleReviews.length ? (
                  <p className="text-sm text-slate-500">Nenhuma revisao comentada ainda.</p>
                ) : (
                  <div className="space-y-3">
                    {visibleReviews.map((review) => (
                      <div
                        key={review.review_id}
                        className={`rounded-xl border p-3 transition ${
                          selectedReview?.review_id === review.review_id
                            ? 'border-slate-400 bg-white shadow-sm'
                            : 'border-slate-200 bg-white'
                        }`}
                        onClick={() => {
                          setSelectedReviewId(review.review_id)
                          setSelectedCommentId(review.comments[0]?.comment_id ?? null)
                          setReviewFormValues((current) => ({
                            ...current,
                            revisionId: review.revision_id,
                            discipline: review.discipline,
                            assignedTo: review.assigned_to || current.assignedTo,
                            reviewer: review.reviewer || current.reviewer,
                            elementId: review.comments[0]?.element_id || current.elementId,
                          }))
                        }}
                      >
                        <div className="flex flex-wrap items-start justify-between gap-3">
                          <div>
                            <div className="font-mono text-sm text-slate-900">{review.review_id}</div>
                            <div className="mt-1 text-sm text-slate-600">{reviewSummaryText(review)}</div>
                            <div className="mt-2 flex flex-wrap gap-2 text-xs text-slate-500">
                              <span>Reviewer: {review.reviewer || 'n/a'}</span>
                              <span>Assigned: {review.assigned_to || 'n/a'}</span>
                              <span>Highlights: {review.highlighted_element_ids.length}</span>
                            </div>
                          </div>
                          <div className={`rounded-full border px-2 py-1 text-xs font-medium ${reviewStatusClasses(review.status)}`}>
                            {reviewStatusLabel(review.status)}
                          </div>
                        </div>

                        <div className="mt-3 flex flex-wrap gap-2">
                          <Button
                            type="button"
                            size="sm"
                            variant="outline"
                            onClick={(event) => {
                              event.stopPropagation()
                              void handleAssignReview(review)
                            }}
                          >
                            Atribuir
                          </Button>
                          <Button
                            type="button"
                            size="sm"
                            variant="outline"
                            onClick={(event) => {
                              event.stopPropagation()
                              void handleApproveReview(review)
                            }}
                          >
                            Aprovar
                          </Button>
                          <Button
                            type="button"
                            size="sm"
                            variant="outline"
                            onClick={(event) => {
                              event.stopPropagation()
                              void handleRequestChanges(review)
                            }}
                          >
                            Pedir mudancas
                          </Button>
                        </div>

                        <div className="mt-3 space-y-2">
                          {review.comments.map((comment) => (
                            <div
                              key={comment.comment_id}
                              className={`rounded-lg border p-3 ${
                                selectedComment?.comment_id === comment.comment_id
                                  ? 'border-sky-200 bg-sky-50/70'
                                  : 'border-slate-200 bg-slate-50'
                              }`}
                              onClick={(event) => {
                                event.stopPropagation()
                                setSelectedReviewId(review.review_id)
                                setSelectedCommentId(comment.comment_id)
                                setReviewFormValues((current) => ({
                                  ...current,
                                  revisionId: review.revision_id,
                                  discipline: review.discipline,
                                  elementId: comment.element_id || current.elementId,
                                }))
                              }}
                            >
                              <div className="flex flex-wrap items-start justify-between gap-3">
                                <div>
                                  <div className="text-sm font-medium text-slate-900">
                                    {comment.author_name || comment.author}
                                  </div>
                                  <div className="mt-1 text-xs text-slate-500">
                                    {comment.element_id ? `Elemento ${comment.element_id}` : 'Sem elemento vinculado'} |{' '}
                                    {comment.highlightable ? 'highlight ativo' : 'highlight seguro indisponivel'}
                                  </div>
                                </div>
                                <div className="flex items-center gap-2">
                                  <span
                                    className={`rounded-full border px-2 py-1 text-xs font-medium ${
                                      comment.status === 'resolved'
                                        ? 'border-emerald-200 bg-emerald-50 text-emerald-700'
                                        : 'border-amber-200 bg-amber-50 text-amber-700'
                                    }`}
                                  >
                                    {comment.status === 'resolved' ? 'Resolvido' : 'Aberto'}
                                  </span>
                                  {comment.status !== 'resolved' ? (
                                    <Button
                                      type="button"
                                      size="sm"
                                      variant="outline"
                                      onClick={(event) => {
                                        event.stopPropagation()
                                        void handleResolveComment(review, comment)
                                      }}
                                    >
                                      Resolver
                                    </Button>
                                  ) : null}
                                </div>
                              </div>
                              <p className="mt-2 text-sm text-slate-700">{comment.message}</p>
                              {comment.resolution_note ? (
                                <p className="mt-2 text-xs text-emerald-700">
                                  Resolucao: {comment.resolution_note}
                                </p>
                              ) : null}
                            </div>
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>

          {auxPanel ? <div className="border-t border-slate-200 p-4">{auxPanel}</div> : null}
        </div>
        )}
      </div>
    </div>
  )
}
