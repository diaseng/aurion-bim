import { apiClient } from './client'
import {
  normalizeRegistryEngines,
  systemAPI,
  type ModuleComplianceResponse,
  type ModuleRegistryDefinition,
  type PlatformQueueJob,
  type PlatformQueueResponse,
  type RegistryEngineRecord,
  type RegistryHealthRow,
  type SystemModulesResponse,
} from './system'
import type { APIResponse, CapabilitiesResponse, HealthResponse } from '@/types'

export type ExecutionModuleId = 'atlas' | 'chronos' | 'hermes' | 'gaia' | 'hephaestus'

export interface ExecutionModuleContract {
  moduleId: ExecutionModuleId
  moduleDefinition: ModuleRegistryDefinition | null
  compliance: ModuleComplianceResponse | null
  registryEntry: RegistryEngineRecord | null
  registryHealth: RegistryHealthRow | null
  apiPaths: string[]
  baseUrl: string | null
  supportedBy: string[]
  consumerModules: string[]
}

export interface ExecutionJobRecord {
  jobId: string
  status: string
  kind: string
  createdAt: string
  message: string
  progress: number | null
  artifacts: string[]
  results: Record<string, unknown> | null
  payload: Record<string, unknown> | null
  raw: Record<string, unknown>
}

export interface ExecutionEngineRuntime {
  contract: ExecutionModuleContract
  systemModules: SystemModulesResponse | null
  health: HealthResponse | Record<string, unknown> | null
  capabilities: CapabilitiesResponse | Record<string, unknown> | null
  queue: PlatformQueueResponse | null
  queueJobs: ExecutionJobRecord[]
}

export interface ExecutionSubmitPayload {
  kind?: string
  payload?: Record<string, unknown>
  [key: string]: unknown
}

export interface ExecutionSubmitResult {
  ok?: boolean
  job_id?: string
  status?: string
  estimated_time_seconds?: number
  ts?: string
  [key: string]: unknown
}

function findModuleDefinition(
  systemModules: SystemModulesResponse | null | undefined,
  moduleId: ExecutionModuleId
): ModuleRegistryDefinition | null {
  const allModules = Array.isArray(systemModules?.all_modules) ? systemModules?.all_modules ?? [] : []
  return (
    allModules.find((item) => String(item.module_id || '').toLowerCase() === moduleId.toLowerCase()) ??
    null
  )
}

function findRegistryEntry(
  entries: RegistryEngineRecord[],
  moduleId: ExecutionModuleId
): RegistryEngineRecord | null {
  return (
    entries.find((entry) => String(entry.module || entry.name || '').toLowerCase() === moduleId.toLowerCase()) ??
    null
  )
}

function findRegistryHealth(
  rows: RegistryHealthRow[],
  moduleId: ExecutionModuleId
): RegistryHealthRow | null {
  return (
    rows.find((row) => String(row.module || '').toLowerCase() === moduleId.toLowerCase()) ??
    null
  )
}

function resolveApiPaths(
  moduleDefinition: ModuleRegistryDefinition | null,
  moduleId: ExecutionModuleId
): string[] {
  const apiPaths = Array.isArray(moduleDefinition?.apis)
    ? moduleDefinition?.apis ?? []
    : []
  const normalized = Array.from(
    new Set(
      apiPaths
        .map((value) => String(value || '').trim())
        .filter((value) => value.startsWith('/'))
    )
  )

  if (normalized.length > 0) {
    return normalized
  }

  return [
    `/${moduleId}/jobs/submit`,
    `/${moduleId}/jobs/{job_id}`,
    `/${moduleId}/jobs/queue`,
  ]
}

function buildConsumerModules(
  systemModules: SystemModulesResponse | null,
  moduleId: ExecutionModuleId
): string[] {
  const allModules = Array.isArray(systemModules?.all_modules) ? systemModules?.all_modules ?? [] : []
  return allModules
    .filter((module) =>
      Array.isArray(module.backed_by) &&
      module.backed_by.some((entry) => String(entry || '').toLowerCase() === moduleId.toLowerCase())
    )
    .map((module) => String(module.public_name || module.name || module.module_id))
    .filter(Boolean)
}

