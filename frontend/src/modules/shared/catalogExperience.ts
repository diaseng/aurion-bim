import type { CatalogItem } from '@/api/catalog'
import type { WorkspaceWorkflowMode } from '@/state/workspaceShellStore'
import type { ModuleType, WorkspaceViewKind } from '@/types'

const CATALOG_EXPERIENCE_STORAGE_KEY = 'aurion.catalog.experience.v1'
const FAVORITE_LIMIT = 16
const RECENT_LIMIT = 10
const PRIORITY_LIMIT = 12

export interface CatalogExperienceState {
  favoriteItemIds: string[]
  recentItemIds: string[]
  lastSelectedByModule: Record<string, string>
}

export interface CatalogContextSummary {
  title: string
  detail: string
  chips: string[]
  priorityItemIds: string[]
}

const EMPTY_CATALOG_EXPERIENCE: CatalogExperienceState = {
  favoriteItemIds: [],
  recentItemIds: [],
  lastSelectedByModule: {},
}

const MODULE_HINTS: Record<string, string[]> = {
  vesta: ['wall', 'parede', 'door', 'porta', 'window', 'janela', 'roof', 'telhado', 'slab', 'laje'],
  structural: ['column', 'pilar', 'beam', 'viga', 'foundation', 'fundacao', 'slab', 'laje'],
  electrical: ['circuit', 'circuito', 'panel', 'quadro', 'outlet', 'tomada', 'light', 'luminaria', 'conduit', 'eletroduto'],
  hydraulic: ['pipe', 'tubo', 'network', 'rede', 'reservoir', 'reservatorio', 'pump', 'bomba', 'fixture', 'hidraulico'],
  interior: ['furniture', 'movel', 'layout', 'cabinet', 'marcenaria', 'finish', 'acabamento', 'door', 'window'],
  flora: ['vegetation', 'planta', 'tree', 'arvore', 'hardscape', 'deck', 'irrigation'],
  topos: ['terrain', 'survey', 'implantacao', 'context', 'site'],
  naiade: ['pool', 'piscina', 'deck', 'water', 'bomba', 'hydraulic'],
  stadium: ['court', 'quadra', 'equipment', 'equipamento', 'lighting', 'iluminacao'],
  apolo: ['solar', 'panel', 'painel', 'inverter', 'string', 'roof', 'telhado'],
  saturno: ['cost', 'custo', 'sinapi', 'composition', 'orcamento'],
}

const VIEW_HINTS: Partial<Record<WorkspaceViewKind, string[]>> = {
  floor_plan: ['wall', 'parede', 'door', 'porta', 'window', 'janela', 'layout', 'circuit', 'pipe'],
  '3d': ['furniture', 'movel', 'equipment', 'pump', 'reservoir', 'column', 'beam'],
  section: ['wall', 'parede', 'roof', 'telhado', 'slab', 'laje', 'beam', 'viga', 'pipe', 'conduit'],
  elevation: ['door', 'porta', 'window', 'janela', 'facade', 'panel', 'painel'],
}

const RESOURCE_HINTS: Record<string, string[]> = {
  walls: ['wall', 'parede'],
  doors: ['door', 'porta'],
  windows: ['window', 'janela'],
  roofs: ['roof', 'telhado'],
  slabs: ['slab', 'laje'],
  stairs: ['stair', 'escada'],
  circuits: ['circuit', 'circuito', 'panel', 'quadro'],
  points: ['outlet', 'tomada', 'light', 'luminaria', 'point', 'ponto'],
  conduits: ['conduit', 'eletroduto'],
  networks: ['network', 'rede', 'pipe', 'tubo', 'fixture', 'reservoir', 'pump'],
  analyses: ['column', 'pilar', 'beam', 'viga', 'foundation', 'fundacao'],
  layouts: ['layout', 'movel', 'furniture', 'cabinet', 'finish'],
}

const ELEMENT_HINTS: Record<string, string[]> = {
  wall: ['door', 'porta', 'window', 'janela', 'opening', 'abertura'],
  door: ['wall', 'parede', 'finish', 'acabamento'],
  window: ['wall', 'parede', 'finish', 'acabamento'],
  circuit: ['outlet', 'tomada', 'light', 'luminaria', 'conduit', 'eletroduto'],
  panel: ['circuit', 'circuito', 'outlet', 'tomada', 'light', 'luminaria'],
  conduit: ['circuit', 'circuito', 'outlet', 'tomada', 'light', 'luminaria'],
  pipe: ['fixture', 'reservoir', 'reservatorio', 'pump', 'bomba', 'network', 'rede'],
  reservoir: ['pipe', 'tubo', 'pump', 'bomba', 'fixture'],
  pump: ['pipe', 'tubo', 'reservoir', 'reservatorio', 'fixture'],
  column: ['beam', 'viga', 'foundation', 'fundacao'],
  beam: ['column', 'pilar', 'foundation', 'fundacao'],
  furniture: ['finish', 'acabamento', 'cabinet', 'marcenaria'],
}

