import React from 'react'
import type { ModuleType } from '@/types'
import { getModulePresentation } from '@/app/modulePresentation'
import {
  executionAPI,
  type ExecutionEngineRuntime,
  type ExecutionJobRecord,
  type ExecutionModuleId,
  type ExecutionSubmitPayload,
} from '@/api/execution'
import { Button, Card, CardContent, CardHeader, CardTitle, Input } from '@/components/ui'
import { useAppStore } from '@/state/appStore'
import { useRuntimeFeedbackStore } from '@/state/runtimeFeedbackStore'
import { resolveSyncedProjectField, useSyncedProjectField } from './shared/projectSync'

interface PlatformEngineModuleProps {
  moduleId: Extract<ModuleType, 'atlas' | 'chronos' | 'hermes' | 'gaia' | 'hephaestus'>
  summary: string
  productGoal: string
  pipelineRole: string
  upstream: string[]
  downstream: string[]
}

interface HermesFeedEntry {
  id: string
  title: string
  message: string
  tone: 'info' | 'warning' | 'success'
  timestamp: string
}

function statusTone(status: string | null | undefined): string {
  const normalized = String(status || '').toLowerCase()
  if (['active', 'ok', 'done', 'completed', 'linked', 'ready'].includes(normalized)) {
    return 'border-emerald-200 bg-emerald-50 text-emerald-700'
  }
  if (['partial', 'queued', 'running', 'pending'].includes(normalized)) {
    return 'border-amber-200 bg-amber-50 text-amber-700'
  }
  if (['failed', 'error'].includes(normalized)) {
    return 'border-rose-200 bg-rose-50 text-rose-700'
  }
  return 'border-slate-200 bg-slate-100 text-slate-700'
}

function formatTimestamp(value: string | null | undefined): string {
  const raw = String(value || '').trim()
  if (!raw) return 'sem timestamp'
  const parsed = new Date(raw)
  return Number.isNaN(parsed.getTime()) ? raw : parsed.toLocaleString('pt-BR')
}

function prettyJson(value: unknown): string {
  try {
    return JSON.stringify(value, null, 2)
  } catch {
    return String(value ?? '')
  }
}

function defaultSubmitPayload(moduleId: ExecutionModuleId, projectId: string): string {
  if (moduleId === 'hephaestus') {
    return prettyJson({
      model_data: { project_id: projectId || 'local', element_count: 12, source: 'frontend_monitor' },
      detail_types: ['plans', 'sections'],
      scale: '1:100',
      format: 'pdf',
      include_dimensions: true,
      include_annotations: true,
    })
  }
  return prettyJson({
    kind: moduleId === 'atlas' ? 'project_sync' : `${moduleId}_probe`,
    payload: { project_id: projectId || 'local', source: 'frontend_execution_panel' },
  })
}

function normalizeSubmitPayload(moduleId: ExecutionModuleId, payloadText: string): ExecutionSubmitPayload {
  const parsed = JSON.parse(payloadText) as Record<string, unknown>
  if (moduleId === 'hephaestus') return parsed
  return {
    kind: String(parsed.kind || `${moduleId}_probe`),
    payload: parsed.payload && typeof parsed.payload === 'object' ? (parsed.payload as Record<string, unknown>) : parsed,
  }
}

function jobPreview(job: ExecutionJobRecord | null): string {
  if (!job) {
    return 'Selecione um job para inspecionar o payload real retornado pelo endpoint canonico.'
  }
  return prettyJson({
    job_id: job.jobId,
    status: job.status,
    kind: job.kind,
    created_at: job.createdAt,
    message: job.message,
    progress: job.progress,
    artifacts: job.artifacts,
    results: job.results,
    payload: job.payload,
  })
}

function queueStatusCounts(runtime: ExecutionEngineRuntime | null): Record<string, number> {
  return (runtime?.queueJobs ?? []).reduce<Record<string, number>>((accumulator, job) => {
    const key = String(job.status || 'unknown').toLowerCase()
    accumulator[key] = Number(accumulator[key] ?? 0) + 1
    return accumulator
  }, {})
}

