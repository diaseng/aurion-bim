import { apiClient } from '@/api/client'
import type { APIResponse } from '@/types'

export interface CollaborationActiveUser {
  user_id: string
  user_name?: string | null
  project_id: string
  active_module: string
  active_element_id?: string | null
  joined_at: string
  last_seen_at: string
}

export interface CollaborationLockState {
  element_id: string
  element_type: string
  user_id: string
  user_name?: string | null
  active_module: string
  acquired_at: string
  updated_at: string
}

export interface CollaborationLastEditor {
  user_id: string
  user_name?: string | null
  element_id?: string | null
  element_type?: string | null
  active_module: string
  edited_at: string
}

export interface CollaborationSummary {
  project_id: string
  updated_at: string
  active_users: CollaborationActiveUser[]
  active_user_count: number
  locks: CollaborationLockState[]
  lock_count: number
  last_editor?: CollaborationLastEditor | null
}

export interface CollaborationSessionPayload {
  user_id: string
  user_name?: string
  active_module: string
  active_element_id?: string | null
}

export interface CollaborationLockPayload {
  element_id: string
  user_id: string
  user_name?: string
  active_module: string
  element_type?: string
}

export const collaborationAPI = {
  async getSummary(projectId: string): Promise<APIResponse<CollaborationSummary>> {
    return apiClient.get<CollaborationSummary>(`/projects/${projectId}/collaboration`)
  },

  async upsertSession(
    projectId: string,
    payload: CollaborationSessionPayload
  ): Promise<APIResponse<CollaborationSummary>> {
    return apiClient.post<CollaborationSummary>(`/projects/${projectId}/collaboration/session`, payload)
  },

  async leaveSession(projectId: string, userId: string): Promise<APIResponse<CollaborationSummary>> {
    return apiClient.delete<CollaborationSummary>(`/projects/${projectId}/collaboration/session/${encodeURIComponent(userId)}`)
  },

  async lockElement(
    projectId: string,
    payload: CollaborationLockPayload
  ): Promise<APIResponse<{ ok: boolean; lock: CollaborationLockState; summary: CollaborationSummary }>> {
    return apiClient.post<{ ok: boolean; lock: CollaborationLockState; summary: CollaborationSummary }>(
      `/projects/${projectId}/collaboration/lock`,
      payload
    )
  },

  async unlockElement(
    projectId: string,
    elementId: string,
    userId: string
  ): Promise<APIResponse<{ ok: boolean; summary: CollaborationSummary }>> {
    return apiClient.delete<{ ok: boolean; summary: CollaborationSummary }>(
      `/projects/${projectId}/collaboration/lock?element_id=${encodeURIComponent(elementId)}&user_id=${encodeURIComponent(userId)}`
    )
  },
}
