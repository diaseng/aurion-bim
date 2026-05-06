import React from 'react'
import { disciplineEnginesAPI } from '@/api'
import { Button, Input } from '@/components/ui'
import { useAppStore } from '@/state/appStore'
import type { RevisionSummary } from '@/types'
import { numberValue, point3, textValue } from './shared/configHelpers'
import { DisciplineWorkspace, type DisciplineResourceConfig } from './shared/DisciplineWorkspace'
import { buildVulcanoBrowserSections } from './shared/disciplineBrowserBuilders'
import { useSyncedProjectField } from './shared/projectSync'
import { loadLatestPublishedRevision } from './shared/revisionContext'
import { resolveRevisionWorkspaceState } from './shared/revisionWorkspace'
import { assetElement, boxElement, resolveCatalogAssetUrl, segmentElement } from './shared/scenePrimitives'

function createResources(projectId: string, revisionId: string): DisciplineResourceConfig[] {
  const endpoint = projectId && revisionId
    ? `/projects/${projectId}/revisions/${revisionId}/structural/analysis`
    : ''

  return [
    {
      key: 'analyses',
      label: 'Analises',
      endpoint,
      idPrefix: 'STR',
      description: 'Analise estrutural revision-aware com pilares, vigas e fundacoes em um snapshot seguro para review e coordenacao.',
      allowDelete: false,
      extractItems: (payload) => payload?.analyses ?? [],
      fields: [
        { name: 'id', label: 'ID' },
        { name: 'floor', label: 'Pavimento', defaultValue: 'L1' },
        { name: 'column_x', label: 'Pilar X', type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'column_y', label: 'Pilar Y', type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'column_z', label: 'Pilar Z', type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'beam_start_x', label: 'Viga X1', type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'beam_start_y', label: 'Viga Y1', type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'beam_start_z', label: 'Viga Z1', type: 'number', step: '0.1', defaultValue: '3' },
        { name: 'beam_end_x', label: 'Viga X2', type: 'number', step: '0.1', defaultValue: '4' },
        { name: 'beam_end_y', label: 'Viga Y2', type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'beam_end_z', label: 'Viga Z2', type: 'number', step: '0.1', defaultValue: '3' },
        { name: 'live_load_kn_m2', label: 'Carga acidental', type: 'number', step: '0.1', defaultValue: '2' },
        { name: 'tributary_area_m2', label: 'Area tributaria', type: 'number', step: '0.1', defaultValue: '48' },
        { name: 'affected_element_id', label: 'Elemento afetado', defaultValue: '' },
      ],
      buildPayload: (values) => ({
        id: textValue(values, 'id'),
        floor: textValue(values, 'floor', 'L1'),
        columns: [
          {
            id: `${textValue(values, 'id', 'STR_ANALYSIS')}_COL`,
            position: point3(values, 'column', [0, 0, 0]),
            width_m: 0.3,
            depth_m: 0.3,
            height_m: 3,
          },
        ],
        beams: [
          {
            id: `${textValue(values, 'id', 'STR_ANALYSIS')}_BEAM`,
            start: point3(values, 'beam_start', [0, 0, 3]),
            end: point3(values, 'beam_end', [4, 0, 3]),
            width_m: 0.25,
            height_m: 0.45,
          },
        ],
        foundations: [
          {
            id: `${textValue(values, 'id', 'STR_ANALYSIS')}_FND`,
            position: [0, 0, -0.6],
            width_m: 1.2,
            depth_m: 1.2,
            height_m: 0.6,
          },
        ],
        live_load_kn_m2: numberValue(values, 'live_load_kn_m2', 2),
        tributary_area_m2: numberValue(values, 'tributary_area_m2', 48),
        affected_element_ids: [textValue(values, 'affected_element_id')].filter(Boolean),
      }),
      itemSummary: (item) =>
        `volume ${item.analysis?.total_structural_volume_m3 ?? 0} m3 | carga ${item.analysis?.total_load_kn ?? 0} kN`,
    },
  ]
}

function metrics(summary: any, itemsByResource: Record<string, any[]>) {
  const gridCoherence = summary?.summary?.grid_coherence ?? {}
  const connectionFeedback = summary?.summary?.connection_feedback ?? {}
  return [
    { label: 'Analises', value: String(summary?.summary?.count ?? itemsByResource.analyses?.length ?? 0) },
    { label: 'Volume', value: `${Number(summary?.summary?.total_structural_volume_m3 ?? 0).toFixed(2)} m3` },
    { label: 'Carga total', value: `${Number(summary?.summary?.total_load_kn ?? 0).toFixed(1)} kN` },
    { label: 'Grid', value: String(gridCoherence.status ?? 'pending') },
    { label: 'Apoios', value: `${Number(connectionFeedback.supported_beam_count ?? 0)}/${Number(connectionFeedback.beam_count ?? 0)} vigas` },
  ]
}