function buildChronosRows(runtime: ExecutionEngineRuntime | null) {
  const jobs = runtime?.queueJobs ?? []
  const apiPaths = runtime?.contract.apiPaths ?? []
  const consumers = runtime?.contract.consumerModules ?? []
  if (jobs.length) {
    return jobs.slice(0, 8).map((job, index) => ({
      id: job.jobId,
      label: job.kind || `task_${index + 1}`,
      status: job.status,
      dependency: apiPaths.find((path) => path.includes('/jobs/queue')) || apiPaths[0] || 'queue',
      meta: `${formatTimestamp(job.createdAt)} | consumidores ${consumers.length || 0}`,
    }))
  }
  return apiPaths.slice(0, 3).map((path, index) => ({
    id: `${path}_${index}`,
    label: path.split('/').filter(Boolean).slice(-1)[0] || `route_${index + 1}`,
    status: runtime?.contract.registryHealth?.ok ? 'ready' : 'pending',
    dependency: runtime?.contract.baseUrl || 'module_registry',
    meta: path,
  }))
}

function buildGaiaSources(runtime: ExecutionEngineRuntime | null) {
  const contract = runtime?.contract
  if (!contract) return []
  const jobSources = (runtime?.queueJobs ?? []).slice(0, 3).map((job) => ({
    id: job.jobId,
    label: job.kind || job.jobId,
    provenance: `job ${job.jobId}`,
    status: job.status,
  }))
  const apiSources = contract.apiPaths.map((path) => ({
    id: path,
    label: path.split('/').filter(Boolean).slice(-1)[0] || path,
    provenance: contract.baseUrl || 'module_registry',
    status: contract.registryHealth?.ok ? 'ready' : 'pending',
  }))
  const consumers = contract.consumerModules.map((name) => ({
    id: `consumer_${name}`,
    label: name,
    provenance: 'consumer module',
    status: 'linked',
  }))
  return [...jobSources, ...apiSources, ...consumers].slice(0, 8)
}

function buildHermesEvents(
  previous: ExecutionEngineRuntime | null,
  next: ExecutionEngineRuntime,
  existing: HermesFeedEntry[]
): HermesFeedEntry[] {
  const events: HermesFeedEntry[] = []
  const previousMap = new Map<string, string>((previous?.queueJobs ?? []).map((job) => [job.jobId, job.status]))
  const now = new Date().toISOString()
  const previousHealth = String(previous?.health?.status || '')
  const nextHealth = String(next.health?.status || '')
  if (previousHealth && previousHealth !== nextHealth) {
    events.push({
      id: `health_${now}`,
      title: 'Health update',
      message: `Engine mudou de ${previousHealth} para ${nextHealth}.`,
      tone: nextHealth === 'ok' ? 'success' : 'warning',
      timestamp: now,
    })
  }
  next.queueJobs.forEach((job) => {
    const previousStatus = previousMap.get(job.jobId)
    if (!previousStatus) {
      events.push({
        id: `new_${job.jobId}_${now}`,
        title: 'Novo evento',
        message: `${job.kind || 'job'} entrou em fila com status ${job.status}.`,
        tone: 'info',
        timestamp: job.createdAt || now,
      })
    } else if (previousStatus !== job.status) {
      events.push({
        id: `transition_${job.jobId}_${now}`,
        title: 'Transicao',
        message: `${job.jobId} mudou de ${previousStatus} para ${job.status}.`,
        tone: job.status === 'failed' ? 'warning' : job.status === 'done' ? 'success' : 'info',
        timestamp: job.createdAt || now,
      })
    }
  })
  if (!previous && next.contract.apiPaths.length) {
    events.push({
      id: `bootstrap_${next.contract.moduleId}`,
      title: 'Feed conectado',
      message: `Hermes leu ${next.contract.apiPaths.length} rotas canonicas via module_registry.`,
      tone: 'success',
      timestamp: now,
    })
  }
  return [...events, ...existing].slice(0, 14)
}

function MetricCard({ label, value, detail }: { label: string; value: React.ReactNode; detail?: React.ReactNode }) {
  return (
    <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
      <div className="text-[11px] uppercase tracking-wide text-slate-500">{label}</div>
      <div className="mt-1 text-sm font-semibold text-slate-900">{value}</div>
      {detail ? <div className="mt-1 text-xs text-slate-500">{detail}</div> : null}
    </div>
  )
}

