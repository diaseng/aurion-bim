import React from 'react'
import { apiClient } from '@/api/client'
import { Button, Input } from '@/components/ui'
import type { CatalogItem } from '@/api/catalog'
import { CatalogItemCard } from './CatalogItemCard'
import {
  catalogFamilyKey,
  catalogStateReducer,
  catalogSubcategoryKey,
  createCatalogState,
  deriveCatalogState,
} from './catalogState'

interface CatalogPanelProps {
  items: CatalogItem[]
  loading?: boolean
  selectedItemId?: string | null
  query: string
  defaultDiscipline?: string
  priorityItemIds?: string[]
  favoriteItemIds?: string[]
  recentItemIds?: string[]
  contextSummary?: {
    title: string
    detail: string
    chips?: string[]
  } | null
  onQueryChange: (value: string) => void
  onSelectItem: (item: CatalogItem) => void
  onInsertItem: (item: CatalogItem) => void
  onToggleFavorite?: (item: CatalogItem) => void
  onClearSelection?: () => void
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

function templateChildCount(item: CatalogItem): number {
  const metadata = item.generation_metadata || {}
  const children = Array.isArray(metadata.template_children) ? metadata.template_children : []
  return children.length
}

function technicalEntries(record: Record<string, unknown> | null | undefined): Array<[string, string]> {
  if (!record) {
    return []
  }
  return Object.entries(record)
    .filter(([, value]) => value !== undefined && value !== null && value !== '')
    .slice(0, 6)
    .map(([key, value]) => [key, Array.isArray(value) ? value.join(', ') : String(value)])
}

function assetSource(item: CatalogItem): string {
  const metadata = item.generation_metadata || {}
  const mode = typeof metadata.generation_mode === 'string' ? metadata.generation_mode : ''
  if (mode) {
    return mode
  }
  return item.source_type || 'unknown'
}

function profileAvailability(item: CatalogItem): string[] {
  const profiles = item.asset_representations || {}
  return [
    profiles.proxy_glb ? 'proxy' : null,
    profiles.full_glb ? 'full' : null,
    profiles.hero_glb ? 'hero' : null,
  ].filter((value): value is string => Boolean(value))
}

function previewTone(item: CatalogItem): string {
  const discipline = String(item.discipline || '').toLowerCase()
  if (discipline === 'flora' || discipline === 'naiade' || discipline === 'stadium') {
    return 'from-emerald-100 via-white to-sky-50'
  }
  if (discipline === 'electrical') {
    return 'from-amber-100 via-white to-orange-50'
  }
  if (discipline === 'hydraulic') {
    return 'from-sky-100 via-white to-cyan-50'
  }
  if (discipline === 'structural') {
    return 'from-slate-200 via-white to-slate-50'
  }
  if (discipline === 'interior') {
    return 'from-rose-100 via-white to-amber-50'
  }
  return 'from-slate-100 via-white to-slate-50'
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

function provenanceScore(item: CatalogItem): number {
  let score = 0
  if (item.source_type) score += 1
  if (item.manufacturer) score += 1
  if (item.product_line) score += 1
  if (item.ifc_class) score += 1
  if (item.sinapi_code) score += 1
  return score
}

function familyLabel(item: CatalogItem): string {
  return catalogFamilyKey(item)
}

function familyDisplayLabel(item: CatalogItem): string {
  return familyLabel(item)
    .split(/[_-]+/)
    .filter(Boolean)
    .map((chunk) => chunk.charAt(0).toUpperCase() + chunk.slice(1))
    .join(' ')
}

function hasDisciplineRegistry(items: CatalogItem[], discipline: string): boolean {
  if (!discipline || discipline === 'all') {
    return true
  }
  return items.some((item) => item.discipline === discipline)
}

function commercialConfidenceLabel(item: CatalogItem): string {
  const score = provenanceScore(item) + marketplaceWeight(item) + costPresenceScore(item)
  if (score >= 12) return 'alta'
  if (score >= 7) return 'media'
  return 'basica'
}

function commercialConfidenceClasses(item: CatalogItem): string {
  const label = commercialConfidenceLabel(item)
  if (label === 'alta') {
    return 'border-emerald-200 bg-emerald-50 text-emerald-700'
  }
  if (label === 'media') {
    return 'border-amber-200 bg-amber-50 text-amber-700'
  }
  return 'border-slate-200 bg-slate-100 text-slate-700'
}

function abntModuleKey(item: CatalogItem | null): string {
  const discipline = String(item?.discipline || '').toLowerCase()
  if (discipline === 'structural') return 'structural'
  if (discipline === 'electrical') return 'electrical'
  if (discipline === 'hydraulic') return 'hydraulic'
  if (discipline === 'interior') return 'interior'
  if (discipline === 'topos') return 'topos'
  if (discipline === 'flora') return 'flora'
  if (discipline === 'naiade') return 'naiade'
  if (discipline === 'saturno') return 'saturno'
  return 'vesta'
}

function keySpecs(item: CatalogItem): string[] {
  const specs = [
    item.family_type,
    item.ifc_class,
    item.sinapi_code,
    typeof item.lod === 'number' ? `LOD ${item.lod}` : null,
    item.dimensions?.width ? `L ${item.dimensions.width}` : null,
    item.dimensions?.height ? `A ${item.dimensions.height}` : null,
    item.dimensions?.thickness ? `E ${item.dimensions.thickness}` : null,
    item.performance_class,
  ].filter((value): value is string => Boolean(value))
  return specs.slice(0, 3)
}

export const CatalogPanel: React.FC<CatalogPanelProps> = ({
  items,
  loading = false,
  selectedItemId,
  query,
  defaultDiscipline,
  priorityItemIds = [],
  favoriteItemIds = [],
  recentItemIds = [],
  contextSummary = null,
  onQueryChange,
  onSelectItem,
  onInsertItem,
  onToggleFavorite,
  onClearSelection,
}) => {
  const [catalogState, dispatchCatalogState] = React.useReducer(
    catalogStateReducer,
    createCatalogState({
      search: query,
      item: selectedItemId ?? null,
      filters: {
        discipline: defaultDiscipline || 'all',
      },
    })
  )
  const [abntMatrix, setAbntMatrix] = React.useState<Record<string, any>>({})

  React.useEffect(() => {
    dispatchCatalogState({
      type: 'setFilter',
      key: 'discipline',
      value: defaultDiscipline || 'all',
    })
  }, [defaultDiscipline])

  React.useEffect(() => {
    if (catalogState.search === query) {
      return
    }
    dispatchCatalogState({
      type: 'setSearch',
      value: query,
    })
  }, [catalogState.search, query])

  React.useEffect(() => {
    if (!selectedItemId) {
      dispatchCatalogState({ type: 'setItem', value: null })
      return
    }
    const selectedItem = items.find((item) => item.id === selectedItemId) ?? null
    if (!selectedItem) {
      dispatchCatalogState({ type: 'setItem', value: selectedItemId })
      return
    }
    const targetFamily = catalogFamilyKey(selectedItem)
    const targetSubcategory = catalogSubcategoryKey(selectedItem)
    if (
      catalogState.item === selectedItem.id &&
      catalogState.family === targetFamily &&
      catalogState.subcategory === targetSubcategory &&
      catalogState.category === selectedItem.category
    ) {
      return
    }
    dispatchCatalogState({
      type: 'armItem',
      item: selectedItem,
    })
  }, [catalogState.category, catalogState.family, catalogState.item, catalogState.subcategory, items, selectedItemId])

  React.useEffect(() => {
    let active = true
    void apiClient.get<any>('/abnt/module-matrix').then((response) => {
      if (!active || response.error) {
        return
      }
      setAbntMatrix(response.data?.modules ?? {})
    })
    return () => {
      active = false
    }
  }, [])

  const catalogDerived = React.useMemo(
    () =>
      deriveCatalogState({
        items,
        state: catalogState,
        defaultDiscipline: defaultDiscipline || 'all',
        priorityItemIds,
        favoriteItemIds,
        recentItemIds,
      }),
    [catalogState, defaultDiscipline, favoriteItemIds, items, priorityItemIds, recentItemIds]
  )

  const disciplines = catalogDerived.disciplines
  const categories = catalogDerived.categories
  const sourceTypes = catalogDerived.sourceTypes
  const tags = catalogDerived.tags
  const lodValues = catalogDerived.lodValues
  const disciplineFallbackActive = catalogDerived.disciplineFallbackActive
  const visibleItems = catalogDerived.visibleItems
  const sortedVisibleItems = catalogDerived.visibleItems
  const selectedItem = catalogDerived.selectedItem

  React.useEffect(() => {
    if (!selectedItemId) {
      return
    }
    if (sortedVisibleItems.some((item) => item.id === selectedItemId)) {
      return
    }
    onClearSelection?.()
  }, [onClearSelection, selectedItemId, sortedVisibleItems])

  const quickPresets = React.useMemo(() => {
    const findByCategory = (category: string) => visibleItems.find((item) => item.category === category)
    return [
      { label: 'Porta padrao', item: findByCategory('door') },
      { label: 'Janela padrao', item: findByCategory('window') },
      { label: 'Cadeira basica', item: findByCategory('furniture') },
      { label: 'Luminaria basica', item: findByCategory('light') },
      { label: 'Vaso sanitario', item: findByCategory('sanitary') },
    ].filter((entry): entry is { label: string; item: CatalogItem } => Boolean(entry.item))
  }, [visibleItems])

  const selectedItemAbntRules = React.useMemo(
    () => (abntMatrix[abntModuleKey(selectedItem)] ?? []).slice(0, 2),
    [abntMatrix, selectedItem]
  )
  const favoriteItems = React.useMemo(
    () => favoriteItemIds.map((itemId) => items.find((item) => item.id === itemId)).filter((item): item is CatalogItem => Boolean(item)).slice(0, 4),
    [favoriteItemIds, items]
  )
  const recentItems = React.useMemo(
    () => recentItemIds.map((itemId) => items.find((item) => item.id === itemId)).filter((item): item is CatalogItem => Boolean(item)).slice(0, 4),
    [items, recentItemIds]
  )
  const catalogCoverage = React.useMemo(
    () => ({
      families: new Set(visibleItems.map((item) => familyLabel(item))).size,
      categories: new Set(visibleItems.map((item) => String(item.category || item.proxy_type || item.id))).size,
      disciplines: new Set(visibleItems.map((item) => String(item.discipline || 'shared'))).size,
      sinapi: visibleItems.filter((item) => Boolean(item.sinapi_code)).length,
      abnt: visibleItems.filter((item) => (item.abnt_norms_applicable ?? []).length > 0).length,
      ifc: visibleItems.filter((item) => Boolean(item.ifc_class)).length,
      lod: visibleItems.filter((item) => typeof item.lod === 'number').length,
      cost: visibleItems.filter((item) => Boolean(item.cost_composition?.code || item.cost_composition?.composition_code)).length,
      real: visibleItems.filter((item) => !item.placeholder).length,
      manufacturers: visibleItems.filter((item) => Boolean(item.manufacturer)).length,
    }),
    [visibleItems]
  )
  const familyGroups = React.useMemo(() => {
    const groups = new Map<
      string,
      { key: string; label: string; count: number; sampleItemId: string; disciplines: Set<string>; categories: Set<string> }
    >()
    visibleItems.forEach((item) => {
      const key = familyLabel(item)
      const current = groups.get(key) ?? {
        key,
        label: familyDisplayLabel(item),
        count: 0,
        sampleItemId: item.id,
        disciplines: new Set<string>(),
        categories: new Set<string>(),
      }
      current.count += 1
      current.disciplines.add(String(item.discipline || 'shared'))
      current.categories.add(String(item.category || 'family'))
      groups.set(key, current)
    })
    return Array.from(groups.values())
      .sort((left, right) => right.count - left.count || left.label.localeCompare(right.label, 'pt-BR'))
      .slice(0, 12)
      .map((group) => ({
        ...group,
        disciplineLabel: Array.from(group.disciplines).slice(0, 2).join(' | '),
        categoryLabel: Array.from(group.categories).slice(0, 2).join(' | '),
      }))
  }, [visibleItems])
  const disciplineGroups = React.useMemo(() => {
    const groups = new Map<string, number>()
    visibleItems.forEach((item) => {
      const key = String(item.discipline || 'shared')
      groups.set(key, (groups.get(key) ?? 0) + 1)
    })
    return Array.from(groups.entries())
      .sort((left, right) => right[1] - left[1] || left[0].localeCompare(right[0], 'pt-BR'))
      .slice(0, 8)
  }, [visibleItems])
  const selectedFamilyItems = React.useMemo(() => {
    if (!selectedItem) {
      return []
    }
    const targetFamily = familyLabel(selectedItem)
    return sortedVisibleItems
      .filter((item) => familyLabel(item) === targetFamily)
      .slice(0, 6)
  }, [selectedItem, sortedVisibleItems])

  return (
    <div className="aurion-catalog-interactive space-y-3">
      <div className="flex items-center justify-between gap-3">
        <div>
          <div className="text-sm font-semibold text-slate-900">Biblioteca de produtos</div>
          <p className="text-xs text-slate-500">
            Escolha, arraste ou insira no canvas.
          </p>
        </div>
        <div className="rounded-full border border-slate-200 bg-white px-2 py-1 text-xs text-slate-600">
          {visibleItems.length} / {items.length} item(ns)
        </div>
      </div>

      <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white px-3 py-3">
          <div className="text-[11px] uppercase tracking-wide text-slate-500">Marketplace real</div>
          <div className="mt-1 text-lg font-semibold text-slate-900">
            {visibleItems.filter((item) => !item.placeholder).length}
          </div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white px-3 py-3">
          <div className="text-[11px] uppercase tracking-wide text-slate-500">ABNT visivel</div>
          <div className="mt-1 text-lg font-semibold text-slate-900">
            {visibleItems.filter((item) => (item.abnt_norms_applicable ?? []).length > 0).length}
          </div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white px-3 py-3">
          <div className="text-[11px] uppercase tracking-wide text-slate-500">Com preview</div>
          <div className="mt-1 text-lg font-semibold text-slate-900">
            {visibleItems.filter((item) => Boolean(item.preview_asset || item.thumbnail)).length}
          </div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white px-3 py-3">
          <div className="text-[11px] uppercase tracking-wide text-slate-500">Proveniência clara</div>
          <div className="mt-1 text-lg font-semibold text-slate-900">
            {visibleItems.filter((item) => provenanceScore(item) >= 3).length}
          </div>
        </div>
      </div>

      {disciplineFallbackActive ? (
        <div className="rounded-xl border border-amber-200 bg-amber-50 px-3 py-3 text-xs text-amber-800">
          Nao ha registry dedicado para a disciplina <span className="font-semibold">{catalogState.filters.discipline}</span> no catalogo atual.
          O browser mostra o registry compartilhado sem ocultar essa lacuna.
        </div>
      ) : null}

      {contextSummary ? (
        <div className="rounded-xl border border-sky-200 bg-[linear-gradient(135deg,rgba(239,246,255,0.95)_0%,rgba(255,255,255,0.98)_100%)] p-3">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <div className="text-[11px] font-medium uppercase tracking-wide text-sky-700">{contextSummary.title}</div>
              <div className="mt-1 text-sm text-slate-700">{contextSummary.detail}</div>
            </div>
            <div className="rounded-full border border-sky-200 bg-white px-2 py-1 text-[11px] text-sky-700">
              {priorityItemIds.length} prioridade(s)
            </div>
          </div>
          {contextSummary.chips?.length ? (
            <div className="mt-3 flex flex-wrap gap-2">
              {contextSummary.chips.map((chip) => (
                <span key={chip} className="rounded-full border border-sky-200 bg-white px-2 py-1 text-[11px] text-sky-700">
                  {chip}
                </span>
              ))}
            </div>
          ) : null}
        </div>
      ) : null}

      <div className="rounded-xl border border-slate-200 bg-white p-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <div className="text-[11px] font-medium uppercase tracking-wide text-slate-500">CatalogState</div>
            <div className="mt-1 text-xs text-slate-500">
              Troque categoria ou familia sem perder o fluxo.
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button type="button" size="sm" variant="outline" onClick={() => dispatchCatalogState({ type: 'backLevel' })}>
              Voltar nivel
            </Button>
            <Button
              type="button"
              size="sm"
              variant="outline"
              onClick={() => {
                dispatchCatalogState({ type: 'clearSelection' })
                onClearSelection?.()
              }}
            >
              Limpar
            </Button>
          </div>
        </div>

        {catalogDerived.breadcrumb.length ? (
          <div className="mt-3 flex flex-wrap gap-2">
            {catalogDerived.breadcrumb.map((entry) => (
              <button
                key={`${entry.level}-${entry.key}`}
                type="button"
                className="rounded-full border border-sky-200 bg-sky-50 px-3 py-1.5 text-xs text-sky-700 transition hover:border-sky-300 hover:bg-white"
                onClick={() => {
                  if (entry.level === 'category') {
                    dispatchCatalogState({ type: 'setCategory', value: entry.key })
                    return
                  }
                  if (entry.level === 'subcategory') {
                    dispatchCatalogState({ type: 'setSubcategory', value: entry.key })
                    return
                  }
                  if (entry.level === 'family') {
                    dispatchCatalogState({ type: 'setFamily', value: entry.key })
                    return
                  }
                  const item = items.find((candidate) => candidate.id === entry.key)
                  if (item) {
                    dispatchCatalogState({ type: 'armItem', item })
                    onSelectItem(item)
                  }
                }}
              >
                {entry.label}
              </button>
            ))}
          </div>
        ) : null}

        <div className="mt-3 flex flex-wrap gap-2">
          <button
            type="button"
            className={`rounded-full border px-3 py-1.5 text-xs ${
              !catalogState.category
                ? 'border-slate-900 bg-slate-900 text-white'
                : 'border-slate-200 bg-slate-50 text-slate-700'
            }`}
            onClick={() => {
              dispatchCatalogState({ type: 'setCategory', value: null })
              onClearSelection?.()
            }}
          >
            Todas as categorias
          </button>
          {categories.slice(0, 10).map((category) => (
            <button
              key={category.key}
              type="button"
              className={`rounded-full border px-3 py-1.5 text-xs ${
                catalogState.category === category.key
                  ? 'border-slate-900 bg-slate-900 text-white'
                  : 'border-slate-200 bg-slate-50 text-slate-700'
              }`}
              onClick={() => {
                dispatchCatalogState({ type: 'setCategory', value: category.key })
                onClearSelection?.()
              }}
            >
              {category.label} | {category.count}
            </button>
          ))}
        </div>

        {catalogState.category && catalogDerived.subcategories.length > 1 ? (
          <div className="mt-3 flex flex-wrap gap-2">
            <button
              type="button"
              className={`rounded-full border px-3 py-1.5 text-xs ${
                !catalogState.subcategory
                  ? 'border-emerald-700 bg-emerald-700 text-white'
                  : 'border-slate-200 bg-slate-50 text-slate-700'
              }`}
              onClick={() => {
                dispatchCatalogState({ type: 'setSubcategory', value: null })
                onClearSelection?.()
              }}
            >
              Todas as subcategorias
            </button>
            {catalogDerived.subcategories.slice(0, 10).map((subcategory) => (
              <button
                key={subcategory.key}
                type="button"
                className={`rounded-full border px-3 py-1.5 text-xs ${
                  catalogState.subcategory === subcategory.key
                    ? 'border-emerald-700 bg-emerald-700 text-white'
                    : 'border-slate-200 bg-slate-50 text-slate-700'
                }`}
                onClick={() => {
                  dispatchCatalogState({ type: 'setSubcategory', value: subcategory.key })
                  onClearSelection?.()
                }}
              >
                {subcategory.label} | {subcategory.count}
              </button>
            ))}
          </div>
        ) : null}
      </div>

      <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-4">
        <div className="rounded-xl border border-slate-200 bg-white px-3 py-3">
          <div className="text-[11px] uppercase tracking-wide text-slate-500">Familias BIM</div>
          <div className="mt-1 text-lg font-semibold text-slate-900">{catalogCoverage.families}</div>
          <div className="mt-1 text-xs text-slate-500">{catalogCoverage.categories} categorias visiveis</div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white px-3 py-3">
          <div className="text-[11px] uppercase tracking-wide text-slate-500">Classificacao</div>
          <div className="mt-1 text-lg font-semibold text-slate-900">
            IFC {catalogCoverage.ifc} | LOD {catalogCoverage.lod}
          </div>
          <div className="mt-1 text-xs text-slate-500">SINAPI {catalogCoverage.sinapi} | ABNT {catalogCoverage.abnt}</div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white px-3 py-3">
          <div className="text-[11px] uppercase tracking-wide text-slate-500">Registro comercial</div>
          <div className="mt-1 text-lg font-semibold text-slate-900">{catalogCoverage.real} reais</div>
          <div className="mt-1 text-xs text-slate-500">
            custo {catalogCoverage.cost} | fabricante {catalogCoverage.manufacturers}
          </div>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white px-3 py-3">
          <div className="text-[11px] uppercase tracking-wide text-slate-500">Cobertura por modulo</div>
          <div className="mt-1 text-lg font-semibold text-slate-900">{catalogCoverage.disciplines}</div>
          <div className="mt-1 text-xs text-slate-500">disciplinas no recorte atual</div>
        </div>
      </div>

      {familyGroups.length ? (
        <div className="rounded-xl border border-slate-200 bg-white p-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <div className="text-[11px] font-medium uppercase tracking-wide text-slate-500">Family Browser</div>
              <div className="mt-1 text-xs text-slate-500">
                Clique para focar a familia e navegar pelos tipos reais do registry.
              </div>
            </div>
          </div>
          <div className="mt-2 flex flex-wrap gap-2">
            {familyGroups.map((family) => (
              <button
                key={family.key}
                type="button"
                className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs text-slate-700 transition hover:border-slate-300 hover:bg-white"
                onClick={() => {
                  dispatchCatalogState({ type: 'setFamily', value: family.key })
                  const sampleItem = items.find((item) => item.id === family.sampleItemId)
                  if (sampleItem) {
                    dispatchCatalogState({ type: 'armItem', item: sampleItem })
                    onSelectItem(sampleItem)
                  }
                }}
              >
                {family.label} | {family.count}
                {family.categoryLabel ? ` | ${family.categoryLabel}` : ''}
              </button>
            ))}
          </div>
        </div>
      ) : null}

      {disciplineGroups.length ? (
        <div className="flex flex-wrap gap-2">
          {disciplineGroups.map(([discipline, count]) => (
            <span
              key={discipline}
              className="rounded-full border border-slate-200 bg-white px-2 py-1 text-[11px] text-slate-600"
            >
              {discipline} | {count}
            </span>
          ))}
        </div>
      ) : null}

      {favoriteItems.length ? (
        <div className="rounded-xl border border-slate-200 bg-white p-3">
          <div className="text-[11px] font-medium uppercase tracking-wide text-slate-500">Favoritos</div>
          <div className="mt-2 flex flex-wrap gap-2">
            {favoriteItems.map((item) => (
              <button
                key={`favorite-${item.id}`}
                type="button"
                className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs text-slate-700 transition hover:border-slate-300 hover:bg-white"
                onClick={() => {
                  dispatchCatalogState({ type: 'armItem', item })
                  onSelectItem(item)
                }}
              >
                {item.name}
              </button>
            ))}
          </div>
        </div>
      ) : null}

      {recentItems.length ? (
        <div className="rounded-xl border border-slate-200 bg-white p-3">
          <div className="text-[11px] font-medium uppercase tracking-wide text-slate-500">Recentes</div>
          <div className="mt-2 flex flex-wrap gap-2">
            {recentItems.map((item) => (
              <button
                key={`recent-${item.id}`}
                type="button"
                className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs text-slate-700 transition hover:border-slate-300 hover:bg-white"
                onClick={() => {
                  dispatchCatalogState({ type: 'armItem', item })
                  onSelectItem(item)
                }}
              >
                {item.name}
              </button>
            ))}
          </div>
        </div>
      ) : null}

      <Input
        value={catalogState.search}
        placeholder="Buscar item do catalogo"
        data-testid="catalog-search-input"
        onChange={(event) => {
          const nextValue = event.target.value
          dispatchCatalogState({ type: 'setSearch', value: nextValue })
          onQueryChange(nextValue)
        }}
      />

      <div className="grid gap-2 md:grid-cols-2">
        <label className="space-y-1">
          <span className="text-[11px] font-medium uppercase tracking-wide text-slate-500">Disciplina</span>
          <select
            value={catalogState.filters.discipline}
            onChange={(event) =>
              dispatchCatalogState({ type: 'setFilter', key: 'discipline', value: event.target.value })
            }
            className="w-full rounded-md border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 shadow-sm outline-none transition focus:border-slate-400"
          >
            <option value="all">Todas</option>
            {disciplines.map((discipline) => (
              <option key={discipline} value={discipline}>
                {discipline}
              </option>
            ))}
          </select>
        </label>
        <label className="space-y-1">
          <span className="text-[11px] font-medium uppercase tracking-wide text-slate-500">Categoria</span>
          <select
            value={catalogState.category ?? 'all'}
            onChange={(event) => {
              dispatchCatalogState({
                type: 'setCategory',
                value: event.target.value === 'all' ? null : event.target.value,
              })
              onClearSelection?.()
            }}
            className="w-full rounded-md border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 shadow-sm outline-none transition focus:border-slate-400"
          >
            <option value="all">Todas</option>
            {categories.map((category) => (
              <option key={category.key} value={category.key}>
                {category.label}
              </option>
            ))}
          </select>
        </label>
        <label className="space-y-1">
          <span className="text-[11px] font-medium uppercase tracking-wide text-slate-500">Origem</span>
          <select
            value={catalogState.filters.sourceType}
            onChange={(event) =>
              dispatchCatalogState({ type: 'setFilter', key: 'sourceType', value: event.target.value })
            }
            className="w-full rounded-md border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 shadow-sm outline-none transition focus:border-slate-400"
          >
            <option value="all">Todas</option>
            {sourceTypes.map((sourceType) => (
              <option key={sourceType} value={sourceType}>
                {sourceType}
              </option>
            ))}
          </select>
        </label>
        <label className="space-y-1">
          <span className="text-[11px] font-medium uppercase tracking-wide text-slate-500">Ordenacao</span>
          <select
            value={catalogState.filters.sortMode}
            onChange={(event) =>
              dispatchCatalogState({ type: 'setFilter', key: 'sortMode', value: event.target.value })
            }
            className="w-full rounded-md border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 shadow-sm outline-none transition focus:border-slate-400"
          >
            <option value="market">Marketplace</option>
            <option value="name">Nome</option>
            <option value="abnt">ABNT</option>
            <option value="cost">Custo / SINAPI</option>
            <option value="usage">Uso</option>
            <option value="performance">Performance</option>
          </select>
        </label>
        <label className="space-y-1">
          <span className="text-[11px] font-medium uppercase tracking-wide text-slate-500">Materializacao</span>
          <select
            value={catalogState.filters.placeholder}
            onChange={(event) =>
              dispatchCatalogState({ type: 'setFilter', key: 'placeholder', value: event.target.value })
            }
            className="w-full rounded-md border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 shadow-sm outline-none transition focus:border-slate-400"
          >
            <option value="all">Todos</option>
            <option value="real">Somente reais</option>
            <option value="placeholder">Somente placeholder</option>
          </select>
        </label>
        <label className="space-y-1">
          <span className="text-[11px] font-medium uppercase tracking-wide text-slate-500">LOD</span>
          <select
            value={catalogState.filters.lod}
            onChange={(event) =>
              dispatchCatalogState({ type: 'setFilter', key: 'lod', value: event.target.value })
            }
            className="w-full rounded-md border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 shadow-sm outline-none transition focus:border-slate-400"
          >
            <option value="all">Todos</option>
            {lodValues.map((lod) => (
              <option key={lod} value={lod}>
                LOD {lod}
              </option>
            ))}
          </select>
        </label>
        <label className="space-y-1">
          <span className="text-[11px] font-medium uppercase tracking-wide text-slate-500">SINAPI</span>
          <select
            value={catalogState.filters.sinapi}
            onChange={(event) =>
              dispatchCatalogState({ type: 'setFilter', key: 'sinapi', value: event.target.value })
            }
            className="w-full rounded-md border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 shadow-sm outline-none transition focus:border-slate-400"
          >
            <option value="all">Todos</option>
            <option value="bound">Com binding</option>
            <option value="unbound">Sem binding</option>
          </select>
        </label>
      </div>

      {tags.length ? (
        <div className="rounded-xl border border-slate-200 bg-white p-3">
          <div className="text-[11px] font-medium uppercase tracking-wide text-slate-500">Tags rapidas</div>
          <div className="mt-2 flex flex-wrap gap-2">
            <button
              type="button"
              className={`rounded-full border px-3 py-1.5 text-xs font-medium ${
                catalogState.filters.tag === 'all'
                  ? 'border-slate-900 bg-slate-900 text-white'
                  : 'border-slate-200 bg-slate-50 text-slate-700'
              }`}
              onClick={() => dispatchCatalogState({ type: 'setFilter', key: 'tag', value: 'all' })}
            >
              todas
            </button>
            {tags.map((tag) => (
              <button
                key={tag}
                type="button"
                className={`rounded-full border px-3 py-1.5 text-xs font-medium ${
                  catalogState.filters.tag === tag
                    ? 'border-slate-900 bg-slate-900 text-white'
                    : 'border-slate-200 bg-slate-50 text-slate-700'
                }`}
                onClick={() => dispatchCatalogState({ type: 'setFilter', key: 'tag', value: tag })}
              >
                {tag}
              </button>
            ))}
          </div>
        </div>
      ) : null}

      {quickPresets.length ? (
        <div className="rounded-xl border border-slate-200 bg-white p-3">
          <div className="text-[11px] font-medium uppercase tracking-wide text-slate-500">Quick Presets</div>
          <div className="mt-2 flex flex-wrap gap-2">
            {quickPresets.map((preset) => (
              <Button
                key={`${preset.label}-${preset.item.id}`}
                type="button"
                size="sm"
                variant="outline"
                onClick={() => {
                  dispatchCatalogState({ type: 'armItem', item: preset.item })
                  onSelectItem(preset.item)
                  onInsertItem(preset.item)
                }}
              >
                {preset.label}
              </Button>
            ))}
          </div>
        </div>
      ) : null}

      {selectedItem ? (
        <div className="rounded-xl border border-slate-200 bg-white p-3">
          <div className="flex items-start justify-between gap-3">
            <div>
              <div className="text-sm font-semibold text-slate-900">{selectedItem.name}</div>
              <div className="mt-1 text-xs text-slate-500">
                {selectedItem.category} | {selectedItem.source_type} | {selectedItem.version}
              </div>
              {selectedItem.technical_name ? (
                <div className="mt-1 text-xs text-slate-500">Ficha: {selectedItem.technical_name}</div>
              ) : null}
              {selectedItem.manufacturer ? (
                <div className="mt-1 text-xs text-slate-500">Fabricante: {selectedItem.manufacturer}</div>
              ) : null}
              {selectedItem.product_line ? (
                <div className="mt-1 text-xs text-slate-500">Linha: {selectedItem.product_line}</div>
              ) : null}
              {selectedItem.performance_class ? (
                <div className="mt-1 text-xs text-slate-500">Classe: {selectedItem.performance_class}</div>
              ) : null}
              <div className="mt-1 text-xs text-slate-500">Fonte do asset: {assetSource(selectedItem)}</div>
              <div className="mt-1 text-xs text-slate-500">
                Confianca comercial: {commercialConfidenceLabel(selectedItem)} | proveniencia {provenanceScore(selectedItem)}/5
              </div>
            </div>
            <div className="flex flex-col items-end gap-2">
              <span
                className={`rounded-full border px-2 py-1 text-xs font-medium ${
                  selectedItem.placeholder
                    ? 'border-amber-200 bg-amber-50 text-amber-700'
                    : 'border-emerald-200 bg-emerald-50 text-emerald-700'
                }`}
              >
                {selectedItem.placeholder ? 'placeholder' : 'real'}
              </span>
              {onToggleFavorite ? (
                <Button
                  type="button"
                  size="sm"
                  variant={favoriteItemIds.includes(selectedItem.id) ? 'default' : 'outline'}
                  onClick={() => onToggleFavorite(selectedItem)}
                >
                  {favoriteItemIds.includes(selectedItem.id) ? 'Favorito' : 'Favoritar'}
                </Button>
              ) : null}
            </div>
          </div>
          <div className="mt-3 flex flex-wrap gap-2">
            <span className={`rounded-full border px-2 py-1 text-[11px] ${commercialConfidenceClasses(selectedItem)}`}>
              confianca {commercialConfidenceLabel(selectedItem)}
            </span>
            <span className="rounded-full border border-slate-200 bg-white px-2 py-1 text-[11px] text-slate-700">
              provenance {provenanceScore(selectedItem)}/5
            </span>
            {recentItemIds.includes(selectedItem.id) ? (
              <span className="rounded-full border border-sky-200 bg-sky-50 px-2 py-1 text-[11px] text-sky-700">
                ultimo usado
              </span>
            ) : null}
          </div>
          <div className="mt-3 grid gap-2 sm:grid-cols-2">
            <div className="rounded-lg border border-slate-100 bg-slate-50 px-3 py-3 text-sm text-slate-700">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">Registro BIM</div>
              <div className="mt-2 space-y-1">
                <div>familia {familyLabel(selectedItem)}</div>
                <div>tipo {selectedItem.family_type || selectedItem.proxy_type || 'n/a'}</div>
                <div>categoria {selectedItem.category || 'n/a'}</div>
                <div>disciplina {selectedItem.discipline || 'n/a'}</div>
              </div>
            </div>
            <div className="rounded-lg border border-slate-100 bg-slate-50 px-3 py-3 text-sm text-slate-700">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">Classificacao e custo</div>
              <div className="mt-2 space-y-1">
                <div>IFC {selectedItem.ifc_class || 'n/a'}</div>
                <div>SINAPI {selectedItem.sinapi_code || 'n/a'}</div>
                <div>LOD {typeof selectedItem.lod === 'number' ? selectedItem.lod : 'n/a'}</div>
                <div>
                  custo {selectedItem.cost_composition?.code || selectedItem.cost_composition?.composition_code || 'n/a'}
                </div>
              </div>
            </div>
          </div>
          {selectedFamilyItems.length > 1 ? (
            <div className="mt-3 rounded-lg border border-slate-100 bg-slate-50 px-3 py-3">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">Tipos da mesma familia</div>
              <div className="mt-2 flex flex-wrap gap-2">
                {selectedFamilyItems.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    className={`rounded-full border px-3 py-1.5 text-xs ${
                      selectedItem.id === item.id
                        ? 'border-slate-900 bg-slate-900 text-white'
                        : 'border-slate-200 bg-white text-slate-700'
                    }`}
                    onClick={() => {
                      dispatchCatalogState({ type: 'armItem', item })
                      onSelectItem(item)
                    }}
                  >
                    {item.name || familyDisplayLabel(item)}
                  </button>
                ))}
              </div>
            </div>
          ) : null}
          <div className="mt-3 grid gap-2 sm:grid-cols-2">
            {Object.entries(selectedItem.default_parameters ?? {})
              .slice(0, 6)
              .map(([key, value]) => (
                <div key={key} className="rounded-lg border border-slate-100 bg-slate-50 px-3 py-2">
                  <div className="text-[11px] uppercase tracking-wide text-slate-500">{key}</div>
                  <div className="mt-1 text-sm text-slate-700">
                    {Array.isArray(value) ? value.join(', ') : String(value)}
                  </div>
                </div>
              ))}
          </div>
          {selectedItem.description ? (
            <div className="mt-3 rounded-lg border border-slate-100 bg-slate-50 px-3 py-2 text-sm text-slate-600">
              {selectedItem.description}
            </div>
          ) : null}
          {selectedItem.material_profile ? (
            <div className="mt-3 rounded-lg border border-slate-100 bg-slate-50 px-3 py-2 text-sm text-slate-600">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">Material Profile</div>
              <div className="mt-1">
                {selectedItem.material_profile.label || selectedItem.material_profile.material_id || 'Material tecnico'}
                {selectedItem.material_profile.finish ? ` | ${selectedItem.material_profile.finish}` : ''}
              </div>
              {selectedItem.material_profile.texture_set?.preview ? (
                <div className="mt-1 text-xs text-slate-500">
                  Preview: {selectedItem.material_profile.texture_set.preview}
                </div>
              ) : null}
            </div>
          ) : null}
          {selectedItem.maintenance_data && Object.keys(selectedItem.maintenance_data).length ? (
            <div className="mt-3 rounded-lg border border-slate-100 bg-slate-50 px-3 py-2 text-sm text-slate-600">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">Maintenance</div>
              <div className="mt-1">{technicalEntries(selectedItem.maintenance_data as Record<string, unknown>).map((entry) => entry[1]).join(' | ')}</div>
            </div>
          ) : null}
          {profileAvailability(selectedItem).length ? (
            <div className="mt-3 rounded-lg border border-slate-100 bg-slate-50 px-3 py-2 text-sm text-slate-600">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">Perfis 3D</div>
              <div className="mt-2 flex flex-wrap gap-2">
                {profileAvailability(selectedItem).map((profile) => (
                  <span key={profile} className="rounded-full border border-slate-200 bg-white px-2 py-1 text-xs text-slate-600">
                    {profile}
                  </span>
                ))}
              </div>
            </div>
          ) : null}
          {technicalEntries(selectedItem.dimensions ?? null).length ? (
            <div className="mt-3 grid gap-2 sm:grid-cols-2">
              {technicalEntries(selectedItem.dimensions ?? null).map(([key, value]) => (
                <div key={key} className="rounded-lg border border-slate-100 bg-slate-50 px-3 py-2">
                  <div className="text-[11px] uppercase tracking-wide text-slate-500">{key}</div>
                  <div className="mt-1 text-sm text-slate-700">{value}</div>
                </div>
              ))}
            </div>
          ) : null}
          {technicalEntries(selectedItem.performance_fields ?? null).length ? (
            <div className="mt-3 grid gap-2 sm:grid-cols-2">
              {technicalEntries(selectedItem.performance_fields ?? null).map(([key, value]) => (
                <div key={key} className="rounded-lg border border-slate-100 bg-slate-50 px-3 py-2">
                  <div className="text-[11px] uppercase tracking-wide text-slate-500">{key}</div>
                  <div className="mt-1 text-sm text-slate-700">{value}</div>
                </div>
              ))}
            </div>
          ) : null}
          {selectedItem.abnt_norms_applicable?.length ? (
            <div className="mt-3 rounded-lg border border-slate-100 bg-slate-50 px-3 py-2">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">Normas ABNT</div>
              <div className="mt-2 flex flex-wrap gap-2">
                {selectedItem.abnt_norms_applicable.slice(0, 6).map((norm) => (
                  <span key={norm} className="rounded-full border border-slate-200 bg-white px-2 py-1 text-xs text-slate-600">
                    {norm}
                  </span>
                ))}
              </div>
            </div>
          ) : null}
          {selectedItemAbntRules.length ? (
            <div className="mt-3 rounded-lg border border-slate-100 bg-slate-50 px-3 py-2">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">ABNT por modulo</div>
              <div className="mt-2 space-y-2">
                {selectedItemAbntRules.map((rule: any) => (
                  <div key={`${String(rule.norm)}_${String(rule.rule)}`} className="rounded-md border border-slate-200 bg-white px-3 py-2 text-xs text-slate-600">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-medium text-slate-900">{String(rule.norm)}</span>
                      <span
                        className={`rounded-full border px-2 py-1 ${
                          String(rule.severity).toLowerCase() === 'high'
                            ? 'border-rose-200 bg-rose-50 text-rose-700'
                            : 'border-amber-200 bg-amber-50 text-amber-700'
                        }`}
                      >
                        {String(rule.severity)}
                      </span>
                    </div>
                    <div className="mt-1">{String(rule.rule)}</div>
                    <div className="mt-1 text-slate-500">{String(rule.suggestion_text || rule.suggestion || '')}</div>
                    {Array.isArray(rule.affected_elements) && rule.affected_elements.length ? (
                      <div className="mt-1 text-slate-500">Elementos: {rule.affected_elements.join(', ')}</div>
                    ) : null}
                    {(rule.impact_on_cost || rule.impact_on_documentation) ? (
                      <div className="mt-1 text-slate-500">
                        Custo: {String(rule.impact_on_cost || 'n/a')} | Documentacao: {String(rule.impact_on_documentation || 'n/a')}
                      </div>
                    ) : null}
                  </div>
                ))}
              </div>
            </div>
          ) : null}
          {selectedItem.cost_composition?.code ? (
            <div className="mt-3 rounded-lg border border-slate-100 bg-slate-50 px-3 py-2 text-xs text-slate-600">
              Custo: {selectedItem.cost_composition.code}
              {selectedItem.cost_composition.composition_code ? ` | composicao ${selectedItem.cost_composition.composition_code}` : ''}
              {' | '}unidade {selectedItem.cost_composition.unit || 'n/a'}
              {' | '}metodo {selectedItem.cost_composition.quantity_method || 'n/a'}
              {selectedItem.cost_composition.confidence ? ` | confianca ${selectedItem.cost_composition.confidence}` : ''}
            </div>
          ) : null}
          {templateChildCount(selectedItem) ? (
            <div className="mt-3 text-xs text-slate-500">
              Template inteligente com {templateChildCount(selectedItem)} bloco(s) relacionado(s).
            </div>
          ) : null}
          {typeof selectedItem.default_parameters?.material_preset === 'string' ? (
            <div className="mt-2 text-xs text-slate-500">
              Material preset: {String(selectedItem.default_parameters.material_preset)}
            </div>
          ) : null}
          {selectedItem.preview_asset ? (
            <div className="mt-3 text-xs text-slate-500">Preview asset: {selectedItem.preview_asset}</div>
          ) : null}
          {selectedItem.thumbnail ? (
            <div className="mt-1 text-xs text-slate-500">Thumbnail: {selectedItem.thumbnail}</div>
          ) : null}
          {selectedItem.technical_spec_path ? (
            <div className="mt-1 text-xs text-slate-500">Spec path: {selectedItem.technical_spec_path}</div>
          ) : null}
          <div className="mt-3 flex flex-wrap gap-2">
            {selectedItem.marketplace_ready ? (
              <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2 py-1 text-[11px] text-emerald-700">
                marketplace pronto
              </span>
            ) : null}
            {selectedItem.family_id ? (
              <span className="rounded-full border border-slate-200 bg-slate-100 px-2 py-1 text-[11px] text-slate-700">
                family {selectedItem.family_id}
              </span>
            ) : null}
            {selectedItem.sinapi_code ? (
              <span className="rounded-full border border-sky-200 bg-sky-50 px-2 py-1 text-[11px] text-sky-700">
                SINAPI {selectedItem.sinapi_code}
              </span>
            ) : null}
            {typeof selectedItem.lod === 'number' ? (
              <span className="rounded-full border border-blue-200 bg-blue-50 px-2 py-1 text-[11px] text-blue-700">
                LOD {selectedItem.lod}
              </span>
            ) : null}
            {selectedItem.ifc_class ? (
              <span className="rounded-full border border-violet-200 bg-violet-50 px-2 py-1 text-[11px] text-violet-700">
                IFC {selectedItem.ifc_class}
              </span>
            ) : null}
            {selectedItem.ifc_compatible ? (
              <span className="rounded-full border border-slate-200 bg-slate-100 px-2 py-1 text-[11px] text-slate-700">
                compativel IFC
              </span>
            ) : null}
            {selectedItem.material_profile?.label ? (
              <span className="rounded-full border border-amber-200 bg-amber-50 px-2 py-1 text-[11px] text-amber-700">
                material {selectedItem.material_profile.label}
              </span>
            ) : null}
            <span className="rounded-full border border-slate-200 bg-slate-100 px-2 py-1 text-[11px] text-slate-700">
              source {assetSource(selectedItem)}
            </span>
            {(selectedItem.abnt_norms_applicable ?? []).slice(0, 4).map((norm) => (
              <span key={norm} className="rounded-full border border-slate-200 bg-slate-100 px-2 py-1 text-[11px] text-slate-700">
                {norm}
              </span>
            ))}
            {(selectedItem.rules_applicable ?? []).slice(0, 3).map((rule) => (
              <span key={rule} className="rounded-full border border-rose-200 bg-rose-50 px-2 py-1 text-[11px] text-rose-700">
                {rule}
              </span>
            ))}
          </div>
        </div>
      ) : null}

      {loading ? (
        <p className="text-sm text-slate-500">Carregando catalogo...</p>
      ) : !visibleItems.length ? (
        <p className="text-sm text-slate-500">Nenhum item disponivel para os filtros atuais.</p>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-3">
          {sortedVisibleItems.map((item) => (
            <CatalogItemCard
              key={item.id}
              item={item}
              isSelected={selectedItemId === item.id}
              isFavorite={favoriteItemIds.includes(item.id)}
              onSelect={(selected) => {
                dispatchCatalogState({ type: 'armItem', item: selected })
                onSelectItem(selected)
              }}
              onInsert={(selected) => {
                dispatchCatalogState({ type: 'armItem', item: selected })
                onInsertItem(selected)
              }}
              onToggleFavorite={onToggleFavorite}
              onDragStart={(event) => {
                event.dataTransfer.effectAllowed = 'copy'
                event.dataTransfer.setData('application/aurion-catalog-item', item.id)
              }}
            />
          ))}
        </div>
      )}
    </div>
  )
}
