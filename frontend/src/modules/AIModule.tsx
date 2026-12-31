import React from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'
import { apiClient } from '@/api/client'
import { mercurioAPI } from '@/api/mercurio'
import {
  aiWorkflowAPI,
  type AIWorkflowReviewResult,
  type AIWorkflowSuggestion,
  type AthenaJobStatus,
} from '@/api/ai'
import { saturnoAPI } from '@/api/saturno'
import { BIMViewer } from '@/components/viewer'
import { Button, Card, CardContent, CardHeader, CardTitle, Input } from '@/components/ui'
import { useAppStore } from '@/state/appStore'
import type { BudgetResponse, IFCImportManifest, Project } from '@/types'
import { buildAIWorkflowViewerScene } from './shared/environmentScene'
import { AiUserAssistPanel } from './shared/AiUserAssistPanel'
import { useSyncedProjectField } from './shared/projectSync'
import { fetchVestaSceneSnapshot, type VestaSceneSnapshot } from './shared/vestaScene'
import { WorkspaceNoticeStrip } from './shared/WorkspaceNoticeStrip'

type BusyAction = '' | 'project' | 'import' | 'open' | 'athena' | 'minerva' | 'apply' | 'command'

const delay = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms))

function formatNumber(value: number | null | undefined, digits = 3): string {
  if (typeof value !== 'number' || Number.isNaN(value)) {
    return t('aurion.pipeline_na')
  }
  return value.toFixed(digits)
}

function currentMonth(): string {
  const now = new Date()
  const month = String(now.getMonth() + 1).padStart(2, '0')
  return `${now.getFullYear()}-${month}`
}

function safeRecommendations(job: AthenaJobStatus | null): string[] {
  return Array.isArray(job?.results?.design_recommendations) ? job!.results!.design_recommendations! : []
}

function toStoreProject(payload: {
  project_id: string
  name: string
  description?: string
  created_at?: string
  updated_at?: string
}): Project {
  const createdAt = payload.created_at || new Date().toISOString()
  return {
    id: payload.project_id,
    name: payload.name,
    description: payload.description,
    createdAt,
    updatedAt: payload.updated_at || createdAt,
    tenantId: 'tenant_default',
  }
}

async function pollAthenaJob(jobId: string): Promise<AthenaJobStatus> {
  let lastJob: AthenaJobStatus | null = null
  for (let attempt = 0; attempt < 30; attempt += 1) {
    await delay(350)
    const response = await aiWorkflowAPI.getAthenaJob(jobId)
    if (response.error || !response.data) {
      throw new Error(response.error || t('aurion.minerva_failed_to_query_athena_job'))
    }
    lastJob = response.data
    if (response.data.status === 'done' || response.data.status === 'failed') {
      return response.data
    }
  }
  if (lastJob) {
    return lastJob
  }
  throw new Error(t('aurion.minerva_timeout_waiting_for_athena_job_completion'))
}

function interpretAIError(message: string) {
  const normalized = message.trim().toLowerCase()
  if (!normalized) {
    return null
  }
  if (normalized.includes('project') || normalized.includes('project_id')) {
    return {
      title: t('aurion.minerva_missing_project'),
      detail: t('aurion.minerva_minerva_needs_a_valid_project_id_to'),
    }
  }
  if (normalized.includes('ifc') || normalized.includes('import')) {
    return {
      title: t('aurion.minerva_pending_import'),
      detail: t('aurion.minerva_the_ai_flow_has_not_received_a'),
    }
  }
  if (normalized.includes('vesta') || normalized.includes('modelo') || normalized.includes('scene')) {
    return {
      title: t('aurion.minerva_model_not_loaded'),
      detail: t('aurion.minerva_open_the_proxy_in_vesta_to_give'),
    }
  }
  if (normalized.includes('failed to fetch') || normalized.includes('backend') || normalized.includes('timeout')) {
    return {
      title: t('aurion.minerva_backend_unavailable'),
      detail: t('aurion.minerva_the_copilot_kept_the_error_explicit_refresh'),
    }
  }
  return {
    title: t('aurion.minerva_operational_error'),
    detail: message,
  }
}

