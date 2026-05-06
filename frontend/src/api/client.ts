import type { APIResponse, HealthResponse, CapabilitiesResponse } from '@/types'
import { resolveApiBaseUrl } from './base'
import { getPublicDemoSessionId, isPublicDemoMode } from '@/app/publicDemoMode'
import { demoModeRestrictionMessage, isDemoApiEndpointAllowed, isDemoMode } from '@/app/appMode'
import { handleBrowserDemoApiRequest } from './demoBackend'

interface CachedAPIResponse {
  expiresAt: number
  response: APIResponse<unknown>
}

interface ErrorContext {
  endpoint?: string
  status?: number
}

const GET_CACHE_RULES: Array<{ pattern: RegExp; ttlMs: number }> = [
  { pattern: /^\/projects(?:\/|$)/, ttlMs: 2500 },
  { pattern: /^\/registry(?:\/health)?$/, ttlMs: 4000 },
  { pattern: /^\/api\/health\/engines$/, ttlMs: 4000 },
  { pattern: /^\/catalog\/marketplace(?:\?|$)/, ttlMs: 30000 },
  { pattern: /^\/vesta\/library\/catalog$/, ttlMs: 30000 },
  { pattern: /^\/vesta\/library\/placements(?:\?|$)/, ttlMs: 3000 },
  { pattern: /^\/vesta\/views(?:\?|$)/, ttlMs: 2500 },
  { pattern: /^\/vesta\/solver\/state(?:\?|$)/, ttlMs: 1000 },
  { pattern: /^\/vesta\/(levels|rooms|grids|guides)(?:[/?]|$)/, ttlMs: 2500 },
]

function isFormData(value: unknown): value is FormData {
  return typeof FormData !== 'undefined' && value instanceof FormData
}

function describeErrorPayload(payload: any, fallback: string): string {
  if (!payload || typeof payload !== 'object') {
    return fallback
  }

  if (typeof payload.detail === 'string' && payload.detail.trim()) {
    return payload.detail
  }

  if (payload.detail && typeof payload.detail === 'object') {
    const detailMessage =
      payload.detail.message || payload.detail.detail || payload.detail.error || payload.detail.failure_class
    if (typeof detailMessage === 'string' && detailMessage.trim()) {
      return detailMessage
    }
  }

  if (typeof payload.message === 'string' && payload.message.trim()) {
    return payload.message
  }

  if (typeof payload.error === 'string' && payload.error.trim()) {
    return payload.error
  }

  if (Array.isArray(payload.detail) && payload.detail.length) {
    const firstDetail = payload.detail[0]
    if (typeof firstDetail === 'string' && firstDetail.trim()) {
      return firstDetail
    }
    if (firstDetail && typeof firstDetail === 'object') {
      const nestedMessage = firstDetail.msg || firstDetail.message
      if (typeof nestedMessage === 'string' && nestedMessage.trim()) {
        return nestedMessage
      }
    }
  }

  return fallback
}

function shouldLogApiClientErrors(): boolean {
  if (typeof window === 'undefined') {
    return false
  }

  return window.localStorage?.getItem('aurion.debug.api') === '1'
}

