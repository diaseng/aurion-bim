import React from 'react'
import { disciplineEnginesAPI } from '@/api'
import { Button, Input } from '@/components/ui'
import { useAppStore } from '@/state/appStore'
import type { RevisionSummary } from '@/types'
import { numberValue, point3, textValue } from './shared/configHelpers'
import { DisciplineWorkspace, type DisciplineResourceConfig } from './shared/DisciplineWorkspace'
import { buildNetunoBrowserSections } from './shared/disciplineBrowserBuilders'
import { useSyncedProjectField } from './shared/projectSync'
import { loadLatestPublishedRevision } from './shared/revisionContext'
import { resolveRevisionWorkspaceState } from './shared/revisionWorkspace'
import { assetElement, boxElement, resolveCatalogAssetUrl, segmentElement } from './shared/scenePrimitives'

function createResources(projectId: string, revisionId: string): DisciplineResourceConfig[] {
  const endpoint = projectId && revisionId
    ? `/projects/${projectId}/revisions/${revisionId}/hydraulic/network`
    : ''

  return [
    {
      key: 'networks',
      label: 'Redes',
      endpoint,
      idPrefix: 'HYD',
      description: 'Rede hidráulica revision-aware com trechos, reservatório, bomba e ponto de consumo em um payload coeso para cálculo e revisão.',
      allowDelete: false,
      extractItems: (payload) => payload?.networks ?? [],
      fields: [
        { name: 'id', label: 'ID' },
        { name: 'floor', label: 'Pavimento', defaultValue: 'L1' },
        { name: 'network_type', label: 'Sistema', defaultValue: 'cold_water' },
        { name: 'start_x', label: 'X1', type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'start_y', label: 'Y1', type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'start_z', label: 'Z1', type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'end_x', label: 'X2', type: 'number', step: '0.1', defaultValue: '5' },
        { name: 'end_y', label: 'Y2', type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'end_z', label: 'Z2', type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'diameter_mm', label: 'Diametro mm', type: 'number', step: '1', defaultValue: '32' },
        { name: 'fixture_flow_lpm', label: 'Vazao ponto lpm', type: 'number', step: '0.1', defaultValue: '6' },
        { name: 'pump_head_m', label: 'Altura bomba m', type: 'number', step: '0.1', defaultValue: '12' },
        { name: 'reservoir_capacity_l', label: 'Reservatorio L', type: 'number', step: '10', defaultValue: '1500' },
        { name: 'architecture_element_id', label: 'Elemento arquitetura', defaultValue: '' },
      ],
      buildPayload: (values) => ({
        id: textValue(values, 'id'),
        floor: textValue(values, 'floor', 'L1'),
        network_type: textValue(values, 'network_type', 'cold_water'),
        segments: [
          {
            id: `${textValue(values, 'id', 'HYD_NET')}_PIPE`,
            start: point3(values, 'start', [0, 0, 0]),
            end: point3(values, 'end', [5, 0, 0]),
            diameter_mm: numberValue(values, 'diameter_mm', 32),
            architecture_element_id: textValue(values, 'architecture_element_id'),
          },
        ],
        reservoirs: [
          {
            id: `${textValue(values, 'id', 'HYD_NET')}_RES`,
            position: [0, 0, 3],
            capacity_l: numberValue(values, 'reservoir_capacity_l', 1500),
            elevation_m: 3,
          },
        ],
        pumps: [
          {
            id: `${textValue(values, 'id', 'HYD_NET')}_PUMP`,
            position: [0.5, 0, 0],
            flow_rate_m3h: 2.5,
            head_m: numberValue(values, 'pump_head_m', 12),
            power_kw: 0.75,
          },
        ],
        fixtures: [
          {
            id: `${textValue(values, 'id', 'HYD_NET')}_FXT`,
            fixture_type: 'tap',
            position: point3(values, 'end', [5, 0, 0]),
            flow_lpm: numberValue(values, 'fixture_flow_lpm', 6),
            architecture_element_id: textValue(values, 'architecture_element_id'),
          },
        ],
      }),
      itemSummary: (item) =>
        `${item.network_type || 'cold_water'} | demanda ${item.analysis?.demand_lpm ?? 0} lpm | pressao ${item.analysis?.available_pressure_m ?? 0} m`,
    },
  ]
}

function metrics(summary: any, itemsByResource: Record<string, any[]>) {
  const verticalLogic = summary?.summary?.vertical_logic ?? {}
  return [
    { label: 'Redes', value: String(summary?.summary?.count ?? itemsByResource.networks?.length ?? 0) },
    { label: 'Demanda', value: `${Number(summary?.summary?.demand_lpm ?? 0).toFixed(1)} lpm` },
    { label: 'Pressao disponivel', value: `${Number(summary?.summary?.available_pressure_m ?? 0).toFixed(1)} m` },
    { label: 'Pressao requerida', value: `${Number(summary?.summary?.required_pressure_m ?? 0).toFixed(1)} m` },
    { label: 'Arquitetura', value: String(summary?.summary?.architecture_available_count ?? 0) },
    { label: 'Trechos verticais', value: String(verticalLogic.vertical_segment_count ?? 0) },
    { label: 'Lógica vertical', value: String(verticalLogic.status ?? 'pending') },
  ]
}

