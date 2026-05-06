/* @vitest-environment jsdom */
import React, { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { Sidebar } from './Sidebar'
import { useAppStore } from '@/state/appStore'

describe('Sidebar canonical product aliases', () => {
  let container: HTMLDivElement
  let root: Root | null

  beforeEach(() => {
    ;(globalThis as typeof globalThis & { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true
    useAppStore.setState({ activeModule: 'hub' } as any)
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

  it('renders canonical names and routes Vulcano to the structural module', async () => {
    const onLayoutPresetChange = vi.fn()
    root = createRoot(container)

    await act(async () => {
      root?.render(<Sidebar layoutPreset="technical" onLayoutPresetChange={onLayoutPresetChange} />)
    })

    expect(container.textContent).toContain('Vulcano')
    expect(container.textContent).toContain('Netuno')
    expect(container.textContent).toContain('Jupiter')
    expect(container.textContent).toContain('Apolo')

    const vulcanoButton = Array.from(container.querySelectorAll('button')).find((button) =>
      button.textContent?.includes('Vulcano')
    )
    expect(vulcanoButton).toBeTruthy()

    await act(async () => {
      vulcanoButton?.dispatchEvent(new MouseEvent('click', { bubbles: true }))
    })

    expect(useAppStore.getState().activeModule).toBe('vulcano')
  })
})