function buildScene(itemsByResource: Record<string, any[]>) {
  const analyses = itemsByResource.analyses ?? []
  const elements = analyses.flatMap((analysis) => [
    ...(analysis.columns ?? []).map((column: any) => {
      const item = { ...column, discipline: 'structural' }
      const assetUrl = resolveCatalogAssetUrl(item)
      const position: [number, number, number] = [
        Number(column.position?.[0] ?? 0),
        Number(column.position?.[1] ?? 0),
        Number(column.position?.[2] ?? 0) + Number(column.height_m ?? 3) * 0.5,
      ]
      const scale: [number, number, number] = [
        Number(column.width_m ?? 0.3),
        Number(column.depth_m ?? 0.3),
        Number(column.height_m ?? 3),
      ]
      return assetUrl
        ? assetElement(String(column.id), 'column', assetUrl, position, scale, 0, item)
        : boxElement(String(column.id), 'column', position, scale, 0, item)
    }),
    ...(analysis.beams ?? []).map((beam: any) => {
      const item = { ...beam, discipline: 'structural' }
      const assetUrl = resolveCatalogAssetUrl(item)
      const start = Array.isArray(beam.start) ? beam.start : [0, 0, 3]
      const end = Array.isArray(beam.end) ? beam.end : [4, 0, 3]
      const position: [number, number, number] = [
        (Number(start[0] ?? 0) + Number(end[0] ?? 0)) * 0.5,
        (Number(start[1] ?? 0) + Number(end[1] ?? 0)) * 0.5,
        (Number(start[2] ?? 3) + Number(end[2] ?? 3)) * 0.5,
      ]
      const dx = Number(end[0] ?? 0) - Number(start[0] ?? 0)
      const dy = Number(end[1] ?? 0) - Number(start[1] ?? 0)
      const dz = Number(end[2] ?? 0) - Number(start[2] ?? 0)
      const length = Math.max(0.2, Math.hypot(dx, dy, dz))
      const rotationZ = Math.atan2(dy, dx)
      return assetUrl
        ? assetElement(
            String(beam.id),
            'beam',
            assetUrl,
            position,
            [length, Number(beam.width_m ?? 0.25), Number(beam.height_m ?? 0.45)],
            rotationZ,
            item
          )
        : segmentElement(
            String(beam.id),
            'beam',
            beam.start,
            beam.end,
            Number(beam.width_m ?? 0.25),
            Number(beam.height_m ?? 0.45),
            item
          )
    }),
    ...(analysis.foundations ?? []).map((foundation: any) => {
      const item = { ...foundation, discipline: 'structural' }
      const assetUrl = resolveCatalogAssetUrl(item)
      const position: [number, number, number] = [
        Number(foundation.position?.[0] ?? 0),
        Number(foundation.position?.[1] ?? 0),
        Number(foundation.position?.[2] ?? -0.6) + Number(foundation.height_m ?? 0.6) * 0.5,
      ]
      const scale: [number, number, number] = [
        Number(foundation.width_m ?? 1.2),
        Number(foundation.depth_m ?? 1.2),
        Number(foundation.height_m ?? 0.6),
      ]
      return assetUrl
        ? assetElement(String(foundation.id), 'slab', assetUrl, position, scale, 0, item)
        : boxElement(String(foundation.id), 'slab', position, scale, 0, item)
    }),
  ])

  return { elements, totalElements: elements.length }
}

