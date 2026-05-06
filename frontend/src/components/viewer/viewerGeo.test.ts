import { describe, expect, it } from 'vitest'
import { buildInitialViewerGeoState, filterElementsForViewer } from './viewerGeo'

describe('viewerGeo layer filtering', () => {
  it('keeps geo layers behind geo visibility and custom layers behind element visibility', () => {
    const geoState = buildInitialViewerGeoState({
      availableLayers: ['osm', 'trees', 'water'],
      initialVisibility: {
        osm: true,
        trees: false,
        water: true,
      },
      satellite: null,
      terrain: null,
    })

    const visible = filterElementsForViewer(
      [
        { id: 'W1', layer: 'vesta-walls' },
        { id: 'TREE_1', layer: 'trees' },
        { id: 'ZONE_1', layer: 'flora-zones' },
      ],
      geoState,
      {
        'vesta-walls': true,
        'flora-zones': false,
      }
    )

    expect(visible.map((item) => item.id)).toEqual(['W1'])
  })

  it('keeps unlayered elements visible', () => {
    const geoState = buildInitialViewerGeoState(null)
    const visible = filterElementsForViewer([{ id: 'GENERIC_1' }], geoState, {})
    expect(visible).toHaveLength(1)
    expect(visible[0].id).toBe('GENERIC_1')
  })
})
