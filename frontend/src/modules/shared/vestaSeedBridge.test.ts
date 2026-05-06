/* @vitest-environment jsdom */
import { beforeEach, describe, expect, it } from 'vitest'
import {
  buildSmallBimSceneSeed,
  clearPendingVestaSeed,
  loadPendingVestaSeed,
  savePendingVestaSeed,
  summarizeVestaSeed,
} from './vestaSeedBridge'

describe('vestaSeedBridge', () => {
  beforeEach(() => {
    window.localStorage.clear()
  })

  it('persists and reloads a pending seed safely', () => {
    const seed = buildSmallBimSceneSeed({
      referenceMode: 'dxf',
      walls: [],
      openings: [],
      surfaces: [],
      costPreview: {
        total: 1200,
        wallLength: 0,
        floorArea: 0,
        roofArea: 0,
      },
    })

    savePendingVestaSeed(seed)
    expect(loadPendingVestaSeed()?.source_type).toBe('small_bim_editor_demo')

    clearPendingVestaSeed()
    expect(loadPendingVestaSeed()).toBeNull()
  })

  it('builds a readable seed summary for the Vesta bridge', () => {
    const seed = buildSmallBimSceneSeed({
      referenceMode: 'ifc',
      walls: [
        { id: 'W1', start: [0, 0], end: [16, 0] },
      ],
      openings: [
        { id: 'D1', kind: 'door', position: [4, 0], width: 4, height: 8 },
        { id: 'J1', kind: 'window', position: [10, 0], width: 4, height: 4 },
      ],
      surfaces: [
        { id: 'S1', kind: 'floor', points: [[0, 0], [16, 0], [16, 12], [0, 12]] },
        { id: 'R1', kind: 'roof', points: [[0, 0], [16, 0], [16, 12], [0, 12]] },
      ],
      costPreview: {
        total: 4200,
        wallLength: 4,
        floorArea: 12,
        roofArea: 12,
      },
    })

    const summary = summarizeVestaSeed(seed)
    expect(summary).toContain('Small BIM Editor Demo')
    expect(summary).toContain('5 elementos')
    expect(summary).toContain('small_bim_editor_demo')
  })
})
