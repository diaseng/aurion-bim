import React from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'
import { Button } from '@/components/ui'

interface VestaWallSelection {
  id: string
  levelId: string
  lengthM: number
  thicknessM: number
  heightM: number
  start: [number, number]
  end: [number, number]
}

interface SnapPreviewSummary {
  snapMode: string
  snappedPoint: [number, number]
  nearestLabel?: string
  distanceM?: number | null
}

interface DocumentationCue {
  scaleLabel: string
  roomNames: string[]
  dimensionLabels: string[]
}

interface ConsistencySummary {
  status: 'pass' | 'warning'
  headline: string
  issueCount: number
  roomCount: number
  unnamedRoomCount: number
  openingCount: number
  shortWallCount: number
  duplicateWallCount: number
  orphanedOpeningCount: number
  overlappingOpeningCount: number
  issues: string[]
}

interface VestaDirectModelingPanelProps {
  wall: VestaWallSelection | null
  selectionBadge?: string
  contextHandleCount: number
  snapPreview: SnapPreviewSummary | null
  constraints: {
    lockAxisX: boolean
    lockAxisY: boolean
    orthogonalLock: boolean
    keepThickness: boolean
  }
  relationConstraints: Array<{
    id: string
    type: string
    referenceId: string
    targetId: string
    satisfied: boolean
  }>
  referenceWallId: string
  documentationCue: DocumentationCue
  consistencySummary: ConsistencySummary
  onToggleConstraint: (key: 'lockAxisX' | 'lockAxisY' | 'orthogonalLock' | 'keepThickness') => void
  onReferenceWallIdChange: (value: string) => void
  onApplyRelationConstraint: (type: 'align' | 'parallel' | 'perpendicular') => void
  onGripMove: (dx: number, dy: number) => void
  onVertexMove: (vertexIndex: 0 | 1, dx: number, dy: number) => void
  onRefreshContext: () => void
  onPreviewSnap: () => void
  onCreateGuide: () => void
  onRefreshConstraints: () => void
}

function gripButton(
  label: string,
  onClick: () => void,
  variant: 'outline' | 'default' = 'outline'
) {
  return (
    <Button type="button" size="sm" variant={variant} onClick={onClick}>
      {label}
    </Button>
  )
}

