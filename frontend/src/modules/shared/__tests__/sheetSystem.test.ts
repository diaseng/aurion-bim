import { describe, expect, it } from 'vitest'
import {
  addViewToSheet,
  createDefaultSheet,
  generateVestaDocumentationPackage,
  renderSheet2D,
} from '../vestaDocumentationEngine'

function houseSnapshot(revision = 8) {
  return {
    revision,
    levels: [
      { id: 'level_0', name: 'Terreo', elevation_m: 0 },
      { id: 'level_1', name: 'Superior', elevation_m: 3 },
    ],
    walls: [
      { id: 'W1', level_id: 'level_0', top_level_id: 'level_1', x1: 0, y1: 0, x2: 6, y2: 0, thickness_m: 0.15 },
      { id: 'W2', level_id: 'level_0', top_level_id: 'level_1', x1: 6, y1: 0, x2: 6, y2: 4, thickness_m: 0.15 },
      { id: 'W3', level_id: 'level_0', top_level_id: 'level_1', x1: 6, y1: 4, x2: 0, y2: 4, thickness_m: 0.15 },
      { id: 'W4', level_id: 'level_0', top_level_id: 'level_1', x1: 0, y1: 4, x2: 0, y2: 0, thickness_m: 0.15 },
    ],
    doors: [{ id: 'D1', type: 'door', wall_id: 'W1', offset_m: 2, width_m: 0.9, height_m: 2.1 }],
  }
}

describe('Sprint 121 sheet system', () => {
  it('creates A3 and A4 landscape sheets with the default Aurion title block', () => {
    const documentation = generateVestaDocumentationPackage(houseSnapshot() as any, { sourceModelRevision: 8 })
    const a3 = createDefaultSheet(documentation.views, {
      id: 'sheet_test_a3',
      paperSize: 'A3',
      orientation: 'landscape',
      sourceModelRevision: 8,
      generatedAt: '2026-05-06T00:00:00.000Z',
    })
    const a4 = createDefaultSheet(documentation.views, {
      id: 'sheet_test_a4',
      paperSize: 'A4',
      orientation: 'landscape',
      sourceModelRevision: 8,
      generatedAt: '2026-05-06T00:00:00.000Z',
    })

    expect(a3).toMatchObject({
      paperSize: 'A3',
      orientation: 'landscape',
      titleBlock: {
        projectName: 'Aurion BIM',
        sheetNumber: 'A-101',
        scale: '1:50',
        date: '2026-05-06',
        revision: 'R8',
        module: 'Vesta',
      },
    })
    expect(a4).toMatchObject({ paperSize: 'A4', orientation: 'landscape', titleBlock: { sheetNumber: 'A-001' } })
  })

  it('adds views to sheets by reference only and allows multiple sheets to reference the same view', () => {
    const documentation = generateVestaDocumentationPackage(houseSnapshot() as any, { sourceModelRevision: 8 })
    const plan = documentation.views.find((view) => view.type === 'plan')!
    const firstSheet = createDefaultSheet(documentation.views, { id: 'sheet_one', sourceModelRevision: 8 })
    const secondSheet = createDefaultSheet(documentation.views, { id: 'sheet_two', sourceModelRevision: 8 })
    const sheetWithSection = addViewToSheet(firstSheet, documentation.views.find((view) => view.type === 'section')!, {
      scale: '1:50',
      generatedAt: '2026-05-06T00:00:00.000Z',
    })

    expect(firstSheet.viewports[0]).toMatchObject({ viewId: plan.id, scale: '1:50' })
    expect(secondSheet.viewports[0].viewId).toBe(plan.id)
    expect(sheetWithSection.viewports).toHaveLength(2)
    sheetWithSection.viewports.forEach((viewport: any) => {
      expect(viewport.walls).toBeUndefined()
      expect(viewport.doors).toBeUndefined()
      expect(viewport.geometry).toBeUndefined()
    })
  })

  it('renders a basic 2D sheet preview with paper, margin, title block and viewport previews', () => {
    const documentation = generateVestaDocumentationPackage(houseSnapshot() as any, { sourceModelRevision: 8 })
    const sheet = createDefaultSheet(documentation.views, { id: 'sheet_render', sourceModelRevision: 8 })
    const rendered = renderSheet2D(sheet, documentation.views, documentation)

    expect(rendered.paper).toMatchObject({ size: 'A3', orientation: 'landscape', widthMm: 420, heightMm: 297 })
    expect(rendered.primitives.map((primitive) => primitive.kind)).toEqual(
      expect.arrayContaining(['paper', 'margin', 'viewport', 'view_preview', 'title_block'])
    )
    expect(rendered.primitives.find((primitive) => primitive.kind === 'view_preview')).toMatchObject({
      previewMode: 'linework',
      summary: {
        walls: 4,
        openings: 1,
      },
    })
  })
})
