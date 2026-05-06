import type { CatalogItem } from '@/api/catalog'

export type CatalogSortMode = 'market' | 'name' | 'abnt' | 'cost' | 'usage' | 'performance'
export type CatalogPlaceholderFilter = 'all' | 'real' | 'placeholder'
export type CatalogSinapiFilter = 'all' | 'bound' | 'unbound'
export type CatalogLevel = 'category' | 'subcategory' | 'family' | 'item'

export interface CatalogFilters {
  discipline: string
  sourceType: string
  tag: string
  sortMode: CatalogSortMode
  placeholder: CatalogPlaceholderFilter
  lod: string
  sinapi: CatalogSinapiFilter
}

export interface CatalogState {
  category: string | null
  subcategory: string | null
  family: string | null
  item: string | null
  search: string
  filters: CatalogFilters
}

export interface CatalogNode {
  key: string
  label: string
  count: number
  sampleItemId: string
}

export interface CatalogBreadcrumbItem {
  level: CatalogLevel
  key: string
  label: string
}

export interface CatalogDerivedState {
  disciplineFallbackActive: boolean
  effectiveDiscipline: string
  filteredItems: CatalogItem[]
  visibleItems: CatalogItem[]
  selectedItem: CatalogItem | null
  categories: CatalogNode[]
  subcategories: CatalogNode[]
  families: CatalogNode[]
  familyItems: CatalogItem[]
  breadcrumb: CatalogBreadcrumbItem[]
  disciplines: string[]
  sourceTypes: string[]
  tags: string[]
  lodValues: number[]
}

export type CatalogStateAction =
  | { type: 'replaceState'; state: CatalogState }
  | { type: 'setSearch'; value: string }
  | { type: 'setCategory'; value: string | null }
  | { type: 'setSubcategory'; value: string | null }
  | { type: 'setFamily'; value: string | null }
  | { type: 'setItem'; value: string | null }
  | { type: 'armItem'; item: CatalogItem }
  | { type: 'setFilter'; key: keyof CatalogFilters; value: string }
  | { type: 'clearSelection' }
  | { type: 'backLevel' }

export function createCatalogState(
  overrides: Partial<Omit<CatalogState, 'filters'>> & { filters?: Partial<CatalogFilters> } = {}
): CatalogState {
  return {
    category: overrides.category ?? null,
    subcategory: overrides.subcategory ?? null,
    family: overrides.family ?? null,
    item: overrides.item ?? null,
    search: overrides.search ?? '',
    filters: {
      discipline: overrides.filters?.discipline ?? 'all',
      sourceType: overrides.filters?.sourceType ?? 'all',
      tag: overrides.filters?.tag ?? 'all',
      sortMode: overrides.filters?.sortMode ?? 'market',
      placeholder: overrides.filters?.placeholder ?? 'all',
      lod: overrides.filters?.lod ?? 'all',
      sinapi: overrides.filters?.sinapi ?? 'all',
    },
  }
}

export function catalogFamilyKey(item: CatalogItem): string {
  return String(item.family_id || item.family_type || item.category || item.name || 'family')
}

export function catalogFamilyLabel(key: string): string {
  return String(key || '')
    .split(/[_-]+/)
    .filter(Boolean)
    .map((chunk) => chunk.charAt(0).toUpperCase() + chunk.slice(1))
    .join(' ')
}

export function catalogSubcategoryKey(item: CatalogItem): string {
  const proxyType = String(item.proxy_type || '').trim()
  if (proxyType && proxyType.toLowerCase() !== String(item.category || '').trim().toLowerCase()) {
    return proxyType
  }
  const familyType = String(item.family_type || '').trim()
  if (familyType && familyType.toLowerCase() !== String(item.category || '').trim().toLowerCase()) {
    return familyType
  }
  return 'general'
}

export function catalogSubcategoryLabel(key: string): string {
  if (key === 'general') {
    return 'Geral'
  }
  return catalogFamilyLabel(key)
}

