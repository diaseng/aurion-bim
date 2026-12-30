import React from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'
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
  useI18nTick() // re-render ao trocar idioma/país
  const currentProject = useAppStore((state) => state.currentProject)
  const [projectId, setProjectId] = React.useState(currentProject?.id || '')
  const [cityModelResponse, setCityModelResponse] = React.useState<UrbanCityModelResponse | null>(null)
  const [metrics, setMetrics] = React.useState<UrbanMetricsResponse | null>(null)
  const [energy, setEnergy] = React.useState<UrbanEnergyDistrictResponse | null>(null)
  const [latestRevision, setLatestRevision] = React.useState<RevisionSummary | null>(null)
  const [projectSummary, setProjectSummary] = React.useState<Record<string, unknown> | null>(null)
  const [busyAction, setBusyAction] = React.useState<BusyAction>('')
  const [statusMessage, setStatusMessage] = React.useState(
    t('aurion.urb_initial_status')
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
      setErrorMessage(t('aurion.urb_err_no_project'))
      return
    }

    setBusyAction('city-model')
    setErrorMessage('')
    const response = await urbanAPI.getCityModel(projectId)
    setBusyAction('')

    if (response.error || !response.data) {
      setErrorMessage(response.error || t('aurion.urb_err_city_model'))
      return
    }

    startTransition(() => {
      setCityModelResponse(response.data ?? null)
      setMetrics(null)
      setEnergy(null)
    })
    await refreshProjectContext()
    setStatusMessage(t('aurion.urb_city_loaded'))
  }

  const handleComputeMetrics = async () => {
    if (!projectId || !cityModelResponse?.city_model) {
      setErrorMessage(t('aurion.urb_err_metrics_first'))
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
      setErrorMessage(response.error || t('aurion.urb_err_metrics'))
      return
    }
    setMetrics(response.data)
    setStatusMessage(t('aurion.urb_metrics_done'))
  }

  const handleComputeEnergy = async () => {
    if (!projectId || !cityModelResponse?.city_model) {
      setErrorMessage(t('aurion.urb_err_energy_first'))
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
      setErrorMessage(response.error || t('aurion.urb_err_energy'))
      return
    }
    setEnergy(response.data)
    setStatusMessage(t('aurion.urb_energy_done'))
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
              {t('aurion.urb_header_desc')}
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.urb_plots')}</div>
              <div className="text-sm font-semibold text-slate-900">{plotCount}</div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.urb_buildings')}</div>
              <div className="text-sm font-semibold text-slate-900">{buildingCount}</div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.props_revision')}</div>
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
                <CardTitle>{t('aurion.urb_project_city_title')}</CardTitle>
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
                    {busyAction === 'city-model' ? t('aurion.urb_generating') : t('aurion.urb_generate_city')}
                  </Button>
                  <Button type="button" variant="outline" onClick={() => void refreshProjectContext()} disabled={!projectId || busyAction === 'project'}>
                    {busyAction === 'project' ? t('aurion.cat_updating') : t('aurion.urb_update_project')}
                  </Button>
                </div>
                <p className="text-sm text-slate-600">{statusMessage}</p>
                {errorMessage ? <p className="text-sm text-rose-700">{errorMessage}</p> : null}
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
                  <div>{t('aurion.urb_current_project_template', undefined, { project: projectId || t('aurion.urb_not_informed_plain') })}</div>
                  <div>{t('aurion.urb_name_template', undefined, { name: String(projectSummary?.name || currentProject?.name || 'n/a') })}</div>
                  <div>{t('aurion.urb_status_template', undefined, { status: String(projectSummary?.status || 'n/a') })}</div>
                  <div>{t('aurion.urb_last_revision_template', undefined, { revision: latestRevision?.revision_id ?? 'n/a' })}</div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>{t('aurion.urb_analyses_title_plain')}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex flex-wrap gap-2">
                  <Button type="button" variant="outline" onClick={() => void handleComputeMetrics()} disabled={!cityModelResponse || busyAction === 'metrics'}>
                    {busyAction === 'metrics' ? t('aurion.urb_calculating') : t('aurion.urb_calc_metrics_plain')}
                  </Button>
                  <Button type="button" variant="outline" onClick={() => void handleComputeEnergy()} disabled={!cityModelResponse || busyAction === 'energy'}>
                    {busyAction === 'energy' ? t('aurion.urb_calculating') : t('aurion.urb_calc_energy')}
                  </Button>
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">{t('aurion.urb_density')}</div>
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
                    <div className="text-xs uppercase tracking-wide text-slate-500">{t('aurion.urb_open_space')}</div>
                    <div className="mt-1 text-lg font-semibold text-slate-900">
                      {formatNumber(metrics?.open_space_ratio)}
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">{t('aurion.urb_peak_load')}</div>
                    <div className="mt-1 text-lg font-semibold text-slate-900">
                      {formatNumber(energy?.peak_load, ' kW')}
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>{t('aurion.urb_summary_title')}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                <div className="rounded-lg border border-slate-200 p-3">
                  <div>{t('aurion.urb_project_id_template', undefined, { project: cityModelResponse?.city_model?.project_id ?? 'n/a' })}</div>
                  <div>{t('aurion.urb_plots_model_template', undefined, { count: plotCount })}</div>
                  <div>{t('aurion.urb_buildings_model_template', undefined, { count: buildingCount })}</div>
                  <div>{t('aurion.urb_site_area_template', undefined, { area: formatNumber(Number(cityModelResponse?.city_model?.geometry?.site_area ?? 0), ' m2') })}</div>
                  <div>{t('aurion.urb_energy_demand_template', undefined, { demand: formatNumber(energy?.energy_demand, t('aurion.urb_kwh_year_suffix')) })}</div>
                </div>
                {warnings.length ? (
                  <div className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-amber-900">
                    {warnings.map((warning) => (
                      <div key={warning}>{warning}</div>
                    ))}
                  </div>
                ) : (
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-slate-600">
                    {t('aurion.urb_no_warnings')}
                  </div>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>{t('aurion.urb_safe_mode_title')}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2 text-sm text-slate-600">
                <div>
                  {t('aurion.urb_safe_routes')}
                </div>
                <div>
                  {t('aurion.urb_safe_walkability')}
                </div>
                <div>
                  {t('aurion.urb_safe_federation')}
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </div>
  )
}
