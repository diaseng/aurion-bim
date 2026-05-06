import React from 'react'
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
}) => (
  <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
    <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
      <div>
        <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-700">
          Vesta direct modeling
        </h3>
        <p className="mt-1 text-sm text-slate-600">
          Grips visuais, nudges por arraste guiado, snap avancado e constraints simples sobre a
          parede selecionada.
        </p>
      </div>
      <div className="flex flex-wrap gap-2">
        <Button type="button" size="sm" variant="outline" onClick={onRefreshContext}>
          Atualizar contexto
        </Button>
        <Button type="button" size="sm" variant="outline" onClick={onPreviewSnap}>
          Preview de snap
        </Button>
        <Button type="button" size="sm" variant="outline" onClick={onCreateGuide}>
          Criar guide persistente
        </Button>
        <Button type="button" size="sm" variant="outline" onClick={onRefreshConstraints}>
          Recarregar constraints
        </Button>
      </div>
    </div>

    <div className="mt-3 grid gap-3 xl:grid-cols-[1.15fr_1fr]">
      <div className="space-y-3 rounded-xl border border-slate-200 bg-white p-3">
        <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500">
          <span className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1">
            selecao {selectionBadge || 'nenhuma'}
          </span>
          <span className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1">
            handles {contextHandleCount}
          </span>
          <span className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1">
            escala {documentationCue.scaleLabel}
          </span>
        </div>

        {wall ? (
          <>
            <div className="grid gap-2 sm:grid-cols-2">
              <div className="rounded-lg border border-slate-100 bg-slate-50 px-3 py-2 text-sm text-slate-700">
                <div className="text-[11px] uppercase tracking-wide text-slate-500">Parede</div>
                <div className="mt-1 font-medium text-slate-900">{wall.id}</div>
                <div className="mt-1 text-xs text-slate-500">Nivel {wall.levelId}</div>
              </div>
              <div className="rounded-lg border border-slate-100 bg-slate-50 px-3 py-2 text-sm text-slate-700">
                <div className="text-[11px] uppercase tracking-wide text-slate-500">Dimensoes</div>
                <div className="mt-1 font-medium text-slate-900">{wall.lengthM.toFixed(2)} m</div>
                <div className="mt-1 text-xs text-slate-500">
                  e={wall.thicknessM.toFixed(2)} m | h={wall.heightM.toFixed(2)} m
                </div>
              </div>
            </div>

            <div className="rounded-lg border border-slate-100 bg-slate-50 px-3 py-3">
              <div className="text-[11px] uppercase tracking-wide text-slate-500">Grips e arraste</div>
              <div className="mt-2 flex flex-wrap gap-2">
                {gripButton('Mover -X', () => onGripMove(-0.25, 0))}
                {gripButton('Mover +X', () => onGripMove(0.25, 0))}
                {gripButton('Mover -Y', () => onGripMove(0, -0.25))}
                {gripButton('Mover +Y', () => onGripMove(0, 0.25))}
                {gripButton('Start -X', () => onVertexMove(0, -0.25, 0))}
                {gripButton('Start +X', () => onVertexMove(0, 0.25, 0))}
                {gripButton('End -X', () => onVertexMove(1, -0.25, 0))}
                {gripButton('End +X', () => onVertexMove(1, 0.25, 0))}
                {gripButton('Start -Y', () => onVertexMove(0, 0, -0.25))}
                {gripButton('Start +Y', () => onVertexMove(0, 0, 0.25))}
                {gripButton('End -Y', () => onVertexMove(1, 0, -0.25))}
                {gripButton('End +Y', () => onVertexMove(1, 0, 0.25))}
              </div>
            </div>
          </>
        ) : (
          <div className="rounded-lg border border-dashed border-slate-200 bg-slate-50 px-3 py-4 text-sm text-slate-500">
            Selecione uma parede no viewer para habilitar grips, drag guiado e constraints.
          </div>
        )}
      </div>

      <div className="space-y-3">
        <div className="rounded-xl border border-slate-200 bg-white p-3">
          <div className="text-[11px] uppercase tracking-wide text-slate-500">Constraints</div>
          <div className="mt-2 flex flex-wrap gap-2">
            <Button
              type="button"
              size="sm"
              variant={constraints.lockAxisX ? 'default' : 'outline'}
              onClick={() => onToggleConstraint('lockAxisX')}
            >
              Lock X
            </Button>
            <Button
              type="button"
              size="sm"
              variant={constraints.lockAxisY ? 'default' : 'outline'}
              onClick={() => onToggleConstraint('lockAxisY')}
            >
              Lock Y
            </Button>
            <Button
              type="button"
              size="sm"
              variant={constraints.orthogonalLock ? 'default' : 'outline'}
              onClick={() => onToggleConstraint('orthogonalLock')}
            >
              Ortho
            </Button>
            <Button
              type="button"
              size="sm"
              variant={constraints.keepThickness ? 'default' : 'outline'}
              onClick={() => onToggleConstraint('keepThickness')}
            >
              Preservar espessura
            </Button>
          </div>
          <div className="mt-3 rounded-lg border border-slate-100 bg-slate-50 px-3 py-3">
            <div className="text-[11px] uppercase tracking-wide text-slate-500">Relacoes entre paredes</div>
            <div className="mt-2 text-xs text-slate-600">
              Use uma parede de referencia para manter alinhamento, paralelismo ou perpendicularidade apos a edicao.
            </div>
            <input
              className="mt-3 w-full rounded-md border border-slate-200 bg-white px-3 py-2 text-sm text-slate-700 outline-none focus:border-slate-400"
              value={referenceWallId}
              onChange={(event) => onReferenceWallIdChange(event.target.value)}
              placeholder="Parede de referencia (ex.: W_001)"
            />
            <div className="mt-3 flex flex-wrap gap-2">
              <Button type="button" size="sm" variant="outline" onClick={() => onApplyRelationConstraint('align')}>
                Align
              </Button>
              <Button type="button" size="sm" variant="outline" onClick={() => onApplyRelationConstraint('parallel')}>
                Parallel
              </Button>
              <Button type="button" size="sm" variant="outline" onClick={() => onApplyRelationConstraint('perpendicular')}>
                Perpendicular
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
                      {constraint.satisfied ? 'satisfeita' : 'pendente de solver'}
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="mt-3 text-xs text-slate-500">
                Nenhuma relacao persistida ainda para a selecao atual.
              </div>
            )}
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-3">
          <div className="text-[11px] uppercase tracking-wide text-slate-500">Snap avancado</div>
          {snapPreview ? (
            <div className="mt-2 space-y-1 text-sm text-slate-600">
              <div>
                modo <span className="font-medium text-slate-900">{snapPreview.snapMode}</span>
              </div>
              <div>
                ponto [{snapPreview.snappedPoint[0].toFixed(2)}, {snapPreview.snappedPoint[1].toFixed(2)}]
              </div>
              <div>
                alvo {snapPreview.nearestLabel || 'grid'} | distancia{' '}
                {typeof snapPreview.distanceM === 'number' ? `${snapPreview.distanceM.toFixed(2)} m` : 'n/a'}
              </div>
            </div>
          ) : (
            <div className="mt-2 text-sm text-slate-500">
              Rode o preview para validar endpoint, midpoint, intersection e grid.
            </div>
          )}
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-3">
          <div className="text-[11px] uppercase tracking-wide text-slate-500">Documentation polish</div>
          <div className="mt-2 text-sm text-slate-600">
            Ambientes: {documentationCue.roomNames.join(', ') || 'nomeie rooms no seed/massing'}.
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
            <div className="text-[11px] uppercase tracking-wide text-slate-500">Consistency after edit</div>
            <span
              className={`rounded-full px-2 py-1 text-[10px] font-medium ${
                consistencySummary.status === 'pass'
                  ? 'border border-emerald-200 bg-emerald-50 text-emerald-700'
                  : 'border border-amber-200 bg-amber-50 text-amber-700'
              }`}
            >
              {consistencySummary.status === 'pass' ? 'consistente' : `${consistencySummary.issueCount} alerta(s)`}
            </span>
          </div>
          <div className="mt-2 text-sm text-slate-600">{consistencySummary.headline}</div>
          <div className="mt-3 grid gap-2 sm:grid-cols-2">
            <div className="rounded-lg border border-slate-100 bg-slate-50 px-3 py-2 text-xs text-slate-600">
              <div>Aberturas hosted: {consistencySummary.openingCount}</div>
              <div>Rooms nomeados: {Math.max(0, consistencySummary.roomCount - consistencySummary.unnamedRoomCount)} / {consistencySummary.roomCount}</div>
            </div>
            <div className="rounded-lg border border-slate-100 bg-slate-50 px-3 py-2 text-xs text-slate-600">
              <div>Paredes curtas: {consistencySummary.shortWallCount}</div>
              <div>Hosts invalidos: {consistencySummary.orphanedOpeningCount}</div>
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
              Sem alertas de geometria, hosts ou rooms apos a ultima revisao.
            </div>
          )}
        </div>
      </div>
    </div>
  </div>
)
