import { apiClient } from '@/api/client'
import type { APIResponse } from '@/types'

export interface ReviewDecision {
  action: string
  reviewer: string
  reviewer_name?: string | null
  message?: string | null
  created_at: string
}

export interface ReviewComment {
  comment_id: string
  project_id: string
  revision_id: string
  discipline: string
  element_id?: string | null
  author: string
  author_name?: string | null
  assigned_to?: string | null
  reviewer?: string | null
  message: string
  status: string
  created_at: string
  updated_at: string
  resolved_at?: string | null
  resolution_note?: string | null
  highlightable?: boolean
}

export interface ReviewEntry {
  review_id: string
  project_id: string
  revision_id: string
  discipline: string
  status: string
  assigned_to?: string | null
  reviewer?: string | null
  created_at: string
  updated_at: string
  comments: ReviewComment[]
  comment_count: number
  open_comment_count: number
  resolved_comment_count: number
  highlighted_element_ids: string[]
  latest_decision?: ReviewDecision | null
}

export interface ProjectReviewSummary {
  project_id: string
  updated_at: string
  latest_revision_id?: string | null
  review_count: number
  comment_count: number
  open_comment_count: number
  status_counts: Record<string, number>
  reviews: ReviewEntry[]
}

export interface ReviewCommentPayload {
  revision_id?: string | null
  discipline?: string | null
  element_id?: string | null
  author?: string | null
  author_name?: string | null
  assigned_to?: string | null
  reviewer?: string | null
  message?: string | null
  status?: string | null
  action?: string
  comment_id?: string | null
}

export interface ReviewDecisionPayload {
  revision_id?: string | null
  discipline?: string | null
  reviewer: string
  reviewer_name?: string | null
  message?: string | null
}

export interface ReviewAssignPayload {
  revision_id?: string | null
  discipline?: string | null
  assigned_to?: string | null
  reviewer?: string | null
  status?: string | null
}

export interface ReviewMutationResponse {
  ok: boolean
  review?: ReviewEntry | null
  comment?: ReviewComment | null
  summary: ProjectReviewSummary
}

export const reviewsAPI = {
  async getSummary(projectId: string): Promise<APIResponse<ProjectReviewSummary>> {
    return apiClient.get<ProjectReviewSummary>(`/projects/${projectId}/reviews`)
  },

  async createComment(
    projectId: string,
    payload: ReviewCommentPayload
  ): Promise<APIResponse<ReviewMutationResponse>> {
    return apiClient.post<ReviewMutationResponse>(`/projects/${projectId}/reviews/comments`, payload)
  },

  async resolveComment(
    projectId: string,
    payload: ReviewCommentPayload
  ): Promise<APIResponse<ReviewMutationResponse>> {
    return apiClient.post<ReviewMutationResponse>(`/projects/${projectId}/reviews/comments`, {
      ...payload,
      action: 'resolve',
    })
  },

  async approveReview(
    projectId: string,
    payload: ReviewDecisionPayload
  ): Promise<APIResponse<ReviewMutationResponse>> {
    return apiClient.post<ReviewMutationResponse>(`/projects/${projectId}/reviews/approve`, payload)
  },

  async requestChanges(
    projectId: string,
    payload: ReviewDecisionPayload
  ): Promise<APIResponse<ReviewMutationResponse>> {
    return apiClient.post<ReviewMutationResponse>(
      `/projects/${projectId}/reviews/request-changes`,
      payload
    )
  },

  async assignReview(
    projectId: string,
    payload: ReviewAssignPayload
  ): Promise<APIResponse<ReviewMutationResponse>> {
    return apiClient.post<ReviewMutationResponse>(`/projects/${projectId}/reviews/assign`, payload)
  },
}
