import { describe, expect, it, vi } from 'vitest'

import { resolveRevisionWorkspaceState } from './revisionWorkspace'

describe('resolveRevisionWorkspaceState', () => {
  it('keeps attention states user-friendly without exposing "Erro real"', () => {
    const state = resolveRevisionWorkspaceState({
      moduleLabel: 'Lares',
      projectId: 'PRJ_001',
      revisionId: 'REV_001',
      latestRevision: null,
      loadingRevision: false,
      errorMessage: 'Falha inesperada no contrato interno',
      missingProjectDetail: 'Projeto ausente.',
      missingRevisionDetail: 'Revisao ausente.',
    })

    expect(state.kind).toBe('real_error')
    expect(state.title).toBe('Lares precisa de atencao')
    expect(state.title.toLowerCase()).not.toContain('erro real')
  })

  it('keeps a recovery action path when revision context is missing', () => {
    const refresh = vi.fn()
    const useLatest = vi.fn()
    const state = resolveRevisionWorkspaceState({
      moduleLabel: 'Lares',
      projectId: 'PRJ_001',
      revisionId: '',
      latestRevision: {
        revision_id: 'REV_002',
        description: 'latest',
        created_at: '2026-04-18T00:00:00Z',
      } as any,
      loadingRevision: false,
      errorMessage: '',
      missingProjectDetail: 'Projeto ausente.',
      missingRevisionDetail: 'Revisao ausente.',
      onRefresh: refresh,
      onUseLatestRevision: useLatest,
    })

    expect(state.kind).toBe('needs_publish_revision')
    expect(state.actions?.map((action) => action.label)).toContain('Usar REV_002')
    expect(state.actions?.map((action) => action.label)).toContain('Atualizar contexto')
  })
})
