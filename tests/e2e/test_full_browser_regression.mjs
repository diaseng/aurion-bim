import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { createRequire } from 'node:module'

const __filename = fileURLToPath(import.meta.url)
const __dirname = path.dirname(__filename)
const repoRoot = path.resolve(__dirname, '..', '..')
const require = createRequire(import.meta.url)
const { chromium } = require(path.join(repoRoot, 'frontend', 'node_modules', 'playwright'))

function parseArgs(argv) {
  const options = {
    baseUrl: 'http://127.0.0.1:3000/?panel=hub',
    report: path.join(repoRoot, 'tests', 'e2e', 'artifacts', 'sprint79', 'full_browser_regression_report.json'),
    artifactsDir: path.join(repoRoot, 'tests', 'e2e', 'artifacts', 'sprint79'),
  }

  for (let index = 0; index < argv.length; index += 1) {
    const arg = argv[index]
    const next = argv[index + 1]
    if (arg === '--base-url' && next) {
      options.baseUrl = next
      index += 1
    } else if (arg === '--report' && next) {
      options.report = next
      index += 1
    } else if (arg === '--artifacts-dir' && next) {
      options.artifactsDir = next
      index += 1
    }
  }

  return options
}

function ensureDir(dirPath) {
  fs.mkdirSync(dirPath, { recursive: true })
}

function relativeToRoot(targetPath) {
  return path.relative(repoRoot, targetPath).replace(/\\/g, '/')
}

function buildDescriptor(response) {
  const request = response.request()
  return `${request.method()} ${response.url()} :: HTTP ${response.status()}`
}

async function createScenarioPage(browser) {
  const page = await browser.newPage({ viewport: { width: 1600, height: 900 } })
  const consoleErrors = []
  const networkFailures = []
  const successfulRequests = []

  page.on('console', (message) => {
    if (message.type() === 'error') {
      consoleErrors.push(message.text())
    }
  })

  page.on('requestfailed', (request) => {
    networkFailures.push(`${request.method()} ${request.url()} :: ${request.failure()?.errorText || 'unknown'}`)
  })

  page.on('response', (response) => {
    const descriptor = buildDescriptor(response)
    if (response.status() >= 400) {
      networkFailures.push(descriptor)
      return
    }
    successfulRequests.push(descriptor)
  })

  return {
    page,
    consoleErrors,
    networkFailures,
    successfulRequests,
  }
}

async function waitForVisible(page, testId, timeout = 30000) {
  const locator = page.getByTestId(testId)
  await locator.waitFor({ state: 'visible', timeout })
  return locator
}

async function waitForPrimaryCanvas(page, timeout = 30000) {
  try {
    return {
      testId: 'vesta-plan-canvas',
      locator: await waitForVisible(page, 'vesta-plan-canvas', timeout),
    }
  } catch {
    return {
      testId: 'bim-viewer',
      locator: await waitForVisible(page, 'bim-viewer', timeout),
    }
  }
}

async function waitForText(page, locator, fragment, timeout = 30000) {
  const deadline = Date.now() + timeout
  while (Date.now() < deadline) {
    try {
      const text = await locator.innerText()
      if (text.includes(fragment)) {
        return true
      }
    } catch {
      // ignore detached or not-ready states while polling
    }
    await page.waitForTimeout(250)
  }
  return false
}

async function waitForAnyText(page, locator, fragments, timeout = 30000) {
  const deadline = Date.now() + timeout
  while (Date.now() < deadline) {
    try {
      const text = await locator.innerText()
      if (fragments.some((fragment) => text.includes(fragment))) {
        return true
      }
    } catch {
      // ignore detached or not-ready states while polling
    }
    await page.waitForTimeout(250)
  }
  return false
}

async function waitForEnabled(page, testId, timeout = 30000) {
  const locator = page.getByTestId(testId)
  const deadline = Date.now() + timeout
  await locator.waitFor({ state: 'attached', timeout })
  while (Date.now() < deadline) {
    try {
      if (await locator.isVisible()) {
        const disabled = await locator.isDisabled()
        if (!disabled) {
          return locator
        }
      }
    } catch {
      // keep polling while module state settles
    }
    await page.waitForTimeout(250)
  }
  throw new Error(`Timed out waiting for enabled test id: ${testId}`)
}

