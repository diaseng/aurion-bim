import { beforeEach, describe, expect, it } from 'vitest'
import { useAppStore } from './appStore'

describe('appStore workspace shell state', () => {
  beforeEach(() => {
    useAppStore.setState({
      activeModule: 'hub',
      viewMode: '3d',
      activeWorkspaceViewId: 'default-3d',
      activeWorkspaceViewKind: '3d',
      activeScaleLabel: '1:100',
      activeScaleRatio: 100,
      editMode: 'select',
      catalogAuthoringSelection: null,
    } as any)
  })

  it('keeps workspace view and scale in sync with the BIM shell', () => {
    const store = useAppStore.getState()

    store.setWorkspaceViews([
      {
        id: 'plan-l1',
        name: 'Pavimento L1',
        kind: 'floor_plan',
        levelId: 'L1',
        source: 'vesta',
        scaleLabel: '1:50',
      },
      {
        id: '3d-main',
        name: '3D',
        kind: '3d',
        source: 'vesta',
        scaleLabel: '1:100',
      },
    ])
    store.setActiveWorkspaceView({
      id: 'plan-l1',
      kind: 'floor_plan',
      name: 'Pavimento L1',
      scaleLabel: '1:50',
    })
    store.setWorkspaceScale('1:50', 50)

    const next = useAppStore.getState()
    expect(next.activeWorkspaceViewId).toBe('plan-l1')
    expect(next.activeWorkspaceViewKind).toBe('floor_plan')
    expect(next.viewMode).toBe('2d')
    expect(next.activeScaleLabel).toBe('1:50')
    expect(next.activeScaleRatio).toBe(50)
  })

  it('stores the active catalog-first authoring selection', () => {
    useAppStore.getState().setCatalogAuthoringSelection({
      moduleId: 'vesta',
      itemId: 'preset-wall-layered-br',
      itemLabel: 'Parede interna 14 cm',
      familyLabel: 'Parede interna',
      typeLabel: 'Alvenaria 14 cm',
      categoryLabel: 'walls',
      sourceLabel: 'catalog',
      ifcClass: 'IfcWall',
      sinapiCode: 'SINAPI_WALL_014',
      lodLabel: '300',
      materialLabel: 'Bloco ceramico',
      heightM: 2.8,
      thicknessM: 0.14,
      catalogSnapshot: {
        family_id: 'wall_internal',
        family_type: 'masonry_14cm',
        ifc_class: 'IfcWall',
        sinapi_code: 'SINAPI_WALL_014',
        lod: 300,
      },
      placementHint: 'Selecione o tipo e desenhe no canvas.',
      readyToDraw: true,
    })

    const next = useAppStore.getState()
    expect(next.catalogAuthoringSelection?.moduleId).toBe('vesta')
    expect(next.catalogAuthoringSelection?.typeLabel).toBe('Alvenaria 14 cm')
    expect(next.catalogAuthoringSelection?.readyToDraw).toBe(true)
    expect(next.catalogAuthoringSelection?.ifcClass).toBe('IfcWall')
    expect(next.catalogAuthoringSelection?.thicknessM).toBe(0.14)
  })

  it('cancels active authoring when switching away from Vesta', () => {
    useAppStore.setState({
      activeModule: 'vesta',
      editMode: 'wall',
      selectedElements: [{ id: 'W1' }],
      catalogAuthoringSelection: {
        moduleId: 'vesta',
        itemId: 'preset-wall-layered-br',
        itemLabel: 'Parede interna 14 cm',
        familyLabel: 'Parede interna',
        typeLabel: 'Alvenaria 14 cm',
        categoryLabel: 'walls',
        sourceLabel: 'catalog',
      },
    } as any)

    useAppStore.getState().setActiveModule('lares')

    const next = useAppStore.getState()
    expect(next.activeModule).toBe('lares')
    expect(next.editMode).toBe('select')
    expect(next.selectedElements).toEqual([])
    expect(next.catalogAuthoringSelection).toBeNull()
  })
})
