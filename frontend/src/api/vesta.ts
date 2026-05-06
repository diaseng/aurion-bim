import { apiClient } from '@/api/client'
import type {
  APIResponse,
  SceneSummary,
  QuantitiesResponse,
  BIMElement
} from '@/types'

export interface LibraryCatalogItem {
  asset_id: string
  discipline: string
  category: string
  display_name: string
  placeholder?: boolean
  profile_urls?: Record<string, string>
  technical_name?: string | null
  manufacturer?: string | null
  ifc_class?: string | null
  sinapi_code?: string | null
  lod?: number | null
  preview_asset?: string | null
  technical_spec_path?: string | null
  generated_with?: string | null
  generation_metadata?: Record<string, unknown> | null
  abnt_norms_applicable?: string[]
  rules_applicable?: string[]
  family_id?: string | null
  family_type?: string | null
  family_kind?: string | null
  default_parameters?: Record<string, unknown> | null
  dimensions?: Record<string, string | number | null | undefined> | null
  material_profile?: Record<string, unknown> | null
  source_type?: string | null
  authoring_ready?: boolean
  cost_composition?: {
    code?: string | null
    composition_code?: string | null
    unit?: string | null
    confidence?: string | null
    quantity_method?: string | null
  } | null
}

export interface LibraryCatalogResponse {
  ok: boolean
  ts: string
  catalog_id: string
  generated_at: string
  safe_mode: boolean
  count: number
  items: LibraryCatalogItem[]
}

export interface LibraryPlacement {
  id: string
  asset_id: string
  discipline: string
  category: string
  profile: string
  project_id?: string
  display_name?: string
  x: number
  y: number
  z: number
  rotation_deg: number
  scale: number
  asset_url?: string
}

export interface VestaMassingPayload {
  project_id?: string
  geometry_ref: Record<string, unknown>
  floors: number
  use_type: string
  system_hints?: {
    structural_grid?: boolean
    electrical?: boolean
    hydraulic?: boolean
    saturno?: boolean
  }
}

export interface VestaDocumentationPayload {
  project_id: string
  revision_id: string
  requested_outputs?: string[]
  project_snapshot?: Record<string, unknown>
}

export interface VestaMassingLifecyclePayload {
  project_id?: string
}

export interface VestaValidatePayload {
  project_id?: string
  selected_wall_id?: string | null
  auto_fix_basic_issues?: boolean
}

export const vestaAPI = {
  // Health and capabilities
  async health(): Promise<APIResponse<any>> {
    return apiClient.get('/vesta/health')
  },

  async capabilities(): Promise<APIResponse<any>> {
    return apiClient.get('/vesta/capabilities')
  },

  // Scene operations
  async getSceneSummary(): Promise<APIResponse<SceneSummary>> {
    return apiClient.get<SceneSummary>('/vesta/scene/summary')
  },

  async getQuantities(): Promise<APIResponse<QuantitiesResponse>> {
    return apiClient.get<QuantitiesResponse>('/vesta/scene/quantities')
  },

  async publishProject(projectId: string): Promise<APIResponse<any>> {
    return apiClient.post(`/vesta/projects/${projectId}/publish`)
  },

  async loadProject(projectId: string): Promise<APIResponse<any>> {
    return apiClient.post(`/vesta/projects/${projectId}/load`)
  },

  async getLibraryCatalog(): Promise<APIResponse<LibraryCatalogResponse>> {
    return apiClient.get<LibraryCatalogResponse>('/vesta/library/catalog')
  },

  async listLibraryPlacements(projectId?: string): Promise<APIResponse<{ items: LibraryPlacement[]; count: number }>> {
    const suffix = projectId ? `?project_id=${encodeURIComponent(projectId)}` : ''
    return apiClient.get<{ items: LibraryPlacement[]; count: number }>(`/vesta/library/placements${suffix}`)
  },

  async upsertLibraryPlacement(payload: LibraryPlacement): Promise<APIResponse<{ item: LibraryPlacement }>> {
    return apiClient.post<{ item: LibraryPlacement }>('/vesta/library/placements', payload)
  },

  async deleteLibraryPlacement(placementId: string): Promise<APIResponse<any>> {
    return apiClient.delete(`/vesta/library/placements/${placementId}`)
  },

  async generateBuilding(payload: VestaMassingPayload): Promise<APIResponse<any>> {
    return apiClient.post('/vesta/massing/generate-building', payload)
  },

  async clearMassing(payload: VestaMassingLifecyclePayload): Promise<APIResponse<any>> {
    return apiClient.post('/vesta/massing/clear', payload)
  },

  async resetMassing(payload: VestaMassingLifecyclePayload): Promise<APIResponse<any>> {
    return apiClient.post('/vesta/massing/reset', payload)
  },

  async generateDocumentation(payload: VestaDocumentationPayload): Promise<APIResponse<any>> {
    return apiClient.post('/vesta/documentation/generate', payload)
  },

  async validate(payload: VestaValidatePayload): Promise<APIResponse<any>> {
    return apiClient.post('/vesta/validate', payload)
  },

  async getDemoMetrics(): Promise<APIResponse<any>> {
    return apiClient.get('/vesta/demo/metrics')
  },

  // Element operations
  async getElements(): Promise<APIResponse<BIMElement[]>> {
    return apiClient.get<BIMElement[]>('/vesta/elements')
  },

  async getElement(elementId: string): Promise<APIResponse<BIMElement>> {
    return apiClient.get<BIMElement>(`/vesta/elements/${elementId}`)
  },

  async updateElement(elementId: string, data: Partial<BIMElement>): Promise<APIResponse<BIMElement>> {
    return apiClient.put<BIMElement>(`/vesta/elements/${elementId}`, data)
  },

  async createElement(data: Omit<BIMElement, 'id'>): Promise<APIResponse<BIMElement>> {
    return apiClient.post<BIMElement>('/vesta/elements', data)
  },

  async deleteElement(elementId: string): Promise<APIResponse<void>> {
    return apiClient.delete(`/vesta/elements/${elementId}`)
  }
}

// Mock implementations for development
export const vestaAPIMock = {
  async getSceneSummary(): Promise<APIResponse<SceneSummary>> {
    // Simulate API delay
    await new Promise(resolve => setTimeout(resolve, 500))

    return {
      data: {
        totalElements: 156,
        elementTypes: {
          wall: 45,
          floor: 12,
          column: 23,
          beam: 34,
          slab: 8,
          door: 18,
          window: 16
        },
        totalVolume: 1250.5,
        totalArea: 890.3,
        boundingBox: {
          min: [-10, -5, 0],
          max: [15, 8, 4]
        }
      }
    }
  },

  async getQuantities(): Promise<APIResponse<QuantitiesResponse>> {
    await new Promise(resolve => setTimeout(resolve, 800))

    return {
      data: {
        elements: [
          {
            id: 'wall_001',
            type: 'wall',
            quantities: {
              area: 25.6,
              volume: 12.8,
              length: 8.0,
              thickness: 0.2
            }
          },
          {
            id: 'floor_001',
            type: 'floor',
            quantities: {
              area: 45.2,
              volume: 9.0,
              perimeter: 26.8
            }
          }
        ],
        totals: {
          totalArea: 890.3,
          totalVolume: 1250.5,
          totalWalls: 45,
          totalFloors: 12
        }
      }
    }
  }
}
