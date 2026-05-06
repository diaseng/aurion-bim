/* @vitest-environment jsdom */
import React, { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { renderToStaticMarkup } from 'react-dom/server'
import { beforeEach, afterEach, describe, expect, it, vi } from 'vitest'

import { AdminModule } from './AdminModule'
import { adminAPI } from '../api/admin'
import { AdminDashboard } from '../components/admin/AdminDashboard'
import { AdminProjects } from '../components/admin/AdminProjects'
import { AdminEngines } from '../components/admin/AdminEngines'
import {
  clearAdminSessionToken,
  getAdminSessionToken,
} from '../state/adminSession'

function createJsonResponse(payload: unknown, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => payload,
  } as Response
}

function mockAdminFetch(statusByPath: Record<string, { status: number; body: unknown }>) {
  const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
    const url = String(input)
    const matchedEntry = Object.entries(statusByPath).find(([path]) => url.endsWith(path))
    if (!matchedEntry) {
      return createJsonResponse({ detail: 'not found' }, 404)
    }
    const [, config] = matchedEntry
    return createJsonResponse(config.body, config.status)
  })
  vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)
  return fetchMock
}

describe('Admin UI foundation', () => {
  let container: HTMLDivElement
  let root: Root | null

  beforeEach(() => {
    container = document.createElement('div')
    document.body.appendChild(container)
    root = null
    vi.unstubAllGlobals()
    clearAdminSessionToken()
  })

  afterEach(() => {
    if (root) {
      act(() => {
        root?.unmount()
      })
    }
    container.remove()
    vi.restoreAllMocks()
    vi.unstubAllGlobals()
    clearAdminSessionToken()
  })

  const renderComponent = async (component: React.ReactElement) => {
    root = createRoot(container)
    await act(async () => {
      root?.render(component)
    })
  }

  const flushEffects = async () => {
    await act(async () => {
      await Promise.resolve()
    })
  }

  it('blocks admin screen without token', async () => {
    const fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)

    await renderComponent(<AdminModule />)

    expect(container.textContent).toContain('Admin Login')
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('saves admin token on login', async () => {
    mockAdminFetch({
      '/admin/system/health': {
        status: 200,
        body: {
          status: 'ok',
          orchestrator: 'backend_orchestrator',
          engines: { vesta: { ok: true, status: 200 } },
          version: '0.1.0',
          uptime: '10s',
        },
      },
      '/admin/metrics/basic': {
        status: 200,
        body: { projects_total: 3, engines_total: 1, active_jobs: 0 },
      },
      '/admin/engines': {
        status: 200,
        body: { engines: [{ name: 'vesta', status: 'online' }] },
      },
      '/admin/projects': {
        status: 200,
        body: { projects: [{ project_id: 'P1', name: 'Projeto', created_at: '2026-03-10', status: 'created' }] },
      },
    })

    await renderComponent(<AdminModule />)

    const tokenInput = container.querySelector('input[name="adminToken"]') as HTMLInputElement
    expect(tokenInput).toBeTruthy()

    await act(async () => {
      tokenInput.value = 'secure-admin-token'
      tokenInput.dispatchEvent(new Event('input', { bubbles: true }))
    })

    const loginForm = container.querySelector('[data-testid="admin-login-form"]') as HTMLFormElement
    await act(async () => {
      loginForm.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }))
    })

    await flushEffects()

    expect(getAdminSessionToken()).toBe('secure-admin-token')
  })

  it('sends Bearer token on admin calls', async () => {
    const fetchMock = vi.fn(async (_input: RequestInfo | URL, init?: RequestInit) => {
      return createJsonResponse(
        {
          status: 'ok',
          orchestrator: 'backend_orchestrator',
          engines: {},
          version: '0.1.0',
          uptime: '1s',
        },
        200
      )
    })
    vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)

    await adminAPI.getSystemHealth('token-abc')

    expect(fetchMock).toHaveBeenCalledTimes(1)
    const options = fetchMock.mock.calls[0][1] as RequestInit
    expect(options.headers).toMatchObject({
      Authorization: 'Bearer token-abc',
    })
  })

  it('clears session and returns to login on 401', async () => {
    sessionStorage.setItem('aurion_admin_token', 'invalid-token')
    mockAdminFetch({
      '/admin/system/health': { status: 401, body: { detail: 'Unauthorized' } },
      '/admin/metrics/basic': { status: 401, body: { detail: 'Unauthorized' } },
      '/admin/engines': { status: 401, body: { detail: 'Unauthorized' } },
      '/admin/projects': { status: 401, body: { detail: 'Unauthorized' } },
    })

    await renderComponent(<AdminModule />)
    await flushEffects()

    expect(getAdminSessionToken()).toBeNull()
    expect(container.textContent).toContain('Admin Login')
    expect(container.textContent).toContain('Sessao administrativa expirada')
  })

  it('renders dashboard with valid payload', () => {
    const html = renderToStaticMarkup(
      <AdminDashboard
        health={{
          status: 'ok',
          orchestrator: 'backend_orchestrator',
          engines: {
            vesta: { ok: true, status: 200 },
            saturno: { ok: false, status: 500 },
          },
          version: '0.1.0',
          uptime: '120s',
        }}
        metrics={{ projects_total: 12, engines_total: 4, active_jobs: 2 }}
      />
    )

    expect(html).toContain('backend_orchestrator')
    expect(html).toContain('Projects total')
    expect(html).toContain('12')
  })

  it('renders projects list', () => {
    const html = renderToStaticMarkup(
      <AdminProjects
        projects={[
          {
            project_id: 'PRJ-001',
            name: 'Hospital Central',
            created_at: '2026-03-10T00:00:00Z',
            status: 'created',
          },
        ]}
      />
    )

    expect(html).toContain('PRJ-001')
    expect(html).toContain('Hospital Central')
  })

  it('renders engines list', () => {
    const html = renderToStaticMarkup(
      <AdminEngines
        engines={[
          { name: 'vesta', status: 'online' },
          { name: 'saturno', status: 'offline' },
        ]}
      />
    )

    expect(html).toContain('vesta')
    expect(html).toContain('offline')
  })
})
