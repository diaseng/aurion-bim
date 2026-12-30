import React from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'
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
      label: t('aurion.str_analyses_plain'),
      endpoint,
      idPrefix: 'STR',
      description: t('aurion.str_analyses_desc'),
      allowDelete: false,
      extractItems: (payload) => payload?.analyses ?? [],
      fields: [
        { name: 'id', label: 'ID' },
        { name: 'floor', label: t('aurion.disc_floor'), defaultValue: 'L1' },
        { name: 'column_x', label: t('aurion.str_column_x'), type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'column_y', label: t('aurion.str_column_y'), type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'column_z', label: t('aurion.str_column_z'), type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'beam_start_x', label: t('aurion.str_beam_x1'), type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'beam_start_y', label: t('aurion.str_beam_y1'), type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'beam_start_z', label: t('aurion.str_beam_z1'), type: 'number', step: '0.1', defaultValue: '3' },
        { name: 'beam_end_x', label: t('aurion.str_beam_x2'), type: 'number', step: '0.1', defaultValue: '4' },
        { name: 'beam_end_y', label: t('aurion.str_beam_y2'), type: 'number', step: '0.1', defaultValue: '0' },
        { name: 'beam_end_z', label: t('aurion.str_beam_z2'), type: 'number', step: '0.1', defaultValue: '3' },
        { name: 'live_load_kn_m2', label: t('aurion.str_live_load'), type: 'number', step: '0.1', defaultValue: '2' },
        { name: 'tributary_area_m2', label: t('aurion.str_tributary_area_plain'), type: 'number', step: '0.1', defaultValue: '48' },
        { name: 'affected_element_id', label: t('aurion.str_affected_element'), defaultValue: '' },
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
        t('aurion.str_summary_template', undefined, { volume: String(item.analysis?.total_structural_volume_m3 ?? 0), load: String(item.analysis?.total_load_kn ?? 0) }),
    },
  ]
}

