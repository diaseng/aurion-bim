/* @vitest-environment jsdom */
import React, { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { ProductHubModule } from './ProductHubModule'
import { PENDING_VESTA_SEED_STORAGE_KEY } from './shared/vestaSeedBridge'
import { useAppStore } from '@/state/appStore'
import { resetLicensingState } from '@/state/licensingState'

function createJsonResponse(payload: unknown, status = 200): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    headers: {
      get: (name: string) => (name.toLowerCase() === 'content-type' ? 'application/json' : null),
    },
    json: async () => payload,
  } as Response
}

function parseJsonBody(init?: RequestInit): Record<string, unknown> {
  if (typeof init?.body !== 'string' || !init.body) {
    return {}
  }
  try {
    return JSON.parse(init.body) as Record<string, unknown>
  } catch {
    return {}
  }
}

interface LicensingMockRoutes {
  statusResponses?: Array<{ payload: unknown; status?: number }>
  trialResponse?: { payload: unknown; status?: number }
  planResponse?: { payload: unknown; status?: number }
  checkResponse?: { payload: unknown; status?: number }
  checkoutResponse?: { payload: unknown; status?: number }
  cancelResponse?: { payload: unknown; status?: number }
  sceneDefaultResponse?: { payload: unknown; status?: number }
  projectRevisionsResponse?: { payload: unknown; status?: number }
  vestaLoadResponse?: { payload: unknown; status?: number }
}

const DEFAULT_STATUS_PAYLOAD = {
  tenant_id: 'tenant_default',
  plan: 'trial',
  trial_active: true,
  days_remaining: 14,
  licensed_modules: ['arquitetura', 'orcamento', 'ifc'],
  entitlements: {
    arquitetura: true,
    orcamento: true,
    ifc: true,
    mep: false,
    simulacao: false,
    paisagismo: false,
    terreno: false,
    interiores: false,
    solar: false,
    esportes: false,
  },
  feature_enabled: true,
}

