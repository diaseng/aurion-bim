import { describe, expect, it, vi } from 'vitest'
import {
  createDefaultSheet,
  generateVestaDocumentationPackage,
  validateSheetConsistency,
} from '../vestaDocumentationEngine'

function houseSnapshot(revision = 1, width = 5) {
  return {
    revision,
    levels: [
      { id: 'level_0', name: 'Terreo', elevation_m: 0 },
      { id: 'level_1', name: 'Superior', elevation_m: 3 },
    ],
    walls: [
      { id: 'W1', level_id: 'level_0', top_level_id: 'level_1', x1: 0, y1: 0, x2: width, y2: 0, thickness_m: 0.15 },
      { id: 'W2', level_id: 'level_0', top_level_id: 'level_1', x1: width, y1: 0, x2: width, y2: 3, thickness_m: 0.15 },
      { id: 'W3', level_id: 'level_0', top_level_id: 'level_1', x1: width, y1: 3, x2: 0, y2: 3, thickness_m: 0.15 },
      { id: 'W4', level_id: 'level_0', top_level_id: 'level_1', x1: 0, y1: 3, x2: 0, y2: 0, thickness_m: 0.15 },
    ],
  }
}

describe('Sprint 121 sheet consistency checker', () => {
  it('validates view references, paper sizes, scales and source model revisions', () => {
    const documentation = generateVestaDocumentationPackage(houseSnapshot(1) as any, { sourceModelRevision: 1 })

    expect(documentation.sheetConsistency).toMatchObject({
      valid: true,
      checked: {
        views: documentation.views.length,
        sheets: 1,
        viewports: 1,
      },
    })
  })

  it('reports missing view ids and duplicated geometry without throwing UI-breaking errors', () => {
    const documentation = generateVestaDocumentationPackage(houseSnapshot(1) as any, { sourceModelRevision: 1 })
    const badSheet: any = {
      ...createDefaultSheet(documentation.views, { id: 'sheet_bad', sourceModelRevision: 1 }),
      paperSize: 'A9',
      walls: [{ id: 'DUPLICATED_WALL' }],
      viewports: [
        {
          id: 'vp_missing',
          viewId: 'missing_view',
          x: 0,
          y: 0,
          width: 10,
          height: 10,
          scale: 'free',
          title: 'Broken',
          showTitle: true,
          crop: null,
          locked: false,
        },
      ],
    }
    const errorSpy = vi.spyOn(console, 'error').mockImplementation(() => undefined)

    const result = validateSheetConsistency(houseSnapshot(1) as any, documentation.views, [badSheet])

    expect(result.valid).toBe(false)
    expect(result.errors).toEqual(
      expect.arrayContaining([
        'sheet sheet_bad has invalid paperSize A9',
        'viewport vp_missing references missing viewId missing_view',
      ])
    )
    expect(result.errors.some((error) => error.includes('stores duplicated geometry'))).toBe(true)
    expect(errorSpy).toHaveBeenCalledWith('SHEET INCONSISTENCY', expect.objectContaining({ valid: false }))
    errorSpy.mockRestore()
  })

  it('regenerates views after the model changes while sheets keep only stable view references', () => {
    const firstDocumentation = generateVestaDocumentationPackage(houseSnapshot(1, 5) as any, { sourceModelRevision: 1 })
    const nextDocumentation = generateVestaDocumentationPackage(houseSnapshot(2, 7) as any, { sourceModelRevision: 2 })
    const firstPlan = firstDocumentation.floor_plans[0].walls.find((wall) => wall.id === 'W1')
    const nextPlan = nextDocumentation.floor_plans[0].walls.find((wall) => wall.id === 'W1')

    expect(firstPlan?.centerline_length_m).toBe(5)
    expect(nextPlan?.centerline_length_m).toBe(7)
    expect(nextDocumentation.views.find((view) => view.type === 'plan')).toMatchObject({
      id: 'view_plan_level_0',
      sourceModelRevision: 2,
    })
    expect(nextDocumentation.sheets[0].viewports[0]).toMatchObject({
      viewId: 'view_plan_level_0',
    })
    expect((nextDocumentation.sheets[0] as any).walls).toBeUndefined()
  })
})
