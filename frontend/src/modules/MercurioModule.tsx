import React from 'react'
import { BIMViewer } from '@/components/viewer'
import { projectsAPI } from '@/api/projects'
import { Button, Card, CardContent, CardHeader, CardTitle, Input } from '@/components/ui'
import { mercurioAPI, type IFCExportResult } from '@/api/mercurio'
import { useAppStore } from '@/state/appStore'
import { useRuntimeFeedbackStore } from '@/state/runtimeFeedbackStore'
import type { FederationSurface, IFCImportManifest, IFCImportResponse, RevisionSummary } from '@/types'
import { FederationVisibilityPanel } from './shared/FederationVisibilityPanel'
import { assetElement, boxElement } from './shared/scenePrimitives'
import { buildFederationViewerScene } from './shared/federationScene'
import { useSyncedProjectField } from './shared/projectSync'
import {
  WorkspaceStatePanel,
  classifyWorkspaceError,
  isProductSurfaceTechnicalErrorMessage,
} from './shared/WorkspaceStatePanel'
import { buildVestaProxyScene, fetchVestaSceneSnapshot, type VestaSceneSnapshot } from './shared/vestaScene'

type BusyAction =
  | ''
  | 'import'
  | 'convert'
  | 'open'
  | 'revision'
  | 'publish'
  | 'load'
  | 'export'
  | 'status'

function formatDate(value?: string | null): string {
  if (!value) {
    return 'n/a'
  }
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString('pt-BR')
}

function buildManifestPreview(manifest?: IFCImportManifest | null) {
  if (!manifest) {
    return { elements: [], totalElements: 0 }
  }

  if (manifest.convert_status === 'done' && manifest.glb_public_url) {
    return {
      elements: [
        assetElement(
          `glb_${manifest.import_id}`,
          'ifc-glb',
          manifest.glb_public_url,
          [0, 0, 0],
          [1, 1, 1],
          0,
          { import_id: manifest.import_id, filename: manifest.filename }
        ),
      ],
      totalElements: 1,
    }
  }

  const counts = manifest.entities_count
  const elements = []
  let cursor = 0

  for (let index = 0; index < Math.max(1, Math.min(12, counts.IfcWall || 0)); index += 1) {
    elements.push(
      boxElement(`wall_${index}`, 'wall', [cursor, 0, 1.4], [3, 0.15, 2.8], 0, {
        import_id: manifest.import_id,
      })
    )
    cursor += 3.4
  }

  for (let index = 0; index < Math.max(1, Math.min(6, counts.IfcSlab || 0)); index += 1) {
    elements.push(boxElement(`slab_${index}`, 'slab', [index * 1.5, 4, 0.06], [4, 3, 0.12]))
  }

  for (let index = 0; index < Math.max(1, Math.min(6, counts.IfcDoor || 0)); index += 1) {
    elements.push(boxElement(`door_${index}`, 'door', [index * 1.3, -2, 1.05], [0.9, 0.08, 2.1]))
  }

  for (let index = 0; index < Math.max(1, Math.min(6, counts.IfcWindow || 0)); index += 1) {
    elements.push(boxElement(`window_${index}`, 'window', [index * 1.5, 2, 1.5], [1.2, 0.08, 1.0]))
  }

  return {
    elements,
    totalElements: elements.length,
  }
}

