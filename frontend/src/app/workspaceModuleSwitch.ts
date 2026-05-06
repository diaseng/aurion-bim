import { getModulePresentation } from '@/app/modulePresentation'
import { resolveWorkflowMode } from '@/app/workspaceExperience'
import { useAppStore } from '@/state/appStore'
import { useWorkspaceShellStore } from '@/state/workspaceShellStore'
import type { ModuleType } from '@/types'

function updateModuleQueryParam(moduleId: ModuleType): void {
  if (typeof window === 'undefined') {
    return
  }

  const url = new URL(window.location.href)
  url.searchParams.set('module', moduleId)
  url.searchParams.delete('panel')
  window.history.replaceState(window.history.state, '', `${url.pathname}${url.search}${url.hash}`)
}

export function switchWorkspaceModule(moduleId: ModuleType): void {
  const targetPresentation = getModulePresentation(moduleId)
  useAppStore.getState().setActiveModule(moduleId)
  updateModuleQueryParam(moduleId)

  const shell = useWorkspaceShellStore.getState()
  shell.startEntryTransition({
    label: `Abrindo ${targetPresentation.publicName}`,
    detail: `${targetPresentation.publicSubtitle} | ${targetPresentation.description}`,
    targetModule: targetPresentation.publicName,
  })
  shell.setFocusMode(false)
  shell.setInteractionState('idle')
  shell.setWorkflowMode(resolveWorkflowMode(moduleId))

  window.setTimeout(() => {
    const nextShell = useWorkspaceShellStore.getState()
    nextShell.completeEntryTransition()
    nextShell.setInteractionState('idle')
  }, 260)
}
