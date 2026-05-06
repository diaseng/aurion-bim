import { apiClient } from '@/api/client'
import type { APIResponse, IFCImportManifest } from '@/types'

export interface AIWorkflowProjectResponse {
  project_id: string
  name: string
  description?: string
  created_at?: string
  updated_at?: string
  status?: string
}

export interface AthenaJobSubmitRequest {
  design_problem: string
  constraints: Record<string, unknown>
  objectives: string[]
  model_type?: string
  iterations?: number
  population_size?: number
}

export interface AthenaJobSubmitResponse {
  job_id: string
  status: string
  estimated_time_seconds: number
}

export interface AthenaJobStatus {
  job_id: string
  status: string
  created_at?: string
  updated_at?: string
  progress?: number
  message?: string
  results?: {
    design_problem?: string
    objectives_optimized?: string[]
    algorithm_used?: string
    iterations_completed?: number
    population_size?: number
    best_solutions?: Array<Record<string, unknown>>
    convergence_metrics?: Record<string, unknown>
    design_recommendations?: string[]
  }
  artifacts?: string[]
}

export interface AIWorkflowIssue {
  id: string
  title: string
  severity: 'high' | 'medium' | 'low'
  discipline: string
  description: string
  target_element_id?: string | null
  [key: string]: unknown
}

export interface AIWorkflowSuggestion {
  id: string
  title: string
  kind: 'update_wall' | string
  target_element_id?: string | null
  reason?: string
  apply_payload?: Record<string, unknown>
  related_issue_id?: string | null
  [key: string]: unknown
}

export interface AIWorkflowReviewResult {
  project_id: string
  import_id?: string
  scene_overview: Record<string, number>
  project_proposal: Record<string, unknown>
  optimized_layout: Record<string, unknown>
  issues: AIWorkflowIssue[]
  suggestions: AIWorkflowSuggestion[]
  warnings: string[]
  athena_highlights?: string[]
  summary: {
    issue_count: number
    suggestion_count: number
    layout_score: number
    actionable_suggestions: number
  }
}

export interface MinervaJobSubmitRequest {
  kind: string
  data?: Record<string, unknown>
}

export interface MinervaJobStatus {
  job_id: string
  status: string
  kind?: string
  created_at?: string
  updated_at?: string
  progress?: number
  message?: string
  results?: AIWorkflowReviewResult
  manifest?: {
    issue_count: number
    suggestion_count: number
    layout_score: number
  }
}

export interface VestaWallUpdatePayload {
  id: string
  x1: number
  y1: number
  x2: number
  y2: number
  apply_snapping?: boolean
  snap_to_grid?: number
  snap_vertex_tolerance?: number
  snap_edge_tolerance?: number
}

export interface AIWorkflowContextPayload {
  project_id: string
  import_id: string
  manifest: IFCImportManifest | null
  snapshot: Record<string, unknown>
  scene_summary?: Record<string, unknown> | null
  athena_results?: Record<string, unknown> | null
}

export const aiWorkflowAPI = {
  async createProject(name: string): Promise<APIResponse<AIWorkflowProjectResponse>> {
    return apiClient.post<AIWorkflowProjectResponse>('/projects', {
      name: name.trim() || 'Projeto AI Workflow',
      description: 'Projeto criado pelo fluxo AI productizado',
      metadata: {
        source: 'ai_workflow',
      },
    })
  },

  async submitAthenaJob(payload: AthenaJobSubmitRequest): Promise<APIResponse<AthenaJobSubmitResponse>> {
    return apiClient.post<AthenaJobSubmitResponse>('/athena/jobs/submit', payload)
  },

  async getAthenaJob(jobId: string): Promise<APIResponse<AthenaJobStatus>> {
    return apiClient.get<AthenaJobStatus>(`/athena/jobs/${jobId}`)
  },

  async submitMinervaJob(payload: MinervaJobSubmitRequest): Promise<APIResponse<{ ok: boolean; job_id: string; ts: string }>> {
    return apiClient.post<{ ok: boolean; job_id: string; ts: string }>('/minerva/jobs/submit', payload)
  },

  async getMinervaJob(jobId: string): Promise<APIResponse<MinervaJobStatus>> {
    return apiClient.get<MinervaJobStatus>(`/minerva/jobs/${jobId}`)
  },

  async applyWallSuggestion(payload: VestaWallUpdatePayload): Promise<APIResponse<any>> {
    return apiClient.post('/vesta/walls/update', payload)
  },
}
