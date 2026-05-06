import React from 'react'
import { projectsAPI } from '@/api/projects'
import {
  urbanAPI,
  type UrbanCityModel,
  type UrbanCityModelResponse,
  type UrbanEnergyDistrictResponse,
  type UrbanMetricsResponse,
} from '@/api/urban'
import { BIMViewer } from '@/components/viewer'
import { Button, Card, CardContent, CardHeader, CardTitle, Input } from '@/components/ui'
import { useAppStore } from '@/state/appStore'
import type { RevisionSummary } from '@/types'
import { buildUrbanViewerScene } from './shared/environmentScene'
import { useSyncedProjectField } from './shared/projectSync'

type BusyAction = '' | 'city-model' | 'metrics' | 'energy' | 'project'

function formatNumber(value: number | null | undefined, suffix = ''): string {
  if (typeof value !== 'number' || Number.isNaN(value)) {
    return 'n/a'
  }
  return `${value.toFixed(3)}${suffix}`
}

function extractBuildings(cityModel: UrbanCityModel | null): unknown[] {
  if (Array.isArray(cityModel?.buildings)) {
    return cityModel.buildings
  }
  if (Array.isArray(cityModel?.geometry?.buildings)) {
    return cityModel.geometry.buildings
  }
  return []
}

function extractPlots(cityModel: UrbanCityModel | null): unknown[] {
  if (Array.isArray(cityModel?.plots)) {
    return cityModel.plots
  }
  if (Array.isArray(cityModel?.geometry?.plots)) {
    return cityModel.geometry.plots
  }
  return []
}

function toProjectSummary(value: unknown): Record<string, unknown> | null {
  return value && typeof value === 'object' ? (value as Record<string, unknown>) : null
}

