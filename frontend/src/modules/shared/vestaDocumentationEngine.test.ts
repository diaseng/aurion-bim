import { describe, expect, it, vi } from 'vitest'
import {
  generateElevationViews,
  generatePlanView,
  generateSectionViews,
  generateVestaDocumentationPackage,
  validateVestaDocumentConsistency,
} from './vestaDocumentationEngine'

describe('vestaDocumentationEngine', () => {
  function houseSnapshot() {
    return {
      levels: [
        { id: 'level_0', name: 'Terreo', elevation_m: 0 },
        { id: 'level_1', name: 'Superior', elevation_m: 3 },
      ],
      walls: [
        { id: 'W_SOUTH', level_id: 'level_0', top_level_id: 'level_1', x1: 0, y1: 0, x2: 5, y2: 0, thickness_m: 0.15 },
        { id: 'W_EAST', level_id: 'level_0', top_level_id: 'level_1', x1: 5, y1: 0, x2: 5, y2: 3, thickness_m: 0.15 },
        { id: 'W_NORTH', level_id: 'level_0', top_level_id: 'level_1', x1: 5, y1: 3, x2: 0, y2: 3, thickness_m: 0.15 },
        { id: 'W_WEST', level_id: 'level_0', top_level_id: 'level_1', x1: 0, y1: 3, x2: 0, y2: 0, thickness_m: 0.15 },
      ],
      doors: [{ id: 'D_ENTRY', type: 'door', wall_id: 'W_SOUTH', offset_m: 1.2, width_m: 0.9, height_m: 2.1 }],
      windows: [{ id: 'WIN_NORTH', type: 'window', wall_id: 'W_NORTH', offset_m: 2.4, width_m: 1.2, height_m: 1, sill_m: 1.1 }],
    }
  }

  it('generates a real floor plan with 1.20 m cut, wall thickness, door arcs and window openings', () => {
    const documentation = generateVestaDocumentationPackage(houseSnapshot() as any)
    const plan = documentation.floor_plans[0]

    expect(plan.cut_height_m).toBe(1.2)
    expect(plan.view_type).toBe('floor_plan')
    expect(plan.scale).toBe('1:50')
    expect(plan.level_id).toBe('level_0')
    expect(plan.walls).toHaveLength(4)
    expect(plan.walls.every((wall) => wall.layer === 'cut' && wall.thickness_m === 0.15 && wall.polygon.length === 4)).toBe(true)
    expect(plan.doors[0]).toMatchObject({
      id: 'D_ENTRY',
      type: 'door',
      wall_id: 'W_SOUTH',
      width_m: 0.9,
      cut_layer: 'cut',
      door_arc: { radius_m: 0.9, angle_deg: 90 },
    })
    expect(plan.windows[0]).toMatchObject({
      id: 'WIN_NORTH',
      type: 'window',
      wall_id: 'W_NORTH',
      width_m: 1.2,
      cut_layer: 'cut',
    })
    expect(plan.windows[0].window_opening?.jambs).toHaveLength(2)
    expect(plan.dimensions.filter((dimension) => dimension.kind === 'wall')).toHaveLength(4)
    expect(plan.dimensions.filter((dimension) => dimension.kind === 'opening')).toHaveLength(2)
  })

  it('exposes derived view APIs without storing view geometry as source data', () => {
    expect(generatePlanView(houseSnapshot() as any).walls).toHaveLength(4)
    expect(generateSectionViews(houseSnapshot() as any).map((section) => section.type)).toEqual(['section', 'section'])
    expect(generateElevationViews(houseSnapshot() as any).map((elevation) => elevation.direction)).toEqual([
      'north',
      'south',
      'east',
      'west',
    ])
  })

  it('generates automatic sections with section lines, cut walls, floors and levels', () => {
    const documentation = generateVestaDocumentationPackage(houseSnapshot() as any)

    expect(documentation.sections).toHaveLength(2)
    expect(documentation.sections.map((section) => section.section_line.label)).toEqual(['A-A', 'B-B'])
    expect(documentation.sections.flatMap((section) => section.openings.map((opening) => opening.id))).toEqual(
      expect.arrayContaining(['D_ENTRY', 'WIN_NORTH'])
    )
    documentation.sections.forEach((section) => {
      expect(section.view_type).toBe('section')
      expect(section.scale).toBe('1:50')
      expect(section.level_id).toBe('level_0')
      expect(section.cut_walls.length).toBeGreaterThan(0)
      expect(section.floors.length).toBeGreaterThan(0)
      expect(section.levels.map((level) => level.id)).toEqual(expect.arrayContaining(['level_0', 'level_1']))
      expect(section.cut_walls.every((wall) => wall.height_m === 3 && wall.top_elevation_m === 3)).toBe(true)
    })
  })

  it('generates north, south, east and west elevations with real height and hosted openings', () => {
    const documentation = generateVestaDocumentationPackage(houseSnapshot() as any)
    const byDirection = new Map(documentation.elevations.map((elevation) => [elevation.direction, elevation]))

    expect(documentation.elevations.map((elevation) => elevation.direction)).toEqual(['north', 'south', 'east', 'west'])
    expect(byDirection.get('south')?.openings).toEqual([
      expect.objectContaining({ id: 'D_ENTRY', type: 'door', base_elevation_m: 0, top_elevation_m: 2.1 }),
    ])
    expect(byDirection.get('north')?.openings).toEqual([
      expect.objectContaining({ id: 'WIN_NORTH', type: 'window', base_elevation_m: 1.1, top_elevation_m: 2.1 }),
    ])
    documentation.elevations.forEach((elevation) => {
      expect(elevation.scale).toBe('1:50')
      expect(elevation.level_id).toBe('level_0')
      expect(elevation.height_range_m.max).toBeGreaterThanOrEqual(3)
    })
  })

  it('produces Saturno base quantities and validates the documented house workflow', () => {
    const documentation = generateVestaDocumentationPackage(houseSnapshot() as any)
    const allViews = [
      ...documentation.floor_plans,
      ...documentation.sections,
      ...documentation.elevations,
    ]

    expect(documentation.quantities).toEqual({
      built_area_m2: 15,
      perimeter_m: 16,
      door_count: 1,
      window_count: 1,
    })
    expect(allViews.every((view) => view.scale && view.level_id && view.type && view.view_type)).toBe(true)
    expect(documentation.consistency).toMatchObject({
      valid: true,
      has_floor_plan: true,
      has_section: true,
      has_elevations: true,
      view_properties_complete: true,
      quantities_consistent: true,
      model_view_consistent: true,
      openings_consistent: true,
      cut_engine_consistent: true,
      issues: [],
    })
    expect(documentation.views.map((view) => view.type)).toEqual(
      expect.arrayContaining(['plan', 'section', 'elevation', '3d', 'schedule', 'quantity'])
    )
    expect(documentation.sheets[0]).toMatchObject({
      paperSize: 'A3',
      orientation: 'landscape',
      viewports: [expect.objectContaining({ viewId: 'view_plan_level_0' })],
    })
    expect(documentation.sheetConsistency.valid).toBe(true)
    expect(documentation.sheetRenderPreview.primitives.map((primitive) => primitive.kind)).toEqual(
      expect.arrayContaining(['paper', 'margin', 'viewport', 'view_preview', 'title_block'])
    )
  })

  it('uses room areas as source of truth for built area when rooms exist', () => {
    const documentation = generateVestaDocumentationPackage({
      ...houseSnapshot(),
      rooms: [
        { id: 'ROOM_1', area_m2: 9 },
        { id: 'ROOM_2', polygon: [[0, 0], [2, 0], [2, 3], [0, 3]] },
      ],
    } as any)

    expect(documentation.quantities.built_area_m2).toBe(15)
    expect(documentation.quantities.perimeter_m).toBe(16)
  })

  it('logs VIEW INCONSISTENCY when a derived view diverges from the model', () => {
    const documentation = generateVestaDocumentationPackage(houseSnapshot() as any)
    const tampered = JSON.parse(JSON.stringify(documentation))
    tampered.floor_plans[0].windows = []
    const errorSpy = vi.spyOn(console, 'error').mockImplementation(() => undefined)

    const validation = validateVestaDocumentConsistency(houseSnapshot() as any, tampered)

    expect(validation.valid).toBe(false)
    expect(validation.errors).toEqual(expect.arrayContaining(['opening WIN_NORTH missing in floor plan']))
    expect(errorSpy).toHaveBeenCalledWith('VIEW INCONSISTENCY', expect.arrayContaining(['opening WIN_NORTH missing in floor plan']))
    errorSpy.mockRestore()
  })
})
