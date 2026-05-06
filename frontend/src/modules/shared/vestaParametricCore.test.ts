import { describe, expect, it, vi } from 'vitest'
import {
  attachOpeningToWall,
  buildDependencyGraph,
  createVestaTypeUpdateBatcher,
  createVestaBimEventBus,
  detectCycle,
  deleteWallWithRelations,
  generateFloorFromWalls,
  generateRoofFromWalls,
  moveWallWithRelations,
  normalizeVestaParametricSnapshot,
  snapVestaPoint,
  syncOpeningsWithWall,
  topologicalSort,
  updateVestaTypeAndPropagate,
  updateModelFrom,
  updateLevelAndRecalculate,
  validateModel,
  validateSprint105ProfessionalFlow,
  VESTA_PARAM_PRIORITY,
} from './vestaParametricCore'

describe('vestaParametricCore', () => {
  const rectangleWalls = (prefix: string, originX = 0, originY = 0) => [
    { id: `${prefix}1`, level_id: 'level_0', top_level_id: 'level_1', x1: originX, y1: originY, x2: originX + 5, y2: originY },
    { id: `${prefix}2`, level_id: 'level_0', top_level_id: 'level_1', x1: originX + 5, y1: originY, x2: originX + 5, y2: originY + 3 },
    { id: `${prefix}3`, level_id: 'level_0', top_level_id: 'level_1', x1: originX + 5, y1: originY + 3, x2: originX, y2: originY + 3 },
    { id: `${prefix}4`, level_id: 'level_0', top_level_id: 'level_1', x1: originX, y1: originY + 3, x2: originX, y2: originY },
  ]

  it('normalizes real params and family inheritance for walls and hosted openings', () => {
    const snapshot = normalizeVestaParametricSnapshot({
      levels: [
        { id: 'level_0', elevation_m: 0 },
        { id: 'level_1', elevation_m: 3 },
      ],
      walls: [{ id: 'W1', level_id: 'level_0', top_level_id: 'level_1', x1: 0, y1: 0, x2: 4, y2: 0 }],
      doors: [{ id: 'D1', wall_id: 'W1', offset_m: 1.2 }],
    } as any)

    expect(snapshot.walls?.[0].params).toMatchObject({
      width: 4,
      height: 3,
      thickness: 0.15,
      level: 'level_0',
      material: 'Concrete Block',
    })
    expect(snapshot.doors?.[0].params).toMatchObject({
      width: 0.9,
      height: 2.1,
      offset: 1.2,
      level: 'level_0',
      material: 'Wood',
    })
    expect(snapshot.walls?.[0].openings).toHaveLength(1)
  })

  it('updates every instance when a BIM type changes', () => {
    const base = normalizeVestaParametricSnapshot({
      families: [{ id: 'Family_Door_Generic', category: 'door', parameters: { material: 'Wood' } }],
      types: [
        {
          id: 'DoorType_A_80x210',
          familyId: 'Family_Door_Generic',
          name: '80x210',
          parameters: { width: 0.8, height: 2.1, thickness: 0.04 },
        },
      ],
      walls: [{ id: 'W_FAMILY', level_id: 'level_0', x1: 0, y1: 0, x2: 6, y2: 0 }],
      doors: [
        { id: 'D_TYPE_1', typeId: 'DoorType_A_80x210', wall_id: 'W_FAMILY', offset_m: 1 },
        { id: 'D_TYPE_2', typeId: 'DoorType_A_80x210', wall_id: 'W_FAMILY', offset_m: 3 },
        { id: 'D_TYPE_3', typeId: 'DoorType_A_80x210', wall_id: 'W_FAMILY', offset_m: 5 },
      ],
    } as any)

    expect(base.doors?.map((door) => door.width_m)).toEqual([0.8, 0.8, 0.8])
    expect(buildDependencyGraph(base).nodes.get('DoorType_A_80x210')?.dependents).toEqual(
      expect.arrayContaining(['D_TYPE_1', 'D_TYPE_2', 'D_TYPE_3'])
    )

    const result = updateModelFrom(
      {
        ...base,
        types: base.types?.map((type) =>
          type.id === 'DoorType_A_80x210'
            ? { ...type, name: '100x210', parameters: { ...type.parameters, width: 1 } }
            : type
        ),
      } as any,
      'DoorType_A_80x210',
      {
        graph: buildDependencyGraph(base),
        event: { event: 'TYPE_UPDATED', payload: { typeId: 'DoorType_A_80x210' } },
        eventBus: createVestaBimEventBus(),
      }
    )

    expect(result.updateOrder.indexOf('DoorType_A_80x210')).toBeLessThan(result.updateOrder.indexOf('D_TYPE_1'))
    expect(result.dirtyNodeIds).toEqual(expect.arrayContaining(['DoorType_A_80x210', 'D_TYPE_1', 'D_TYPE_2', 'D_TYPE_3']))
    expect(result.snapshot.doors?.map((door) => door.width_m)).toEqual([1, 1, 1])
    expect(result.snapshot.doors?.map((door) => door.params.width)).toEqual([1, 1, 1])
    expect(result.snapshot.walls?.[0].openings?.map((opening: any) => opening.width_m)).toEqual([1, 1, 1])
    expect(result.validation.valid).toBe(true)
  })

  it('runs Sprint 118 type propagation for 10 instances with explicit priority order', () => {
    const snapshot = {
      families: [{ id: 'Family_Door_S118', category: 'door', parameters: { material: 'Wood' } }],
      types: [
        {
          id: 'DoorType_S118',
          familyId: 'Family_Door_S118',
          name: 'Sprint 118 Door',
          parameters: { width: 0.8, height: 2.1, thickness: 0.04 },
        },
      ],
      walls: [{ id: 'W_S118', level_id: 'level_0', x1: 0, y1: 0, x2: 20, y2: 0 }],
      doors: Array.from({ length: 10 }, (_, index) => ({
        id: `D_S118_${index + 1}`,
        typeId: 'DoorType_S118',
        wall_id: 'W_S118',
        offset_m: 1 + index * 1.5,
      })),
    }

    const result = updateVestaTypeAndPropagate(snapshot as any, 'DoorType_S118', {
      width: 1,
      material: 'Steel',
    })

    expect(VESTA_PARAM_PRIORITY).toEqual(['override', 'constraint', 'type', 'default'])
    expect(result.propagatedInstanceIds).toHaveLength(10)
    expect(result.skippedOverrideInstanceIds).toEqual([])
    expect(result.snapshot.doors?.map((door) => door.width_m)).toEqual(Array(10).fill(1))
    expect(result.snapshot.doors?.map((door) => door.material)).toEqual(Array(10).fill('Steel'))
    expect(result.validation.valid).toBe(true)
  })

  it('skips overridden instances when a type changes', () => {
    const result = updateVestaTypeAndPropagate(
      {
        families: [{ id: 'Family_Door_S118', category: 'door', parameters: { material: 'Wood' } }],
        types: [
          {
            id: 'DoorType_S118',
            familyId: 'Family_Door_S118',
            name: 'Sprint 118 Door',
            parameters: { width: 0.8, height: 2.1, thickness: 0.04 },
          },
        ],
        walls: [{ id: 'W_S118', level_id: 'level_0', x1: 0, y1: 0, x2: 20, y2: 0 }],
        doors: Array.from({ length: 10 }, (_, index) => ({
          id: `D_S118_${index + 1}`,
          typeId: 'DoorType_S118',
          wall_id: 'W_S118',
          offset_m: 1 + index * 1.5,
          overrides: index === 3 ? { width_m: 0.92, material: 'Custom Wood' } : undefined,
        })),
      } as any,
      'DoorType_S118',
      { width: 1.1, material: 'Steel' }
    )

    const overridden = result.snapshot.doors?.find((door) => door.id === 'D_S118_4')
    const inherited = result.snapshot.doors?.filter((door) => door.id !== 'D_S118_4') ?? []

    expect(result.skippedOverrideInstanceIds).toEqual(['D_S118_4'])
    expect(overridden).toMatchObject({ width_m: 0.92, material: 'Custom Wood' })
    expect(inherited.every((door) => door.width_m === 1.1 && door.material === 'Steel')).toBe(true)
  })

  it('respects parametric constraints over type values and logs conflicts without breaking the model', () => {
    const warnSpy = vi.spyOn(console, 'warn').mockImplementation(() => undefined)
    const result = updateVestaTypeAndPropagate(
      {
        families: [{ id: 'Family_Door_S118', category: 'door', parameters: { material: 'Wood' } }],
        types: [
          {
            id: 'DoorType_S118',
            familyId: 'Family_Door_S118',
            name: 'Sprint 118 Door',
            parameters: { width: 0.8, height: 2.1, thickness: 0.04 },
          },
        ],
        walls: [{ id: 'W_S118', level_id: 'level_0', x1: 0, y1: 0, x2: 20, y2: 0 }],
        doors: Array.from({ length: 10 }, (_, index) => ({
          id: `D_S118_${index + 1}`,
          typeId: 'DoorType_S118',
          wall_id: 'W_S118',
          offset_m: 1 + index * 1.5,
        })),
        constraints: [
          {
            id: 'C_D5_WIDTH_LOCK',
            type: 'lock',
            targetId: 'D_S118_5',
            params: { parameter: 'width', value: 0.75 },
          },
        ],
      } as any,
      'DoorType_S118',
      { width: 1.2 }
    )
    expect(warnSpy).toHaveBeenCalledWith(expect.stringContaining('parametric conflict'))
    warnSpy.mockRestore()

    expect(result.constrainedInstanceIds).toEqual(['D_S118_5'])
    expect(result.snapshot.doors?.find((door) => door.id === 'D_S118_5')).toMatchObject({ width_m: 0.75 })
    expect(result.snapshot.doors?.filter((door) => door.id !== 'D_S118_5').every((door) => door.width_m === 1.2)).toBe(true)
    expect(result.validation.valid).toBe(true)
  })

  it('debounces and groups batched type updates', async () => {
    vi.useFakeTimers()
    try {
      const flushes: any[] = []
      const batcher = createVestaTypeUpdateBatcher(
        {
          families: [{ id: 'Family_Door_S118', category: 'door', parameters: { material: 'Wood' } }],
          types: [
            {
              id: 'DoorType_S118',
              familyId: 'Family_Door_S118',
              name: 'Sprint 118 Door',
              parameters: { width: 0.8, height: 2.1, thickness: 0.04 },
            },
          ],
          walls: [{ id: 'W_S118', level_id: 'level_0', x1: 0, y1: 0, x2: 20, y2: 0 }],
          doors: Array.from({ length: 10 }, (_, index) => ({
            id: `D_S118_${index + 1}`,
            typeId: 'DoorType_S118',
            wall_id: 'W_S118',
            offset_m: 1 + index * 1.5,
          })),
        } as any,
        { debounceMs: 25, onFlush: (result) => flushes.push(result) }
      )
      const first = batcher.schedule('DoorType_S118', { width: 0.95 })
      const second = batcher.schedule('DoorType_S118', { height: 2.3 })

      expect(flushes).toHaveLength(0)
      await vi.advanceTimersByTimeAsync(25)
      const [firstResult, secondResult] = await Promise.all([first, second])

      expect(firstResult).toBe(secondResult)
      expect(flushes).toHaveLength(1)
      expect(firstResult.groupedUpdateCount).toBe(1)
      expect(firstResult.snapshot.doors?.every((door) => door.width_m === 0.95 && door.height_m === 2.3)).toBe(true)
      expect(batcher.snapshot().doors?.[0].width_m).toBe(0.95)
      batcher.dispose()
    } finally {
      vi.useRealTimers()
    }
  })

  it('moves a wall while hosted doors follow by offset instead of duplicating geometry state', () => {
    const base = normalizeVestaParametricSnapshot({
      walls: [{ id: 'W1', level_id: 'level_0', x1: 0, y1: 0, x2: 4, y2: 0 }],
      doors: [{ id: 'D1', wall_id: 'W1', offset_m: 1.5, width_m: 0.9 }],
    } as any)
    const moved = moveWallWithRelations(base, 'W1', 2, 1)

    expect(moved.walls?.[0]).toMatchObject({ x1: 2, y1: 1, x2: 6, y2: 1 })
    expect(moved.doors?.[0]).toMatchObject({ wall_id: 'W1', x: 3.5, y: 1, ifc_class: 'IfcDoor' })
    expect(moved.walls?.[0].openings?.[0]).toMatchObject({ id: 'D1', offset_m: 1.5 })
  })

  it('exposes explicit wall-opening relation helpers for Sprint 113', () => {
    const wall = { id: 'W1', level_id: 'level_0', x1: 0, y1: 0, x2: 4, y2: 0 }
    const attached = attachOpeningToWall({ id: 'D1', x: 2, y: 0.35, width_m: 0.9 }, wall, 'door')
    const synced = syncOpeningsWithWall({ ...wall, y1: 1, y2: 1 }, [attached])

    expect(attached).toMatchObject({
      id: 'D1',
      wall_id: 'W1',
      host_id: 'W1',
      host_type: 'wall',
      x: 2,
      y: 0,
      ifc_class: 'IfcDoor',
      parameters: {
        material: 'Wood',
        level: 'level_0',
        height: 2.1,
        thickness: 0.04,
        type: 'DoorType_Single_90cm',
      },
      ifc: {
        entity: 'IfcDoor',
        host: 'W1',
        cuts_host: true,
      },
    })
    expect(synced.openings[0]).toMatchObject({ id: 'D1', wall_id: 'W1', x: 2, y: 1 })
    expect(synced.wall.openings[0]).toMatchObject({ id: 'D1', offset_m: 2 })
  })

  it('syncs hosted openings and cascades them when their wall is deleted', () => {
    const base = normalizeVestaParametricSnapshot({
      walls: [{ id: 'W1', level_id: 'level_0', x1: 0, y1: 0, x2: 4, y2: 0 }],
      doors: [{ id: 'D1', wall_id: 'W1', offset_m: 1.5 }],
      windows: [{ id: 'WIN1', wall_id: 'W1', offset_m: 3 }],
    } as any)
    const moved = moveWallWithRelations(base, 'W1', 0, 2)

    expect(moved.doors?.[0]).toMatchObject({ wall_id: 'W1', x: 1.5, y: 2 })
    expect(moved.windows?.[0]).toMatchObject({ wall_id: 'W1', x: 3, y: 2 })

    const deleted = deleteWallWithRelations(moved, 'W1')
    expect(deleted.walls).toEqual([])
    expect(deleted.doors).toEqual([])
    expect(deleted.windows).toEqual([])
  })

  it('generates floor and roof dependencies from a closed wall contour', () => {
    const walls = [
      { id: 'W1', level_id: 'level_0', top_level_id: 'level_1', x1: 0, y1: 0, x2: 5, y2: 0 },
      { id: 'W2', level_id: 'level_0', top_level_id: 'level_1', x1: 5, y1: 0, x2: 5, y2: 3 },
      { id: 'W3', level_id: 'level_0', top_level_id: 'level_1', x1: 5, y1: 3, x2: 0, y2: 3 },
      { id: 'W4', level_id: 'level_0', top_level_id: 'level_1', x1: 0, y1: 3, x2: 0, y2: 0 },
    ]

    const floor = generateFloorFromWalls(walls, { id: 'F1', levelId: 'level_0' })
    const roof = generateRoofFromWalls(walls, { id: 'R1', baseLevelId: 'level_0', topLevelId: 'level_1' })

    expect(floor).toMatchObject({
      id: 'F1',
      ifc_class: 'IfcSlab',
      predefined_type: 'FLOOR',
      area_m2: 15,
      dependency: { type: 'wall_contour', wall_ids: ['W1', 'W2', 'W3', 'W4'] },
      parameters: { material: 'Concrete', level: 'level_0', thickness: 0.08, type: 'FloorType_Generic_8cm' },
    })
    expect(roof).toMatchObject({
      id: 'R1',
      ifc_class: 'IfcRoof',
      closes_volume: true,
      dependency: { type: 'top_wall_contour', wall_ids: ['W1', 'W2', 'W3', 'W4'] },
      ifc: { entity: 'IfcRoof', closes_volume: true },
    })
  })

  it('updates wall-dependent floors automatically when the wall contour changes', () => {
    const walls = [
      { id: 'W1', level_id: 'level_0', x1: 0, y1: 0, x2: 5, y2: 0 },
      { id: 'W2', level_id: 'level_0', x1: 5, y1: 0, x2: 5, y2: 3 },
      { id: 'W3', level_id: 'level_0', x1: 5, y1: 3, x2: 0, y2: 3 },
      { id: 'W4', level_id: 'level_0', x1: 0, y1: 3, x2: 0, y2: 0 },
    ]
    const floor = generateFloorFromWalls(walls, { id: 'F1' })
    const movedWalls = walls.map((wall) => ({
      ...wall,
      x1: wall.x1 + 1,
      y1: wall.y1 + 2,
      x2: wall.x2 + 1,
      y2: wall.y2 + 2,
    }))
    const updated = normalizeVestaParametricSnapshot({
      walls: movedWalls,
      slabs: [floor],
    } as any)

    expect(updated.slabs?.[0]).toMatchObject({
      id: 'F1',
      polygon: [
        [1, 2],
        [6, 2],
        [6, 5],
        [1, 5],
      ],
      valid_contour: true,
      area_m2: 15,
    })
  })

  it('builds a dependency graph with wall dependents and dirty propagation', () => {
    const wallsA = rectangleWalls('WA_')
    const wallsB = rectangleWalls('WB_', 10, 0)
    const floorA = generateFloorFromWalls(wallsA, { id: 'F_A' })
    const floorB = generateFloorFromWalls(wallsB, { id: 'F_B' })
    const roofA = generateRoofFromWalls(wallsA, { id: 'R_A', topLevelId: 'level_1' })
    const base = normalizeVestaParametricSnapshot({
      walls: [...wallsA, ...wallsB],
      doors: [{ id: 'D_A', wall_id: 'WA_1', offset_m: 2 }],
      slabs: [floorA, floorB],
      roofs: [roofA],
    } as any)
    const graph = buildDependencyGraph(base)

    expect(graph.nodes.get('WA_1')).toMatchObject({
      id: 'WA_1',
      type: 'wall',
      dependents: expect.arrayContaining(['D_A', 'F_A', 'R_A']),
    })
    expect(graph.nodes.get('F_A')).toMatchObject({
      dependsOn: expect.arrayContaining(['WA_1', 'WA_2', 'WA_3', 'WA_4']),
      dirty: false,
    })
    const order = topologicalSort(graph)
    expect(order.indexOf('WA_1')).toBeLessThan(order.indexOf('D_A'))
    expect(order.indexOf('D_A')).toBeLessThan(order.indexOf('F_A'))
    expect(order.indexOf('F_A')).toBeLessThan(order.indexOf('R_A'))

    const movedWallsA = wallsA.map((wall) => ({
      ...wall,
      x1: wall.x1 + 1,
      y1: wall.y1 + 1,
      x2: wall.x2 + 1,
      y2: wall.y2 + 1,
    }))
    const eventBus = createVestaBimEventBus()
    const result = updateModelFrom(
      {
        ...base,
        walls: [...movedWallsA, ...wallsB],
      } as any,
      'WA_1',
      {
        graph,
        event: { event: 'WALL_UPDATED', payload: { wallId: 'WA_1' } },
        eventBus,
      }
    )

    expect(result.dirtyNodeIds).toEqual(expect.arrayContaining(['WA_1', 'D_A', 'F_A', 'R_A']))
    expect(result.dirtyNodeIds).not.toContain('F_B')
    expect(result.updateOrder.indexOf('WA_1')).toBeLessThan(result.updateOrder.indexOf('D_A'))
    expect(result.updateOrder.indexOf('D_A')).toBeLessThan(result.updateOrder.indexOf('F_A'))
    expect(result.updateOrder.indexOf('F_A')).toBeLessThan(result.updateOrder.indexOf('R_A'))
    expect(result.snapshot.doors?.find((door) => door.id === 'D_A')).toMatchObject({ x: 3, y: 1 })
    expect(result.snapshot.slabs?.find((slab) => slab.id === 'F_A')).toMatchObject({
      polygon: [
        [1, 1],
        [6, 1],
        [6, 4],
        [1, 4],
      ],
    })
    expect(result.snapshot.slabs?.find((slab) => slab.id === 'F_B')).toMatchObject({
      polygon: floorB?.polygon,
    })
    expect(result.snapshot.roofs?.find((roof) => roof.id === 'R_A')).toMatchObject({
      footprint: [
        [1, 1],
        [6, 1],
        [6, 4],
        [1, 4],
      ],
    })
    expect(result.graph.nodes.get('D_A')?.dirty).toBe(false)
    expect(result.graph.nodes.get('F_A')?.dirty).toBe(false)
    expect(result.graph.nodes.get('R_A')?.dirty).toBe(false)
    expect(result.validation.valid).toBe(true)
    expect(eventBus.emitted.map((entry) => entry.event)).toEqual(
      expect.arrayContaining(['WALL_UPDATED', 'FLOOR_RECALCULATED'])
    )
  })

  it('uses design constraints as graph dependencies and keeps locked walls fixed', () => {
    const base = normalizeVestaParametricSnapshot({
      walls: [
        { id: 'LOCK_SRC', level_id: 'level_0', x1: 0, y1: 0, x2: 4, y2: 0 },
        { id: 'LOCK_TARGET', level_id: 'level_0', x1: 0, y1: 2, x2: 4, y2: 2, locked: true },
      ],
      constraints: [
        {
          id: 'C_LOCK_PARALLEL',
          type: 'PARALLEL',
          sourceId: 'LOCK_SRC',
          targetId: 'LOCK_TARGET',
          params: { offset_x: 0, offset_y: 2 },
        },
      ],
    } as any)
    const graph = buildDependencyGraph(base)
    const result = updateModelFrom(
      {
        ...base,
        walls: base.walls?.map((wall) =>
          wall.id === 'LOCK_SRC'
            ? { ...wall, x1: wall.x1 + 1, y1: wall.y1 + 1, x2: wall.x2 + 1, y2: wall.y2 + 1 }
            : wall
        ),
      } as any,
      'LOCK_SRC',
      {
        graph,
        event: { event: 'WALL_UPDATED', payload: { wallId: 'LOCK_SRC' } },
        eventBus: createVestaBimEventBus(),
      }
    )

    expect(graph.nodes.get('LOCK_SRC')?.dependents).toContain('LOCK_TARGET')
    expect(result.dirtyNodeIds).toEqual(expect.arrayContaining(['LOCK_SRC', 'LOCK_TARGET']))
    expect(result.snapshot.walls?.find((wall) => wall.id === 'LOCK_SRC')).toMatchObject({ x1: 1, y1: 1, auto: false })
    expect(result.snapshot.walls?.find((wall) => wall.id === 'LOCK_TARGET')).toMatchObject({
      x1: 0,
      y1: 2,
      x2: 4,
      y2: 2,
      locked: true,
    })
  })

  it('propagates a parallel constraint after the user action and before dependent geometry', () => {
    const walls = [
      { id: 'PAR_SRC', level_id: 'level_0', x1: 0, y1: 0, x2: 4, y2: 0 },
      { id: 'PAR_TARGET', level_id: 'level_0', x1: 0, y1: 2, x2: 4, y2: 2 },
    ]
    const base = normalizeVestaParametricSnapshot({
      walls,
      constraints: [
        {
          id: 'C_PARALLEL',
          type: 'PARALLEL',
          sourceId: 'PAR_SRC',
          targetId: 'PAR_TARGET',
          params: { offset_x: 0, offset_y: 2 },
        },
      ],
    } as any)
    const result = updateModelFrom(
      {
        ...base,
        walls: base.walls?.map((wall) =>
          wall.id === 'PAR_SRC'
            ? { ...wall, x1: wall.x1 + 1, y1: wall.y1 + 1, x2: wall.x2 + 1, y2: wall.y2 + 1 }
            : wall
        ),
      } as any,
      'PAR_SRC',
      {
        graph: buildDependencyGraph(base),
        event: { event: 'WALL_UPDATED', payload: { wallId: 'PAR_SRC' } },
        eventBus: createVestaBimEventBus(),
      }
    )

    expect(result.updateOrder.indexOf('PAR_SRC')).toBeLessThan(result.updateOrder.indexOf('PAR_TARGET'))
    expect(result.snapshot.walls?.find((wall) => wall.id === 'PAR_TARGET')).toMatchObject({
      x1: 1,
      y1: 3,
      x2: 5,
      y2: 3,
    })
  })

  it('respects manual override on hosted openings and generated floors', () => {
    const walls = rectangleWalls('OV_')
    const floor = generateFloorFromWalls(walls, { id: 'F_OVERRIDE' })
    const base = normalizeVestaParametricSnapshot({
      walls,
      doors: [{ id: 'D_OVERRIDE', wall_id: 'OV_1', offset_m: 2, auto: false }],
      slabs: floor ? [{ ...floor, auto: false }] : [],
    } as any)
    const originalDoor = base.doors?.find((door) => door.id === 'D_OVERRIDE')
    const originalFloor = base.slabs?.find((slab) => slab.id === 'F_OVERRIDE')
    const result = updateModelFrom(
      {
        ...base,
        walls: base.walls?.map((wall) =>
          wall.id === 'OV_1' ? { ...wall, x1: wall.x1, y1: wall.y1 + 1, x2: wall.x2, y2: wall.y2 + 1 } : wall
        ),
      } as any,
      'OV_1',
      {
        graph: buildDependencyGraph(base),
        event: { event: 'WALL_UPDATED', payload: { wallId: 'OV_1' } },
        eventBus: createVestaBimEventBus(),
      }
    )

    expect(result.snapshot.doors?.find((door) => door.id === 'D_OVERRIDE')).toMatchObject({
      x: originalDoor?.x,
      y: originalDoor?.y,
      auto: false,
    })
    expect(result.snapshot.walls?.find((wall) => wall.id === 'OV_1')?.openings?.[0]).toMatchObject({
      x: originalDoor?.x,
      y: originalDoor?.y,
    })
    expect(result.snapshot.slabs?.find((slab) => slab.id === 'F_OVERRIDE')).toMatchObject({
      polygon: originalFloor?.polygon,
      auto: false,
    })
  })

  it('detects graph cycles and blocks partial updates', () => {
    const walls = rectangleWalls('CY_')
    const floor = generateFloorFromWalls(walls, { id: 'F_CYCLE' })
    const base = normalizeVestaParametricSnapshot({ walls, slabs: [floor] } as any)
    const graph = buildDependencyGraph(base)
    graph.nodes.get('CY_1')?.dependsOn.push('F_CYCLE')
    graph.nodes.get('F_CYCLE')?.dependents.push('CY_1')
    graph.edges.push({ from: 'F_CYCLE', to: 'CY_1', relation: 'invalid_cycle' })

    const cycle = detectCycle(graph)
    expect(cycle.hasCycle).toBe(true)
    expect(cycle.cycle).toEqual(expect.arrayContaining(['CY_1', 'F_CYCLE']))
    expect(topologicalSort(graph)).toEqual([])

    const errorSpy = vi.spyOn(console, 'error').mockImplementation(() => undefined)
    const result = updateModelFrom(
      {
        ...base,
        walls: base.walls?.map((wall) =>
          wall.id === 'CY_1' ? { ...wall, x1: wall.x1 + 1, x2: wall.x2 + 1 } : wall
        ),
      } as any,
      'CY_1',
      {
        graph,
        event: { event: 'WALL_UPDATED', payload: { wallId: 'CY_1' } },
        eventBus: createVestaBimEventBus(),
      }
    )
    errorSpy.mockRestore()

    expect(result.cycle.hasCycle).toBe(true)
    expect(result.updatedNodeIds).toEqual([])
    expect(result.dirtyNodeIds).toEqual([])
    expect(result.events).toEqual([])
  })

  it('validates missing dependencies, orphans and invalid geometry', () => {
    const invalid = normalizeVestaParametricSnapshot({
      walls: [{ id: 'W_BAD', level_id: 'level_0', x1: 0, y1: 0, x2: 0, y2: 0 }],
      doors: [{ id: 'D_ORPHAN', wall_id: 'W_MISSING', offset_m: 1 }],
      slabs: [{ id: 'F_BAD', polygon: [[0, 0], [1, 0]], source_wall_ids: ['W_MISSING'] }],
      roofs: [{ id: 'R_BAD', footprint: [[0, 0], [1, 0]], source_wall_ids: ['W_MISSING'] }],
    } as any)
    const validation = validateModel(invalid)

    expect(validation.valid).toBe(false)
    expect(validation.errors).toEqual(
      expect.arrayContaining([
        'wall W_BAD has invalid geometry',
        'opening D_ORPHAN is orphaned',
        'surface F_BAD has invalid polygon',
        'surface F_BAD depends on missing wall W_MISSING',
        'roof R_BAD has invalid footprint',
        'roof R_BAD depends on missing wall W_MISSING',
      ])
    )
  })

  it('runs wall deletion as a graph event and removes dependent elements only', () => {
    const wallsA = rectangleWalls('DA_')
    const wallsB = rectangleWalls('DB_', 12, 0)
    const floorA = generateFloorFromWalls(wallsA, { id: 'F_DELETE' })
    const floorB = generateFloorFromWalls(wallsB, { id: 'F_KEEP' })
    const roofA = generateRoofFromWalls(wallsA, { id: 'R_DELETE', topLevelId: 'level_1' })
    const base = normalizeVestaParametricSnapshot({
      walls: [...wallsA, ...wallsB],
      doors: [{ id: 'D_DELETE', wall_id: 'DA_1', offset_m: 2 }],
      windows: [{ id: 'WIN_DELETE', wall_id: 'DA_1', offset_m: 3 }],
      slabs: [floorA, floorB],
      roofs: [roofA],
    } as any)
    const result = updateModelFrom(
      {
        ...base,
        walls: base.walls?.filter((wall) => wall.id !== 'DA_1'),
      } as any,
      'DA_1',
      {
        graph: buildDependencyGraph(base),
        event: { event: 'WALL_DELETED', payload: { wallId: 'DA_1' } },
        eventBus: createVestaBimEventBus(),
      }
    )

    expect(result.deletedNodeIds).toEqual(expect.arrayContaining(['D_DELETE', 'WIN_DELETE', 'F_DELETE', 'R_DELETE']))
    expect(result.snapshot.doors?.map((door) => door.id)).not.toContain('D_DELETE')
    expect(result.snapshot.windows?.map((windowItem) => windowItem.id)).not.toContain('WIN_DELETE')
    expect(result.snapshot.slabs?.map((slab) => slab.id)).toEqual(['F_KEEP'])
    expect(result.snapshot.walls?.map((wall) => wall.id)).toContain('DB_1')
    expect(result.validation.valid).toBe(true)
  })

  it('supports event bus subscriptions for BIM update events', () => {
    const bus = createVestaBimEventBus()
    const received: string[] = []
    const unsubscribe = bus.on('WALL_UPDATED', (payload) => {
      received.push(String(payload.wallId))
    })

    bus.emit('WALL_UPDATED', { wallId: 'W_EVENT' })
    unsubscribe()
    bus.emit('WALL_UPDATED', { wallId: 'W_IGNORED' })

    expect(received).toEqual(['W_EVENT'])
    expect(bus.emitted).toHaveLength(2)
  })

  it('recalculates wall heights and stairs when levels change', () => {
    const snapshot = normalizeVestaParametricSnapshot({
      levels: [
        { id: 'level_0', elevation_m: 0 },
        { id: 'level_1', elevation_m: 3 },
      ],
      walls: [{ id: 'W1', level_id: 'level_0', top_level_id: 'level_1', x1: 0, y1: 0, x2: 5, y2: 0 }],
      stairs: [{ id: 'S1', base_level_id: 'level_0', top_level_id: 'level_1', auto_height: true }],
    } as any)
    const updated = updateLevelAndRecalculate(snapshot, 'level_1', 3.5)

    expect(updated.walls?.[0].height_m).toBe(3.5)
    expect(updated.stairs?.[0].height_m).toBe(3.5)
    expect(updated.stairs?.[0].riser_m).toBeGreaterThan(0)
  })

  it('supports endpoint, midpoint, intersection, perpendicular and grid snaps', () => {
    const walls = [
      { id: 'W1', x1: 0, y1: 0, x2: 4, y2: 0 },
      { id: 'W2', x1: 2, y1: -1, x2: 2, y2: 2 },
    ]

    expect(snapVestaPoint({ x: 0.05, y: 0.04 }, walls).label).toBe('endpoint')
    expect(snapVestaPoint({ x: 3.95, y: 0.04 }, walls).label).toBe('endpoint')
    expect(snapVestaPoint({ x: 2, y: 0.1 }, [walls[0]]).label).toBe('midpoint')
    expect(snapVestaPoint({ x: 2.03, y: 0.02 }, walls).label).toBe('intersection')
    expect(snapVestaPoint({ x: 1.95, y: -0.5 }, [walls[1]]).label).toBe('perpendicular')
    expect(snapVestaPoint({ x: 1.1, y: 1.1 }, [], { gridStep: 0.5 })).toMatchObject({ x: 1, y: 1, label: 'grid' })
  })

  it('prioritizes professional orthogonal and alignment guides before falling back to grid', () => {
    const walls = [
      { id: 'W1', x1: 0, y1: 0, x2: 4, y2: 0 },
      { id: 'W2', x1: 6, y1: 1, x2: 6, y2: 4 },
    ]

    expect(
      snapVestaPoint(
        { x: 3.2, y: 0.08 },
        [],
        { contextPoint: { x: 0, y: 0 }, tolerance: 0.2, gridStep: 1 }
      )
    ).toMatchObject({ x: 3.2, y: 0, label: 'orthogonal' })

    expect(
      snapVestaPoint(
        { x: 5.92, y: 2.5 },
        [],
        {
          alignmentPoints: [
            { x: 6, y: 1 },
            { x: 6, y: 4 },
          ],
          tolerance: 0.2,
          gridStep: 1,
        }
      )
    ).toMatchObject({ x: 6, y: 2.5, label: 'alignment' })
  })

  it('snaps active polyline endpoints before orthogonal and grid fallback', () => {
    const result = snapVestaPoint(
      { x: 0.08, y: 0.06 },
      [],
      {
        contextPoint: { x: 0.08, y: 1.4 },
        extraEndpoints: [{ x: 0, y: 0 }],
        tolerance: 0.12,
        gridStep: 0.5,
      }
    )

    expect(result).toMatchObject({ x: 0, y: 0, label: 'endpoint', magnetic: true })
  })

  it('runs the Sprint 105 professional gate as a build-blocking contract', () => {
    const result = validateSprint105ProfessionalFlow()

    expect(result.ok).toBe(true)
    expect(result.checks).toMatchObject({
      levelsCreated: true,
      wallsDrawn: true,
      wallsAligned: true,
      doorsHosted: true,
      doorFollowsMovedWall: true,
      floorCreated: true,
      contourEdited: true,
      stairCreated: true,
      stairRecalculates: true,
    })
  })
})