export const UrbanModule: React.FC = () => {
  const currentProject = useAppStore((state) => state.currentProject)
  const [projectId, setProjectId] = React.useState(currentProject?.id || '')
  const [cityModelResponse, setCityModelResponse] = React.useState<UrbanCityModelResponse | null>(null)
  const [metrics, setMetrics] = React.useState<UrbanMetricsResponse | null>(null)
  const [energy, setEnergy] = React.useState<UrbanEnergyDistrictResponse | null>(null)
  const [latestRevision, setLatestRevision] = React.useState<RevisionSummary | null>(null)
  const [projectSummary, setProjectSummary] = React.useState<Record<string, unknown> | null>(null)
  const [busyAction, setBusyAction] = React.useState<BusyAction>('')
  const [statusMessage, setStatusMessage] = React.useState(
    'Informe um project_id real para gerar city model, metricas urbanas e energia distrital.'
  )
  const [errorMessage, setErrorMessage] = React.useState('')
  const [, startTransition] = React.useTransition()

  useSyncedProjectField(currentProject?.id, setProjectId)

  const viewerScene = React.useMemo(
    () => buildUrbanViewerScene(cityModelResponse?.city_model ?? null),
    [cityModelResponse]
  )
  const deferredViewerScene = React.useDeferredValue(viewerScene)

  const refreshProjectContext = React.useCallback(async () => {
    if (!projectId) {
      setLatestRevision(null)
      setProjectSummary(null)
      return
    }

    setBusyAction('project')
    const response = await projectsAPI.getLatest(projectId)
    setBusyAction('')
    if (response.error) {
      setLatestRevision(null)
      setProjectSummary(null)
      return
    }

    setLatestRevision(response.data?.latest_revision ?? null)
    setProjectSummary(toProjectSummary(response.data?.project))
  }, [projectId])

  React.useEffect(() => {
    void refreshProjectContext()
  }, [refreshProjectContext])

  const handleGenerateCityModel = async () => {
    if (!projectId) {
      setErrorMessage('Informe um project_id antes de gerar o city model.')
      return
    }

    setBusyAction('city-model')
    setErrorMessage('')
    const response = await urbanAPI.getCityModel(projectId)
    setBusyAction('')

    if (response.error || !response.data) {
      setErrorMessage(response.error || 'Falha ao gerar city model.')
      return
    }

    startTransition(() => {
      setCityModelResponse(response.data ?? null)
      setMetrics(null)
      setEnergy(null)
    })
    await refreshProjectContext()
    setStatusMessage('City model carregado pelo contrato canonico /simulation/city-model.')
  }

  const handleComputeMetrics = async () => {
    if (!projectId || !cityModelResponse?.city_model) {
      setErrorMessage('Gere o city model antes de calcular as metricas urbanas.')
      return
    }

    setBusyAction('metrics')
    setErrorMessage('')
    const response = await urbanAPI.computeUrbanMetrics(
      projectId,
      cityModelResponse.city_model as unknown as Record<string, unknown>
    )
    setBusyAction('')
    if (response.error || !response.data) {
      setErrorMessage(response.error || 'Falha ao calcular metricas urbanas.')
      return
    }
    setMetrics(response.data)
    setStatusMessage('Metricas urbanas calculadas com o contrato canonico /simulation/urban-metrics.')
  }

  const handleComputeEnergy = async () => {
    if (!projectId || !cityModelResponse?.city_model) {
      setErrorMessage('Gere o city model antes de calcular a energia distrital.')
      return
    }

    setBusyAction('energy')
    setErrorMessage('')
    const response = await urbanAPI.computeEnergyDistrict(
      projectId,
      extractBuildings(cityModelResponse.city_model)
    )
    setBusyAction('')
    if (response.error || !response.data) {
      setErrorMessage(response.error || 'Falha ao calcular energia distrital.')
      return
    }
    setEnergy(response.data)
    setStatusMessage('Energia distrital calculada com o contrato canonico /simulation/energy-district.')
  }

  const plotCount = extractPlots(cityModelResponse?.city_model ?? null).length
  const buildingCount = extractBuildings(cityModelResponse?.city_model ?? null).length
  const warnings = [
    ...(cityModelResponse?.warnings ?? []),
    ...(energy?.warnings ?? []),
  ]

  return (
    <div className="h-full bg-slate-50">
      <div className="border-b border-slate-200 bg-white px-5 py-4">
        <div className="flex flex-col gap-2 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <h2 className="text-xl font-semibold text-slate-900">Urban</h2>
            <p className="text-sm text-slate-600">
              Fluxo minimo de city model, metricas urbanas e energia distrital usando apenas as rotas canonicas de /simulation.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">Plots</div>
              <div className="text-sm font-semibold text-slate-900">{plotCount}</div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">Buildings</div>
              <div className="text-sm font-semibold text-slate-900">{buildingCount}</div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">Revisao</div>
              <div className="font-mono text-sm text-slate-900">{latestRevision?.revision_id ?? 'n/a'}</div>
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
            <Card>
              <CardHeader>
                <CardTitle>Projeto e city model</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <label className="block space-y-1">
                  <span className="text-xs font-medium uppercase tracking-wide text-slate-500">project_id</span>
                  <Input
                    value={projectId}
                    placeholder="prj_..."
                    onChange={(event) => setProjectId(event.target.value)}
                  />
                </label>
                <div className="flex flex-wrap gap-2">
                  <Button type="button" onClick={() => void handleGenerateCityModel()} disabled={busyAction === 'city-model'}>
                    {busyAction === 'city-model' ? 'Gerando...' : 'Gerar city model'}
                  </Button>
                  <Button type="button" variant="outline" onClick={() => void refreshProjectContext()} disabled={!projectId || busyAction === 'project'}>
                    {busyAction === 'project' ? 'Atualizando...' : 'Atualizar projeto'}
                  </Button>
                </div>
                <p className="text-sm text-slate-600">{statusMessage}</p>
                {errorMessage ? <p className="text-sm text-rose-700">{errorMessage}</p> : null}
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
                  <div>Projeto atual: {projectId || 'nao informado'}</div>
                  <div>Nome: {String(projectSummary?.name || currentProject?.name || 'n/a')}</div>
                  <div>Status: {String(projectSummary?.status || 'n/a')}</div>
                  <div>Ultima revisao conhecida: {latestRevision?.revision_id ?? 'n/a'}</div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Analises canonicas</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex flex-wrap gap-2">
                  <Button type="button" variant="outline" onClick={() => void handleComputeMetrics()} disabled={!cityModelResponse || busyAction === 'metrics'}>
                    {busyAction === 'metrics' ? 'Calculando...' : 'Calcular metricas'}
                  </Button>
                  <Button type="button" variant="outline" onClick={() => void handleComputeEnergy()} disabled={!cityModelResponse || busyAction === 'energy'}>
                    {busyAction === 'energy' ? 'Calculando...' : 'Calcular energia'}
                  </Button>
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">Density</div>
                    <div className="mt-1 text-lg font-semibold text-slate-900">
                      {formatNumber(metrics?.density)}
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">FAR</div>
                    <div className="mt-1 text-lg font-semibold text-slate-900">
                      {formatNumber(metrics?.floor_area_ratio)}
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">Open space</div>
                    <div className="mt-1 text-lg font-semibold text-slate-900">
                      {formatNumber(metrics?.open_space_ratio)}
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">Peak load</div>
                    <div className="mt-1 text-lg font-semibold text-slate-900">
                      {formatNumber(energy?.peak_load, ' kW')}
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Resumo urbano</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                <div className="rounded-lg border border-slate-200 p-3">
                  <div>Project id: {cityModelResponse?.city_model?.project_id ?? 'n/a'}</div>
                  <div>Plots no modelo: {plotCount}</div>
                  <div>Buildings no modelo: {buildingCount}</div>
                  <div>Site area: {formatNumber(Number(cityModelResponse?.city_model?.geometry?.site_area ?? 0), ' m2')}</div>
                  <div>Energy demand: {formatNumber(energy?.energy_demand, ' kWh/ano')}</div>
                </div>
                {warnings.length ? (
                  <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-amber-900">
                    {warnings.map((warning) => (
                      <div key={warning}>{warning}</div>
                    ))}
                  </div>
                ) : (
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-slate-600">
                    Sem warnings no ultimo ciclo de simulacao.
                  </div>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Limites safe mode</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2 text-sm text-slate-600">
                <div>
                  O modulo Urban usa somente `GET /simulation/city-model`, `POST /simulation/urban-metrics` e `POST /simulation/energy-district`.
                </div>
                <div>
                  Walkability e multi-cenario continuam fora do contrato HTTP canonico; por isso nao foram expostos como fluxo falso neste sprint.
                </div>
                <div>
                  A conexao com federacao fica limitada ao `project_id` e ao contexto de revisao do projeto; ainda nao ha publish disciplinar proprio de Urban.
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </div>
  )
}
