import type { ModuleType } from '@/types'

export type AppMode = 'full' | 'demo'

export const BUILD_APP_MODE: AppMode =
  normalizeAppMode(import.meta.env.VITE_AURION_APP_MODE) ??
  (import.meta.env.VITE_AURION_PUBLIC_DEMO === 'true' ? 'demo' : 'full')

export const IS_DEMO_BUILD = BUILD_APP_MODE === 'demo'

export const DEMO_MODULES: ModuleType[] = ['vesta', 'lares', 'naiade', 'saturno']

const DEMO_ALLOWED_API_PREFIXES = [
  '/health',
  '/api/health',
  '/demo/',
  '/feedback',
  '/licensing/',
  '/catalog/',
  '/vesta/',
  '/lares/',
  '/interior/',
  '/naiade/',
  '/saturno/',
]

const DEMO_READONLY_MOCK_PREFIXES = [
  '/projects',
  '/templates',
  '/registry',
  '/system',
  '/core',
  '/abnt',
  '/docs',
  '/engines',
  '/engine',
  '/events',
  '/collaboration',
  '/coordination',
  '/reviews',
]

const DEMO_BLOCKED_PRIVATE_PREFIXES = [
  '/admin',
  '/plugins',
  '/marketplace',
  '/mercurio',
  '/topos',
  '/flora',
  '/jupiter',
  '/electrical',
  '/netuno',
  '/hydraulic',
  '/vulcano',
  '/structural',
  '/apolo',
  '/apollo',
  '/urban',
  '/athena',
  '/minerva',
  '/atlas',
  '/chronos',
  '/hermes',
  '/gaia',
  '/hephaestus',
]

export function normalizeAppMode(value?: string | null): AppMode | null {
  const normalized = String(value || '').trim().toLowerCase()
  if (normalized === 'demo' || normalized === 'public_demo' || normalized === 'hf_demo') {
    return 'demo'
  }
  if (normalized === 'full' || normalized === 'desktop' || normalized === 'static' || normalized === 'browser') {
    return 'full'
  }
  return null
}

export function getRuntimeAppMode(): AppMode {
  if (typeof window === 'undefined') {
    return BUILD_APP_MODE
  }

  const runtimeConfig = window.__AURION_RUNTIME_CONFIG__
  const configuredAppMode = normalizeAppMode(runtimeConfig?.appMode)
  if (configuredAppMode) {
    return configuredAppMode
  }

  const configuredRuntimeMode = String(runtimeConfig?.runtimeMode || '').trim().toLowerCase()
  if (configuredRuntimeMode === 'public_demo' || configuredRuntimeMode === 'demo' || configuredRuntimeMode === 'hf_demo') {
    return 'demo'
  }

  const params = new URLSearchParams(window.location.search)
  const queryMode = normalizeAppMode(params.get('appMode') || params.get('mode'))
  if (queryMode) {
    return queryMode
  }

  if (params.get('demo') === 'public' || params.get('demo') === 'true') {
    return 'demo'
  }

  const hostname = String(window.location.hostname || '').toLowerCase()
  if (hostname.endsWith('.hf.space')) {
    return 'demo'
  }

  return BUILD_APP_MODE
}

export function isDemoMode(): boolean {
  return getRuntimeAppMode() === 'demo'
}

export function isDemoModule(moduleId: ModuleType | string | null | undefined): moduleId is ModuleType {
  return DEMO_MODULES.includes(String(moduleId || '') as ModuleType)
}

function normalizeEndpoint(endpoint: string): string {
  const value = String(endpoint || '').trim()
  if (!value) {
    return '/'
  }
  if (value.startsWith('http://') || value.startsWith('https://')) {
    try {
      return new URL(value).pathname || '/'
    } catch {
      return value
    }
  }
  return value.startsWith('/') ? value : `/${value}`
}

function matchesPrefix(endpoint: string, prefixes: string[]): boolean {
  return prefixes.some((prefix) => endpoint === prefix || endpoint.startsWith(prefix))
}

export function isDemoApiEndpointAllowed(endpoint: string, method = 'GET'): boolean {
  const normalizedEndpoint = normalizeEndpoint(endpoint)
  const normalizedMethod = String(method || 'GET').toUpperCase()

  if (matchesPrefix(normalizedEndpoint, DEMO_BLOCKED_PRIVATE_PREFIXES)) {
    return false
  }

  if (matchesPrefix(normalizedEndpoint, DEMO_ALLOWED_API_PREFIXES)) {
    return true
  }

  if (normalizedMethod === 'GET' && matchesPrefix(normalizedEndpoint, DEMO_READONLY_MOCK_PREFIXES)) {
    return true
  }

  return false
}

export function demoModeRestrictionMessage(): string {
  return 'Esta acao nao esta disponivel no modo demo.'
}
