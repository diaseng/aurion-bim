import type { APIResponse, FederationSurface, Project, RevisionSummary } from '@/types'
import { apiClient } from './client'

export interface LatestProjectResponse {
  project: Record<string, unknown>
  latest_revision: RevisionSummary
  revision_id: string
}

export interface CreateProjectPayload {
  name: string
  description?: string
  metadata?: Record<string, unknown>
}

export interface CreateProjectResponse {
  message?: string
  project?: Record<string, unknown>
  project_id?: string
  name?: string
  created_at?: string
  status?: string
}

function textValue(value: unknown, fallback: string): string {
  const normalized = String(value ?? '').trim()
  return normalized || fallback
}

export function mapProjectRecordToAppProject(payload: Record<string, unknown> | null | undefined): Project {
  const projectId = textValue(payload?.project_id ?? payload?.id, `prj_${Date.now().toString(36)}`)
  const now = new Date().toISOString()
  const metadata =
    payload?.metadata && typeof payload.metadata === 'object'
      ? (payload.metadata as Record<string, unknown>)
      : undefined
  return {
    id: projectId,
    name: textValue(payload?.name, 'Novo Projeto'),
    description: textValue(payload?.description, ''),
    createdAt: textValue(payload?.created_at, now),
    updatedAt: textValue(payload?.updated_at, textValue(payload?.created_at, now)),
    tenantId: textValue(payload?.tenant_id, 'local'),
    revisionId: textValue(payload?.revision_id, ''),
    metadata,
  }
}

export const projectsAPI = {
  async createProject(payload: CreateProjectPayload): Promise<APIResponse<CreateProjectResponse>> {
    return apiClient.post<CreateProjectResponse>('/projects', payload)
  },

  async getLatest(projectId: string): Promise<APIResponse<LatestProjectResponse>> {
    return apiClient.get<LatestProjectResponse>(`/projects/${projectId}/latest`)
  },

  async listRevisions(projectId: string): Promise<APIResponse<RevisionSummary[]>> {
    return apiClient.get<RevisionSummary[]>(`/projects/${projectId}/revisions`)
  },

  async getFederation(
    projectId: string,
    revisionId?: string
  ): Promise<APIResponse<FederationSurface>> {
    const suffix = revisionId ? `?revision_id=${encodeURIComponent(revisionId)}` : ''
    return apiClient.get<FederationSurface>(`/projects/${projectId}/federation${suffix}`)
  },
}