async function ensureFocusModeOff(page) {
  const toggle = await waitForVisible(page, 'workspace-focus-toggle', 30000)
  const label = await toggle.innerText()
  if (label.includes('Focus fixo')) {
    await toggle.click({ timeout: 15000 })
    await page.waitForTimeout(500)
  }
}

function recentEntries(entries, fromIndex) {
  return entries.slice(fromIndex)
}

function hasRecentRequest(entries, fromIndex, pattern) {
  return recentEntries(entries, fromIndex).some((entry) => entry.includes(pattern))
}

function extractCount(text, label) {
  const match = text.match(new RegExp(`${label}:\\s*(\\d+)`, 'i'))
  return match ? Number(match[1]) : 0
}

async function drawWallOnCanvas(page) {
  const canvas = await waitForVisible(page, 'vesta-plan-canvas', 30000)
  await canvas.click({ position: { x: 420, y: 300 } })
  await page.waitForTimeout(250)
  await canvas.click({ position: { x: 620, y: 300 } })
  await page.waitForTimeout(1800)
}

async function primeProjectWithWall(page, state, baseUrl, reached) {
  await page.goto(baseUrl, { waitUntil: 'domcontentloaded' })
  await waitForVisible(page, 'hub-primary-action-create-project', 30000)
  reached.push('hub_visible')

  const requestMark = state.successfulRequests.length
  await page.getByTestId('hub-primary-action-create-project').click({ timeout: 15000 })
  reached.push('clicked_create_project')

  await waitForVisible(page, 'vesta-plan-canvas', 30000)
  reached.push('vesta_visible')

  await drawWallOnCanvas(page)
  const wallCreated = hasRecentRequest(state.successfulRequests, requestMark, '/vesta/walls')
  if (wallCreated) {
    reached.push('wall_created')
  }

  return {
    wallCreated,
    routeAfter: page.url(),
  }
}

function buildAssertions({ canvasVisible, consoleErrors, networkFailures }) {
  return {
    canvas_visible: canvasVisible,
    no_console_errors: consoleErrors.length === 0,
    network_errors: networkFailures.length,
  }
}

async function runNewProjectScenario(browser, options) {
  const scenario = 'hub_new_project_to_vesta'
  const screenshotHub = path.join(options.artifactsDir, 'full_regression_new_project_hub.png')
  const screenshotWorkspace = path.join(options.artifactsDir, 'full_regression_new_project_vesta.png')
  const state = await createScenarioPage(browser)
  const reached = []

  try {
    await state.page.goto(options.baseUrl, { waitUntil: 'domcontentloaded' })
    await waitForVisible(state.page, 'hub-primary-action-create-project', 30000)
    reached.push('hub_visible')
    await state.page.screenshot({ path: screenshotHub, fullPage: true })

    await state.page.getByTestId('hub-primary-action-create-project').click({ timeout: 15000 })
    reached.push('clicked_new_project')

    const canvas = await waitForVisible(state.page, 'vesta-plan-canvas', 30000)
    const canvasVisible = await canvas.isVisible()
    const routeChanged = !state.page.url().includes('?panel=hub')
    if (canvasVisible) {
      reached.push('canvas_visible')
    }
    if (routeChanged) {
      reached.push('route_synced')
    }

    await state.page.screenshot({ path: screenshotWorkspace, fullPage: true })

    const assertions = buildAssertions({
      canvasVisible,
      consoleErrors: state.consoleErrors,
      networkFailures: state.networkFailures,
    })

    return {
      scenario,
      pass: routeChanged && assertions.canvas_visible && assertions.no_console_errors && assertions.network_errors === 0,
      assertions,
      console_errors: state.consoleErrors,
      network_failures: state.networkFailures,
      route_after_click: state.page.url(),
      screenshot_path: [relativeToRoot(screenshotHub), relativeToRoot(screenshotWorkspace)],
      ui_state_reached: reached,
    }
  } finally {
    await state.page.close()
  }
}

