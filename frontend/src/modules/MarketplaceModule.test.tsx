/* @vitest-environment jsdom */
import React, { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { MarketplaceModule } from './MarketplaceModule'

function createJsonResponse(payload: unknown, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => payload,
  } as Response
}

function installMarketplaceFetchMock(
  pluginsPayload: unknown = { detail: 'not found' },
  pluginsStatus = 404
) {
  const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
    const url = String(input)

    if (url.endsWith('/plugins/list')) {
      return createJsonResponse(pluginsPayload, pluginsStatus)
    }
    if (url.endsWith('/plugins/install')) {
      return createJsonResponse({ detail: 'not found' }, 404)
    }
    if (url.endsWith('/plugins/execute')) {
      return createJsonResponse({ detail: 'not found' }, 404)
    }

    return createJsonResponse({ detail: 'not found' }, 404)
  })

  vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)
  return fetchMock
}

describe('MarketplaceModule', () => {
  let container: HTMLDivElement
  let root: Root | null

  beforeEach(() => {
    container = document.createElement('div')
    document.body.appendChild(container)
    root = null
    vi.unstubAllGlobals()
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
  })

  const renderModule = async () => {
    root = createRoot(container)
    await act(async () => {
      root?.render(<MarketplaceModule />)
    })
  }

  const flush = async () => {
    await act(async () => {
      await Promise.resolve()
    })
  }

  it('renders plugin list', async () => {
    installMarketplaceFetchMock(
      {
        plugins: [
          {
            name: 'energy_optimizer',
            version: '1.2.0',
            author: 'Aurion',
            description: 'Optimization plugin',
            entrypoint: 'plugins.energy_optimizer.run',
          },
        ],
      },
      200
    )

    await renderModule()
    await flush()

    expect(container.textContent).toContain('energy_optimizer')
    expect(container.textContent).toContain('Optimization plugin')
  })

  it('supports simulated plugin install', async () => {
    installMarketplaceFetchMock()

    await renderModule()
    await flush()

    const installButton = Array.from(container.querySelectorAll('button')).find((button) =>
      button.textContent?.includes('Install')
    )
    expect(installButton).toBeTruthy()

    await act(async () => {
      installButton?.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })
    await flush()

    expect(container.textContent).toContain('marcado como instalado')
    expect(container.textContent).toContain('Installed')
  })

  it('supports simulated plugin execution', async () => {
    installMarketplaceFetchMock()

    await renderModule()
    await flush()

    const installButton = Array.from(container.querySelectorAll('button')).find((button) =>
      button.textContent?.includes('Install')
    )
    if (installButton) {
      await act(async () => {
        installButton.dispatchEvent(new MouseEvent('click', { bubbles: true }))
      })
      await flush()
    }

    const executeButton = Array.from(container.querySelectorAll('button')).find((button) =>
      button.textContent?.includes('Execute plugin')
    )
    expect(executeButton).toBeTruthy()

    await act(async () => {
      executeButton?.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })
    await flush()

    expect(container.textContent).toContain('Execucao simulada')
  })
})