function installLicensingFetchMock(routes: LicensingMockRoutes = {}) {
  let statusIndex = 0
  const statusResponses = routes.statusResponses || [{ payload: DEFAULT_STATUS_PAYLOAD, status: 200 }]

  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input)
    const method = String(init?.method || 'GET').toUpperCase()

    if (url.includes('/licensing/status') && method === 'GET') {
      const response =
        statusResponses[Math.min(statusIndex++, statusResponses.length - 1)] || {
          payload: DEFAULT_STATUS_PAYLOAD,
          status: 200,
        }
      return createJsonResponse(response.payload, response.status ?? 200)
    }

    if (url.includes('/licensing/trial/start') && method === 'POST') {
      const response = routes.trialResponse || { payload: DEFAULT_STATUS_PAYLOAD, status: 200 }
      return createJsonResponse(response.payload, response.status ?? 200)
    }

    if (url.includes('/licensing/plan/update') && method === 'POST') {
      const response = routes.planResponse || { payload: DEFAULT_STATUS_PAYLOAD, status: 200 }
      return createJsonResponse(response.payload, response.status ?? 200)
    }

    if (url.includes('/licensing/check') && method === 'POST') {
      const response = routes.checkResponse || {
        payload: {
          tenant_id: 'tenant_default',
          module: 'simulacao',
          allowed: false,
          reason: 'module_not_in_plan',
          plan: 'trial',
          trial_active: true,
          feature_enabled: true,
          source: 'store',
        },
        status: 200,
      }
      return createJsonResponse(response.payload, response.status ?? 200)
    }

    if (url.includes('/billing/checkout/session') && method === 'POST') {
      const response = routes.checkoutResponse || {
        payload: {
          status: 'created',
          checkout_url: 'https://sandbox.asaas.mock/checkout/chk_mock_001',
          external_id: 'chk_mock_001',
          provider: 'asaas',
          tenant_id: 'tenant_default',
          source: 'asaas_mock',
          feature_enabled: true,
        },
        status: 200,
      }
      return createJsonResponse(response.payload, response.status ?? 200)
    }

    if (url.includes('/billing/subscriptions/cancel') && method === 'POST') {
      const response = routes.cancelResponse || {
        payload: {
          status: 'canceled',
          tenant_id: 'tenant_default',
          plan: 'pro',
          pending_plan: null,
          payment_status: 'canceled',
          commercial_status: 'canceled',
          billing_cycle: 'monthly',
          amount: 299,
          currency: 'BRL',
          provider: 'asaas',
          next_due_date: '2026-06-17',
          feature_enabled: true,
        },
        status: 200,
      }
      return createJsonResponse(response.payload, response.status ?? 200)
    }

    if (url.includes('/templates/examples/casa_moderna') && method === 'GET') {
      return createJsonResponse(
        {
          ok: true,
          item: {
            seed_id: 'tpl_casa_moderna_seed',
            template_id: 'casa_moderna',
            label: 'Casa moderna',
            source_type: 'template_payload',
            project: { id: 'tpl_casa_moderna', name: 'Casa moderna', use_type: 'residential' },
            levels: [{ id: 'L1', name: 'Terreo', elevation_m: 0 }],
            walls: [],
            slabs: [],
            module_handoffs: [{ module: 'vesta', status: 'ready' }],
          },
        },
        200
      )
    }

    if (url.includes('/templates/examples') && method === 'GET') {
      return createJsonResponse(
        {
          ok: true,
          items: [
            {
              template_id: 'casa_moderna',
              label: 'Casa moderna',
              source_path: 'examples/templates/casa_moderna.json',
              domain: 'architecture',
              use_type: 'residential',
              level_count: 2,
              wall_count: 4,
              zone_count: 2,
              module_handoffs: ['vesta', 'saturno', 'flora'],
            },
          ],
          count: 1,
        },
        200
      )
    }

    if (url.includes('/catalog/items') && method === 'GET') {
      return createJsonResponse(
        {
          registry_id: 'test_catalog_registry',
          generated_at: '2026-03-23T00:00:00Z',
          items: [
            {
              id: 'pilot_deck_modular_wood',
              item_id: 'pilot_deck_modular_wood',
              name: 'Deck modular de madeira',
              category: 'deck',
              discipline: 'flora',
              family_type: 'deck_modular',
              version: 'v1',
              proxy_type: 'deck',
              default_parameters: {},
              asset_representations: {},
              preview_asset: null,
              tags: ['deck', 'outdoor'],
              source_type: 'landscape_catalog_pilot',
              placeholder: false,
              generation_metadata: {},
            },
          ],
          count: 1,
        },
        200
      )
    }

    if (url.endsWith('/projects') && method === 'POST') {
      const body = parseJsonBody(init)
      const projectName =
        typeof body.name === 'string' && body.name.trim().length > 0 ? body.name : 'Novo Projeto'
      const projectDescription =
        typeof body.description === 'string' && body.description.trim().length > 0
          ? body.description
          : undefined
      return createJsonResponse(
        {
          message: 'Project created',
          project_id: 'prj_hub_001',
          name: projectName,
          created_at: '2026-03-24T10:00:00Z',
          project: {
            id: 'prj_hub_001',
            project_id: 'prj_hub_001',
            name: projectName,
            description: projectDescription,
            created_at: '2026-03-24T10:00:00Z',
            updated_at: '2026-03-24T10:00:00Z',
            tenant_id: 'local',
          },
        },
        200
      )
    }

    if (url.includes('/projects/prj_hub_001/revisions') && method === 'GET') {
      const response = routes.projectRevisionsResponse || { payload: [], status: 200 }
      return createJsonResponse(response.payload, response.status ?? 200)
    }

    if (url.includes('/vesta/projects/prj_hub_001/load') && method === 'POST') {
      const response = routes.vestaLoadResponse || {
        payload: { ok: true, project_id: 'prj_hub_001', revision_id: 'r0001' },
        status: 200,
      }
      return createJsonResponse(response.payload, response.status ?? 200)
    }

    if (url.includes('/vesta/scene/default') && method === 'POST') {
      const body = parseJsonBody(init)
      const response = routes.sceneDefaultResponse || {
        payload: {
          ok: true,
          project_id: String(body.project_id || 'prj_hub_001'),
          levels: [{ id: 'L1', name: 'Nivel 01', elevation_m: 0 }],
          grids: [{ id: 'A', axis: 'X', x1: -8, y1: -8, x2: -8, y2: 8 }],
          walls: [],
        },
        status: 200,
      }
      return createJsonResponse(response.payload, response.status ?? 200)
    }

    return createJsonResponse({ detail: 'not found' }, 404)
  })

  vi.stubGlobal('fetch', fetchMock as unknown as typeof fetch)
  return fetchMock
}