export function catalogSelectionFromItem(item: CatalogItem): Pick<CatalogState, 'category' | 'subcategory' | 'family' | 'item'> {
  return {
    category: String(item.category || '').trim() || null,
    subcategory: catalogSubcategoryKey(item),
    family: catalogFamilyKey(item),
    item: item.id,
  }
}

function matchesQuery(item: CatalogItem, query: string): boolean {
  const normalized = query.trim().toLowerCase()
  if (!normalized) {
    return true
  }
  const tags = Array.isArray(item.tags) ? item.tags.join(' ') : ''
  const blob = [
    item.id,
    item.item_id,
    item.name,
    item.category,
    item.discipline,
    item.family_type,
    item.proxy_type,
    item.source_type,
    item.version,
    item.description,
    item.sinapi_code,
    item.ifc_class,
    item.manufacturer,
    item.product_line,
    item.performance_class,
    Object.values(item.maintenance_data ?? {}).join(' '),
    tags,
  ]
    .join(' ')
    .toLowerCase()
  return blob.includes(normalized)
}

function hasDisciplineRegistry(items: CatalogItem[], discipline: string): boolean {
  if (!discipline || discipline === 'all') {
    return true
  }
  return items.some((item) => item.discipline === discipline)
}

function templateChildCount(item: CatalogItem): number {
  const metadata = item.generation_metadata || {}
  const children = Array.isArray(metadata.template_children) ? metadata.template_children : []
  return children.length
}

function marketplaceWeight(item: CatalogItem): number {
  let score = 0
  if (item.marketplace_ready) score += 5
  if (!item.placeholder) score += 4
  if (item.preview_asset) score += 2
  if ((item.tags ?? []).length) score += 1
  if (item.sinapi_code) score += 1
  if ((item.abnt_norms_applicable ?? []).length) score += 1
  return score
}

function costPresenceScore(item: CatalogItem): number {
  const composition = item.cost_composition || {}
  let score = 0
  if (item.sinapi_code) score += 3
  if (composition.code || composition.composition_code) score += 3
  if (composition.quantity_method) score += 1
  if (composition.confidence === 'high') score += 2
  if (composition.confidence === 'medium') score += 1
  return score
}

function usageScore(item: CatalogItem): number {
  let score = marketplaceWeight(item)
  score += templateChildCount(item) > 0 ? 2 : 0
  score += Array.isArray(item.tags) ? Math.min(item.tags.length, 3) : 0
  score += item.ifc_class ? 1 : 0
  return score
}

function performanceScore(item: CatalogItem): number {
  const performance = item.performance_fields || {}
  return Object.values(performance).filter((value) => value !== undefined && value !== null && value !== '').length
}

function sortCatalogItems(
  items: CatalogItem[],
  state: CatalogState,
  priorityItemIds: string[],
  favoriteItemIds: string[],
  recentItemIds: string[]
): CatalogItem[] {
  const next = [...items]
  const priorityIndex = new Map(priorityItemIds.map((itemId, index) => [itemId, index]))
  next.sort((left, right) => {
    const leftPriority = priorityIndex.get(left.id) ?? Number.MAX_SAFE_INTEGER
    const rightPriority = priorityIndex.get(right.id) ?? Number.MAX_SAFE_INTEGER
    if (leftPriority !== rightPriority) {
      return leftPriority - rightPriority
    }

    const leftFavorite = favoriteItemIds.includes(left.id) ? 1 : 0
    const rightFavorite = favoriteItemIds.includes(right.id) ? 1 : 0
    if (leftFavorite !== rightFavorite) {
      return rightFavorite - leftFavorite
    }

    const leftRecent = recentItemIds.includes(left.id) ? 1 : 0
    const rightRecent = recentItemIds.includes(right.id) ? 1 : 0
    if (leftRecent !== rightRecent) {
      return rightRecent - leftRecent
    }

    if (state.filters.sortMode === 'name') {
      return String(left.name).localeCompare(String(right.name), 'pt-BR')
    }
    if (state.filters.sortMode === 'abnt') {
      return (right.abnt_norms_applicable?.length ?? 0) - (left.abnt_norms_applicable?.length ?? 0)
    }
    if (state.filters.sortMode === 'cost') {
      return costPresenceScore(right) - costPresenceScore(left)
    }
    if (state.filters.sortMode === 'usage') {
      return usageScore(right) - usageScore(left)
    }
    if (state.filters.sortMode === 'performance') {
      return performanceScore(right) - performanceScore(left)
    }
    return marketplaceWeight(right) - marketplaceWeight(left)
  })
  return next
}