function normalizeJobFromQueue(job: PlatformQueueJob | Record<string, unknown> | null | undefined): ExecutionJobRecord | null {
  const raw = job && typeof job === 'object' ? (job as Record<string, unknown>) : null
  if (!raw) {
    return null
  }

  const jobId = String(raw.job_id || raw.id || '').trim()
  if (!jobId) {
    return null
  }

  return {
    jobId,
    status: String(raw.status || 'unknown'),
    kind: String(raw.kind || raw.engine || 'operation'),
    createdAt: String(raw.created_at || raw.updated_at || ''),
    message: String(raw.message || ''),
    progress: Number.isFinite(Number(raw.progress)) ? Number(raw.progress) : null,
    artifacts: Array.isArray(raw.artifacts) ? raw.artifacts.map((item) => String(item)) : [],
    results: raw.results && typeof raw.results === 'object' ? (raw.results as Record<string, unknown>) : null,
    payload: raw.payload && typeof raw.payload === 'object' ? (raw.payload as Record<string, unknown>) : null,
    raw,
  }
}

export function normalizeExecutionJob(
  payload: Record<string, unknown> | null | undefined,
  fallback?: ExecutionJobRecord | null
): ExecutionJobRecord | null {
  const raw = payload && typeof payload === 'object' ? payload : null
  if (!raw) {
    return fallback ?? null
  }

  const nestedJob =
    raw.job && typeof raw.job === 'object'
      ? (raw.job as Record<string, unknown>)
      : null

  const jobId = String(raw.job_id || nestedJob?.job_id || fallback?.jobId || '').trim()
  if (!jobId) {
    return fallback ?? null
  }

  return {
    jobId,
    status: String(raw.status || nestedJob?.status || fallback?.status || 'unknown'),
    kind: String(raw.kind || nestedJob?.kind || fallback?.kind || 'operation'),
    createdAt: String(raw.created_at || nestedJob?.created_at || fallback?.createdAt || ''),
    message: String(raw.message || nestedJob?.message || fallback?.message || ''),
    progress:
      Number.isFinite(Number(raw.progress))
        ? Number(raw.progress)
        : Number.isFinite(Number(nestedJob?.progress))
          ? Number(nestedJob?.progress)
          : fallback?.progress ?? null,
    artifacts:
      Array.isArray(raw.artifacts)
        ? raw.artifacts.map((item) => String(item))
        : Array.isArray(nestedJob?.artifacts)
          ? nestedJob.artifacts.map((item) => String(item))
          : fallback?.artifacts ?? [],
    results:
      raw.results && typeof raw.results === 'object'
        ? (raw.results as Record<string, unknown>)
        : nestedJob?.results && typeof nestedJob.results === 'object'
          ? (nestedJob.results as Record<string, unknown>)
          : fallback?.results ?? null,
    payload:
      nestedJob?.payload && typeof nestedJob.payload === 'object'
        ? (nestedJob.payload as Record<string, unknown>)
        : raw.payload && typeof raw.payload === 'object'
          ? (raw.payload as Record<string, unknown>)
          : fallback?.payload ?? null,
    raw: {
      ...(fallback?.raw ?? {}),
      ...(nestedJob ?? {}),
      ...raw,
    },
  }
}

function interpolateJobPath(pathTemplate: string, jobId: string): string {
  return pathTemplate.replace('{job_id}', encodeURIComponent(jobId))
}

function apiPathBySuffix(apiPaths: string[], suffix: '/jobs/submit' | '/jobs/queue' | '/jobs/{job_id}'): string | null {
  return apiPaths.find((path) => path.endsWith(suffix)) ?? null
}