describe('ProductHubModule', () => {
  let container: HTMLDivElement
  let root: Root | null

  beforeEach(() => {
    ;(globalThis as typeof globalThis & { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true
    useAppStore.setState({ activeModule: 'hub' } as any)
    resetLicensingState()
    vi.unstubAllGlobals()
    vi.stubGlobal('open', vi.fn())
    window.localStorage.clear()
    container = document.createElement('div')
    document.body.appendChild(container)
    root = null
  })

  afterEach(() => {
    if (root) {
      act(() => {
        root?.unmount()
      })
    }
    container.remove()
    window.localStorage.clear()
    vi.restoreAllMocks()
    vi.unstubAllGlobals()
    resetLicensingState()
  })

  const renderModule = async () => {
    root = createRoot(container)
    await act(async () => {
      root?.render(<ProductHubModule />)
    })
  }

  const flush = async (cycles = 2) => {
    for (let index = 0; index < cycles; index += 1) {
      await act(async () => {
        await Promise.resolve()
      })
    }
  }

  it('renders hub and loads licensing status from API', async () => {
    installLicensingFetchMock({
      statusResponses: [
        {
          payload: {
            ...DEFAULT_STATUS_PAYLOAD,
            plan: 'pro',
            trial_active: false,
            days_remaining: 0,
            licensed_modules: ['arquitetura', 'ifc', 'orcamento', 'simulacao'],
            entitlements: {
              ...DEFAULT_STATUS_PAYLOAD.entitlements,
              simulacao: true,
              mep: true,
              paisagismo: true,
              interiores: true,
              terreno: true,
            },
          },
        },
      ],
    })

    await renderModule()
    await flush()

    expect(container.textContent).toContain('Aurion BIM Product Hub')
    expect(container.querySelector('[data-testid="aurion-brand-logo"]')).toBeTruthy()
    expect(container.querySelectorAll('[data-testid^="discipline-card-"]').length).toBe(12)
    expect(container.querySelectorAll('[data-testid^="demo-card-"]').length).toBe(8)
    expect(container.textContent).toContain('source: api')
    expect(container.textContent).toContain('pro')
    expect(container.textContent).toContain('Vesta')
    expect(container.textContent).toContain('Vulcano')
    expect(container.textContent).toContain('Saturno')
    expect(container.textContent).toContain('Mercurio')
    expect(container.textContent).toContain('Novo Projeto')
    expect(container.textContent).toContain('Abrir Projeto')
    expect(container.textContent).toContain('Demo Guiada')
    expect(container.textContent).toContain('Importar terreno')
    expect(container.textContent).toContain('Gerar massa -> edificio')
    expect(container.textContent).toContain('Rodar analise')
    expect(container.textContent).toContain('Gerar custo')
    expect(container.textContent).toContain('Gerar documentacao')
    expect(container.textContent).toContain('Explorar demos, templates, modulos e comercial')
    expect(container.textContent).toContain('Demo controlada de pre-lancamento')
    expect(container.textContent).toContain('examples/go_to_market_demo.json')
    expect(container.textContent).toContain('Templates carregaveis')
    expect(container.textContent).toContain('Casa moderna')
  }, 15000)

  it('shows upgrade CTA when discipline is not entitled', async () => {
    installLicensingFetchMock({
      statusResponses: [
        {
          payload: {
            ...DEFAULT_STATUS_PAYLOAD,
            plan: 'starter',
            trial_active: false,
            days_remaining: 0,
            licensed_modules: ['arquitetura', 'orcamento', 'ifc', 'terreno'],
            entitlements: {
              ...DEFAULT_STATUS_PAYLOAD.entitlements,
              arquitetura: true,
              orcamento: true,
              ifc: true,
              terreno: true,
              simulacao: false,
            },
          },
        },
      ],
    })

    await renderModule()
    await flush()

    const structuralCard = container.querySelector('[data-testid="discipline-card-vulcano"]')
    expect(structuralCard?.textContent).toContain('upgrade para plano pro')
    expect(structuralCard?.textContent).toContain('Atualizar plano')
  })

  it('falls back safely when licensing status endpoint fails', async () => {
    installLicensingFetchMock({
      statusResponses: [{ payload: { detail: 'unavailable' }, status: 503 }],
    })

    await renderModule()
    await flush()

    expect(container.textContent).toContain('source: fallback')
    expect(container.textContent).toContain('Licensing shell em fallback local previsivel.')
    expect(container.textContent).toContain('licensing fallback ativo')
  })

  it('triggers trial start contract and refreshes state', async () => {
    const fetchMock = installLicensingFetchMock({
      statusResponses: [
        {
          payload: {
            ...DEFAULT_STATUS_PAYLOAD,
            trial_active: false,
            days_remaining: 0,
          },
        },
        {
          payload: {
            ...DEFAULT_STATUS_PAYLOAD,
            trial_active: true,
            days_remaining: 12,
          },
        },
      ],
      trialResponse: {
        payload: {
          ...DEFAULT_STATUS_PAYLOAD,
          status: 'started',
          trial_active: true,
          days_remaining: 12,
        },
      },
    })

    await renderModule()
    await flush()

    const trialButton = Array.from(container.querySelectorAll('button')).find((button) =>
      button.textContent?.includes('Iniciar trial')
    )
    expect(trialButton).toBeTruthy()

    await act(async () => {
      trialButton?.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })
    await flush()

    expect(fetchMock.mock.calls.some((call) => String(call[0]).includes('/licensing/trial/start'))).toBe(
      true
    )
  })

  it('renders legal/commercial block and premium canonical module with upgrade CTA', async () => {
    installLicensingFetchMock()

    await renderModule()
    await flush()

    const legalBlock = container.querySelector('[data-testid="hub-legal-block"]')
    expect(legalBlock).toBeTruthy()
    expect(legalBlock?.textContent).toContain('produto comercial proprietario')
    expect(legalBlock?.textContent).toContain('Frontend oficial')
    expect(legalBlock?.textContent).toContain('Backend oficial')

    const apoloCard = container.querySelector('[data-testid="discipline-card-apolo"]')
    expect(apoloCard?.textContent).toContain('Atualizar plano')
    expect(container.textContent).toContain('examples/house_project')
    expect(container.textContent).toContain('examples/small_building')
    expect(container.textContent).toContain('examples/urban_block')
  })

  it('triggers checkout session when subscribing', async () => {
    const fetchMock = installLicensingFetchMock({
      statusResponses: [
        {
          payload: {
            ...DEFAULT_STATUS_PAYLOAD,
            plan: 'starter',
            trial_active: false,
            days_remaining: 0,
          },
        },
        {
          payload: {
            ...DEFAULT_STATUS_PAYLOAD,
            plan: 'starter',
            trial_active: false,
            days_remaining: 0,
            payment_status: 'pending_payment',
            commercial_status: 'pending_payment',
          },
        },
      ],
    })

    await renderModule()
    await flush()

    const proSubscriptionCard = Array.from(container.querySelectorAll('article')).find((card) =>
      card.textContent?.includes('Starter + Simulacao')
    )
    const subscribeButton = Array.from(proSubscriptionCard?.querySelectorAll('button') || []).find(
      (button) => button.textContent?.includes('Atualizar plano')
    )
    expect(subscribeButton).toBeTruthy()

    await act(async () => {
      subscribeButton?.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })
    await flush()

    expect(
      fetchMock.mock.calls.some((call) => String(call[0]).includes('/billing/checkout/session'))
    ).toBe(true)
  })

  it('creates a real project and redirects Novo Projeto to Vesta', async () => {
    const fetchMock = installLicensingFetchMock()

    await renderModule()
    await flush()

    const createProjectButton = Array.from(container.querySelectorAll('button')).find((button) =>
      button.textContent?.includes('Novo Projeto')
    )
    expect(createProjectButton).toBeTruthy()

    await act(async () => {
      createProjectButton?.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })
    await flush(4)

    const projectCall = fetchMock.mock.calls.find((call) => String(call[0]).endsWith('/projects'))
    const sceneCall = fetchMock.mock.calls.find((call) => String(call[0]).includes('/vesta/scene/default'))

    expect(projectCall).toBeTruthy()
    expect(sceneCall).toBeTruthy()
    expect(parseJsonBody(sceneCall?.[1]).project_id).toBe('prj_hub_001')
    expect(useAppStore.getState().activeModule).toBe('vesta')
    expect(useAppStore.getState().currentProject?.id).toBe('prj_hub_001')
    expect(window.localStorage.getItem(PENDING_VESTA_SEED_STORAGE_KEY)).toBeNull()
  })

  it('loads template flow into Vesta with a cloned seed and default scene', async () => {
    const fetchMock = installLicensingFetchMock()

    await renderModule()
    await flush()

    const loadTemplateButton = Array.from(container.querySelectorAll('button')).find((button) =>
      button.textContent?.includes('Carregar no Vesta')
    )
    expect(loadTemplateButton).toBeTruthy()

    await act(async () => {
      loadTemplateButton?.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })
    await flush(5)

    const templateCall = fetchMock.mock.calls.find((call) =>
      String(call[0]).includes('/templates/examples/casa_moderna')
    )
    const projectCall = fetchMock.mock.calls.find((call) => String(call[0]).endsWith('/projects'))
    const sceneCall = fetchMock.mock.calls.find((call) => String(call[0]).includes('/vesta/scene/default'))
    const pendingSeedRaw = window.localStorage.getItem(PENDING_VESTA_SEED_STORAGE_KEY)

    expect(templateCall).toBeTruthy()
    expect(projectCall).toBeTruthy()
    expect(sceneCall).toBeTruthy()
    expect(useAppStore.getState().activeModule).toBe('vesta')
    expect(useAppStore.getState().currentProject?.id).toBe('prj_hub_001')
    expect(pendingSeedRaw).toBeTruthy()

    const pendingSeed = JSON.parse(String(pendingSeedRaw))
    expect(pendingSeed.project.id).toBe('prj_hub_001')
    expect(pendingSeed.project.name).toBe('Casa moderna')
    expect(pendingSeed.label).toContain('Casa moderna')
  })

  it('opens demo flow in Vesta and requests the default scene bootstrap', async () => {
    const fetchMock = installLicensingFetchMock()

    await renderModule()
    await flush()

    const demoCard = container.querySelector('[data-testid^="demo-card-"]')
    const demoButton = demoCard?.querySelector('button')
    expect(demoCard).toBeTruthy()
    expect(demoButton).toBeTruthy()

    await act(async () => {
      demoButton?.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })
    await flush(4)

    const projectCall = fetchMock.mock.calls.find((call) => String(call[0]).endsWith('/projects'))
    const sceneCall = fetchMock.mock.calls.find((call) => String(call[0]).includes('/vesta/scene/default'))

    expect(projectCall).toBeTruthy()
    expect(sceneCall).toBeTruthy()
    expect(useAppStore.getState().activeModule).toBe('vesta')
    expect(window.localStorage.getItem(PENDING_VESTA_SEED_STORAGE_KEY)).toBeNull()
  })

  it('reopens the current project in Vesta without creating a second project', async () => {
    const fetchMock = installLicensingFetchMock()

    await renderModule()
    await flush()

    const createProjectButton = Array.from(container.querySelectorAll('button')).find((button) =>
      button.textContent?.includes('Novo Projeto')
    )
    const openProjectButton = Array.from(container.querySelectorAll('button')).find((button) =>
      button.textContent?.includes('Abrir Projeto')
    )
    expect(createProjectButton).toBeTruthy()
    expect(openProjectButton).toBeTruthy()

    await act(async () => {
      createProjectButton?.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })
    await flush(4)

    await act(async () => {
      openProjectButton?.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })
    await flush(4)

    const projectCalls = fetchMock.mock.calls.filter((call) => String(call[0]).endsWith('/projects'))
    const sceneCalls = fetchMock.mock.calls.filter((call) =>
      String(call[0]).includes('/vesta/scene/default')
    )

    expect(projectCalls).toHaveLength(1)
    expect(sceneCalls).toHaveLength(2)
    expect(parseJsonBody(sceneCalls[1]?.[1]).project_id).toBe('prj_hub_001')
    expect(useAppStore.getState().activeModule).toBe('vesta')
    expect(useAppStore.getState().currentProject?.id).toBe('prj_hub_001')
  })

  it('keeps the user in the hub when Vesta scene bootstrap fails', async () => {
    const fetchMock = installLicensingFetchMock({
      sceneDefaultResponse: {
        payload: {
          detail: {
            message: 'Vesta upstream unavailable at http://127.0.0.1:7010/vesta/scene/default.',
            failure_class: 'proxy_mismatch',
          },
        },
        status: 503,
      },
    })

    await renderModule()
    await flush()

    const createProjectButton = Array.from(container.querySelectorAll('button')).find((button) =>
      button.textContent?.includes('Novo Projeto')
    )
    expect(createProjectButton).toBeTruthy()

    await act(async () => {
      createProjectButton?.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })
    await flush(4)

    expect(fetchMock.mock.calls.some((call) => String(call[0]).includes('/vesta/scene/default'))).toBe(true)
    expect(useAppStore.getState().activeModule).toBe('hub')
    expect(container.textContent).toContain('Servico indisponivel no momento. Tente novamente em instantes.')
  })

  it('prefers the published Vesta load route when reopening a project with revisions', async () => {
    const fetchMock = installLicensingFetchMock({
      projectRevisionsResponse: {
        payload: [
          {
            revision_id: 'r0001',
            discipline: 'vesta',
            created_at: '2026-03-24T12:00:00Z',
          },
        ],
        status: 200,
      },
      vestaLoadResponse: {
        payload: {
          ok: true,
          project_id: 'prj_hub_001',
          revision_id: 'r0001',
        },
        status: 200,
      },
    })

    useAppStore.setState({
      activeModule: 'hub',
      currentProject: {
        id: 'prj_hub_001',
        name: 'Projeto publicado',
        description: 'Projeto com revisao existente',
        createdAt: '2026-03-24T10:00:00Z',
        updatedAt: '2026-03-24T10:00:00Z',
        tenantId: 'local',
      },
    } as any)

    await renderModule()
    await flush()

    const openProjectButton = Array.from(container.querySelectorAll('button')).find((button) =>
      button.textContent?.includes('Abrir Projeto')
    )
    expect(openProjectButton).toBeTruthy()

    await act(async () => {
      openProjectButton?.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })
    await flush(4)

    expect(fetchMock.mock.calls.some((call) => String(call[0]).includes('/vesta/projects/prj_hub_001/load'))).toBe(true)
    expect(fetchMock.mock.calls.filter((call) => String(call[0]).includes('/vesta/scene/default'))).toHaveLength(0)
    expect(useAppStore.getState().activeModule).toBe('vesta')
    expect(useAppStore.getState().currentProject?.revisionId).toBe('r0001')
  })

  it('allows selecting quarterly cycle and canceling subscription', async () => {
    const fetchMock = installLicensingFetchMock({
      statusResponses: [
        {
          payload: {
            ...DEFAULT_STATUS_PAYLOAD,
            plan: 'pro',
            trial_active: false,
            days_remaining: 0,
            payment_status: 'active_subscription',
            commercial_status: 'active_subscription',
            billing_cycle: 'monthly',
            billing_amount: 299,
            billing_currency: 'BRL',
            next_due_date: '2026-06-17',
          },
        },
        {
          payload: {
            ...DEFAULT_STATUS_PAYLOAD,
            plan: 'trial',
            trial_active: false,
            days_remaining: 0,
            payment_status: 'canceled',
            commercial_status: 'canceled',
          },
        },
      ],
    })

    await renderModule()
    await flush()

    const quarterlyButton = Array.from(container.querySelectorAll('button')).find((button) =>
      button.textContent?.includes('Trimestral')
    )
    expect(quarterlyButton).toBeTruthy()

    await act(async () => {
      quarterlyButton?.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })
    await flush()

    const cancelButton = Array.from(container.querySelectorAll('button')).find((button) =>
      button.textContent?.includes('Cancelar assinatura')
    )
    expect(cancelButton).toBeTruthy()

    await act(async () => {
      cancelButton?.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })
    await flush()

    expect(
      fetchMock.mock.calls.some((call) => String(call[0]).includes('/billing/subscriptions/cancel'))
    ).toBe(true)
  })
})