async function runOpenProjectScenario(browser, options) {
  const scenario = 'hub_open_existing_project'
  const screenshotWorkspace = path.join(options.artifactsDir, 'full_regression_open_project.png')
  const state = await createScenarioPage(browser)
  const reached = []

  try {
    const seeded = await primeProjectWithWall(state.page, state, options.baseUrl, reached)
    await ensureFocusModeOff(state.page)
    await waitForVisible(state.page, 'pipeline-stage-hub', 30000)
    await state.page.getByTestId('pipeline-stage-hub').click({ timeout: 15000 })
    reached.push('returned_to_hub')
    await waitForVisible(state.page, 'hub-primary-action-open-project', 30000)

    const requestMark = state.successfulRequests.length
    await state.page.getByTestId('hub-primary-action-open-project').click({ timeout: 15000 })
    reached.push('clicked_open_project')

    const canvas = await waitForVisible(state.page, 'vesta-plan-canvas', 30000)
    const canvasVisible = await canvas.isVisible()
    const routeChanged = !state.page.url().includes('?panel=hub')
    const reloadDetected =
      hasRecentRequest(state.successfulRequests, requestMark, '/vesta/walls') ||
      hasRecentRequest(state.successfulRequests, requestMark, '/vesta/summary')

    if (canvasVisible) {
      reached.push('canvas_visible')
    }
    if (reloadDetected) {
      reached.push('element_reload_detected')
    }

    await state.page.screenshot({ path: screenshotWorkspace, fullPage: true })

    const assertions = buildAssertions({
      canvasVisible,
      consoleErrors: state.consoleErrors,
      networkFailures: state.networkFailures,
    })

    return {
      scenario,
      pass:
        seeded.wallCreated &&
        routeChanged &&
        assertions.canvas_visible &&
        assertions.no_console_errors &&
        assertions.network_errors === 0,
      assertions,
      console_errors: state.consoleErrors,
      network_failures: state.networkFailures,
      reload_detected: reloadDetected,
      screenshot_path: [relativeToRoot(screenshotWorkspace)],
      ui_state_reached: reached,
    }
  } finally {
    await state.page.close()
  }
}

async function runGuidedDemoScenario(browser, options) {
  const scenario = 'hub_guided_demo_to_vesta'
  const screenshotWorkspace = path.join(options.artifactsDir, 'full_regression_guided_demo.png')
  const state = await createScenarioPage(browser)
  const reached = []

  try {
    await state.page.goto(options.baseUrl, { waitUntil: 'domcontentloaded' })
    await waitForVisible(state.page, 'hub-primary-action-watch-demo', 30000)
    reached.push('hub_visible')

    await state.page.getByTestId('hub-primary-action-watch-demo').click({ timeout: 15000 })
    reached.push('clicked_guided_demo')

    const canvas = await waitForVisible(state.page, 'vesta-plan-canvas', 30000)
    const canvasVisible = await canvas.isVisible()
    const routeChanged = !state.page.url().includes('?panel=hub')
    if (canvasVisible) {
      reached.push('demo_canvas_visible')
    }
    if (routeChanged) {
      reached.push('route_synced')
    }

    await state.page.screenshot({ path: screenshotWorkspace, fullPage: true })

    const assertions = buildAssertions({
      canvasVisible,
      consoleErrors: state.consoleErrors,
      networkFailures: state.networkFailures,
    })

    return {
      scenario,
      pass: routeChanged && assertions.canvas_visible && assertions.no_console_errors && assertions.network_errors === 0,
      assertions,
      console_errors: state.consoleErrors,
      network_failures: state.networkFailures,
      screenshot_path: [relativeToRoot(screenshotWorkspace)],
      ui_state_reached: reached,
    }
  } finally {
    await state.page.close()
  }
}

