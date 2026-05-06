export interface VestaWallLike {
  id?: string
  x1?: number
  y1?: number
  x2?: number
  y2?: number
}

export interface VestaOpeningLike {
  id?: string
  wall_id?: string
  offset_m?: number
  width_m?: number
}

export interface VestaRoomLike {
  id?: string
  name?: string
}

export interface VestaConsistencyIssue {
  code: string
  severity: 'warning'
  message: string
  relatedIds: string[]
}

export interface VestaConsistencySummary {
  status: 'pass' | 'warning'
  headline: string
  issues: VestaConsistencyIssue[]
  wallCount: number
  openingCount: number
  roomCount: number
  unnamedRoomCount: number
  shortWallCount: number
  duplicateWallCount: number
  orphanedOpeningCount: number
  overlappingOpeningCount: number
  selectedWallId: string | null
  selectedWallIssueCount: number
}

function safeNumber(value: unknown, fallback = 0): number {
  const numeric = Number(value)
  return Number.isFinite(numeric) ? numeric : fallback
}

function normalizedWallId(wall: VestaWallLike, index: number): string {
  return String(wall.id || `WALL_${index + 1}`)
}

function wallLengthMeters(wall: VestaWallLike): number {
  const dx = safeNumber(wall.x2) - safeNumber(wall.x1)
  const dy = safeNumber(wall.y2) - safeNumber(wall.y1)
  return Math.hypot(dx, dy)
}

function roundedKey(value: number): string {
  return value.toFixed(3)
}

function segmentKey(wall: VestaWallLike): string {
  const start = `${roundedKey(safeNumber(wall.x1))},${roundedKey(safeNumber(wall.y1))}`
  const end = `${roundedKey(safeNumber(wall.x2))},${roundedKey(safeNumber(wall.y2))}`
  return [start, end].sort().join('|')
}

function overlapsOnWall(openings: VestaOpeningLike[]): Array<[VestaOpeningLike, VestaOpeningLike]> {
  const pairs: Array<[VestaOpeningLike, VestaOpeningLike]> = []
  const sorted = [...openings].sort(
    (left, right) => safeNumber(left.offset_m) - safeNumber(right.offset_m)
  )
  for (let index = 0; index < sorted.length - 1; index += 1) {
    const current = sorted[index]
    const next = sorted[index + 1]
    const currentHalf = Math.max(0.1, safeNumber(current.width_m, 0.9) * 0.5)
    const nextHalf = Math.max(0.1, safeNumber(next.width_m, 0.9) * 0.5)
    const distance = Math.abs(safeNumber(next.offset_m) - safeNumber(current.offset_m))
    if (distance < currentHalf + nextHalf) {
      pairs.push([current, next])
    }
  }
  return pairs
}

export function evaluateVestaConsistency(input: {
  walls: VestaWallLike[]
  doors?: VestaOpeningLike[]
  windows?: VestaOpeningLike[]
  rooms?: VestaRoomLike[]
  selectedWallId?: string | null
}): VestaConsistencySummary {
  const walls = Array.isArray(input.walls) ? input.walls : []
  const doors = Array.isArray(input.doors) ? input.doors : []
  const windows = Array.isArray(input.windows) ? input.windows : []
  const rooms = Array.isArray(input.rooms) ? input.rooms : []
  const selectedWallId = input.selectedWallId ? String(input.selectedWallId) : null
  const issues: VestaConsistencyIssue[] = []
  const wallIdSet = new Set<string>()
  const wallGroups = new Map<string, string[]>()
  let shortWallCount = 0

  walls.forEach((wall, index) => {
    const wallId = normalizedWallId(wall, index)
    wallIdSet.add(wallId)
    const key = segmentKey(wall)
    wallGroups.set(key, [...(wallGroups.get(key) ?? []), wallId])
    const length = wallLengthMeters(wall)
    if (length < 0.15) {
      shortWallCount += 1
      issues.push({
        code: 'degenerate_wall',
        severity: 'warning',
        message: `Parede ${wallId} ficou degenerada apos a edicao (${length.toFixed(2)} m).`,
        relatedIds: [wallId],
      })
      return
    }
    if (length < 0.4) {
      shortWallCount += 1
      issues.push({
        code: 'short_wall',
        severity: 'warning',
        message: `Parede ${wallId} ficou muito curta (${length.toFixed(2)} m); revise grips, joins e aberturas.`,
        relatedIds: [wallId],
      })
    }
  })

  let duplicateWallCount = 0
  wallGroups.forEach((ids) => {
    if (ids.length > 1) {
      duplicateWallCount += ids.length - 1
      issues.push({
        code: 'duplicate_wall_segment',
        severity: 'warning',
        message: `Segmentos coincidentes detectados: ${ids.join(', ')}.`,
        relatedIds: ids,
      })
    }
  })

  const openings = [...doors, ...windows]
  let orphanedOpeningCount = 0
  openings.forEach((opening, index) => {
    const openingId = String(opening.id || `OPENING_${index + 1}`)
    const wallId = String(opening.wall_id || '')
    if (!wallId || !wallIdSet.has(wallId)) {
      orphanedOpeningCount += 1
      issues.push({
        code: 'orphaned_opening',
        severity: 'warning',
        message: `Abertura ${openingId} nao encontrou parede valida apos a edicao.`,
        relatedIds: [openingId, wallId].filter(Boolean),
      })
    }
  })

  let overlappingOpeningCount = 0
  wallIdSet.forEach((wallId) => {
    const related = openings.filter((opening) => String(opening.wall_id || '') === wallId)
    overlapsOnWall(related).forEach(([left, right]) => {
      overlappingOpeningCount += 1
      issues.push({
        code: 'overlapping_openings',
        severity: 'warning',
        message: `Aberturas ${String(left.id || 'A')} e ${String(right.id || 'B')} competem no host ${wallId}.`,
        relatedIds: [String(left.id || ''), String(right.id || ''), wallId].filter(Boolean),
      })
    })
  })

  const unnamedRoomCount = rooms.filter((room) => !String(room.name || '').trim()).length
  if (unnamedRoomCount > 0) {
    issues.push({
      code: 'unnamed_rooms',
      severity: 'warning',
      message: `${unnamedRoomCount} ambiente(s) seguem sem nome para documentacao.`,
      relatedIds: rooms
        .filter((room) => !String(room.name || '').trim())
        .slice(0, 4)
        .map((room, index) => String(room.id || `ROOM_${index + 1}`)),
    })
  }

  const selectedWallIssueCount = selectedWallId
    ? issues.filter((issue) => issue.relatedIds.includes(selectedWallId)).length
    : 0

  const headline =
    issues.length === 0
      ? 'Edicao consistente: paredes, aberturas e rooms permanecem legiveis.'
      : selectedWallId && selectedWallIssueCount > 0
        ? `${selectedWallIssueCount} alerta(s) diretamente ligados a ${selectedWallId}.`
        : `${issues.length} alerta(s) de consistencia pedem revisao antes da proxima prancha.`

  return {
    status: issues.length === 0 ? 'pass' : 'warning',
    headline,
    issues,
    wallCount: walls.length,
    openingCount: openings.length,
    roomCount: rooms.length,
    unnamedRoomCount,
    shortWallCount,
    duplicateWallCount,
    orphanedOpeningCount,
    overlappingOpeningCount,
    selectedWallId,
    selectedWallIssueCount,
  }
}