export const StructuralModule: React.FC = () => {
  const currentProject = useAppStore((state) => state.currentProject)
  const setProject = useAppStore((state) => state.setProject)
  const [projectId, setProjectId] = React.useState(currentProject?.id || '')
  const [revisionId, setRevisionId] = React.useState('')
  const [latestRevision, setLatestRevision] = React.useState<RevisionSummary | null>(null)
  const [statusMessage, setStatusMessage] = React.useState(
    'Use uma revisão real para abrir Vulcano com grid, pilares, vigas, fundações e precheck estrutural na revisão ativa.'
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
    setStatusMessage(`Revisao ${nextRevisionId} aplicada ao workspace de Vulcano.`)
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
        moduleLabel: 'Vulcano',
        projectId,
        revisionId,
        latestRevision,
        loadingRevision,
        errorMessage,
        missingProjectDetail: 'Informe ou abra um project_id real antes de iniciar grids, pilares, vigas e fundacoes.',
        missingRevisionDetail:
          'Publique uma revisao valida da arquitetura antes de rodar o precheck estrutural ou authoring revision-aware.',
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
            <h2 className="text-xl font-semibold text-slate-900">Vulcano</h2>
            <p className="text-sm text-slate-600">
              Authoring revision-aware de estrutural com grid, pilares, vigas, fundações, precheck e leitura clara de impacto disciplinar.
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
          title="Vulcano"
          subtitle="Cada análise nasce vinculada a project_id, revision_id e discipline = structural, pronta para authoring espacial, comentários, highlights e aprovação."
          projectId={projectId}
          revisionId={revisionId}
          summaryEndpoint={workspaceReady ? `/structural/project/${projectId}/summary?revision_id=${encodeURIComponent(revisionId)}` : undefined}
          uiMode="minimal"
          workspaceReady={workspaceReady}
          workspaceDisabledReason="Informe um project_id valido e uma revisao existente antes de processar a disciplina estrutural."
          workspaceState={workspaceState}
          resources={resources}
          authoringKit={{
            createTools: ['Grid', 'Pilar', 'Viga', 'Fundação'],
            modifyTools: ['Mover eixo', 'Snap estrutural', 'Ajustar seção', 'Copiar por nível'],
            analyzeTools: ['Precheck', 'Load path', 'Resumo', 'Warnings'],
            defaultMode: 'editar lançamento estrutural com precheck visível',
            spatialEditingHint: 'Vulcano usa o viewer para ajustar apoio, eixo e seção com retorno imediato de precheck, evitando a sensação de CRUD estrutural.',
          }}
          buildScene={buildScene}
          getMetrics={metrics}
          getBrowserSections={({ summaryPayload, itemsByResource }) =>
            buildVulcanoBrowserSections(summaryPayload, itemsByResource)
          }
          renderAuxPanel={({ summaryPayload, reloadWorkspace, itemsByResource, selectedViewerElement }) => (
            <div className="space-y-3 text-sm text-slate-600">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="font-medium text-slate-900">Fluxo estrutural e precheck</div>
                <div className="flex flex-wrap gap-2">
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    onClick={async () => {
                      if (!workspaceReady) {
                        setErrorMessage('Resolva project_id e revision_id antes de iniciar o estrutural.')
                        return
                      }
                      const response = await disciplineEnginesAPI.createStructuralProjectFromReference(projectId, revisionId, { level_id: 'L1' })
                      if (response.error) {
                        setErrorMessage(response.error)
                        return
                      }
                      setStatusMessage('Projeto estrutural inicial criado a partir da referencia arquitetonica.')
                      setErrorMessage('')
                      await reloadWorkspace()
                    }}
                  >
                    Basear na arquitetura
                  </Button>
                  <Button
                    type="button"
                    size="sm"
                    onClick={async () => {
                      if (!workspaceReady) {
                        setErrorMessage('Resolva project_id e revision_id antes de rodar o precheck.')
                        return
                      }
                      const response = await disciplineEnginesAPI.runStructuralPrecheck(projectId, revisionId)
                      if (response.error) {
                        setErrorMessage(response.error)
                        return
                      }
                      setStatusMessage('Precheck estrutural executado na revisao ativa.')
                      setErrorMessage('')
                      await reloadWorkspace()
                    }}
                  >
                    Rodar precheck
                  </Button>
                </div>
              </div>
              <div>
                Seleção ativa: {selectedViewerElement ? `${String(selectedViewerElement.id)} | ${String(selectedViewerElement.type || 'elemento')}` : 'nenhuma'}.
              </div>
              <div>
                Carga total: {Number(summaryPayload?.summary?.total_load_kn ?? 0).toFixed(1)} kN | viga distribuida:{' '}
                {Number(summaryPayload?.summary?.beam_distributed_load_kn_m ?? 0).toFixed(1)} kN/m
              </div>
              <div>
                Análises: {itemsByResource.analyses?.length ?? 0} | grids: {Number(summaryPayload?.summary?.grid_count ?? 0)} | pilares:{' '}
                {Number(summaryPayload?.summary?.column_count ?? 0)} | vigas: {Number(summaryPayload?.summary?.beam_count ?? 0)} | fundações:{' '}
                {Number(summaryPayload?.summary?.foundation_count ?? 0)}
              </div>
              <div>
                Grid coherence: {String(summaryPayload?.summary?.grid_coherence?.status || 'pending')} | major span delta:{' '}
                {Number(summaryPayload?.summary?.grid_coherence?.max_spacing_delta_m ?? 0).toFixed(2)} m
              </div>
              <div>
                Beam supports: {Number(summaryPayload?.summary?.connection_feedback?.supported_beam_count ?? 0)}/
                {Number(summaryPayload?.summary?.connection_feedback?.beam_count ?? 0)} | foundations linked:{' '}
                {Number(summaryPayload?.summary?.connection_feedback?.supported_column_count ?? 0)}/
                {Number(summaryPayload?.summary?.connection_feedback?.column_count ?? 0)}
              </div>
              <div
                className={`rounded-lg border px-3 py-2 text-xs ${
                  String(summaryPayload?.summary?.precheck_status || 'pending') === 'pass'
                    ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
                    : 'border-amber-200 bg-amber-50 text-amber-800'
                }`}
              >
                {String(summaryPayload?.summary?.precheck_message || 'Execute o precheck estrutural para validar o lancamento.')}
              </div>
              {summaryPayload?.summary?.latest_precheck?.warnings?.length ? (
                <div className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800">
                  {String(summaryPayload.summary.latest_precheck.warnings[0])}
                </div>
              ) : null}
              <div>
                O snapshot estrutural já indica impacto potencial sobre a camada elétrica e prepara a base para clash detection e rastreio de origem por elemento.
              </div>
            </div>
          )}
        />
      </div>
    </div>
  )
}