async function runVestaToSaturnoScenario(browser, options) {
  const scenario = 'vesta_to_saturno_cost'
  const screenshotWorkspace = path.join(options.artifactsDir, 'full_regression_saturno.png')
  const state = await createScenarioPage(browser)
  const reached = []

  try {
    const seeded = await primeProjectWithWall(state.page, state, options.baseUrl, reached)
    await ensureFocusModeOff(state.page)
    await waitForVisible(state.page, 'pipeline-stage-saturno', 30000)
    await state.page.getByTestId('pipeline-stage-saturno').click({ timeout: 15000 })
    reached.push('opened_saturno')

    await waitForVisible(state.page, 'saturno-refresh-scene', 60000)
    const canvas = await waitForPrimaryCanvas(state.page, 60000)
    const canvasVisible = await canvas.locator.isVisible()
    if (canvasVisible) {
      reached.push('saturno_surface_visible')
    }

    await state.page.getByTestId('saturno-refresh-scene').click({ timeout: 15000 })
    const sceneStatus = await waitForVisible(state.page, 'saturno-scene-status', 30000)
    const sceneStatusText = await sceneStatus.innerText()
    const wallCount = extractCount(sceneStatusText, 'Paredes')
    if (wallCount > 0) {
      reached.push('scene_contains_walls')
    }

    await waitForEnabled(state.page, 'saturno-generate-budget', 60000)
    await state.page.getByTestId('saturno-generate-budget').click({ timeout: 15000 })
    const budgetReady = await waitForText(
      state.page,
      state.page.getByTestId('saturno-status-message'),
      'Orcamento gerado',
      60000
    )
    if (budgetReady) {
      reached.push('budget_generated')
    }

    await state.page.screenshot({ path: screenshotWorkspace, fullPage: true })

    const assertions = buildAssertions({
      canvasVisible,
      consoleErrors: state.consoleErrors,
      networkFailures: state.networkFailures,
    })

    return {
      scenario,
      pass:
        seeded.wallCreated &&
        wallCount > 0 &&
        budgetReady &&
        assertions.canvas_visible &&
        assertions.no_console_errors &&
        assertions.network_errors === 0,
      assertions,
      console_errors: state.consoleErrors,
      network_failures: state.networkFailures,
      screenshot_path: [relativeToRoot(screenshotWorkspace)],
      scene_wall_count: wallCount,
      ui_state_reached: reached,
    }
  } finally {
    await state.page.close()
  }
}

async function runVestaToFederationScenario(browser, options) {
  const scenario = 'vesta_to_federation_viewer'
  const screenshotWorkspace = path.join(options.artifactsDir, 'full_regression_federation.png')
  const state = await createScenarioPage(browser)
  const reached = []

  try {
    const seeded = await primeProjectWithWall(state.page, state, options.baseUrl, reached)

    await waitForEnabled(state.page, 'vesta-publish-project', 30000)
    await state.page.getByTestId('vesta-publish-project').click({ timeout: 15000 })
    reached.push('published_vesta')

    await waitForEnabled(state.page, 'vesta-refresh-federation', 60000)
    await state.page.getByTestId('vesta-refresh-federation').click({ timeout: 15000 })
    reached.push('requested_federation')

    await waitForEnabled(state.page, 'vesta-toggle-federation-view', 60000)
    await state.page.getByTestId('vesta-toggle-federation-view').click({ timeout: 15000 })
    reached.push('federation_view_enabled')

    const statusLocator = await waitForVisible(state.page, 'vesta-federation-status', 30000)
    const federatedMode = await waitForText(state.page, statusLocator, 'Modo do viewer: federado', 30000)
    const statusText = await statusLocator.innerText()
    const mergedElements = extractCount(statusText, 'Elementos federados')
    const canvas = await waitForPrimaryCanvas(state.page, 60000)
    const canvasVisible = await canvas.locator.isVisible()

    if (federatedMode) {
      reached.push('federated_mode_confirmed')
    }
    if (mergedElements >= 0) {
      reached.push('federation_status_read')
    }

    await state.page.screenshot({ path: screenshotWorkspace, fullPage: true })

    const assertions = buildAssertions({
      canvasVisible,
      consoleErrors: state.consoleErrors,
      networkFailures: state.networkFailures,
    })

    return {
      scenario,
      pass:
        seeded.wallCreated &&
        mergedElements >= 1 &&
        assertions.canvas_visible &&
        assertions.no_console_errors &&
        assertions.network_errors === 0,
      assertions,
      console_errors: state.consoleErrors,
      network_failures: state.networkFailures,
      merged_elements: mergedElements,
      screenshot_path: [relativeToRoot(screenshotWorkspace)],
      ui_state_reached: reached,
    }
  } finally {
    await state.page.close()
  }
}

