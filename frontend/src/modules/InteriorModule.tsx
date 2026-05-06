import React from 'react'
import { disciplineEnginesAPI } from '@/api'
import { vestaAPI } from '@/api/vesta'
import { switchWorkspaceModule } from '@/app/workspaceModuleSwitch'
import { Button, Input } from '@/components/ui'
import { useAppStore } from '@/state/appStore'
import type { RevisionSummary } from '@/types'
import { numberValue, point3, textValue } from './shared/configHelpers'
import { DisciplineWorkspace, type DisciplineResourceConfig } from './shared/DisciplineWorkspace'
import { buildLaresBrowserSections } from './shared/disciplineBrowserBuilders'
import { buildLaresViewerScene } from './shared/environmentScene'
import { useSyncedProjectField } from './shared/projectSync'
import { loadLatestPublishedRevision } from './shared/revisionContext'
import { resolveRevisionWorkspaceState } from './shared/revisionWorkspace'

function readInteriorSummary(summaryPayload: any): Record<string, any> {
  return summaryPayload?.summary && typeof summaryPayload.summary === 'object' ? summaryPayload.summary : {}
}

function readInteriorMaterials(summaryPayload: any): Record<string, any> {
  return summaryPayload?.materials && typeof summaryPayload.materials === 'object' ? summaryPayload.materials : {}
}

function readInteriorRooms(summaryPayload: any): any[] {
  return Array.isArray(summaryPayload?.rooms) ? summaryPayload.rooms : []
}

function readInteriorRoomContexts(summaryPayload: any): any[] {
  if (Array.isArray(summaryPayload?.room_contexts)) {
    return summaryPayload.room_contexts
  }
  const summary = readInteriorSummary(summaryPayload)
  return Array.isArray(summary?.room_contexts) ? summary.room_contexts : []
}

