import React from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'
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
      label: t('aurion.lares_layouts'),
      endpoint,
      idPrefix: 'INT',
      description: t('aurion.lares_revision_aware_interior_layout_with_room_context'),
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
        { name: 'id', label: t('aurion.lares_id') },
        { name: 'space_id', label: t('aurion.lares_field_space'), defaultValue: 'LIVING_01' },
        { name: 'layout_type', label: t('aurion.type'), defaultValue: 'furniture_layout' },
        { name: 'zone_name', label: t('aurion.room'), defaultValue: 'Living' },
        { name: 'zone_x', label: t('aurion.lares_zone_x'), type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'zone_y', label: t('aurion.lares_zone_y'), type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'zone_z', label: t('aurion.lares_zone_z'), type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'zone_width_m', label: t('aurion.lares_zone_width'), type: 'number', step: '0.1', defaultValue: '5' },
        { name: 'zone_depth_m', label: t('aurion.lares_zone_depth'), type: 'number', step: '0.1', defaultValue: '4' },
        { name: 'furniture_x', label: t('aurion.lares_furniture_x'), type: 'number', step: '0.1', defaultValue: '1.5' },
        { name: 'furniture_y', label: t('aurion.lares_furniture_y'), type: 'number', step: '0.1', defaultValue: '1.2' },
        { name: 'furniture_z', label: t('aurion.lares_furniture_z'), type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'furniture_type', label: t('aurion.lares_furniture_type'), defaultValue: 'sofa' },
        { name: 'length_m', label: t('aurion.field_length'), type: 'number', step: '0.1', defaultValue: '1.8' },
        { name: 'depth_m', label: t('aurion.field_depth'), type: 'number', step: '0.1', defaultValue: '0.9' },
        { name: 'height_m', label: t('aurion.field_height'), type: 'number', step: '0.1', defaultValue: '0.85' },
        { name: 'material', label: t('aurion.material'), defaultValue: 'wood' },
        { name: 'finish_preset', label: t('aurion.lares_finish_preset'), defaultValue: 'satin' },
        { name: 'finish_label', label: t('aurion.finishes'), defaultValue: 'Satin' },
        { name: 'layout_role', label: t('aurion.lares_layout_role'), defaultValue: 'room_module' },
        { name: 'recommendation', label: t('aurion.lares_recommendation'), defaultValue: 'Garantir faixa livre de circulacao' },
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
        t('aurion.lares_space_rooms_rooms_cabinetry_cabinetry_template', undefined, { space: item.space_id || 'SPACE', rooms: item.analysis?.room_count ?? item.zones?.length ?? 0, cabinetry: item.analysis?.cabinetry_count ?? 0 }),
    },
  ]
}

