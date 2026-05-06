/* @vitest-environment jsdom */
import { describe, expect, it } from 'vitest'

import type { CatalogItem } from '@/api/catalog'
import { buildVestaCatalogPlacement } from './DisciplineWorkspace'

function createCatalogItem(overrides: Partial<CatalogItem>): CatalogItem {
  return {
    id: 'catalog-item',
    item_id: 'catalog-item',
    name: 'Catalog item',
    category: 'door',
    discipline: 'interior',
    family_type: 'door',
    version: 'v1',
    proxy_type: 'proxy',
    default_parameters: {},
    asset_representations: {},
    tags: [],
    source_type: 'test',
    placeholder: false,
    generation_metadata: {},
    ...overrides,
  }
}

describe('buildVestaCatalogPlacement', () => {
  it('routes doors to the Vesta opening endpoint and binds the host wall', () => {
    const wallElement = {
      id: 'W1',
      type: 'wall',
      geometry: {
        position: [2, 0, 1.4],
        rotation: [0, 0, 0],
        scale: [4, 0.15, 2.8],
      },
      properties: {
        id: 'W1',
        type: 'wall',
        level_id: 'L1',
        x1: 0,
        y1: 0,
        x2: 4,
        y2: 0,
      },
    }

    const placement = buildVestaCatalogPlacement(
      createCatalogItem({
        name: 'Porta padrao',
        category: 'door',
        family_type: 'porta',
      }),
      [1.5, 0.1, 0],
      [wallElement],
      wallElement
    )

    expect(placement?.endpoint).toBe('/vesta/doors')
    expect(placement?.payload.wall_id).toBe('W1')
    expect(placement?.payload.host_id).toBe('W1')
    expect(placement?.payload.offset_m).toBe(1.5)
  })

  it('keeps the same host wall when another opening is selected', () => {
    const wallElement = {
      id: 'W1',
      type: 'wall',
      geometry: {
        position: [2, 0, 1.4],
        rotation: [0, 0, 0],
        scale: [4, 0.15, 2.8],
      },
      properties: {
        id: 'W1',
        type: 'wall',
        level_id: 'L1',
        x1: 0,
        y1: 0,
        x2: 4,
        y2: 0,
      },
    }
    const selectedDoor = {
      id: 'D1',
      type: 'door',
      geometry: {
        position: [1.5, 0, 1.05],
        rotation: [0, 0, 0],
        scale: [0.9, 0.12, 2.1],
      },
      properties: {
        id: 'D1',
        type: 'door',
        wall_id: 'W1',
        host_id: 'W1',
      },
    }

    const placement = buildVestaCatalogPlacement(
      createCatalogItem({
        name: 'Janela padrao',
        category: 'window',
        family_type: 'janela',
      }),
      [2.2, 0.08, 0],
      [wallElement, selectedDoor],
      selectedDoor
    )

    expect(placement?.endpoint).toBe('/vesta/windows')
    expect(placement?.payload.wall_id).toBe('W1')
    expect(placement?.payload.host_id).toBe('W1')
  })

  it('ignores catalog items that do not belong to Vesta authoring', () => {
    const placement = buildVestaCatalogPlacement(
      createCatalogItem({
        name: 'Sofa compacto',
        category: 'furniture',
        family_type: 'sofa',
      }),
      [0, 0, 0],
      [],
      null
    )

    expect(placement).toBeNull()
  })
})
