import React from 'react'
import { disciplineEnginesAPI } from '@/api'
import { Button, Input } from '@/components/ui'
import { useAppStore } from '@/state/appStore'
import type { RevisionSummary } from '@/types'
import { numberValue, point3, textValue } from './shared/configHelpers'
import { DisciplineWorkspace, type DisciplineResourceConfig } from './shared/DisciplineWorkspace'
import { buildJupiterBrowserSections } from './shared/disciplineBrowserBuilders'
import { useSyncedProjectField } from './shared/projectSync'
import { loadLatestPublishedRevision } from './shared/revisionContext'
import { resolveRevisionWorkspaceState } from './shared/revisionWorkspace'
import { assetElement, boxElement, resolveCatalogAssetUrl, segmentElement } from './shared/scenePrimitives'

function createResources(projectId: string, revisionId: string): DisciplineResourceConfig[] {
  const basePath = projectId && revisionId
    ? `/projects/${projectId}/revisions/${revisionId}/electrical`
    : ''

  return [
    {
      key: 'circuits',
      label: 'Circuitos',
      endpoint: basePath ? `${basePath}/circuits` : '',
      idPrefix: 'CIR',
      description: 'Circuitos revision-aware com vínculo a projeto, revisão, pontos lançados e faixa de percurso para o viewer.',
      allowDelete: false,
      extractItems: (payload) => payload?.circuits ?? [],
      fields: [
        { name: 'id', label: 'ID' },
        { name: 'floor', label: 'Pavimento', defaultValue: 'L1' },
        { name: 'panel_id', label: 'Quadro', defaultValue: 'PANEL_MAIN' },
        { name: 'voltage_v', label: 'Tensão V', type: 'number', step: '1', defaultValue: '127' },
        { name: 'power_factor', label: 'Fator de potência', type: 'number', step: '0.01', defaultValue: '0.92' },
        { name: 'demand_factor', label: 'Fator de demanda', type: 'number', step: '0.01', defaultValue: '0.85' },
        { name: 'path_start_x', label: 'X1', type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'path_start_y', label: 'Y1', type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'path_start_z', label: 'Z1', type: 'number', step: '0.1', defaultValue: '2.6' },
        { name: 'path_end_x', label: 'X2', type: 'number', step: '0.1', defaultValue: '4' },
        { name: 'path_end_y', label: 'Y2', type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'path_end_z', label: 'Z2', type: 'number', step: '0.1', defaultValue: '2.6' },
        { name: 'architecture_element_id', label: 'Elemento arquitetura', defaultValue: '' },
      ],
      buildPayload: (values) => ({
        id: textValue(values, 'id'),
        floor: textValue(values, 'floor', 'L1'),
        panel_id: textValue(values, 'panel_id', 'PANEL_MAIN'),
        voltage_v: numberValue(values, 'voltage_v', 127),
        power_factor: numberValue(values, 'power_factor', 0.92),
        demand_factor: numberValue(values, 'demand_factor', 0.85),
        path_start: point3(values, 'path_start', [0, 0, 2.6]),
        path_end: point3(values, 'path_end', [4, 0, 2.6]),
        architecture_element_id: textValue(values, 'architecture_element_id'),
      }),
      itemSummary: (item) =>
        `${item.panel_id || 'PANEL_MAIN'} | ${item.voltage_v ?? 127}V | ${item.floor || 'L1'}`,
    },
    {
      key: 'points',
      label: 'Pontos',
      endpoint: basePath ? `${basePath}/points` : '',
      idPrefix: 'PNT',
      description: 'Pontos elétricos, iluminação e tomadas com referência opcional à arquitetura para revisão por elemento.',
      allowDelete: false,
      extractItems: (payload) => payload?.points ?? [],
      fields: [
        { name: 'id', label: 'ID' },
        { name: 'floor', label: 'Pavimento', defaultValue: 'L1' },
        { name: 'point_type', label: 'Tipo', defaultValue: 'outlet' },
        { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '0.3' },
        { name: 'power_w', label: 'Carga W', type: 'number', step: '1', defaultValue: '100' },
        { name: 'voltage_v', label: 'Tensão V', type: 'number', step: '1', defaultValue: '127' },
        { name: 'circuit_id', label: 'Circuito', defaultValue: 'CIR_MAIN' },
        { name: 'architecture_element_id', label: 'Elemento arquitetura', defaultValue: '' },
      ],
      buildPayload: (values) => ({
        id: textValue(values, 'id'),
        floor: textValue(values, 'floor', 'L1'),
        point_type: textValue(values, 'point_type', 'outlet'),
        position: point3(values, 'position', [0, 0, 0.3]),
        power_w: numberValue(values, 'power_w', 100),
        voltage_v: numberValue(values, 'voltage_v', 127),
        circuit_id: textValue(values, 'circuit_id', 'CIR_MAIN'),
        architecture_element_id: textValue(values, 'architecture_element_id'),
      }),
      itemSummary: (item) =>
        `${item.point_type || 'outlet'} | ${item.power_w ?? 0}W | circuito ${item.circuit_id || 'n/a'}`,
    },
    {
      key: 'conduits',
      label: 'Condutos',
      endpoint: basePath ? `${basePath}/condutos` : '',
      idPrefix: 'CDT',
      description: 'Condutos lineares conectando circuitos, com geometria e diâmetro mínimos para dimensionamento e compatibilização.',
      allowDelete: false,
      extractItems: (payload) => payload?.conduits ?? [],
      fields: [
        { name: 'id', label: 'ID' },
        { name: 'floor', label: 'Pavimento', defaultValue: 'L1' },
        { name: 'start_x', label: 'X1', type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'start_y', label: 'Y1', type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'start_z', label: 'Z1', type: 'number', step: '0.1', defaultValue: '2.6' },
        { name: 'end_x', label: 'X2', type: 'number', step: '0.1', defaultValue: '4' },
        { name: 'end_y', label: 'Y2', type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'end_z', label: 'Z2', type: 'number', step: '0.1', defaultValue: '2.6' },
        { name: 'diameter_mm', label: 'Diâmetro mm', type: 'number', step: '1', defaultValue: '25' },
        { name: 'circuit_id', label: 'Circuito', defaultValue: 'CIR_MAIN' },
        { name: 'architecture_element_id', label: 'Elemento arquitetura', defaultValue: '' },
      ],
      buildPayload: (values) => ({
        id: textValue(values, 'id'),
        floor: textValue(values, 'floor', 'L1'),
        start: point3(values, 'start', [0, 0, 2.6]),
        end: point3(values, 'end', [4, 0, 2.6]),
        diameter_mm: numberValue(values, 'diameter_mm', 25),
        circuit_id: textValue(values, 'circuit_id', 'CIR_MAIN'),
        architecture_element_id: textValue(values, 'architecture_element_id'),
      }),
      itemSummary: (item) =>
        `${item.circuit_id || 'CIR_MAIN'} | diam ${item.diameter_mm ?? 25}mm`,
    },
  ]
}