export const VestaDirectModelingPanel: React.FC<VestaDirectModelingPanelProps> = ({
  wall,
  selectionBadge,
  contextHandleCount,
  snapPreview,
  constraints,
  relationConstraints,
  referenceWallId,
  documentationCue,
  consistencySummary,
  onToggleConstraint,
  onReferenceWallIdChange,
  onApplyRelationConstraint,
  onGripMove,
  onVertexMove,
  onRefreshContext,
  onPreviewSnap,
  onCreateGuide,
  onRefreshConstraints,
}) => {
  useI18nTick() // re-render ao trocar idioma/país
  return (
  <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
    <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
      <div>
        <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-700">
          {t('aurion.vdm_title')}
        </h3>
        <p className="mt-1 text-sm text-slate-600">
          {t('aurion.vdm_desc')}
        </p>
      </div>
      <div className="flex flex-wrap gap-2">
        <Button type="button" size="sm" variant="outline" onClick={onRefreshContext}>
          {t('aurion.vdm_refresh_context')}
        </Button>
        <Button type="button" size="sm" variant="outline" onClick={onPreviewSnap}>
          {t('aurion.vdm_snap_preview')}
        </Button>
        <Button type="button" size="sm" variant="outline" onClick={onCreateGuide}>
          {t('aurion.vdm_create_guide')}
        </Button>
        <Button type="button" size="sm" variant="outline" onClick={onRefreshConstraints}>
          {t('aurion.vdm_reload_constraints')}
        </Button>
      </div>
    </div>

    <div className="mt-3 grid gap-3 xl:grid-cols-[1.15fr_1fr]">
      <div className="space-y-3 rounded-xl border border-slate-200 bg-white p-3">
        <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500">
          <span className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1">
            {t('aurion.vdm_selection_template', undefined, { selection: selectionBadge || t('aurion.disc_none_fem') })}
          </span>
          <span className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1">
            {t('aurion.vdm_handles_template', undefined, { count: contextHandleCount })}
          </span>
          <span className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1">
            {t('aurion.vdm_scale_template', undefined, { scale: documentationCue.scaleLabel })}
          </span>
        </div>

        {wall ? (
          <>
            <div className="grid gap-2 sm:grid-cols-2">
              <div className="rounded-lg border border-slate-100 bg-slate-50 px-3 py-2 text-sm text-slate-700">
                <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.wall')}</div>
                <div className="mt-1 font-medium text-slate-900">{wall.id}</div>
                <div className="mt-1 text-xs text-slate-500">{t('aurion.vdm_level_template', undefined, { level: wall.levelId })}</div>
              </div>
              <div className="rounded-lg border border-slate-100 bg-slate-50 px-3 py-2 text-sm text-slate-700">
                <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.vdm_dimensions_plain')}</div>
                <div className="mt-1 font-medium text-slate-900">{wall.lengthM.toFixed(2)} m</div>
                <div className="mt-1 text-xs text-slate-500">
                  e={wall.thicknessM.toFixed(2)} m | h={wall.heightM.toFixed(2)} m
                </div>
              </div>
            </div>

            <div className="rounded-lg border border-slate-100 bg-slate-50 px-3 py-3">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.vdm_grips_drag')}</div>
              <div className="mt-2 flex flex-wrap gap-2">
                {gripButton(t('aurion.vdm_move_neg_x'), () => onGripMove(-0.25, 0))}
                {gripButton(t('aurion.vdm_move_pos_x'), () => onGripMove(0.25, 0))}
                {gripButton(t('aurion.vdm_move_neg_y'), () => onGripMove(0, -0.25))}
                {gripButton(t('aurion.vdm_move_pos_y'), () => onGripMove(0, 0.25))}
                {gripButton(t('aurion.vdm_start_neg_x'), () => onVertexMove(0, -0.25, 0))}
                {gripButton(t('aurion.vdm_start_pos_x'), () => onVertexMove(0, 0.25, 0))}
                {gripButton(t('aurion.vdm_end_neg_x'), () => onVertexMove(1, -0.25, 0))}
                {gripButton(t('aurion.vdm_end_pos_x'), () => onVertexMove(1, 0.25, 0))}
                {gripButton(t('aurion.vdm_start_neg_y'), () => onVertexMove(0, 0, -0.25))}
                {gripButton(t('aurion.vdm_start_pos_y'), () => onVertexMove(0, 0, 0.25))}
                {gripButton(t('aurion.vdm_end_neg_y'), () => onVertexMove(1, 0, -0.25))}
                {gripButton(t('aurion.vdm_end_pos_y'), () => onVertexMove(1, 0, 0.25))}
              </div>
            </div>
          </>
        ) : (
          <div className="rounded-lg border border-dashed border-slate-200 bg-slate-50 px-3 py-4 text-sm text-slate-500">
            {t('aurion.vdm_select_wall')}
          </div>
        )}
      </div>

      <div className="space-y-3">
        <div className="rounded-xl border border-slate-200 bg-white p-3">
          <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.props_constraints')}</div>
          <div className="mt-2 flex flex-wrap gap-2">
            <Button
              type="button"
              size="sm"
              variant={constraints.lockAxisX ? 'default' : 'outline'}
              onClick={() => onToggleConstraint('lockAxisX')}
            >
              {t('aurion.vdm_lock_x')}
            </Button>
            <Button
              type="button"
              size="sm"
              variant={constraints.lockAxisY ? 'default' : 'outline'}
              onClick={() => onToggleConstraint('lockAxisY')}
            >
              {t('aurion.vdm_lock_y')}
            </Button>
            <Button
              type="button"
              size="sm"
              variant={constraints.orthogonalLock ? 'default' : 'outline'}
              onClick={() => onToggleConstraint('orthogonalLock')}
            >
              {t('aurion.vdm_ortho')}
            </Button>
            <Button
              type="button"
              size="sm"
              variant={constraints.keepThickness ? 'default' : 'outline'}
              onClick={() => onToggleConstraint('keepThickness')}
            >
              {t('aurion.vdm_keep_thickness')}
            </Button>
          </div>
          <div className="mt-3 rounded-lg border border-slate-100 bg-slate-50 px-3 py-3">
            <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.vdm_wall_relations_plain')}</div>
            <div className="mt-2 text-xs text-slate-600">
              {t('aurion.vdm_relations_desc')}
            </div>
            <input
              className="mt-3 w-full rounded-md border border-slate-200 bg-white px-3 py-2 text-sm text-slate-700 outline-none focus:border-slate-400"
              value={referenceWallId}
              onChange={(event) => onReferenceWallIdChange(event.target.value)}
              placeholder={t('aurion.vdm_reference_placeholder_plain')}
            />
            <div className="mt-3 flex flex-wrap gap-2">
              <Button type="button" size="sm" variant="outline" onClick={() => onApplyRelationConstraint('align')}>
                {t('aurion.vdm_align')}
              </Button>
              <Button type="button" size="sm" variant="outline" onClick={() => onApplyRelationConstraint('parallel')}>
                {t('aurion.vdm_parallel')}
              </Button>
              <Button type="button" size="sm" variant="outline" onClick={() => onApplyRelationConstraint('perpendicular')}>
                {t('aurion.vdm_perpendicular')}
              </Button>
            </div>
            {relationConstraints.length ? (
              <div className="mt-3 space-y-2 text-xs text-slate-600">
                {relationConstraints.slice(0, 4).map((constraint) => (
                  <div key={constraint.id} className="rounded-md border border-slate-200 bg-white px-2 py-2">
                    <div className="font-medium text-slate-800">
                      {constraint.type} | {constraint.referenceId} {'->'} {constraint.targetId}
                    </div>
                    <div className="mt-1">
                      {constraint.satisfied ? t('aurion.vdm_satisfied') : t('aurion.vdm_pending_solver')}
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="mt-3 text-xs text-slate-500">
                {t('aurion.vdm_no_relation_plain')}
              </div>
            )}
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-3">
          <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.vdm_snap_advanced_plain')}</div>
          {snapPreview ? (
            <div className="mt-2 space-y-1 text-sm text-slate-600">
              <div>
                {t('aurion.vdm_mode_template', undefined, { mode: snapPreview.snapMode })}
              </div>
              <div>
                {t('aurion.vdm_point_template', undefined, { x: snapPreview.snappedPoint[0].toFixed(2), y: snapPreview.snappedPoint[1].toFixed(2) })}
              </div>
              <div>
                {t('aurion.vdm_target_template', undefined, { target: snapPreview.nearestLabel || 'grid', distance: typeof snapPreview.distanceM === 'number' ? `${snapPreview.distanceM.toFixed(2)} m` : 'n/a' })}
              </div>
            </div>
          ) : (
            <div className="mt-2 text-sm text-slate-500">
              {t('aurion.vdm_snap_hint')}
            </div>
          )}
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-3">
          <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.vdm_doc_polish')}</div>
          <div className="mt-2 text-sm text-slate-600">
            {t('aurion.vdm_rooms_template', undefined, { rooms: documentationCue.roomNames.join(', ') || t('aurion.vdm_name_rooms') })}
          </div>
          <div className="mt-2 flex flex-wrap gap-2">
            {documentationCue.dimensionLabels.slice(0, 6).map((label) => (
              <span
                key={label}
                className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-[11px] text-slate-600"
              >
                {label}
              </span>
            ))}
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-3">
          <div className="flex items-center justify-between gap-2">
            <div className="text-[11px] uppercase tracking-wide text-slate-500">{t('aurion.vdm_consistency_after')}</div>
            <span
              className={`rounded-full px-2 py-1 text-[10px] font-medium ${
                consistencySummary.status === 'pass'
                  ? 'border border-emerald-200 bg-emerald-50 text-emerald-700'
                  : 'border border-amber-200 bg-amber-50 text-amber-700'
              }`}
            >
              {consistencySummary.status === 'pass' ? t('aurion.vdm_consistent_lower') : t('aurion.vdm_alerts_template', undefined, { count: consistencySummary.issueCount })}
            </span>
          </div>
          <div className="mt-2 text-sm text-slate-600">{consistencySummary.headline}</div>
          <div className="mt-3 grid gap-2 sm:grid-cols-2">
            <div className="rounded-lg border border-slate-100 bg-slate-50 px-3 py-2 text-xs text-slate-600">
              <div>{t('aurion.vdm_hosted_openings_template', undefined, { count: consistencySummary.openingCount })}</div>
              <div>{t('aurion.vdm_named_rooms_template', undefined, { named: Math.max(0, consistencySummary.roomCount - consistencySummary.unnamedRoomCount), total: consistencySummary.roomCount })}</div>
            </div>
            <div className="rounded-lg border border-slate-100 bg-slate-50 px-3 py-2 text-xs text-slate-600">
              <div>{t('aurion.vdm_short_walls_template', undefined, { count: consistencySummary.shortWallCount })}</div>
              <div>{t('aurion.vdm_invalid_hosts_template', undefined, { count: consistencySummary.orphanedOpeningCount })}</div>
            </div>
          </div>
          {consistencySummary.issues.length ? (
            <div className="mt-3 space-y-1 text-xs text-amber-700">
              {consistencySummary.issues.slice(0, 3).map((issue) => (
                <div key={issue}>{issue}</div>
              ))}
            </div>
          ) : (
            <div className="mt-3 text-xs text-emerald-700">
              {t('aurion.vdm_no_alerts_plain')}
            </div>
          )}
        </div>
      </div>
    </div>
  </div>
  )
}
