import { apiClient } from './client'
import type { APIResponse, CapabilitiesResponse, HealthResponse } from '@/types'

export interface SystemHealthResponse {
  status: string
  service: string
  ts?: string
  uptime?: number
  engines?: {
    total?: number
    configured?: string[]
  }
  plugins?: {
    enabled?: boolean
    available?: number
  }
  simulation?: {
    enabled?: boolean
    endpoints?: string[]
  }
  runtime_env?: string
}

export interface SystemReadyResponse {
  ready: boolean
  ts?: string
  service?: string
  checks?: Record<string, boolean>
}

export interface SystemIntegrityResponse {
  status?: string
  service?: string
  ts?: string
  [key: string]: unknown
}

export interface SystemMetricsHistoryResponse {
  samples: Array<Record<string, unknown>>
  ts?: string
}

export interface RegistryEngineRecord {
  name?: string
  module?: string
  base_url?: string
  url?: string
  enabled?: boolean
}

export interface RegistryResponse {
  ts?: string
  engines: RegistryEngineRecord[] | Record<string, { url?: string }>
  parse_error?: string | null
}

export interface RegistryHealthRow {
  module?: string
  ok: boolean
  status?: number
  url?: string
  error?: string | null
  body_preview?: string | null
}

export interface RegistryHealthResponse {
  ts?: string
  count?: number
  results?: RegistryHealthRow[]
}

export interface ModuleRegistryDefinition {
  module_id: string
  name: string
  public_name?: string
  canonical_product_name?: string
  layer: string
  status: string
  description: string
  legacy?: boolean
  deprecated?: boolean
  replacement?: string | null
  backed_by?: string[]
  implementation_names?: string[]
  compatibility_aliases?: string[]
  navigation_primary?: boolean
  compliance_status?: string
  apis?: string[]
  abnt_rules_applied?: string[]
  iso_rules_applied?: string[]
  impact_on_cost?: string
  impact_on_documentation?: string
}

export interface SystemModulesResponse {
  product_modules: ModuleRegistryDefinition[]
  platform_modules: ModuleRegistryDefinition[]
  legacy_modules: ModuleRegistryDefinition[]
  internal_modules: ModuleRegistryDefinition[]
  all_modules: ModuleRegistryDefinition[]
  counts: Record<string, number>
  primary_navigation?: string[]
}

export interface ModuleComplianceResponse {
  ok: boolean
  module: ModuleRegistryDefinition
  compliance: Record<string, unknown>
}

export interface PlatformQueueJob {
  job_id?: string
  status?: string
  kind?: string
  created_at?: string
  message?: string
}

export interface PlatformQueueResponse {
  engine: string
  jobs: PlatformQueueJob[]
  total_count: number
}

export interface EditorElementsResponse {
  elements: Array<Record<string, unknown>>
  total_count: number
}

export interface EditorHandlesResponse {
  handles: Array<Record<string, unknown>>
  total_count: number
}

export interface EditorFamiliesResponse {
  families: Array<Record<string, unknown>>
  total_count: number
}

export interface EditorHistoryResponse {
  history: Array<Record<string, unknown>>
  total_count: number
  current_index: number
  can_undo: boolean
  can_redo: boolean
}

export interface EditorHistoryActionResponse {
  success: boolean
  can_undo: boolean
  can_redo: boolean
}

export interface KernelConstraintStatusResponse {
  total_elements: number
  constraints_active: number
  violations: number
  solver_status: string
}

export interface KernelConstraintSolveResponse {
  iterations: number
  converged: boolean
  violations_resolved: number
  status: string
}

export function normalizeRegistryEngines(payload: RegistryResponse | null | undefined): RegistryEngineRecord[] {
  const engines = payload?.engines
  if (Array.isArray(engines)) {
    return engines
  }
  if (!engines || typeof engines !== 'object') {
    return []
  }
  return Object.entries(engines).map(([name, value]) => ({
    name,
    module: name,
    url: value?.url,
  }))
}

