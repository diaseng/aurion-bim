import React from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'
import { onboardingAPI } from '../api/onboarding'
import {
  loadOnboardingState,
  saveOnboardingState,
  type OnboardingState,
} from '../state/onboardingState'
import { useAppStore } from '../state/appStore'
import {
  OnboardingWelcome,
  OnboardingCreateProject,
  OnboardingImportSample,
  OnboardingOpenEditor,
} from '../components/onboarding'
import { clearForcedPanelParam } from '@/app/shellNavigation'
import { useWorkspaceShellStore } from '@/state/workspaceShellStore'

export const OnboardingModule: React.FC = () => {
  useI18nTick() // re-render ao trocar idioma/país
  const setActiveModule = useAppStore((state) => state.setActiveModule)
  const setProject = useAppStore((state) => state.setProject)
  const setViewMode = useAppStore((state) => state.setViewMode)
  const setEditMode = useAppStore((state) => state.setEditMode)

  const [onboardingState, setOnboardingState] = React.useState<OnboardingState>(() =>
    loadOnboardingState()
  )

  const [projectId, setProjectId] = React.useState<string>('')
  const [importId, setImportId] = React.useState<string>('')

  const [createLoading, setCreateLoading] = React.useState(false)
  const [createError, setCreateError] = React.useState('')
  const [importLoading, setImportLoading] = React.useState(false)
  const [importError, setImportError] = React.useState('')
  const [openLoading, setOpenLoading] = React.useState(false)
  const [openError, setOpenError] = React.useState('')

  const updateOnboardingState = React.useCallback((next: OnboardingState) => {
    setOnboardingState(next)
    saveOnboardingState(next)
  }, [])

  const moveToStep = React.useCallback(
    (step: OnboardingState['currentStep']) => {
      updateOnboardingState({
        ...onboardingState,
        currentStep: step,
      })
    },
    [onboardingState, updateOnboardingState]
  )

  const handleCreateProject = React.useCallback(async (name: string) => {
    setCreateLoading(true)
    setCreateError('')
    try {
      const project = await onboardingAPI.createProject(name)
      setProjectId(project.project_id)
      setProject({
        id: project.project_id,
        name: project.name || name || t('aurion.ob_my_first_project'),
        description: t('aurion.ob_initial_description'),
        createdAt: project.created_at || new Date().toISOString(),
        updatedAt: project.created_at || new Date().toISOString(),
        tenantId: 'local',
        metadata: {
          source_type: 'onboarding',
        },
      })
      updateOnboardingState({
        ...onboardingState,
        currentStep: 'import_sample',
      })
    } catch {
      setCreateError(t('aurion.ob_err_create'))
    } finally {
      setCreateLoading(false)
    }
  }, [onboardingState, setProject, updateOnboardingState])

  const handleImportSample = React.useCallback(async () => {
    setImportLoading(true)
    setImportError('')
    try {
      const imported = await onboardingAPI.importSampleIfc()
      setImportId(imported.import_id)
      updateOnboardingState({
        ...onboardingState,
        currentStep: 'open_editor',
      })
    } catch {
      setImportError(t('aurion.ob_err_import'))
    } finally {
      setImportLoading(false)
    }
  }, [onboardingState, updateOnboardingState])

  const handleOpenEditor = React.useCallback(async () => {
    setOpenLoading(true)
    setOpenError('')
    try {
      const result = await onboardingAPI.openImportedModel(importId, projectId)
      if (!result.ok) {
        throw new Error('open editor failed')
      }

      updateOnboardingState({
        firstRun: false,
        currentStep: 'open_editor',
        completed: true,
      })

      clearForcedPanelParam()
      setViewMode('2d')
      setEditMode('select')
      setActiveModule('vesta')
      const shell = useWorkspaceShellStore.getState()
      shell.setWorkflowMode('modeling')
      shell.setInteractionState('idle')
      shell.setFocusMode(true)
    } catch {
      setOpenError(t('aurion.ob_err_open'))
    } finally {
      setOpenLoading(false)
    }
  }, [importId, projectId, setActiveModule, setEditMode, setViewMode, updateOnboardingState])

  if (onboardingState.completed) {
    return (
      <div className="h-full w-full flex items-center justify-center p-8 bg-gray-50">
        <div className="bg-white border border-gray-200 rounded-lg p-6 text-center max-w-md">
          <h2 className="text-xl font-semibold text-gray-900">{t('aurion.ob_done_title')}</h2>
          <p className="text-sm text-gray-600 mt-2">
            {t('aurion.ob_done_desc')}
          </p>
          <button
            type="button"
            className="mt-4 h-10 px-4 rounded-md bg-emerald-600 text-white font-medium hover:bg-emerald-700"
            onClick={() => {
              clearForcedPanelParam()
              setViewMode('2d')
              setEditMode('select')
              setActiveModule('vesta')
              const shell = useWorkspaceShellStore.getState()
              shell.setWorkflowMode('modeling')
              shell.setInteractionState('idle')
              shell.setFocusMode(true)
            }}
          >
            {t('aurion.ob_go_editor')}
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="h-full w-full p-6 bg-gray-100 overflow-auto">
      <div className="max-w-4xl mx-auto space-y-4">
        <div className="bg-white border border-gray-200 rounded-lg p-4">
          <h1 className="text-2xl font-semibold text-gray-900">{t('aurion.ob_title')}</h1>
          <p className="text-sm text-gray-600 mt-1">
            {t('aurion.ob_subtitle')}
          </p>
        </div>

        {onboardingState.currentStep === 'welcome' ? (
          <OnboardingWelcome onContinue={() => moveToStep('create_project')} />
        ) : null}

        {onboardingState.currentStep === 'create_project' ? (
          <OnboardingCreateProject
            loading={createLoading}
            errorMessage={createError}
            projectId={projectId}
            onCreateProject={handleCreateProject}
          />
        ) : null}

        {onboardingState.currentStep === 'import_sample' ? (
          <OnboardingImportSample
            projectId={projectId}
            importId={importId}
            loading={importLoading}
            errorMessage={importError}
            onImportSample={handleImportSample}
          />
        ) : null}

        {onboardingState.currentStep === 'open_editor' ? (
          <OnboardingOpenEditor
            projectId={projectId}
            importId={importId}
            loading={openLoading}
            errorMessage={openError}
            onOpenEditor={handleOpenEditor}
          />
        ) : null}
      </div>
    </div>
  )
}