function hasStorage(): boolean {
  return typeof window !== 'undefined' && !!window.localStorage
}

function uniqueLimited(items: string[], limit: number): string[] {
  return Array.from(new Set(items.filter(Boolean))).slice(0, limit)
}

export function catalogDisciplineForModule(moduleId: string): string {
  const normalized = String(moduleId || '').toLowerCase()
  if (normalized === 'vulcano') return 'structural'
  if (normalized === 'jupiter') return 'electrical'
  if (normalized === 'netuno') return 'hydraulic'
  if (normalized === 'lares') return 'interior'
  return normalized
}

export function loadCatalogExperienceState(): CatalogExperienceState {
  if (!hasStorage()) {
    return EMPTY_CATALOG_EXPERIENCE
  }
  try {
    const raw = window.localStorage.getItem(CATALOG_EXPERIENCE_STORAGE_KEY)
    if (!raw) {
      return EMPTY_CATALOG_EXPERIENCE
    }
    const parsed = JSON.parse(raw) as Partial<CatalogExperienceState>
    return {
      favoriteItemIds: uniqueLimited(Array.isArray(parsed.favoriteItemIds) ? parsed.favoriteItemIds.map(String) : [], FAVORITE_LIMIT),
      recentItemIds: uniqueLimited(Array.isArray(parsed.recentItemIds) ? parsed.recentItemIds.map(String) : [], RECENT_LIMIT),
      lastSelectedByModule:
        parsed.lastSelectedByModule && typeof parsed.lastSelectedByModule === 'object'
          ? Object.fromEntries(
              Object.entries(parsed.lastSelectedByModule).map(([key, value]) => [String(key), String(value)])
            )
          : {},
    }
  } catch {
    return EMPTY_CATALOG_EXPERIENCE
  }
}

export function persistCatalogExperienceState(state: CatalogExperienceState): void {
  if (!hasStorage()) {
    return
  }
  window.localStorage.setItem(CATALOG_EXPERIENCE_STORAGE_KEY, JSON.stringify(state))
}

export function rememberCatalogSelection(
  state: CatalogExperienceState,
  moduleId: ModuleType,
  itemId: string
): CatalogExperienceState {
  return {
    ...state,
    lastSelectedByModule: {
      ...state.lastSelectedByModule,
      [String(moduleId)]: itemId,
      [catalogDisciplineForModule(moduleId)]: itemId,
    },
  }
}

export function rememberCatalogInsertion(
  state: CatalogExperienceState,
  moduleId: ModuleType,
  itemId: string
): CatalogExperienceState {
  return {
    ...rememberCatalogSelection(state, moduleId, itemId),
    recentItemIds: uniqueLimited([itemId, ...state.recentItemIds], RECENT_LIMIT),
  }
}

export function toggleCatalogFavoriteItem(
  state: CatalogExperienceState,
  itemId: string
): CatalogExperienceState {
  const exists = state.favoriteItemIds.includes(itemId)
  return {
    ...state,
    favoriteItemIds: exists
      ? state.favoriteItemIds.filter((candidate) => candidate !== itemId)
      : uniqueLimited([itemId, ...state.favoriteItemIds], FAVORITE_LIMIT),
  }
}

function itemBlob(item: CatalogItem): string {
  return [
    item.id,
    item.item_id,
    item.name,
    item.category,
    item.discipline,
    item.family_id,
    item.family_type,
    item.proxy_type,
    item.technical_name,
    item.description,
    item.source_type,
    item.ifc_class,
    item.sinapi_code,
    item.manufacturer,
    item.product_line,
    item.performance_class,
    (item.tags ?? []).join(' '),
  ]
    .filter(Boolean)
    .join(' ')
    .toLowerCase()
}

function matchesAnyHint(item: CatalogItem, hints: string[]): boolean {
  if (!hints.length) {
    return false
  }
  const blob = itemBlob(item)
  return hints.some((hint) => blob.includes(hint))
}