export const AIModule: React.FC = () => {
  const i18nTick = useI18nTick() // re-render ao trocar idioma/país
  const currentProject = useAppStore((state) => state.currentProject)
  const activeModule = useAppStore((state) => state.activeModule)
  const setProject = useAppStore((state) => state.setProject)
  const [projectName, setProjectName] = React.useState(currentProject?.name || t('aurion.minerva_ai_project'))
  const [projectId, setProjectId] = React.useState(currentProject?.id || '')
  const [selectedFile, setSelectedFile] = React.useState<File | null>(null)
  const [manifest, setManifest] = React.useState<IFCImportManifest | null>(null)
  const [sceneSnapshot, setSceneSnapshot] = React.useState<VestaSceneSnapshot | null>(null)
  const [athenaJob, setAthenaJob] = React.useState<AthenaJobStatus | null>(null)
  const [reviewResult, setReviewResult] = React.useState<AIWorkflowReviewResult | null>(null)
  const [appliedSuggestionIds, setAppliedSuggestionIds] = React.useState<string[]>([])
  const [quickCommand, setQuickCommand] = React.useState('')
  const [commandHistory, setCommandHistory] = React.useState<string[]>([])
  const [costPlan, setCostPlan] = React.useState<BudgetResponse | null>(null)
  const [busyAction, setBusyAction] = React.useState<BusyAction>('')
  const [statusMessage, setStatusMessage] = React.useState(
    t('aurion.minerva_create_or_enter_a_project_load_an')
  )
  const [errorMessage, setErrorMessage] = React.useState('')
  const [, startTransition] = React.useTransition()

  useSyncedProjectField(currentProject?.id, setProjectId)
  useSyncedProjectField(currentProject?.name, setProjectName)

  const viewerScene = React.useMemo(
    () => buildAIWorkflowViewerScene(sceneSnapshot, reviewResult, appliedSuggestionIds),
    [appliedSuggestionIds, reviewResult, sceneSnapshot]
  )
  const deferredViewerScene = React.useDeferredValue(viewerScene)
  const moduleHeadline = React.useMemo(() => {
    if (activeModule === 'minerva') {
      return {
        title: 'Minerva',
        subtitle: t('aurion.minerva_operational_copilot_with_current_revision_review_actionable'),
      }
    }
    if (activeModule === 'athena') {
      return {
        title: 'Athena',
        subtitle: t('aurion.minerva_analytical_and_decision_layer_with_evaluation_jobs'),
      }
    }
    return {
      title: 'AI',
      subtitle: t('aurion.minerva_ai_as_canonical_engine_with_minerva_assisting'),
    }
  }, [activeModule, i18nTick])

  const refreshVestaScene = React.useCallback(async () => {
    const snapshot = await fetchVestaSceneSnapshot()
    startTransition(() => {
      setSceneSnapshot(snapshot)
    })
    return snapshot
  }, [])

  const handleCreateProject = async () => {
    setBusyAction('project')
    setErrorMessage('')
    const response = await aiWorkflowAPI.createProject(projectName)
    setBusyAction('')
    if (response.error || !response.data) {
      setErrorMessage(response.error || t('aurion.minerva_failed_to_create_project'))
      return
    }

    const nextProject = toStoreProject(response.data)
    setProject(nextProject)
    setProjectId(nextProject.id)
    setProjectName(nextProject.name)
    setStatusMessage(t('aurion.minerva_project_id_ready_for_the_ai_flow_template', undefined, { id: nextProject.id }))
  }

  const handleImportIFC = async () => {
    if (!selectedFile) {
      setErrorMessage(t('aurion.minerva_choose_an_ifc_file_before_importing'))
      return
    }

    setBusyAction('import')
    setErrorMessage('')
    const response = await mercurioAPI.importIFC(selectedFile)
    setBusyAction('')
    if (response.error || !response.data) {
      setErrorMessage(response.error || t('aurion.minerva_failed_to_import_ifc'))
      return
    }

    setManifest(response.data.manifest ?? null)
    setSceneSnapshot(null)
    setAthenaJob(null)
    setReviewResult(null)
    setAppliedSuggestionIds([])
    setStatusMessage(t('aurion.minerva_ifc_successfully_imported_filename_template', undefined, { filename: response.data.filename }))
  }

  const handleOpenModel = async () => {
    if (!projectId) {
      setErrorMessage(t('aurion.minerva_enter_or_create_a_project_id_before'))
      return
    }
    if (!manifest?.import_id) {
      setErrorMessage(t('aurion.minerva_import_an_ifc_before_opening_the_model'))
      return
    }

    setBusyAction('open')
    setErrorMessage('')
    const response = await mercurioAPI.openImportedModel(manifest.import_id, projectId)
    if (response.error) {
      setBusyAction('')
      setErrorMessage(response.error)
      return
    }

    try {
      await refreshVestaScene()
      setStatusMessage(t('aurion.minerva_proxy_model_loaded_in_vesta_from_the_imported_ifc'))
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : t('aurion.minerva_failed_to_load_the_vesta_scene'))
    } finally {
      setBusyAction('')
    }
  }

  const handleRunAthena = async () => {
    if (!projectId || !sceneSnapshot) {
      setErrorMessage(t('aurion.minerva_open_the_model_in_vesta_before_running'))
      return
    }

    setBusyAction('athena')
    setErrorMessage('')
    const submitResponse = await aiWorkflowAPI.submitAthenaJob({
      design_problem: `Analisar o modelo IFC importado do projeto ${projectId} e sugerir otimizacoes seguras para o authoring BIM.`,
      constraints: {
        project_id: projectId,
        import_id: manifest?.import_id || '',
        wall_count: sceneSnapshot.walls.length,
        slab_count: sceneSnapshot.slabs.length,
        door_count: sceneSnapshot.doors.length,
        window_count: sceneSnapshot.windows.length,
      },
      objectives: ['performance', 'constructability', 'sustainability'],
      model_type: 'optimization',
      iterations: 24,
      population_size: 20,
    })
    if (submitResponse.error || !submitResponse.data) {
      setBusyAction('')
      setErrorMessage(submitResponse.error || t('aurion.minerva_failed_to_submit_athena_job'))
      return
    }

    try {
      const finalJob = await pollAthenaJob(submitResponse.data.job_id)
      setAthenaJob(finalJob)
      setStatusMessage(t('aurion.minerva_athena_completed_the_ai_analysis_and_returned'))
      if (finalJob.status === 'failed') {
        setErrorMessage(finalJob.message || t('aurion.minerva_athena_returned_a_failure'))
      }
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : t('aurion.minerva_failed_to_track_the_athena_job'))
    } finally {
      setBusyAction('')
    }
  }

  const handleRunMinerva = async () => {
    if (!projectId || !manifest || !sceneSnapshot) {
      setErrorMessage(t('aurion.minerva_create_a_project_import_ifc_and_open'))
      return
    }

    setBusyAction('minerva')
    setErrorMessage('')
    const submitResponse = await aiWorkflowAPI.submitMinervaJob({
      kind: 'ai_review',
      data: {
        project_id: projectId,
        import_id: manifest.import_id,
        manifest,
        snapshot: sceneSnapshot,
        scene_summary: sceneSnapshot.summary ?? null,
        athena_results: athenaJob?.results ?? null,
      },
    })
    if (submitResponse.error || !submitResponse.data) {
      setBusyAction('')
      setErrorMessage(submitResponse.error || t('aurion.minerva_failed_to_submit_minerva_job'))
      return
    }

    const jobResponse = await aiWorkflowAPI.getMinervaJob(submitResponse.data.job_id)
    setBusyAction('')
    if (jobResponse.error || !jobResponse.data?.results) {
      setErrorMessage(jobResponse.error || t('aurion.minerva_minerva_returned_no_valid_results'))
      return
    }

    setReviewResult(jobResponse.data.results)
    setAppliedSuggestionIds([])
    setStatusMessage(t('aurion.minerva_minerva_generated_issues_and_automatic_suggestions_traceable'))
  }

  const handleAddGuideWall = async () => {
    setBusyAction('command')
    setErrorMessage('')
    const wallCount = sceneSnapshot?.walls.length ?? 0
    const baseX = Number((wallCount * 0.85).toFixed(2))
    const response = await apiClient.post('/vesta/walls', {
      id: `W_AI_${Date.now().toString(36).toUpperCase()}`,
      level_id: 'L1',
      x1: baseX,
      y1: 0,
      x2: baseX + 3.6,
      y2: 0,
      height_m: 2.8,
      thickness_m: 0.15,
      material: 'Concrete Block',
      sinapi_code: '',
    })

    if (response.error) {
      setBusyAction('')
      setErrorMessage(response.error)
      return
    }

    await refreshVestaScene()
    setBusyAction('')
    setStatusMessage(t('aurion.minerva_the_add_walls_command_created_a_safe'))
  }

  const handleGenerateCostSuggestions = async () => {
    if (!sceneSnapshot) {
      setErrorMessage(t('aurion.minerva_open_the_model_in_vesta_before_generating'))
      return
    }

    setBusyAction('command')
    setErrorMessage('')
    const response = await saturnoAPI.budgetFromVesta({
      month: currentMonth(),
      uf: 'SP',
      project_id: projectId || undefined,
      scene: {
        walls: sceneSnapshot.walls,
        slabs: sceneSnapshot.slabs,
        doors: sceneSnapshot.doors,
        windows: sceneSnapshot.windows,
      },
    })
    setBusyAction('')

    if (response.error || !response.data) {
      setErrorMessage(response.error || t('aurion.minerva_failed_to_generate_cost_suggestions'))
      return
    }

    setCostPlan(response.data)
    setStatusMessage(t('aurion.minerva_saturno_returned_cost_and_commercial_consistency_reading'))
  }

  const handleQuickCommand = async (commandText: string) => {
    const normalized = commandText.trim().toLowerCase()
    if (!normalized) {
      setErrorMessage(t('aurion.minerva_type_a_quick_command_before_running_it'))
      return
    }

    setQuickCommand(commandText)
    setCommandHistory((current) => [commandText, ...current.filter((item) => item !== commandText)].slice(0, 6))

    if (
      normalized.includes('issue') ||
      normalized.includes('detect') ||
      normalized.includes('inconsist') ||
      normalized.includes('problema')
    ) {
      await handleRunMinerva()
      return
    }

    if (normalized.includes('layout') || normalized.includes('optimiz') || normalized.includes('athena')) {
      await handleRunAthena()
      return
    }

    if ((normalized.includes('wall') || normalized.includes('parede')) && (normalized.includes('add') || normalized.includes('adicion'))) {
      await handleAddGuideWall()
      return
    }

    if (normalized.includes('cost') || normalized.includes('orc') || normalized.includes('sinapi')) {
      await handleGenerateCostSuggestions()
      return
    }

    setErrorMessage(t('aurion.minerva_quick_command_not_recognized_use_add_walls'))
  }

  const applySuggestion = async (suggestion: AIWorkflowSuggestion) => {
    if (suggestion.kind !== 'update_wall' || !suggestion.apply_payload) {
      setErrorMessage(t('aurion.minerva_the_selected_suggestion_has_no_safe_application'))
      return
    }

    setBusyAction('apply')
    setErrorMessage('')
    const response = await aiWorkflowAPI.applyWallSuggestion(suggestion.apply_payload as any)
    if (response.error) {
      setBusyAction('')
      setErrorMessage(response.error)
      return
    }

    await refreshVestaScene()
    setAppliedSuggestionIds((current) => (current.includes(suggestion.id) ? current : [...current, suggestion.id]))
    setBusyAction('')
    setStatusMessage(t('aurion.minerva_suggestion_id_applied_to_the_model_via_template', undefined, { id: suggestion.id }))
  }

  const handleApplyAll = async () => {
    const actionable = (reviewResult?.suggestions ?? []).filter(
      (suggestion) => suggestion.kind === 'update_wall' && suggestion.apply_payload && !appliedSuggestionIds.includes(suggestion.id)
    )
    if (actionable.length === 0) {
      setErrorMessage(t('aurion.minerva_there_are_no_pending_actionable_suggestions_to_apply'))
      return
    }

    for (const suggestion of actionable) {
      // apply one by one to preserve model traceability
      // eslint-disable-next-line no-await-in-loop
      await applySuggestion(suggestion)
    }
  }

  const counts = reviewResult?.scene_overview ?? {}
  const summary = reviewResult?.summary
  const athenaRecommendations = safeRecommendations(athenaJob)
  const costBreakdown = Object.entries(costPlan?.breakdown?.by_category ?? {}).slice(0, 3)
  const errorInterpretation = errorMessage ? interpretAIError(errorMessage) : null
  const minervaContextItems = [
    { label: t('aurion.lares_module'), value: moduleHeadline.title, tone: 'info' as const },
    { label: t('app.project'), value: projectId || t('aurion.plat_pending'), tone: projectId ? ('ready' as const) : ('attention' as const) },
    {
      label: t('aurion.ifc'),
      value: manifest?.filename || t('aurion.minerva_not_imported'),
      tone: manifest ? ('ready' as const) : ('attention' as const),
    },
    {
      label: t('aurion.model'),
      value: sceneSnapshot ? t('aurion.minerva_count_walls_template', undefined, { count: sceneSnapshot.walls.length }) : t('aurion.minerva_not_open'),
      tone: sceneSnapshot ? ('ready' as const) : ('attention' as const),
    },
    {
      label: t('aurion.cost'),
      value: costPlan ? 'calculado' : t('aurion.plat_pending'),
      tone: costPlan ? ('ready' as const) : ('neutral' as const),
    },
    {
      label: t('aurion.tree_review'),
      value: reviewResult ? `${summary?.issue_count ?? 0} issues` : t('aurion.plat_pending'),
      tone: reviewResult ? ('info' as const) : ('neutral' as const),
    },
  ]
  const minervaFindings = [
    ...(errorInterpretation ? [{ title: errorInterpretation.title, detail: errorInterpretation.detail, severity: 'high' as const }] : []),
    ...((reviewResult?.issues ?? []).slice(0, 3).map((issue) => ({
      title: issue.title,
      detail: issue.description,
      severity:
        issue.severity === 'high'
          ? ('high' as const)
          : issue.severity === 'medium'
            ? ('medium' as const)
            : ('low' as const),
    })) || []),
    ...(!reviewResult && sceneSnapshot
      ? [
          {
            title: t('aurion.minerva_review_not_run_yet'),
            detail: t('aurion.minerva_run_minerva_to_turn_the_current_snapshot'),
            severity: 'low' as const,
          },
        ]
      : []),
  ].slice(0, 3)
  const minervaSuggestions = [
    !projectId ? t('aurion.minerva_create_or_enter_a_project_id_before') : '',
    projectId && !manifest ? t('aurion.minerva_import_an_ifc_to_give_the_copilot') : '',
    manifest && !sceneSnapshot ? t('aurion.minerva_open_the_model_in_vesta_to_connect') : '',
    sceneSnapshot && !costPlan ? t('aurion.minerva_calculate_cost_to_attach_commercial_impact_to') : '',
    sceneSnapshot && !reviewResult ? t('aurion.minerva_detect_issues_to_turn_the_model_state') : '',
    reviewResult && (reviewResult.suggestions ?? []).length
      ? `${reviewResult.suggestions.length} sugestao(oes) aguardam decisao ou aplicacao no modelo.`
      : '',
  ].filter(Boolean)
  const aiNoticeItems = [
    statusMessage ? { tone: 'success' as const, message: statusMessage } : null,
    errorMessage ? { tone: 'error' as const, message: errorMessage } : null,
  ].filter((item): item is { tone: 'success' | 'error'; message: string } => Boolean(item))

  return (
    <div className="h-full bg-slate-50">
      <div className="border-b border-slate-200 bg-white px-5 py-4">
        <div className="flex flex-col gap-2 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <h2 className="text-xl font-semibold text-slate-900">{moduleHeadline.title}</h2>
            <p className="text-sm text-slate-600">
              {moduleHeadline.subtitle}
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">project_id</div>
              <div className="font-mono text-sm text-slate-900">{projectId || t('aurion.pipeline_na')}</div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">Athena</div>
              <div className="text-sm font-semibold text-slate-900">{athenaJob?.status || 'aguardando'}</div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">Minerva</div>
              <div className="text-sm font-semibold text-slate-900">
                {reviewResult ? `${reviewResult.summary.issue_count} issues` : 'aguardando'}
              </div>
            </div>
          </div>
        </div>
      </div>

      <div className="grid h-[calc(100%-81px)] gap-0 lg:grid-cols-[minmax(0,1.55fr)_460px]">
        <div className="min-h-[420px] border-r border-slate-200 bg-white">
          <BIMViewer sceneData={deferredViewerScene} className="h-full w-full" />
        </div>

        <div className="overflow-auto bg-white p-4">
          <div className="space-y-4">
            <AiUserAssistPanel
              eyebrow={moduleHeadline.title === 'Minerva' ? 'Minerva' : t('aurion.minerva_ai_copilot')}
              title={`${moduleHeadline.title} orientado por contexto real`}
              message={t('aurion.minerva_the_copilot_uses_project_import_vesta_snapshot')}
              contextItems={minervaContextItems}
              findings={minervaFindings}
              suggestions={minervaSuggestions}
              actions={[
                ...(!projectId
                  ? [
                      {
                        label: busyAction === 'project' ? t('aurion.ob_creating') : t('aurion.ob_create_project'),
                        onClick: () => void handleCreateProject(),
                        disabled: busyAction !== '',
                        variant: 'default' as const,
                      },
                    ]
                  : []),
                ...(manifest && !sceneSnapshot
                  ? [
                      {
                        label: busyAction === 'open' ? t('aurion.minerva_opening_model') : t('aurion.minerva_open_model'),
                        onClick: () => void handleOpenModel(),
                        disabled: busyAction !== '',
                        variant: 'default' as const,
                      },
                    ]
                  : []),
                ...(sceneSnapshot && !reviewResult
                  ? [
                      {
                        label: busyAction === 'minerva' ? t('aurion.minerva_running_minerva') : t('aurion.minerva_run_minerva'),
                        onClick: () => void handleRunMinerva(),
                        disabled: busyAction !== '',
                        variant: 'default' as const,
                      },
                    ]
                  : []),
                ...(sceneSnapshot && !costPlan
                  ? [
                      {
                        label: busyAction === 'command' ? t('aurion.minerva_calculating_cost') : t('aurion.minerva_calculate_cost'),
                        onClick: () => void handleGenerateCostSuggestions(),
                        disabled: busyAction !== '',
                        variant: 'outline' as const,
                      },
                    ]
                  : []),
                ...(reviewResult && (reviewResult.suggestions ?? []).some((item) => item.apply_payload)
                  ? [
                      {
                        label: busyAction === 'apply' ? t('aurion.minerva_applying_fixes') : t('aurion.minerva_apply_fixes'),
                        onClick: () => void handleApplyAll(),
                        disabled: busyAction !== '',
                        variant: 'outline' as const,
                      },
                    ]
                  : []),
              ].slice(0, 4)}
              statusLabel={reviewResult ? t('aurion.minerva_active_review') : sceneSnapshot ? t('aurion.minerva_snapshot_ready') : t('aurion.minerva_waiting_for_context')}
            />

            <Card>
              <CardHeader>
                <CardTitle>{t('aurion.minerva_project_and_ifc')}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <label className="block space-y-1">
                  <span className="text-xs font-medium uppercase tracking-wide text-slate-500">{t('aurion.ob_project_name')}</span>
                  <Input value={projectName} onChange={(event) => setProjectName(event.target.value)} />
                </label>
                <label className="block space-y-1">
                  <span className="text-xs font-medium uppercase tracking-wide text-slate-500">project_id</span>
                  <Input value={projectId} placeholder="prj_..." onChange={(event) => setProjectId(event.target.value)} />
                </label>
                <label className="block space-y-1">
                  <span className="text-xs font-medium uppercase tracking-wide text-slate-500">{t('aurion.minerva_ifc_file')}</span>
                  <Input type="file" accept=".ifc" onChange={(event) => setSelectedFile(event.target.files?.[0] ?? null)} />
                </label>
                <div className="flex flex-wrap gap-2">
                  <Button type="button" onClick={() => void handleCreateProject()} disabled={busyAction === 'project'}>
                    {busyAction === 'project' ? t('aurion.minerva_creating') : t('aurion.ob_create_project')}
                  </Button>
                  <Button type="button" variant="outline" onClick={() => void handleImportIFC()} disabled={busyAction === 'import'}>
                    {busyAction === 'import' ? t('aurion.minerva_importing') : t('aurion.minerva_upload_ifc')}
                  </Button>
                  <Button type="button" variant="outline" onClick={() => void handleOpenModel()} disabled={!manifest || busyAction === 'open'}>
                    {busyAction === 'open' ? t('aurion.minerva_opening') : t('aurion.minerva_open_in_model')}
                  </Button>
                </div>
                <WorkspaceNoticeStrip items={aiNoticeItems} />
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
                  <div>{t('aurion.minerva_current_ifc')} {manifest?.filename || t('aurion.pipeline_na')}</div>
                  <div>{t('aurion.minerva_import_id')} {manifest?.import_id || t('aurion.pipeline_na')}</div>
                  <div>{t('aurion.minerva_supported_entities')} {Number((manifest?.entities_count?.IfcWall || 0) + (manifest?.entities_count?.IfcSlab || 0) + (manifest?.entities_count?.IfcDoor || 0) + (manifest?.entities_count?.IfcWindow || 0)) || 0}</div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>{t('aurion.minerva_quick_commands')}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <label className="block space-y-1">
                  <span className="text-xs font-medium uppercase tracking-wide text-slate-500">{t('aurion.command')}</span>
                  <Input
                    value={quickCommand}
                    placeholder={t('aurion.minerva_e_g_add_walls_optimize_layout_detect')}
                    onChange={(event) => setQuickCommand(event.target.value)}
                    onKeyDown={(event) => {
                      if (event.key === 'Enter') {
                        event.preventDefault()
                        void handleQuickCommand(quickCommand)
                      }
                    }}
                  />
                </label>
                <div className="flex flex-wrap gap-2">
                  {['add walls', 'optimize layout', 'detect issues', 'cost suggestions'].map((command) => (
                    <Button
                      key={command}
                      type="button"
                      variant="outline"
                      onClick={() => void handleQuickCommand(command)}
                      disabled={busyAction === 'command' || busyAction === 'athena' || busyAction === 'minerva'}
                    >
                      {command}
                    </Button>
                  ))}
                </div>
                <Button
                  type="button"
                  onClick={() => void handleQuickCommand(quickCommand)}
                  disabled={!quickCommand.trim() || busyAction === 'command' || busyAction === 'athena' || busyAction === 'minerva'}
                >
                  {busyAction === 'command' ? t('aurion.mp_executing') : t('aurion.run_command')}
                </Button>
                {commandHistory.length ? (
                  <div className="flex flex-wrap gap-2">
                    {commandHistory.map((item) => (
                      <button
                        key={item}
                        type="button"
                        className="rounded-full border border-slate-200 bg-slate-50 px-2 py-1 text-xs font-medium text-slate-600"
                        onClick={() => void handleQuickCommand(item)}
                      >
                        {item}
                      </button>
                    ))}
                  </div>
                ) : null}
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">{t('aurion.minerva_minerva_now_works_as_a_real_copilot')}</div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Athena</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex flex-wrap gap-2">
                  <Button type="button" variant="outline" onClick={() => void handleRunAthena()} disabled={!sceneSnapshot || busyAction === 'athena'}>
                    {busyAction === 'athena' ? t('aurion.minerva_analyzing') : t('aurion.minerva_run_analysis')}
                  </Button>
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">{t('aurion.minerva_algorithm')}</div>
                    <div className="mt-1 text-lg font-semibold text-slate-900">
                      {String(athenaJob?.results?.algorithm_used || t('aurion.pipeline_na'))}
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">{t('aurion.minerva_final_fitness')}</div>
                    <div className="mt-1 text-lg font-semibold text-slate-900">
                      {formatNumber(Number(athenaJob?.results?.convergence_metrics?.final_fitness ?? NaN))}
                    </div>
                  </div>
                </div>
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
                  <div>{t('aurion.minerva_job_id')} {athenaJob?.job_id || t('aurion.pipeline_na')}</div>
                  <div>{t('aurion.minerva_status')} {athenaJob?.status || t('aurion.pipeline_na')}</div>
                  <div>{t('aurion.minerva_iterations')} {String(athenaJob?.results?.iterations_completed || t('aurion.pipeline_na'))}</div>
                </div>
                <div className="space-y-2">
                  {athenaRecommendations.length > 0 ? athenaRecommendations.map((item) => (
                    <div key={item} className="rounded-lg border border-slate-200 p-3 text-sm text-slate-700">
                      {item}
                    </div>
                  )) : <p className="text-sm text-slate-500">{t('aurion.minerva_no_athena_recommendation_loaded')}</p>}
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Minerva</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex flex-wrap gap-2">
                  <Button type="button" variant="outline" onClick={() => void handleRunMinerva()} disabled={!sceneSnapshot || busyAction === 'minerva'}>
                    {busyAction === 'minerva' ? t('aurion.minerva_processing') : t('aurion.minerva_detect_issues_and_suggestions')}
                  </Button>
                  <Button type="button" variant="outline" onClick={() => void handleApplyAll()} disabled={!reviewResult || busyAction === 'apply'}>
                    {busyAction === 'apply' ? t('aurion.minerva_applying') : t('aurion.minerva_apply_fixes')}
                  </Button>
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">{t('aurion.tree_issues')}</div>
                    <div className="mt-1 text-lg font-semibold text-slate-900">{summary?.issue_count ?? 0}</div>
                  </div>
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">{t('aurion.minerva_layout_score')}</div>
                    <div className="mt-1 text-lg font-semibold text-slate-900">
                      {formatNumber(summary?.layout_score)}
                    </div>
                  </div>
                </div>
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
                  <div>{t('aurion.minerva_walls')} {counts.walls ?? 0}</div>
                  <div>{t('aurion.minerva_doors')} {counts.doors ?? 0}</div>
                  <div>{t('aurion.minerva_windows')} {counts.windows ?? 0}</div>
                  <div>{t('aurion.minerva_slabs')} {counts.slabs ?? 0}</div>
                  <div>{t('aurion.minerva_suggested_action_manual_publish_when_the_revision')}</div>
                </div>
                {costPlan ? (
                  <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-950">
                    <div className="font-semibold">{t('aurion.minerva_cost_suggestions')}</div>
                    <div className="mt-2">{t('aurion.minerva_estimated_total')} {String(costPlan.currency || 'BRL')} {formatNumber(Number(costPlan.totalCost ?? costPlan.totals?.cost_subtotal ?? NaN), 2)}
                    </div>
                    <div className="mt-1">{t('aurion.minerva_items_without_price')} {Number(costPlan.totals?.missing_prices_count ?? 0)} | {t('aurion.minerva_visual_status')} {costPlan.cost_visual_status || t('aurion.pipeline_na')}
                    </div>
                    {costBreakdown.length ? (
                      <div className="mt-2 space-y-1 text-xs text-emerald-900">
                        {costBreakdown.map(([category, payload]) => (
                          <div key={category}>
                            {category}: {Number((payload as any)?.items ?? 0)} itens | R$ {formatNumber(Number((payload as any)?.total_cost ?? NaN), 2)}
                          </div>
                        ))}
                      </div>
                    ) : null}
                  </div>
                ) : null}
                <div className="space-y-2">
                  {(reviewResult?.issues ?? []).map((issue) => (
                    <div key={issue.id} className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-900">
                      <div className="font-semibold">{issue.title}</div>
                      <div>{issue.description}</div>
                      <div className="mt-1 text-xs uppercase tracking-wide">{t('aurion.minerva_severity')} {issue.severity}</div>
                    </div>
                  ))}
                  {!reviewResult?.issues?.length ? <p className="text-sm text-slate-500">{t('aurion.minerva_no_issue_loaded')}</p> : null}
                </div>
                <div className="space-y-2">
                  {(reviewResult?.suggestions ?? []).map((suggestion) => {
                    const applied = appliedSuggestionIds.includes(suggestion.id)
                    return (
                      <div key={suggestion.id} className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-slate-800">
                        <div className="font-semibold">{suggestion.title}</div>
                        <div>{String(suggestion.reason || t('aurion.minerva_automatic_suggestion_based_on_the_current_snapshot'))}</div>
                        <div className="mt-2 flex flex-wrap gap-2">
                          <Button
                            type="button"
                            variant="outline"
                            onClick={() => void applySuggestion(suggestion)}
                            disabled={applied || busyAction === 'apply' || !suggestion.apply_payload}
                          >
                            {applied ? t('aurion.minerva_applied') : t('aurion.minerva_apply_to_model')}
                          </Button>
                          <span className="rounded-full bg-white px-2 py-1 text-xs font-medium uppercase tracking-wide text-slate-500">
                            {suggestion.kind}
                          </span>
                        </div>
                      </div>
                    )
                  })}
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </div>
  )
}
