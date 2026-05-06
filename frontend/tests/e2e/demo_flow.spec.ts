import { expect, test, type Locator, type Page } from '@playwright/test'
import { mkdirSync } from 'node:fs'

const ARTIFACT_DIR = 'tests/e2e/artifacts/demo_hf'

async function clickCanvasRatio(page: Page, canvas: Locator, xRatio: number, yRatio: number) {
  const box = await canvas.boundingBox()
  expect(box).not.toBeNull()
  await page.mouse.click(
    (box?.x ?? 0) + (box?.width ?? 1) * xRatio,
    (box?.y ?? 0) + (box?.height ?? 1) * yRatio
  )
}

async function moveCanvasRatio(page: Page, canvas: Locator, xRatio: number, yRatio: number) {
  const box = await canvas.boundingBox()
  expect(box).not.toBeNull()
  await page.mouse.move(
    (box?.x ?? 0) + (box?.width ?? 1) * xRatio,
    (box?.y ?? 0) + (box?.height ?? 1) * yRatio
  )
}

test.beforeAll(() => {
  mkdirSync(ARTIFACT_DIR, { recursive: true })
})

test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => {
    window.localStorage.setItem(
      'aurion_onboarding_state_v1',
      JSON.stringify({ firstRun: false, currentStep: 'open_editor', completed: true })
    )
  })
})

test('demo mode uses the real workspace with restricted modules', async ({ page }) => {
  const pageErrors: Error[] = []
  page.on('pageerror', (error) => pageErrors.push(error))

  await page.goto('/?demo=public')

  await expect(page.getByTestId('killer-demo')).toHaveCount(0)
  await expect(page.getByTestId('module-selector')).toBeVisible()
  await expect(page.getByTestId('module-vesta')).toHaveCount(1)
  await expect(page.getByTestId('module-lares')).toHaveCount(1)
  await expect(page.getByTestId('module-naiade')).toHaveCount(1)
  await expect(page.getByTestId('module-saturno')).toHaveCount(1)

  for (const blocked of ['topos', 'flora', 'jupiter', 'netuno', 'vulcano', 'mercurio', 'apolo']) {
    await expect(page.getByTestId(`module-${blocked}`)).toHaveCount(0)
  }

  const vestaCanvas = page.locator('[data-canvas-testid="vesta-plan-canvas"]')
  await expect(vestaCanvas).toBeVisible()
  await expect(page.getByTestId('vesta-tool-select')).toHaveAttribute('data-active', 'true')
  await page.screenshot({ path: `${ARTIFACT_DIR}/real_demo_vesta_entry.png`, fullPage: true })

  await page.getByTestId('vesta-tool-wall').click()
  await expect(page.getByTestId('vesta-tool-wall')).toHaveAttribute('data-active', 'true')
  await clickCanvasRatio(page, vestaCanvas, 0.35, 0.55)
  await moveCanvasRatio(page, vestaCanvas, 0.62, 0.55)
  await clickCanvasRatio(page, vestaCanvas, 0.62, 0.55)
  await expect(page.getByTestId('vesta-wall')).toHaveCount(1)
  await page.getByTestId('vesta-tool-door').click()
  await moveCanvasRatio(page, vestaCanvas, 0.45, 0.55)
  await clickCanvasRatio(page, vestaCanvas, 0.45, 0.55)
  await expect(page.getByTestId('vesta-door')).toHaveCount(1)
  await page.getByTestId('vesta-tool-window').click()
  await moveCanvasRatio(page, vestaCanvas, 0.55, 0.55)
  await clickCanvasRatio(page, vestaCanvas, 0.55, 0.55)
  await expect(page.getByTestId('vesta-window')).toHaveCount(1)

  await page.getByTestId('workspace-module-switch-lares').click()
  await expect(page.getByTestId('catalog-panel')).toBeVisible()
  await expect(page.getByTestId('catalog-item').first()).toBeVisible()
  const laresCanvas = page.locator('[data-canvas-testid="generic-plan-canvas"]')
  await expect(laresCanvas).toBeVisible()
  await page.getByTestId('catalog-item').first().click()
  await moveCanvasRatio(page, laresCanvas, 0.52, 0.52)
  await expect(page.getByTestId('canvas-insertion-preview')).toBeVisible()
  await clickCanvasRatio(page, laresCanvas, 0.52, 0.52)
  await expect(page.getByTestId('canvas-element').first()).toBeVisible()
  await page.screenshot({ path: `${ARTIFACT_DIR}/real_demo_lares_catalog.png`, fullPage: true })

  await page.getByTestId('view-mode-3d').click()
  await expect(page.getByTestId('view-mode-3d')).toHaveAttribute('aria-pressed', 'true')
  await page.screenshot({ path: `${ARTIFACT_DIR}/real_demo_iso_3d.png`, fullPage: true })
  await page.getByTestId('view-mode-2d').click()
  await expect(laresCanvas).toBeVisible()

  await page.getByTestId('workspace-module-switch-naiade').click()
  await expect(page.getByTestId('catalog-panel')).toBeVisible()
  await expect(page.getByTestId('catalog-item').first()).toBeVisible()
  const naiadeCanvas = page.locator('[data-canvas-testid="generic-plan-canvas"]')
  await expect(naiadeCanvas).toBeVisible()
  await page.getByTestId('catalog-item').first().click()
  await moveCanvasRatio(page, naiadeCanvas, 0.55, 0.55)
  await expect(page.getByTestId('canvas-insertion-preview')).toBeVisible()
  await clickCanvasRatio(page, naiadeCanvas, 0.55, 0.55)
  await expect(page.getByTestId('canvas-element').first()).toBeVisible()

  await page.getByTestId('workspace-module-switch-vesta').click()
  await expect(vestaCanvas).toBeVisible()
  await expect(page.getByTestId('vesta-wall')).toHaveCount(1)
  await expect(page.getByTestId('vesta-door')).toHaveCount(1)
  await expect(page.getByTestId('vesta-window')).toHaveCount(1)

  await page.getByTestId('workspace-module-switch-saturno').click()
  await expect(page.getByTestId('saturno-scene-status')).toBeVisible()
  await page.getByTestId('saturno-generate-budget').click()
  await expect(page.getByTestId('saturno-budget-summary')).toContainText('Subtotal')
  await expect(page.getByTestId('saturno-budget-summary')).toContainText(/R\$\s*(?!0,00)/)
  await page.screenshot({ path: `${ARTIFACT_DIR}/real_demo_saturno_cost.png`, fullPage: true })

  expect(pageErrors).toEqual([])
})
