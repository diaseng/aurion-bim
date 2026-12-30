import React from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'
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
      label: t('aurion.elec_circuits'),
      endpoint: basePath ? `${basePath}/circuits` : '',
      idPrefix: 'CIR',
      description: t('aurion.elec_circuits_desc'),
      allowDelete: false,
      extractItems: (payload) => payload?.circuits ?? [],
      fields: [
        { name: 'id', label: 'ID' },
        { name: 'floor', label: t('aurion.disc_floor'), defaultValue: 'L1' },
        { name: 'panel_id', label: t('aurion.jupiter_tool_panel'), defaultValue: 'PANEL_MAIN' },
        { name: 'voltage_v', label: t('aurion.elec_voltage_v'), type: 'number', step: '1', defaultValue: '127' },
        { name: 'power_factor', label: t('aurion.elec_power_factor'), type: 'number', step: '0.01', defaultValue: '0.92' },
        { name: 'demand_factor', label: t('aurion.elec_demand_factor'), type: 'number', step: '0.01', defaultValue: '0.85' },
        { name: 'path_start_x', label: 'X1', type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'path_start_y', label: 'Y1', type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'path_start_z', label: 'Z1', type: 'number', step: '0.1', defaultValue: '2.6' },
        { name: 'path_end_x', label: 'X2', type: 'number', step: '0.1', defaultValue: '4' },
        { name: 'path_end_y', label: 'Y2', type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'path_end_z', label: 'Z2', type: 'number', step: '0.1', defaultValue: '2.6' },
        { name: 'architecture_element_id', label: t('aurion.disc_architecture_element'), defaultValue: '' },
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
      label: t('aurion.elec_points'),
      endpoint: basePath ? `${basePath}/points` : '',
      idPrefix: 'PNT',
      description: t('aurion.elec_points_desc'),
      allowDelete: false,
      extractItems: (payload) => payload?.points ?? [],
      fields: [
        { name: 'id', label: 'ID' },
        { name: 'floor', label: t('aurion.disc_floor'), defaultValue: 'L1' },
        { name: 'point_type', label: t('aurion.type'), defaultValue: 'outlet' },
        { name: 'position_x', label: 'X', type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'position_y', label: 'Y', type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'position_z', label: 'Z', type: 'number', step: '0.1', defaultValue: '0.3' },
        { name: 'power_w', label: t('aurion.elec_load_w'), type: 'number', step: '1', defaultValue: '100' },
        { name: 'voltage_v', label: t('aurion.elec_voltage_v'), type: 'number', step: '1', defaultValue: '127' },
        { name: 'circuit_id', label: t('aurion.circuit'), defaultValue: 'CIR_MAIN' },
        { name: 'architecture_element_id', label: t('aurion.disc_architecture_element'), defaultValue: '' },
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
        t('aurion.elec_point_summary_template', undefined, { type: String(item.point_type || 'outlet'), power: String(item.power_w ?? 0), circuit: String(item.circuit_id || 'n/a') }),
    },
    {
      key: 'conduits',
      label: t('aurion.elec_conduits'),
      endpoint: basePath ? `${basePath}/condutos` : '',
      idPrefix: 'CDT',
      description: t('aurion.elec_conduits_desc'),
      allowDelete: false,
      extractItems: (payload) => payload?.conduits ?? [],
      fields: [
        { name: 'id', label: 'ID' },
        { name: 'floor', label: t('aurion.disc_floor'), defaultValue: 'L1' },
        { name: 'start_x', label: 'X1', type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'start_y', label: 'Y1', type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'start_z', label: 'Z1', type: 'number', step: '0.1', defaultValue: '2.6' },
        { name: 'end_x', label: 'X2', type: 'number', step: '0.1', defaultValue: '4' },
        { name: 'end_y', label: 'Y2', type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'end_z', label: 'Z2', type: 'number', step: '0.1', defaultValue: '2.6' },
        { name: 'diameter_mm', label: t('aurion.elec_diameter_mm'), type: 'number', step: '1', defaultValue: '25' },
        { name: 'circuit_id', label: t('aurion.circuit'), defaultValue: 'CIR_MAIN' },
        { name: 'architecture_element_id', label: t('aurion.disc_architecture_element'), defaultValue: '' },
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
        t('aurion.elec_conduit_summary_template', undefined, { circuit: String(item.circuit_id || 'CIR_MAIN'), diameter: String(item.diameter_mm ?? 25) }),
    },
  ]
}