export const systemAPI = {
  getSystemHealth(): Promise<APIResponse<SystemHealthResponse>> {
    return apiClient.get<SystemHealthResponse>('/system/health')
  },

  getSystemReady(): Promise<APIResponse<SystemReadyResponse>> {
    return apiClient.get<SystemReadyResponse>('/system/ready')
  },

  getSystemMetricsBasic(): Promise<APIResponse<Record<string, unknown>>> {
    return apiClient.get<Record<string, unknown>>('/system/metrics/basic')
  },

  getSystemMetricsHistory(limit = 20): Promise<APIResponse<SystemMetricsHistoryResponse>> {
    return apiClient.get<SystemMetricsHistoryResponse>(`/system/metrics/history?limit=${Math.max(1, limit)}`)
  },

  getSystemIntegrity(): Promise<APIResponse<SystemIntegrityResponse>> {
    return apiClient.get<SystemIntegrityResponse>('/system/integrity')
  },

  getCapabilities(): Promise<APIResponse<CapabilitiesResponse>> {
    return apiClient.get<CapabilitiesResponse>('/capabilities')
  },

  getRegistry(): Promise<APIResponse<RegistryResponse>> {
    return apiClient.get<RegistryResponse>('/registry')
  },

  getRegistryHealth(): Promise<APIResponse<RegistryHealthResponse>> {
    return apiClient.get<RegistryHealthResponse>('/registry/health')
  },

  getSystemModules(): Promise<APIResponse<SystemModulesResponse>> {
    return apiClient.get<SystemModulesResponse>('/system/modules')
  },

  getModuleCompliance(moduleId: string): Promise<APIResponse<ModuleComplianceResponse>> {
    return apiClient.get<ModuleComplianceResponse>(`/system/modules/${encodeURIComponent(moduleId)}/compliance`)
  },

  getEngineHealth(moduleId: string): Promise<APIResponse<HealthResponse>> {
    return apiClient.get<HealthResponse>(`/${encodeURIComponent(moduleId)}/health`)
  },

  getEngineCapabilities(moduleId: string): Promise<APIResponse<CapabilitiesResponse>> {
    return apiClient.get<CapabilitiesResponse>(`/${encodeURIComponent(moduleId)}/capabilities`)
  },

  getEngineQueue(moduleId: string, limit = 20): Promise<APIResponse<PlatformQueueResponse>> {
    return apiClient.get<PlatformQueueResponse>(`/${encodeURIComponent(moduleId)}/jobs/queue?limit=${Math.max(1, limit)}`)
  },

  getEditorElements(): Promise<APIResponse<EditorElementsResponse>> {
    return apiClient.get<EditorElementsResponse>('/editor/elements')
  },

  getEditorHandles(): Promise<APIResponse<EditorHandlesResponse>> {
    return apiClient.get<EditorHandlesResponse>('/editor/handles')
  },

  getEditorFamilies(): Promise<APIResponse<EditorFamiliesResponse>> {
    return apiClient.get<EditorFamiliesResponse>('/editor/families')
  },

  getEditorHistory(): Promise<APIResponse<EditorHistoryResponse>> {
    return apiClient.get<EditorHistoryResponse>('/editor/history')
  },

  undoEditor(): Promise<APIResponse<EditorHistoryActionResponse>> {
    return apiClient.post<EditorHistoryActionResponse>('/editor/undo')
  },

  redoEditor(): Promise<APIResponse<EditorHistoryActionResponse>> {
    return apiClient.post<EditorHistoryActionResponse>('/editor/redo')
  },

  getProjectConstraints(projectId: string): Promise<APIResponse<KernelConstraintStatusResponse>> {
    return apiClient.get<KernelConstraintStatusResponse>(`/projects/${encodeURIComponent(projectId)}/constraints`)
  },

  solveProjectConstraints(
    projectId: string,
    payload: Record<string, unknown> = {}
  ): Promise<APIResponse<KernelConstraintSolveResponse>> {
    return apiClient.post<KernelConstraintSolveResponse>(`/projects/${encodeURIComponent(projectId)}/constraints/solve`, payload)
  },
}
