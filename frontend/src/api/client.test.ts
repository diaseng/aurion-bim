/* @vitest-environment jsdom */
import { afterEach, describe, expect, it, vi } from 'vitest'

import { APIClient, sanitizeUserFacingErrorMessage } from './client'

function createJsonResponse(payload: unknown, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    headers: new Headers({ 'content-type': 'application/json' }),
    json: async () => payload,
  } as Response
}

describe('APIClient response cache', () => {
  afterEach(() => {
    vi.restoreAllMocks()
    vi.unstubAllGlobals()
  })

  it('reuses short-lived cached GET responses for safe endpoints', async () => {
    const fetchMock = vi.fn(async () => createJsonResponse({ items: [{ id: 'A1' }] }))
    vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)

    const client = new APIClient('http://127.0.0.1:8000')
    const first = await client.get<{ items: Array<{ id: string }> }>('/vesta/library/catalog')
    const second = await client.get<{ items: Array<{ id: string }> }>('/vesta/library/catalog')

    expect(first.data?.items[0]?.id).toBe('A1')
    expect(second.data?.items[0]?.id).toBe('A1')
    expect(fetchMock).toHaveBeenCalledTimes(1)
  })

  it('invalidates cached GET responses after a mutation request', async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(createJsonResponse({ items: [{ id: 'A1' }] }))
      .mockResolvedValueOnce(createJsonResponse({ ok: true }))
      .mockResolvedValueOnce(createJsonResponse({ items: [{ id: 'A2' }] }))
    vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)

    const client = new APIClient('http://127.0.0.1:8000')
    const first = await client.get<{ items: Array<{ id: string }> }>('/vesta/library/catalog')
    await client.post('/vesta/library/placements', { asset_id: 'A1' })
    const second = await client.get<{ items: Array<{ id: string }> }>('/vesta/library/catalog')

    expect(first.data?.items[0]?.id).toBe('A1')
    expect(second.data?.items[0]?.id).toBe('A2')
    expect(fetchMock).toHaveBeenCalledTimes(3)
  })

  it('sanitizes backend 404 details before surfacing them', async () => {
    const fetchMock = vi.fn(async () =>
      createJsonResponse({ detail: 'No revisions found for project TEST_FLOW' }, 404)
    )
    vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)

    const client = new APIClient('http://127.0.0.1:8000')
    const response = await client.get('/projects/TEST_FLOW/revisions')

    expect(response.error).toBe('Nenhuma revisao pronta foi encontrada para este projeto. Atualize o contexto ou volte ao Vesta.')
  })

  it('maps raw transport failures to a friendly product message', () => {
    expect(sanitizeUserFacingErrorMessage('Failed to fetch', { endpoint: '/vesta/walls' })).toBe(
      'Servico indisponivel no momento. Tente novamente em instantes.'
    )
  })
})
