import React from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'
import { ArrowRightLeft, DoorOpen, Grid3X3, House, Move, Square } from 'lucide-react'
import { Button } from '@/components/ui'
import {
  buildSmallBimSceneSeed,
  type SmallBimCostPreview,
  type SmallBimDemoOpening as DemoOpening,
  type SmallBimDemoSurface as DemoSurface,
  type SmallBimDemoWall as DemoWall,
  type VestaSceneSeed,
} from './vestaSeedBridge'

type DemoTool = 'select' | 'wall' | 'door' | 'window' | 'floor' | 'roof' | 'move'
type DemoView = '2d' | '3d'
type ReferenceMode = 'dxf' | 'ifc'

interface DemoSelection {
  kind: 'wall' | 'door' | 'window' | 'floor' | 'roof'
  id: string
}

interface SmallBimEditorDemoProps {
  onOpenModule?: (moduleId: 'vesta' | 'mercurio' | 'saturno' | 'vulcano' | 'jupiter' | 'netuno') => void
  onOpenVestaSeed?: (seed: VestaSceneSeed) => void
}

const GRID_STEP = 24
const CANVAS_WIDTH = 560
const CANVAS_HEIGHT = 320

const INITIAL_WALLS: DemoWall[] = [
  { id: 'W1', start: [120, 90], end: [390, 90] },
  { id: 'W2', start: [390, 90], end: [390, 240] },
  { id: 'W3', start: [390, 240], end: [120, 240] },
  { id: 'W4', start: [120, 240], end: [120, 90] },
]

const INITIAL_OPENINGS: DemoOpening[] = [
  { id: 'D1', kind: 'door', position: [255, 240], width: 44, height: 8 },
  { id: 'WIN1', kind: 'window', position: [390, 162], width: 8, height: 42 },
]

const INITIAL_SURFACES: DemoSurface[] = [
  {
    id: 'FLR1',
    kind: 'floor',
    points: [
      [120, 90],
      [390, 90],
      [390, 240],
      [120, 240],
    ],
  },
  {
    id: 'RF1',
    kind: 'roof',
    points: [
      [110, 78],
      [400, 78],
      [410, 250],
      [100, 250],
    ],
  },
]

function snapPoint(x: number, y: number, walls: DemoWall[], surfaces: DemoSurface[]) {
  const candidates: Array<[number, number, string]> = []
  walls.forEach((wall) => {
    candidates.push([wall.start[0], wall.start[1], 'endpoint'])
    candidates.push([wall.end[0], wall.end[1], 'endpoint'])
    candidates.push([(wall.start[0] + wall.end[0]) / 2, (wall.start[1] + wall.end[1]) / 2, 'midpoint'])
  })
  surfaces.forEach((surface) => {
    surface.points.forEach((point) => candidates.push([point[0], point[1], 'intersection']))
  })

  let best: { x: number; y: number; label: string; distance: number } | null = null
  candidates.forEach(([px, py, label]) => {
    const distance = Math.hypot(px - x, py - y)
    if (distance <= 18 && (!best || distance < best.distance)) {
      best = { x: px, y: py, label, distance }
    }
  })

  if (best) {
    return { x: best.x, y: best.y, label: best.label }
  }

  return {
    x: Math.round(x / GRID_STEP) * GRID_STEP,
    y: Math.round(y / GRID_STEP) * GRID_STEP,
    label: 'grid',
  }
}

function polygonArea(points: Array<[number, number]>): number {
  if (points.length < 3) {
    return 0
  }
  let area = 0
  for (let index = 0; index < points.length; index += 1) {
    const [x1, y1] = points[index]
    const [x2, y2] = points[(index + 1) % points.length]
    area += x1 * y2 - x2 * y1
  }
  return Math.abs(area / 2)
}

function lengthOfWall(wall: DemoWall): number {
  return Math.hypot(wall.end[0] - wall.start[0], wall.end[1] - wall.start[1]) / GRID_STEP
}

function wallMidpoint(wall: DemoWall): [number, number] {
  return [(wall.start[0] + wall.end[0]) / 2, (wall.start[1] + wall.end[1]) / 2]
}