function contextualAffinityScore(item: CatalogItem, params: {
  moduleId: ModuleType
  viewKind: WorkspaceViewKind
  workflowMode: WorkspaceWorkflowMode
  selectedElementType?: string | null
  activeResourceKey?: string | null
}): number {
  const moduleDiscipline = catalogDisciplineForModule(params.moduleId)
  const normalizedSelectedType = String(params.selectedElementType || '').toLowerCase()
  const normalizedResource = String(params.activeResourceKey || '').toLowerCase()
  let score = 0

  if (String(item.discipline || '').toLowerCase() === moduleDiscipline) {
    score += 10
  }
  if (matchesAnyHint(item, MODULE_HINTS[moduleDiscipline] ?? [])) {
    score += 6
  }
  if (matchesAnyHint(item, VIEW_HINTS[params.viewKind] ?? [])) {
    score += 3
  }
  if (matchesAnyHint(item, RESOURCE_HINTS[normalizedResource] ?? [])) {
    score += 4
  }
  if (matchesAnyHint(item, ELEMENT_HINTS[normalizedSelectedType] ?? [])) {
    score += 5
  }
  if (params.workflowMode === 'budget' && (item.sinapi_code || item.cost_composition?.code)) {
    score += 3
  }

  return score
}

function catalogPresentationScore(item: CatalogItem): number {
  let score = 0
  if (!item.placeholder) {
    score += 2
  }
  if (item.preview_asset || item.thumbnail) {
    score += 1
  }
  if (item.marketplace_ready) {
    score += 1
  }

  return score
}

function workflowChipLabel(workflowMode: WorkspaceWorkflowMode): string {
  if (workflowMode === 'structural') return 'etapa estrutural'
  if (workflowMode === 'electrical') return 'etapa eletrica'
  if (workflowMode === 'hydraulic') return 'etapa hidraulica'
  if (workflowMode === 'budget') return 'etapa custo'
  if (workflowMode === 'documentation') return 'etapa documentacao'
  if (workflowMode === 'modeling') return 'etapa modelagem'
  return 'etapa projeto'
}

export function resolveCatalogContextSummary(params: {
  items: CatalogItem[]
  moduleId: ModuleType
  viewKind: WorkspaceViewKind
  workflowMode: WorkspaceWorkflowMode
  selectedElementType?: string | null
  activeResourceKey?: string | null
}): CatalogContextSummary {
  const moduleDiscipline = catalogDisciplineForModule(params.moduleId)
  const scoredItems = params.items
    .map((item) => {
      const affinityScore = contextualAffinityScore(item, params)
      return {
        item,
        affinityScore,
        score: affinityScore + catalogPresentationScore(item),
      }
    })
    .sort((left, right) => right.score - left.score || String(left.item.name).localeCompare(String(right.item.name), 'pt-BR'))

  const hasContextualMatches = scoredItems.some((entry) => entry.affinityScore > 0)
  const priorityItemIds = scoredItems
    .filter((entry) => (hasContextualMatches ? entry.affinityScore > 0 : entry.score > 0))
    .slice(0, PRIORITY_LIMIT)
    .map((entry) => entry.item.id)

  const selectedElementType = String(params.selectedElementType || '').trim().toLowerCase()
  const resourceKey = String(params.activeResourceKey || '').trim()
  const chips = [
    moduleDiscipline,
    params.viewKind.replace('_', ' '),
    workflowChipLabel(params.workflowMode),
    resourceKey ? `recurso ${resourceKey}` : '',
    selectedElementType ? `selecao ${selectedElementType}` : '',
  ].filter(Boolean)

  const contextualMessages: string[] = []
  if (selectedElementType === 'wall') {
    contextualMessages.push('parede selecionada: portas, janelas e familias hosted sobem na fila')
  } else if (selectedElementType) {
    contextualMessages.push(`selecao ativa: ${selectedElementType}`)
  }
  if (resourceKey) {
    contextualMessages.push(`catalogo alinhado ao recurso ${resourceKey}`)
  }
  if (!contextualMessages.length) {
    contextualMessages.push('sem selecao ativa: o catalogo prioriza familias do modulo e da vista atual')
  }

  return {
    title: 'Filtro contextual ativo',
    detail: `Prioridade para ${moduleDiscipline} em ${params.viewKind.replace('_', ' ')}; ${contextualMessages.join(' | ')}.`,
    chips,
    priorityItemIds,
  }
}
