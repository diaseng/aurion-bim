import { describe, expect, it } from 'vitest'
import {
  clampViewportTransform,
  ensureBoundsVisible,
  fitBoundsToViewport,
  projectViewportBounds,
  type ViewportFitOptions,
} from './viewportManager'

const options: ViewportFitOptions = {
  minScale: 10,
  maxScale: 80,
  paddingPx: 100,
  minWorldWidth: 4,
  minWorldHeight: 4,
  minVisiblePx: 80,
}

describe('ViewportManager math', () => {
  it('fits content inside the safe viewport padding', () => {
    const transform = fitBoundsToViewport(
      { minX: -10, minY: -5, maxX: 10, maxY: 5 },
      { width: 1000, height: 600 },
      options
    )
    const projected = projectViewportBounds(transform, { minX: -10, minY: -5, maxX: 10, maxY: 5 })

    expect(transform.scale).toBe(40)
    expect(projected.left).toBeCloseTo(100)
    expect(projected.right).toBeCloseTo(900)
    expect(projected.top).toBeCloseTo(100)
    expect(projected.bottom).toBeCloseTo(500)
  })

  it('clamps zoom and pan so content cannot be lost offscreen', () => {
    const clamped = clampViewportTransform(
      { scale: 500, translateX: -99999, translateY: 99999 },
      { minX: -5, minY: -5, maxX: 5, maxY: 5 },
      { width: 1000, height: 700 },
      options
    )
    const projected = projectViewportBounds(clamped, { minX: -5, minY: -5, maxX: 5, maxY: 5 })

    expect(clamped.scale).toBe(options.maxScale)
    expect(projected.right).toBeGreaterThanOrEqual(180)
    expect(projected.top).toBeLessThanOrEqual(574)
  })

  it('moves a target back into the safe visible area', () => {
    const next = ensureBoundsVisible(
      { scale: 30, translateX: -220, translateY: 200 },
      { minX: 8, minY: -1, maxX: 9, maxY: 1 },
      { minX: -10, minY: -5, maxX: 10, maxY: 5 },
      { width: 500, height: 400 },
      { ...options, paddingPx: 60 }
    )
    const projected = projectViewportBounds(next, { minX: 8, minY: -1, maxX: 9, maxY: 1 })

    expect(projected.left).toBeGreaterThanOrEqual(56)
    expect(projected.right).toBeLessThanOrEqual(500 - 56)
  })
})
