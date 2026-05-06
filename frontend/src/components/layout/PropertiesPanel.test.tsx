/* @vitest-environment jsdom */
import React, { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { PropertiesPanel } from './PropertiesPanel'
import { useAppStore } from '@/state/appStore'
import { useWorkspaceShellStore } from '@/state/workspaceShellStore'

describe('PropertiesPanel quick actions', () => {
  let container: HTMLDivElement
  let root: Root | null

  beforeEach(() => {
    ;(globalThis as typeof globalThis & { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true
    useAppStore.setState({
      activeModule: 'vesta',
      currentProject: undefined,
      selectedElements: [],
      viewMode: '3d',
      editMode: 'select',
      showGrid: true,
      snapToGrid: true,
      snapToVertices: true,
      workspaceViews: [
        { id: 'default-floor-plan', name: 'Planta baixa', kind: 'floor_plan', source: 'default', scaleLabel: '1:100' },
        { id: 'default-3d', name: '3D', kind: '3d', source: 'default', scaleLabel: '1:100' },
      ],
      activeWorkspaceViewId: 'default-3d',
      activeWorkspaceViewKind: '3d',
      activeScaleLabel: '1:100',
      activeScaleRatio: 100,
      catalogAuthoringSelection: null,
    } as any)
    useWorkspaceShellStore.setState({
      activeRibbonAction: 'Selecionar',
      activeRibbonSection: 'create',
      workflowMode: 'project',
      interactionState: 'idle',
      hud: {
        toolLabel: 'Selecionar',
        modeLabel: 'idle',
        measurement: null,
        constraint: null,
        snap: null,
        hint: 'Selecione uma ferramenta para iniciar.',
      },
      selectionSummary: null,
    })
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

  it('applies discipline quick actions to the shared workspace state', async () => {
    root = createRoot(container)

    await act(async () => {
      root?.render(<PropertiesPanel layoutPreset="modeling" immersive={false} />)
    })

    const wallAction = container.querySelector('[data-testid="inspector-quick-action-parede"]')
    expect(wallAction).toBeTruthy()

    await act(async () => {
      wallAction?.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })

    expect(useWorkspaceShellStore.getState().activeRibbonAction).toBe('Parede')
    expect(useWorkspaceShellStore.getState().activeRibbonSection).toBe('architecture')
    expect(useWorkspaceShellStore.getState().interactionState).toBe('tool_selected')
    expect(useAppStore.getState().editMode).toBe('wall')

    const rotateAction = container.querySelector('[data-testid="inspector-quick-action-rotacionar"]')
    expect(rotateAction).toBeTruthy()

    await act(async () => {
      rotateAction?.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })

    expect(useWorkspaceShellStore.getState().activeRibbonAction).toBe('Rotacionar')
    expect(useWorkspaceShellStore.getState().activeRibbonSection).toBe('modify')
    expect(useWorkspaceShellStore.getState().interactionState).toBe('editing')
    expect(useAppStore.getState().editMode).toBe('rotate')
    expect(useWorkspaceShellStore.getState().hud.toolLabel).toBe('Rotacionar')
  })
})
