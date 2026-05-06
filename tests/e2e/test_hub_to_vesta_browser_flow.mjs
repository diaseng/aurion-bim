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
    report: path.join(repoRoot, 'tests', 'e2e', 'artifacts', 'sprint78', 'browser_flow_report.json'),
    artifactsDir: path.join(repoRoot, 'tests', 'e2e', 'artifacts', 'sprint78'),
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
    const request = response.request()
    const descriptor = `${request.method()} ${response.url()} :: HTTP ${response.status()}`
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

async function runNewProjectScenario(browser, options) {
  const scenario = 'hub_to_vesta_new_project'
  const screenshotHub = path.join(options.artifactsDir, 'hub_new_project.png')
  const screenshotVesta = path.join(options.artifactsDir, 'hub_new_project_vesta.png')
  const screenshotWall = path.join(options.artifactsDir, 'hub_new_project_wall.png')
  const state = await createScenarioPage(browser)
  const reached = []

  try {
    await state.page.goto(options.baseUrl, { waitUntil: 'domcontentloaded' })
    await state.page.getByTestId('hub-primary-action-create-project').waitFor({ timeout: 30000 })
    reached.push('hub_visible')
    await state.page.screenshot({ path: screenshotHub, fullPage: true })

    await state.page.getByTestId('hub-primary-action-create-project').click({ timeout: 15000 })
    reached.push('clicked_novo_projeto')

    await state.page.getByTestId('vesta-plan-canvas').waitFor({ timeout: 30000 })
    reached.push('vesta_visible')

    const urlAfter = state.page.url()
    const canvasVisible = await state.page.getByTestId('vesta-plan-canvas').isVisible()
    const bodyText = await state.page.locator('body').innerText()
    const toolStateVisible = bodyText.includes('Parede') && bodyText.includes('Vesta')
    if (!urlAfter.includes('?panel=hub')) {
      reached.push('route_synced')
    }
    if (canvasVisible) {
      reached.push('canvas_visible')
    }
    if (toolStateVisible) {
      reached.push('tool_state_visible')
    }

    await state.page.screenshot({ path: screenshotVesta, fullPage: true })

    const wallAction = state.page.getByTestId('ribbon-action-parede')
    if (await wallAction.isVisible({ timeout: 1500 }).catch(() => false)) {
      await wallAction.click({ timeout: 15000 })
      reached.push('wall_tool_selected')
    }

    const canvas = state.page.getByTestId('vesta-plan-canvas')
    await canvas.click({ position: { x: 420, y: 300 } })
    await state.page.waitForTimeout(250)
    await canvas.click({ position: { x: 620, y: 300 } })
    await state.page.waitForTimeout(1800)
    await state.page.screenshot({ path: screenshotWall, fullPage: true })

    const wallCreated = state.successfulRequests.some((entry) => entry.includes('/vesta/walls'))
    if (wallCreated) {
      reached.push('wall_drawn')
    }

    return {
      scenario,
      pass:
        canvasVisible &&
        toolStateVisible &&
        wallCreated &&
        !state.networkFailures.length &&
        !state.consoleErrors.length,
      screenshot_path: [
        relativeToRoot(screenshotHub),
        relativeToRoot(screenshotVesta),
        relativeToRoot(screenshotWall),
      ],
      console_errors: state.consoleErrors,
      network_failures: state.networkFailures,
      ui_state_reached: reached,
      route_after_click: urlAfter,
    }
  } finally {
    await state.page.close()
  }
}

async function runTemplateScenario(browser, options) {
  const scenario = 'hub_to_vesta_template'
  const screenshotHub = path.join(options.artifactsDir, 'hub_template.png')
  const screenshotVesta = path.join(options.artifactsDir, 'hub_template_vesta.png')
  const state = await createScenarioPage(browser)
  const reached = []

  try {
    await state.page.goto(options.baseUrl, { waitUntil: 'domcontentloaded' })
    await state.page.getByTestId('hub-primary-action-open-template').waitFor({ timeout: 30000 })
    reached.push('hub_visible')
    await state.page.screenshot({ path: screenshotHub, fullPage: true })

    await state.page.getByTestId('hub-primary-action-open-template').click({ timeout: 15000 })
    reached.push('clicked_template')

    await state.page.getByTestId('vesta-plan-canvas').waitFor({ timeout: 30000 })
    reached.push('vesta_visible')
    const urlAfter = state.page.url()
    const canvasVisible = await state.page.getByTestId('vesta-plan-canvas').isVisible()
    const templateLoaded = state.successfulRequests.some((entry) => entry.includes('/templates/examples/'))
    if (!urlAfter.includes('?panel=hub')) {
      reached.push('route_synced')
    }
    if (canvasVisible) {
      reached.push('canvas_visible')
    }
    if (templateLoaded) {
      reached.push('template_loaded')
    }

    await state.page.screenshot({ path: screenshotVesta, fullPage: true })

    return {
      scenario,
      pass:
        canvasVisible &&
        templateLoaded &&
        !state.networkFailures.length &&
        !state.consoleErrors.length,
      screenshot_path: [
        relativeToRoot(screenshotHub),
        relativeToRoot(screenshotVesta),
      ],
      console_errors: state.consoleErrors,
      network_failures: state.networkFailures,
      ui_state_reached: reached,
      route_after_click: urlAfter,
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
      await runTemplateScenario(browser, options),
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
