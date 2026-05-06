import { getRuntimeAppMode } from '@/app/appMode'

declare global {
  interface Window {
    __AURION_RUNTIME_CONFIG__?: {
      apiBaseUrl?: string
      desktopMode?: boolean
      runtimeMode?: string
      appMode?: string
      disablePrivateApis?: boolean
      mockBackend?: boolean
      browserMockBackend?: boolean
    }
  }
}

function normalizeBaseUrl(value: string | undefined): string {
  const raw = String(value || '').trim()
  if (!raw || raw === '/') {
    return ''
  }
  return raw.endsWith('/') ? raw.slice(0, -1) : raw
}

function resolveRuntimeConfigBaseUrl(): string {
  if (typeof window === 'undefined') {
    return ''
  }
  return normalizeBaseUrl(window.__AURION_RUNTIME_CONFIG__?.apiBaseUrl)
}

function resolveLocalRuntimeFallbackBaseUrl(): string {
  if (typeof window === 'undefined') {
    return ''
  }
  const host = String(window.location.hostname || '').trim().toLowerCase()
  if (host !== '127.0.0.1' && host !== 'localhost') {
    return ''
  }
  const protocol = window.location.protocol === 'https:' ? 'https:' : 'http:'
  return `${protocol}//${host}:8000`
}

export function resolveApiBaseUrl(): string {
  if (getRuntimeAppMode() === 'demo') {
    return resolveRuntimeConfigBaseUrl()
  }

  return (
    resolveRuntimeConfigBaseUrl() ||
    normalizeBaseUrl(import.meta.env.VITE_API_BASE_URL) ||
    resolveLocalRuntimeFallbackBaseUrl()
  )
}