export function sanitizeUserFacingErrorMessage(rawMessage: string, context: ErrorContext = {}): string {
  const normalized = String(rawMessage || '').toLowerCase()
  const status = Number(context.status ?? 0)
  const endpoint = String(context.endpoint || '').toLowerCase()

  if (
    normalized.includes('failed to fetch') ||
    normalized.includes('network error') ||
    normalized.includes('networkerror') ||
    normalized.includes('econnrefused') ||
    normalized.includes('service unavailable') ||
    normalized.includes('backend unavailable') ||
    normalized.includes('backend indisponivel') ||
    normalized.includes('proxy_mismatch') ||
    status >= 500
  ) {
    return 'Servico indisponivel no momento. Tente novamente em instantes.'
  }

  if (
    status === 404 ||
    normalized.includes('not found') ||
    normalized.includes('status: 404') ||
    normalized.includes('status of 404')
  ) {
    if (endpoint.includes('/revisions') || normalized.includes('no revisions found')) {
      return 'Nenhuma revisao pronta foi encontrada para este projeto. Atualize o contexto ou volte ao Vesta.'
    }
    if (endpoint.includes('/interior/layout')) {
      return 'Ainda nao existe um layout pronto para este projeto. Gere um layout ou volte ao Vesta.'
    }
    return 'O item solicitado nao esta disponivel no momento. Atualize o contexto e tente novamente.'
  }

  if (
    status === 400 ||
    status === 409 ||
    status === 422 ||
    normalized.includes('validation') ||
    normalized.includes('field required') ||
    normalized.includes('invalid') ||
    normalized.includes('required')
  ) {
    return 'Alguns dados precisam ser revistos antes de continuar.'
  }

  if (status === 401 || normalized.includes('unauthorized')) {
    return 'Sua sessao precisa ser validada novamente. Atualize o contexto e tente de novo.'
  }

  if (status === 403 || normalized.includes('forbidden')) {
    return 'Esta acao nao esta liberada no contexto atual.'
  }

  if (status === 408 || normalized.includes('timeout') || normalized.includes('timed out')) {
    return 'A operacao demorou mais que o esperado. Tente novamente.'
  }

  return 'Nao foi possivel concluir a operacao agora. Atualize o contexto e tente novamente.'
}

class APIClientError extends Error {
  readonly endpoint: string
  readonly rawMessage: string
  readonly status: number

  constructor(message: string, options: { endpoint: string; rawMessage: string; status: number }) {
    super(message)
    this.name = 'APIClientError'
    this.endpoint = options.endpoint
    this.rawMessage = options.rawMessage
    this.status = options.status
  }
}

class APIClient {
  readonly baseURL: string
  private readonly responseCache = new Map<string, CachedAPIResponse>()

  constructor(baseURL = '') {
    this.baseURL = baseURL
  }

  private resolveBaseURL(): string {
    return this.baseURL || resolveApiBaseUrl()
  }

  private buildHeaders(options: RequestInit): Headers {
    const headers = new Headers(options.headers ?? {})
    const body = options.body

    if (!headers.has('Accept')) {
      headers.set('Accept', 'application/json')
    }

    if (body !== undefined && !isFormData(body) && !headers.has('Content-Type')) {
      headers.set('Content-Type', 'application/json')
    }

    if (!headers.has('X-Aurion-Demo-Session') && isPublicDemoMode()) {
      headers.set('X-Aurion-Demo-Session', getPublicDemoSessionId())
    }

    return headers
  }

  private async parseResponse<T>(endpoint: string, response: Response): Promise<APIResponse<T>> {
    const contentType = response.headers.get('content-type') || ''
    const isJson = contentType.includes('application/json')

    if (!response.ok) {
      let rawMessage = `HTTP error! status: ${response.status}`
      if (isJson) {
        try {
          const payload = await response.json()
          rawMessage = describeErrorPayload(payload, rawMessage)
        } catch {
          // fall back to default message
        }
      }
      throw new APIClientError(sanitizeUserFacingErrorMessage(rawMessage, { endpoint, status: response.status }), {
        endpoint,
        rawMessage,
        status: response.status,
      })
    }

    if (!isJson) {
      return { data: undefined as T }
    }

    const data = (await response.json()) as T
    return { data }
  }

  private resolveCacheKey(endpoint: string): string {
    return `${this.resolveBaseURL()}${endpoint}`
  }

  private resolveGetCacheTtlMs(endpoint: string): number {
    const rule = GET_CACHE_RULES.find((candidate) => candidate.pattern.test(endpoint))
    return rule?.ttlMs ?? 0
  }