export const executionAPI = {
  async getExecutionRuntime(
    moduleId: ExecutionModuleId,
    queueLimit = 20
  ): Promise<APIResponse<ExecutionEngineRuntime>> {
    const [
      systemModulesResponse,
      complianceResponse,
      registryResponse,
      registryHealthResponse,
      healthResponse,
      capabilitiesResponse,
      queueResponse,
    ] = await Promise.all([
      systemAPI.getSystemModules(),
      systemAPI.getModuleCompliance(moduleId),
      systemAPI.getRegistry(),
      systemAPI.getRegistryHealth(),
      systemAPI.getEngineHealth(moduleId),
      systemAPI.getEngineCapabilities(moduleId),
      systemAPI.getEngineQueue(moduleId, queueLimit),
    ])

    const systemModules = systemModulesResponse.data ?? null
    const moduleDefinition = findModuleDefinition(systemModules, moduleId)
    const registryEntries = normalizeRegistryEngines(registryResponse.data)
    const registryHealth = Array.isArray(registryHealthResponse.data?.results)
      ? registryHealthResponse.data?.results ?? []
      : []
    const contract: ExecutionModuleContract = {
      moduleId,
      moduleDefinition,
      compliance: complianceResponse.data ?? null,
      registryEntry: findRegistryEntry(registryEntries, moduleId),
      registryHealth: findRegistryHealth(registryHealth, moduleId),
      apiPaths: resolveApiPaths(moduleDefinition, moduleId),
      baseUrl: String(
        findRegistryEntry(registryEntries, moduleId)?.base_url ||
          findRegistryEntry(registryEntries, moduleId)?.url ||
          ''
      ).trim() || null,
      supportedBy: moduleDefinition?.backed_by ?? [],
      consumerModules: buildConsumerModules(systemModules, moduleId),
    }

    const queue = queueResponse.data
      ? {
          engine: queueResponse.data.engine || moduleId,
          jobs: Array.isArray(queueResponse.data.jobs) ? queueResponse.data.jobs : [],
          total_count: Number(queueResponse.data.total_count ?? queueResponse.data.jobs?.length ?? 0),
        }
      : null
    const queueJobs = (queue?.jobs ?? [])
      .map((job) => normalizeJobFromQueue(job))
      .filter((job): job is ExecutionJobRecord => Boolean(job))

    return {
      data: {
        contract,
        systemModules,
        health: healthResponse.data ?? null,
        capabilities: capabilitiesResponse.data ?? null,
        queue,
        queueJobs,
      },
      error:
        healthResponse.error &&
        capabilitiesResponse.error &&
        queueResponse.error
          ? healthResponse.error || capabilitiesResponse.error || queueResponse.error
          : undefined,
    }
  },

  async getJobDetail(
    contract: ExecutionModuleContract,
    jobId: string,
    fallback?: ExecutionJobRecord | null
  ): Promise<APIResponse<ExecutionJobRecord>> {
    const detailPath = apiPathBySuffix(contract.apiPaths, '/jobs/{job_id}')
    if (!detailPath) {
      return { error: `module_registry nao expoe detalhe de job para ${contract.moduleId}` }
    }

    const response = await apiClient.get<Record<string, unknown>>(interpolateJobPath(detailPath, jobId))
    if (response.error || !response.data) {
      return { error: response.error || 'detalhe do job indisponivel' }
    }

    const normalized = normalizeExecutionJob(response.data, fallback)
    if (!normalized) {
      return { error: 'payload do job nao pode ser normalizado' }
    }

    return { data: normalized }
  },

  async submitJob(
    contract: ExecutionModuleContract,
    payload: ExecutionSubmitPayload
  ): Promise<APIResponse<ExecutionSubmitResult>> {
    const submitPath = apiPathBySuffix(contract.apiPaths, '/jobs/submit')
    if (!submitPath) {
      return { error: `module_registry nao expoe submit para ${contract.moduleId}` }
    }
    return apiClient.post<ExecutionSubmitResult>(submitPath, payload)
  },
}