function metrics(summary: any, itemsByResource: Record<string, any[]>) {
  const counts = summary?.summary?.counts ?? summary?.counts ?? {}
  const materials = summary?.materials ?? summary?.summary?.materials ?? {}
  const connectionFeedback = summary?.summary?.connection_feedback ?? {}
  return [
    { label: 'Circuitos', value: String(counts.circuits ?? itemsByResource.circuits?.length ?? 0) },
    { label: 'Pontos', value: String(counts.points ?? itemsByResource.points?.length ?? 0) },
    { label: 'Condutos', value: String(counts.conduits ?? itemsByResource.conduits?.length ?? 0) },
    { label: 'Carga instalada', value: `${Number(materials.installed_power_w ?? 0).toFixed(0)} W` },
    { label: 'Condutor estimado', value: `${Number(materials.estimated_conductor_length_m ?? 0).toFixed(1)} m` },
    {
      label: 'Pontos ligados',
      value: `${Number(connectionFeedback.connected_point_count ?? 0)}/${Number(connectionFeedback.point_count ?? 0)}`,
    },
    { label: 'Ligação', value: String(connectionFeedback.status ?? 'pending') },
  ]
}

function buildScene(itemsByResource: Record<string, any[]>) {
  const circuits = itemsByResource.circuits ?? []
  const points = itemsByResource.points ?? []
  const conduits = itemsByResource.conduits ?? []

  const elements = [
    ...circuits.map((item) =>
      segmentElement(
        String(item.id),
        'circuit',
        item.path_start,
        item.path_end,
        0.08,
        0.08,
        item
      )
    ),
    ...points.map((item) => {
      const assetUrl = resolveCatalogAssetUrl(item)
      const type =
        item.point_type === 'light' ? 'light' : item.point_type === 'outlet' ? 'outlet' : 'electrical-point'
      const position: [number, number, number] = [
        Number(item.position?.[0] ?? 0),
        Number(item.position?.[1] ?? 0),
        Number(item.position?.[2] ?? 0),
      ]
      const scale: [number, number, number] =
        item.point_type === 'light' ? [0.35, 0.35, 0.08] : [0.14, 0.1, 0.14]
      return assetUrl
        ? assetElement(String(item.id), type, assetUrl, position, scale, 0, item)
        : boxElement(String(item.id), type, position, scale, 0, item)
    }),
    ...conduits.map((item) =>
      segmentElement(
        String(item.id),
        'conduit',
        item.start,
        item.end,
        Math.max(0.05, Number(item.diameter_mm ?? 25) / 1000),
        Math.max(0.05, Number(item.diameter_mm ?? 25) / 1000),
        item
      )
    ),
  ]

  return { elements, totalElements: elements.length }
}

