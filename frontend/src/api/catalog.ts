import { apiClient } from './client'
import type { APIResponse } from '@/types'

export interface CatalogAssetRepresentations {
  proxy_glb?: string | null
  full_glb?: string | null
  hero_glb?: string | null
  metadata_json?: string | null
}

export interface CatalogCostComposition {
  code?: string | null
  composition_code?: string | null
  unit?: string | null
  quantity_method?: string | null
  source?: string | null
  confidence?: string | null
  fallback_reason?: string | null
}

export interface CatalogMaterialProfile {
  material_id?: string | null
  label?: string | null
  category?: string | null
  palette?: string[]
  finish?: string | null
  base_color?: string | null
  texture_set?: Record<string, string | null | undefined>
  abnt_hints?: string[]
}

export interface CatalogTechnicalDimensions {
  width?: number | string | null
  height?: number | string | null
  depth?: number | string | null
  thickness?: number | string | null
  diameter?: number | string | null
  [key: string]: number | string | null | undefined
}

export interface CatalogPerformanceFields {
  fire_rating?: string | null
  acoustic_rating?: string | null
  thermal_hint?: string | null
  voltage_current?: string | null
  pressure_class?: string | null
  structural_class?: string | null
  [key: string]: unknown
}

export interface CatalogMaintenanceData {
  summary?: string | null
  cycle?: string | null
  notes?: string | null
  [key: string]: unknown
}

export interface CatalogItem {
  id: string
  item_id: string
  name: string
  category: string
  discipline: string
  family_type: string
  version: string
  proxy_type: string
  default_parameters: Record<string, unknown>
  asset_representations: CatalogAssetRepresentations
  preview_asset?: string | null
  tags: string[]
  source_type: string
  source_ref?: string | null
  placeholder: boolean
  generation_metadata: Record<string, unknown>
  description?: string | null
  thumbnail?: string | null
  family_id?: string | null
  catalog_item_id?: string | null
  lod?: number | null
  ifc_class?: string | null
  ifc_properties?: Record<string, unknown>
  sinapi_code?: string | null
  cost_composition?: CatalogCostComposition | null
  material_profile?: CatalogMaterialProfile | null
  geometry_ref?: Record<string, unknown> | null
  ifc_compatible?: boolean
  marketplace_ready?: boolean
  manufacturer?: string | null
  product_line?: string | null
  performance_class?: string | null
  maintenance_data?: CatalogMaintenanceData | null
  technical_name?: string | null
  technical_spec_path?: string | null
  dimensions?: CatalogTechnicalDimensions | null
  performance_fields?: CatalogPerformanceFields | null
  rules_applicable?: string[]
  abnt_norms_applicable?: string[]
}

export interface CatalogListResponse {
  registry_id?: string
  generated_at?: string
  items: CatalogItem[]
  count: number
  discipline?: string | null
  query?: string | null
  category?: string | null
  source_type?: string | null
  family_type?: string | null
  placeholder?: boolean | null
  disciplines?: string[]
  categories?: string[]
  source_types?: string[]
  lod?: number | null
  sinapi_bound?: boolean | null
  lod_values?: number[]
}

export interface CatalogItemResponse {
  registry_id?: string
  generated_at?: string
  item: CatalogItem
}

export interface CatalogListFilters {
  discipline?: string
  query?: string
  category?: string
  sourceType?: string
  familyType?: string
  placeholder?: boolean | 'true' | 'false'
  lod?: number | string
  sinapiBound?: boolean | 'true' | 'false'
}

function withQuery(params: Record<string, string | number | boolean | undefined | null>): string {
  const search = new URLSearchParams()
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') {
      search.set(key, String(value))
    }
  })
  const suffix = search.toString()
  return suffix ? `?${suffix}` : ''
}

export const catalogAPI = {
  listItems(filters: CatalogListFilters = {}): Promise<APIResponse<CatalogListResponse>> {
    return apiClient.get(
      `/catalog/items${withQuery({
        discipline: filters.discipline,
        q: filters.query,
        category: filters.category,
        source_type: filters.sourceType,
        family_type: filters.familyType,
        placeholder: filters.placeholder,
        lod: filters.lod,
        sinapi_bound: filters.sinapiBound,
      })}`
    )
  },

  getMarketplace(filters: CatalogListFilters = {}): Promise<APIResponse<CatalogListResponse>> {
    return apiClient.get(
      `/catalog/marketplace${withQuery({
        discipline: filters.discipline,
        q: filters.query,
        category: filters.category,
        source_type: filters.sourceType,
        family_type: filters.familyType,
        placeholder: filters.placeholder,
        lod: filters.lod,
        sinapi_bound: filters.sinapiBound,
      })}`
    )
  },

  getItem(itemId: string): Promise<APIResponse<CatalogItemResponse>> {
    return apiClient.get(`/catalog/items/${encodeURIComponent(itemId)}`)
  },
}