function createResources(projectId: string, revisionId: string): DisciplineResourceConfig[] {
  const endpoint = projectId && revisionId
    ? `/projects/${projectId}/revisions/${revisionId}/interior/layout`
    : ''

  return [
    {
      key: 'layouts',
      label: 'Layouts',
      endpoint,
      idPrefix: 'INT',
      description: 'Layout interior revision-aware com room context, marcenaria, materiais e leitura de circulacao prontos para review.',
      allowDelete: true,
      extractItems: (payload) => payload?.layouts ?? [],
      buildFormValues: (item) => {
        const firstFurniture = Array.isArray(item?.furniture) && item.furniture.length ? item.furniture[0] : {}
        const firstZone = Array.isArray(item?.zones) && item.zones.length ? item.zones[0] : {}
        const position = Array.isArray(firstFurniture?.position) ? firstFurniture.position : [1.5, 1.2, 0]
        const dimensions = Array.isArray(firstFurniture?.dimensions) ? firstFurniture.dimensions : [1.8, 0.9, 0.85]
        const origin = Array.isArray(firstZone?.origin) ? firstZone.origin : [0, 0, 0]
        return {
          id: String(item?.id || ''),
          space_id: String(item?.space_id || 'LIVING_01'),
          layout_type: String(item?.layout_type || 'furniture_layout'),
          zone_name: String(firstZone?.name || item?.space_id || 'Living'),
          zone_x: String(origin[0] ?? 0),
          zone_y: String(origin[1] ?? 0),
          zone_z: String(origin[2] ?? 0),
          zone_width_m: String(firstZone?.width_m ?? 5),
          zone_depth_m: String(firstZone?.depth_m ?? 4),
          furniture_x: String(position[0] ?? 1.5),
          furniture_y: String(position[1] ?? 1.2),
          furniture_z: String(position[2] ?? 0),
          furniture_type: String(firstFurniture?.type || 'sofa'),
          length_m: String(dimensions[0] ?? 1.8),
          depth_m: String(dimensions[1] ?? 0.9),
          height_m: String(dimensions[2] ?? 0.85),
          material: String(firstFurniture?.material || 'wood'),
          finish_preset: String(firstFurniture?.finish_preset || 'satin'),
          finish_label: String(firstFurniture?.finish_label || 'Satin'),
          layout_role: String(firstFurniture?.layout_role || 'room_module'),
          recommendation: Array.isArray(item?.recommendations) ? String(item.recommendations[0] || '') : '',
        }
      },
      fields: [
        { name: 'id', label: 'ID' },
        { name: 'space_id', label: 'Espaco', defaultValue: 'LIVING_01' },
        { name: 'layout_type', label: 'Tipo', defaultValue: 'furniture_layout' },
        { name: 'zone_name', label: 'Ambiente', defaultValue: 'Living' },
        { name: 'zone_x', label: 'Zona X', type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'zone_y', label: 'Zona Y', type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'zone_z', label: 'Zona Z', type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'zone_width_m', label: 'Zona largura', type: 'number', step: '0.1', defaultValue: '5' },
        { name: 'zone_depth_m', label: 'Zona profundidade', type: 'number', step: '0.1', defaultValue: '4' },
        { name: 'furniture_x', label: 'Movel X', type: 'number', step: '0.1', defaultValue: '1.5' },
        { name: 'furniture_y', label: 'Movel Y', type: 'number', step: '0.1', defaultValue: '1.2' },
        { name: 'furniture_z', label: 'Movel Z', type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'furniture_type', label: 'Tipo movel', defaultValue: 'sofa' },
        { name: 'length_m', label: 'Comprimento', type: 'number', step: '0.1', defaultValue: '1.8' },
        { name: 'depth_m', label: 'Profundidade', type: 'number', step: '0.1', defaultValue: '0.9' },
        { name: 'height_m', label: 'Altura', type: 'number', step: '0.1', defaultValue: '0.85' },
        { name: 'material', label: 'Material', defaultValue: 'wood' },
        { name: 'finish_preset', label: 'Preset acabamento', defaultValue: 'satin' },
        { name: 'finish_label', label: 'Acabamento', defaultValue: 'Satin' },
        { name: 'layout_role', label: 'Papel no layout', defaultValue: 'room_module' },
        { name: 'recommendation', label: 'Recomendacao', defaultValue: 'Garantir faixa livre de circulacao' },
      ],
      buildPayload: (values) => {
        const layoutId = textValue(values, 'id', 'INT_LAYOUT')
        const zoneId = `${layoutId}_ZONE`
        return {
          id: textValue(values, 'id'),
          space_id: textValue(values, 'space_id', 'LIVING_01'),
          layout_type: textValue(values, 'layout_type', 'furniture_layout'),
          furniture: [
            {
              id: `${layoutId}_FURN`,
              type: textValue(values, 'furniture_type', 'sofa'),
              position: point3(values, 'furniture', [1.5, 1.2, 0]),
              dimensions: [
                numberValue(values, 'length_m', 1.8),
                numberValue(values, 'depth_m', 0.9),
                numberValue(values, 'height_m', 0.85),
              ],
              material: textValue(values, 'material', 'wood'),
              finish_preset: textValue(values, 'finish_preset', 'satin'),
              finish_label: textValue(values, 'finish_label', 'Satin'),
              layout_role: textValue(values, 'layout_role', 'room_module'),
              anchor_zone_id: zoneId,
            },
          ],
          zones: [
            {
              id: zoneId,
              name: textValue(values, 'zone_name', textValue(values, 'space_id', 'LIVING_01')),
              origin: point3(values, 'zone', [0, 0, 0]),
              width_m: numberValue(values, 'zone_width_m', 5),
              depth_m: numberValue(values, 'zone_depth_m', 4),
            },
          ],
          recommendations: [textValue(values, 'recommendation')].filter(Boolean),
        }
      },
      itemSummary: (item) =>
        `${item.space_id || 'SPACE'} | rooms ${item.analysis?.room_count ?? item.zones?.length ?? 0} | marcenaria ${item.analysis?.cabinetry_count ?? 0}`,
    },
  ]
}

function metrics(summaryPayload: any, itemsByResource: Record<string, any[]>) {
  const summary = readInteriorSummary(summaryPayload)
  const materials = readInteriorMaterials(summaryPayload)
  return [
    { label: 'Layouts', value: String(summary?.count ?? itemsByResource.layouts?.length ?? 0) },
    { label: 'Rooms', value: String(summary?.room_count ?? readInteriorRooms(summaryPayload).length ?? 0) },
    { label: 'Area ocupada', value: `${Number(summary?.occupied_area_m2 ?? 0).toFixed(1)} m2` },
    { label: 'Circulacao', value: `${Number(summary?.circulation_clearance_m ?? 0).toFixed(2)} m` },
    { label: 'Marcenaria', value: `${Number(summary?.cabinetry_linear_m ?? 0).toFixed(1)} m` },
    { label: 'Acabamentos', value: String(materials?.finish_count ?? summary?.finish_palette?.length ?? 0) },
  ]
}