function surfaceCenter(points: Array<[number, number]>): [number, number] {
  const xs = points.map((point) => point[0])
  const ys = points.map((point) => point[1])
  return [
    (Math.min(...xs) + Math.max(...xs)) / 2,
    (Math.min(...ys) + Math.max(...ys)) / 2,
  ]
}

function isoPoint(x: number, y: number, z = 0): [number, number] {
  return [x - y * 0.42 + 70, y * 0.25 + x * 0.06 - z + 60]
}

function polygonToString(points: Array<[number, number]>): string {
  return points.map((point) => `${point[0]},${point[1]}`).join(' ')
}

function metricLabel(selection: DemoSelection | null): string {
  if (!selection) {
    return t('aurion.sbd_select_an_element')
  }
  return `${selection.kind.toUpperCase()} ${selection.id}`
}

export const SmallBimEditorDemo: React.FC<SmallBimEditorDemoProps> = ({
  onOpenModule,
  onOpenVestaSeed,
}) => {
  const i18nTick = useI18nTick() // re-render ao trocar idioma/país
  const [tool, setTool] = React.useState<DemoTool>('wall')
  const [view, setView] = React.useState<DemoView>('2d')
  const [referenceMode, setReferenceMode] = React.useState<ReferenceMode>('dxf')
  const [walls, setWalls] = React.useState<DemoWall[]>(INITIAL_WALLS)
  const [openings, setOpenings] = React.useState<DemoOpening[]>(INITIAL_OPENINGS)
  const [surfaces, setSurfaces] = React.useState<DemoSurface[]>(INITIAL_SURFACES)
  const [selection, setSelection] = React.useState<DemoSelection | null>(null)
  const [snapLabel, setSnapLabel] = React.useState('grid')
  const [inlineMetric, setInlineMetric] = React.useState('0.00 m')
  const [assistMessage, setAssistMessage] = React.useState(
    t('aurion.sbd_initial_wall_tool_to_reduce_clicks_draw')
  )
  const [constraints, setConstraints] = React.useState({
    orthoLock: true,
    guideSnap: true,
    keepHostedAligned: true,
  })

  const costPreview = React.useMemo<SmallBimCostPreview>(() => {
    const wallCost = walls.reduce((sum, wall) => sum + lengthOfWall(wall) * 340, 0)
    const doorCost = openings.filter((item) => item.kind === 'door').length * 950
    const windowCost = openings.filter((item) => item.kind === 'window').length * 780
    const floorArea = surfaces
      .filter((item) => item.kind === 'floor')
      .reduce((sum, item) => sum + polygonArea(item.points), 0)
    const roofArea = surfaces
      .filter((item) => item.kind === 'roof')
      .reduce((sum, item) => sum + polygonArea(item.points), 0)

    return {
      total: wallCost + doorCost + windowCost + floorArea * 0.28 + roofArea * 0.32,
      wallLength: walls.reduce((sum, wall) => sum + lengthOfWall(wall), 0),
      floorArea: floorArea / (GRID_STEP * GRID_STEP),
      roofArea: roofArea / (GRID_STEP * GRID_STEP),
    }
  }, [openings, surfaces, walls])

  const vestaSeed = React.useMemo(
    () =>
      buildSmallBimSceneSeed({
        referenceMode,
        walls,
        openings,
        surfaces,
        costPreview,
      }),
    [costPreview, openings, referenceMode, surfaces, walls]
  )

  const selectedProperties = React.useMemo(() => {
    if (!selection) {
      return null
    }
    if (selection.kind === 'wall') {
      const wall = walls.find((item) => item.id === selection.id)
      if (!wall) {
        return null
      }
      return {
        title: t('aurion.sbd_wall_id_template', undefined, { id: wall.id }),
        detail: `${lengthOfWall(wall).toFixed(2)} m`,
        suggestion: t('aurion.sbd_ready_for_hosted_door_window_cost_and'),
      }
    }
    if (selection.kind === 'floor' || selection.kind === 'roof') {
      const surface = surfaces.find((item) => item.id === selection.id)
      if (!surface) {
        return null
      }
      return {
        title: `${selection.kind === 'floor' ? t('aurion.editor_floor') : t('aurion.sbd_roof')} ${surface.id}`,
        detail: `${(polygonArea(surface.points) / (GRID_STEP * GRID_STEP)).toFixed(1)} m2`,
        suggestion: t('aurion.sbd_checked_against_cost_sheets_and_commercial_presets'),
      }
    }
    const opening = openings.find((item) => item.id === selection.id)
    return opening
      ? {
          title: `${opening.kind === 'door' ? t('aurion.door') : t('aurion.window')} ${opening.id}`,
          detail: `${(opening.width / GRID_STEP).toFixed(2)} m`,
          suggestion: t('aurion.sbd_wall_hosted_with_quick_preview_for_jupiter'),
        }
      : null
  }, [openings, selection, surfaces, walls, i18nTick])

  const moveSelection = React.useCallback(
    (nextX: number, nextY: number) => {
      if (!selection) {
        return
      }
      const snapped = snapPoint(nextX, nextY, walls, surfaces)
      setSnapLabel(snapped.label)

      if (selection.kind === 'wall') {
        setWalls((current) =>
          current.map((wall) => {
            if (wall.id !== selection.id) {
              return wall
            }
            const [midX, midY] = wallMidpoint(wall)
            const deltaX = snapped.x - midX
            const deltaY = snapped.y - midY
            return {
              ...wall,
              start: [wall.start[0] + deltaX, wall.start[1] + deltaY],
              end: [wall.end[0] + deltaX, wall.end[1] + deltaY],
            }
          })
        )
        setAssistMessage(t('aurion.sbd_wall_repositioned_with_visual_snap_review_hosted'))
      } else if (selection.kind === 'floor' || selection.kind === 'roof') {
        setSurfaces((current) =>
          current.map((surface) => {
            if (surface.id !== selection.id) {
              return surface
            }
            const xs = surface.points.map((point) => point[0])
            const ys = surface.points.map((point) => point[1])
            const centerX = (Math.min(...xs) + Math.max(...xs)) / 2
            const centerY = (Math.min(...ys) + Math.max(...ys)) / 2
            const deltaX = snapped.x - centerX
            const deltaY = snapped.y - centerY
            return {
              ...surface,
              points: surface.points.map((point) => [point[0] + deltaX, point[1] + deltaY]),
            }
          })
        )
        setAssistMessage(t('aurion.sbd_surface_repositioned_supporting_documentation_already_updates_area'))
      } else {
        setOpenings((current) =>
          current.map((item) =>
            item.id === selection.id ? { ...item, position: [snapped.x, snapped.y] } : item
          )
        )
        setAssistMessage(t('aurion.sbd_hosted_opening_repositioned_with_snap_check_cost'))
      }
    },
    [selection, surfaces, walls]
  )

  const handleCanvasClick = React.useCallback(
    (event: React.MouseEvent<SVGSVGElement>) => {
      const rect = event.currentTarget.getBoundingClientRect()
      const localX = event.clientX - rect.left
      const localY = event.clientY - rect.top
      const snapped = snapPoint(localX, localY, walls, surfaces)
      setSnapLabel(snapped.label)

      if (tool === 'move') {
        moveSelection(localX, localY)
        return
      }

      if (tool === 'wall') {
        const nextId = `W${walls.length + 1}`
        setWalls((current) => [
          ...current,
          {
            id: nextId,
            start: [snapped.x, snapped.y],
            end: constraints.orthoLock ? [snapped.x + GRID_STEP * 5, snapped.y] : [snapped.x + GRID_STEP * 5, snapped.y + GRID_STEP],
          },
        ])
        setSelection({ kind: 'wall', id: nextId })
        setInlineMetric('5.00 m')
        setAssistMessage(t('aurion.sbd_wall_created_use_visual_grips_or_move'))
        return
      }

      if (tool === 'door' || tool === 'window') {
        const nextId = `${tool === 'door' ? 'D' : 'WIN'}${openings.length + 1}`
        const nextOpening: DemoOpening = {
          id: nextId,
          kind: tool,
          position: [snapped.x, snapped.y],
          width: tool === 'door' ? 42 : 10,
          height: tool === 'door' ? 8 : 40,
        }
        setOpenings((current) => [...current, nextOpening])
        setSelection({ kind: tool, id: nextId })
        setInlineMetric(`${(nextOpening.width / GRID_STEP).toFixed(2)} m`)
        setAssistMessage(t('aurion.sbd_hosted_opening_inserted_cost_and_handoff_preview'))
        return
      }

      if (tool === 'floor' || tool === 'roof') {
        const nextId = `${tool === 'floor' ? 'FLR' : 'RF'}${surfaces.length + 1}`
        const width = GRID_STEP * 6
        const depth = GRID_STEP * 4
        const points: Array<[number, number]> = [
          [snapped.x - width / 2, snapped.y - depth / 2],
          [snapped.x + width / 2, snapped.y - depth / 2],
          [snapped.x + width / 2, snapped.y + depth / 2],
          [snapped.x - width / 2, snapped.y + depth / 2],
        ]
        setSurfaces((current) => [...current, { id: nextId, kind: tool, points }])
        setSelection({ kind: tool, id: nextId })
        setInlineMetric(`${((width * depth) / (GRID_STEP * GRID_STEP)).toFixed(1)} m2`)
        setAssistMessage(t('aurion.sbd_surface_created_room_label_scale_and_support'))
      }
    },
    [constraints.orthoLock, moveSelection, openings.length, surfaces.length, surfaces, tool, walls, walls.length]
  )

  const tools: Array<{ id: DemoTool; label: string; icon: React.ReactNode }> = [
    { id: 'select', label: t('aurion.select'), icon: <Grid3X3 className="h-4 w-4" /> },
    { id: 'wall', label: t('aurion.wall'), icon: <Square className="h-4 w-4" /> },
    { id: 'door', label: t('aurion.door'), icon: <DoorOpen className="h-4 w-4" /> },
    { id: 'window', label: t('aurion.window'), icon: <Grid3X3 className="h-4 w-4" /> },
    { id: 'floor', label: t('aurion.editor_floor'), icon: <Square className="h-4 w-4" /> },
    { id: 'roof', label: t('aurion.sbd_roof'), icon: <House className="h-4 w-4" /> },
    { id: 'move', label: t('aurion.cmd_mod_mover'), icon: <Move className="h-4 w-4" /> },
  ]

  return (
    <section className="rounded-[28px] border border-slate-200 bg-white shadow-sm">
      <div className="border-b border-slate-200 px-5 py-4">
        <div className="flex flex-col gap-3 xl:flex-row xl:items-center xl:justify-between">
          <div>
            <div className="text-[11px] uppercase tracking-[0.22em] text-slate-500">{t('aurion.sbd_small_bim_editor_demo')}</div>
            <h3 className="mt-1 text-lg font-semibold text-slate-950">{t('aurion.sbd_commercial_mini_editor_with_light_authoring_reference')}</h3>
            <p className="mt-1 text-sm text-slate-600">
              {t('aurion.sbd_small_sellable_demo_to_show_wall_drawing')}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              className={`rounded-full border px-3 py-1.5 text-xs font-medium ${
                referenceMode === 'dxf'
                  ? 'border-slate-900 bg-slate-900 text-white'
                  : 'border-slate-200 bg-white text-slate-700'
              }`}
              onClick={() => setReferenceMode('dxf')}
            >{t('aurion.sbd_dxf_reference')}</button>
            <button
              type="button"
              className={`rounded-full border px-3 py-1.5 text-xs font-medium ${
                referenceMode === 'ifc'
                  ? 'border-slate-900 bg-slate-900 text-white'
                  : 'border-slate-200 bg-white text-slate-700'
              }`}
              onClick={() => setReferenceMode('ifc')}
            >{t('aurion.sbd_ifc_reference')}</button>
            <button
              type="button"
              className={`rounded-full border px-3 py-1.5 text-xs font-medium ${
                view === '2d'
                  ? 'border-slate-900 bg-slate-900 text-white'
                  : 'border-slate-200 bg-white text-slate-700'
              }`}
              onClick={() => setView('2d')}
            >
              2D
            </button>
            <button
              type="button"
              className={`rounded-full border px-3 py-1.5 text-xs font-medium ${
                view === '3d'
                  ? 'border-slate-900 bg-slate-900 text-white'
                  : 'border-slate-200 bg-white text-slate-700'
              }`}
              onClick={() => setView('3d')}
            >
              3D
            </button>
          </div>
        </div>
      </div>

      <div className="grid gap-0 xl:grid-cols-[minmax(0,1.65fr)_360px]">
        <div className="border-r border-slate-200 p-4">
          <div className="mb-3 flex flex-wrap items-center gap-2">
            {tools.map((item) => (
              <button
                key={item.id}
                type="button"
                className={`inline-flex items-center gap-2 rounded-xl border px-3 py-2 text-sm font-medium ${
                  tool === item.id
                    ? 'border-slate-900 bg-slate-900 text-white'
                    : 'border-slate-200 bg-white text-slate-700'
                }`}
                onClick={() => setTool(item.id)}
              >
                {item.icon}
                {item.label}
              </button>
            ))}
          </div>

          <div className="rounded-[24px] border border-slate-200 bg-slate-50 p-3">
            {view === '2d' ? (
              <svg
                viewBox={`0 0 ${CANVAS_WIDTH} ${CANVAS_HEIGHT}`}
                className="h-[360px] w-full rounded-[18px] bg-white"
                onClick={handleCanvasClick}
              >
                <defs>
                  <pattern id="small-bim-grid" width={GRID_STEP} height={GRID_STEP} patternUnits="userSpaceOnUse">
                    <path d={`M ${GRID_STEP} 0 L 0 0 0 ${GRID_STEP}`} fill="none" stroke="#e2e8f0" strokeWidth="1" />
                  </pattern>
                </defs>
                <rect width={CANVAS_WIDTH} height={CANVAS_HEIGHT} fill="url(#small-bim-grid)" />
                {referenceMode === 'dxf' ? (
                  <>
                    <path d="M 70 70 L 430 70 L 430 260" fill="none" stroke="#93c5fd" strokeDasharray="8 8" strokeWidth="2" />
                    <path d="M 100 110 L 460 110 L 460 280" fill="none" stroke="#bfdbfe" strokeDasharray="4 7" strokeWidth="2" />
                    <text x="22" y="28" fill="#2563eb" fontSize="12">{t('aurion.sbd_dxf_underlay')}</text>
                  </>
                ) : (
                  <>
                    <rect x="94" y="80" width="310" height="168" fill="rgba(148,163,184,0.12)" stroke="#94a3b8" strokeDasharray="6 6" />
                    <line x1="248" y1="80" x2="248" y2="248" stroke="#94a3b8" strokeDasharray="3 6" />
                    <text x="22" y="28" fill="#475569" fontSize="12">{t('aurion.sbd_ifc_context')}</text>
                  </>
                )}

                {surfaces
                  .filter((surface) => surface.kind === 'floor')
                  .map((surface) => (
                    <g key={surface.id}>
                      <polygon
                        points={polygonToString(surface.points)}
                        fill={selection?.id === surface.id ? 'rgba(14,116,144,0.22)' : 'rgba(14,116,144,0.12)'}
                        stroke="#0f766e"
                        strokeWidth="2"
                        onClick={(event) => {
                          event.stopPropagation()
                          setSelection({ kind: 'floor', id: surface.id })
                          setInlineMetric(`${(polygonArea(surface.points) / (GRID_STEP * GRID_STEP)).toFixed(1)} m2`)
                        }}
                      />
                      <text
                        x={surfaceCenter(surface.points)[0]}
                        y={surfaceCenter(surface.points)[1]}
                        textAnchor="middle"
                        fill="#0f766e"
                        fontSize="13"
                        fontWeight="600"
                      >{t('aurion.sbd_main_room')}</text>
                    </g>
                  ))}

                {surfaces
                  .filter((surface) => surface.kind === 'roof')
                  .map((surface) => (
                    <polygon
                      key={surface.id}
                      points={polygonToString(surface.points)}
                      fill="none"
                      stroke={selection?.id === surface.id ? '#be123c' : '#ef4444'}
                      strokeWidth="2"
                      strokeDasharray="10 6"
                      onClick={(event) => {
                        event.stopPropagation()
                        setSelection({ kind: 'roof', id: surface.id })
                        setInlineMetric(`${(polygonArea(surface.points) / (GRID_STEP * GRID_STEP)).toFixed(1)} m2`)
                      }}
                    />
                  ))}

                {walls.map((wall) => {
                  const mid = wallMidpoint(wall)
                  return (
                    <g key={wall.id}>
                      <line
                        x1={wall.start[0]}
                        y1={wall.start[1]}
                        x2={wall.end[0]}
                        y2={wall.end[1]}
                        stroke={selection?.id === wall.id ? '#0f172a' : '#334155'}
                        strokeWidth="12"
                        strokeLinecap="round"
                        onClick={(event) => {
                          event.stopPropagation()
                          setSelection({ kind: 'wall', id: wall.id })
                          setInlineMetric(`${lengthOfWall(wall).toFixed(2)} m`)
                        }}
                      />
                      <text x={mid[0]} y={mid[1] - 12} textAnchor="middle" fill="#475569" fontSize="11">
                        {lengthOfWall(wall).toFixed(1)} m
                      </text>
                      {selection?.id === wall.id ? (
                        <>
                          <circle cx={wall.start[0]} cy={wall.start[1]} r="6" fill="#0f172a" />
                          <circle cx={wall.end[0]} cy={wall.end[1]} r="6" fill="#0f172a" />
                          <circle cx={mid[0]} cy={mid[1]} r="5" fill="#38bdf8" stroke="white" strokeWidth="2" />
                          <line
                            x1={wall.start[0]}
                            y1={wall.start[1] - 18}
                            x2={wall.end[0]}
                            y2={wall.end[1] - 18}
                            stroke="#94a3b8"
                            strokeDasharray="6 4"
                          />
                        </>
                      ) : null}
                    </g>
                  )
                })}

                {openings.map((opening) => (
                  <g key={opening.id}>
                    <rect
                      x={opening.position[0] - opening.width / 2}
                      y={opening.position[1] - opening.height / 2}
                      width={opening.width}
                      height={opening.height}
                      rx="3"
                      fill={opening.kind === 'door' ? '#b45309' : '#0ea5e9'}
                      stroke={selection?.id === opening.id ? '#0f172a' : 'white'}
                      strokeWidth="2"
                      onClick={(event) => {
                        event.stopPropagation()
                        setSelection({ kind: opening.kind, id: opening.id })
                        setInlineMetric(`${(opening.width / GRID_STEP).toFixed(2)} m`)
                      }}
                    />
                  </g>
                ))}
                <text x={CANVAS_WIDTH - 112} y="24" fill="#0f172a" fontSize="12" fontWeight="700">{t('aurion.sbd_scale_1_100')}</text>
              </svg>
            ) : (
              <svg viewBox="0 0 580 360" className="h-[360px] w-full rounded-[18px] bg-white">
                <rect width="580" height="360" fill="#f8fafc" />
                {surfaces
                  .filter((surface) => surface.kind === 'floor')
                  .map((surface) => (
                    <polygon
                      key={surface.id}
                      points={polygonToString(surface.points.map((point) => isoPoint(point[0], point[1], 0)))}
                      fill="rgba(15,118,110,0.18)"
                      stroke="#0f766e"
                      strokeWidth="2"
                    />
                  ))}

                {surfaces
                  .filter((surface) => surface.kind === 'roof')
                  .map((surface) => (
                    <polygon
                      key={surface.id}
                      points={polygonToString(surface.points.map((point) => isoPoint(point[0], point[1], 72)))}
                      fill="rgba(239,68,68,0.12)"
                      stroke="#ef4444"
                      strokeWidth="2"
                    />
                  ))}

                {walls.map((wall) => {
                  const a = isoPoint(wall.start[0], wall.start[1], 0)
                  const b = isoPoint(wall.end[0], wall.end[1], 0)
                  const c = isoPoint(wall.end[0], wall.end[1], 72)
                  const d = isoPoint(wall.start[0], wall.start[1], 72)
                  return (
                    <polygon
                      key={wall.id}
                      points={polygonToString([a, b, c, d])}
                      fill={selection?.id === wall.id ? '#0f172a' : '#475569'}
                      opacity={0.92}
                    />
                  )
                })}

                {openings.map((opening) => {
                  const base = isoPoint(opening.position[0], opening.position[1], opening.kind === 'door' ? 18 : 40)
                  return (
                    <rect
                      key={opening.id}
                      x={base[0] - 8}
                      y={base[1] - 14}
                      width="16"
                      height={opening.kind === 'door' ? '28' : '18'}
                      rx="4"
                      fill={opening.kind === 'door' ? '#b45309' : '#0ea5e9'}
                      stroke="white"
                      strokeWidth="2"
                    />
                  )
                })}
              </svg>
            )}
          </div>

          <div className="mt-3 flex flex-wrap items-center gap-2 text-xs text-slate-600">
            <span className="rounded-full border border-slate-200 bg-white px-3 py-1.5">{t('aurion.sbd_snap')} {snapLabel}
            </span>
            <span className="rounded-full border border-slate-200 bg-white px-3 py-1.5">{t('aurion.sbd_ortho')} {constraints.orthoLock ? 'on' : 'off'}
            </span>
            <span className="rounded-full border border-slate-200 bg-white px-3 py-1.5">{t('aurion.sbd_guides')} {constraints.guideSnap ? 'on' : 'off'}
            </span>
            <span className="rounded-full border border-slate-200 bg-white px-3 py-1.5">{t('aurion.sbd_tool')} {tool}
            </span>
            <span className="rounded-full border border-slate-200 bg-white px-3 py-1.5">{t('aurion.sbd_metric')} {inlineMetric}
            </span>
            <span className="rounded-full border border-slate-200 bg-white px-3 py-1.5">{t('aurion.main_selection_prefix')} {metricLabel(selection)}
            </span>
          </div>
        </div>

        <div className="space-y-4 p-4">
          <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
            <div className="text-[11px] uppercase tracking-[0.18em] text-slate-500">{t('aurion.lares_properties')}</div>
            <div className="mt-2 text-base font-semibold text-slate-900">
              {selectedProperties?.title || t('aurion.browser_none_selected')}
            </div>
            <div className="mt-1 text-sm text-slate-600">
              {selectedProperties?.detail || t('aurion.sbd_click_a_wall_floor_roof_door_or_window')}
            </div>
            <div className="mt-2 text-sm text-slate-500">
              {selectedProperties?.suggestion || t('aurion.sbd_use_select_to_inspect_and_move_to')}
            </div>
            <div className="mt-3 flex flex-wrap gap-2">
              <Button
                variant={constraints.orthoLock ? 'default' : 'outline'}
                size="sm"
                onClick={() => setConstraints((current) => ({ ...current, orthoLock: !current.orthoLock }))}
              >{t('aurion.vdm_ortho')}</Button>
              <Button
                variant={constraints.guideSnap ? 'default' : 'outline'}
                size="sm"
                onClick={() => setConstraints((current) => ({ ...current, guideSnap: !current.guideSnap }))}
              >{t('aurion.sbd_guide_snap')}</Button>
              <Button
                variant={constraints.keepHostedAligned ? 'default' : 'outline'}
                size="sm"
                onClick={() =>
                  setConstraints((current) => ({ ...current, keepHostedAligned: !current.keepHostedAligned }))
                }
              >{t('aurion.sbd_hosted_lock')}</Button>
            </div>
            <div className="mt-4 grid grid-cols-2 gap-2">
              <Button
                variant="ghost"
                className="justify-start border border-slate-200 bg-white text-slate-700"
                onClick={() => moveSelection(300, 162)}
              >
                <ArrowRightLeft className="mr-2 h-4 w-4" />{t('aurion.sbd_move_to_center')}</Button>
              <Button
                variant="ghost"
                className="justify-start border border-slate-200 bg-white text-slate-700"
                onClick={() => setTool('move')}
              >
                <Move className="mr-2 h-4 w-4" />{t('aurion.sbd_enter_move_mode')}</Button>
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-4">
            <div className="text-[11px] uppercase tracking-[0.18em] text-slate-500">{t('aurion.sbd_saturno_preview')}</div>
            <div className="mt-2 text-2xl font-semibold text-slate-950">
              {new Intl.NumberFormat('pt-BR', {
                style: 'currency',
                currency: 'BRL',
                maximumFractionDigits: 2,
              }).format(costPreview.total)}
            </div>
            <div className="mt-3 grid gap-2 text-sm text-slate-600">
              <div className="flex justify-between">
                <span>{t('aurion.walls')}</span>
                <span className="font-semibold text-slate-900">{costPreview.wallLength.toFixed(1)} m</span>
              </div>
              <div className="flex justify-between">
                <span>{t('aurion.editor_floor')}</span>
                <span className="font-semibold text-slate-900">{costPreview.floorArea.toFixed(1)} m2</span>
              </div>
              <div className="flex justify-between">
                <span>{t('aurion.sbd_roof')}</span>
                <span className="font-semibold text-slate-900">{costPreview.roofArea.toFixed(1)} m2</span>
              </div>
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-4">
            <div className="text-[11px] uppercase tracking-[0.18em] text-slate-500">{t('aurion.sbd_discipline_handoff')}</div>
            <div className="mt-3 flex flex-wrap gap-2">
              {[ 
                t('aurion.sbd_vulcano_ready'),
                t('aurion.sbd_jupiter_ready'),
                t('aurion.sbd_netuno_ready'),
                `Mercurio ${referenceMode.toUpperCase()}`,
                t('aurion.fed_elements_template', undefined, { count: vestaSeed.preview_metrics?.element_count || 0 }),
              ].map((chip) => (
                <span
                  key={chip}
                  className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs font-medium text-slate-700"
                >
                  {chip}
                </span>
              ))}
            </div>
            <div className="mt-4 grid gap-2">
              <Button
                className="justify-start"
                onClick={() => {
                  onOpenVestaSeed?.(vestaSeed)
                  onOpenModule?.('vesta')
                }}
              >{t('aurion.entry_open_vesta')}</Button>
              <Button
                variant="ghost"
                className="justify-start border border-slate-200 bg-white text-slate-700"
                onClick={() => onOpenModule?.('mercurio')}
              >{t('aurion.sbd_open_mercurio_reference')}</Button>
              <Button
                variant="ghost"
                className="justify-start border border-slate-200 bg-white text-slate-700"
                onClick={() => onOpenModule?.('saturno')}
              >{t('aurion.sbd_open_saturno_visual')}</Button>
            </div>
          </div>

          <div className="rounded-2xl border border-sky-200 bg-sky-50 p-4">
            <div className="text-[11px] uppercase tracking-[0.18em] text-sky-700">{t('aurion.ai_eyebrow')}</div>
            <div className="mt-2 text-base font-semibold text-slate-900">{t('aurion.sbd_guided_flow')}</div>
            <div className="mt-1 text-sm text-slate-600">{assistMessage}</div>
            <div className="mt-3 grid gap-2 text-sm text-slate-700">
              <div className="rounded-xl border border-sky-100 bg-white px-3 py-2">
                1. Desenhe ou mova a parede principal e confira a cota de apoio.
              </div>
              <div className="rounded-xl border border-sky-100 bg-white px-3 py-2">
                2. Insira porta/janela hosted e valide o snap antes do handoff.
              </div>
              <div className="rounded-xl border border-sky-100 bg-white px-3 py-2">
                3. Abra no Vesta para continuar o authoring real com rooms, custo e sheets.
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}
