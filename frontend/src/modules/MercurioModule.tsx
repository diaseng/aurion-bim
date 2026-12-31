import React from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'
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
    return t('aurion.pipeline_na')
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
  const i18nTick = useI18nTick() // re-render ao trocar idioma/país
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
  const [statusMessage, setStatusMessage] = React.useState(t('aurion.merc_select_an_ifc_dwg_dxf_dwf_skp'))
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
        title: t('aurion.merc_mercurio_needs_a_connected_project'),
        detail: t('aurion.merc_enter_or_create_a_real_project_id'),
        actions: [{ label: t('aurion.vdm_refresh_context'), onClick: () => void refreshProjectSurface(), variant: 'outline' as const }],
      }
    }

    if (errorMessage) {
      return classifyWorkspaceError('Mercurio', errorMessage)
    }

    if (!revisionHistory.length) {
      return {
        kind: 'needs_publish_revision' as const,
        title: t('aurion.merc_mercurio_has_not_found_published_revisions_yet'),
        detail: t('aurion.merc_import_the_model_open_it_in_the'),
        actions: [{ label: t('aurion.merc_refresh_revisions'), onClick: () => void refreshProjectSurface(), variant: 'outline' as const }],
      }
    }

    return null
  }, [errorMessage, projectId, refreshProjectSurface, revisionHistory.length, i18nTick])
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
      setErrorMessage(t('aurion.merc_choose_a_file_before_importing'))
      return
    }

    setBusyAction('import')
    setErrorMessage('')

    const response = await mercurioAPI.importFile(selectedFile)
    setBusyAction('')
    if (response.error || !response.data) {
      setErrorMessage(response.error || t('aurion.entry_err_import'))
      return
    }

    setImportResponse(response.data)
    setManifest(response.data.manifest ?? null)
    setVestaScene(null)
    setProjectFeedback({})
    const readiness = String(response.data.manifest?.editing_readiness?.status || 'ready')
    const formatLabel = String(response.data.manifest?.source_format || selectedFile.name.split('.').pop() || 'arquivo').toUpperCase()
    setStatusMessage(t('aurion.merc_format_successfully_imported_filename_editing_readiness_readiness_template', undefined, { format: formatLabel, filename: response.data.filename, readiness }))
    await loadConverterStatus()
  }

  const handleConvert = async () => {
    if (!manifest?.ifc_path || !manifest?.glb_path) {
      setErrorMessage(t('aurion.merc_the_import_manifest_does_not_contain_the'))
      return
    }

    setBusyAction('convert')
    setErrorMessage('')
    const response = await mercurioAPI.convertToGLB(manifest.ifc_path, manifest.glb_path, {
      import_id: manifest.import_id,
    })
    setBusyAction('')

    if (response.error || !response.data) {
      setErrorMessage(response.error || t('aurion.merc_failed_to_generate_glb'))
      return
    }

    setManifest(response.data.manifest)
    setViewerMode('preview')
    setStatusMessage(t('aurion.merc_glb_proxy_generated_at_path_template', undefined, { path: response.data.dst_path }))
    await loadConverterStatus()
  }

  const handleOpenInViewer = async () => {
    if (!manifest?.import_id) {
      setErrorMessage(t('aurion.merc_import_an_ifc_before_opening_in_the_viewer'))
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
        setStatusMessage(t('aurion.merc_ifc_converted_into_vesta_proxies_and_loaded_template', undefined, { status: editingStatus }))
      } else {
        setStatusMessage(t('aurion.merc_format_loaded_as_persistent_reference_to_draw_template', undefined, { format: sourceFormat.toUpperCase(), status: editingStatus }))
      }
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : t('aurion.merc_failed_to_load_vesta_scene'))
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
      setErrorMessage(t('aurion.merc_enter_a_project_id_to_use_revisions'))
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
        title: t('aurion.merc_import_model'),
        detail: t('aurion.merc_start_from_the_real_file_and_bring'),
        label: busyAction === 'import' ? t('aurion.minerva_importing') : t('aurion.merc_import_file'),
        onClick: handleImport,
        disabled: !selectedFile || busyAction === 'import',
        outcome: t('aurion.merc_initial_viewer_preview'),
      }
    }

    if (!vestaScene && viewerMode !== 'federation') {
      return {
        title: t('aurion.merc_open_viewer_preview'),
        detail: t('aurion.merc_show_the_model_reference_or_proxy_early'),
        label: busyAction === 'open' ? t('aurion.minerva_opening') : t('aurion.merc_open_in_viewer'),
        onClick: handleOpenInViewer,
        disabled: busyAction === 'open',
        outcome: t('aurion.merc_federable_preview_before_publish'),
      }
    }

    if (projectId && !revisionHistory.length) {
      return {
        title: t('aurion.merc_publish_federated_revision'),
        detail: t('aurion.merc_close_the_safe_interoperability_track_by_publishing'),
        label: busyAction === 'publish' ? t('aurion.merc_publishing') : t('aurion.merc_publish_mercurio'),
        onClick: () => {
          void runProjectAction(
            'publish',
            () => mercurioAPI.publishProject(projectId),
            t('aurion.merc_mercurio_publish_completed_federation_remains_based_on')
          )
        },
        disabled: !projectId || busyAction === 'publish',
        outcome: t('aurion.merc_federation_and_handoff_ready_to_read'),
      }
    }

    if (viewerMode !== 'federation' && federation) {
      return {
        title: t('aurion.merc_open_federation'),
        detail: t('aurion.merc_move_from_preview_to_federated_reading_once'),
        label: t('aurion.merc_view_federation'),
        onClick: () => {
          setViewerMode('federation')
          void refreshProjectSurface()
        },
        disabled: !projectId,
        outcome: t('aurion.merc_integrated_reading_of_the_published_model'),
      }
    }

    return {
      title: t('aurion.merc_export_handoff'),
      detail: t('aurion.merc_close_the_interoperable_flow_with_explicit_ifc'),
      label: busyAction === 'export' ? t('aurion.merc_exporting') : t('aurion.merc_export_ifc'),
      onClick: () => {
        if (!projectId) {
          setErrorMessage(t('aurion.merc_enter_a_project_id_to_use_revisions'))
          return
        }
        void runProjectAction(
          'export',
          () => mercurioAPI.exportProjectIFC(projectId),
          t('aurion.merc_ifc_export_successfully_requested_for_the_manual')
        )
      },
      disabled: !projectId || busyAction === 'export',
      outcome: t('aurion.merc_ifc_and_provenance_ready_for_handoff'),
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
    i18nTick,
  ])
  const mercurioCanvasHud = React.useMemo(
    () => ({
      title: t('aurion.merc_visual_mercurio'),
      currentTool: mercurioHero.title,
      interactionState: busyAction || 'idle',
      instructions: [
        mercurioHero.detail,
        federation
          ? t('aurion.merc_use_preview_and_federation_as_stages_of')
          : t('aurion.merc_take_the_model_to_the_viewer_before'),
      ],
      snapState: manifest ? `import: ${String(manifest.source_format || 'ifc').toUpperCase()}` : t('aurion.merc_import_pending'),
      gridState: t('aurion.merc_mode_revisions_count_template', undefined, { mode: viewerMode === 'federation' ? t('aurion.merc_active_federation') : t('aurion.merc_active_preview'), count: revisionHistory.length }),
      badges: [
        projectId ? t('aurion.merc_project_id_template', undefined, { id: projectId }) : t('aurion.local_project'),
        manifest ? t('aurion.merc_import_id_template', undefined, { id: manifest.import_id }) : t('aurion.merc_no_import'),
        federation ? t('aurion.merc_federation_ready') : t('aurion.merc_federation_pending'),
        converterStatus?.converter_available ? t('aurion.merc_converter_ok') : t('aurion.merc_converter_unavailable'),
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
      i18nTick,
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
              manifest ? t('aurion.merc_import_id_template', undefined, { id: String(manifest.source_format || 'ifc').toUpperCase() }) : t('aurion.merc_pending_import'),
              viewerMode === 'federation' ? t('aurion.federation') : t('aurion.toolbar_preview'),
              revisionHistory.length ? t('aurion.merc_count_revisions_template', undefined, { count: revisionHistory.length }) : t('aurion.merc_no_revisions'),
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
            <span className="rounded-full border border-emerald-200/40 bg-emerald-300/12 px-3 py-1.5 text-[11px] uppercase tracking-[0.18em] text-emerald-100">{t('aurion.merc_visible_handoff')}</span>
          </div>
          <div className="pointer-events-auto absolute left-1/2 top-20 z-20 w-[min(540px,calc(100%-2rem))] -translate-x-1/2 rounded-[30px] border border-emerald-100 bg-[linear-gradient(135deg,rgba(240,253,250,0.97)_0%,rgba(255,255,255,0.94)_100%)] p-6 shadow-[0_28px_68px_rgba(15,23,42,0.22)] backdrop-blur">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-500">{t('aurion.merc_first_action')}</div>
              <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2 py-1 text-[10px] font-medium text-emerald-700">{t('aurion.merc_no_technical_noise')}</span>
            </div>
            <div className="mt-2 text-3xl font-semibold text-slate-900">{mercurioHero.title}</div>
            <div className="mt-2 text-sm leading-6 text-slate-600">{mercurioHero.detail}</div>
            <div className="mt-4 flex flex-wrap gap-2 text-[11px]">
              <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2 py-1 text-emerald-700">
                import {'->'} preview {'->'} publish
              </span>
              <span className="rounded-full border border-slate-200 bg-white px-2 py-1 text-slate-600">{t('aurion.merc_result')} {mercurioHero.outcome}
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
              >{t('aurion.vdm_refresh_context')}</Button>
            </div>
          </div>
        </div>

        <div className="overflow-auto bg-white p-4">
          <div className="space-y-4">
            <div className="rounded-[28px] border border-slate-200 bg-white p-4 shadow-sm">
              <div className="text-[11px] font-semibold uppercase tracking-[0.18em] text-slate-500">{t('aurion.merc_active_product')}</div>
              <div className="mt-2 text-2xl font-semibold text-slate-900">Mercurio</div>
              <div className="mt-1 text-sm font-medium text-slate-700">
                {t('aurion.merc_import_preview_federation_ifc_export')}
              </div>
              <div className="mt-2 text-sm text-slate-500">{t('aurion.merc_early_preview_explicit_revision_and_interoperable_handoff')}</div>
              <div className="mt-4 grid grid-cols-2 gap-3 text-sm">
                <div className="rounded-2xl border border-slate-200 bg-slate-50 p-3">
                  <div className="text-[11px] uppercase tracking-[0.18em] text-slate-500">{t('aurion.toolbar_preview')}</div>
                  <div className="mt-1 font-semibold text-slate-900">
                    {vestaScene ? t('aurion.merc_vesta_loaded') : manifest?.glb_public_url ? t('aurion.merc_glb_ready') : t('aurion.plat_pending')}
                  </div>
                </div>
                <div className="rounded-2xl border border-slate-200 bg-slate-50 p-3">
                  <div className="text-[11px] uppercase tracking-[0.18em] text-slate-500">{t('aurion.federation')}</div>
                  <div className="mt-1 font-semibold text-slate-900">{federation ? 'disponivel' : t('aurion.plat_pending')}</div>
                </div>
              </div>
            </div>

            <Card>
              <CardHeader>
                <CardTitle>{t('aurion.merc_import_and_references')}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <label className="block space-y-1">
                  <span className="text-xs font-medium uppercase tracking-wide text-slate-500">{t('aurion.entry_file')}</span>
                  <Input
                    type="file"
                    accept=".ifc,.dwg,.dxf,.dwf,.skp,.rvt"
                    onChange={(event) => setSelectedFile(event.target.files?.[0] ?? null)}
                  />
                </label>
                <label className="block space-y-1">
                  <span className="text-xs font-medium uppercase tracking-wide text-slate-500">{t('aurion.merc_optional_project_id')}</span>
                  <Input
                    value={projectId}
                    placeholder="prj_..."
                    onChange={(event) => setProjectId(event.target.value)}
                  />
                </label>
                <div className="flex flex-wrap gap-2">
                  <Button type="button" onClick={handleImport} disabled={busyAction === 'import'}>
                    {busyAction === 'import' ? t('aurion.minerva_importing') : t('aurion.merc_import_file')}
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    onClick={handleConvert}
                    disabled={!manifest || busyAction === 'convert' || String(manifest?.source_format || 'ifc').toLowerCase() !== 'ifc'}
                  >
                    {busyAction === 'convert' ? t('aurion.merc_converting') : t('aurion.merc_generate_glb')}
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    onClick={handleOpenInViewer}
                    disabled={!manifest || busyAction === 'open'}
                  >
                    {busyAction === 'open' ? t('aurion.minerva_opening') : t('aurion.merc_open_in_viewer')}
                  </Button>
                </div>
                {visibleWorkspaceState ? (
                  <WorkspaceStatePanel state={visibleWorkspaceState} surface="workflow" />
                ) : null}
                <p className="text-sm text-slate-600">{statusMessage}</p>
                <div className="text-xs text-slate-500">{t('aurion.merc_ifc_becomes_an_editable_proxy_dwg_dxf')}</div>
                {hiddenTechnicalIssue ? (
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-600">{t('aurion.merc_no_technical_error_appears_on_the_main')}</div>
                ) : errorMessage ? (
                  <p className="text-sm text-rose-700">{errorMessage}</p>
                ) : null}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>{t('aurion.merc_manifest_and_processing')}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                <div className="grid grid-cols-2 gap-3">
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">{t('aurion.entry_file')}</div>
                    <div className="mt-1 font-medium text-slate-900">{manifest?.filename ?? t('aurion.pipeline_na')}</div>
                    <div className="mt-1 text-slate-600">{manifest?.bytes ?? 0} bytes</div>
                    <div className="mt-1 text-slate-600">{t('aurion.sheet_format')} {String(manifest?.source_format || 'ifc').toUpperCase()}</div>
                  </div>
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">{t('aurion.merc_created_at')}</div>
                    <div className="mt-1 font-medium text-slate-900">{formatDate(manifest?.created_at)}</div>
                    <div className="mt-1 text-slate-600">{t('aurion.merc_parser')} {manifest?.parser ?? t('aurion.pipeline_na')}</div>
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">{t('aurion.merc_supported_entities')}</div>
                    <div className="mt-2 space-y-1 text-slate-700">
                      <div>{t('aurion.merc_walls')} {counts?.IfcWall ?? 0}</div>
                      <div>{t('aurion.merc_slabs')} {counts?.IfcSlab ?? 0}</div>
                      <div>{t('aurion.merc_doors')} {counts?.IfcDoor ?? 0}</div>
                      <div>{t('aurion.merc_windows')} {counts?.IfcWindow ?? 0}</div>
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-200 p-3">
                    <div className="text-xs uppercase tracking-wide text-slate-500">{t('aurion.merc_artifacts')}</div>
                    <div className="mt-1 break-all text-slate-700">{manifest?.ifc_path ?? t('aurion.pipeline_na')}</div>
                    <div className="mt-2 break-all text-slate-700">{manifest?.glb_path ?? t('aurion.merc_glb_not_generated_yet')}</div>
                  </div>
                </div>
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                  <div className="text-xs uppercase tracking-wide text-slate-500">{t('aurion.merc_bridge_readiness')}</div>
                  <div className="mt-1 font-medium text-slate-900">{String(editingReadiness.status || t('aurion.pipeline_na'))}</div>
                  <div className="mt-1 text-slate-600">{t('aurion.merc_editable')} {String(editingReadiness.editable_entity_count ?? editableEntities.reduce((total, item) => total + Number(item.count || 0), 0))} | {t('aurion.merc_drawing_base_2')} {String(editingReadiness.drawing_base_count ?? drawingBaseEntities.length)} | {t('aurion.merc_readonly')} {String(editingReadiness.readonly_entity_count ?? readonlyEntities.reduce((total, item) => total + Number(item.count || 0), 0))}
                  </div>
                  <div className="mt-1 text-slate-600">{t('aurion.merc_next_step')} {String(editingReadiness.next_step || '/vesta/scene/from_mercurio_import')}</div>
                </div>
                {normalizedPipeline.length ? (
                  <div>
                    <div className="text-xs uppercase tracking-wide text-slate-500">{t('aurion.merc_normalized_pipeline')}</div>
                    <div className="mt-2 rounded-lg border border-slate-200 bg-slate-50 p-3 text-slate-700">
                      {normalizedPipeline.join(' -> ')}
                    </div>
                  </div>
                ) : null}
                {editableEntities.length ? (
                  <div>
                    <div className="text-xs uppercase tracking-wide text-slate-500">{t('aurion.merc_editable_bim_entities')}</div>
                    <div className="mt-2 grid gap-2">
                      {editableEntities.map((item, index) => (
                        <div key={`${String(item.ifc_class || 'entity')}_${index}`} className="rounded-lg border border-slate-200 bg-white p-3 text-slate-700">
                          <div className="font-medium text-slate-900">
                            {String(item.ifc_class || t('aurion.ifc'))} {'->'} {String(item.aurion_category || item.editable_as || 'objeto')}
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
                      <div className="text-xs uppercase tracking-wide text-slate-500">{t('aurion.merc_drawing_base')}</div>
                      <div className="mt-2 space-y-1 text-slate-700">
                        {drawingBaseEntities.length ? (
                          drawingBaseEntities.map((item, index) => (
                            <div key={`drawing_${index}`}>{String(item.kind || 'contexto')} | {String(item.handling || 'drawing_base')}</div>
                          ))
                        ) : (
                          <div>{t('aurion.merc_no_additional_base_mapped')}</div>
                        )}
                      </div>
                    </div>
                    <div className="rounded-lg border border-slate-200 p-3">
                      <div className="text-xs uppercase tracking-wide text-slate-500">{t('aurion.merc_readonly_context')}</div>
                      <div className="mt-2 space-y-1 text-slate-700">
                        {readonlyEntities.length ? (
                          readonlyEntities.map((item, index) => (
                            <div key={`readonly_${index}`}>{String(item.kind || 'readonly')} | {String(item.count || 0)} itens</div>
                          ))
                        ) : (
                          <div>{t('aurion.merc_no_relevant_readonly_entities')}</div>
                        )}
                      </div>
                    </div>
                  </div>
                ) : null}
                <div>
                  <div className="text-xs uppercase tracking-wide text-slate-500">{t('aurion.merc_notes')}</div>
                  <div className="mt-2 rounded-lg border border-slate-200 bg-slate-50 p-3">
                    {(manifest?.conversion_notes?.length ? manifest.conversion_notes : manifest?.notes ?? [t('aurion.merc_no_notes_available')]).map((note) => (
                      <div key={note} className="text-slate-700">
                        {note}
                      </div>
                    ))}
                  </div>
                </div>
                {importResponse?.next ? (
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-600">{t('aurion.merc_canonical_next_step')} {String(importResponse.next.open_model_endpoint)} {t('aurion.merc_via_vesta_and')} {String(importResponse.next.convert_endpoint)} {t('aurion.merc_for_glb')}
                  </div>
                ) : null}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>{t('aurion.merc_revision_federation_and_export')}</CardTitle>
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
                    {viewerMode === 'federation' ? t('aurion.merc_view_preview') : t('aurion.merc_view_federation')}
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    disabled={!projectId || busyAction === 'revision'}
                    onClick={() =>
                      void runProjectAction(
                        'revision',
                        () => mercurioAPI.createRevision(projectId, 'Mercurio viewer flow'),
                        t('aurion.merc_revision_created_for_the_project')
                      )
                    }
                  >
                    {busyAction === 'revision' ? t('aurion.lares_creating_revision') : t('aurion.lares_create_revision')}
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    disabled={!projectId || busyAction === 'publish'}
                    onClick={() =>
                      void runProjectAction(
                        'publish',
                        () => mercurioAPI.publishProject(projectId),
                        t('aurion.merc_mercurio_publish_completed_federation_remains_based_on')
                      )
                    }
                  >
                    {busyAction === 'publish' ? t('aurion.merc_publishing') : t('aurion.publish')}
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    disabled={!projectId || busyAction === 'load'}
                    onClick={() =>
                      void runProjectAction(
                        'load',
                        () => mercurioAPI.loadProject(projectId),
                        t('aurion.merc_mercurio_load_completed_from_the_central_model')
                      )
                    }
                  >
                    {busyAction === 'load' ? t('aurion.merc_loading') : t('aurion.lares_load')}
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
                        t('aurion.merc_ifc_export_successfully_requested_for_the_manual')
                      )
                    }
                  >
                    {busyAction === 'export' ? t('aurion.merc_exporting') : t('aurion.merc_export_ifc')}
                  </Button>
                </div>
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-600">{t('aurion.merc_ifc_is_operational_in_the_safe_flow')}</div>
                <FederationVisibilityPanel
                  federation={federation}
                  disciplineFilter={disciplineFilter}
                  onDisciplineChange={setDisciplineFilter}
                />
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
                  <div>{t('aurion.merc_current_project')} {projectId || t('aurion.urb_not_informed_plain')}</div>
                  <div>{t('aurion.merc_last_revision')} {federation?.revision_id ?? projectFeedback.publish?.revision_id ?? projectFeedback.revision?.revision_id ?? t('aurion.pipeline_na')}</div>
                  <div>{t('aurion.merc_known_revisions')} {revisionHistory.length}</div>
                  <div>{t('aurion.merc_shared_coordinates')} {String(federation?.shared_coordinates?.status || 'pending')}</div>
                  <div>{t('aurion.merc_total_clashes')} {Number(federation?.clash_detection?.total_clashes ?? 0)}</div>
                  <div>{t('aurion.merc_mercurio_compliance')} {String(federation?.compliance_by_module?.mercurio?.compliance_status || 'pending')}</div>
                  <div>{t('aurion.merc_mercurio_publishes_import_glb_metadata_and_still')}</div>
                  <div>{t('aurion.merc_product_rule_federation_comes_from_revisions_exports')}</div>
                  {exportFeedback?.ifc_path ? <div>{t('aurion.merc_exported_ifc')} {exportFeedback.ifc_path}</div> : null}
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
                <CardTitle>{t('aurion.merc_converter_status')}</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                <div className="flex items-center justify-between">
                  <div className="text-slate-600">{t('aurion.merc_available')} {converterStatus?.converter_available ? t('aurion.merc_yes') : t('aurion.lares_no')} | {t('aurion.merc_tracked_imports')} {converterStatus?.count ?? 0}
                  </div>
                  <Button type="button" variant="outline" size="sm" onClick={() => void loadConverterStatus()}>{t('aurion.update')}</Button>
                </div>
                {latestImports.length === 0 ? (
                  <p className="text-slate-500">{t('aurion.merc_no_recent_import_found')}</p>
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