function metrics(summary: any, itemsByResource: Record<string, any[]>) {
  const counts = summary?.summary?.counts ?? summary?.counts ?? {}
  const materials = summary?.materials ?? summary?.summary?.materials ?? {}
  const connectionFeedback = summary?.summary?.connection_feedback ?? {}
  return [
    { label: t('aurion.elec_circuits'), value: String(counts.circuits ?? itemsByResource.circuits?.length ?? 0) },
    { label: t('aurion.elec_points'), value: String(counts.points ?? itemsByResource.points?.length ?? 0) },
    { label: t('aurion.elec_conduits'), value: String(counts.conduits ?? itemsByResource.conduits?.length ?? 0) },
    { label: t('aurion.jupiter_installed_load'), value: `${Number(materials.installed_power_w ?? 0).toFixed(0)} W` },
    { label: t('aurion.elec_estimated_conductor'), value: `${Number(materials.estimated_conductor_length_m ?? 0).toFixed(1)} m` },
    {
      label: t('aurion.elec_connected_points'),
      value: `${Number(connectionFeedback.connected_point_count ?? 0)}/${Number(connectionFeedback.point_count ?? 0)}`,
    },
    { label: t('aurion.elec_connection'), value: String(connectionFeedback.status ?? 'pending') },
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
  const i18nTick = useI18nTick() // re-render ao trocar idioma/país
  const currentProject = useAppStore((state) => state.currentProject)
  const setProject = useAppStore((state) => state.setProject)
  const [projectId, setProjectId] = React.useState(currentProject?.id || '')
  const [revisionId, setRevisionId] = React.useState('')
  const [latestRevision, setLatestRevision] = React.useState<RevisionSummary | null>(null)
  const [statusMessage, setStatusMessage] = React.useState(
    t('aurion.elec_initial_status')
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
    setStatusMessage(t('aurion.disc_revision_applied_template', undefined, { revision: nextRevisionId, module: 'Jupiter' }))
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
  const resources = React.useMemo(() => createResources(projectId, revisionId), [projectId, revisionId, i18nTick])
  const workspaceState = React.useMemo(
    () =>
      resolveRevisionWorkspaceState({
        moduleLabel: 'Jupiter',
        projectId,
        revisionId,
        latestRevision,
        loadingRevision,
        errorMessage,
        missingProjectDetail: t('aurion.elec_missing_project'),
        missingRevisionDetail:
          t('aurion.elec_missing_revision'),
        onRefresh: () => void refreshProjectContext(),
        onUseLatestRevision: latestRevision ? applyLatestRevision : undefined,
      }),
    [applyLatestRevision, errorMessage, i18nTick, latestRevision, loadingRevision, projectId, refreshProjectContext, revisionId]
  )

  return (
    <div className="flex h-full min-h-0 flex-col bg-slate-50">
      <div className="border-b border-slate-200 bg-white px-5 py-4">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <h2 className="text-xl font-semibold text-slate-900">Jupiter</h2>
            <p className="text-sm text-slate-600">
              {t('aurion.elec_header_desc')}
            </p>
          </div>
          <div className="grid gap-2 md:grid-cols-[180px_160px_auto]">
            <Input value={projectId} placeholder="project_id" onChange={(event) => setProjectId(event.target.value)} />
            <Input value={revisionId} placeholder="revision_id" onChange={(event) => setRevisionId(event.target.value)} />
            <Button type="button" variant="outline" onClick={() => void refreshProjectContext()} disabled={loadingRevision}>
              {loadingRevision ? t('aurion.cat_updating') : t('aurion.disc_update_revision')}
            </Button>
          </div>
        </div>
        <div className="mt-3 flex flex-wrap gap-3 text-xs text-slate-500">
          <span>{t('aurion.disc_project_label')} {projectId || 'n/a'}</span>
          <span>{t('aurion.disc_active_revision_label')} {revisionId || latestRevision?.revision_id || 'n/a'}</span>
          <span>{t('aurion.disc_last_published_revision_label')} {latestRevision?.revision_id || 'n/a'}</span>
        </div>
        {statusMessage ? <p className="mt-2 text-sm text-sky-700">{statusMessage}</p> : null}
        {errorMessage ? <p className="mt-2 text-sm text-rose-700">{errorMessage}</p> : null}
      </div>

      <div className="min-h-0 flex-1">
        <DisciplineWorkspace
          title="Jupiter"
          subtitle={t('aurion.elec_subtitle')}
          projectId={projectId}
          revisionId={revisionId}
          summaryEndpoint={workspaceReady ? `/electrical/project/${projectId}/summary?revision_id=${encodeURIComponent(revisionId)}` : undefined}
          uiMode="minimal"
          workspaceReady={workspaceReady}
          workspaceDisabledReason={t('aurion.elec_disabled_reason')}
          workspaceState={workspaceState}
          resources={resources}
          authoringKit={{
            createTools: [t('aurion.elec_tool_point'), t('aurion.circuit'), t('aurion.elec_tool_conduit'), t('aurion.jupiter_tool_panel')],
            modifyTools: [t('aurion.jupiter_tool_move_point'), t('aurion.elec_tool_adjust_route'), t('aurion.elec_tool_snap_reference'), t('aurion.elec_tool_reorganize_circuit')],
            analyzeTools: [t('aurion.elec_tool_panel_schedule'), t('aurion.voltage_drop'), t('aurion.disc_consistency'), t('aurion.disc_warnings_abnt')],
            defaultMode: t('aurion.elec_default_mode'),
            spatialEditingHint: t('aurion.elec_spatial_hint'),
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
                  <div className="font-medium text-slate-900">{t('aurion.elec_flow_title')}</div>
                  <div>
                    {t('aurion.elec_aux_desc')}
                  </div>
                </div>
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  onClick={async () => {
                    if (!workspaceReady) {
                      setErrorMessage(t('aurion.elec_resolve_before_start'))
                      return
                    }
                    const response = await disciplineEnginesAPI.createElectricalProject(projectId, revisionId, { level_id: 'L1' })
                    if (response.error) {
                      setErrorMessage(response.error)
                      return
                    }
                    setStatusMessage(t('aurion.elec_project_created'))
                    setErrorMessage('')
                    await reloadWorkspace()
                  }}
                >
                  {t('aurion.disc_create_base')}
                </Button>
                <Button
                  type="button"
                  size="sm"
                  onClick={async () => {
                    if (!workspaceReady) {
                      setErrorMessage(t('aurion.elec_resolve_before_sizing'))
                      return
                    }
                    const response = await disciplineEnginesAPI.dimensionElectricalProject(projectId, revisionId)
                    if (response.error) {
                      setErrorMessage(response.error)
                      return
                    }
                    setStatusMessage(t('aurion.elec_sizing_done'))
                    setErrorMessage('')
                    await reloadWorkspace()
                  }}
                >
                  {t('aurion.dimension')}
                </Button>
                <div className="w-full rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-600">
                  {t('aurion.elec_counts_template', undefined, { circuits: itemsByResource.circuits?.length ?? 0, points: itemsByResource.points?.length ?? 0, conduits: itemsByResource.conduits?.length ?? 0, schedule: Number(summaryPayload?.summary?.panel_schedule_count ?? 0) })}
                </div>
              </div>
              <div>
                {t('aurion.disc_active_selection')}: {selectedViewerElement ? `${String(selectedViewerElement.id)} | ${String(selectedViewerElement.type || t('aurion.disc_element_lower'))}` : t('aurion.disc_none_fem')}.
              </div>
              <div>
                {t('aurion.elec_last_processing')} {String(summaryPayload?.last_dimensioning?.computed_at || t('aurion.elec_not_executed_yet'))}
              </div>
              <div>
                {t('aurion.elec_arch_refs_template', undefined, { valid: Number(summaryPayload?.summary?.architecture_reference_count ?? 0), available: Number(summaryPayload?.summary?.architecture_available_count ?? 0) })}
              </div>
              <div>
                {t('aurion.elec_struct_deps_template', undefined, { count: Number(summaryPayload?.summary?.structural_dependency_count ?? 0) })}
              </div>
              <div>
                {t('aurion.elec_connection_template', undefined, { status: String(summaryPayload?.summary?.connection_feedback?.status || 'pending'), connected: Number(summaryPayload?.summary?.connection_feedback?.connected_point_count ?? 0), points: Number(summaryPayload?.summary?.connection_feedback?.point_count ?? 0), routed: Number(summaryPayload?.summary?.connection_feedback?.routed_circuit_count ?? 0), circuits: Number(summaryPayload?.summary?.connection_feedback?.circuit_count ?? 0) })}
              </div>
              <div
                className={`rounded-lg border px-3 py-2 text-xs ${
                  String(summaryPayload?.summary?.circuit_consistency_status || 'warning') === 'pass'
                    ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
                    : 'border-amber-200 bg-amber-50 text-amber-800'
                }`}
              >
                {String(summaryPayload?.summary?.circuit_consistency_message || t('aurion.elec_sizing_hint'))}
              </div>
            </div>
          )}
        />
      </div>
    </div>
  )
}
