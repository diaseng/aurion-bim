import React from 'react'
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
    return 'n/a'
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
      throw new Error(response.error || 'Falha ao consultar job Athena.')
    }
    lastJob = response.data
    if (response.data.status === 'done' || response.data.status === 'failed') {
      return response.data
    }
  }
  if (lastJob) {
    return lastJob
  }
  throw new Error('Timeout ao aguardar conclusao do job Athena.')
}

function interpretAIError(message: string) {
  const normalized = message.trim().toLowerCase()
  if (!normalized) {
    return null
  }
  if (normalized.includes('project') || normalized.includes('project_id')) {
    return {
      title: 'Projeto ausente',
      detail: 'Minerva precisa de um project_id valido para manter review, custo e handoff ligados ao mesmo contexto.',
    }
  }
  if (normalized.includes('ifc') || normalized.includes('import')) {
    return {
      title: 'Importacao pendente',
      detail: 'O fluxo AI ainda nao recebeu um IFC utilizavel. Importe o arquivo e abra o modelo antes de revisar.',
    }
  }
  if (normalized.includes('vesta') || normalized.includes('modelo') || normalized.includes('scene')) {
    return {
      title: 'Modelo nao carregado',
      detail: 'Abra o proxy no Vesta para dar a Minerva geometria, elementos e estado real de revisao.',
    }
  }
  if (normalized.includes('failed to fetch') || normalized.includes('backend') || normalized.includes('timeout')) {
    return {
      title: 'Backend indisponivel',
      detail: 'O copiloto manteve o erro explicito. Atualize o contexto quando os servicos responderem novamente.',
    }
  }
  return {
    title: 'Erro operacional',
    detail: message,
  }
}