function JobList({
  jobs,
  selectedJobId,
  onSelect,
}: {
  jobs: ExecutionJobRecord[]
  selectedJobId: string | null
  onSelect: (jobId: string) => void
}) {
  if (!jobs.length) {
    return (
      <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-sm text-slate-600">
        Nenhum job materializado. A superficie continua ligada aos endpoints reais e exibe vazio explicito.
      </div>
    )
  }

  return (
    <div className="space-y-3">
      {jobs.map((job) => {
        const active = selectedJobId === job.jobId
        return (
          <button
            key={job.jobId}
            type="button"
            className={`block w-full rounded-xl border p-3 text-left transition ${
              active ? 'border-slate-900 bg-slate-900 text-white' : 'border-slate-200 bg-white text-slate-700'
            }`}
            onClick={() => onSelect(job.jobId)}
          >
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div>
                <div className="font-mono text-xs">{job.jobId}</div>
                <div className="mt-1 text-sm font-semibold">{job.kind || 'operation'}</div>
                <div className={active ? 'mt-1 text-xs text-slate-300' : 'mt-1 text-xs text-slate-500'}>
                  {formatTimestamp(job.createdAt)}
                </div>
              </div>
              <span className={`rounded-full border px-2 py-1 text-[11px] font-medium ${statusTone(job.status)}`}>
                {job.status}
              </span>
            </div>
            {job.message ? (
              <div className={active ? 'mt-2 text-xs text-slate-200' : 'mt-2 text-xs text-slate-500'}>
                {job.message}
              </div>
            ) : null}
          </button>
        )
      })}
    </div>
  )
}

