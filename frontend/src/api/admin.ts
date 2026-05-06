import { resolveApiBaseUrl } from './base'

export interface AdminEngineHealthEntry {
  ok?: boolean | null
  status?: string | number
  [key: string]: unknown
}

export interface AdminSystemHealthResponse {
  status: string
  orchestrator: string
  engines: Record<string, AdminEngineHealthEntry>
  version: string
  uptime: string
  ts?: string
}

export interface AdminEngineRow {
  name: string
  status: string
  [key: string]: unknown
}

export interface AdminEnginesResponse {
  engines: AdminEngineRow[]
}

export interface AdminProjectRow {
  project_id: string
  name: string
  created_at: string
  status: string
  [key: string]: unknown
}

export interface AdminProjectsResponse {
  projects: AdminProjectRow[]
}

export interface AdminBasicMetricsResponse {
  projects_total: number
  engines_total: number
  active_jobs: number
  ts?: string
}

export class AdminApiError extends Error {
  status: number

  constructor(message: string, status: number) {
    super(message)
    this.name = 'AdminApiError'
    this.status = status
  }
}

const ADMIN_API_BASE_URL = resolveApiBaseUrl()

async function adminRequest<T>(endpoint: string, token: string): Promise<T> {
  const normalizedToken = token.trim()
  if (!normalizedToken) {
    throw new AdminApiError('Missing admin token', 401)
  }

  const response = await fetch(`${ADMIN_API_BASE_URL}${endpoint}`, {
    method: 'GET',
    headers: {
      Accept: 'application/json',
      Authorization: `Bearer ${normalizedToken}`,
    },
  })

  if (response.status === 401) {
    throw new AdminApiError('Unauthorized', 401)
  }
  if (!response.ok) {
    throw new AdminApiError(`Admin request failed (${response.status})`, response.status)
  }

  return (await response.json()) as T
}

export const adminAPI = {
  getSystemHealth(token: string): Promise<AdminSystemHealthResponse> {
    return adminRequest<AdminSystemHealthResponse>('/admin/system/health', token)
  },

  getEngines(token: string): Promise<AdminEnginesResponse> {
    return adminRequest<AdminEnginesResponse>('/admin/engines', token)
  },

  getProjects(token: string): Promise<AdminProjectsResponse> {
    return adminRequest<AdminProjectsResponse>('/admin/projects', token)
  },

  getBasicMetrics(token: string): Promise<AdminBasicMetricsResponse> {
    return adminRequest<AdminBasicMetricsResponse>('/admin/metrics/basic', token)
  },
}
