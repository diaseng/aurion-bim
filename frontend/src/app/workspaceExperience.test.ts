import { describe, expect, it } from 'vitest'
import { resolveChromeProfile } from './workspaceExperience'

describe('resolveChromeProfile', () => {
  it('hides non-critical panels while drawing on the canvas', () => {
    const profile = resolveChromeProfile({
      activeModule: 'vesta',
      showSidebar: true,
      showProperties: true,
      showConsole: true,
      focusMode: false,
      interactionState: 'drawing',
      hasSelectionContext: false,
      activeRibbonAction: 'Parede',
      editMode: 'wall',
    })

    expect(profile.immersive).toBe(true)
    expect(profile.showSidebar).toBe(false)
    expect(profile.showProperties).toBe(false)
    expect(profile.showConsole).toBe(false)
    expect(profile.compactRibbon).toBe(true)
    expect(profile.canvasDominant).toBe(true)
  })

  it('keeps contextual properties visible when a tool is armed before drawing', () => {
    const profile = resolveChromeProfile({
      activeModule: 'vesta',
      showSidebar: false,
      showProperties: true,
      showConsole: false,
      focusMode: false,
      interactionState: 'tool_selected',
      hasSelectionContext: false,
      activeRibbonAction: 'Parede',
      editMode: 'wall',
    })

    expect(profile.immersive).toBe(true)
    expect(profile.showSidebar).toBe(false)
    expect(profile.showProperties).toBe(true)
    expect(profile.compactRibbon).toBe(true)
  })

  it('keeps the canvas dominant while inspecting a contextual selection', () => {
    const profile = resolveChromeProfile({
      activeModule: 'vulcano',
      showSidebar: true,
      showProperties: true,
      showConsole: false,
      focusMode: false,
      interactionState: 'inspecting',
      hasSelectionContext: true,
      activeRibbonAction: 'Selecionar',
      editMode: 'select',
    })

    expect(profile.immersive).toBe(true)
    expect(profile.showSidebar).toBe(false)
    expect(profile.showProperties).toBe(true)
    expect(profile.canvasDominant).toBe(true)
  })
})
