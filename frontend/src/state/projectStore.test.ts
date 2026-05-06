import { beforeEach, describe, expect, it, vi } from 'vitest'
import { generateFloorFromWalls, vestaBimEventBus } from '@/modules/shared/vestaParametricCore'
import { useAppStore } from './appStore'
import { getProjectDocumentationPackage, getProjectSceneSnapshot, onProjectModelChange, useProjectStore } from './projectStore'
import { useViewportStore } from './viewportStore'

describe('ProjectStore BIM contract', () => {
  beforeEach(() => {
    vestaBimEventBus.clear()
    useProjectStore.getState().resetProject()
    vestaBimEventBus.clear()
    useViewportStore.getState().resetViewport()
    useAppStore.setState({
      activeModule: 'vesta',
      selectedElements: [],
      viewMode: '2d',
      editMode: 'select',
      catalogAuthoringSelection: null,
    } as any)
  })

  it('starts from one central project shape with professional BIM levels', () => {
    const snapshot = getProjectSceneSnapshot()

    expect(snapshot).toMatchObject({
      walls: [],
      openings: [],
      floors: [],
      furniture: [],
      terrain: [],
      pools: [],
    })
    expect(snapshot.levels.map((level) => level.id)).toEqual(['level_-1', 'level_0', 'level_1'])
  })

  it('keeps hosted openings derived from the same wall model', () => {
    const store = useProjectStore.getState()

    store.upsertItem('walls', {
      id: 'W1',
      level_id: 'L1',
      x1: 0,
      y1: 0,
      x2: 4,
      y2: 0,
      height_m: 2.8,
      thickness_m: 0.15,
    })
    store.upsertItem('doors', {
      id: 'D1',
      wall_id: 'W1',
      offset_m: 1.2,
      width_m: 0.9,
      height_m: 2.1,
    })

    const next = useProjectStore.getState()
    expect(next.walls[0]).toMatchObject({ id: 'W1', level_id: 'level_1' })
    expect(next.openings.map((opening) => opening.id)).toEqual(['D1'])
    expect(next.walls[0].openings?.[0]).toMatchObject({
      id: 'D1',
      wall_id: 'W1',
      wall_cut: true,
    })
    expect(next.bimModel.openings[0].relations).toMatchObject({
      host: 'W1',
      hostType: 'wall',
      cutsHost: true,
    })
  })

  it('deletes hosted openings when their wall is removed', () => {
    const store = useProjectStore.getState()

    store.upsertItem('walls', { id: 'W_DELETE', level_id: 'level_0', x1: 0, y1: 0, x2: 4, y2: 0 })
    store.upsertItem('doors', { id: 'D_DELETE', wall_id: 'W_DELETE', offset_m: 1.2 })
    store.upsertItem('windows', { id: 'WIN_DELETE', wall_id: 'W_DELETE', offset_m: 2.8 })
    useProjectStore.getState().removeItem('walls', 'W_DELETE')

    const next = useProjectStore.getState()
    expect(next.walls.find((wall) => wall.id === 'W_DELETE')).toBeUndefined()
    expect(next.doors.find((door) => door.id === 'D_DELETE')).toBeUndefined()
    expect(next.windows.find((windowItem) => windowItem.id === 'WIN_DELETE')).toBeUndefined()
    expect(next.openings.map((opening) => opening.id)).not.toContain('D_DELETE')
    expect(next.bimModel.openings.map((opening) => opening.id)).not.toContain('WIN_DELETE')
    expect(vestaBimEventBus.emitted.map((entry) => entry.event)).toContain('WALL_DELETED')
  })

  it('updates wall-dependent floors and prepares IFC slab/roof counts', () => {
    const walls = [
      { id: 'W1', level_id: 'level_0', top_level_id: 'level_1', x1: 0, y1: 0, x2: 5, y2: 0 },
      { id: 'W2', level_id: 'level_0', top_level_id: 'level_1', x1: 5, y1: 0, x2: 5, y2: 3 },
      { id: 'W3', level_id: 'level_0', top_level_id: 'level_1', x1: 5, y1: 3, x2: 0, y2: 3 },
      { id: 'W4', level_id: 'level_0', top_level_id: 'level_1', x1: 0, y1: 3, x2: 0, y2: 0 },
    ]
    const floor = generateFloorFromWalls(walls, { id: 'F_REL', levelId: 'level_0' })
    expect(floor).toBeTruthy()

    const store = useProjectStore.getState()
    store.upsertMany('walls', walls)
    store.upsertItem('slabs', floor!)
    store.upsertItem('roofs', {
      id: 'R_REL',
      level_id: 'level_1',
      top_level_id: 'level_1',
      footprint: floor!.polygon,
      polygon: floor!.polygon,
      ifc_class: 'IfcRoof',
      closes_volume: true,
    })

    useProjectStore.getState().replaceBucket(
      'walls',
      walls.map((wall) => ({
        ...wall,
        x1: wall.x1 + 2,
        y1: wall.y1 + 1,
        x2: wall.x2 + 2,
        y2: wall.y2 + 1,
      }))
    )

    const next = useProjectStore.getState()
    expect(next.slabs.find((item) => item.id === 'F_REL')).toMatchObject({
      polygon: [
        [2, 1],
        [7, 1],
        [7, 4],
        [2, 4],
      ],
      ifc_class: 'IfcSlab',
    })
    expect(next.ifcModel.counts).toMatchObject({
      IfcWall: 4,
      IfcSlab: 1,
      IfcRoof: 1,
    })
    expect(next.bimModel.roofs[0]).toMatchObject({
      id: 'R_REL',
      ifc_type: 'IfcRoof',
      relations: { closesVolume: true },
    })
    expect('documentation' in next.bimModel).toBe(false)
    expect(getProjectDocumentationPackage()).toMatchObject({
      quantities: {
        built_area_m2: 15,
        perimeter_m: 16,
        door_count: 0,
        window_count: 0,
      },
      consistency: {
        has_floor_plan: true,
        has_section: true,
        has_elevations: true,
        view_properties_complete: true,
      },
    })
    expect(vestaBimEventBus.emitted.map((entry) => entry.event)).toEqual(
      expect.arrayContaining(['WALL_UPDATED', 'FLOOR_RECALCULATED'])
    )
  })

  it('derives documentation from the model and updates plan geometry after a wall changes', () => {
    const walls = [
      { id: 'W1', level_id: 'level_0', top_level_id: 'level_1', x1: 0, y1: 0, x2: 5, y2: 0 },
      { id: 'W2', level_id: 'level_0', top_level_id: 'level_1', x1: 5, y1: 0, x2: 5, y2: 3 },
      { id: 'W3', level_id: 'level_0', top_level_id: 'level_1', x1: 5, y1: 3, x2: 0, y2: 3 },
      { id: 'W4', level_id: 'level_0', top_level_id: 'level_1', x1: 0, y1: 3, x2: 0, y2: 0 },
    ]
    useProjectStore.getState().upsertMany('walls', walls)

    expect(getProjectDocumentationPackage().floor_plans[0].walls.find((wall) => wall.id === 'W1')).toMatchObject({
      centerline_length_m: 5,
      start: { x: 0, y: 0 },
      end: { x: 5, y: 0 },
    })

    useProjectStore.getState().replaceBucket(
      'walls',
      walls.map((wall) => (wall.id === 'W1' ? { ...wall, x2: 6 } : wall))
    )

    expect(getProjectDocumentationPackage().floor_plans[0].walls.find((wall) => wall.id === 'W1')).toMatchObject({
      centerline_length_m: 6,
      start: { x: 0, y: 0 },
      end: { x: 6, y: 0 },
    })
  })

  it('updates facade opening projection after a window moves', () => {
    useProjectStore.getState().upsertMany('walls', [
      { id: 'W_SOUTH', level_id: 'level_0', top_level_id: 'level_1', x1: 0, y1: 0, x2: 5, y2: 0 },
      { id: 'W_EAST', level_id: 'level_0', top_level_id: 'level_1', x1: 5, y1: 0, x2: 5, y2: 3 },
      { id: 'W_NORTH', level_id: 'level_0', top_level_id: 'level_1', x1: 5, y1: 3, x2: 0, y2: 3 },
      { id: 'W_WEST', level_id: 'level_0', top_level_id: 'level_1', x1: 0, y1: 3, x2: 0, y2: 0 },
    ])
    useProjectStore.getState().upsertItem('windows', {
      id: 'WIN_MOVE',
      wall_id: 'W_NORTH',
      offset_m: 1,
      width_m: 1,
      height_m: 1,
      sill_m: 1.1,
    })
    const firstProjection = getProjectDocumentationPackage()
      .elevations.find((elevation) => elevation.direction === 'north')
      ?.openings.find((opening) => opening.id === 'WIN_MOVE')?.projected_center_m

    useProjectStore.getState().upsertItem('windows', {
      id: 'WIN_MOVE',
      wall_id: 'W_NORTH',
      offset_m: 3,
      width_m: 1,
      height_m: 1,
      sill_m: 1.1,
    })

    const movedProjection = getProjectDocumentationPackage()
      .elevations.find((elevation) => elevation.direction === 'north')
      ?.openings.find((opening) => opening.id === 'WIN_MOVE')?.projected_center_m
    expect(firstProjection).not.toBe(movedProjection)
    expect(movedProjection).toBe(2)
  })

  it('removes deleted elements from every derived documentation view', () => {
    useProjectStore.getState().upsertMany('walls', [
      { id: 'W_SOUTH', level_id: 'level_0', top_level_id: 'level_1', x1: 0, y1: 0, x2: 5, y2: 0 },
      { id: 'W_EAST', level_id: 'level_0', top_level_id: 'level_1', x1: 5, y1: 0, x2: 5, y2: 3 },
      { id: 'W_NORTH', level_id: 'level_0', top_level_id: 'level_1', x1: 5, y1: 3, x2: 0, y2: 3 },
      { id: 'W_WEST', level_id: 'level_0', top_level_id: 'level_1', x1: 0, y1: 3, x2: 0, y2: 0 },
    ])
    useProjectStore.getState().upsertItem('doors', {
      id: 'D_REMOVE',
      wall_id: 'W_SOUTH',
      offset_m: 1.2,
      width_m: 0.9,
      height_m: 2.1,
    })
    expect(getProjectDocumentationPackage().quantities.door_count).toBe(1)

    useProjectStore.getState().removeItem('doors', 'D_REMOVE')
    const documentation = getProjectDocumentationPackage()

    expect(documentation.quantities.door_count).toBe(0)
    expect(documentation.floor_plans[0].doors.map((door) => door.id)).not.toContain('D_REMOVE')
    expect(documentation.sections.flatMap((section) => section.openings.map((opening) => opening.id))).not.toContain('D_REMOVE')
    expect(documentation.elevations.flatMap((elevation) => elevation.openings.map((opening) => opening.id))).not.toContain('D_REMOVE')
  })

  it('supports onModelChange style automatic documentation regeneration with debounce', async () => {
    vi.useFakeTimers()
    try {
      const updates: number[] = []
      const unsubscribe = onProjectModelChange((documentation) => {
        updates.push(documentation.quantities.perimeter_m)
      }, { debounceMs: 25 })

      useProjectStore.getState().upsertMany('walls', [
        { id: 'W1', level_id: 'level_0', top_level_id: 'level_1', x1: 0, y1: 0, x2: 5, y2: 0 },
        { id: 'W2', level_id: 'level_0', top_level_id: 'level_1', x1: 5, y1: 0, x2: 5, y2: 3 },
        { id: 'W3', level_id: 'level_0', top_level_id: 'level_1', x1: 5, y1: 3, x2: 0, y2: 3 },
        { id: 'W4', level_id: 'level_0', top_level_id: 'level_1', x1: 0, y1: 3, x2: 0, y2: 0 },
      ])
      expect(updates).toEqual([])

      await vi.advanceTimersByTimeAsync(25)
      expect(updates.at(-1)).toBe(16)
      unsubscribe()
    } finally {
      vi.useRealTimers()
    }
  })

  it('federates terrain in the central project model', () => {
    useProjectStore.getState().upsertItem('terrain', {
      id: 'TOPO_1',
      level_id: 'level_0',
      points: [],
      triangles: [],
      area_m2: 120,
    })

    const next = useProjectStore.getState()
    expect(next.terrain).toHaveLength(1)
    expect(next.ifcModel.federated.terrain[0]).toMatchObject({ id: 'TOPO_1' })
    expect(next.bimModel.terrain[0]).toMatchObject({
      id: 'TOPO_1',
      ifc_type: 'IfcGeographicElement',
    })
  })

  it('does not reset project or viewport when switching modules', () => {
    useProjectStore.getState().upsertItem('walls', {
      id: 'W_KEEP',
      level_id: 'level_0',
      x1: 0,
      y1: 0,
      x2: 3,
      y2: 0,
    })
    useViewportStore.getState().setPlanTransform({ scale: 96, translateX: 420, translateY: 260 })
    useViewportStore.getState().setCamera({ position: [7, 8, 9], target: [1, 2, 0] })

    useAppStore.getState().setActiveModule('lares')
    useAppStore.getState().setActiveModule('vesta')

    const project = useProjectStore.getState()
    const viewport = useViewportStore.getState()
    expect(project.walls.map((wall) => wall.id)).toContain('W_KEEP')
    expect(viewport).toMatchObject({
      zoom: 96,
      panX: 420,
      panY: 260,
      hasPlanTransform: true,
      hasCameraTransform: true,
    })
    expect(viewport.camera).toEqual({ position: [7, 8, 9], target: [1, 2, 0] })
  })
})
