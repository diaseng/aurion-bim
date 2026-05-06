/* @vitest-environment jsdom */
import React, { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { CatalogPanel } from './CatalogPanel'

function createJsonResponse(payload: unknown): Response {
  return {
    ok: true,
    status: 200,
    headers: {
      get: (name: string) => (name.toLowerCase() === 'content-type' ? 'application/json' : null),
    },
    json: async () => payload,
  } as Response
}

describe('CatalogPanel', () => {
  let container: HTMLDivElement
  let root: Root | null

  beforeEach(() => {
    ;(globalThis as typeof globalThis & { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true
    vi.stubGlobal(
      'fetch',
      vi.fn(async () =>
        createJsonResponse({
          modules: {
            flora: [
              {
                norm: 'NBR TESTE',
                rule: 'Regra de teste',
                severity: 'medium',
                suggestion: 'Sugestao teste',
              },
            ],
          },
        })
      ) as unknown as typeof fetch
    )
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
    vi.restoreAllMocks()
    vi.unstubAllGlobals()
  })

  it('renders marketplace filters and applies quick tag filtering', async () => {
    const items = [
      {
        id: 'flora_tree_01',
        item_id: 'flora_tree_01',
        name: 'Arvore urbana',
        category: 'vegetation',
        discipline: 'flora',
        family_type: 'tree',
        version: 'v1',
        proxy_type: 'plant',
        default_parameters: {},
        asset_representations: {},
        preview_asset: 'catalog/previews/tree.png',
        tags: ['outdoor', 'vegetation'],
        source_type: 'landscape_catalog_pilot',
        placeholder: false,
        generation_metadata: {},
        abnt_norms_applicable: ['NBR 9050'],
      },
      {
        id: 'door_01',
        item_id: 'door_01',
        name: 'Porta comercial',
        category: 'door',
        discipline: 'vesta',
        family_type: 'door',
        version: 'v1',
        proxy_type: 'door',
        default_parameters: {},
        asset_representations: {},
        preview_asset: null,
        tags: ['interior'],
        source_type: 'native',
        placeholder: false,
        generation_metadata: {},
        abnt_norms_applicable: [],
      },
    ] as any

    root = createRoot(container)
    await act(async () => {
      root?.render(
        <CatalogPanel
          items={items}
          query=""
          onQueryChange={vi.fn()}
          onSelectItem={vi.fn()}
          onInsertItem={vi.fn()}
        />
      )
    })

    expect(container.textContent).toContain('Marketplace real')
    expect(container.textContent).toContain('Family Browser')
    expect(container.textContent).toContain('Tags rapidas')
    expect(container.textContent).toContain('Arvore urbana')
    expect(container.textContent).toContain('Porta comercial')

    const outdoorButton = Array.from(container.querySelectorAll('button')).find((button) =>
      button.textContent?.includes('outdoor')
    )
    expect(outdoorButton).toBeTruthy()

    await act(async () => {
      outdoorButton?.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })

    expect(container.textContent).toContain('Arvore urbana')
    expect(container.textContent).not.toContain('Porta comercial')
  })

  it('falls back to shared registry when the default discipline has no dedicated items', async () => {
    const items = [
      {
        id: 'flora_tree_01',
        item_id: 'flora_tree_01',
        name: 'Arvore urbana',
        category: 'vegetation',
        discipline: 'flora',
        family_id: 'tree_native_medium',
        family_type: 'tree',
        version: 'v1',
        proxy_type: 'plant',
        default_parameters: {},
        asset_representations: {},
        preview_asset: 'catalog/previews/tree.png',
        tags: ['outdoor'],
        source_type: 'landscape_catalog_pilot',
        placeholder: false,
        generation_metadata: {},
        abnt_norms_applicable: ['NBR 9050'],
        ifc_class: 'IfcPlant',
        sinapi_code: 'SIN_TREE',
        lod: 200,
        cost_composition: { code: 'COMP_TREE' },
      },
    ] as any

    root = createRoot(container)
    await act(async () => {
      root?.render(
        <CatalogPanel
          items={items}
          query=""
          defaultDiscipline="naiade"
          onQueryChange={vi.fn()}
          onSelectItem={vi.fn()}
          onInsertItem={vi.fn()}
        />
      )
    })

    expect(container.textContent).toContain('Nao ha registry dedicado para a disciplina')
    expect(container.textContent).toContain('Arvore urbana')
    expect(container.textContent).toContain('Familias BIM')
  })
})
