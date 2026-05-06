/* @vitest-environment jsdom */
import React, { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { SmallBimEditorDemo } from './SmallBimEditorDemo'

describe('SmallBimEditorDemo', () => {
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
    vi.restoreAllMocks()
  })

  const renderDemo = async (
    onOpenModule?: (moduleId: any) => void,
    onOpenVestaSeed?: (seed: any) => void
  ) => {
    root = createRoot(container)
    await act(async () => {
      root?.render(
        <SmallBimEditorDemo onOpenModule={onOpenModule} onOpenVestaSeed={onOpenVestaSeed} />
      )
    })
  }

  it('renders, creates a wall and triggers a Saturno handoff CTA', async () => {
    const onOpenModule = vi.fn()
    await renderDemo(onOpenModule)

    expect(container.textContent).toContain('Mini editor comercial')
    expect(container.textContent).toContain('Referencia DXF')

    const wallButton = Array.from(container.querySelectorAll('button')).find((button) =>
      button.textContent?.includes('Parede')
    )
    const canvas = container.querySelector('svg[viewBox="0 0 560 320"]')

    expect(wallButton).toBeTruthy()
    expect(canvas).toBeTruthy()

    await act(async () => {
      wallButton?.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })

    await act(async () => {
      canvas?.dispatchEvent(
        new MouseEvent('click', {
          bubbles: true,
          clientX: 210,
          clientY: 180,
        })
      )
    })

    expect(container.textContent).toContain('Parede W5')

    const saturnoButton = Array.from(container.querySelectorAll('button')).find((button) =>
      button.textContent?.includes('Abrir Saturno visual')
    )
    expect(saturnoButton).toBeTruthy()

    await act(async () => {
      saturnoButton?.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })

    expect(onOpenModule).toHaveBeenCalledWith('saturno')
  }, 15000)

  it('exports a real Vesta seed when opening the bridge CTA', async () => {
    const onOpenModule = vi.fn()
    const onOpenVestaSeed = vi.fn()
    await renderDemo(onOpenModule, onOpenVestaSeed)

    const vestaButton = Array.from(container.querySelectorAll('button')).find((button) =>
      button.textContent?.includes('Abrir no Vesta')
    )
    expect(vestaButton).toBeTruthy()

    await act(async () => {
      vestaButton?.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })

    expect(onOpenModule).toHaveBeenCalledWith('vesta')
    expect(onOpenVestaSeed).toHaveBeenCalledTimes(1)
    expect(onOpenVestaSeed.mock.calls[0]?.[0]?.source_type).toBe('small_bim_editor_demo')
    expect(onOpenVestaSeed.mock.calls[0]?.[0]?.walls?.length).toBeGreaterThanOrEqual(4)
  })
})