function groupCatalogNodes(items: CatalogItem[], keyOf: (item: CatalogItem) => string, labelOf: (key: string) => string): CatalogNode[] {
  const groups = new Map<string, CatalogNode>()
  items.forEach((item) => {
    const key = keyOf(item).trim()
    if (!key) {
      return
    }
    const current = groups.get(key) ?? {
      key,
      label: labelOf(key),
      count: 0,
      sampleItemId: item.id,
    }
    current.count += 1
    groups.set(key, current)
  })
  return Array.from(groups.values()).sort((left, right) => right.count - left.count || left.label.localeCompare(right.label, 'pt-BR'))
}

export function catalogStateReducer(state: CatalogState, action: CatalogStateAction): CatalogState {
  if (action.type === 'replaceState') {
    return action.state
  }
  if (action.type === 'setSearch') {
    return {
      ...state,
      search: action.value,
    }
  }
  if (action.type === 'setCategory') {
    return {
      ...state,
      category: action.value,
      subcategory: null,
      family: null,
      item: null,
    }
  }
  if (action.type === 'setSubcategory') {
    return {
      ...state,
      subcategory: action.value,
      family: null,
      item: null,
    }
  }
  if (action.type === 'setFamily') {
    return {
      ...state,
      family: action.value,
      item: null,
    }
  }
  if (action.type === 'setItem') {
    return {
      ...state,
      item: action.value,
    }
  }
  if (action.type === 'armItem') {
    return {
      ...state,
      ...catalogSelectionFromItem(action.item),
    }
  }
  if (action.type === 'setFilter') {
    const nextState = {
      ...state,
      filters: {
        ...state.filters,
        [action.key]: action.value,
      },
    }
    if (action.key === 'sortMode') {
      return nextState
    }
    return {
      ...nextState,
      category: null,
      subcategory: null,
      family: null,
      item: null,
    }
  }
  if (action.type === 'clearSelection') {
    return {
      ...state,
      category: null,
      subcategory: null,
      family: null,
      item: null,
    }
  }
  if (action.type === 'backLevel') {
    if (state.item) {
      return { ...state, item: null }
    }
    if (state.family) {
      return { ...state, family: null, item: null }
    }
    if (state.subcategory) {
      return { ...state, subcategory: null, family: null, item: null }
    }
    if (state.category) {
      return { ...state, category: null, subcategory: null, family: null, item: null }
    }
  }
  return state
}

