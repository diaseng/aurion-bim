import type { APIResponse } from '@/types'
import { apiClient } from './client'

export interface UrbanCityModel {
  project_id: string
  geometry?: {
    plots?: Array<Record<string, unknown>>
    buildings?: Array<Record<string, unknown>>
    site_area?: number
  }
  metadata?: Record<string, unknown>
  plots?: Array<Record<string, unknown>>
  buildings?: Array<Record<string, unknown>>
}

export interface UrbanCityModelResponse {
  status: string
  city_model: UrbanCityModel
  warnings: string[]
}

export interface UrbanMetricsResponse {
  density: number
  floor_area_ratio: number
  open_space_ratio: number
}

export interface UrbanEnergyDistrictResponse {
  energy_demand: number
  peak_load: number
  warnings: string[]
}

export const urbanAPI = {
  async getCityModel(projectId: string): Promise<APIResponse<UrbanCityModelResponse>> {
    const suffix = `?project_id=${encodeURIComponent(projectId)}`
    return apiClient.get<UrbanCityModelResponse>(`/simulation/city-model${suffix}`)
  },

  async computeUrbanMetrics(
    projectId: string,
    cityModel: Record<string, unknown>
  ): Promise<APIResponse<UrbanMetricsResponse>> {
    return apiClient.post<UrbanMetricsResponse>('/simulation/urban-metrics', {
      project_id: projectId,
      city_model: cityModel,
    })
  },

  async computeEnergyDistrict(
    projectId: string,
    buildings: unknown[]
  ): Promise<APIResponse<UrbanEnergyDistrictResponse>> {
    return apiClient.post<UrbanEnergyDistrictResponse>('/simulation/energy-district', {
      project_id: projectId,
      buildings,
    })
  },
}