  private readCachedResponse<T>(endpoint: string): APIResponse<T> | null {
    const ttlMs = this.resolveGetCacheTtlMs(endpoint)
    if (ttlMs <= 0) {
      return null
    }

    const cacheKey = this.resolveCacheKey(endpoint)
    const cached = this.responseCache.get(cacheKey)
    if (!cached) {
      return null
    }

    if (cached.expiresAt <= Date.now()) {
      this.responseCache.delete(cacheKey)
      return null
    }

    return cached.response as APIResponse<T>
  }

  private writeCachedResponse<T>(endpoint: string, response: APIResponse<T>): void {
    const ttlMs = this.resolveGetCacheTtlMs(endpoint)
    if (ttlMs <= 0 || response.error) {
      return
    }

    const cacheKey = this.resolveCacheKey(endpoint)
    this.responseCache.set(cacheKey, {
      expiresAt: Date.now() + ttlMs,
      response: response as APIResponse<unknown>,
    })
  }

  private invalidateResponseCache(): void {
    this.responseCache.clear()
  }

  private async request<T>(endpoint: string, options: RequestInit = {}): Promise<APIResponse<T>> {
    const method = String(options.method || 'GET').toUpperCase()
    if (isDemoMode() && !isDemoApiEndpointAllowed(endpoint, method)) {
      return { error: demoModeRestrictionMessage() }
    }

    if (isDemoMode()) {
      const mockedResponse = await handleBrowserDemoApiRequest<T>(endpoint, options, getPublicDemoSessionId())
      if (mockedResponse) {
        return mockedResponse
      }
    }

    if (method === 'GET') {
      const cached = this.readCachedResponse<T>(endpoint)
      if (cached) {
        return cached
      }
    } else {
      this.invalidateResponseCache()
    }

    try {
      const response = await fetch(`${this.resolveBaseURL()}${endpoint}`, {
        ...options,
        headers: this.buildHeaders(options),
      })
      const parsed = await this.parseResponse<T>(endpoint, response)
      if (method === 'GET') {
        this.writeCachedResponse(endpoint, parsed)
      }
      return parsed
    } catch (error) {
      if (error instanceof APIClientError) {
        if (shouldLogApiClientErrors()) {
          console.warn(`API request failed: ${endpoint}`, {
            status: error.status,
            rawMessage: error.rawMessage,
            userMessage: error.message,
          })
        }
        return { error: error.message }
      }

      if (shouldLogApiClientErrors()) {
        console.warn(`API request failed: ${endpoint}`, error)
      }
      return {
        error: sanitizeUserFacingErrorMessage(error instanceof Error ? error.message : 'Unknown error', { endpoint }),
      }
    }
  }

  async get<T>(endpoint: string): Promise<APIResponse<T>> {
    return this.request<T>(endpoint, { method: 'GET' })
  }

  async post<T>(endpoint: string, data?: unknown): Promise<APIResponse<T>> {
    return this.request<T>(endpoint, {
      method: 'POST',
      body: data === undefined ? undefined : isFormData(data) ? data : JSON.stringify(data),
    })
  }

  async put<T>(endpoint: string, data?: unknown): Promise<APIResponse<T>> {
    return this.request<T>(endpoint, {
      method: 'PUT',
      body: data === undefined ? undefined : isFormData(data) ? data : JSON.stringify(data),
    })
  }

  async delete<T>(endpoint: string): Promise<APIResponse<T>> {
    return this.request<T>(endpoint, { method: 'DELETE' })
  }
}

export const apiClient = new APIClient()
export { APIClient }

export const healthAPI = {
  async checkEngine(engine: string): Promise<APIResponse<HealthResponse>> {
    return apiClient.get<HealthResponse>(`/${engine}/health`)
  },

  async getCapabilities(engine: string): Promise<APIResponse<CapabilitiesResponse>> {
    return apiClient.get<CapabilitiesResponse>(`/${engine}/capabilities`)
  },
}