export const AIModule: React.FC = () => {
  const currentProject = useAppStore((state) => state.currentProject)
  const activeModule = useAppStore((state) => state.activeModule)
  const setProject = useAppStore((state) => state.setProject)
  const [projectName, setProjectName] = React.useState(currentProject?.name || 'Projeto AI')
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
    'Crie ou informe um projeto, carregue um IFC e rode Athena + Minerva para abrir a camada AI contextual.'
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
        subtitle: 'Copiloto operacional com review da revisao atual, sugestoes acionaveis e guidance de import/publish/federation.',
      }
    }
    if (activeModule === 'athena') {
      return {
        title: 'Athena',
        subtitle: 'Camada analitica e decisional com jobs de avaliacao e recomendacoes otimizadas.',
      }
    }
    return {
      title: 'AI',
      subtitle: 'AI como engine canonica, com Minerva na assistencia e Athena na analise/decisao.',
    }
  }, [activeModule])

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
      setErrorMessage(response.error || 'Falha ao criar projeto.')
      return
    }

    const nextProject = toStoreProject(response.data)
    setProject(nextProject)
    setProjectId(nextProject.id)
    setProjectName(nextProject.name)
    setStatusMessage(`Projeto ${nextProject.id} pronto para o fluxo AI.`)
  }

  const handleImportIFC = async () => {
    if (!selectedFile) {
      setErrorMessage('Escolha um arquivo IFC antes de importar.')
      return
    }

    setBusyAction('import')
    setErrorMessage('')
    const response = await mercurioAPI.importIFC(selectedFile)
    setBusyAction('')
    if (response.error || !response.data) {
      setErrorMessage(response.error || 'Falha ao importar IFC.')
      return
    }

    setManifest(response.data.manifest ?? null)
    setSceneSnapshot(null)
    setAthenaJob(null)
    setReviewResult(null)
    setAppliedSuggestionIds([])
    setStatusMessage(`IFC importado com sucesso: ${response.data.filename}.`)
  }

  const handleOpenModel = async () => {
    if (!projectId) {
      setErrorMessage('Informe ou crie um project_id antes de abrir o modelo.')
      return
    }
    if (!manifest?.import_id) {
      setErrorMessage('Importe um IFC antes de abrir o modelo no workflow AI.')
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
      setStatusMessage('Modelo proxy carregado no Vesta a partir do IFC importado.')
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : 'Falha ao carregar a cena Vesta.')
    } finally {
      setBusyAction('')
    }
  }

  const handleRunAthena = async () => {
    if (!projectId || !sceneSnapshot) {
      setErrorMessage('Abra o modelo no Vesta antes de executar a analise Athena.')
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
      setErrorMessage(submitResponse.error || 'Falha ao submeter job Athena.')
      return
    }

    try {
      const finalJob = await pollAthenaJob(submitResponse.data.job_id)
      setAthenaJob(finalJob)
      setStatusMessage('Athena concluiu a analise AI e retornou recomendacoes utilizaveis.')
      if (finalJob.status === 'failed') {
        setErrorMessage(finalJob.message || 'Athena retornou falha.')
      }
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : 'Falha ao acompanhar o job Athena.')
    } finally {
      setBusyAction('')
    }
  }

  const handleRunMinerva = async () => {
    if (!projectId || !manifest || !sceneSnapshot) {
      setErrorMessage('Crie projeto, importe IFC e abra o modelo antes de rodar a revisao Minerva.')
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
      setErrorMessage(submitResponse.error || 'Falha ao submeter job Minerva.')
      return
    }

    const jobResponse = await aiWorkflowAPI.getMinervaJob(submitResponse.data.job_id)
    setBusyAction('')
    if (jobResponse.error || !jobResponse.data?.results) {
      setErrorMessage(jobResponse.error || 'Minerva nao retornou resultados validos.')
      return
    }

    setReviewResult(jobResponse.data.results)
    setAppliedSuggestionIds([])
    setStatusMessage('Minerva gerou issues e sugestoes automaticas rastreaveis ao modelo atual.')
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
    setStatusMessage('Comando add walls criou uma parede guia segura no Vesta para continuar o layout.')
  }

  const handleGenerateCostSuggestions = async () => {
    if (!sceneSnapshot) {
      setErrorMessage('Abra o modelo no Vesta antes de gerar sugestoes de custo.')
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
      setErrorMessage(response.error || 'Falha ao gerar sugestoes de custo.')
      return
    }

    setCostPlan(response.data)
    setStatusMessage('Saturno retornou leitura de custo e consistencia comercial para o snapshot atual.')
  }

  const handleQuickCommand = async (commandText: string) => {
    const normalized = commandText.trim().toLowerCase()
    if (!normalized) {
      setErrorMessage('Digite um comando rapido antes de executar.')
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

    setErrorMessage('Comando rapido nao reconhecido. Use add walls, optimize layout, detect issues ou cost suggestions.')
  }

  const applySuggestion = async (suggestion: AIWorkflowSuggestion) => {
    if (suggestion.kind !== 'update_wall' || !suggestion.apply_payload) {
      setErrorMessage('A sugestao selecionada nao possui payload seguro de aplicacao.')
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
    setStatusMessage(`Sugestao ${suggestion.id} aplicada ao modelo via /vesta/walls/update.`)
  }

  const handleApplyAll = async () => {
    const actionable = (reviewResult?.suggestions ?? []).filter(
      (suggestion) => suggestion.kind === 'update_wall' && suggestion.apply_payload && !appliedSuggestionIds.includes(suggestion.id)
    )
    if (actionable.length === 0) {
      setErrorMessage('Nao ha sugestoes acionaveis pendentes para aplicar.')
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
    { label: 'Modulo', value: moduleHeadline.title, tone: 'info' as const },
    { label: 'Projeto', value: projectId || 'pendente', tone: projectId ? ('ready' as const) : ('attention' as const) },
    {
      label: 'IFC',
      value: manifest?.filename || 'nao importado',
      tone: manifest ? ('ready' as const) : ('attention' as const),
    },
    {
      label: 'Modelo',
      value: sceneSnapshot ? `${sceneSnapshot.walls.length} paredes` : 'nao aberto',
      tone: sceneSnapshot ? ('ready' as const) : ('attention' as const),
    },
    {
      label: 'Custo',
      value: costPlan ? 'calculado' : 'pendente',
      tone: costPlan ? ('ready' as const) : ('neutral' as const),
    },
    {
      label: 'Review',
      value: reviewResult ? `${summary?.issue_count ?? 0} issues` : 'pendente',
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
            title: 'Review ainda nao executada',
            detail: 'Rode Minerva para transformar o snapshot atual em issues, sugestoes e proximos passos rastreaveis.',
            severity: 'low' as const,
          },
        ]
      : []),
  ].slice(0, 3)
  const minervaSuggestions = [
    !projectId ? 'Crie ou informe um project_id antes de pedir guidance operacional.' : '',
    projectId && !manifest ? 'Importe um IFC para dar contexto real de federacao e handoff ao copiloto.' : '',
    manifest && !sceneSnapshot ? 'Abra o modelo no Vesta para ligar Minerva ao estado geometrico atual.' : '',
    sceneSnapshot && !costPlan ? 'Calcule custo para anexar impacto comercial as sugestoes da Minerva.' : '',
    sceneSnapshot && !reviewResult ? 'Detecte issues para transformar o estado do modelo em acoes aplicaveis.' : '',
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
              <div className="font-mono text-sm text-slate-900">{projectId || 'n/a'}</div>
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
              eyebrow={moduleHeadline.title === 'Minerva' ? 'Minerva' : 'AI copilot'}
              title={`${moduleHeadline.title} orientado por contexto real`}
              message="O copiloto usa projeto, importacao, snapshot do Vesta, review, sugestoes aplicadas e custo para orientar o fluxo sem inventar estado."
              contextItems={minervaContextItems}
              findings={minervaFindings}
              suggestions={minervaSuggestions}
              actions={[
                ...(!projectId
                  ? [
                      {
                        label: busyAction === 'project' ? 'Criando projeto...' : 'Criar projeto',
                        onClick: () => void handleCreateProject(),
                        disabled: busyAction !== '',
                        variant: 'default' as const,
                      },
                    ]
                  : []),
                ...(manifest && !sceneSnapshot
                  ? [
                      {
                        label: busyAction === 'open' ? 'Abrindo modelo...' : 'Abrir modelo',
                        onClick: () => void handleOpenModel(),
                        disabled: busyAction !== '',
                        variant: 'default' as const,
                      },
                    ]
                  : []),
                ...(sceneSnapshot && !reviewResult
                  ? [
                      {
                        label: busyAction === 'minerva' ? 'Rodando Minerva...' : 'Rodar Minerva',
                        onClick: () => void handleRunMinerva(),
                        disabled: busyAction !== '',
                        variant: 'default' as const,
                      },
                    ]
                  : []),
                ...(sceneSnapshot && !costPlan
                  ? [
                      {
                        label: busyAction === 'command' ? 'Calculando custo...' : 'Calcular custo',
                        onClick: () => void handleGenerateCostSuggestions(),
                        disabled: busyAction !== '',
                        variant: 'outline' as const,
                      },
                    ]
                  : []),
                ...(reviewResult && (reviewResult.suggestions ?? []).some((item) => item.apply_payload)
                  ? [
                      {
                        label: busyAction === 'apply' ? 'Aplicando correcoes...' : 'Aplicar correcoes',
                        onClick: () => void handleApplyAll(),
                        disabled: busyAction !== '',
                        variant: 'outline' as const,
                      },
                    ]
                  : []),
              ].slice(0, 4)}
              statusLabel={reviewResult ? 'review ativa' : sceneSnapshot ? 'snapshot pronto' : 'aguardando contexto'}
            />

            <Card>
              <CardHeader>
                <CardTitle>Projeto e IFC</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <label className="block space-y-1">
                  <span className="text-xs font-medium uppercase tracking-wide text-slate-500">Nome do projeto</span>
                  <Input value={projectName} onChange={(event) => setProjectName(event.target.value)} />
                </label>
                <label className="block space-y-1">
                  <span className="text-xs font-medium uppercase tracking-wide text-slate-500">project_id</span>
                  <Input value={projectId} placeholder="prj_..." onChange={(event) => setProjectId(event.target.value)} />
                </label>
                <label className="block space-y-1">
                  <span className="text-xs font-medium uppercase tracking-wide text-slate-500">Arquivo IFC</span>
                  <Input type="file" accept=".ifc" onChange={(event) => setSelectedFile(event.target.files?.[0] ?? null)} />
                </label>
                <div className="flex flex-wrap gap-2">
                  <Button type="button" onClick={() => void handleCreateProject()} disabled={busyAction === 'project'}>
                    {busyAction === 'project' ? 'Criando...' : 'Criar projeto'}
                  </Button>
                  <Button type="button" variant="outline" onClick={() => void handleImportIFC()} disabled={busyAction === 'import'}>
                    {busyAction === 'import' ? 'Importando...' : 'Upload IFC'}
                  </Button>
                  <Button type="button" variant="outline" onClick={() => void handleOpenModel()} disabled={!manifest || busyAction === 'open'}>
                    {busyAction === 'open' ? 'Abrindo...' : 'Abrir no modelo'}
                  </Button>
                </div>
                <WorkspaceNoticeStrip items={aiNoticeItems} />
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
                  <div>IFC atual: {manifest?.filename || 'n/a'}</div>
                  <div>Import id: {manifest?.import_id || 'n/a'}</div>
                  <div>Supported entities: {Number((manifest?.entities_count?.IfcWall || 0) + (manifest?.entities_count?.IfcSlab || 0) + (manifest?.entities_count?.IfcDoor || 0) + (manifest?.entities_count?.IfcWindow || 0)) || 0}</div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Comandos rápidos</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <label className="block space-y-1">
                  <span className="text-xs font-medium uppercase tracking-wide text-slate-500">Comando</span>
                  <Input
                    value={quickCommand}
                    placeholder='Ex.: add walls, optimize layout, detect issues, cost suggestions'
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
                  {busyAction === 'command' ? 'Executando...' : 'Executar comando'}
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
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
                  Minerva agora opera como copiloto real: revisa a revisao ativa, sugere proximas acoes, orienta import/publish/federation e ainda dispara custo ou parede-guia quando isso existe de verdade no backend.
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Athena</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex flex-wrap gap-2">
                  <Button type="button" variant="outline" onClick={() => void handleRunAthena()} disabled={!sceneSnapshot || busyAction === 'athena'}>
                    {busyAction === 'athena' ? 'Analisando...' : 'Executar analise'}
                  </Button>
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">Algorithm</div>
                    <div className="mt-1 text-lg font-semibold text-slate-900">
                      {String(athenaJob?.results?.algorithm_used || 'n/a')}
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">Final fitness</div>
                    <div className="mt-1 text-lg font-semibold text-slate-900">
                      {formatNumber(Number(athenaJob?.results?.convergence_metrics?.final_fitness ?? NaN))}
                    </div>
                  </div>
                </div>
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
                  <div>Job id: {athenaJob?.job_id || 'n/a'}</div>
                  <div>Status: {athenaJob?.status || 'n/a'}</div>
                  <div>Iterations: {String(athenaJob?.results?.iterations_completed || 'n/a')}</div>
                </div>
                <div className="space-y-2">
                  {athenaRecommendations.length > 0 ? athenaRecommendations.map((item) => (
                    <div key={item} className="rounded-lg border border-slate-200 p-3 text-sm text-slate-700">
                      {item}
                    </div>
                  )) : <p className="text-sm text-slate-500">Nenhuma recomendacao Athena carregada.</p>}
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
                    {busyAction === 'minerva' ? 'Processando...' : 'Detectar issues e sugestoes'}
                  </Button>
                  <Button type="button" variant="outline" onClick={() => void handleApplyAll()} disabled={!reviewResult || busyAction === 'apply'}>
                    {busyAction === 'apply' ? 'Aplicando...' : 'Aplicar correcoes'}
                  </Button>
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">Issues</div>
                    <div className="mt-1 text-lg font-semibold text-slate-900">{summary?.issue_count ?? 0}</div>
                  </div>
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">Layout score</div>
                    <div className="mt-1 text-lg font-semibold text-slate-900">
                      {formatNumber(summary?.layout_score)}
                    </div>
                  </div>
                </div>
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
                  <div>Paredes: {counts.walls ?? 0}</div>
                  <div>Portas: {counts.doors ?? 0}</div>
                  <div>Janelas: {counts.windows ?? 0}</div>
                  <div>Lajes: {counts.slabs ?? 0}</div>
                  <div>Acao sugerida: publish manual quando a revisao estiver estavel; federacao apenas por handoff recomendado.</div>
                </div>
                {costPlan ? (
                  <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-950">
                    <div className="font-semibold">Sugestões de custo</div>
                    <div className="mt-2">
                      Total estimado: {String(costPlan.currency || 'BRL')} {formatNumber(Number(costPlan.totalCost ?? costPlan.totals?.cost_subtotal ?? NaN), 2)}
                    </div>
                    <div className="mt-1">
                      Itens sem preço: {Number(costPlan.totals?.missing_prices_count ?? 0)} | status visual {costPlan.cost_visual_status || 'n/a'}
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
                      <div className="mt-1 text-xs uppercase tracking-wide">Severity: {issue.severity}</div>
                    </div>
                  ))}
                  {!reviewResult?.issues?.length ? <p className="text-sm text-slate-500">Nenhuma issue carregada.</p> : null}
                </div>
                <div className="space-y-2">
                  {(reviewResult?.suggestions ?? []).map((suggestion) => {
                    const applied = appliedSuggestionIds.includes(suggestion.id)
                    return (
                      <div key={suggestion.id} className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-sm text-slate-800">
                        <div className="font-semibold">{suggestion.title}</div>
                        <div>{String(suggestion.reason || 'Sugestao automatica baseada no snapshot atual.')}</div>
                        <div className="mt-2 flex flex-wrap gap-2">
                          <Button
                            type="button"
                            variant="outline"
                            onClick={() => void applySuggestion(suggestion)}
                            disabled={applied || busyAction === 'apply' || !suggestion.apply_payload}
                          >
                            {applied ? 'Aplicada' : 'Aplicar no modelo'}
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
