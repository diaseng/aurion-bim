/* @vitest-environment jsdom */
import { afterEach, describe, expect, it, vi } from 'vitest'

import { licensingAPI } from './licensing'

function createJsonResponse(payload: unknown, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => payload,
  } as Response
}

describe('licensingAPI', () => {
  afterEach(() => {
    vi.restoreAllMocks()
    vi.unstubAllGlobals()
  })

  it('reads licensing status from backend contract', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input)
        if (url.includes('/licensing/status')) {
          return createJsonResponse({
            tenant_id: 'tenant_default',
            plan: 'pro',
            license_mode: 'dev',
            license_source: 'dev_env',
            trial_active: false,
            licensed_modules: ['arquitetura', 'simulacao'],
            entitlements: {
              arquitetura: true,
              simulacao: true,
            },
            feature_enabled: true,
            source: 'store',
          })
        }
        return createJsonResponse({ detail: 'not found' }, 404)
      }) as unknown as typeof fetch
    )

    const result = await licensingAPI.getLicensingStatus()
    expect(result.source).toBe('api')
    expect(result.shell.plan).toBe('pro')
    expect(result.shell.license_mode).toBe('dev')
    expect(result.shell.entitlements.simulacao).toBe(true)
  })

  it('falls back when backend is unavailable', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => createJsonResponse({ detail: 'unavailable' }, 503)) as unknown as typeof fetch
    )

    const result = await licensingAPI.getLicensingStatus()
    expect(result.source).toBe('fallback')
    expect(result.shell.plan).toBe('trial')
    expect(typeof result.error).toBe('string')
  })

  it('creates checkout session using billing endpoint', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input)
        if (url.includes('/billing/checkout/session')) {
          return createJsonResponse({
            status: 'created',
            checkout_url: 'https://sandbox.asaas.mock/checkout/chk_mock_001',
            external_id: 'chk_mock_001',
            provider: 'asaas',
            tenant_id: 'tenant_default',
            source: 'asaas_mock',
            feature_enabled: true,
          })
        }
        return createJsonResponse({ detail: 'not found' }, 404)
      }) as unknown as typeof fetch
    )

    const result = await licensingAPI.createCheckoutSession({
      plan: 'pro',
      billing_cycle: 'monthly',
      customer: {
        name: 'Test User',
        email: 'test@aurion.local',
        cpfCnpj: '00000000000',
      },
    })
    expect(result.status).toBe('created')
    expect(result.provider).toBe('asaas')
    expect(result.checkout_url).toContain('/checkout/')
  })
})
