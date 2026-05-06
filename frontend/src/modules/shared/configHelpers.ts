export function numberValue(
  values: Record<string, string>,
  name: string,
  fallback = 0
): number {
  const numeric = Number(values[name] ?? '')
  return Number.isFinite(numeric) ? numeric : fallback
}

export function textValue(
  values: Record<string, string>,
  name: string,
  fallback = ''
): string {
  const value = values[name]
  return value && value.trim().length > 0 ? value.trim() : fallback
}

export function point2(
  values: Record<string, string>,
  prefix: string,
  fallback: [number, number] = [0, 0]
): [number, number] {
  return [
    numberValue(values, `${prefix}_x`, fallback[0]),
    numberValue(values, `${prefix}_y`, fallback[1]),
  ]
}

export function point3(
  values: Record<string, string>,
  prefix: string,
  fallback: [number, number, number] = [0, 0, 0]
): [number, number, number] {
  return [
    numberValue(values, `${prefix}_x`, fallback[0]),
    numberValue(values, `${prefix}_y`, fallback[1]),
    numberValue(values, `${prefix}_z`, fallback[2]),
  ]
}

export function rectanglePolygon(
  x: number,
  y: number,
  width: number,
  depth: number
): number[][] {
  return [
    [x, y],
    [x + width, y],
    [x + width, y + depth],
    [x, y + depth],
  ]
}
