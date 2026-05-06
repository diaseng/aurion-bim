import { describe, expect, it } from 'vitest'
import { evaluateVestaConsistency } from './vestaConsistency'

describe('evaluateVestaConsistency', () => {
  it('passes a simple valid wall/opening setup', () => {
    const summary = evaluateVestaConsistency({
      walls: [{ id: 'W1', x1: 0, y1: 0, x2: 4, y2: 0 }],
      doors: [{ id: 'D1', wall_id: 'W1', offset_m: 1, width_m: 0.9 }],
      windows: [{ id: 'J1', wall_id: 'W1', offset_m: 2.8, width_m: 1.2 }],
      rooms: [{ id: 'R1', name: 'Sala' }],
      selectedWallId: 'W1',
    })

    expect(summary.status).toBe('pass')
    expect(summary.issues).toHaveLength(0)
  })

  it('flags short walls, orphaned openings and unnamed rooms', () => {
    const summary = evaluateVestaConsistency({
      walls: [
        { id: 'W1', x1: 0, y1: 0, x2: 0.2, y2: 0 },
        { id: 'W2', x1: 0, y1: 0, x2: 4, y2: 0 },
      ],
      doors: [
        { id: 'D1', wall_id: 'W2', offset_m: 1, width_m: 1.4 },
        { id: 'D2', wall_id: 'W2', offset_m: 1.5, width_m: 1.4 },
        { id: 'D3', wall_id: 'W999', offset_m: 1, width_m: 0.9 },
      ],
      rooms: [{ id: 'R1', name: '' }],
      selectedWallId: 'W2',
    })

    expect(summary.status).toBe('warning')
    expect(summary.shortWallCount).toBe(1)
    expect(summary.orphanedOpeningCount).toBe(1)
    expect(summary.overlappingOpeningCount).toBe(1)
    expect(summary.unnamedRoomCount).toBe(1)
    expect(summary.issues.length).toBeGreaterThanOrEqual(4)
    expect(summary.selectedWallIssueCount).toBeGreaterThanOrEqual(1)
  })
})
