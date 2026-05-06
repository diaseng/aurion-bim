import type { RevisionSummary } from '@/types'
import type { WorkspaceStateDescriptor } from './WorkspaceStatePanel'
import { isBackendUnavailableMessage } from './WorkspaceStatePanel'

function isMissingRevisionMessage(message: string | null | undefined): boolean {
  const normalized = String(message || '').toLowerCase()
  return (
    normalized.includes('no revisions found') ||
    normalized.includes('revisao') ||
    normalized.includes('revisão') ||
    normalized.includes('latest') && normalized.includes('404') ||
    normalized.includes('status: 404')
  )
}

export interface RevisionWorkspaceStateInput {
  moduleLabel: string
  projectId: string
  revisionId: string
  latestRevision: RevisionSummary | null
  loadingRevision: boolean
  errorMessage: string
  missingProjectDetail: string
  missingRevisionDetail: string
  onRefresh?: () => void
  onUseLatestRevision?: () => void
}

export function resolveRevisionWorkspaceState(
  input: RevisionWorkspaceStateInput
): WorkspaceStateDescriptor {
  const {
    moduleLabel,
    projectId,
    revisionId,
    latestRevision,
    loadingRevision,
    errorMessage,
    missingProjectDetail,
    missingRevisionDetail,
    onRefresh,
    onUseLatestRevision,
  } = input

  const refreshAction = onRefresh
    ? [{ label: 'Atualizar contexto', onClick: onRefresh, variant: 'outline' as const, testId: `${moduleLabel.toLowerCase()}-refresh-context` }]
    : []
  const latestAction =
    latestRevision && onUseLatestRevision
      ? [
          {
            label: `Usar ${latestRevision.revision_id}`,
            onClick: onUseLatestRevision,
            variant: 'default' as const,
            testId: `${moduleLabel.toLowerCase()}-use-latest-revision`,
          },
        ]
      : []

  if (loadingRevision) {
    return {
      kind: 'loading',
      title: `${moduleLabel} preparando o contexto`,
      detail: 'Validando project_id, revisao ativa e disponibilidade real antes de liberar o authoring.',
      actions: refreshAction,
    }
  }

  if (!projectId) {
    return {
      kind: 'needs_publish_revision',
      title: `${moduleLabel} precisa de um projeto ativo`,
      detail: missingProjectDetail,
      emphasis: 'Escolha um projeto para continuar com seguranca.',
      actions: refreshAction,
    }
  }

  if (!revisionId) {
    return {
      kind: 'needs_publish_revision',
      title: `${moduleLabel} aguarda uma revisao pronta`,
      detail: missingRevisionDetail,
      emphasis: latestRevision
        ? `Ultima revisao disponivel: ${latestRevision.revision_id}.`
        : 'Volte ao Vesta para publicar uma revisao e seguir sem bloqueio.',
      actions: [...latestAction, ...refreshAction],
    }
  }

  if (errorMessage) {
    if (isBackendUnavailableMessage(errorMessage)) {
      return {
        kind: 'backend_unavailable',
        title: `${moduleLabel} indisponivel no momento`,
        detail: errorMessage,
        emphasis: 'Tente novamente em instantes ou siga pelo modulo anterior.',
        actions: refreshAction,
      }
    }

    if (isMissingRevisionMessage(errorMessage)) {
      return {
        kind: 'needs_publish_revision',
        title: `${moduleLabel} ainda nao encontrou uma revisao pronta`,
        detail: missingRevisionDetail,
        emphasis: latestRevision
          ? `Ultima revisao disponivel: ${latestRevision.revision_id}.`
          : 'Volte ao Vesta para publicar e retome o fluxo em seguida.',
        actions: [...latestAction, ...refreshAction],
      }
    }

    return {
      kind: 'real_error',
      title: `${moduleLabel} precisa de atencao`,
      detail: errorMessage,
      emphasis: 'Atualize o contexto e tente novamente sem perder o fluxo.',
      actions: refreshAction,
    }
  }

  if (latestRevision && latestRevision.revision_id && latestRevision.revision_id !== revisionId) {
    return {
      kind: 'validation_warning',
      title: `${moduleLabel} abriu uma revisao diferente da ultima publicada`,
      detail: `Contexto atual: ${revisionId}. Ultima revisao conhecida: ${latestRevision.revision_id}.`,
      emphasis: 'Use a revisao mais recente se quiser seguir pelo caminho recomendado.',
      actions: [...latestAction, ...refreshAction],
    }
  }

  return {
    kind: 'ready_to_author',
    title: `${moduleLabel} pronto para authoring`,
    detail: `Projeto ${projectId} conectado a revisao ${revisionId}.`,
    emphasis: latestRevision ? `Ultima revisao publicada: ${latestRevision.revision_id}.` : undefined,
  }
}
