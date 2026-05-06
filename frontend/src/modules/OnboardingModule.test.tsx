/* @vitest-environment jsdom */
import React, { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { OnboardingModule } from './OnboardingModule'
import { useAppStore } from '../state/appStore'
import {
  isOnboardingFirstRun,
  loadOnboardingState,
  resetOnboardingState,
} from '../state/onboardingState'

type MockResponseInit = {
  ok: boolean
  status: number
  payload?: unknown
  blobText?: string
}

function createMockResponse(init: MockResponseInit): Response {
  return {
    ok: init.ok,
    status: init.status,
    json: async () => init.payload ?? {},
    blob: async () => new Blob([init.blobText ?? ''], { type: 'application/octet-stream' }),
  } as Response
}

function installOnboardingFetchMock() {
  const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
    const url = String(input)

    if (url.endsWith('/projects')) {
      return createMockResponse({
        ok: true,
        status: 200,
        payload: {
          project_id: 'PRJ_ONBOARD_001',
          name: 'Projeto Onboarding',
          status: 'created',
        },
      })
    }

    if (url.endsWith('/samples/latest.ifc')) {
      return createMockResponse({
        ok: true,
        status: 200,
        blobText: 'ISO-10303-21;\nEND-ISO-10303-21;',
      })
    }

    if (url.endsWith('/mercurio/importIFC')) {
      return createMockResponse({
        ok: true,
        status: 200,
        payload: {
          ok: true,
          import_id: 'IMPORT_ONBOARD_001',
          filename: 'latest.ifc',
        },
      })
    }

    if (url.endsWith('/vesta/scene/from_mercurio_import')) {
      return createMockResponse({
        ok: true,
        status: 200,
        payload: {
          ok: true,
          created_counts: { walls: 1 },
        },
      })
    }

    return createMockResponse({ ok: false, status: 404 })
  })

  vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)
  return fetchMock
}

describe('OnboardingModule', () => {
  let container: HTMLDivElement
  let root: Root | null

  beforeEach(() => {
    resetOnboardingState()
    useAppStore.setState({ activeModule: 'onboarding' } as any)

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
    resetOnboardingState()
    useAppStore.setState({ activeModule: 'vesta' } as any)
  })

  const renderModule = async () => {
    root = createRoot(container)
    await act(async () => {
      root?.render(<OnboardingModule />)
    })
  }

  const flush = async () => {
    await act(async () => {
      await Promise.resolve()
    })
  }

  it('detects first run', () => {
    resetOnboardingState()
    expect(isOnboardingFirstRun()).toBe(true)
  })

  it('starts wizard on first step', async () => {
    await renderModule()
    expect(container.textContent).toContain('Bem-vindo ao Aurion BIM')
    expect(container.textContent).toContain('Iniciar onboarding')
  })

  it('creates first project and advances to import step', async () => {
    installOnboardingFetchMock()
    await renderModule()

    const startButton = Array.from(container.querySelectorAll('button')).find(
      (button) => button.textContent?.includes('Iniciar onboarding')
    )
    expect(startButton).toBeTruthy()

    await act(async () => {
      startButton?.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })

    const projectInput = container.querySelector('input[name="projectName"]') as HTMLInputElement
    expect(projectInput).toBeTruthy()

    await act(async () => {
      projectInput.value = 'Projeto Teste Onboarding'
      projectInput.dispatchEvent(new Event('input', { bubbles: true }))
    })

    const form = container.querySelector('[data-testid="onboarding-create-project-form"]') as HTMLFormElement
    await act(async () => {
      form.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }))
    })

    await flush()
    expect(container.textContent).toContain('Projeto alvo')
    expect(container.textContent).toContain('PRJ_ONBOARD_001')
  })

  it('finishes flow and opens editor module', async () => {
    installOnboardingFetchMock()
    await renderModule()

    const clickByText = async (text: string) => {
      const button = Array.from(container.querySelectorAll('button')).find((b) =>
        b.textContent?.includes(text)
      )
      expect(button).toBeTruthy()
      await act(async () => {
        button?.dispatchEvent(new MouseEvent('click', { bubbles: true }))
      })
      await flush()
    }

    await clickByText('Iniciar onboarding')

    const projectInput = container.querySelector('input[name="projectName"]') as HTMLInputElement
    await act(async () => {
      projectInput.value = 'Projeto Final'
      projectInput.dispatchEvent(new Event('input', { bubbles: true }))
    })

    const form = container.querySelector('[data-testid="onboarding-create-project-form"]') as HTMLFormElement
    await act(async () => {
      form.dispatchEvent(new Event('submit', { bubbles: true, cancelable: true }))
    })
    await flush()

    await clickByText('Importar modelo exemplo')
    await clickByText('Abrir editor')

    const state = loadOnboardingState()
    expect(state.completed).toBe(true)
    expect(state.firstRun).toBe(false)
    expect(useAppStore.getState().activeModule).toBe('vesta')
  })
})
