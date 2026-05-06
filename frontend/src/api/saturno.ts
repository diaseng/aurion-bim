import { apiClient } from '@/api/client'
import type { APIResponse, BudgetResponse } from '@/types'

export interface SINAPISearchResponse {
  ok: boolean
  ts: string
  query: string
  month: string
  uf: string
  count: number
  items: Array<Record<string, unknown>>
}

export interface SINAPIItemResponse {
  ok: boolean
  ts: string
  code: string
  month: string
  uf: string
  item: Record<string, unknown> | null
}

export interface SINAPIPriceResponse {
  ok: boolean
  ts: string
  code: string
  month: string
  uf: string
  price?: number | null
  description?: string
  found?: boolean
  source?: string
}

export interface CompositionSearchResponse {
  ok: boolean
  ts: string
  query: string
  month: string
  count: number
  items: Array<Record<string, unknown>>
}

export interface CompositionDetailResponse {
  ok: boolean
  ts: string
  composition_code: string
  month: string
  uf: string
  description?: string
  unit?: string
  total_cost_per_unit: number
  items: Array<Record<string, unknown>>
  missing_items: string[]
  notes: string[]
}

export interface CompositionComputeResponse {
  ok: boolean
  ts: string
  month: string
  uf: string
  composition_code: string
  unit_cost: number
  quantity: number
  total_cost_per_unit: number
  items: Array<Record<string, unknown>>
  missing_items: string[]
  notes: string[]
}

export interface SaturnoDisciplinePublishResult {
  success: boolean
  project_id: string
  revision_id: string
  discipline: string
  merged_elements: number
  errors: string[]
}

export interface SaturnoDisciplineLoadResult {
  project_id: string
  revision_id: string
  discipline: string
  central_model: Record<string, unknown>
  discipline_elements: Array<Record<string, unknown>>
  last_delta?: Record<string, unknown> | null
}

export const saturnoAPI = {
  async health(): Promise<APIResponse<any>> {
    return apiClient.get('/saturno/health')
  },

  async capabilities(): Promise<APIResponse<any>> {
    return apiClient.get('/saturno/capabilities')
  },

  async budgetFromVesta(payload: Record<string, unknown>): Promise<APIResponse<BudgetResponse>> {
    return apiClient.post<BudgetResponse>('/saturno/budget/from_vesta', payload)
  },

  async budgetFromScene(payload: Record<string, unknown>): Promise<APIResponse<BudgetResponse>> {
    return apiClient.post<BudgetResponse>('/saturno/budget/from_scene', payload)
  },

  async searchSINAPI(
    query: string,
    month: string,
    uf: string,
    limit = 20
  ): Promise<APIResponse<SINAPISearchResponse>> {
    const params = new URLSearchParams({
      q: query,
      month,
      uf,
      limit: String(limit),
    })
    return apiClient.get<SINAPISearchResponse>(`/saturno/sinapi/search?${params.toString()}`)
  },

  async getSINAPIItem(code: string, month: string, uf: string): Promise<APIResponse<SINAPIItemResponse>> {
    const params = new URLSearchParams({ month, uf })
    return apiClient.get<SINAPIItemResponse>(`/saturno/sinapi/item/${encodeURIComponent(code)}?${params.toString()}`)
  },

  async getSINAPIPrice(code: string, month: string, uf: string): Promise<APIResponse<SINAPIPriceResponse>> {
    const params = new URLSearchParams({ code, month, uf })
    return apiClient.get<SINAPIPriceResponse>(`/saturno/sinapi/price?${params.toString()}`)
  },

  async searchCompositions(
    query: string,
    month: string,
    limit = 20
  ): Promise<APIResponse<CompositionSearchResponse>> {
    const params = new URLSearchParams({
      q: query,
      month,
      limit: String(limit),
    })
    return apiClient.get<CompositionSearchResponse>(`/saturno/sinapi/compositions/search?${params.toString()}`)
  },

  async getCompositionDetail(
    compositionCode: string,
    month: string,
    uf: string
  ): Promise<APIResponse<CompositionDetailResponse>> {
    const params = new URLSearchParams({ month, uf })
    return apiClient.get<CompositionDetailResponse>(
      `/saturno/sinapi/compositions/${encodeURIComponent(compositionCode)}?${params.toString()}`
    )
  },

  async computeCompositionCost(
    compositionCode: string,
    month: string,
    uf: string,
    quantity = 1
  ): Promise<APIResponse<CompositionComputeResponse>> {
    return apiClient.post<CompositionComputeResponse>('/saturno/cost/compute', {
      composition_code: compositionCode,
      month,
      uf,
      quantity,
    })
  },

  async publishProject(projectId: string): Promise<APIResponse<SaturnoDisciplinePublishResult>> {
    return apiClient.post<SaturnoDisciplinePublishResult>(`/saturno/projects/${projectId}/publish`)
  },

  async loadProject(projectId: string): Promise<APIResponse<SaturnoDisciplineLoadResult>> {
    return apiClient.post<SaturnoDisciplineLoadResult>(`/saturno/projects/${projectId}/load`)
  },
}

export const saturnoAPIMock = saturnoAPI
