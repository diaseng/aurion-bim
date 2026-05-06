import { describe, expect, it } from 'vitest'
import { generateVestaDocumentationPackage } from '../vestaDocumentationEngine'

function houseSnapshot(revision = 3) {
  return {
    revision,
    levels: [
      { id: 'level_0', name: 'Terreo', elevation_m: 0 },
      { id: 'level_1', name: 'Superior', elevation_m: 3 },
    ],
    walls: [
      { id: 'W1', level_id: 'level_0', top_level_id: 'level_1', x1: 0, y1: 0, x2: 5, y2: 0, thickness_m: 0.15 },
      { id: 'W2', level_id: 'level_0', top_level_id: 'level_1', x1: 5, y1: 0, x2: 5, y2: 3, thickness_m: 0.15 },
      { id: 'W3', level_id: 'level_0', top_level_id: 'level_1', x1: 5, y1: 3, x2: 0, y2: 3, thickness_m: 0.15 },
      { id: 'W4', level_id: 'level_0', top_level_id: 'level_1', x1: 0, y1: 3, x2: 0, y2: 0, thickness_m: 0.15 },
    ],
    doors: [{ id: 'D1', type: 'door', wall_id: 'W1', offset_m: 1.2, width_m: 0.9, height_m: 2.1 }],
    windows: [{ id: 'WIN1', type: 'window', wall_id: 'W3', offset_m: 2.4, width_m: 1.2, height_m: 1, sill_m: 1.1 }],
  }
}

describe('Sprint 121 professional view system', () => {
  it('creates plan, section, elevation, 3d, schedule and quantity views from the central model', () => {
    const documentation = generateVestaDocumentationPackage(houseSnapshot() as any, { sourceModelRevision: 3 })
    const viewTypes = documentation.views.map((view) => view.type)

    expect(viewTypes).toEqual(expect.arrayContaining(['plan', 'section', 'elevation', '3d', 'schedule', 'quantity']))
    expect(documentation.views.find((view) => view.type === 'plan')).toMatchObject({
      id: 'view_plan_level_0',
      levelId: 'level_0',
      scale: '1:50',
      detailLevel: 'medium',
      sourceModelRevision: 3,
      visibility: {
        walls: true,
        openings: true,
        annotations: true,
        dimensions: true,
        grids: true,
        levels: true,
      },
    })
    expect(documentation.views.find((view) => view.type === 'section')).toMatchObject({
      id: 'view_section_AA',
      type: 'section',
      sourceModelRevision: 3,
    })
  })

  it('keeps professional views as metadata without duplicated BIM geometry', () => {
    const documentation = generateVestaDocumentationPackage(houseSnapshot() as any, { sourceModelRevision: 4 })
    const planView = documentation.views.find((view) => view.type === 'plan') as any

    expect(planView.walls).toBeUndefined()
    expect(planView.doors).toBeUndefined()
    expect(planView.windows).toBeUndefined()
    expect(planView.geometry).toBeUndefined()
    expect(planView.derivedFrom).toMatchObject({
      engine: 'vesta_documentation_engine',
      documentType: 'floor_plan',
      documentId: 'doc_plan_level_0',
    })
    expect(planView.cropRegion).toEqual({ minX: -0.5, minY: -0.5, maxX: 5.5, maxY: 3.5 })
  })
})
