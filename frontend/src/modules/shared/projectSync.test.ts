import { describe, expect, it } from 'vitest'

import { resolveSyncedProjectField } from './projectSync'

describe('resolveSyncedProjectField', () => {
  it('adopts the next project value when the local field is empty', () => {
    expect(resolveSyncedProjectField('', '', 'prj_new')).toBe('prj_new')
  })

  it('rebinds stale module state when it still mirrors the previous project', () => {
    expect(resolveSyncedProjectField('prj_old', 'prj_old', 'prj_new')).toBe('prj_new')
  })

  it('preserves explicit local overrides that differ from the project handoff', () => {
    expect(resolveSyncedProjectField('custom_manual', 'prj_old', 'prj_new')).toBe('custom_manual')
  })

  it('clears mirrored state when the active project is removed', () => {
    expect(resolveSyncedProjectField('prj_old', 'prj_old', '')).toBe('')
  })
})