export const MercurioModule: React.FC = () => {
  const currentProject = useAppStore((state) => state.currentProject)
  const setProject = useAppStore((state) => state.setProject)
  const [selectedFile, setSelectedFile] = React.useState<File | null>(null)
  const [projectId, setProjectId] = React.useState(currentProject?.id || '')
  const [importResponse, setImportResponse] = React.useState<IFCImportResponse | null>(null)
  const [manifest, setManifest] = React.useState<IFCImportManifest | null>(null)
  const [vestaScene, setVestaScene] = React.useState<VestaSceneSnapshot | null>(null)
  const [federation, setFederation] = React.useState<FederationSurface | null>(null)
  const [revisionHistory, setRevisionHistory] = React.useState<RevisionSummary[]>([])
  const [viewerMode, setViewerMode] = React.useState<'preview' | 'federation'>('preview')
  const [disciplineFilter, setDisciplineFilter] = React.useState('all')
  const [converterStatus, setConverterStatus] = React.useState<any | null>(null)
  const [projectFeedback, setProjectFeedback] = React.useState<Record<string, any>>({})
  const [busyAction, setBusyAction] = React.useState<BusyAction>('')
  const [statusMessage, setStatusMessage] = React.useState('Selecione um IFC, DWG, DXF, DWF, SKP ou RVT para iniciar o fluxo Mercurio.')
  const [errorMessage, setErrorMessage] = React.useState('')
  const [, startTransition] = React.useTransition()
  const pushLog = useRuntimeFeedbackStore((state) => state.pushLog)
  const hiddenTechnicalIssueRef = React.useRef<string | null>(null)

  useSyncedProjectField(currentProject?.id, setProjectId)

  const viewerScene = React.useMemo(() => {
    if (viewerMode === 'federation' && federation) {
      return buildFederationViewerScene(federation, disciplineFilter)
    }
    if (vestaScene) {
      return buildVestaProxyScene(vestaScene)
    }
    return buildManifestPreview(manifest)
  }, [disciplineFilter, federation, manifest, vestaScene, viewerMode])

  const deferredViewerScene = React.useDeferredValue(viewerScene)

  const loadConverterStatus = React.useCallback(async () => {
    setBusyAction('status')
    const response = await mercurioAPI.getConverterStatus()
    setBusyAction('')
    if (response.error) {
      setErrorMessage(response.error)
      return
    }
    setConverterStatus(response.data ?? null)
  }, [])

  React.useEffect(() => {
    void loadConverterStatus()
  }, [loadConverterStatus])

  const refreshProjectSurface = React.useCallback(async () => {
    if (!projectId) {
      setFederation(null)
      setRevisionHistory([])
      return
    }

    const revisionsResponse = await projectsAPI.listRevisions(projectId)
    if (revisionsResponse.error) {
      return
    }

    const revisions = revisionsResponse.data ?? []
    setRevisionHistory(revisions)
    const latestRevisionId = revisions.at(-1)?.revision_id || ''
    if (latestRevisionId && currentProject?.id === projectId && currentProject.revisionId !== latestRevisionId) {
      setProject({
        ...currentProject,
        revisionId: latestRevisionId,
      })
    }
    if (!revisions.length) {
      setFederation(null)
      return
    }

    const federationResponse = await projectsAPI.getFederation(projectId)
    if (!federationResponse.error) {
      setFederation(federationResponse.data ?? null)
      const revisionId = federationResponse.data?.revision_id || ''
      if (revisionId && currentProject?.id === projectId && currentProject.revisionId !== revisionId) {
        setProject({
          ...currentProject,
          revisionId,
        })
      }
    }
  }, [currentProject, projectId, setProject])

  React.useEffect(() => {
    void refreshProjectSurface()
  }, [refreshProjectSurface])

  const workspaceState = React.useMemo(() => {
    if (!projectId) {
      return {
        kind: 'needs_publish_revision' as const,
        title: 'Mercurio precisa de um projeto conectado',
        detail: 'Informe ou crie um project_id real antes de importar, federar ou exportar IFC.',
        actions: [{ label: 'Atualizar contexto', onClick: () => void refreshProjectSurface(), variant: 'outline' as const }],
      }
    }

    if (errorMessage) {
      return classifyWorkspaceError('Mercurio', errorMessage)
    }

    if (!revisionHistory.length) {
      return {
        kind: 'needs_publish_revision' as const,
        title: 'Mercurio ainda nao encontrou revisoes publicadas',
        detail: 'Importe o modelo, abra no viewer e execute publish manual para liberar federacao e exportacao.',
        actions: [{ label: 'Atualizar revisoes', onClick: () => void refreshProjectSurface(), variant: 'outline' as const }],
      }
    }

    return null
  }, [errorMessage, projectId, refreshProjectSurface, revisionHistory.length])
  const hiddenTechnicalIssue = isProductSurfaceTechnicalErrorMessage(errorMessage)
  const visibleWorkspaceState = hiddenTechnicalIssue ? null : workspaceState

  React.useEffect(() => {
    if (!hiddenTechnicalIssue || !errorMessage) {
      hiddenTechnicalIssueRef.current = null
      return
    }
    if (hiddenTechnicalIssueRef.current === errorMessage) {
      return
    }
    hiddenTechnicalIssueRef.current = errorMessage
    pushLog({
      source: 'Mercurio debug',
      level: 'warning',
      message: errorMessage,
    })
  }, [errorMessage, hiddenTechnicalIssue, pushLog])

  const handleImport = async () => {
    if (!selectedFile) {
      setErrorMessage('Escolha um arquivo antes de importar.')
      return
    }

    setBusyAction('import')
    setErrorMessage('')

    const response = await mercurioAPI.importFile(selectedFile)
    setBusyAction('')
    if (response.error || !response.data) {
      setErrorMessage(response.error || 'Falha ao importar arquivo.')
      return
    }

    setImportResponse(response.data)
    setManifest(response.data.manifest ?? null)
    setVestaScene(null)
    setProjectFeedback({})
    const readiness = String(response.data.manifest?.editing_readiness?.status || 'ready')
    const formatLabel = String(response.data.manifest?.source_format || selectedFile.name.split('.').pop() || 'arquivo').toUpperCase()
    setStatusMessage(`${formatLabel} importado com sucesso: ${response.data.filename}. Prontidao de edicao: ${readiness}.`)
    await loadConverterStatus()
  }

  const handleConvert = async () => {
    if (!manifest?.ifc_path || !manifest?.glb_path) {
      setErrorMessage('O manifest do import nao contem os caminhos necessarios para a conversao.')
      return
    }

    setBusyAction('convert')
    setErrorMessage('')
    const response = await mercurioAPI.convertToGLB(manifest.ifc_path, manifest.glb_path, {
      import_id: manifest.import_id,
    })
    setBusyAction('')

    if (response.error || !response.data) {
      setErrorMessage(response.error || 'Falha ao gerar GLB.')
      return
    }

    setManifest(response.data.manifest)
    setViewerMode('preview')
    setStatusMessage(`GLB proxy gerado em ${response.data.dst_path}.`)
    await loadConverterStatus()
  }

  const handleOpenInViewer = async () => {
    if (!manifest?.import_id) {
      setErrorMessage('Importe um IFC antes de abrir no viewer.')
      return
    }

    setBusyAction('open')
    setErrorMessage('')
    const sourceFormat = String(manifest.source_format || 'ifc').toLowerCase()
    const response =
      sourceFormat === 'ifc'
        ? await mercurioAPI.openImportedModel(manifest.import_id, projectId || undefined)
        : await mercurioAPI.openReferenceImport(manifest.import_id, projectId || undefined)
    if (response.error) {
      setBusyAction('')
      setErrorMessage(response.error)
      return
    }

    try {
      const snapshot = await fetchVestaSceneSnapshot()
      startTransition(() => {
        setVestaScene(snapshot)
        setProjectFeedback((current) => ({ ...current, open: response.data }))
      })
      setViewerMode('preview')
      const editingStatus = String(response.data?.editing_summary?.status || 'ready')
      if (sourceFormat === 'ifc') {
        setStatusMessage(`IFC convertido em proxies Vesta e carregado no viewer. Estado da ponte: ${editingStatus}.`)
      } else {
        setStatusMessage(`${sourceFormat.toUpperCase()} carregado como referencia persistente para desenhar por cima no Vesta. Estado da ponte: ${editingStatus}.`)
      }
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : 'Falha ao carregar cena Vesta.')
    } finally {
      setBusyAction('')
    }
  }

  const runProjectAction = async (
    action: Exclude<BusyAction, '' | 'import' | 'convert' | 'open' | 'status'>,
    task: () => Promise<any>,
    successMessage: string
  ) => {
    if (!projectId) {
      setErrorMessage('Informe um project_id para usar revisoes, publish/load e export IFC.')
      return
    }

    setBusyAction(action)
    setErrorMessage('')
    const response = await task()
    setBusyAction('')

    if (response.error) {
      setErrorMessage(response.error)
      return
    }

    setProjectFeedback((current) => ({ ...current, [action]: response.data }))
    const revisionId = String(response.data?.revision_id || '')
    if (revisionId && currentProject?.id === projectId) {
      setProject({
        ...currentProject,
        revisionId,
      })
    }
    await refreshProjectSurface()
    if (action === 'publish') {
      setViewerMode('federation')
    }
    setStatusMessage(successMessage)
  }

  const latestImports = converterStatus?.imports?.slice(0, 5) ?? []
  const counts = manifest?.entities_count
  const exportFeedback = projectFeedback.export as IFCExportResult | undefined
  const editableEntities = manifest?.editable_entities ?? []
  const drawingBaseEntities = manifest?.drawing_base_entities ?? []
  const readonlyEntities = manifest?.readonly_entities ?? []
  const normalizedPipeline = manifest?.normalized_pipeline ?? []
  const editingReadiness = manifest?.editing_readiness ?? {}
  const mercurioHero = React.useMemo(() => {
    if (!manifest) {
      return {
        title: 'Importar modelo',
        detail: 'Comece pelo arquivo real e traga o beneficio visual do preview antes de entrar em publish, export ou federacao.',
        label: busyAction === 'import' ? 'Importando...' : 'Importar arquivo',
        onClick: handleImport,
        disabled: !selectedFile || busyAction === 'import',
        outcome: 'Preview inicial no viewer',
      }
    }

    if (!vestaScene && viewerMode !== 'federation') {
      return {
        title: 'Abrir preview no viewer',
        detail: 'Mostre a referencia ou o proxy do modelo cedo, para que Mercurio pareca parte do mesmo workstation do authoring.',
        label: busyAction === 'open' ? 'Abrindo...' : 'Abrir no viewer',
        onClick: handleOpenInViewer,
        disabled: busyAction === 'open',
        outcome: 'Preview federavel antes do publish',
      }
    }

    if (projectId && !revisionHistory.length) {
      return {
        title: 'Publicar revisao federada',
        detail: 'Feche o trilho seguro de interoperabilidade publicando a revisao antes da federacao e do export IFC.',
        label: busyAction === 'publish' ? 'Publicando...' : 'Publish Mercurio',
        onClick: () => {
          void runProjectAction(
            'publish',
            () => mercurioAPI.publishProject(projectId),
            'Publish Mercurio concluido. A federacao segue baseada em revisoes publicadas, nao em sync live.'
          )
        },
        disabled: !projectId || busyAction === 'publish',
        outcome: 'Federacao e handoff prontos para leitura',
      }
    }

    if (viewerMode !== 'federation' && federation) {
      return {
        title: 'Abrir federacao',
        detail: 'Mude do preview para a leitura federada assim que o projeto tiver contexto suficiente para coordination e compliance.',
        label: 'Ver federacao',
        onClick: () => {
          setViewerMode('federation')
          void refreshProjectSurface()
        },
        disabled: !projectId,
        outcome: 'Leitura integrada do modelo publicado',
      }
    }

    return {
      title: 'Exportar handoff',
      detail: 'Feche o fluxo interoperavel com export IFC explicito, sem live-sync oculto e sem mascarar readiness.',
      label: busyAction === 'export' ? 'Exportando...' : 'Export IFC',
      onClick: () => {
        if (!projectId) {
          setErrorMessage('Informe um project_id para usar revisoes, publish/load e export IFC.')
          return
        }
        void runProjectAction(
          'export',
          () => mercurioAPI.exportProjectIFC(projectId),
          'Export IFC solicitado com sucesso para o workflow manual de federacao/handoff.'
        )
      },
      disabled: !projectId || busyAction === 'export',
      outcome: 'IFC e provenance prontos para handoff',
    }
  }, [
    busyAction,
    federation,
    handleImport,
    handleOpenInViewer,
    manifest,
    projectId,
    refreshProjectSurface,
    revisionHistory.length,
    runProjectAction,
    selectedFile,
    viewerMode,
    vestaScene,
  ])
  const mercurioCanvasHud = React.useMemo(
    () => ({
      title: 'Mercurio visual',
      currentTool: mercurioHero.title,
      interactionState: busyAction || 'idle',
      instructions: [
        mercurioHero.detail,
        federation
          ? 'Use preview e federacao como etapas do mesmo trilho operacional.'
          : 'Leve o modelo ao viewer antes de entrar em publish, load ou export.',
      ],
      snapState: manifest ? `import: ${String(manifest.source_format || 'ifc').toUpperCase()}` : 'import: pendente',
      gridState: `${viewerMode === 'federation' ? 'federacao ativa' : 'preview ativo'} | revisoes ${revisionHistory.length}`,
      badges: [
        projectId ? `Projeto ${projectId}` : 'Projeto local',
        manifest ? `Import ${manifest.import_id}` : 'Sem import',
        federation ? 'Federacao pronta' : 'Federacao pendente',
        converterStatus?.converter_available ? 'Conversor ok' : 'Conversor indisponivel',
      ],
    }),
    [
      busyAction,
      converterStatus?.converter_available,
      federation,
      manifest,
      mercurioHero.detail,
      mercurioHero.title,
      projectId,
      revisionHistory.length,
      viewerMode,
    ]
  )

  return (
    <div className="h-full bg-slate-50">
      <div className="grid h-full gap-0 lg:grid-cols-[minmax(0,1.55fr)_460px]">
        <div className="relative min-h-[420px] border-r border-slate-200 bg-slate-950">
          <BIMViewer sceneData={deferredViewerScene} canvasHud={mercurioCanvasHud} className="h-full w-full" />
          <div className="pointer-events-none absolute inset-0 overflow-hidden">
            <div className="absolute inset-0 bg-[radial-gradient(circle_at_top,rgba(148,163,184,0.26)_0%,rgba(15,23,42,0.16)_44%,rgba(2,6,23,0.72)_100%)]" />
            <div className="absolute inset-y-0 right-0 w-[70%] bg-[radial-gradient(circle_at_top,rgba(255,255,255,0.14)_0%,rgba(148,163,184,0.08)_40%,rgba(15,23,42,0.02)_100%)]" />
            {!manifest ? (
              <div className="absolute bottom-24 left-16 h-44 w-72 rounded-[28px] border border-emerald-200/55 bg-emerald-200/10 shadow-[0_0_0_1px_rgba(167,243,208,0.18),0_36px_60px_rgba(2,6,23,0.28)] backdrop-blur-sm">
                <div className="absolute inset-4 rounded-[22px] border border-emerald-100/55" />
                <div className="absolute inset-x-8 bottom-8 h-16 rounded-[22px] border border-emerald-100/40" />
              </div>
            ) : null}
          </div>
          <div className="pointer-events-none absolute right-4 top-4 z-20 flex max-w-[340px] flex-wrap justify-end gap-2">
            {[
              manifest ? `Import ${String(manifest.source_format || 'ifc').toUpperCase()}` : 'Import pendente',
              viewerMode === 'federation' ? 'Federacao' : 'Preview',
              revisionHistory.length ? `${revisionHistory.length} revisoes` : 'Sem revisoes',
            ].map((item) => (
              <div
                key={item}
                className="rounded-full border border-slate-700/70 bg-slate-950/68 px-3 py-2 text-[11px] uppercase tracking-[0.18em] text-slate-100 shadow-[0_14px_34px_rgba(2,6,23,0.34)] backdrop-blur"
              >
                {item}
              </div>
            ))}
          </div>
          <div className="pointer-events-none absolute left-4 top-4 z-20 flex max-w-[260px] flex-wrap gap-2">
            <span className="rounded-full border border-white/15 bg-slate-950/72 px-3 py-1.5 text-[11px] uppercase tracking-[0.18em] text-slate-100 backdrop-blur">
              import -&gt; preview
            </span>
            <span className="rounded-full border border-emerald-200/40 bg-emerald-300/12 px-3 py-1.5 text-[11px] uppercase tracking-[0.18em] text-emerald-100">
              handoff visivel
            </span>
          </div>
          <div className="pointer-events-auto absolute left-1/2 top-20 z-20 w-[min(540px,calc(100%-2rem))] -translate-x-1/2 rounded-[30px] border border-emerald-100 bg-[linear-gradient(135deg,rgba(240,253,250,0.97)_0%,rgba(255,255,255,0.94)_100%)] p-6 shadow-[0_28px_68px_rgba(15,23,42,0.22)] backdrop-blur">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-500">
                Primeira acao
              </div>
              <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2 py-1 text-[10px] font-medium text-emerald-700">
                SEM RUIDO TECNICO
              </span>
            </div>
            <div className="mt-2 text-3xl font-semibold text-slate-900">{mercurioHero.title}</div>
            <div className="mt-2 text-sm leading-6 text-slate-600">{mercurioHero.detail}</div>
            <div className="mt-4 flex flex-wrap gap-2 text-[11px]">
              <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2 py-1 text-emerald-700">
                import {'->'} preview {'->'} publish
              </span>
              <span className="rounded-full border border-slate-200 bg-white px-2 py-1 text-slate-600">
                resultado: {mercurioHero.outcome}
              </span>
            </div>
            <div className="mt-5 flex flex-wrap gap-2">
              <Button type="button" size="sm" className="h-10 rounded-xl px-4 text-sm" onClick={mercurioHero.onClick} disabled={mercurioHero.disabled}>
                {mercurioHero.label}
              </Button>
              <Button
                type="button"
                size="sm"
                variant="outline"
                className="h-10 rounded-xl px-4 text-sm"
                onClick={() => void refreshProjectSurface()}
                disabled={!projectId}
              >
                Atualizar contexto
              </Button>
            </div>
          </div>
        </div>

        <div className="overflow-auto bg-white p-4">
          <div className="space-y-4">
            <div className="rounded-[28px] border border-slate-200 bg-white p-4 shadow-sm">
              <div className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-500">
                Produto ativo
              </div>
              <div className="mt-2 text-2xl font-semibold text-slate-900">Mercurio</div>
              <div className="mt-1 text-sm font-medium text-slate-700">
                Importacao {'->'} preview {'->'} federacao {'->'} export IFC
              </div>
              <div className="mt-2 text-sm text-slate-500">
                Preview cedo, revisao explicita e handoff interoperavel sem sync oculto.
              </div>
              <div className="mt-4 grid grid-cols-2 gap-3 text-sm">
                <div className="rounded-2xl border border-slate-200 bg-slate-50 p-3">
                  <div className="text-[11px] uppercase tracking-[0.18em] text-slate-500">Preview</div>
                  <div className="mt-1 font-semibold text-slate-900">
                    {vestaScene ? 'Vesta carregado' : manifest?.glb_public_url ? 'GLB pronto' : 'pendente'}
                  </div>
                </div>
                <div className="rounded-2xl border border-slate-200 bg-slate-50 p-3">
                  <div className="text-[11px] uppercase tracking-[0.18em] text-slate-500">Federacao</div>
                  <div className="mt-1 font-semibold text-slate-900">{federation ? 'disponivel' : 'pendente'}</div>
                </div>
              </div>
            </div>

            <Card>
              <CardHeader>
                <CardTitle>Importacao e referencias</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <label className="block space-y-1">
                  <span className="text-xs font-medium uppercase tracking-wide text-slate-500">Arquivo</span>
                  <Input
                    type="file"
                    accept=".ifc,.dwg,.dxf,.dwf,.skp,.rvt"
                    onChange={(event) => setSelectedFile(event.target.files?.[0] ?? null)}
                  />
                </label>
                <label className="block space-y-1">
                  <span className="text-xs font-medium uppercase tracking-wide text-slate-500">project_id opcional</span>
                  <Input
                    value={projectId}
                    placeholder="prj_..."
                    onChange={(event) => setProjectId(event.target.value)}
                  />
                </label>
                <div className="flex flex-wrap gap-2">
                  <Button type="button" onClick={handleImport} disabled={busyAction === 'import'}>
                    {busyAction === 'import' ? 'Importando...' : 'Importar arquivo'}
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    onClick={handleConvert}
                    disabled={!manifest || busyAction === 'convert' || String(manifest?.source_format || 'ifc').toLowerCase() !== 'ifc'}
                  >
                    {busyAction === 'convert' ? 'Convertendo...' : 'Gerar GLB'}
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    onClick={handleOpenInViewer}
                    disabled={!manifest || busyAction === 'open'}
                  >
                    {busyAction === 'open' ? 'Abrindo...' : 'Abrir no viewer'}
                  </Button>
                </div>
                {visibleWorkspaceState ? (
                  <WorkspaceStatePanel state={visibleWorkspaceState} surface="workflow" />
                ) : null}
                <p className="text-sm text-slate-600">{statusMessage}</p>
                <div className="text-xs text-slate-500">
                  IFC vira proxy editavel; DWG/DXF/DWF/SKP/RVT entram como referencia/base persistente para authoring no Vesta.
                </div>
                {hiddenTechnicalIssue ? (
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-600">
                    Nenhum erro tecnico aparece na superficie principal. O fluxo continua com import, preview e publish em trilho unico.
                  </div>
                ) : errorMessage ? (
                  <p className="text-sm text-rose-700">{errorMessage}</p>
                ) : null}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Manifest e processamento</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                <div className="grid grid-cols-2 gap-3">
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">Arquivo</div>
                    <div className="mt-1 font-medium text-slate-900">{manifest?.filename ?? 'n/a'}</div>
                    <div className="mt-1 text-slate-600">{manifest?.bytes ?? 0} bytes</div>
                    <div className="mt-1 text-slate-600">Formato {String(manifest?.source_format || 'ifc').toUpperCase()}</div>
                  </div>
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">Criado em</div>
                    <div className="mt-1 font-medium text-slate-900">{formatDate(manifest?.created_at)}</div>
                    <div className="mt-1 text-slate-600">Parser {manifest?.parser ?? 'n/a'}</div>
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">Entidades suportadas</div>
                    <div className="mt-2 space-y-1 text-slate-700">
                      <div>Walls: {counts?.IfcWall ?? 0}</div>
                      <div>Slabs: {counts?.IfcSlab ?? 0}</div>
                      <div>Doors: {counts?.IfcDoor ?? 0}</div>
                      <div>Windows: {counts?.IfcWindow ?? 0}</div>
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">Artefatos</div>
                    <div className="mt-1 break-all text-slate-700">{manifest?.ifc_path ?? 'n/a'}</div>
                    <div className="mt-2 break-all text-slate-700">{manifest?.glb_path ?? 'GLB ainda nao gerado'}</div>
                  </div>
                </div>
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                  <div className="text-xs uppercase tracking-wide text-slate-500">Prontidao da ponte</div>
                  <div className="mt-1 font-medium text-slate-900">{String(editingReadiness.status || 'n/a')}</div>
                  <div className="mt-1 text-slate-600">
                    Editaveis: {String(editingReadiness.editable_entity_count ?? editableEntities.reduce((total, item) => total + Number(item.count || 0), 0))} | base de desenho: {String(editingReadiness.drawing_base_count ?? drawingBaseEntities.length)} | readonly: {String(editingReadiness.readonly_entity_count ?? readonlyEntities.reduce((total, item) => total + Number(item.count || 0), 0))}
                  </div>
                  <div className="mt-1 text-slate-600">Proximo passo: {String(editingReadiness.next_step || '/vesta/scene/from_mercurio_import')}</div>
                </div>
                {normalizedPipeline.length ? (
                  <div>
                    <div className="text-xs uppercase tracking-wide text-slate-500">Pipeline normalizado</div>
                    <div className="mt-2 rounded-lg border border-slate-200 bg-slate-50 p-3 text-slate-700">
                      {normalizedPipeline.join(' -> ')}
                    </div>
                  </div>
                ) : null}
                {editableEntities.length ? (
                  <div>
                    <div className="text-xs uppercase tracking-wide text-slate-500">Entidades BIM editaveis</div>
                    <div className="mt-2 grid gap-2">
                      {editableEntities.map((item, index) => (
                        <div key={`${String(item.ifc_class || 'entity')}_${index}`} className="rounded-lg border border-slate-200 bg-white p-3 text-slate-700">
                          <div className="font-medium text-slate-900">
                            {String(item.ifc_class || 'IFC')} {'->'} {String(item.aurion_category || item.editable_as || 'objeto')}
                          </div>
                          <div className="mt-1 text-slate-600">
                            {String(item.count || 0)} itens | disciplina {String(item.discipline || 'vesta')} | modo {String(item.editable_as || 'editable')}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                ) : null}
                {drawingBaseEntities.length || readonlyEntities.length ? (
                  <div className="grid grid-cols-1 gap-3 lg:grid-cols-2">
                    <div className="rounded-lg border border-slate-200 p-3">
                      <div className="text-xs uppercase tracking-wide text-slate-500">Base de desenho</div>
                      <div className="mt-2 space-y-1 text-slate-700">
                        {drawingBaseEntities.length ? (
                          drawingBaseEntities.map((item, index) => (
                            <div key={`drawing_${index}`}>{String(item.kind || 'contexto')} | {String(item.handling || 'drawing_base')}</div>
                          ))
                        ) : (
                          <div>Sem base adicional mapeada.</div>
                        )}
                      </div>
                    </div>
                    <div className="rounded-lg border border-slate-200 p-3">
                      <div className="text-xs uppercase tracking-wide text-slate-500">Contexto readonly</div>
                      <div className="mt-2 space-y-1 text-slate-700">
                        {readonlyEntities.length ? (
                          readonlyEntities.map((item, index) => (
                            <div key={`readonly_${index}`}>{String(item.kind || 'readonly')} | {String(item.count || 0)} itens</div>
                          ))
                        ) : (
                          <div>Sem entidades readonly relevantes.</div>
                        )}
                      </div>
                    </div>
                  </div>
                ) : null}
                <div>
                  <div className="text-xs uppercase tracking-wide text-slate-500">Notas</div>
                  <div className="mt-2 rounded-lg border border-slate-200 bg-slate-50 p-3">
                    {(manifest?.conversion_notes?.length ? manifest.conversion_notes : manifest?.notes ?? ['Sem notas disponiveis.']).map((note) => (
                      <div key={note} className="text-slate-700">
                        {note}
                      </div>
                    ))}
                  </div>
                </div>
                {importResponse?.next ? (
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-600">
                    Proximo passo canonico: {String(importResponse.next.open_model_endpoint)} via Vesta e {String(importResponse.next.convert_endpoint)} para GLB.
                  </div>
                ) : null}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Revisao, federacao e export</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex flex-wrap gap-2">
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => {
                      setViewerMode((current) => (current === 'federation' ? 'preview' : 'federation'))
                      void refreshProjectSurface()
                    }}
                    disabled={!projectId}
                  >
                    {viewerMode === 'federation' ? 'Ver preview' : 'Ver federacao'}
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    disabled={!projectId || busyAction === 'revision'}
                    onClick={() =>
                      void runProjectAction(
                        'revision',
                        () => mercurioAPI.createRevision(projectId, 'Mercurio viewer flow'),
                        'Revisao criada para o projeto.'
                      )
                    }
                  >
                    {busyAction === 'revision' ? 'Criando revisao...' : 'Criar revisao'}
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    disabled={!projectId || busyAction === 'publish'}
                    onClick={() =>
                      void runProjectAction(
                        'publish',
                        () => mercurioAPI.publishProject(projectId),
                        'Publish Mercurio concluido. A federacao segue baseada em revisoes publicadas, nao em sync live.'
                      )
                    }
                  >
                    {busyAction === 'publish' ? 'Publicando...' : 'Publish'}
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    disabled={!projectId || busyAction === 'load'}
                    onClick={() =>
                      void runProjectAction(
                        'load',
                        () => mercurioAPI.loadProject(projectId),
                        'Carga Mercurio realizada a partir do modelo central.'
                      )
                    }
                  >
                    {busyAction === 'load' ? 'Carregando...' : 'Load'}
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    disabled={!projectId || busyAction === 'export'}
                    data-testid="mercurio-export-ifc"
                    onClick={() =>
                      void runProjectAction(
                        'export',
                        () => mercurioAPI.exportProjectIFC(projectId),
                        'Export IFC solicitado com sucesso para o workflow manual de federacao/handoff.'
                      )
                    }
                  >
                    {busyAction === 'export' ? 'Exportando...' : 'Export IFC'}
                  </Button>
                </div>
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-600">
                  IFC esta operacional no fluxo SAFE. RVT segue via ponte IFC4; DWG/DWF entram como overlay nao destrutivo. Federacao continua manual, sempre a partir de publish/load/export reais.
                </div>
                <FederationVisibilityPanel
                  federation={federation}
                  disciplineFilter={disciplineFilter}
                  onDisciplineChange={setDisciplineFilter}
                />
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
                  <div>Projeto atual: {projectId || 'nao informado'}</div>
                  <div>Ultima revisao: {federation?.revision_id ?? projectFeedback.publish?.revision_id ?? projectFeedback.revision?.revision_id ?? 'n/a'}</div>
                  <div>Revisoes conhecidas: {revisionHistory.length}</div>
                  <div>Shared coordinates: {String(federation?.shared_coordinates?.status || 'pending')}</div>
                  <div>Clashes totais: {Number(federation?.clash_detection?.total_clashes ?? 0)}</div>
                  <div>Compliance Mercurio: {String(federation?.compliance_by_module?.mercurio?.compliance_status || 'pending')}</div>
                  <div>Mercurio publica metadata de import/GLB e continua sem delta geometrico semantico.</div>
                  <div>Regra do produto: a federacao nasce de revisoes/exports disparados pelo usuario ou por recomendacao Minerva.</div>
                  {exportFeedback?.ifc_path ? <div>IFC exportado: {exportFeedback.ifc_path}</div> : null}
                </div>
                {revisionHistory.length ? (
                  <div className="grid gap-2">
                    {revisionHistory.slice(-3).reverse().map((revision) => (
                      <div key={revision.revision_id} className="rounded-lg border border-slate-200 p-3 text-sm">
                        <div className="font-mono text-xs text-slate-900">{revision.revision_id}</div>
                        <div className="mt-1 text-slate-700">{revision.discipline || 'manual'}</div>
                        <div className="mt-1 text-slate-500">{revision.timestamp || revision.created_at}</div>
                      </div>
                    ))}
                  </div>
                ) : null}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Status do conversor</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                <div className="flex items-center justify-between">
                  <div className="text-slate-600">
                    Disponivel: {converterStatus?.converter_available ? 'sim' : 'nao'} | imports rastreados: {converterStatus?.count ?? 0}
                  </div>
                  <Button type="button" variant="outline" size="sm" onClick={() => void loadConverterStatus()}>
                    Atualizar
                  </Button>
                </div>
                {latestImports.length === 0 ? (
                  <p className="text-slate-500">Nenhum import recente encontrado.</p>
                ) : (
                  <div className="space-y-2">
                    {latestImports.map((item: any) => (
                      <div key={item.import_id} className="rounded-lg border border-slate-200 p-3">
                        <div className="font-mono text-xs text-slate-900">{item.import_id}</div>
                        <div className="mt-1 text-slate-700">{item.filename}</div>
                        <div className="mt-1 text-slate-600">
                          {item.convert_status} | {formatDate(item.converted_at)}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </div>
  )
}
