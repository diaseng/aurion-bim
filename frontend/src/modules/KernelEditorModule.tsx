import React from 'react'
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
      ? 'Kernel BIM consolidado com constraints, families e estado parametrico real.'
      : 'Editor consolidado com elementos, handles e historico de comandos real.'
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
        familiesResponse.error || elementsResponse.error || handlesResponse.error || historyResponse.error || 'Endpoints indisponiveis.'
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
        ? `Kernel BIM carregado para ${projectLatestName || projectId || 'workspace atual'} com constraints e families reais.`
        : `Editor carregado para ${projectLatestName || projectId || 'workspace atual'} com handles e historico reais.`
    )
  }, [mode, projectId, projectName])

  React.useEffect(() => {
    void refresh()
  }, [refresh])

  const handleSolveConstraints = async () => {
    if (!projectId) {
      setErrorMessage('Informe um project_id antes de rodar o solver.')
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
    setStatusMessage('Solver disparado pelo contrato canonico do Kernel BIM.')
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
    setStatusMessage('Undo realizado com o contrato do editor.')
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
    setStatusMessage('Redo realizado com o contrato do editor.')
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
                Plataforma Canonica
              </div>
              <h2 className="mt-2 text-2xl font-semibold text-slate-950">
                {presentation.publicName}
              </h2>
              <p className="mt-2 max-w-3xl text-sm text-slate-600">{presentation.description}</p>
              <p className="mt-2 max-w-3xl text-sm text-slate-500">
                {mode === 'kernel'
                  ? 'O foco aqui e consistencia parametrica, propagacao de constraints e integridade das familias.'
                  : 'O foco aqui e previsibilidade de interacao, snapping/handles e confianca em undo/redo.'}
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <div className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2">
                <div className="text-[11px] uppercase tracking-wide text-slate-500">Families</div>
                <div className="text-sm font-semibold text-slate-900">{families.length}</div>
              </div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2">
                <div className="text-[11px] uppercase tracking-wide text-slate-500">Elements</div>
                <div className="text-sm font-semibold text-slate-900">{elements.length}</div>
              </div>
              <div className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2">
                <div className="text-[11px] uppercase tracking-wide text-slate-500">History</div>
                <div className="text-sm font-semibold text-slate-900">{history.length}</div>
              </div>
            </div>
          </div>
        </header>

        <div className="grid gap-4 xl:grid-cols-[minmax(0,1.2fr)_minmax(320px,420px)]">
          <div className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle>Projeto e Integridade</CardTitle>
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
                    {loading ? 'Atualizando...' : 'Atualizar sinais'}
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => void handleSolveConstraints()}
                    disabled={!projectId || loading}
                  >
                    Rodar solver
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => void handleUndo()}
                    disabled={!historyState.can_undo || loading}
                  >
                    Undo
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => void handleRedo()}
                    disabled={!historyState.can_redo || loading}
                  >
                    Redo
                  </Button>
                </div>
                <p className="text-sm text-slate-600">{statusMessage}</p>
                {errorMessage ? <p className="text-sm text-rose-700">{errorMessage}</p> : null}
                <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                    <div className="text-[11px] uppercase tracking-wide text-slate-500">Projeto</div>
                    <div className="mt-1 text-sm font-semibold text-slate-900">{projectName || 'n/a'}</div>
                  </div>
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                    <div className="text-[11px] uppercase tracking-wide text-slate-500">Solver</div>
                    <div className="mt-1 text-sm font-semibold text-slate-900">
                      {String(constraints?.solver_status || solveResult?.status || 'idle')}
                    </div>
                  </div>
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                    <div className="text-[11px] uppercase tracking-wide text-slate-500">Constraints</div>
                    <div className="mt-1 text-sm font-semibold text-slate-900">
                      {Number(constraints?.constraints_active ?? 0)}
                    </div>
                  </div>
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                    <div className="text-[11px] uppercase tracking-wide text-slate-500">Violations</div>
                    <div className="mt-1 text-sm font-semibold text-slate-900">
                      {Number(constraints?.violations ?? 0)}
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>{mode === 'kernel' ? 'Families e Parametros' : 'Elementos e Handles'}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {mode === 'kernel' ? (
                  topFamilies.length ? (
                    topFamilies.map((family) => (
                      <div key={String(family.family_id || Math.random())} className="rounded-xl border border-slate-200 bg-white p-3">
                        <div className="flex flex-wrap items-start justify-between gap-2">
                          <div>
                            <div className="font-medium text-slate-900">{String(family.name || family.family_id || 'family')}</div>
                            <div className="mt-1 text-xs text-slate-500">
                              {String(family.category || 'categoria n/a')} | {String(family.discipline || 'disciplina n/a')}
                            </div>
                          </div>
                          <span className="rounded-full border border-slate-200 bg-slate-100 px-2 py-1 text-[11px] text-slate-700">
                            {String(family.element_type || 'type n/a')}
                          </span>
                        </div>
                        <div className="mt-2 text-xs text-slate-500">
                          Parametros: {Object.keys((family.parameters as Record<string, unknown>) || {}).length}
                        </div>
                      </div>
                    ))
                  ) : (
                    <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-sm text-slate-600">
                      Nenhuma family materializada neste ambiente.
                    </div>
                  )
                ) : topElements.length ? (
                  topElements.map((element) => (
                    <div key={String(element.instance_id || Math.random())} className="rounded-xl border border-slate-200 bg-white p-3">
                      <div className="font-medium text-slate-900">{String(element.name || element.instance_id || 'elemento')}</div>
                      <div className="mt-1 text-xs text-slate-500">
                        {String(element.category || 'categoria n/a')} | family {String(element.family_id || 'n/a')}
                      </div>
                      <div className="mt-2 text-xs text-slate-500">
                        Parametros: {Object.keys((element.parameters as Record<string, unknown>) || {}).length} | placement{' '}
                        {Object.keys((element.placement as Record<string, unknown>) || {}).length}
                      </div>
                    </div>
                  ))
                ) : (
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-sm text-slate-600">
                    Nenhum elemento de editor materializado neste ambiente.
                  </div>
                )}

                {mode === 'editor' ? (
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
                    Handles visiveis por contrato: {handles.length}. Undo={String(historyState.can_undo)} | Redo={String(historyState.can_redo)}.
                  </div>
                ) : null}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>{mode === 'kernel' ? 'Propagacao e Solver' : 'Historico de Edicao'}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {topHistory.length ? (
                  topHistory.map((entry, index) => (
                    <div key={`${String(entry.command_id || index)}_${index}`} className="rounded-xl border border-slate-200 bg-white p-3">
                      <div className="font-mono text-xs text-slate-900">
                        {String(entry.command_id || `cmd_${index}`)}
                      </div>
                      <div className="mt-1 text-sm text-slate-700">
                        {String(entry.command_type || entry.type || 'command')}
                      </div>
                      <div className="mt-1 text-xs text-slate-500">
                        {JSON.stringify(entry).slice(0, 180)}
                      </div>
                    </div>
                  ))
                ) : (
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-sm text-slate-600">
                    Historico ainda vazio. O modulo continua ligado aos contratos reais de undo/redo.
                  </div>
                )}
                {solveResult ? (
                  <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-800">
                    Ultimo solve: {String(solveResult.status || 'n/a')} | iterations {String(solveResult.iterations || 'n/a')} | resolved {String(solveResult.violations_resolved || 'n/a')}
                  </div>
                ) : null}
              </CardContent>
            </Card>
          </div>

          <div className="space-y-4">
            <Card>
              <CardHeader>
                <CardTitle>Confianca de Produto</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm text-slate-600">
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                  {mode === 'kernel'
                    ? 'Kernel BIM agora mostra solver, integridade de families e volume parametrico real em vez de permanecer invisivel na plataforma.'
                    : 'Editor agora mostra historico, undo/redo e handles reais, reduzindo a sensacao de comportamento experimental.'}
                </div>
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-3">
                  Quando o backend nao retorna dados, o modulo informa isso explicitamente sem criar simulacoes artificiais de estado.
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </div>
  )
}
