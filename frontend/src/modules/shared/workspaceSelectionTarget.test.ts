/* @vitest-environment jsdom */
import { describe, expect, it } from 'vitest'

import type { DisciplineResourceConfig } from './DisciplineWorkspace'
import { resolveWorkspaceSelectionTarget } from './DisciplineWorkspace'

const resources: DisciplineResourceConfig[] = [
  {
    key: 'layouts',
    label: 'Layouts',
    endpoint: '/projects/PRJ/revisions/REV/interior/layout',
    idPrefix: 'INT',
    description: 'layout test',
    fields: [],
    buildPayload: () => ({}),
    itemSummary: (item) => String(item?.id || ''),
    allowDelete: true,
  },
]

describe('resolveWorkspaceSelectionTarget', () => {
  it('maps nested interior furniture selection back to the parent layout resource', () => {
    const target = resolveWorkspaceSelectionTarget({
      resources,
      itemsByResource: {
        layouts: [
          {
            id: 'INT_LAYOUT_01',
            space_id: 'LIVING_01',
          },
        ],
      },
      selectedViewerElement: {
        id: 'INT_LAYOUT_01_ITEM',
        type: 'sofa',
        properties: {
          id: 'INT_LAYOUT_01_ITEM',
          layout_id: 'INT_LAYOUT_01',
          space_id: 'LIVING_01',
        },
      },
    })

    expect(target?.resource.key).toBe('layouts')
    expect(target?.itemId).toBe('INT_LAYOUT_01')
    expect(target?.elementId).toBe('INT_LAYOUT_01_ITEM')
    expect(target?.label).toBe('LIVING_01')
  })

  it('returns null when there is no active selection', () => {
    const target = resolveWorkspaceSelectionTarget({
      resources,
      itemsByResource: { layouts: [] },
      selectedViewerElement: null,
    })

    expect(target).toBeNull()
  })
})
