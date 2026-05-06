/* @vitest-environment jsdom */
import { beforeEach, describe, expect, it } from 'vitest'
import type { CatalogItem } from '@/api/catalog'
import {
  loadCatalogExperienceState,
  rememberCatalogInsertion,
  rememberCatalogSelection,
  resolveCatalogContextSummary,
  toggleCatalogFavoriteItem,
} from './catalogExperience'

function createCatalogItem(overrides: Partial<CatalogItem>): CatalogItem {
  return {
    id: overrides.id || 'item-1',
    item_id: overrides.item_id || overrides.id || 'item-1',
    name: overrides.name || 'Item',
    category: overrides.category || 'generic',
    discipline: overrides.discipline || 'electrical',
    family_type: overrides.family_type || 'generic',
    version: overrides.version || 'v1',
    proxy_type: overrides.proxy_type || 'generic',
    default_parameters: overrides.default_parameters || {},
    asset_representations: overrides.asset_representations || {},
    tags: overrides.tags || [],
    source_type: overrides.source_type || 'native',
    placeholder: overrides.placeholder ?? false,
    generation_metadata: overrides.generation_metadata || {},
    preview_asset: overrides.preview_asset ?? null,
    description: overrides.description ?? null,
    thumbnail: overrides.thumbnail ?? null,
    family_id: overrides.family_id ?? null,
    catalog_item_id: overrides.catalog_item_id ?? null,
    lod: overrides.lod ?? null,
    ifc_class: overrides.ifc_class ?? null,
    ifc_properties: overrides.ifc_properties,
    sinapi_code: overrides.sinapi_code ?? null,
    cost_composition: overrides.cost_composition ?? null,
    material_profile: overrides.material_profile ?? null,
    geometry_ref: overrides.geometry_ref ?? null,
    ifc_compatible: overrides.ifc_compatible,
    marketplace_ready: overrides.marketplace_ready,
    manufacturer: overrides.manufacturer ?? null,
    product_line: overrides.product_line ?? null,
    performance_class: overrides.performance_class ?? null,
    maintenance_data: overrides.maintenance_data ?? null,
    technical_name: overrides.technical_name ?? null,
    technical_spec_path: overrides.technical_spec_path ?? null,
    dimensions: overrides.dimensions ?? null,
    performance_fields: overrides.performance_fields ?? null,
    rules_applicable: overrides.rules_applicable,
    abnt_norms_applicable: overrides.abnt_norms_applicable,
  }
}

describe('catalogExperience', () => {
  beforeEach(() => {
    window.localStorage.clear()
  })

  it('persists selection, recents, and favorites without duplication', () => {
    let state = loadCatalogExperienceState()

    state = rememberCatalogSelection(state, 'jupiter', 'electrical-panel-main')
    state = rememberCatalogInsertion(state, 'jupiter', 'electrical-panel-main')
    state = rememberCatalogInsertion(state, 'jupiter', 'electrical-panel-main')
    state = rememberCatalogInsertion(state, 'jupiter', 'electrical-outlet-basic')
    state = toggleCatalogFavoriteItem(state, 'electrical-panel-main')
    state = toggleCatalogFavoriteItem(state, 'electrical-panel-main')
    state = toggleCatalogFavoriteItem(state, 'electrical-panel-main')

    expect(state.lastSelectedByModule.jupiter).toBe('electrical-outlet-basic')
    expect(state.lastSelectedByModule.electrical).toBe('electrical-outlet-basic')
    expect(state.recentItemIds).toEqual(['electrical-outlet-basic', 'electrical-panel-main'])
    expect(state.favoriteItemIds).toEqual(['electrical-panel-main'])
  })

  it('prioritizes context-compatible catalog items', () => {
    const items = [
      createCatalogItem({
        id: 'electrical-panel-main',
        name: 'Quadro principal',
        category: 'panel',
        discipline: 'electrical',
        family_type: 'panel',
      }),
      createCatalogItem({
        id: 'hydraulic-pump-main',
        name: 'Bomba pressurizadora',
        category: 'pump',
        discipline: 'hydraulic',
        family_type: 'pump',
      }),
      createCatalogItem({
        id: 'electrical-conduit-basic',
        name: 'Eletroduto 25 mm',
        category: 'conduit',
        discipline: 'electrical',
        family_type: 'conduit',
      }),
    ]

    const summary = resolveCatalogContextSummary({
      items,
      moduleId: 'jupiter',
      viewKind: 'floor_plan',
      workflowMode: 'electrical',
      selectedElementType: 'panel',
      activeResourceKey: 'circuits',
    })

    expect(summary.title).toContain('Filtro contextual')
    expect(summary.detail).toContain('electrical')
    expect(summary.priorityItemIds[0]).toBe('electrical-panel-main')
    expect(summary.priorityItemIds).toContain('electrical-conduit-basic')
    expect(summary.priorityItemIds).not.toContain('hydraulic-pump-main')
  })
})