export const ElectricalModule: React.FC = () => {
  const currentProject = useAppStore((state) => state.currentProject)
  const setProject = useAppStore((state) => state.setProject)
  const [projectId, setProjectId] = React.useState(currentProject?.id || '')
  const [revisionId, setRevisionId] = React.useState('')
  const [latestRevision, setLatestRevision] = React.useState<RevisionSummary | null>(null)
  const [statusMessage, setStatusMessage] = React.useState(
    'Selecione um project_id e uma revisão real para abrir o authoring de Jupiter com circuitos, pontos, condutos e quadro visível na revisão ativa.'
  )
  const [errorMessage, setErrorMessage] = React.useState('')
  const [loadingRevision, setLoadingRevision] = React.useState(false)

  useSyncedProjectField(currentProject?.id, setProjectId)
  useSyncedProjectField(currentProject?.revisionId, setRevisionId)

  const refreshProjectContext = React.useCallback(async () => {
    if (!projectId) {
      setLatestRevision(null)
      setRevisionId('')
      setErrorMessage('')
      return
    }

    setLoadingRevision(true)
    const result = await loadLatestPublishedRevision(projectId)
    setLoadingRevision(false)
    if (result.error) {
      setLatestRevision(null)
      setRevisionId('')
      setErrorMessage(result.error || 'Nao foi possivel resolver a revisao ativa do projeto.')
      return
    }

    setLatestRevision(result.latestRevision)
    const nextRevisionId = result.revisionId
    setRevisionId((current) => current || nextRevisionId || '')
    if (nextRevisionId && currentProject?.id === projectId && currentProject.revisionId !== nextRevisionId) {
      setProject({
        ...currentProject,
        revisionId: nextRevisionId,
      })
    }
    setErrorMessage('')
  }, [currentProject, projectId, setProject])

  const applyLatestRevision = React.useCallback(() => {
    const nextRevisionId = latestRevision?.revision_id || ''
    if (!nextRevisionId) {
      return
    }

    setRevisionId(nextRevisionId)
    if (currentProject?.id === projectId && currentProject.revisionId !== nextRevisionId) {
      setProject({
        ...currentProject,
        revisionId: nextRevisionId,
      })
    }
    setErrorMessage('')
    setStatusMessage(`Revisao ${nextRevisionId} aplicada ao workspace de Jupiter.`)
  }, [currentProject, latestRevision?.revision_id, projectId, setProject])

  React.useEffect(() => {
    void refreshProjectContext()
  }, [refreshProjectContext])

  React.useEffect(() => {
    if (currentProject?.id === projectId && revisionId && currentProject.revisionId !== revisionId) {
      setProject({
        ...currentProject,
        revisionId,
      })
    }
  }, [currentProject, projectId, revisionId, setProject])

  const workspaceReady = Boolean(projectId && revisionId)
  const resources = React.useMemo(() => createResources(projectId, revisionId), [projectId, revisionId])
  const workspaceState = React.useMemo(
    () =>
      resolveRevisionWorkspaceState({
        moduleLabel: 'Jupiter',
        projectId,
        revisionId,
        latestRevision,
        loadingRevision,
        errorMessage,
        missingProjectDetail: 'Informe ou abra um project_id real antes de lancar circuitos, pontos e paineis.',
        missingRevisionDetail:
          'Publique uma revisao valida da arquitetura ou escolha uma revisao existente antes do authoring revision-aware.',
        onRefresh: () => void refreshProjectContext(),
        onUseLatestRevision: latestRevision ? applyLatestRevision : undefined,
      }),
    [applyLatestRevision, errorMessage, latestRevision, loadingRevision, projectId, refreshProjectContext, revisionId]
  )

  return (
    <div className="flex h-full min-h-0 flex-col bg-slate-50">
      <div className="border-b border-slate-200 bg-white px-5 py-4">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <h2 className="text-xl font-semibold text-slate-900">Jupiter</h2>
            <p className="text-sm text-slate-600">
              Authoring revision-aware de elétrica com fluxo de pontos, circuitos, condutos, quadro, visibilidade de painel e feedback técnico de confiança.
            </p>
          </div>
          <div className="grid gap-2 md:grid-cols-[180px_160px_auto]">
            <Input value={projectId} placeholder="project_id" onChange={(event) => setProjectId(event.target.value)} />
            <Input value={revisionId} placeholder="revision_id" onChange={(event) => setRevisionId(event.target.value)} />
            <Button type="button" variant="outline" onClick={() => void refreshProjectContext()} disabled={loadingRevision}>
              {loadingRevision ? 'Atualizando...' : 'Atualizar revisão'}
            </Button>
          </div>
        </div>
        <div className="mt-3 flex flex-wrap gap-3 text-xs text-slate-500">
          <span>Projeto: {projectId || 'n/a'}</span>
          <span>Revisão ativa: {revisionId || latestRevision?.revision_id || 'n/a'}</span>
          <span>Última revisão publicada: {latestRevision?.revision_id || 'n/a'}</span>
        </div>
        {statusMessage ? <p className="mt-2 text-sm text-sky-700">{statusMessage}</p> : null}
        {errorMessage ? <p className="mt-2 text-sm text-rose-700">{errorMessage}</p> : null}
      </div>

      <div className="min-h-0 flex-1">
        <DisciplineWorkspace
          title="Jupiter"
          subtitle="Cada entidade nasce vinculada a project_id, revision_id e discipline = electrical, pronta para authoring espacial, comentários, aprovação e trilha por shared element."
          projectId={projectId}
          revisionId={revisionId}
          summaryEndpoint={workspaceReady ? `/electrical/project/${projectId}/summary?revision_id=${encodeURIComponent(revisionId)}` : undefined}
          uiMode="minimal"
          workspaceReady={workspaceReady}
          workspaceDisabledReason="Informe um project_id válido e uma revisão existente antes de lançar ou revisar Jupiter na camada revision-aware."
          workspaceState={workspaceState}
          resources={resources}
          authoringKit={{
            createTools: ['Ponto elétrico', 'Circuito', 'Conduto', 'Quadro'],
            modifyTools: ['Mover ponto', 'Ajustar rota', 'Snap em referência', 'Reorganizar circuito'],
            analyzeTools: ['Painel / schedule', 'Queda de tensão', 'Consistência', 'Warnings ABNT'],
            defaultMode: 'editar circuitos e pontos com quadro visível',
            spatialEditingHint: 'Jupiter usa o viewer como entrada principal: selecione, mova, ajuste percurso e valide painel/circuito antes de consolidar o dimensionamento.',
          }}
          buildScene={buildScene}
          getMetrics={metrics}
          getBrowserSections={({ summaryPayload, itemsByResource }) =>
            buildJupiterBrowserSections(summaryPayload, itemsByResource)
          }
          renderAuxPanel={({ summaryPayload, reloadWorkspace, itemsByResource, selectedViewerElement }) => (
            <div className="space-y-3 text-sm text-slate-600">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <div className="font-medium text-slate-900">Fluxo de circuitos e painéis</div>
                  <div>
                    Painel, circuito, conduto e ponto ficam no mesmo contexto de authoring para que a seleção no viewer guie o ajuste técnico e não apenas o cadastro.
                  </div>
                </div>
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  onClick={async () => {
                    if (!workspaceReady) {
                      setErrorMessage('Resolva project_id e revision_id antes de iniciar a disciplina eletrica.')
                      return
                    }
                    const response = await disciplineEnginesAPI.createElectricalProject(projectId, revisionId, { level_id: 'L1' })
                    if (response.error) {
                      setErrorMessage(response.error)
                      return
                    }
                    setStatusMessage('Projeto eletrico inicial criado com quadro principal.')
                    setErrorMessage('')
                    await reloadWorkspace()
                  }}
                >
                  Criar base
                </Button>
                <Button
                  type="button"
                  size="sm"
                  onClick={async () => {
                    if (!workspaceReady) {
                      setErrorMessage('Resolva project_id e revision_id antes de dimensionar.')
                      return
                    }
                    const response = await disciplineEnginesAPI.dimensionElectricalProject(projectId, revisionId)
                    if (response.error) {
                      setErrorMessage(response.error)
                      return
                    }
                    setStatusMessage('Dimensionamento elétrico executado na revisão ativa.')
                    setErrorMessage('')
                    await reloadWorkspace()
                  }}
                >
                  Dimensionar
                </Button>
                <div className="w-full rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-600">
                  Circuitos: {itemsByResource.circuits?.length ?? 0} | pontos: {itemsByResource.points?.length ?? 0} | condutos: {itemsByResource.conduits?.length ?? 0} | painel schedule:{' '}
                  {Number(summaryPayload?.summary?.panel_schedule_count ?? 0)}
                </div>
              </div>
              <div>
                Seleção ativa: {selectedViewerElement ? `${String(selectedViewerElement.id)} | ${String(selectedViewerElement.type || 'elemento')}` : 'nenhuma'}.
              </div>
              <div>
                Último processamento: {String(summaryPayload?.last_dimensioning?.computed_at || 'ainda não executado')}
              </div>
              <div>
                Referências de arquitetura válidas: {Number(summaryPayload?.summary?.architecture_reference_count ?? 0)} de{' '}
                {Number(summaryPayload?.summary?.architecture_available_count ?? 0)} elementos disponíveis.
              </div>
              <div>
                Dependências estruturais mapeadas: {Number(summaryPayload?.summary?.structural_dependency_count ?? 0)} elementos.
              </div>
              <div>
                Conexão: {String(summaryPayload?.summary?.connection_feedback?.status || 'pending')} | pontos conectados:{' '}
                {Number(summaryPayload?.summary?.connection_feedback?.connected_point_count ?? 0)}/
                {Number(summaryPayload?.summary?.connection_feedback?.point_count ?? 0)} | circuitos roteados:{' '}
                {Number(summaryPayload?.summary?.connection_feedback?.routed_circuit_count ?? 0)}/
                {Number(summaryPayload?.summary?.connection_feedback?.circuit_count ?? 0)}
              </div>
              <div
                className={`rounded-lg border px-3 py-2 text-xs ${
                  String(summaryPayload?.summary?.circuit_consistency_status || 'warning') === 'pass'
                    ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
                    : 'border-amber-200 bg-amber-50 text-amber-800'
                }`}
              >
                {String(summaryPayload?.summary?.circuit_consistency_message || 'Dimensione os circuitos para consolidar quadro, visibilidade de painel e coerência elétrica.')}
              </div>
            </div>
          )}
        />
      </div>
    </div>
  )
}