function buildScene(itemsByResource: Record<string, any[]>) {
  const layouts = itemsByResource.layouts ?? []
  const furniture = layouts.flatMap((layout) =>
    (layout.furniture ?? []).map((item: any) => ({
      ...item,
      discipline: 'interior',
      layout_id: layout.id,
      space_id: layout.space_id ?? item.space_id ?? '',
    }))
  )
  const zones = layouts.flatMap((layout) =>
    (layout.zones ?? []).map((zone: any) => ({
      ...zone,
      id: layout.id,
      zone_id: zone.id,
      layout_id: layout.id,
      layout_type: layout.layout_type ?? 'furniture_layout',
      space_id: layout.space_id ?? zone.id,
      discipline: 'interior',
      results: {
        layout_origin: zone.origin,
        layout_width_m: zone.width_m,
        layout_depth_m: zone.depth_m,
      },
    }))
  )
  return buildLaresViewerScene(furniture, zones)
}

export const InteriorModule: React.FC = () => {
  const currentProject = useAppStore((state) => state.currentProject)
  const setProject = useAppStore((state) => state.setProject)
  const setViewMode = useAppStore((state) => state.setViewMode)
  const setEditMode = useAppStore((state) => state.setEditMode)
  const autoRevisionAttemptRef = React.useRef<string | null>(null)
  const [projectId, setProjectId] = React.useState(currentProject?.id || '')
  const [revisionId, setRevisionId] = React.useState('')
  const [latestRevision, setLatestRevision] = React.useState<RevisionSummary | null>(null)
  const [statusMessage, setStatusMessage] = React.useState(
    'Use uma revisao real para abrir Lares com rooms, layout, marcenaria, acabamentos e verificacao de colisao na revisao ativa.'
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
    if (!nextRevisionId) {
      setRevisionId('')
      setErrorMessage('Nenhuma revisao pronta foi encontrada. O Lares pode criar uma revisao minima automaticamente.')
      return
    }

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
    setStatusMessage(`Revisao ${nextRevisionId} aplicada ao workspace de Lares.`)
  }, [currentProject, latestRevision?.revision_id, projectId, setProject])

  const createRevisionForLares = React.useCallback(async () => {
    if (!projectId) {
      setErrorMessage('Abra ou informe um project_id real antes de criar a revisao do Lares.')
      return
    }

    setLoadingRevision(true)
    setErrorMessage('')
    setStatusMessage('Criando revisao minima para inserir movel no Lares.')
    const publishResponse = await vestaAPI.publishProject(projectId)
    if (publishResponse.error) {
      setLoadingRevision(false)
      setErrorMessage('Nao foi possivel criar revisao automaticamente. Volte ao Vesta ou tente o CTA novamente.')
      setStatusMessage('')
      return
    }

    const result = await loadLatestPublishedRevision(projectId)
    setLoadingRevision(false)
    if (result.error || !result.revisionId) {
      setLatestRevision(null)
      setRevisionId('')
      setErrorMessage(result.error || 'A revisao foi solicitada, mas ainda nao ficou disponivel para o Lares.')
      return
    }

    setLatestRevision(result.latestRevision)
    setRevisionId(result.revisionId)
    if (currentProject?.id === projectId && currentProject.revisionId !== result.revisionId) {
      setProject({
        ...currentProject,
        revisionId: result.revisionId,
      })
    }
    setErrorMessage('')
    setStatusMessage(`Revisao ${result.revisionId} criada/aplicada. Selecione um movel e insira no canvas.`)
  }, [currentProject, projectId, setProject])

  const returnToVesta = React.useCallback(() => {
    switchWorkspaceModule('vesta')
    setEditMode('select')
    setStatusMessage('Voltando ao Vesta com selecao neutra para revisar ou publicar a revisao.')
  }, [setEditMode])

  React.useEffect(() => {
    void refreshProjectContext()
  }, [refreshProjectContext])

  React.useEffect(() => {
    if (!projectId || revisionId || latestRevision || loadingRevision || !errorMessage) {
      return
    }
    if (autoRevisionAttemptRef.current === projectId) {
      return
    }
    autoRevisionAttemptRef.current = projectId
    void createRevisionForLares()
  }, [createRevisionForLares, errorMessage, latestRevision, loadingRevision, projectId, revisionId])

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
  const workspaceState = React.useMemo(() => {
    const baseState = resolveRevisionWorkspaceState({
      moduleLabel: 'Lares',
      projectId,
      revisionId,
      latestRevision,
      loadingRevision,
      errorMessage,
      missingProjectDetail: 'Informe ou abra um project_id real antes de registrar layout, marcenaria e acabamentos.',
      missingRevisionDetail:
        'Publique uma revisao valida do Vesta antes de puxar rooms, marcenaria e analise interior revision-aware.',
      onRefresh: () => void refreshProjectContext(),
      onUseLatestRevision: latestRevision ? applyLatestRevision : undefined,
    })

    if (baseState.kind !== 'needs_publish_revision') {
      return baseState
    }

    const recoveryVariant: 'outline' | 'default' = latestRevision ? 'outline' : 'default'

    return {
      ...baseState,
      actions: [
        ...(baseState.actions ?? []),
        {
          label: loadingRevision ? 'Criando revisao...' : 'Criar revisao e inserir movel',
          onClick: () => void createRevisionForLares(),
          variant: 'default' as const,
          disabled: loadingRevision,
          testId: 'lares-create-revision-and-insert',
        },
        {
          label: 'Voltar para Vesta',
          onClick: returnToVesta,
          variant: recoveryVariant,
          testId: 'lares-return-to-vesta',
        },
      ],
    }
  }, [
    applyLatestRevision,
    createRevisionForLares,
    errorMessage,
    latestRevision,
    loadingRevision,
    projectId,
    refreshProjectContext,
    returnToVesta,
    revisionId,
  ])

  return (
    <div className="flex h-full min-h-0 flex-col bg-slate-50">
      <div className="border-b border-slate-200 bg-white px-5 py-4">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <h2 className="text-xl font-semibold text-slate-900">Lares</h2>
            <p className="text-sm text-slate-600">
              Authoring revision-aware de interiores com room-based placement, marcenaria, acabamentos e leitura clara de colisao.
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
          title="Lares"
          subtitle="Cada layout nasce vinculado a project_id, revision_id e discipline = interior, integrando viewer, comentarios por elemento, marcenaria e aprovacao."
          projectId={projectId}
          revisionId={revisionId}
          summaryEndpoint={workspaceReady ? `/interior/project/${projectId}/layout-context?revision_id=${encodeURIComponent(revisionId)}` : undefined}
          uiMode="minimal"
          workspaceReady={workspaceReady}
          workspaceDisabledReason="Informe um project_id valido e uma revisao existente antes de registrar o layout interior."
          workspaceState={workspaceState}
          resources={resources}
          authoringKit={{
            createTools: ['Room layout', 'Movel', 'Modulo', 'Marcenaria'],
            modifyTools: ['Mover mobiliario', 'Snap em ambiente', 'Ajustar modulo', 'Refinar circulacao'],
            analyzeTools: ['Ergonomia', 'Colisoes', 'Ocupacao', 'Acabamentos'],
            defaultMode: 'editar layout por ambiente com marcenaria visivel',
            spatialEditingHint: 'Lares usa o viewer para posicionar por ambiente, validar faixa livre e revisar marcenaria sem perder o contexto espacial do room.',
          }}
          buildScene={buildScene}
          getMetrics={metrics}
          getBrowserSections={({ summaryPayload, itemsByResource }) =>
            buildLaresBrowserSections(summaryPayload, itemsByResource)
          }
          renderAuxPanel={({ summaryPayload, reloadWorkspace, itemsByResource, selectedViewerElement }) => {
            const summary = readInteriorSummary(summaryPayload)
            const materials = readInteriorMaterials(summaryPayload)
            const rooms = readInteriorRooms(summaryPayload)
            const roomContexts = readInteriorRoomContexts(summaryPayload)
            const selectedProperties =
              selectedViewerElement?.properties && typeof selectedViewerElement.properties === 'object'
                ? selectedViewerElement.properties
                : {}
            const selectedRoom =
              String(selectedProperties.room_context_name || selectedProperties.space_id || '').trim() || 'nenhum'
            const cabinetrySpaceId =
              String(selectedProperties.space_id || roomContexts[0]?.zone_name || rooms[0]?.space_id || 'COZINHA_01')

            return (
              <div className="space-y-3 text-sm text-slate-600">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="font-medium text-slate-900">Fluxo de layout por ambiente</div>
                  <div className="flex flex-wrap gap-2">
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      onClick={async () => {
                        if (!workspaceReady) {
                          setErrorMessage('Resolva project_id e revision_id antes de puxar os ambientes do Vesta.')
                          return
                        }
                        const response = await disciplineEnginesAPI.createInteriorRoomsFromVesta(projectId, revisionId)
                        if (response.error) {
                          setErrorMessage(response.error)
                          return
                        }
                        setStatusMessage('Ambientes do Vesta convertidos para detalhamento interior.')
                        setErrorMessage('')
                        await reloadWorkspace()
                      }}
                    >
                      Puxar rooms
                    </Button>
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      onClick={async () => {
                        if (!workspaceReady) {
                          setErrorMessage('Resolva project_id e revision_id antes de criar marcenaria.')
                          return
                        }
                        const response = await disciplineEnginesAPI.createInteriorCabinetry(projectId, revisionId, {
                          space_id: cabinetrySpaceId,
                          material: 'mdf',
                          finish_preset: 'satin',
                          finish_label: 'Satin',
                        })
                        if (response.error) {
                          setErrorMessage(response.error)
                          return
                        }
                        setStatusMessage(`Marcenaria MVP criada no contexto ${cabinetrySpaceId}.`)
                        setErrorMessage('')
                        await reloadWorkspace()
                      }}
                    >
                      Criar marcenaria
                    </Button>
                    <Button
                      type="button"
                      size="sm"
                      onClick={async () => {
                        if (!workspaceReady) {
                          setErrorMessage('Resolva project_id e revision_id antes de checar colisoes.')
                          return
                        }
                        const response = await disciplineEnginesAPI.checkInteriorCollisions(projectId, revisionId)
                        if (response.error) {
                          setErrorMessage(response.error)
                          return
                        }
                        setStatusMessage('Colisoes interiores recalculadas.')
                        setErrorMessage('')
                        await reloadWorkspace()
                      }}
                    >
                      Checar colisoes
                    </Button>
                  </div>
                </div>

                <div>
                  Selecao ativa: {selectedViewerElement ? `${String(selectedViewerElement.id)} | ${String(selectedViewerElement.type || 'elemento')}` : 'nenhuma'}.
                </div>
                <div>
                  Contexto do room: {selectedRoom} | rooms carregados {rooms.length} | layouts {itemsByResource.layouts?.length ?? 0}
                </div>
                <div>
                  Area ocupada: {Number(summary?.occupied_area_m2 ?? 0).toFixed(1)} m2 | area disponivel {Number(summary?.available_area_m2 ?? 0).toFixed(1)} m2 | circulacao {Number(summary?.circulation_clearance_m ?? 0).toFixed(2)} m
                </div>
                <div>
                  Marcenaria: {Number(summary?.cabinetry_count ?? 0)} modulos | linear {Number(summary?.cabinetry_linear_m ?? 0).toFixed(1)} m | colisao {Number(summary?.collision_risk_count ?? 0)}
                </div>
                <div>
                  Materiais: {Number(materials?.material_count ?? summary?.material_palette?.length ?? 0)} | acabamentos {Number(materials?.finish_count ?? summary?.finish_palette?.length ?? 0)}
                </div>

                {roomContexts.length ? (
                  <div className="grid gap-2 md:grid-cols-2">
                    {roomContexts.slice(0, 4).map((context) => (
                      <div key={String(context.zone_id || context.zone_name)} className="rounded-lg border border-slate-200 bg-white px-3 py-2">
                        <div className="font-medium text-slate-900">{String(context.zone_name || 'Ambiente')}</div>
                        <div className="text-xs text-slate-500">
                          {Number(context.width_m ?? 0).toFixed(1)} x {Number(context.depth_m ?? 0).toFixed(1)} m | status {String(context.status || 'pending')}
                        </div>
                        <div className="mt-1 text-xs text-slate-600">
                          Moveis {Number(context.furniture_count ?? 0)} | marcenaria {Number(context.cabinetry_count ?? 0)} | faixa livre {Number(context.circulation_clearance_m ?? 0).toFixed(2)} m
                        </div>
                      </div>
                    ))}
                  </div>
                ) : null}

                <div>
                  O fluxo interior segue o padrao de revisao colaborativa e agora preserva narrativa clara entre ambiente, material, acabamento e marcenaria sem perder o contexto de projeto.
                </div>
              </div>
            )
          }}
        />
      </div>
    </div>
  )
}
