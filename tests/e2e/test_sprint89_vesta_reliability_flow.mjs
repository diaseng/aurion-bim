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
    report: path.join(repoRoot, 'tests', 'e2e', 'artifacts', 'sprint89', 'vesta_reliability_flow_report.json'),
    artifactsDir: path.join(repoRoot, 'tests', 'e2e', 'artifacts', 'sprint89'),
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

async function waitForBodyText(page, fragment, timeout = 30000) {
  const deadline = Date.now() + timeout
  const expected = String(fragment).toLowerCase()
  while (Date.now() < deadline) {
    const text = await page.locator('body').innerText().catch(() => '')
    if (text.toLowerCase().includes(expected)) {
      return true
    }
    await page.waitForTimeout(250)
  }
  return false
}

async function chooseWallFamily(page, reached) {
  const search = page.getByTestId('catalog-search-input')
  if (!(await search.isVisible({ timeout: 10000 }).catch(() => false))) {
    return false
  }

  await search.fill('wall')
  await page.waitForTimeout(600)
  const allCards = page.locator('[data-testid^="catalog-item-"]')
  await allCards.first().waitFor({ state: 'visible', timeout: 30000 })

  const wallCard = allCards.filter({ hasText: /wall|parede/i }).first()
  const chosenCard = (await wallCard.count()) > 0 ? wallCard : allCards.first()
  await chosenCard.click({ timeout: 15000 })
  reached.push('catalog_family_selected')

  if (await waitForBodyText(page, 'ready to draw', 15000)) {
    reached.push('catalog_authoring_armed')
  }
  return true
}

async function createScenarioPage(browser) {
  const page = await browser.newPage({ viewport: { width: 1600, height: 960 } })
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

  return { page, consoleErrors, networkFailures, successfulRequests }
}

async function main() {
  const options = parseArgs(process.argv.slice(2))
  ensureDir(options.artifactsDir)
  ensureDir(path.dirname(options.report))

  const browser = await chromium.launch({ headless: true })
  const state = await createScenarioPage(browser)
  const screenshotHub = path.join(options.artifactsDir, 'sprint89_hub.png')
  const screenshotVesta = path.join(options.artifactsDir, 'sprint89_vesta_ready.png')
  const screenshotWall = path.join(options.artifactsDir, 'sprint89_vesta_wall.png')
  const reached = []

  try {
    await state.page.goto(options.baseUrl, { waitUntil: 'domcontentloaded' })
    await state.page.getByTestId('hub-primary-action-create-project').waitFor({ timeout: 30000 })
    reached.push('hub_visible')
    await state.page.screenshot({ path: screenshotHub, fullPage: true })

    await state.page.getByTestId('hub-primary-action-create-project').click({ timeout: 15000 })
    reached.push('clicked_new_project')

    await state.page.getByTestId('vesta-plan-canvas').waitFor({ timeout: 30000 })
    reached.push('vesta_opened')

    const catalogFamilySelected = await chooseWallFamily(state.page, reached)

    const wallAction = state.page.getByTestId('ribbon-action-parede')
    if (await wallAction.isVisible({ timeout: 1500 }).catch(() => false)) {
      await wallAction.click({ timeout: 10000 })
      reached.push('wall_tool_selected')
    }

    await state.page.getByTestId('inspector-view-section').click({ timeout: 10000 })
    await state.page.getByTestId('inspector-scale-1_50').click({ timeout: 10000 })
    reached.push('view_scale_adjusted')

    await state.page.screenshot({ path: screenshotVesta, fullPage: true })

    const canvas = state.page.getByTestId('vesta-plan-canvas')
    const wallCreateResponsePromise = state.page
      .waitForResponse((response) => {
        const request = response.request()
        return request.method() === 'POST' && response.url().includes('/vesta/walls')
      }, { timeout: 30000 })
      .catch(() => null)
    await canvas.click({ position: { x: 420, y: 300 } })
    await state.page.waitForTimeout(250)
    await canvas.click({ position: { x: 680, y: 300 } })
    const wallCreateResponse = await wallCreateResponsePromise
    await state.page.waitForTimeout(2000)
    await state.page.screenshot({ path: screenshotWall, fullPage: true })

    const bodyText = await state.page.locator('body').innerText()
    const wallCreated = Boolean(wallCreateResponse && wallCreateResponse.status() < 400)
    const sceneLoaded = state.successfulRequests.some((entry) => entry.includes('/vesta/scene/default'))
    const noHardFailureCopy = !bodyText.toLowerCase().includes('fallback mode') && !bodyText.toLowerCase().includes('grid vazio')
    const noVesta500 = !state.networkFailures.some((entry) => entry.includes('/vesta/') && entry.includes('HTTP 500'))
    if (sceneLoaded) reached.push('scene_bootstrap_ok')
    if (wallCreated) reached.push('wall_drawn')

    const payload = {
      generated_at: new Date().toISOString(),
      base_url: options.baseUrl,
      scenario: 'sprint89_vesta_reliability_flow',
      pass:
        catalogFamilySelected &&
        sceneLoaded &&
        wallCreated &&
        noHardFailureCopy &&
        noVesta500 &&
        !state.consoleErrors.length,
      reached,
      console_errors: state.consoleErrors,
      network_failures: state.networkFailures,
      screenshots: [
        relativeToRoot(screenshotHub),
        relativeToRoot(screenshotVesta),
        relativeToRoot(screenshotWall),
      ],
      checks: {
        catalog_family_selected: catalogFamilySelected,
        scene_loaded: sceneLoaded,
        wall_drawn: wallCreated,
        no_fake_fallback_copy: noHardFailureCopy,
        no_vesta_500: noVesta500,
      },
    }

    fs.writeFileSync(options.report, `${JSON.stringify(payload, null, 2)}\n`, 'utf-8')
    process.stdout.write(`${JSON.stringify(payload, null, 2)}\n`)
    process.exitCode = payload.pass ? 0 : 1
  } finally {
    await state.page.close()
    await browser.close()
  }
}

main().catch((error) => {
  process.stderr.write(`${String(error?.stack || error)}\n`)
  process.exitCode = 1
})