export function deriveCatalogState(params: {
  items: CatalogItem[]
  state: CatalogState
  defaultDiscipline?: string
  priorityItemIds?: string[]
  favoriteItemIds?: string[]
  recentItemIds?: string[]
}): CatalogDerivedState {
  const {
    items,
    state,
    defaultDiscipline = 'all',
    priorityItemIds = [],
    favoriteItemIds = [],
    recentItemIds = [],
  } = params

  const disciplines = Array.from(new Set(items.map((item) => String(item.discipline || '')).filter(Boolean))).sort()
  const sourceTypes = Array.from(new Set(items.map((item) => String(item.source_type || '')).filter(Boolean))).sort()
  const tags = Array.from(new Set(items.flatMap((item) => item.tags ?? []).filter(Boolean))).sort().slice(0, 24)
  const lodValues = Array.from(
    new Set(
      items
        .map((item) => (typeof item.lod === 'number' ? item.lod : null))
        .filter((value): value is number => typeof value === 'number')
    )
  ).sort((left, right) => left - right)

  const requestedDiscipline = state.filters.discipline || defaultDiscipline || 'all'
  const disciplineFallbackActive = requestedDiscipline !== 'all' && !hasDisciplineRegistry(items, requestedDiscipline)
  const effectiveDiscipline = disciplineFallbackActive ? 'all' : requestedDiscipline

  const filteredItems = items.filter((item) => {
    if (!matchesQuery(item, state.search)) {
      return false
    }
    if (effectiveDiscipline !== 'all' && item.discipline !== effectiveDiscipline) {
      return false
    }
    if (state.filters.sourceType !== 'all' && item.source_type !== state.filters.sourceType) {
      return false
    }
    if (state.filters.tag !== 'all' && !(item.tags ?? []).includes(state.filters.tag)) {
      return false
    }
    if (state.filters.placeholder === 'real' && item.placeholder) {
      return false
    }
    if (state.filters.placeholder === 'placeholder' && !item.placeholder) {
      return false
    }
    if (state.filters.lod !== 'all' && Number(item.lod ?? 0) !== Number(state.filters.lod)) {
      return false
    }
    if (state.filters.sinapi === 'bound' && !item.sinapi_code) {
      return false
    }
    if (state.filters.sinapi === 'unbound' && item.sinapi_code) {
      return false
    }
    return true
  })

  const categories = groupCatalogNodes(
    filteredItems,
    (item) => String(item.category || '').trim(),
    (key) => key
  )

  const categoryItems = state.category
    ? filteredItems.filter((item) => String(item.category || '').trim() === state.category)
    : filteredItems

  const subcategories = groupCatalogNodes(categoryItems, catalogSubcategoryKey, catalogSubcategoryLabel)
  const subcategoryItems = state.subcategory
    ? categoryItems.filter((item) => catalogSubcategoryKey(item) === state.subcategory)
    : categoryItems

  const families = groupCatalogNodes(subcategoryItems, catalogFamilyKey, catalogFamilyLabel)
  const familyItems = state.family
    ? subcategoryItems.filter((item) => catalogFamilyKey(item) === state.family)
    : subcategoryItems

  const visibleItems = sortCatalogItems(familyItems, state, priorityItemIds, favoriteItemIds, recentItemIds)
  const selectedItem = state.item ? visibleItems.find((item) => item.id === state.item) ?? null : null

  const breadcrumb: CatalogBreadcrumbItem[] = []
  if (state.category) {
    const categoryNode = categories.find((entry) => entry.key === state.category)
    breadcrumb.push({
      level: 'category',
      key: state.category,
      label: categoryNode?.label || state.category,
    })
  }
  if (state.subcategory) {
    const subcategoryNode = subcategories.find((entry) => entry.key === state.subcategory)
    breadcrumb.push({
      level: 'subcategory',
      key: state.subcategory,
      label: subcategoryNode?.label || catalogSubcategoryLabel(state.subcategory),
    })
  }
  if (state.family) {
    const familyNode = families.find((entry) => entry.key === state.family)
    breadcrumb.push({
      level: 'family',
      key: state.family,
      label: familyNode?.label || catalogFamilyLabel(state.family),
    })
  }
  if (selectedItem) {
    breadcrumb.push({
      level: 'item',
      key: selectedItem.id,
      label: String(selectedItem.name || selectedItem.item_id || selectedItem.id),
    })
  }

  return {
    disciplineFallbackActive,
    effectiveDiscipline,
    filteredItems,
    visibleItems,
    selectedItem,
    categories,
    subcategories,
    families,
    familyItems: visibleItems.filter((item) => (state.family ? catalogFamilyKey(item) === state.family : true)),
    breadcrumb,
    disciplines,
    sourceTypes,
    tags,
    lodValues,
  }
}
