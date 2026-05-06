import { expect, test } from '@playwright/test'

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

test('Sprint 121 exposes documentation views, sheets and sheet preview in the Vesta workspace', async ({ page }) => {
  const pageErrors: Error[] = []
  page.on('pageerror', (error) => pageErrors.push(error))
  await page.setViewportSize({ width: 1600, height: 1000 })

  await page.goto('/?demo=public')

  await expect(page.locator('[data-canvas-testid="vesta-plan-canvas"]')).toBeVisible()
  await expect(page.getByTestId('sprint121-documentation-panel')).toBeVisible()
  await expect(page.getByTestId('sprint121-sheet-consistency-status')).toContainText('Consistente')
  await expect(page.getByTestId('sprint121-sheet-preview')).toBeVisible()
  await expect(page.getByTestId('sprint121-sheet-viewport')).toHaveCount(1)

  await page.getByTestId('sprint121-new-sheet').click()
  await page.getByTestId('sprint121-add-view').click()
  await expect(page.getByTestId('sprint121-sheet-viewport')).toHaveCount(2)

  expect(pageErrors).toEqual([])
})
