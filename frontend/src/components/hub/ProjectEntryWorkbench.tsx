import React from 'react'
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
    return 'Projeto Importado'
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
    destination: format === 'IFC' ? 'Federacao + Vesta authoring' : 'Federacao + overlay de referencia no Mercurio',
    pipeline:
      format === 'IFC'
        ? ['Preview', 'Import', 'Open in Vesta', 'Publish federation']
        : ['Preview', 'Reference normalization', 'Open overlay', 'Publish federation'],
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
  const currentProject = useAppStore((state) => state.currentProject)
  const setProject = useAppStore((state) => state.setProject)
  const setActiveModule = useAppStore((state) => state.setActiveModule)
  const setViewMode = useAppStore((state) => state.setViewMode)
  const setEditMode = useAppStore((state) => state.setEditMode)
  const pushLog = useRuntimeFeedbackStore((state) => state.pushLog)
  const pushToast = useRuntimeFeedbackStore((state) => state.pushToast)
  const [projectName, setProjectName] = React.useState(currentProject?.name || 'Novo Projeto')
  const [selectedFile, setSelectedFile] = React.useState<File | null>(null)
  const [preview, setPreview] = React.useState<ImportPreview | null>(null)
  const [manifest, setManifest] = React.useState<IFCImportManifest | null>(null)
  const [importSummary, setImportSummary] = React.useState<IFCImportResponse | null>(null)
  const [busyState, setBusyState] = React.useState<EntryBusyState>('')
  const [statusMessage, setStatusMessage] = React.useState(
    'Escolha entre criar um projeto authoring no Vesta ou importar IFC, RVT, SKP, DWG/DWF para federação imediata.'
  )
  const [errorMessage, setErrorMessage] = React.useState('')

  React.useEffect(() => {
    setPreview(buildPreview(selectedFile))
    if (selectedFile && (!projectName || projectName === 'Novo Projeto' || projectName === currentProject?.name)) {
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
      name: projectName.trim() || 'Novo Projeto',
      description: 'Projeto criado pela entrada principal do Product Hub.',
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
            name: response.data?.name || projectName || 'Novo Projeto',
            description: 'Projeto criado pela entrada principal do Product Hub.',
            created_at: response.data?.created_at || new Date().toISOString(),
          }
        : null)
    if (response.error || !projectPayload) {
      setBusyState('')
      setErrorMessage(response.error || 'Nao foi possivel criar o projeto real para abrir o Vesta.')
      pushToast({
        source: 'project-entry',
        level: 'error',
        message: response.error || 'Nao foi possivel criar o projeto real para abrir o Vesta.',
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
      setErrorMessage(`Falha ao carregar a cena inicial do Vesta: ${sceneResponse.error}`)
      pushToast({
        source: 'project-entry',
        level: 'error',
        message: `Falha ao carregar a cena inicial do Vesta: ${sceneResponse.error}`,
      })
      return
    }

    openProjectInVesta(project)
    setStatusMessage(`Projeto ${project.name} criado. Vesta aberto com canvas authoring pronto.`)
    pushLog({
      source: 'project-entry',
      level: 'success',
      message: `create project ready: ${project.id}`,
    })
  }

  const handleImportProject = async () => {
    if (!selectedFile) {
      setErrorMessage('Selecione um arquivo IFC, RVT, SKP, DWG ou DWF antes de importar.')
      return
    }

    setBusyState('import')
    setErrorMessage('')
    setManifest(null)
    setImportSummary(null)

    const projectResponse = await projectsAPI.createProject({
      name: projectName.trim() || formatNameAsProject(selectedFile.name),
      description: `Projeto importado via ${selectedFile.name}.`,
      metadata: {
        source: 'project_entry_workbench',
        mode: 'import',
        import_filename: selectedFile.name,
      },
    })

    if (projectResponse.error && !projectResponse.data?.project_id && !projectResponse.data?.project) {
      setBusyState('')
      setErrorMessage(projectResponse.error || 'Nao foi possivel criar o projeto para o import.')
      return
    }

    const project = mapProjectRecordToAppProject(
      projectResponse.data?.project ?? {
        id: projectResponse.data?.project_id || `prj_import_${Date.now().toString(36)}`,
        project_id: projectResponse.data?.project_id || `prj_import_${Date.now().toString(36)}`,
        name: projectResponse.data?.name || projectName || formatNameAsProject(selectedFile.name),
        description: `Projeto importado via ${selectedFile.name}.`,
        created_at: projectResponse.data?.created_at || new Date().toISOString(),
      }
    )

    const importResponse = await mercurioAPI.importFile(selectedFile)
    if (importResponse.error || !importResponse.data) {
      setBusyState('')
      setErrorMessage(importResponse.error || 'Falha ao importar arquivo.')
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
      `${selectedFile.name} entrou no Mercurio, disciplina ${detectedDiscipline} detectada e federação pronta para revisão.`
    )
    pushToast({
      source: 'project-entry',
      level: 'success',
      message: `Import ${sourceFormat.toUpperCase()} publicado com revisão ${revisionId || 'ativa'} no workspace.`,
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
          <CardTitle className="text-lg">Criar projeto</CardTitle>
          <CardDescription>
            Entrada direta no Vesta authoring com cena inicial, grid e contexto persistente entre módulos.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <label className="block space-y-1">
            <span className="text-xs font-medium uppercase tracking-wide text-slate-500">Nome do projeto</span>
            <Input value={projectName} onChange={(event) => setProjectName(event.target.value)} />
          </label>
          <div className="grid gap-2 sm:grid-cols-3">
            <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-3">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">Destino</div>
              <div className="mt-1 text-sm font-semibold text-slate-900">Vesta</div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-3">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">Canvas</div>
              <div className="mt-1 text-sm font-semibold text-slate-900">2D + authoring</div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-3">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">Contexto</div>
              <div className="mt-1 text-sm font-semibold text-slate-900">project_id persistente</div>
            </div>
          </div>
          <Button type="button" onClick={() => void handleCreateProject()} disabled={busyState === 'create'}>
            {busyState === 'create' ? 'Criando projeto...' : 'Abrir no Vesta'}
          </Button>
        </CardContent>
      </Card>

      <Card className="border-slate-200 shadow-sm">
        <CardHeader className="pb-4">
          <CardTitle className="text-lg">Importar projeto</CardTitle>
          <CardDescription>
            Wizard curto para IFC, RVT, SKP, DWG/DWF com detecção de disciplina e publicação automática na federação.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <label className="block space-y-1">
            <span className="text-xs font-medium uppercase tracking-wide text-slate-500">Arquivo</span>
            <Input
              type="file"
              accept=".ifc,.rvt,.skp,.dwg,.dwf"
              onChange={(event) => setSelectedFile(event.target.files?.[0] ?? null)}
            />
          </label>

          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
            <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">Formatos suportados</div>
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
                    preview antes do import | {preview.sizeLabel} | {preview.format}
                  </div>
                </div>
                <span className="rounded-full border border-sky-200 bg-sky-50 px-2 py-1 text-xs font-semibold uppercase tracking-wide text-sky-700">
                  {preview.discipline}
                </span>
              </div>
              <div className="mt-3 grid gap-2 sm:grid-cols-2">
                <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
                  <div className="text-[11px] uppercase tracking-wide text-slate-500">Destino</div>
                  <div className="mt-1 text-sm font-semibold text-slate-900">{preview.destination}</div>
                </div>
                <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2">
                  <div className="text-[11px] uppercase tracking-wide text-slate-500">Pipeline</div>
                  <div className="mt-1 text-sm font-semibold text-slate-900">{preview.pipeline.join(' -> ')}</div>
                </div>
              </div>
            </div>
          ) : (
            <div className="rounded-lg border border-dashed border-slate-300 bg-slate-50 px-4 py-5 text-sm text-slate-500">
              Selecione um arquivo para abrir o preview do import antes de publicar na federação.
            </div>
          )}

          <Button type="button" onClick={() => void handleImportProject()} disabled={!selectedFile || busyState === 'import'}>
            {busyState === 'import' ? 'Importando e federando...' : 'Importar e federar'}
          </Button>

          {manifest ? (
            <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-950">
              <div className="font-semibold">Manifest pronto para coordenação</div>
              <div className="mt-2 grid gap-2 sm:grid-cols-2">
                <div>import_id: {manifest.import_id}</div>
                <div>source_format: {manifest.source_format || 'n/a'}</div>
                <div>pipeline: {(manifest.normalized_pipeline ?? []).join(' -> ') || 'n/a'}</div>
                <div>editing readiness: {String(manifest.editing_readiness?.status || 'ready')}</div>
              </div>
            </div>
          ) : null}

          {importSummary?.next ? (
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-600">
              Proximo passo canonico: {String(importSummary.next.open_model_endpoint || 'viewer open')} + publish no modelo federado.
            </div>
          ) : null}
        </CardContent>
      </Card>

      <div className="xl:col-span-2">
        <div className="rounded-lg border border-slate-200 bg-white px-4 py-3 text-sm text-slate-700 shadow-sm">
          <div className="font-medium text-slate-900">Entrada principal do produto</div>
          <div className="mt-1">{statusMessage}</div>
          {errorMessage ? <div className="mt-2 text-rose-700">{errorMessage}</div> : null}
        </div>
      </div>
    </section>
  )
}
