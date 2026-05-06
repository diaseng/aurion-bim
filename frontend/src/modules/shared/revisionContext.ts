import { projectsAPI } from '@/api'
import type { RevisionSummary } from '@/types'

export interface LatestPublishedRevisionResult {
  latestRevision: RevisionSummary | null
  revisionId: string
  error: string
}

export async function loadLatestPublishedRevision(projectId: string): Promise<LatestPublishedRevisionResult> {
  const response = await projectsAPI.listRevisions(projectId)
  if (response.error) {
    return {
      latestRevision: null,
      revisionId: '',
      error: response.error,
    }
  }

  const revisions = Array.isArray(response.data) ? response.data : []
  const latestRevision = revisions.length ? revisions[revisions.length - 1] : null
  return {
    latestRevision,
    revisionId: latestRevision?.revision_id || '',
    error: '',
  }
}