function buildScene(itemsByResource: Record<string, any[]>) {
  const networks = itemsByResource.networks ?? []
  const elements = networks.flatMap((network) => [
    ...(network.segments ?? []).map((segment: any) =>
      segmentElement(
        String(segment.id),
        'pipe',
        segment.start,
        segment.end,
        Math.max(0.05, Number(segment.diameter_mm ?? 32) / 1000),
        Math.max(0.05, Number(segment.diameter_mm ?? 32) / 1000),
        { ...segment, discipline: 'hydraulic' }
      )
    ),
    ...(network.reservoirs ?? []).map((reservoir: any) => {
      const item = { ...reservoir, discipline: 'hydraulic' }
      const assetUrl = resolveCatalogAssetUrl(item)
      const position: [number, number, number] = [
        Number(reservoir.position?.[0] ?? 0),
        Number(reservoir.position?.[1] ?? 0),
        Number(reservoir.position?.[2] ?? 0) + 0.75,
      ]
      const scale: [number, number, number] = [1.2, 1.2, 1.5]
      return assetUrl
        ? assetElement(String(reservoir.id), 'reservoir', assetUrl, position, scale, 0, item)
        : boxElement(String(reservoir.id), 'reservoir', position, scale, 0, item)
    }),
    ...(network.pumps ?? []).map((pump: any) => {
      const item = { ...pump, discipline: 'hydraulic' }
      const assetUrl = resolveCatalogAssetUrl(item)
      const position: [number, number, number] = [
        Number(pump.position?.[0] ?? 0),
        Number(pump.position?.[1] ?? 0),
        Number(pump.position?.[2] ?? 0) + 0.2,
      ]
      const scale: [number, number, number] = [0.6, 0.6, 0.4]
      return assetUrl
        ? assetElement(String(pump.id), 'pump', assetUrl, position, scale, 0, item)
        : boxElement(String(pump.id), 'pump', position, scale, 0, item)
    }),
    ...(network.fixtures ?? []).map((fixture: any) => {
      const item = { ...fixture, discipline: 'hydraulic' }
      const assetUrl = resolveCatalogAssetUrl(item)
      const position: [number, number, number] = [
        Number(fixture.position?.[0] ?? 0),
        Number(fixture.position?.[1] ?? 0),
        Number(fixture.position?.[2] ?? 0) + 0.1,
      ]
      const scale: [number, number, number] = [0.16, 0.16, 0.2]
      return assetUrl
        ? assetElement(String(fixture.id), 'hydraulic-fixture', assetUrl, position, scale, 0, item)
        : boxElement(String(fixture.id), 'hydraulic-fixture', position, scale, 0, item)
    }),
  ])

  return { elements, totalElements: elements.length }
}

