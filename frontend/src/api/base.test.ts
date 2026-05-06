/* @vitest-environment jsdom */
import { afterEach, describe, expect, it } from 'vitest'

import { resolveApiBaseUrl } from './base'

describe('resolveApiBaseUrl', () => {
  afterEach(() => {
    delete window.__AURION_RUNTIME_CONFIG__
  })

  it('prefers runtime config injected before app boot', () => {
    window.__AURION_RUNTIME_CONFIG__ = {
      apiBaseUrl: 'http://127.0.0.1:8000/',
    }
    expect(resolveApiBaseUrl()).toBe('http://127.0.0.1:8000')
  })

  it('falls back to local desktop backend when runtime config is not ready yet', () => {
    window.history.replaceState({}, '', '/?panel=hub')
    expect(resolveApiBaseUrl()).toBe(`http://${window.location.hostname}:8000`)
  })
})
