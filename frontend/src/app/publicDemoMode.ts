import type { ModuleType } from '@/types'
import { DEMO_MODULES, getRuntimeAppMode, isDemoModule } from './appMode'

export const PUBLIC_DEMO_MODULES: ModuleType[] = DEMO_MODULES

export function isPublicDemoMode(): boolean {
  return getRuntimeAppMode() === 'demo'
}

export function isPublicDemoModule(moduleId: ModuleType | string | null | undefined): moduleId is ModuleType {
  return isDemoModule(moduleId)
}

export function getPublicDemoSessionId(): string {
  if (typeof window === 'undefined') {
    return 'server'
  }

  const storageKey = 'aurion.publicDemo.sessionId'
  const existing = window.sessionStorage.getItem(storageKey)
  if (existing) {
    return existing
  }

  const generated =
    typeof window.crypto?.randomUUID === 'function'
      ? window.crypto.randomUUID()
      : `demo-${Date.now()}-${Math.random().toString(36).slice(2)}`
  window.sessionStorage.setItem(storageKey, generated)
  return generated
}

export function resetPublicDemoClientState(): void {
  if (typeof window === 'undefined') {
    return
  }

  const sessionKeys = [
    'aurion.publicDemo.sessionId',
    'aurion.clarity-lock.released.vesta',
    'aurion.clarity-lock.released.interior',
    'aurion.clarity-lock.released.lares',
    'aurion.clarity-lock.released.naiade',
  ]
  sessionKeys.forEach((key) => window.sessionStorage.removeItem(key))

  const localPrefixes = [
    'aurion.catalog.',
    'aurion.vesta.',
    'aurion.geo.',
    'aurion.productHub.',
  ]
  const localKeys = [
    'aurion_onboarding_state_v1',
    'aurion.catalog.experience.v1',
    'aurion.vesta.pending_seed',
    'aurion.geo.site_context',
    'aurion.productHub.recentProjects.v1',
  ]

  for (let index = window.localStorage.length - 1; index >= 0; index -= 1) {
    const key = window.localStorage.key(index)
    if (!key) {
      continue
    }
    if (localKeys.includes(key) || localPrefixes.some((prefix) => key.startsWith(prefix))) {
      window.localStorage.removeItem(key)
    }
  }
}
