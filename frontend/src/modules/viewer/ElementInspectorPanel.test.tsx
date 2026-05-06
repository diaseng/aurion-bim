/* @vitest-environment jsdom */
import React, { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { ElementInspectorPanel } from './ElementInspectorPanel'

describe('ElementInspectorPanel', () => {
  let container: HTMLDivElement
  let root: Root | null

  beforeEach(() => {
    ;(globalThis as typeof globalThis & { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true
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
  })

  it('shows catalog-driven technical classification for the selected element', async () => {
    const element = {
      id: 'wall_01',
      discipline: 'vesta',
      type: 'wall',
      geometry: {
        position: [0, 0, 0],
        scale: [4, 0.14, 2.8],
        rotation: [0, 0, 0],
      },
      properties: {
        family_id: 'wall_brick_14cm',
        family_type: 'masonry',
        category: 'wall',
        level_id: 'L1',
        material: 'Brick',
        ifc_class: 'IfcWall',
        sinapi_code: 'SIN_WALL',
        height_m: 2.8,
        thickness_m: 0.14,
        catalog: {
          family_id: 'wall_brick_14cm',
          family_type: 'masonry',
          category: 'wall',
          discipline: 'vesta',
          ifc_class: 'IfcWall',
          sinapi_code: 'SIN_WALL',
          lod: 300,
          manufacturer: 'Aurion Specs',
          product_line: 'Vedacao',
          technical_name: 'Parede de alvenaria 14 cm',
          technical_spec_path: 'catalog/technical_specs/vesta/wall_brick_14cm.json',
          abnt_norms_applicable: ['NBR 15575', 'NBR 15270'],
          rules_applicable: ['acoustic-check'],
          material_profile: {
            label: 'Alvenaria ceramica',
            finish: 'pintura acrilica',
          },
          cost_composition: {
            code: 'COMP_WALL',
            unit: 'm2',
          },
          dimensions: {
            width: 4,
            height: 2.8,
            thickness: 0.14,
          },
          performance_fields: {
            acoustic_rating: '45 dB',
          },
        },
      },
    }

    root = createRoot(container)
    await act(async () => {
      root?.render(<ElementInspectorPanel element={element} />)
    })

    expect(container.textContent).toContain('Identidade BIM')
    expect(container.textContent).toContain('Classificacao tecnica')
    expect(container.textContent).toContain('Material e desempenho')
    expect(container.textContent).toContain('wall_brick_14cm')
    expect(container.textContent).toContain('SIN_WALL')
    expect(container.textContent).toContain('NBR 15575')
    expect(container.textContent).toContain('Aurion Specs')
    expect(container.textContent).toContain('COMP_WALL')
  })
})
