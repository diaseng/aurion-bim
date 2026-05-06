/* @vitest-environment jsdom */
import React, { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { LeftToolbar } from './LeftToolbar'
import { useAppStore } from '@/state/appStore'
import { useWorkspaceShellStore } from '@/state/workspaceShellStore'

describe('LeftToolbar', () => {
  let container: HTMLDivElement
  let root: Root | null

  beforeEach(() => {
    ;(globalThis as typeof globalThis & { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true
    useAppStore.setState({
      activeModule: 'vulcano',
      editMode: 'select',
      viewMode: '3d',
      activeWorkspaceViewKind: '3d',
    } as any)
    useWorkspaceShellStore.setState({
      activeRibbonAction: 'Selecionar',
      activeRibbonSection: 'structure',
      workflowMode: 'structural',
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

  it('applies module presets and global inspect state through the shared shell store', async () => {
    root = createRoot(container)

    await act(async () => {
      root?.render(<LeftToolbar />)
    })

    const columnTool = container.querySelector('[data-testid="left-toolbar-column"]')
    expect(columnTool).toBeTruthy()

    await act(async () => {
      columnTool?.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })

    expect(useWorkspaceShellStore.getState().activeRibbonAction).toBe('Pilar')
    expect(useWorkspaceShellStore.getState().activeRibbonSection).toBe('columns')
    expect(useWorkspaceShellStore.getState().interactionState).toBe('tool_selected')

    const inspectTool = container.querySelector('[data-testid="left-toolbar-inspect"]')
    expect(inspectTool).toBeTruthy()

    await act(async () => {
      inspectTool?.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })

    expect(useWorkspaceShellStore.getState().interactionState).toBe('inspecting')
    expect(useWorkspaceShellStore.getState().hud.toolLabel).toBe('Inspecionar')
  })
})
