import React from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'
import { getModulePresentation } from '@/app/modulePresentation'
import {
  systemAPI,
  type KernelConstraintSolveResponse,
  type KernelConstraintStatusResponse,
} from '@/api/system'
import { projectsAPI } from '@/api/projects'
import { Button, Card, CardContent, CardHeader, CardTitle, Input } from '@/components/ui'
import { useAppStore } from '@/state/appStore'
import { useSyncedProjectField } from './shared/projectSync'

interface KernelEditorModuleProps {
  mode: 'kernel' | 'editor'
}

export const KernelEditorModule: React.FC<KernelEditorModuleProps> = ({ mode }) => {
  useI18nTick() // re-render ao trocar idioma/país
  const currentProject = useAppStore((state) => state.currentProject)
  const presentation = React.useMemo(() => getModulePresentation(mode), [mode])
  const [projectId, setProjectId] = React.useState(currentProject?.id || '')
  const [projectName, setProjectName] = React.useState(currentProject?.name || '')
  const [constraints, setConstraints] = React.useState<KernelConstraintStatusResponse | null>(null)
  const [solveResult, setSolveResult] = React.useState<KernelConstraintSolveResponse | null>(null)
  const [families, setFamilies] = React.useState<Array<Record<string, unknown>>>([])
  const [elements, setElements] = React.useState<Array<Record<string, unknown>>>([])
  const [handles, setHandles] = React.useState<Array<Record<string, unknown>>>([])
  const [history, setHistory] = React.useState<Array<Record<string, unknown>>>([])
  const [historyState, setHistoryState] = React.useState<{ can_undo: boolean; can_redo: boolean; current_index: number }>({
    can_undo: false,
    can_redo: false,
    current_index: -1,
  })
  const [statusMessage, setStatusMessage] = React.useState(
    mode === 'kernel'
      ? t('aurion.kern_initial_kernel')
      : t('aurion.kern_initial_editor')
  )
  const [errorMessage, setErrorMessage] = React.useState('')
  const [loading, setLoading] = React.useState(false)

  useSyncedProjectField(currentProject?.id, setProjectId)
  useSyncedProjectField(currentProject?.name, setProjectName)

  const refresh = React.useCallback(async () => {
    setLoading(true)
    setErrorMessage('')

    const requests = [
      systemAPI.getEditorFamilies(),
      systemAPI.getEditorElements(),
      systemAPI.getEditorHandles(),
      systemAPI.getEditorHistory(),
    ] as const

    const [familiesResponse, elementsResponse, handlesResponse, historyResponse] = await Promise.all(requests)

    let projectLatestName = projectName
    if (projectId) {
      const latestResponse = await projectsAPI.getLatest(projectId)
      if (!latestResponse.error && latestResponse.data?.project?.name) {
        projectLatestName = String(latestResponse.data.project.name)
        setProjectName(projectLatestName)
      }

      const constraintsResponse = await systemAPI.getProjectConstraints(projectId)
      if (!constraintsResponse.error) {
        setConstraints(constraintsResponse.data ?? null)
      }
    } else {
      setConstraints(null)
    }

    setLoading(false)

    if (familiesResponse.error && elementsResponse.error && handlesResponse.error && historyResponse.error) {
      setErrorMessage(
        familiesResponse.error || elementsResponse.error || handlesResponse.error || historyResponse.error || t('aurion.kern_endpoints_unavailable_plain')
      )
      return
    }

    setFamilies(familiesResponse.data?.families ?? [])
    setElements(elementsResponse.data?.elements ?? [])
    setHandles(handlesResponse.data?.handles ?? [])
    setHistory(historyResponse.data?.history ?? [])
    setHistoryState({
      can_undo: Boolean(historyResponse.data?.can_undo),
      can_redo: Boolean(historyResponse.data?.can_redo),
      current_index: Number(historyResponse.data?.current_index ?? -1),
    })
    setStatusMessage(
      mode === 'kernel'
        ? t('aurion.kern_loaded_kernel_template', undefined, { target: projectLatestName || projectId || t('aurion.kern_current_workspace') })
        : t('aurion.kern_loaded_editor_template', undefined, { target: projectLatestName || projectId || t('aurion.kern_current_workspace') })
    )
  }, [mode, projectId, projectName])

  React.useEffect(() => {
    void refresh()
  }, [refresh])

  const handleSolveConstraints = async () => {
    if (!projectId) {
      setErrorMessage(t('aurion.kern_err_no_project'))
      return
    }
    setLoading(true)
    setErrorMessage('')
    const response = await systemAPI.solveProjectConstraints(projectId, {
      max_iterations: 64,
      tolerance: 0.000001,
    })
    setLoading(false)
    if (response.error) {
      setErrorMessage(response.error)
      return
    }
    setSolveResult(response.data ?? null)
    setStatusMessage(t('aurion.kern_solver_done'))
    void refresh()
  }

  const handleUndo = async () => {
    setLoading(true)
    setErrorMessage('')
    const response = await systemAPI.undoEditor()
    setLoading(false)
    if (response.error) {
      setErrorMessage(response.error)
      return
    }
    setStatusMessage(t('aurion.kern_undo_done'))
    void refresh()
  }

  const handleRedo = async () => {
    setLoading(true)
    setErrorMessage('')
    const response = await systemAPI.redoEditor()
    setLoading(false)
    if (response.error) {
      setErrorMessage(response.error)
      return
    }
    setStatusMessage(t('aurion.kern_redo_done'))
    void refresh()
  }

  const topFamilies = families.slice(0, 6)
  const topElements = elements.slice(0, 6)
  const topHistory = history.slice(-6).reverse()

  return (
    <div className="h-full overflow-auto bg-slate-50 p-5">
      <div className="mx-auto flex max-w-7xl flex-col gap-4">
        <header className="rounded-2xl border border-slate-200 bg-white p-5">
          <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
            <div>
              <div className="text-xs font-medium uppercase tracking-[0.18em] text-slate-500">
                {t('aurion.core_canonical_platform')}
              </div>
              <h2 className="mt-2 text-2xl font-semibold text-slate-950">
                {presentation.publicName}
              </h2>
              <p className="mt-2 max-w-3xl text-sm text-slate-600">{presentation.description}</p>
              <p className="mt-2 max-w-3xl text-sm text-slate-500">
                {mode === 'kernel'
                  ? t('aurion.kern_focus_kernel')
                  : t('aurion.kern_focus_editor')}
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <div className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2">
                <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.tree_families')}</div>
                <div className="text-sm font-semibold text-slate-900">{families.length}</div>
              </div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2">
                <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.kern_elements')}</div>
                <div className="text-sm font-semibold text-slate-900">{elements.length}</div>
              </div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2">
                <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.kern_history')}</div>
                <div className="text-sm font-semibold text-slate-900">{history.length}</div>
              </div>
            </div>
          </div>
        </header>

        <div className="grid gap-4 xl:grid-cols-[minmax(0,1.2fr)_minmax(320px,420px)]">
          <div className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle>{t('aurion.kern_project_integrity')}</CardTitle>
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
                  <Button type="button" onClick={() => void refresh()} disabled={loading}>
                    {loading ? t('aurion.cat_updating') : t('aurion.kern_update_signals')}
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => void handleSolveConstraints()}
                    disabled={!projectId || loading}
                  >
                    {t('aurion.kern_run_solver')}
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => void handleUndo()}
                    disabled={!historyState.can_undo || loading}
                  >
                    {t('aurion.kern_undo')}
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => void handleRedo()}
                    disabled={!historyState.can_redo || loading}
                  >
                    {t('aurion.kern_redo')}
                  </Button>
                </div>
                <p className="text-sm text-slate-600">{statusMessage}</p>
                {errorMessage ? <p className="text-sm text-rose-700">{errorMessage}</p> : null}
                <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                    <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('app.project')}</div>
                    <div className="mt-1 text-sm font-semibold text-slate-900">{projectName || 'n/a'}</div>
                  </div>
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                    <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.kern_solver')}</div>
                    <div className="mt-1 text-sm font-semibold text-slate-900">
                      {String(constraints?.solver_status || solveResult?.status || 'idle')}
                    </div>
                  </div>
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                    <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.props_constraints')}</div>
                    <div className="mt-1 text-sm font-semibold text-slate-900">
                      {Number(constraints?.constraints_active ?? 0)}
                    </div>
                  </div>
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                    <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.kern_violations')}</div>
                    <div className="mt-1 text-sm font-semibold text-slate-900">
                      {Number(constraints?.violations ?? 0)}
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>{mode === 'kernel' ? t('aurion.kern_families_params_plain') : t('aurion.kern_elements_handles')}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {mode === 'kernel' ? (
                  topFamilies.length ? (
                    topFamilies.map((family) => (
                      <div key={String(family.family_id || Math.random())} className="rounded-xl border border-slate-200 bg-white p-3">
                        <div className="flex flex-wrap items-start justify-between gap-2">
                          <div>
                            <div className="font-medium text-slate-900">{String(family.name || family.family_id || t('aurion.kern_family_lower'))}</div>
                            <div className="mt-1 text-xs text-slate-500">
                              {String(family.category || t('aurion.kern_category_na'))} | {String(family.discipline || t('aurion.kern_discipline_na'))}
                            </div>
                          </div>
                          <span className="rounded-full border border-slate-200 bg-slate-100 px-2 py-1 text-[11px] text-slate-700">
                            {String(family.element_type || t('aurion.kern_type_na'))}
                          </span>
                        </div>
                        <div className="mt-2 text-xs text-slate-500">
                          {t('aurion.kern_parameters_template', undefined, { count: Object.keys((family.parameters as Record<string, unknown>) || {}).length })}
                        </div>
                      </div>
                    ))
                  ) : (
                    <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-sm text-slate-600">
                      {t('aurion.kern_no_family')}
                    </div>
                  )
                ) : topElements.length ? (
                  topElements.map((element) => (
                    <div key={String(element.instance_id || Math.random())} className="rounded-xl border border-slate-200 bg-white p-3">
                      <div className="font-medium text-slate-900">{String(element.name || element.instance_id || t('aurion.disc_element_lower'))}</div>
                      <div className="mt-1 text-xs text-slate-500">
                        {String(element.category || t('aurion.kern_category_na'))} | family {String(element.family_id || 'n/a')}
                      </div>
                      <div className="mt-2 text-xs text-slate-500">
                        {t('aurion.kern_parameters_placement_template', undefined, { params: Object.keys((element.parameters as Record<string, unknown>) || {}).length, placement: Object.keys((element.placement as Record<string, unknown>) || {}).length })}
                      </div>
                    </div>
                  ))
                ) : (
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-sm text-slate-600">
                    {t('aurion.kern_no_element')}
                  </div>
                )}

                {mode === 'editor' ? (
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
                    {t('aurion.kern_handles_template', undefined, { count: handles.length, undo: String(historyState.can_undo), redo: String(historyState.can_redo) })}
                  </div>
                ) : null}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>{mode === 'kernel' ? t('aurion.kern_propagation_solver_plain') : t('aurion.kern_history_title_plain')}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {topHistory.length ? (
                  topHistory.map((entry, index) => (
                    <div key={`${String(entry.command_id || index)}_${index}`} className="rounded-xl border border-slate-200 bg-white p-3">
                      <div className="font-mono text-xs text-slate-900">
                        {String(entry.command_id || `cmd_${index}`)}
                      </div>
                      <div className="mt-1 text-sm text-slate-700">
                        {String(entry.command_type || entry.type || t('aurion.kern_command_lower'))}
                      </div>
                      <div className="mt-1 text-xs text-slate-500">
                        {JSON.stringify(entry).slice(0, 180)}
                      </div>
                    </div>
                  ))
                ) : (
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-sm text-slate-600">
                    {t('aurion.kern_history_empty')}
                  </div>
                )}
                {solveResult ? (
                  <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-800">
                    {t('aurion.kern_last_solve_template', undefined, { status: String(solveResult.status || 'n/a'), iterations: String(solveResult.iterations || 'n/a'), resolved: String(solveResult.violations_resolved || 'n/a') })}
                  </div>
                ) : null}
              </CardContent>
            </Card>
          </div>

          <div className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle>{t('aurion.kern_product_confidence_plain')}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm text-slate-600">
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                  {mode === 'kernel'
                    ? t('aurion.kern_confidence_kernel')
                    : t('aurion.kern_confidence_editor')}
                </div>
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                  {t('aurion.kern_no_fake_note')}
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </div>
  )
}