export const HydraulicModule: React.FC = () => {
  const currentProject = useAppStore((state) => state.currentProject)
  const setProject = useAppStore((state) => state.setProject)
  const [projectId, setProjectId] = React.useState(currentProject?.id || '')
  const [revisionId, setRevisionId] = React.useState('')
  const [latestRevision, setLatestRevision] = React.useState<RevisionSummary | null>(null)
  const [statusMessage, setStatusMessage] = React.useState(
    'Use uma revisão real para abrir Netuno com pipe path authoring, fixtures, scheme vertical e feedback de pressão na revisão ativa.'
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
    setStatusMessage(`Revisao ${nextRevisionId} aplicada ao workspace de Netuno.`)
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
        moduleLabel: 'Netuno',
        projectId,
        revisionId,
        latestRevision,
        loadingRevision,
        errorMessage,
        missingProjectDetail: 'Informe ou abra um project_id real antes de dimensionar redes, fixtures, reservatorios e bombas.',
        missingRevisionDetail:
          'Publique uma revisao valida da arquitetura antes de calcular ou editar a disciplina hidraulica.',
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
            <h2 className="text-xl font-semibold text-slate-900">Netuno</h2>
            <p className="text-sm text-slate-600">
              Authoring revision-aware de hidráulica com pipe path, fixtures, colunas, schemes verticais e leitura de confiança por rede.
            </p>
          </div>
          <div className="grid gap-2 md:grid-cols-[180px_160px_auto]">
            <Input value={projectId} placeholder="project_id" onChange={(event) => setProjectId(event.target.value)} />
            <Input value={revisionId} placeholder="revision_id" onChange={(event) => setRevisionId(event.target.value)} />
            <Button type="button" variant="outline" onClick={() => void refreshProjectContext()} disabled={loadingRevision}>
              {loadingRevision ? 'Atualizando...' : 'Atualizar revisao'}
            </Button>
          </div>
        </div>
        <div className="mt-3 flex flex-wrap gap-3 text-xs text-slate-500">
          <span>Projeto: {projectId || 'n/a'}</span>
          <span>Revisao ativa: {revisionId || latestRevision?.revision_id || 'n/a'}</span>
          <span>Ultima revisao publicada: {latestRevision?.revision_id || 'n/a'}</span>
        </div>
        {statusMessage ? <p className="mt-2 text-sm text-sky-700">{statusMessage}</p> : null}
        {errorMessage ? <p className="mt-2 text-sm text-rose-700">{errorMessage}</p> : null}
      </div>

      <div className="min-h-0 flex-1">
        <DisciplineWorkspace
          title="Netuno"
          subtitle="Cada rede nasce vinculada a project_id, revision_id e discipline = hydraulic, pronta para authoring espacial, comentários, aprovação e rastreio por shared element."
          projectId={projectId}
          revisionId={revisionId}
          summaryEndpoint={workspaceReady ? `/hydraulic/project/${projectId}/summary?revision_id=${encodeURIComponent(revisionId)}` : undefined}
          uiMode="minimal"
          workspaceReady={workspaceReady}
          workspaceDisabledReason="Informe um project_id valido e uma revisao existente antes de calcular a disciplina hidraulica."
          workspaceState={workspaceState}
          resources={resources}
          authoringKit={{
            createTools: ['Trecho', 'Fixture', 'Reservatório', 'Bomba'],
            modifyTools: ['Mover trecho', 'Snap vertical', 'Ajustar diâmetro', 'Reencaminhar rede'],
            analyzeTools: ['Schemes', 'Pressão', 'Dimensionamento', 'Warnings'],
            defaultMode: 'editar pipe path e fixtures com scheme visível',
            spatialEditingHint: 'Netuno usa seleção, move e snap para refinar a rede no espaço antes do recálculo, deixando a leitura vertical e os conflitos visíveis no próprio authoring.',
          }}
          buildScene={buildScene}
          getMetrics={metrics}
          getBrowserSections={({ summaryPayload, itemsByResource }) =>
            buildNetunoBrowserSections(summaryPayload, itemsByResource)
          }
          renderAuxPanel={({ summaryPayload, reloadWorkspace, itemsByResource, selectedViewerElement }) => (
            <div className="space-y-3 text-sm text-slate-600">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="font-medium text-slate-900">Fluxo de rede e scheme vertical</div>
                <div className="flex flex-wrap gap-2">
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    onClick={async () => {
                      if (!workspaceReady) {
                        setErrorMessage('Resolva project_id e revision_id antes de iniciar a hidraulica.')
                        return
                      }
                      const response = await disciplineEnginesAPI.createHydraulicProject(projectId, revisionId, { level_id: 'L1' })
                      if (response.error) {
                        setErrorMessage(response.error)
                        return
                      }
                      setStatusMessage('Projeto hidraulico inicial criado na revisao ativa.')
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
                        setErrorMessage('Resolva project_id e revision_id antes de dimensionar a rede.')
                        return
                      }
                      const response = await disciplineEnginesAPI.dimensionHydraulicProject(projectId, revisionId)
                      if (response.error) {
                        setErrorMessage(response.error)
                        return
                      }
                      setStatusMessage('Resumo hidraulico recalculado com schemes e material list.')
                      setErrorMessage('')
                      await reloadWorkspace()
                    }}
                  >
                    Dimensionar
                  </Button>
                </div>
              </div>
              <div>
                Seleção ativa: {selectedViewerElement ? `${String(selectedViewerElement.id)} | ${String(selectedViewerElement.type || 'elemento')}` : 'nenhuma'}.
              </div>
              <div>
                Pressao disponivel: {Number(summaryPayload?.summary?.available_pressure_m ?? 0).toFixed(1)} m | requerida:{' '}
                {Number(summaryPayload?.summary?.required_pressure_m ?? 0).toFixed(1)} m
              </div>
              <div>
                Redes: {itemsByResource.networks?.length ?? 0} | colunas: {Number(summaryPayload?.summary?.column_count ?? 0)} | schemes:{' '}
                {Number(summaryPayload?.summary?.scheme_count ?? 0)}
              </div>
              <div>
                Vertical: {String(summaryPayload?.summary?.vertical_logic?.status || 'pending')} | trechos verticais:{' '}
                {Number(summaryPayload?.summary?.vertical_logic?.vertical_segment_count ?? 0)} | fixtures ligados:{' '}
                {Number(summaryPayload?.summary?.vertical_logic?.connected_fixture_count ?? 0)}/
                {Number(summaryPayload?.summary?.vertical_logic?.fixture_count ?? 0)}
              </div>
              <div
                className={`rounded-lg border px-3 py-2 text-xs ${
                  String(summaryPayload?.summary?.dimensioning_status || 'warning') === 'pass'
                    ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
                    : 'border-amber-200 bg-amber-50 text-amber-800'
                }`}
              >
                {String(summaryPayload?.summary?.dimensioning_message || 'Recalcule a rede para validar pressao e diametros.')}
              </div>
              <div>
                A análise fica registrada na revisão ativa e pode receber comentários por trecho, reservatório, bomba ou fixture, reforçando a confiança de edição fora de Vesta.
              </div>
            </div>
          )}
        />
      </div>
    </div>
  )
}