async function runAtlasExecutionScenario(browser, options) {
  const scenario = 'atlas_execution_job'
  const screenshotWorkspace = path.join(options.artifactsDir, 'full_regression_atlas.png')
  const state = await createScenarioPage(browser)
  const reached = []

  try {
    await state.page.goto(options.baseUrl, { waitUntil: 'domcontentloaded' })
    await waitForVisible(state.page, 'hub-primary-action-create-project', 30000)
    await state.page.getByTestId('hub-primary-action-create-project').click({ timeout: 15000 })
    reached.push('entered_vesta')
    await waitForVisible(state.page, 'vesta-plan-canvas', 30000)
    reached.push('canvas_visible')

    await ensureFocusModeOff(state.page)
    await waitForVisible(state.page, 'pipeline-stage-atlas', 30000)
    await state.page.getByTestId('pipeline-stage-atlas').click({ timeout: 15000 })
    reached.push('opened_atlas')

    await waitForVisible(state.page, 'atlas-refresh-runtime', 60000)
    await state.page.getByTestId('atlas-refresh-runtime').click({ timeout: 15000 })
    reached.push('runtime_refreshed')

    await waitForEnabled(state.page, 'atlas-submit-job', 60000)
    await state.page.getByTestId('atlas-submit-job').click({ timeout: 15000 })
    reached.push('job_submitted')

    const statusReady = await waitForAnyText(
      state.page,
      state.page.getByTestId('atlas-status-message'),
      ['submeteu job real', 'Runtime sincronizado', 'job real'],
      60000
    )
    if (statusReady) {
      reached.push('job_status_visible')
    }

    await state.page.screenshot({ path: screenshotWorkspace, fullPage: true })

    const assertions = {
      canvas_visible: true,
      no_console_errors: state.consoleErrors.length === 0,
      network_errors: state.networkFailures.length,
    }

    return {
      scenario,
      pass: statusReady && assertions.no_console_errors && assertions.network_errors === 0,
      assertions,
      console_errors: state.consoleErrors,
      network_failures: state.networkFailures,
      screenshot_path: [relativeToRoot(screenshotWorkspace)],
      ui_state_reached: reached,
    }
  } finally {
    await state.page.close()
  }
}

async function main() {
  const options = parseArgs(process.argv.slice(2))
  ensureDir(options.artifactsDir)
  ensureDir(path.dirname(options.report))

  const browser = await chromium.launch({ headless: true })
  try {
    const scenarios = [
      await runNewProjectScenario(browser, options),
      await runOpenProjectScenario(browser, options),
      await runGuidedDemoScenario(browser, options),
      await runVestaToSaturnoScenario(browser, options),
      await runVestaToFederationScenario(browser, options),
      await runAtlasExecutionScenario(browser, options),
    ]

    const payload = {
      generated_at: new Date().toISOString(),
      base_url: options.baseUrl,
      scenarios,
      passed: scenarios.every((scenario) => scenario.pass),
    }

    fs.writeFileSync(options.report, `${JSON.stringify(payload, null, 2)}\n`, 'utf-8')
    process.stdout.write(`${JSON.stringify(payload, null, 2)}\n`)
    process.exitCode = payload.passed ? 0 : 1
  } finally {
    await browser.close()
  }
}

main().catch((error) => {
  process.stderr.write(`${String(error?.stack || error)}\n`)
  process.exitCode = 1
})