function metrics(summary: any, itemsByResource: Record<string, any[]>) {
  const gridCoherence = summary?.summary?.grid_coherence ?? {}
  const connectionFeedback = summary?.summary?.connection_feedback ?? {}
  return [
    { label: t('aurion.str_analyses_plain'), value: String(summary?.summary?.count ?? itemsByResource.analyses?.length ?? 0) },
    { label: t('aurion.str_volume'), value: `${Number(summary?.summary?.total_structural_volume_m3 ?? 0).toFixed(2)} m3` },
    { label: t('aurion.str_total_load'), value: `${Number(summary?.summary?.total_load_kn ?? 0).toFixed(1)} kN` },
    { label: t('aurion.grid'), value: String(gridCoherence.status ?? 'pending') },
    { label: t('aurion.str_supports'), value: t('aurion.str_beams_template', undefined, { supported: Number(connectionFeedback.supported_beam_count ?? 0), total: Number(connectionFeedback.beam_count ?? 0) }) },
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
  const i18nTick = useI18nTick() // re-render ao trocar idioma/país
  const currentProject = useAppStore((state) => state.currentProject)
  const setProject = useAppStore((state) => state.setProject)
  const [projectId, setProjectId] = React.useState(currentProject?.id || '')
  const [revisionId, setRevisionId] = React.useState('')
  const [latestRevision, setLatestRevision] = React.useState<RevisionSummary | null>(null)
  const [statusMessage, setStatusMessage] = React.useState(
    t('aurion.str_initial_status')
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
    setStatusMessage(t('aurion.disc_revision_applied_template', undefined, { revision: nextRevisionId, module: 'Vulcano' }))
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
        moduleLabel: 'Vulcano',
        projectId,
        revisionId,
        latestRevision,
        loadingRevision,
        errorMessage,
        missingProjectDetail: t('aurion.str_missing_project'),
        missingRevisionDetail:
          t('aurion.str_missing_revision'),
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
            <h2 className="text-xl font-semibold text-slate-900">Vulcano</h2>
            <p className="text-sm text-slate-600">
              {t('aurion.str_header_desc')}
            </p>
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
          <span>{t('aurion.disc_project_label')} {projectId || 'n/a'}</span>
          <span>{t('aurion.disc_active_revision_plain_label')} {revisionId || latestRevision?.revision_id || 'n/a'}</span>
          <span>{t('aurion.disc_last_published_revision_plain_label')} {latestRevision?.revision_id || 'n/a'}</span>
        </div>
        {statusMessage ? <p className="mt-2 text-sm text-sky-700">{statusMessage}</p> : null}
        {errorMessage ? <p className="mt-2 text-sm text-rose-700">{errorMessage}</p> : null}
      </div>

      <div className="min-h-0 flex-1">
        <DisciplineWorkspace
          title="Vulcano"
          subtitle={t('aurion.str_subtitle')}
          projectId={projectId}
          revisionId={revisionId}
          summaryEndpoint={workspaceReady ? `/structural/project/${projectId}/summary?revision_id=${encodeURIComponent(revisionId)}` : undefined}
          uiMode="minimal"
          workspaceReady={workspaceReady}
          workspaceDisabledReason={t('aurion.str_disabled_reason')}
          workspaceState={workspaceState}
          resources={resources}
          authoringKit={{
            createTools: [t('aurion.grid'), t('aurion.vulcano_tool_column'), t('aurion.vulcano_tool_beam'), t('aurion.foundation')],
            modifyTools: [t('aurion.vulcano_tool_move_axis'), t('aurion.str_tool_snap'), t('aurion.str_tool_adjust_section'), t('aurion.str_tool_copy_level')],
            analyzeTools: [t('aurion.vulcano_precheck'), t('aurion.vulcano_load_path'), t('aurion.str_tool_summary'), t('aurion.warnings')],
            defaultMode: t('aurion.str_default_mode'),
            spatialEditingHint: t('aurion.str_spatial_hint'),
          }}
          buildScene={buildScene}
          getMetrics={metrics}
          getBrowserSections={({ summaryPayload, itemsByResource }) =>
            buildVulcanoBrowserSections(summaryPayload, itemsByResource)
          }
          renderAuxPanel={({ summaryPayload, reloadWorkspace, itemsByResource, selectedViewerElement }) => (
            <div className="space-y-3 text-sm text-slate-600">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="font-medium text-slate-900">{t('aurion.str_flow_title')}</div>
                <div className="flex flex-wrap gap-2">
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    onClick={async () => {
                      if (!workspaceReady) {
                        setErrorMessage(t('aurion.str_resolve_before_start'))
                        return
                      }
                      const response = await disciplineEnginesAPI.createStructuralProjectFromReference(projectId, revisionId, { level_id: 'L1' })
                      if (response.error) {
                        setErrorMessage(response.error)
                        return
                      }
                      setStatusMessage(t('aurion.str_project_created'))
                      setErrorMessage('')
                      await reloadWorkspace()
                    }}
                  >
                    {t('aurion.str_base_on_architecture')}
                  </Button>
                  <Button
                    type="button"
                    size="sm"
                    onClick={async () => {
                      if (!workspaceReady) {
                        setErrorMessage(t('aurion.str_resolve_before_precheck'))
                        return
                      }
                      const response = await disciplineEnginesAPI.runStructuralPrecheck(projectId, revisionId)
                      if (response.error) {
                        setErrorMessage(response.error)
                        return
                      }
                      setStatusMessage(t('aurion.str_precheck_done'))
                      setErrorMessage('')
                      await reloadWorkspace()
                    }}
                  >
                    {t('aurion.str_run_precheck')}
                  </Button>
                </div>
              </div>
              <div>
                {t('aurion.disc_active_selection')}: {selectedViewerElement ? `${String(selectedViewerElement.id)} | ${String(selectedViewerElement.type || t('aurion.disc_element_lower'))}` : t('aurion.disc_none_fem')}.
              </div>
              <div>
                {t('aurion.str_load_template', undefined, { total: Number(summaryPayload?.summary?.total_load_kn ?? 0).toFixed(1), distributed: Number(summaryPayload?.summary?.beam_distributed_load_kn_m ?? 0).toFixed(1) })}
              </div>
              <div>
                {t('aurion.str_counts_template', undefined, { analyses: itemsByResource.analyses?.length ?? 0, grids: Number(summaryPayload?.summary?.grid_count ?? 0), columns: Number(summaryPayload?.summary?.column_count ?? 0), beams: Number(summaryPayload?.summary?.beam_count ?? 0), foundations: Number(summaryPayload?.summary?.foundation_count ?? 0) })}
              </div>
              <div>
                {t('aurion.str_grid_coherence_template', undefined, { status: String(summaryPayload?.summary?.grid_coherence?.status || 'pending'), delta: Number(summaryPayload?.summary?.grid_coherence?.max_spacing_delta_m ?? 0).toFixed(2) })}
              </div>
              <div>
                {t('aurion.str_beam_supports_template', undefined, { supported: Number(summaryPayload?.summary?.connection_feedback?.supported_beam_count ?? 0), beams: Number(summaryPayload?.summary?.connection_feedback?.beam_count ?? 0), linked: Number(summaryPayload?.summary?.connection_feedback?.supported_column_count ?? 0), columns: Number(summaryPayload?.summary?.connection_feedback?.column_count ?? 0) })}
              </div>
              <div
                className={`rounded-lg border px-3 py-2 text-xs ${
                  String(summaryPayload?.summary?.precheck_status || 'pending') === 'pass'
                    ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
                    : 'border-amber-200 bg-amber-50 text-amber-800'
                }`}
              >
                {String(summaryPayload?.summary?.precheck_message || t('aurion.str_precheck_hint'))}
              </div>
              {summaryPayload?.summary?.latest_precheck?.warnings?.length ? (
                <div className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800">
                  {String(summaryPayload.summary.latest_precheck.warnings[0])}
                </div>
              ) : null}
              <div>
                {t('aurion.str_snapshot_note')}
              </div>
            </div>
          )}
        />
      </div>
    </div>
  )
}
