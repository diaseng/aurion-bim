import type { APIResponse } from '@/types'
import { apiClient } from './client'

export interface SolarPanel {
  id: string
  type: string
  power_watts: number
  efficiency: number
  dimensions: {
    width: number
    height: number
    thickness: number
  }
  tilt_angle: number
  azimuth_angle: number
  position: {
    x: number
    y: number
    z: number
  }
  string_id?: string | null
  row_index?: number | null
  column_index?: number | null
  roof_face_id?: string | null
  support_profile?: string | null
  alignment_source?: string | null
}

export interface SolarInverter {
  id: string
  type: string
  power_rating_kw: number
  efficiency: number
  mppt_channels: number
  group_id?: string | null
  input_string_ids?: string[]
  position?: {
    x: number
    y: number
    z: number
  }
}

export interface SolarSystem {
  id: string
  name: string
  panels: SolarPanel[]
  inverters: SolarInverter[]
  total_capacity_kw: number
  roof_area_m2: number
  estimated_generation_kwh_year: number
  created_at: string
  alignment_context?: Record<string, unknown>
  cost_link?: Record<string, unknown>
  topology_notes?: string[]
  topology_summary?: {
    string_count: number
    inverter_group_count: number
    panel_count: number
  }
}

export interface SolarSystemsResponse {
  solar_systems: SolarSystem[]
}

export interface SolarEfficiencyResponse {
  system_id: string
  overall_efficiency: number
  base_panel_efficiency: number
  location_factor: number
  tilt_factor: number
  azimuth_factor: number
  alignment_source?: string
  string_count?: number
  inverter_group_count?: number
}

export interface SolarGenerationResponse {
  system_id: string
  annual_generation_kwh: number
  monthly_generation_kwh: number
  capacity_factor: number
  simulation_parameters: Record<string, unknown>
  string_count?: number
  inverter_group_count?: number
  saturno_scope?: string
}

export interface SolarTopologyString {
  string_id: string
  panel_ids: string[]
  panel_count: number
  dc_capacity_kw: number
  avg_tilt_deg: number
  avg_azimuth_deg: number
  roof_face_id: string
}

export interface SolarInverterGroup {
  group_id: string
  inverter_ids: string[]
  string_ids: string[]
  dc_capacity_kw: number
  ac_capacity_kw: number
  dc_ac_ratio: number | null
  mppt_channels: number
}

export interface SolarTopologyResponse {
  system_id: string
  strings: SolarTopologyString[]
  inverter_groups: SolarInverterGroup[]
  alignment: Record<string, unknown>
  cost_link: Record<string, unknown>
}

export const apoloAPI = {
  async listSystems(): Promise<APIResponse<SolarSystemsResponse>> {
    return apiClient.get<SolarSystemsResponse>('/solar-systems')
  },

  async createSystem(system: SolarSystem): Promise<APIResponse<{ message: string; system: SolarSystem }>> {
    return apiClient.post<{ message: string; system: SolarSystem }>('/solar-systems', system)
  },

  async getSystem(systemId: string): Promise<APIResponse<SolarSystem>> {
    return apiClient.get<SolarSystem>(`/solar-systems/${encodeURIComponent(systemId)}`)
  },

  async updateSystem(
    systemId: string,
    payload: Record<string, unknown>
  ): Promise<APIResponse<{ message: string; system: SolarSystem }>> {
    return apiClient.put<{ message: string; system: SolarSystem }>(
      `/solar-systems/${encodeURIComponent(systemId)}`,
      payload
    )
  },

  async listPanels(systemId: string): Promise<APIResponse<{ panels: SolarPanel[] }>> {
    return apiClient.get<{ panels: SolarPanel[] }>(`/solar-systems/${encodeURIComponent(systemId)}/panels`)
  },

  async addPanel(
    systemId: string,
    panel: SolarPanel
  ): Promise<APIResponse<{ message: string; panel: SolarPanel }>> {
    return apiClient.post<{ message: string; panel: SolarPanel }>(
      `/solar-systems/${encodeURIComponent(systemId)}/panels`,
      panel
    )
  },

  async listInverters(systemId: string): Promise<APIResponse<{ inverters: SolarInverter[] }>> {
    return apiClient.get<{ inverters: SolarInverter[] }>(
      `/solar-systems/${encodeURIComponent(systemId)}/inverters`
    )
  },

  async addInverter(
    systemId: string,
    inverter: SolarInverter
  ): Promise<APIResponse<{ message: string; inverter: SolarInverter }>> {
    return apiClient.post<{ message: string; inverter: SolarInverter }>(
      `/solar-systems/${encodeURIComponent(systemId)}/inverters`,
      inverter
    )
  },

  async calculateEfficiency(
    systemId: string,
    payload: Record<string, unknown>
  ): Promise<APIResponse<SolarEfficiencyResponse>> {
    return apiClient.post<SolarEfficiencyResponse>(
      `/solar-systems/${encodeURIComponent(systemId)}/calculate-efficiency`,
      payload
    )
  },

  async getTopology(systemId: string): Promise<APIResponse<SolarTopologyResponse>> {
    return apiClient.get<SolarTopologyResponse>(`/solar-systems/${encodeURIComponent(systemId)}/topology`)
  },

  async simulateGeneration(
    systemId: string,
    payload: Record<string, unknown>
  ): Promise<APIResponse<SolarGenerationResponse>> {
    return apiClient.post<SolarGenerationResponse>(
      `/solar-systems/${encodeURIComponent(systemId)}/simulate-generation`,
      payload
    )
  },
}
