import React from 'react'
import { t, translateServerLabel, useI18nTick } from '@/i18n/LanguageSelector'
import { apiClient } from '@/api/client'
import { mercurioAPI } from '@/api/mercurio'
import { mapProjectRecordToAppProject, projectsAPI } from '@/api/projects'
import { Button, Card, CardContent, CardDescription, CardHeader, CardTitle, Input } from '@/components/ui'
import { clearForcedPanelParam } from '@/app/shellNavigation'
import { clearPendingVestaSeed } from '@/modules/shared/vestaSeedBridge'
import { markOnboardingCompleted } from '@/state/onboardingState'
import { useAppStore } from '@/state/appStore'
import { useRuntimeFeedbackStore } from '@/state/runtimeFeedbackStore'
import { useWorkspaceShellStore } from '@/state/workspaceShellStore'
import type { IFCImportManifest, IFCImportResponse, Project } from '@/types'

type EntryBusyState = '' | 'create' | 'import'

interface ImportPreview {
  format: string
  sizeLabel: string
  discipline: string
  destination: string
  pipeline: string[]
}

const SUPPORTED_IMPORT_FORMATS = ['IFC', 'RVT', 'SKP', 'DWG', 'DWF']

function formatBytes(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes <= 0) {
    return '0 B'
  }
  if (bytes >= 1024 * 1024 * 1024) {
    return `${(bytes / (1024 * 1024 * 1024)).toFixed(2)} GB`
  }
  if (bytes >= 1024 * 1024) {
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
  }
  if (bytes >= 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`
  }
  return `${bytes} B`
}

function formatNameAsProject(value: string): string {
  const normalized = value.replace(/\.[^.]+$/, '').replace(/[_-]+/g, ' ').trim()
  if (!normalized) {
    return t('aurion.entry_imported_project')
  }
  return normalized
    .split(/\s+/)
    .filter(Boolean)
    .map((chunk) => chunk.charAt(0).toUpperCase() + chunk.slice(1))
    .join(' ')
}

function detectDiscipline(input: { filename: string; sourceFormat?: string; manifest?: IFCImportManifest | null }): string {
  const normalizedName = `${input.filename} ${input.sourceFormat || ''}`.toLowerCase()
  const entities = input.manifest?.entities_count ?? {
    IfcWall: 0,
    IfcSlab: 0,
    IfcDoor: 0,
    IfcWindow: 0,
    other: 0,
  }
  if (normalizedName.includes('eletric') || normalizedName.includes('electr') || normalizedName.includes('jupiter')) {
    return 'electrical'
  }
  if (normalizedName.includes('hidra') || normalizedName.includes('hydra') || normalizedName.includes('netuno')) {
    return 'hydraulic'
  }
  if (normalizedName.includes('estrut') || normalizedName.includes('struct') || normalizedName.includes('vulcano')) {
    return 'structural'
  }
  if (normalizedName.includes('arquit') || normalizedName.includes('arch') || normalizedName.includes('vesta')) {
    return 'architecture'
  }
  const architecturalEntities = Number(entities.IfcWall ?? 0) + Number(entities.IfcDoor ?? 0) + Number(entities.IfcWindow ?? 0)
  if (architecturalEntities > Number(entities.other ?? 0)) {
    return 'architecture'
  }
  if (String(input.sourceFormat || '').toLowerCase() === 'dwg' || String(input.sourceFormat || '').toLowerCase() === 'dwf') {
    return 'architecture'
  }
  return 'multidiscipline'
}

function buildPreview(file: File | null): ImportPreview | null {
  if (!file) {
    return null
  }
  const format = String(file.name.split('.').pop() || '').toUpperCase()
  const discipline = detectDiscipline({ filename: file.name, sourceFormat: format })
  return {
    format,
    sizeLabel: formatBytes(file.size),
    discipline,
    destination: format === 'IFC' ? t('aurion.entry_dest_federation_vesta') : t('aurion.entry_dest_federation_overlay'),
    pipeline:
      format === 'IFC'
        ? [t('aurion.toolbar_preview'), t('aurion.toolbar_import'), t('aurion.entry_open_in_vesta_en'), t('aurion.entry_publish_federation')]
        : [t('aurion.toolbar_preview'), t('aurion.entry_reference_normalization'), t('aurion.entry_open_overlay'), t('aurion.entry_publish_federation')],
  }
}

function toProjectRecord(project: Project, revisionId?: string, metadata?: Record<string, unknown>): Project {
  return {
    ...project,
    revisionId: revisionId || project.revisionId,
    metadata: {
      ...(project.metadata ?? {}),
      ...(metadata ?? {}),
    },
  }
}

export const ProjectEntryWorkbench: React.FC = () => {
  useI18nTick() // re-render ao trocar idioma/país
  const currentProject = useAppStore((state) => state.currentProject)
  const setProject = useAppStore((state) => state.setProject)
  const setActiveModule = useAppStore((state) => state.setActiveModule)
  const setViewMode = useAppStore((state) => state.setViewMode)
  const setEditMode = useAppStore((state) => state.setEditMode)
  const pushLog = useRuntimeFeedbackStore((state) => state.pushLog)
  const pushToast = useRuntimeFeedbackStore((state) => state.pushToast)
  const [projectName, setProjectName] = React.useState(currentProject?.name || t('aurion.entry_new_project'))
  const [selectedFile, setSelectedFile] = React.useState<File | null>(null)
  const [preview, setPreview] = React.useState<ImportPreview | null>(null)
  const [manifest, setManifest] = React.useState<IFCImportManifest | null>(null)
  const [importSummary, setImportSummary] = React.useState<IFCImportResponse | null>(null)
  const [busyState, setBusyState] = React.useState<EntryBusyState>('')
  const [statusMessage, setStatusMessage] = React.useState(
    t('aurion.entry_initial_status')
  )
  const [errorMessage, setErrorMessage] = React.useState('')

  React.useEffect(() => {
    setPreview(buildPreview(selectedFile))
    if (selectedFile && (!projectName || (projectName === 'Novo Projeto' || projectName === t('aurion.entry_new_project')) || projectName === currentProject?.name)) {
      setProjectName(formatNameAsProject(selectedFile.name))
    }
  }, [currentProject?.name, projectName, selectedFile])

  const openProjectInVesta = React.useCallback(
    (project: Project) => {
      clearPendingVestaSeed()
      clearForcedPanelParam()
      markOnboardingCompleted()
      setProject(
        toProjectRecord(project, project.revisionId, {
          source_type: 'product_entry_create',
        })
      )
      setViewMode('2d')
      setEditMode('select')
      setActiveModule('vesta')
      const shell = useWorkspaceShellStore.getState()
      shell.setWorkflowMode('modeling')
      shell.setInteractionState('idle')
      shell.setFocusMode(true)
    },
    [setActiveModule, setEditMode, setProject, setViewMode]
  )

  const openImportedProject = React.useCallback(
    (project: Project, revisionId?: string, sourceFormat?: string) => {
      clearPendingVestaSeed()
      clearForcedPanelParam()
      markOnboardingCompleted()
      setProject(
        toProjectRecord(project, revisionId, {
          source_type: 'product_entry_import',
          source_format: sourceFormat || null,
        })
      )
      setViewMode('3d')
      setEditMode('select')
      setActiveModule('mercurio')
      const shell = useWorkspaceShellStore.getState()
      shell.setWorkflowMode('project')
      shell.setInteractionState('idle')
      shell.setFocusMode(true)
    },
    [setActiveModule, setEditMode, setProject, setViewMode]
  )

  const handleCreateProject = async () => {
    setBusyState('create')
    setErrorMessage('')
    const response = await projectsAPI.createProject({
      name: projectName.trim() || t('aurion.entry_new_project'),
      description: t('aurion.entry_created_description'),
      metadata: {
        source: 'project_entry_workbench',
        mode: 'create',
      },
    })

    const projectPayload =
      response.data?.project ??
      (response.data?.project_id
        ? {
            id: response.data.project_id,
            project_id: response.data.project_id,
            name: response.data?.name || projectName || t('aurion.entry_new_project'),
            description: t('aurion.entry_created_description'),
            created_at: response.data?.created_at || new Date().toISOString(),
          }
        : null)
    if (response.error || !projectPayload) {
      setBusyState('')
      setErrorMessage(response.error || t('aurion.entry_err_create'))
      pushToast({
        source: 'project-entry',
        level: 'error',
        message: response.error || t('aurion.entry_err_create'),
      })
      return
    }

    const project = mapProjectRecordToAppProject(projectPayload)

    const sceneResponse = await apiClient.post('/vesta/scene/default', {
      project_id: project.id,
      create_default_grids: true,
      reset_existing: true,
    })
    setBusyState('')

    if (sceneResponse.error) {
      setErrorMessage(t('aurion.entry_err_scene_template', undefined, { error: sceneResponse.error }))
      pushToast({
        source: 'project-entry',
        level: 'error',
        message: t('aurion.entry_err_scene_template', undefined, { error: sceneResponse.error }),
      })
      return
    }

    openProjectInVesta(project)
    setStatusMessage(t('aurion.entry_created_status_template', undefined, { name: project.name }))
    pushLog({
      source: 'project-entry',
      level: 'success',
      message: `create project ready: ${project.id}`,
    })
  }

  const handleImportProject = async () => {
    if (!selectedFile) {
      setErrorMessage(t('aurion.entry_select_file_first'))
      return
    }

    setBusyState('import')
    setErrorMessage('')
    setManifest(null)
    setImportSummary(null)

    const projectResponse = await projectsAPI.createProject({
      name: projectName.trim() || formatNameAsProject(selectedFile.name),
      description: t('aurion.entry_imported_description_template', undefined, { file: selectedFile.name }),
      metadata: {
        source: 'project_entry_workbench',
        mode: 'import',
        import_filename: selectedFile.name,
      },
    })

    if (projectResponse.error && !projectResponse.data?.project_id && !projectResponse.data?.project) {
      setBusyState('')
      setErrorMessage(projectResponse.error || t('aurion.entry_err_create_import'))
      return
    }

    const project = mapProjectRecordToAppProject(
      projectResponse.data?.project ?? {
        id: projectResponse.data?.project_id || `prj_import_${Date.now().toString(36)}`,
        project_id: projectResponse.data?.project_id || `prj_import_${Date.now().toString(36)}`,
        name: projectResponse.data?.name || projectName || formatNameAsProject(selectedFile.name),
        description: t('aurion.entry_imported_description_template', undefined, { file: selectedFile.name }),
        created_at: projectResponse.data?.created_at || new Date().toISOString(),
      }
    )

    const importResponse = await mercurioAPI.importFile(selectedFile)
    if (importResponse.error || !importResponse.data) {
      setBusyState('')
      setErrorMessage(importResponse.error || t('aurion.entry_err_import'))
      return
    }

    const nextManifest = importResponse.data.manifest ?? null
    const sourceFormat = String(nextManifest?.source_format || selectedFile.name.split('.').pop() || '').toLowerCase()
    const openResponse =
      sourceFormat === 'ifc'
        ? await mercurioAPI.openImportedModel(importResponse.data.import_id, project.id)
        : await mercurioAPI.openReferenceImport(importResponse.data.import_id, project.id)

    if (openResponse.error) {
      setBusyState('')
      setManifest(nextManifest)
      setImportSummary(importResponse.data)
      setErrorMessage(openResponse.error)
      return
    }

    const publishResponse = await mercurioAPI.publishProject(project.id)
    const federationResponse = await projectsAPI.getFederation(project.id)
    const detectedDiscipline = detectDiscipline({
      filename: selectedFile.name,
      sourceFormat,
      manifest: nextManifest,
    })

    setBusyState('')
    setManifest(nextManifest)
    setImportSummary(importResponse.data)

    if (publishResponse.error) {
      setErrorMessage(publishResponse.error)
      return
    }

    const revisionId =
      publishResponse.data?.revision_id || federationResponse.data?.revision_id || project.revisionId || ''

    openImportedProject(project, revisionId, sourceFormat)
    setStatusMessage(
      t('aurion.entry_imported_status_template', undefined, { file: selectedFile.name, discipline: detectedDiscipline })
    )
    pushToast({
      source: 'project-entry',
      level: 'success',
      message: t('aurion.entry_import_published_template', undefined, { format: sourceFormat.toUpperCase(), revision: revisionId || t('aurion.entry_active_revision') }),
    })
    pushLog({
      source: 'project-entry',
      level: 'success',
      message: `import ready: ${project.id} | ${sourceFormat} | ${detectedDiscipline}`,
    })
  }

  return (
    <section className="grid gap-4 xl:grid-cols-[minmax(0,1.05fr)_minmax(0,1.2fr)]">
      <Card className="border-slate-200 shadow-sm">
        <CardHeader className="pb-4">
          <CardTitle className="text-lg">{t('aurion.ob_create_project')}</CardTitle>
          <CardDescription>
            {t('aurion.entry_create_desc')}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <label className="block space-y-1">
            <span className="text-xs font-medium uppercase tracking-wide text-slate-500">{t('aurion.ob_project_name')}</span>
            <Input value={projectName} onChange={(event) => setProjectName(event.target.value)} />
          </label>
          <div className="grid gap-2 sm:grid-cols-3">
            <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-3">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.entry_destination')}</div>
              <div className="mt-1 text-sm font-semibold text-slate-900">Vesta</div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-3">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.main_canvas')}</div>
              <div className="mt-1 text-sm font-semibold text-slate-900">2D + authoring</div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-3">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.entry_context')}</div>
              <div className="mt-1 text-sm font-semibold text-slate-900">{t('aurion.entry_persistent_project_id')}</div>
            </div>
          </div>
          <Button type="button" onClick={() => void handleCreateProject()} disabled={busyState === 'create'}>
            {busyState === 'create' ? t('aurion.ob_creating') : t('aurion.entry_open_vesta')}
          </Button>
        </CardContent>
      </Card>

      <Card className="border-slate-200 shadow-sm">
        <CardHeader className="pb-4">
          <CardTitle className="text-lg">{t('aurion.entry_import_project')}</CardTitle>
          <CardDescription>
            {t('aurion.entry_import_desc')}
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <label className="block space-y-1">
            <span className="text-xs font-medium uppercase tracking-wide text-slate-500">{t('aurion.entry_file')}</span>
            <Input
              type="file"
              accept=".ifc,.rvt,.skp,.dwg,.dwf"
              onChange={(event) => setSelectedFile(event.target.files?.[0] ?? null)}
            />
          </label>

          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
            <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">{t('aurion.entry_supported_formats')}</div>
            <div className="mt-2 flex flex-wrap gap-2">
              {SUPPORTED_IMPORT_FORMATS.map((format) => (
                <span key={format} className="rounded-full border border-slate-200 bg-white px-2 py-1 text-xs font-medium text-slate-600">
                  {format}
                </span>
              ))}
            </div>
          </div>

          {preview ? (
            <div className="rounded-lg border border-slate-200 bg-white p-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="text-sm font-semibold text-slate-900">{selectedFile?.name}</div>
                  <div className="mt-1 text-xs text-slate-500">
                    {t('aurion.entry_preview_template', undefined, { size: preview.sizeLabel, format: preview.format })}
                  </div>
                </div>
                <span className="rounded-full border border-sky-200 bg-sky-50 px-2 py-1 text-xs font-semibold uppercase tracking-wide text-sky-700">
                  {translateServerLabel(preview.discipline)}
                </span>
              </div>
              <div className="mt-3 grid gap-2 sm:grid-cols-2">
                <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
                  <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.entry_destination')}</div>
                  <div className="mt-1 text-sm font-semibold text-slate-900">{preview.destination}</div>
                </div>
                <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
                  <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.console_pipeline')}</div>
                  <div className="mt-1 text-sm font-semibold text-slate-900">{preview.pipeline.join(' -> ')}</div>
                </div>
              </div>
            </div>
          ) : (
            <div className="rounded-lg border border-dashed border-slate-300 bg-slate-50 px-4 py-5 text-sm text-slate-500">
              {t('aurion.entry_select_file_preview')}
            </div>
          )}

          <Button type="button" onClick={() => void handleImportProject()} disabled={!selectedFile || busyState === 'import'}>
            {busyState === 'import' ? t('aurion.entry_importing_federating') : t('aurion.entry_import_federate')}
          </Button>

          {manifest ? (
            <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-950">
              <div className="font-semibold">{t('aurion.entry_manifest_ready')}</div>
              <div className="mt-2 grid gap-2 sm:grid-cols-2">
                <div>import_id: {manifest.import_id}</div>
                <div>source_format: {manifest.source_format || t('aurion.pipeline_na')}</div>
                <div>pipeline: {(manifest.normalized_pipeline ?? []).join(' -> ') || t('aurion.pipeline_na')}</div>
                <div>editing readiness: {String(manifest.editing_readiness?.status || 'ready')}</div>
              </div>
            </div>
          ) : null}

          {importSummary?.next ? (
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-600">
              {t('aurion.entry_next_step_template', undefined, { endpoint: String(importSummary.next.open_model_endpoint || t('aurion.entry_viewer_open')) })}
            </div>
          ) : null}
        </CardContent>
      </Card>

      <div className="xl:col-span-2">
        <div className="rounded-lg border border-slate-200 bg-white px-4 py-3 text-sm text-slate-700 shadow-sm">
          <div className="font-medium text-slate-900">{t('aurion.entry_main_entry')}</div>
          <div className="mt-1">{translateServerLabel(statusMessage)}</div>
          {errorMessage ? <div className="mt-2 text-rose-700">{translateServerLabel(errorMessage)}</div> : null}
        </div>
      </div>
    </section>
  )
}