export const PlatformEngineModule: React.FC<PlatformEngineModuleProps> = ({
  moduleId,
  summary,
  productGoal,
  pipelineRole,
  upstream,
  downstream,
}) => {
  const currentProject = useAppStore((state) => state.currentProject)
  const pushLog = useRuntimeFeedbackStore((state) => state.pushLog)
  const pushToast = useRuntimeFeedbackStore((state) => state.pushToast)
  const presentation = React.useMemo(() => getModulePresentation(moduleId), [moduleId])
  const [projectId, setProjectId] = React.useState(currentProject?.id || '')
  const [runtime, setRuntime] = React.useState<ExecutionEngineRuntime | null>(null)
  const [selectedJobId, setSelectedJobId] = React.useState<string | null>(null)
  const [selectedJob, setSelectedJob] = React.useState<ExecutionJobRecord | null>(null)
  const [statusMessage, setStatusMessage] = React.useState('Superficie ligada ao module_registry, health, queue e compliance reais.')
  const [errorMessage, setErrorMessage] = React.useState('')
  const [loading, setLoading] = React.useState(false)
  const [submitBusy, setSubmitBusy] = React.useState(false)
  const [submitPayload, setSubmitPayload] = React.useState(() => defaultSubmitPayload(moduleId, currentProject?.id || ''))
  const [hermesFeed, setHermesFeed] = React.useState<HermesFeedEntry[]>([])
  const previousRuntimeRef = React.useRef<ExecutionEngineRuntime | null>(null)
  const previousProjectIdRef = React.useRef(currentProject?.id || '')

  useSyncedProjectField(currentProject?.id, setProjectId)

  React.useEffect(() => {
    const previousProjectId = previousProjectIdRef.current
    const nextProjectId = currentProject?.id || ''

    setSubmitPayload((current) => {
      let parsed: Record<string, unknown>
      try {
        parsed = JSON.parse(current) as Record<string, unknown>
      } catch {
        return defaultSubmitPayload(moduleId, nextProjectId)
      }

      const payloadRoot =
        moduleId === 'hephaestus'
          ? (parsed.model_data && typeof parsed.model_data === 'object'
              ? (parsed.model_data as Record<string, unknown>)
              : {})
          : (parsed.payload && typeof parsed.payload === 'object'
              ? (parsed.payload as Record<string, unknown>)
              : {})

      const resolvedProjectId = resolveSyncedProjectField(
        String(payloadRoot.project_id || ''),
        previousProjectId,
        nextProjectId
      )

      if (resolvedProjectId === String(payloadRoot.project_id || '')) {
        return current
      }

      if (moduleId === 'hephaestus') {
        return prettyJson({
          ...parsed,
          model_data: {
            ...payloadRoot,
            project_id: resolvedProjectId || 'local',
          },
        })
      }

      return prettyJson({
        ...parsed,
        payload: {
          ...payloadRoot,
          project_id: resolvedProjectId || 'local',
        },
      })
    })

    previousProjectIdRef.current = nextProjectId
  }, [currentProject?.id, moduleId])

  const refresh = React.useCallback(async () => {
    setLoading(true)
    setErrorMessage('')
    const response = await executionAPI.getExecutionRuntime(moduleId)
    setLoading(false)
    if (response.error && !response.data) {
      setErrorMessage(response.error)
      setStatusMessage(`${presentation.publicName} sem retorno operacional neste ambiente.`)
      return
    }
    const nextRuntime = response.data ?? null
    if (!nextRuntime) {
      setErrorMessage('runtime nao retornou payload')
      return
    }
    if (moduleId === 'hermes') {
      setHermesFeed((current) => buildHermesEvents(previousRuntimeRef.current, nextRuntime, current))
    }
    previousRuntimeRef.current = nextRuntime
    setRuntime(nextRuntime)
    setStatusMessage(`${presentation.publicName} agora mostra contrato, fila e telemetria real por endpoints canonicos.`)
    const nextSelectedJobId =
      selectedJobId && nextRuntime.queueJobs.some((job) => job.jobId === selectedJobId)
        ? selectedJobId
        : nextRuntime.queueJobs[0]?.jobId || null
    setSelectedJobId(nextSelectedJobId)
    pushLog({
      level: 'info',
      source: presentation.publicName,
      message: `Runtime sincronizado com ${nextRuntime.queueJobs.length} job(s) visiveis.`,
    })
  }, [moduleId, presentation.publicName, pushLog, selectedJobId])

  React.useEffect(() => {
    void refresh()
  }, [refresh])

  React.useEffect(() => {
    const timer = window.setInterval(() => void refresh(), 6000)
    return () => window.clearInterval(timer)
  }, [refresh])

  React.useEffect(() => {
    if (!runtime || !selectedJobId) {
      setSelectedJob(null)
      return
    }
    const queueMatch = runtime.queueJobs.find((job) => job.jobId === selectedJobId) ?? null
    void executionAPI.getJobDetail(runtime.contract, selectedJobId, queueMatch).then((response) => {
      setSelectedJob(response.data ?? queueMatch)
    })
  }, [runtime, selectedJobId])

  const handleSubmit = React.useCallback(async () => {
    if (!runtime) {
      setErrorMessage('runtime ainda nao carregado')
      return
    }

    let payload: ExecutionSubmitPayload
    try {
      payload = normalizeSubmitPayload(moduleId, submitPayload)
      if (moduleId !== 'hephaestus') {
        payload.payload = {
          ...(payload.payload ?? {}),
          project_id: projectId || currentProject?.id || 'local',
        }
      } else {
        payload = {
          ...payload,
          model_data: {
            ...(payload.model_data && typeof payload.model_data === 'object'
              ? (payload.model_data as Record<string, unknown>)
              : {}),
            project_id: projectId || currentProject?.id || 'local',
          },
        }
      }
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : 'payload invalido')
      return
    }

    setSubmitBusy(true)
    const response = await executionAPI.submitJob(runtime.contract, payload)
    setSubmitBusy(false)
    if (response.error || !response.data) {
      setErrorMessage(response.error || 'falha ao submeter job')
      pushToast({
        level: 'error',
        source: presentation.publicName,
        message: response.error || 'Falha na execucao real.',
      })
      return
    }

    const nextJobId = String(response.data.job_id || '')
    setErrorMessage('')
    setStatusMessage(`${presentation.publicName} submeteu job real ${nextJobId || 'sem id'} via module_registry.`)
    if (nextJobId) setSelectedJobId(nextJobId)
    pushLog({
      level: 'success',
      source: presentation.publicName,
      message: `Job real submetido: ${nextJobId || 'sem id'}.`,
    })
    pushToast({
      level: 'success',
      source: presentation.publicName,
      message: `${presentation.publicName} enviou job real para execucao.`,
    })
    await refresh()
  }, [currentProject?.id, moduleId, presentation.publicName, projectId, pushLog, pushToast, refresh, runtime, submitPayload])

  const queueJobs = runtime?.queueJobs ?? []
  const counts = queueStatusCounts(runtime)
  const contract = runtime?.contract
  const selectedPreview = selectedJob ?? queueJobs.find((job) => job.jobId === selectedJobId) ?? null
  const chronosRows = buildChronosRows(runtime)
  const gaiaSources = buildGaiaSources(runtime)
  const activeComputations = queueJobs.filter((job) => ['queued', 'running'].includes(String(job.status).toLowerCase()))
  const healthStatus = String(runtime?.health?.status || contract?.compliance?.module?.status || 'n/a')
  const healthIdentity = String(
    ((runtime?.health as Record<string, unknown> | null)?.service ||
      (runtime?.health as Record<string, unknown> | null)?.engine ||
      '')
  )

  const renderModulePanel = () => {
    if (moduleId === 'atlas') {
      return (
        <Card>
          <CardHeader>
            <CardTitle>Jobs Panel</CardTitle>
          </CardHeader>
          <CardContent className="grid gap-4 xl:grid-cols-[minmax(0,0.95fr)_minmax(280px,0.85fr)]">
            <div>
              <div className="mb-3 text-xs uppercase tracking-wide text-slate-500">Fila Atlas</div>
              <JobList jobs={queueJobs} selectedJobId={selectedJobId} onSelect={setSelectedJobId} />
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">Logs preview</div>
              <pre className="mt-2 max-h-[360px] overflow-auto whitespace-pre-wrap text-xs text-slate-700">
                {jobPreview(selectedPreview)}
              </pre>
            </div>
          </CardContent>
        </Card>
      )
    }

    if (moduleId === 'chronos') {
      return (
        <Card>
          <CardHeader>
            <CardTitle>Timeline Panel</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {chronosRows.length ? (
              chronosRows.map((row, index) => (
                <div key={row.id} className="rounded-xl border border-slate-200 bg-white p-3">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <div className="text-[11px] uppercase tracking-wide text-slate-500">Tarefa {index + 1}</div>
                      <div className="mt-1 text-sm font-semibold text-slate-900">{row.label}</div>
                      <div className="mt-1 text-xs text-slate-500">Dependencia: {row.dependency}</div>
                      <div className="mt-1 text-xs text-slate-500">{row.meta}</div>
                    </div>
                    <span className={`rounded-full border px-2 py-1 text-[11px] font-medium ${statusTone(row.status)}`}>
                      {row.status}
                    </span>
                  </div>
                </div>
              ))
            ) : (
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-sm text-slate-600">
                Chronos nao recebeu tasks ativas. O painel permanece preso aos jobs reais e mostra vazio honesto.
              </div>
            )}
          </CardContent>
        </Card>
      )
    }

    if (moduleId === 'hermes') {
      return (
        <Card>
          <CardHeader>
            <CardTitle>Event Feed</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {hermesFeed.length ? (
              hermesFeed.map((entry) => (
                <div key={entry.id} className="rounded-xl border border-slate-200 bg-white p-3">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <div className="text-sm font-semibold text-slate-900">{entry.title}</div>
                      <div className="mt-1 text-sm text-slate-600">{entry.message}</div>
                    </div>
                    <span className={`rounded-full border px-2 py-1 text-[11px] font-medium ${
                      entry.tone === 'success'
                        ? 'border-emerald-200 bg-emerald-50 text-emerald-700'
                        : entry.tone === 'warning'
                          ? 'border-amber-200 bg-amber-50 text-amber-700'
                          : 'border-sky-200 bg-sky-50 text-sky-700'
                    }`}>
                      {formatTimestamp(entry.timestamp)}
                    </span>
                  </div>
                </div>
              ))
            ) : (
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-sm text-slate-600">
                O feed ainda nao detectou transicoes. Hermes permanece ligado ao polling real e espera eventos autenticos.
              </div>
            )}
          </CardContent>
        </Card>
      )
    }

    if (moduleId === 'gaia') {
      return (
        <Card>
          <CardHeader>
            <CardTitle>Data Sources Panel</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {gaiaSources.length ? (
              gaiaSources.map((source) => (
                <div key={source.id} className="rounded-xl border border-slate-200 bg-white p-3">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <div className="text-sm font-semibold text-slate-900">{source.label}</div>
                      <div className="mt-1 text-xs text-slate-500">Proveniencia: {source.provenance}</div>
                    </div>
                    <span className={`rounded-full border px-2 py-1 text-[11px] font-medium ${statusTone(source.status)}`}>
                      {source.status}
                    </span>
                  </div>
                </div>
              ))
            ) : (
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-sm text-slate-600">
                Gaia nao retornou datasets ativos. O painel mostra apenas o que foi encontrado em registry, queue e contratos.
              </div>
            )}
          </CardContent>
        </Card>
      )
    }

    return (
      <Card>
        <CardHeader>
          <CardTitle>Processing Monitor</CardTitle>
        </CardHeader>
        <CardContent className="grid gap-4 xl:grid-cols-[minmax(0,0.9fr)_minmax(280px,0.9fr)]">
          <div>
            <div className="mb-3 text-xs uppercase tracking-wide text-slate-500">Computacoes ativas</div>
            <JobList
              jobs={activeComputations.length ? activeComputations : queueJobs}
              selectedJobId={selectedJobId}
              onSelect={setSelectedJobId}
            />
          </div>
          <div className="space-y-3">
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">Progress</div>
              <div className="mt-1 text-lg font-semibold text-slate-900">
                {selectedPreview?.progress !== null && selectedPreview?.progress !== undefined
                  ? `${Number(selectedPreview.progress).toFixed(0)}%`
                  : 'n/a'}
              </div>
              <div className="mt-2 text-xs text-slate-500">
                artifacts {selectedPreview?.artifacts.length ?? 0} | results {selectedPreview?.results ? Object.keys(selectedPreview.results).length : 0}
              </div>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">Job detail</div>
              <pre className="mt-2 max-h-[320px] overflow-auto whitespace-pre-wrap text-xs text-slate-700">
                {jobPreview(selectedPreview)}
              </pre>
            </div>
          </div>
        </CardContent>
      </Card>
    )
  }

  return (
    <div className="h-full overflow-auto bg-slate-50 p-5">
      <div className="mx-auto flex max-w-7xl flex-col gap-4">
        <header className="rounded-2xl border border-slate-200 bg-white p-5">
          <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
            <div>
              <div className="text-xs font-medium uppercase tracking-[0.18em] text-slate-500">Execution Layer</div>
              <h2 className="mt-2 text-2xl font-semibold text-slate-950">{presentation.publicName}</h2>
              <p className="mt-2 max-w-3xl text-sm text-slate-600">{summary}</p>
              <p className="mt-2 max-w-3xl text-sm text-slate-500">{productGoal}</p>
            </div>
            <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-4">
              <MetricCard label="Health" value={healthStatus} detail={healthIdentity || undefined} />
              <MetricCard label="Jobs" value={runtime?.queue?.total_count ?? queueJobs.length} detail={`${counts.running ?? 0} running | ${counts.queued ?? 0} queued`} />
              <MetricCard label="Project" value={projectId || 'n/a'} detail={contract?.moduleDefinition?.name || 'sem contexto'} />
              <MetricCard label="Registry" value={contract?.registryHealth?.ok ? 'reachable' : 'pending'} detail={contract?.baseUrl || 'base_url nao informada'} />
            </div>
          </div>
        </header>

        <div className="grid gap-4 xl:grid-cols-[minmax(0,1.35fr)_minmax(320px,420px)]">
          <div className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle>Controle Real</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex flex-wrap gap-2">
                  <Button type="button" data-testid={`${moduleId}-refresh-runtime`} onClick={() => void refresh()} disabled={loading}>
                    {loading ? 'Atualizando...' : 'Atualizar sinais'}
                  </Button>
                  {(moduleId === 'atlas' || moduleId === 'hephaestus') ? (
                    <Button
                      type="button"
                      variant="outline"
                      data-testid={`${moduleId}-submit-job`}
                      onClick={() => void handleSubmit()}
                      disabled={submitBusy || !runtime}
                    >
                      {submitBusy ? 'Enviando...' : moduleId === 'atlas' ? 'Submit real Atlas' : 'Submit real Hephaestus'}
                    </Button>
                  ) : null}
                </div>
                <label className="block space-y-1">
                  <span className="text-xs font-medium uppercase tracking-wide text-slate-500">Contexto de projeto</span>
                  <Input value={projectId} placeholder="prj_..." onChange={(event) => setProjectId(event.target.value)} />
                </label>
                {(moduleId === 'atlas' || moduleId === 'hephaestus') ? (
                  <label className="block space-y-1">
                    <span className="text-xs font-medium uppercase tracking-wide text-slate-500">Payload real</span>
                    <textarea
                      data-testid={`${moduleId}-submit-payload`}
                      value={submitPayload}
                      onChange={(event) => setSubmitPayload(event.target.value)}
                      className="min-h-[148px] w-full rounded-xl border border-slate-200 px-3 py-3 font-mono text-xs text-slate-900 shadow-sm outline-none transition focus:border-slate-400"
                    />
                  </label>
                ) : null}
                <p className="text-sm text-slate-600" data-testid={`${moduleId}-status-message`}>{statusMessage}</p>
                {errorMessage ? <p className="text-sm text-rose-700">{errorMessage}</p> : null}
              </CardContent>
            </Card>

            {renderModulePanel()}
          </div>

          <div className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle>Contrato Canonico</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm text-slate-700">
                <div><span className="font-semibold text-slate-900">Modulo:</span> {contract?.moduleDefinition?.module_id || moduleId}</div>
                <div><span className="font-semibold text-slate-900">Descricao:</span> {contract?.moduleDefinition?.description || summary}</div>
                <div><span className="font-semibold text-slate-900">Registry base_url:</span> {contract?.baseUrl || 'n/a'}</div>
                <div>
                  <span className="font-semibold text-slate-900">Compliance:</span>{' '}
                  {String(contract?.compliance?.module?.compliance_status || contract?.moduleDefinition?.compliance_status || 'n/a')}
                </div>
                <div><span className="font-semibold text-slate-900">Consumers:</span> {contract?.consumerModules.join(', ') || 'nenhum consumidor declarado'}</div>
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                  <div className="text-[11px] uppercase tracking-wide text-slate-500">APIs do module_registry</div>
                  <div className="mt-2 flex flex-wrap gap-2">
                    {(contract?.apiPaths ?? []).length ? (
                      contract?.apiPaths.map((path) => (
                        <span key={path} className="rounded-full border border-slate-200 bg-white px-2 py-1 text-[11px] text-slate-600">
                          {path}
                        </span>
                      ))
                    ) : (
                      <span className="text-xs text-slate-500">Nenhuma API declarada no registry.</span>
                    )}
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Handoff Canonico</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm text-slate-600">
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                  <span className="font-semibold text-slate-900">Papel:</span> {pipelineRole}
                </div>
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                  <span className="font-semibold text-slate-900">Entrada:</span> {upstream.join(' -> ') || 'n/a'}
                </div>
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                  <span className="font-semibold text-slate-900">Saida:</span> {downstream.join(' -> ') || 'n/a'}
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Confianca Operacional</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm text-slate-600">
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                  UI sem mock: a leitura depende apenas de `module_registry`, `registry/health`, `capabilities`, `queue` e `jobs/{'{id}'}`.
                </div>
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                  Quando uma rota nao responde, a indisponibilidade permanece explicita no painel em vez de ser preenchida por fallback visual falso.
                </div>
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                  Runtime health: {healthStatus} | queue total {runtime?.queue?.total_count ?? 0} | registry {contract?.registryHealth?.ok ? 'ok' : 'pendente'}
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Leituras Rapidas</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2 text-sm text-slate-600">
                <div className="rounded-xl border border-slate-200 bg-white p-3">
                  queued {counts.queued ?? 0} | running {counts.running ?? 0} | done {counts.done ?? counts.completed ?? 0} | failed {counts.failed ?? 0}
                </div>
                <div className="rounded-xl border border-slate-200 bg-white p-3">
                  rotas expostas: {contract?.apiPaths.length ?? 0} | capabilities: {Array.isArray(runtime?.capabilities?.routes) ? runtime?.capabilities?.routes.length : 0}
                </div>
                <div className="rounded-xl border border-slate-200 bg-white p-3">
                  ultimo foco: {selectedPreview?.jobId || 'nenhum'} | mensagem: {selectedPreview?.message || 'sem detalhe'}
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </div>
  )
}