function metrics(summaryPayload: any, itemsByResource: Record<string, any[]>) {
  const summary = readInteriorSummary(summaryPayload)
  const materials = readInteriorMaterials(summaryPayload)
  return [
    { label: t('aurion.lares_layouts'), value: String(summary?.count ?? itemsByResource.layouts?.length ?? 0) },
    { label: t('aurion.tree_rooms'), value: String(summary?.room_count ?? readInteriorRooms(summaryPayload).length ?? 0) },
    { label: t('aurion.lares_occupied_area'), value: `${Number(summary?.occupied_area_m2 ?? 0).toFixed(1)} m2` },
    { label: t('aurion.lares_field_circulation'), value: `${Number(summary?.circulation_clearance_m ?? 0).toFixed(2)} m` },
    { label: t('aurion.lares_cabinetry'), value: `${Number(summary?.cabinetry_linear_m ?? 0).toFixed(1)} m` },
    { label: t('aurion.lares_finishes'), value: String(materials?.finish_count ?? summary?.finish_palette?.length ?? 0) },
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
  const i18nTick = useI18nTick() // re-render ao trocar idioma/país
  const currentProject = useAppStore((state) => state.currentProject)
  const setProject = useAppStore((state) => state.setProject)
  const setViewMode = useAppStore((state) => state.setViewMode)
  const setEditMode = useAppStore((state) => state.setEditMode)
  const autoRevisionAttemptRef = React.useRef<string | null>(null)
  const [projectId, setProjectId] = React.useState(currentProject?.id || '')
  const [revisionId, setRevisionId] = React.useState('')
  const [latestRevision, setLatestRevision] = React.useState<RevisionSummary | null>(null)
  const [statusMessage, setStatusMessage] = React.useState(
    t('aurion.lares_use_a_real_revision_to_open_lares')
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
      setErrorMessage(result.error || t('aurion.disc_resolve_revision_error'))
      return
    }

    setLatestRevision(result.latestRevision)
    const nextRevisionId = result.revisionId
    if (!nextRevisionId) {
      setRevisionId('')
      setErrorMessage(t('aurion.lares_no_ready_revision_was_found_lares_can'))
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
    setStatusMessage(t('aurion.lares_revision_revision_applied_to_the_lares_workspace_template', undefined, { revision: nextRevisionId }))
  }, [currentProject, latestRevision?.revision_id, projectId, setProject])

  const createRevisionForLares = React.useCallback(async () => {
    if (!projectId) {
      setErrorMessage(t('aurion.lares_open_or_enter_a_real_project_id'))
      return
    }

    setLoadingRevision(true)
    setErrorMessage('')
    setStatusMessage(t('aurion.lares_creating_a_minimal_revision_to_insert_furniture'))
    const publishResponse = await vestaAPI.publishProject(projectId)
    if (publishResponse.error) {
      setLoadingRevision(false)
      setErrorMessage(t('aurion.lares_could_not_create_a_revision_automatically_go'))
      setStatusMessage('')
      return
    }

    const result = await loadLatestPublishedRevision(projectId)
    setLoadingRevision(false)
    if (result.error || !result.revisionId) {
      setLatestRevision(null)
      setRevisionId('')
      setErrorMessage(result.error || t('aurion.lares_the_revision_was_requested_but_is_not'))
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
    setStatusMessage(t('aurion.lares_revision_revision_created_applied_select_a_furniture_template', undefined, { revision: result.revisionId }))
  }, [currentProject, projectId, setProject])

  const returnToVesta = React.useCallback(() => {
    switchWorkspaceModule('vesta')
    setEditMode('select')
    setStatusMessage(t('aurion.lares_returning_to_vesta_with_neutral_selection_to'))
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
  const resources = React.useMemo(() => createResources(projectId, revisionId), [projectId, revisionId, i18nTick])
  const workspaceState = React.useMemo(() => {
    const baseState = resolveRevisionWorkspaceState({
      moduleLabel: 'Lares',
      projectId,
      revisionId,
      latestRevision,
      loadingRevision,
      errorMessage,
      missingProjectDetail: t('aurion.lares_enter_or_open_a_real_project_id'),
      missingRevisionDetail:
        t('aurion.lares_publish_a_valid_vesta_revision_before_pulling'),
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
          label: loadingRevision ? t('aurion.lares_creating_revision') : t('aurion.lares_create_revision_and_insert_furniture'),
          onClick: () => void createRevisionForLares(),
          variant: 'default' as const,
          disabled: loadingRevision,
          testId: 'lares-create-revision-and-insert',
        },
        {
          label: t('aurion.lares_back_to_vesta'),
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
    i18nTick,
  ])

  return (
    <div className="flex h-full min-h-0 flex-col bg-slate-50">
      <div className="border-b border-slate-200 bg-white px-5 py-4">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <h2 className="text-xl font-semibold text-slate-900">Lares</h2>
            <p className="text-sm text-slate-600">{t('aurion.lares_revision_aware_interior_authoring_with_room_based')}</p>
          </div>
          <div className="grid gap-2 md:grid-cols-[180px_160px_auto]">
            <Input value={projectId} placeholder="project_id" onChange={(event) => setProjectId(event.target.value)} />
            <Input value={revisionId} placeholder="revision_id" onChange={(event) => setRevisionId(event.target.value)} />
            <Button type="button" variant="outline" onClick={() => void refreshProjectContext()} disabled={loadingRevision}>
              {loadingRevision ? t('aurion.cat_updating') : t('aurion.disc_update_revision_plain')}
            </Button>
          </div>
        </div>
        <div className="mt-3 flex flex-wrap gap-3 text-xs text-slate-500">
          <span>{t('aurion.disc_project_label')} {projectId || t('aurion.pipeline_na')}</span>
          <span>{t('aurion.disc_active_revision_plain_label')} {revisionId || latestRevision?.revision_id || t('aurion.pipeline_na')}</span>
          <span>{t('aurion.disc_last_published_revision_plain_label')} {latestRevision?.revision_id || t('aurion.pipeline_na')}</span>
        </div>
        {statusMessage ? <p className="mt-2 text-sm text-sky-700">{statusMessage}</p> : null}
        {errorMessage ? <p className="mt-2 text-sm text-rose-700">{errorMessage}</p> : null}
      </div>

      <div className="min-h-0 flex-1">
        <DisciplineWorkspace
          title="Lares"
          subtitle={t('aurion.lares_each_layout_is_created_linked_to_project')}
          projectId={projectId}
          revisionId={revisionId}
          summaryEndpoint={workspaceReady ? `/interior/project/${projectId}/layout-context?revision_id=${encodeURIComponent(revisionId)}` : undefined}
          uiMode="minimal"
          workspaceReady={workspaceReady}
          workspaceDisabledReason={t('aurion.lares_enter_a_valid_project_id_and_an')}
          workspaceState={workspaceState}
          resources={resources}
          authoringKit={{
            createTools: [t('aurion.lares_room_layout'), t('aurion.lares_tool_furniture'), t('aurion.lares_module'), t('aurion.lares_cabinetry')],
            modifyTools: [t('aurion.lares_move_furniture'), t('aurion.lares_snap_to_room'), t('aurion.lares_adjust_module'), t('aurion.lares_refine_circulation')],
            analyzeTools: [t('aurion.lares_tool_ergonomics'), t('aurion.lares_collisions'), t('aurion.lares_field_occupancy'), t('aurion.lares_finishes')],
            defaultMode: t('aurion.lares_edit_layout_by_room_with_visible_cabinetry'),
            spatialEditingHint: t('aurion.lares_lares_uses_the_viewer_to_position_by'),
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
              String(selectedProperties.room_context_name || selectedProperties.space_id || '').trim() || t('aurion.lares_none')
            const cabinetrySpaceId =
              String(selectedProperties.space_id || roomContexts[0]?.zone_name || rooms[0]?.space_id || 'COZINHA_01')

            return (
              <div className="space-y-3 text-sm text-slate-600">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="font-medium text-slate-900">{t('aurion.lares_room_layout_flow')}</div>
                  <div className="flex flex-wrap gap-2">
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      onClick={async () => {
                        if (!workspaceReady) {
                          setErrorMessage(t('aurion.lares_resolve_project_id_and_revision_id_before'))
                          return
                        }
                        const response = await disciplineEnginesAPI.createInteriorRoomsFromVesta(projectId, revisionId)
                        if (response.error) {
                          setErrorMessage(response.error)
                          return
                        }
                        setStatusMessage(t('aurion.lares_vesta_rooms_converted_to_interior_detailing'))
                        setErrorMessage('')
                        await reloadWorkspace()
                      }}
                    >{t('aurion.lares_pull_rooms')}</Button>
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      onClick={async () => {
                        if (!workspaceReady) {
                          setErrorMessage(t('aurion.lares_resolve_project_id_and_revision_id_before_2'))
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
                        setStatusMessage(t('aurion.lares_mvp_cabinetry_created_in_context_space_template', undefined, { space: cabinetrySpaceId }))
                        setErrorMessage('')
                        await reloadWorkspace()
                      }}
                    >{t('aurion.lares_create_cabinetry')}</Button>
                    <Button
                      type="button"
                      size="sm"
                      onClick={async () => {
                        if (!workspaceReady) {
                          setErrorMessage(t('aurion.lares_resolve_project_id_and_revision_id_before_3'))
                          return
                        }
                        const response = await disciplineEnginesAPI.checkInteriorCollisions(projectId, revisionId)
                        if (response.error) {
                          setErrorMessage(response.error)
                          return
                        }
                        setStatusMessage(t('aurion.lares_interior_collisions_recalculated'))
                        setErrorMessage('')
                        await reloadWorkspace()
                      }}
                    >{t('aurion.lares_check_collisions')}</Button>
                  </div>
                </div>

                <div>{t('aurion.lares_active_selection')} {selectedViewerElement ? `${String(selectedViewerElement.id)} | ${String(selectedViewerElement.type || t('aurion.disc_element_lower'))}` : t('aurion.disc_none_fem')}.
                </div>
                <div>{t('aurion.lares_room_context')} {selectedRoom} | {t('aurion.lares_loaded_rooms')} {rooms.length} | layouts {itemsByResource.layouts?.length ?? 0}
                </div>
                <div>{t('aurion.lares_occupied_area_2')} {Number(summary?.occupied_area_m2 ?? 0).toFixed(1)} m2 | {t('aurion.lares_available_area')} {Number(summary?.available_area_m2 ?? 0).toFixed(1)} m2 | {t('aurion.lares_circulation')} {Number(summary?.circulation_clearance_m ?? 0).toFixed(2)} m
                </div>
                <div>{t('aurion.lares_cabinetry_2')} {Number(summary?.cabinetry_count ?? 0)} {t('aurion.lares_modules')} | {t('aurion.lares_linear')} {Number(summary?.cabinetry_linear_m ?? 0).toFixed(1)} m | {t('aurion.lares_collision')} {Number(summary?.collision_risk_count ?? 0)}
                </div>
                <div>{t('aurion.lares_materials')} {Number(materials?.material_count ?? summary?.material_palette?.length ?? 0)} | {t('aurion.lares_finishes_2')} {Number(materials?.finish_count ?? summary?.finish_palette?.length ?? 0)}
                </div>

                {roomContexts.length ? (
                  <div className="grid gap-2 md:grid-cols-2">
                    {roomContexts.slice(0, 4).map((context) => (
                      <div key={String(context.zone_id || context.zone_name)} className="rounded-lg border border-slate-200 bg-white px-3 py-2">
                        <div className="font-medium text-slate-900">{String(context.zone_name || t('aurion.room'))}</div>
                        <div className="text-xs text-slate-500">
                          {Number(context.width_m ?? 0).toFixed(1)} x {Number(context.depth_m ?? 0).toFixed(1)} m | status {String(context.status || 'pending')}
                        </div>
                        <div className="mt-1 text-xs text-slate-600">{t('aurion.lares_furniture')} {Number(context.furniture_count ?? 0)} | marcenaria {Number(context.cabinetry_count ?? 0)} | faixa livre {Number(context.circulation_clearance_m ?? 0).toFixed(2)} m
                        </div>
                      </div>
                    ))}
                  </div>
                ) : null}

                <div>{t('aurion.lares_the_interior_flow_follows_the_collaborative_revision')}</div>
              </div>
            )
          }}
        />
      </div>
    </div>
  )
}
