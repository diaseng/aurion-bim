import { describe, expect, it } from 'vitest'
import { ABNT_PLAN_CUT_HEIGHT_M, classifyAbntPlanHeight, resolveAbntPlanWallStrokeStyle } from './abntPlanRenderer'

describe('abntPlanRenderer', () => {
  it('classifies elements crossing the 1.20 m cut as cut lines', () => {
    const result = classifyAbntPlanHeight({ baseElevationM: 0, heightM: 2.8 })

    expect(ABNT_PLAN_CUT_HEIGHT_M).toBe(1.2)
    expect(result.layer).toBe('cut')
  })

  it('uses dashed lighter lines for elements above the cut plane', () => {
    expect(resolveAbntPlanWallStrokeStyle({
      height_m: 0.7,
      catalog: { base_elevation_m: 1.3 },
    })).toMatchObject({
      layer: 'above',
      width: 1.8,
      dash: '7 5',
      opacity: 0.58,
    })
  })

  it('keeps below-cut elements visible with medium continuous hierarchy', () => {
    expect(resolveAbntPlanWallStrokeStyle({
      height_m: 0.8,
      catalog: { base_elevation_m: 0 },
    })).toMatchObject({
      layer: 'below',
      width: 2.8,
      opacity: 0.95,
    })
  })

  it('keeps cut walls as the strongest plan weight', () => {
    expect(resolveAbntPlanWallStrokeStyle({
      height_m: 2.8,
      catalog: { base_elevation_m: 0 },
    })).toMatchObject({
      layer: 'cut',
      width: 5,
      opacity: 1,
    })
  })
})
