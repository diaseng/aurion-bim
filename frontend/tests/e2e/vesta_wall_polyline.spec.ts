import { expect, test, type Locator, type Page } from '@playwright/test'

async function clickCanvasRatio(page: Page, canvas: Locator, xRatio: number, yRatio: number) {
  const box = await canvas.boundingBox()
  expect(box).not.toBeNull()
  await page.mouse.move(
    (box?.x ?? 0) + (box?.width ?? 1) * xRatio,
    (box?.y ?? 0) + (box?.height ?? 1) * yRatio
  )
  await page.mouse.click(
    (box?.x ?? 0) + (box?.width ?? 1) * xRatio,
    (box?.y ?? 0) + (box?.height ?? 1) * yRatio
  )
}

async function readProjectWalls(page: Page) {
  return page.evaluate(() => {
    const raw = window.localStorage.getItem('aurion.projectStore.v1')
    const parsed = raw ? JSON.parse(raw) : {}
    return Array.isArray(parsed?.snapshot?.walls) ? parsed.snapshot.walls : []
  })
}

function pointOf(wall: Record<string, any>, key: 'start' | 'end') {
  const nested = wall[key]
  if (nested && typeof nested === 'object' && !Array.isArray(nested)) {
    return { x: Number(nested.x), y: Number(nested.y) }
  }
  if (Array.isArray(nested)) {
    return { x: Number(nested[0]), y: Number(nested[1]) }
  }
  return key === 'start'
    ? { x: Number(wall.x1), y: Number(wall.y1) }
    : { x: Number(wall.x2), y: Number(wall.y2) }
}

function expectSamePoint(left: { x: number; y: number }, right: { x: number; y: number }) {
  expect(Math.hypot(left.x - right.x, left.y - right.y)).toBeLessThanOrEqual(0.001)
}

test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => {
    window.localStorage.clear()
    window.sessionStorage.clear()
    window.localStorage.setItem(
      'aurion_onboarding_state_v1',
      JSON.stringify({ firstRun: false, currentStep: 'open_editor', completed: true })
    )
  })
})

test('Vesta wall tool closes a rectangle as a continuous polyline in under 10 seconds', async ({ page }) => {
  await page.goto('/?demo=public')

  const canvas = page.locator('[data-canvas-testid="vesta-plan-canvas"]')
  await expect(canvas).toBeVisible()
  await page.getByTestId('vesta-tool-wall').click()
  await expect(page.getByTestId('vesta-tool-wall')).toHaveAttribute('data-active', 'true')

  const startedAt = Date.now()
  await clickCanvasRatio(page, canvas, 0.35, 0.55)
  await clickCanvasRatio(page, canvas, 0.65, 0.55)
  await clickCanvasRatio(page, canvas, 0.65, 0.35)
  await clickCanvasRatio(page, canvas, 0.35, 0.35)
  await clickCanvasRatio(page, canvas, 0.356, 0.554)

  await expect(page.getByTestId('vesta-wall')).toHaveCount(4)
  await expect
    .poll(async () => (await readProjectWalls(page)).filter((wall: Record<string, any>) => wall.polyline_id).length)
    .toBe(4)
  const elapsedMs = Date.now() - startedAt
  expect(elapsedMs).toBeLessThan(10_000)

  const walls = (await readProjectWalls(page))
    .filter((wall: Record<string, any>) => wall.polyline_id)
    .sort((left: Record<string, any>, right: Record<string, any>) => Number(left.path_index ?? 0) - Number(right.path_index ?? 0))

  expect(walls).toHaveLength(4)
  walls.forEach((wall: Record<string, any>, index: number) => {
    expect(pointOf(wall, 'start')).toEqual(expect.objectContaining({ x: expect.any(Number), y: expect.any(Number) }))
    expect(pointOf(wall, 'end')).toEqual(expect.objectContaining({ x: expect.any(Number), y: expect.any(Number) }))
    expect(Number(wall.thickness ?? wall.thickness_m)).toBeGreaterThan(0)
    expectSamePoint(pointOf(wall, 'end'), pointOf(walls[(index + 1) % walls.length], 'start'))
  })
  expectSamePoint(pointOf(walls[walls.length - 1], 'end'), pointOf(walls[0], 'start'))
  expect(walls[walls.length - 1]).toMatchObject({ shape_closed: true })
})
