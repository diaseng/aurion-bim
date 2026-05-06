import { apiClient } from '@/api/client'
import type { APIResponse } from '@/types'
import type { ProjectReviewSummary, ReviewComment, ReviewEntry } from '@/api/reviews'

export interface CoordinationBounds {
  min: number[]
  max: number[]
  center: number[]
  size: number[]
  volume: number
}

export interface CoordinationClash {
  clash_id: string
  project_id: string
  revision_id: string
  source_discipline: string
  target_discipline: string
  source_element_id: string
  target_element_id: string
  source_element_type?: string | null
  target_element_type?: string | null
  source_floor?: string | null
  target_floor?: string | null
  severity: string
  status: string
  message: string
  detected_at: string
  updated_at: string
  overlap_volume: number
  overlap_ratio: number
  source_bounds?: CoordinationBounds | null
  target_bounds?: CoordinationBounds | null
  overlap_bounds?: CoordinationBounds | null
  focus_bounds?: CoordinationBounds | null
  review_id?: string | null
  review_comment_id?: string | null
  status_note?: string | null
  metadata: Record<string, unknown>
}

export interface CoordinationSummary {
  project_id: string
  revision_id: string
  updated_at: string
  last_run_at?: string | null
  clash_count: number
  status_counts: Record<string, number>
  severity_counts: Record<string, number>
  discipline_counts: Record<string, number>
  snapshot_counts: Record<string, number>
  compared_pairs: string[]
  warnings: string[]
  clashes: CoordinationClash[]
}

export interface CoordinationRunPayload {
  requested_by?: string | null
}

export interface CoordinationClashActionPayload {
  message?: string | null
  actor?: string | null
  actor_name?: string | null
}

export interface CoordinationClashReviewPayload {
  author: string
  author_name?: string | null
  reviewer?: string | null
  assigned_to?: string | null
  message?: string | null
}

export interface CoordinationClashMutationResponse {
  ok: boolean
  clash: CoordinationClash
  coordination: CoordinationSummary
  review?: ReviewEntry | null
  comment?: ReviewComment | null
  summary?: ProjectReviewSummary | null
}

export const coordinationAPI = {
  async getClashes(projectId: string, revisionId: string): Promise<APIResponse<CoordinationSummary>> {
    return apiClient.get<CoordinationSummary>(
      `/projects/${projectId}/revisions/${revisionId}/coordination/clashes`
    )
  },

  async run(
    projectId: string,
    revisionId: string,
    payload: CoordinationRunPayload = {}
  ): Promise<APIResponse<CoordinationSummary>> {
    return apiClient.post<CoordinationSummary>(
      `/projects/${projectId}/revisions/${revisionId}/coordination/run`,
      payload
    )
  },

  async resolveClash(
    projectId: string,
    revisionId: string,
    clashId: string,
    payload: CoordinationClashActionPayload = {}
  ): Promise<APIResponse<CoordinationClashMutationResponse>> {
    return apiClient.post<CoordinationClashMutationResponse>(
      `/projects/${projectId}/revisions/${revisionId}/coordination/clashes/${encodeURIComponent(clashId)}/resolve`,
      payload
    )
  },

  async ignoreClash(
    projectId: string,
    revisionId: string,
    clashId: string,
    payload: CoordinationClashActionPayload = {}
  ): Promise<APIResponse<CoordinationClashMutationResponse>> {
    return apiClient.post<CoordinationClashMutationResponse>(
      `/projects/${projectId}/revisions/${revisionId}/coordination/clashes/${encodeURIComponent(clashId)}/ignore`,
      payload
    )
  },

  async openInReview(
    projectId: string,
    revisionId: string,
    clashId: string,
    payload: CoordinationClashReviewPayload
  ): Promise<APIResponse<CoordinationClashMutationResponse>> {
    return apiClient.post<CoordinationClashMutationResponse>(
      `/projects/${projectId}/revisions/${revisionId}/coordination/clashes/${encodeURIComponent(clashId)}/review`,
      payload
    )
  },
}
