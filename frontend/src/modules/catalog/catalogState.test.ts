import { describe, expect, it } from 'vitest'
import type { CatalogItem } from '@/api/catalog'
import {
  catalogFamilyKey,
  catalogStateReducer,
  createCatalogState,
  deriveCatalogState,
} from './catalogState'

function item(overrides: Partial<CatalogItem>): CatalogItem {
  return {
    id: overrides.id ?? 'item',
    item_id: overrides.item_id ?? overrides.id ?? 'item',
    name: overrides.name ?? 'Catalog item',
    category: overrides.category ?? 'door',
    discipline: overrides.discipline ?? 'vesta',
    family_type: overrides.family_type ?? 'door',
    version: overrides.version ?? 'v1',
    proxy_type: overrides.proxy_type ?? overrides.family_type ?? 'door',
    default_parameters: overrides.default_parameters ?? {},
    asset_representations: overrides.asset_representations ?? {},
    preview_asset: overrides.preview_asset ?? null,
    tags: overrides.tags ?? [],
    source_type: overrides.source_type ?? 'native',
    placeholder: overrides.placeholder ?? false,
    generation_metadata: overrides.generation_metadata ?? {},
    family_id: overrides.family_id ?? null,
    ...overrides,
  }
}

describe('CatalogState', () => {
  const items = [
    item({ id: 'door-simple', name: 'Porta simples', category: 'door', family_id: 'door_family' }),
    item({ id: 'door-fire', name: 'Porta corta fogo', category: 'door', family_id: 'door_family', tags: ['fire'] }),
    item({ id: 'window-wide', name: 'Janela ampla', category: 'window', family_id: 'window_family' }),
    item({ id: 'light-led', name: 'Luminaria LED', category: 'light', discipline: 'electrical', family_id: 'light_family' }),
  ]

  it('updates visible items when category changes and clears stale selection', () => {
    const armedState = catalogStateReducer(createCatalogState({ filters: { discipline: 'vesta' } }), {
      type: 'armItem',
      item: items[2],
    })

    const doorState = catalogStateReducer(armedState, { type: 'setCategory', value: 'door' })
    const derived = deriveCatalogState({ items, state: doorState, defaultDiscipline: 'vesta' })

    expect(doorState.item).toBeNull()
    expect(derived.visibleItems.map((entry) => entry.id)).toEqual(['door-fire', 'door-simple'])
    expect(derived.breadcrumb.map((entry) => entry.label)).toEqual(['door'])
  })

  it('focuses a family and keeps breadcrumb navigation reversible', () => {
    const family = catalogFamilyKey(items[0])
    const state = catalogStateReducer(createCatalogState({ filters: { discipline: 'vesta' } }), {
      type: 'setFamily',
      value: family,
    })
    const derived = deriveCatalogState({ items, state, defaultDiscipline: 'vesta' })

    expect(derived.visibleItems.map((entry) => entry.id)).toEqual(['door-fire', 'door-simple'])
    expect(derived.families.some((entry) => entry.key === family)).toBe(true)

    const backed = catalogStateReducer(state, { type: 'backLevel' })
    expect(backed.family).toBeNull()
  })

  it('keeps item, family, category and breadcrumb in one state when arming an item', () => {
    const state = catalogStateReducer(createCatalogState(), { type: 'armItem', item: items[3] })
    const derived = deriveCatalogState({ items, state })

    expect(state.category).toBe('light')
    expect(state.family).toBe('light_family')
    expect(state.item).toBe('light-led')
    expect(derived.selectedItem?.id).toBe('light-led')
    expect(derived.breadcrumb.map((entry) => entry.level)).toEqual(['category', 'subcategory', 'family', 'item'])
  })
})
