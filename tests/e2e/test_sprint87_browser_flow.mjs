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
    report: path.join(repoRoot, 'tests', 'e2e', 'artifacts', 'sprint87', 'browser_flow_report.json'),
    artifactsDir: path.join(repoRoot, 'tests', 'e2e', 'artifacts', 'sprint87'),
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

function isExpectedConsoleNoise(message) {
  return (
    message.includes('No revisions found for project') ||
    message.includes('/abnt/module-matrix') ||
    message.includes('Failed to load resource: the server responded with a status of 404')
  )
}

function isExpectedNetworkNoise(message) {
  return (
    (message.includes('/projects/') && message.includes('/latest :: HTTP 404')) ||
    message.includes('/abnt/module-matrix :: HTTP 404')
  )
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

async function waitForText(page, locator, fragment, timeout = 30000) {
  const deadline = Date.now() + timeout
  const expected = String(fragment).toLowerCase()
  while (Date.now() < deadline) {
    try {
      const text = await locator.innerText()
      if (text.toLowerCase().includes(expected)) {
        return true
      }
    } catch {
      // keep polling while UI settles
    }
    await page.waitForTimeout(250)
  }
  return false
}

async function waitForBodyText(page, fragment, timeout = 30000) {
  return waitForText(page, page.locator('body'), fragment, timeout)
}

async function api(page, origin, pathname, init = {}) {
  const url = new URL(pathname, origin).toString()
  return page.evaluate(async ({ url: targetUrl, init: targetInit }) => {
    const headers = { ...(targetInit.headers || {}) }
    let body = targetInit.body
    if (body && typeof body !== 'string') {
      body = JSON.stringify(body)
      headers['Content-Type'] = 'application/json'
    }
    const response = await fetch(targetUrl, {
      method: targetInit.method || 'GET',
      headers,
      body,
    })
    const text = await response.text()
    let data
    try {
      data = JSON.parse(text)
    } catch {
      data = text
    }
    return {
      ok: response.ok,
      status: response.status,
      data,
    }
  }, { url, init })
}

async function chooseWallFamily(page, reached) {
  await waitForVisible(page, 'catalog-search-input', 30000)
  await page.getByTestId('catalog-search-input').fill('wall')
  await page.waitForTimeout(600)

  const allCards = page.locator('[data-testid^="catalog-item-"]')
  await allCards.first().waitFor({ state: 'visible', timeout: 30000 })

  const wallCard = allCards.filter({ hasText: /wall|parede/i }).first()
  const chosenCard = (await wallCard.count()) > 0 ? wallCard : allCards.first()
  await chosenCard.click({ timeout: 15000 })
  reached.push('catalog_family_selected')

  const armed = await waitForBodyText(page, 'ready to draw', 15000)
  if (armed) {
    reached.push('catalog_authoring_armed')
  }
}

async function drawWall(page, origin, reached) {
  const wallAction = page.getByTestId('ribbon-action-parede')
  if (await wallAction.isVisible({ timeout: 1500 }).catch(() => false)) {
    await wallAction.click({ timeout: 15000 })
    reached.push('wall_tool_selected')
  }

  const canvas = await waitForVisible(page, 'vesta-plan-canvas', 30000)
  const beforeWalls = await api(page, origin, '/vesta/walls')
  const previousCount = Number(beforeWalls.data?.count ?? 0)

  const box = await canvas.boundingBox()
  if (!box) {
    throw new Error('Plan canvas bounding box was not available')
  }

  const start = { x: Math.round(box.width * 0.34), y: Math.round(box.height * 0.42) }
  const end = { x: Math.round(box.width * 0.58), y: Math.round(box.height * 0.42) }
  await canvas.click({ position: start, force: true })
  await page.waitForTimeout(200)
  await canvas.click({ position: end, force: true })

  let wallsPayload = null
  const deadline = Date.now() + 30000
  while (Date.now() < deadline) {
    const currentWalls = await api(page, origin, '/vesta/walls')
    const nextCount = Number(currentWalls.data?.count ?? 0)
    if (currentWalls.ok && nextCount > previousCount) {
      wallsPayload = currentWalls.data
      break
    }
    await page.waitForTimeout(500)
  }

  const createdWall = Array.isArray(wallsPayload?.items) ? wallsPayload.items.at(-1) : null
  const wallId = String(createdWall?.id || '')
  if (!wallId) {
    throw new Error('Wall id was not returned by Vesta create flow')
  }
  reached.push('wall_drawn')
  return wallId
}

async function setNumericInspectorValue(page, testId, value) {
  const input = page.getByTestId(testId)
  const targetValue = String(value)

  for (let attempt = 0; attempt < 3; attempt += 1) {
    await input.click({ timeout: 15000 })
    await page.keyboard.press('Control+A')
    await page.keyboard.press('Backspace')
    await page.keyboard.type(targetValue, { delay: 40 })
    await page.waitForTimeout(800)

    if ((await input.inputValue().catch(() => '')) === targetValue) {
      return
    }
  }

  throw new Error(`Failed to stabilize ${testId} with value ${targetValue}`)
}

async function openModuleTab(page, moduleName) {
  const tab = page.locator(`header button[title^="${moduleName} -"]`).first()
  await tab.click({ timeout: 15000, force: true })
  await page.waitForTimeout(600)
}

async function runScenario(browser, options) {
  const scenario = 'sprint87_browser_flow'
  const screenshotHub = path.join(options.artifactsDir, 'hub.png')
  const screenshotVesta = path.join(options.artifactsDir, 'vesta_wall.png')
  const screenshotMercurio = path.join(options.artifactsDir, 'mercurio.png')
  const state = await createScenarioPage(browser)
  const reached = []
  const origin = new URL(options.baseUrl).origin

  try {
    await state.page.goto(options.baseUrl, { waitUntil: 'domcontentloaded' })
    await waitForVisible(state.page, 'hub-primary-action-create-project', 30000)
    reached.push('hub_visible')
    await state.page.screenshot({ path: screenshotHub, fullPage: true })

    const createProjectResponse = state.page.waitForResponse((response) => {
      const request = response.request()
      return request.method() === 'POST' && response.url().includes('/projects') && response.status() < 400
    })
    await state.page.getByTestId('hub-primary-action-create-project').click({ timeout: 15000 })
    const projectEnvelope = await (await createProjectResponse).json()
    const projectId = String(projectEnvelope.project_id || '')
    if (!projectId) {
      throw new Error('Project id not returned by Product Hub create flow')
    }
    reached.push('project_created')

    await waitForVisible(state.page, 'vesta-plan-canvas', 90000)
    reached.push('vesta_visible')

    await chooseWallFamily(state.page, reached)
    const wallId = await drawWall(state.page, origin, reached)

    const wallAfterCreate = await api(state.page, origin, `/vesta/walls/${wallId}`)
    if (!wallAfterCreate.ok) {
      throw new Error(`Failed to load created wall: HTTP ${wallAfterCreate.status}`)
    }
    const familyBound =
      String(wallAfterCreate.data?.family_id || '') !== '' &&
      String(wallAfterCreate.data?.catalog?.ifc_class || wallAfterCreate.data?.ifc_class || '') === 'IfcWall'
    if (familyBound) {
      reached.push('wall_catalog_metadata_persisted')
    }

    await waitForVisible(state.page, 'viewer-element-inspector', 30000)
    const expectedWallLength = 7
    await setNumericInspectorValue(state.page, 'vesta-selected-wall-length', expectedWallLength)
    await Promise.all([
      state.page.waitForResponse((response) => {
        const request = response.request()
        return request.method() === 'POST' && response.url().includes('/vesta/solver/apply') && response.status() < 400
      }),
      state.page.getByTestId('vesta-apply-wall-length').click({ timeout: 15000 }),
    ])
    reached.push('wall_inspector_saved')

    let wallAfterEdit = null

    const editDeadline = Date.now() + 30000
    while (!wallAfterEdit && Date.now() < editDeadline) {
      const currentWall = await api(state.page, origin, `/vesta/walls/${wallId}`)
      if (currentWall.ok) {
        const currentLength = Math.hypot(
          Number(currentWall.data?.x2 ?? 0) - Number(currentWall.data?.x1 ?? 0),
          Number(currentWall.data?.y2 ?? 0) - Number(currentWall.data?.y1 ?? 0)
        )
        if (Math.abs(currentLength - expectedWallLength) <= 0.1) {
          wallAfterEdit = currentWall
          break
        }
      }
      await state.page.waitForTimeout(500)
    }

    if (!wallAfterEdit?.ok) {
      throw new Error(`Failed to confirm wall after inspector edit: HTTP ${wallAfterEdit?.status || 'timeout'}`)
    }
    const editedLength = Math.hypot(
      Number(wallAfterEdit.data?.x2 ?? 0) - Number(wallAfterEdit.data?.x1 ?? 0),
      Number(wallAfterEdit.data?.y2 ?? 0) - Number(wallAfterEdit.data?.y1 ?? 0)
    )
    if (Math.abs(editedLength - expectedWallLength) <= 0.1) {
      reached.push('wall_length_edited')
    }

    await state.page.getByTestId('inspector-view-3d').click({ timeout: 15000 })
    if (await waitForBodyText(state.page, 'Vista ativa: 3D', 15000)) {
      reached.push('view_switched_3d')
    }

    await state.page.getByTestId('inspector-scale-1_50').click({ timeout: 15000 })
    if (await waitForBodyText(state.page, 'escala 1:50', 15000)) {
      reached.push('scale_switched_1_50')
    }

    await openModuleTab(state.page, 'Jupiter')
    if (await waitForBodyText(state.page, 'Jupiter', 30000)) {
      reached.push('technical_module_opened')
    }
    await waitForVisible(state.page, 'workspace-browser', 30000)
    if (await waitForBodyText(state.page, 'Jupiter Browser', 15000)) {
      reached.push('technical_browser_visible')
    }
    await waitForVisible(state.page, 'catalog-search-input', 30000)
    reached.push('technical_catalog_visible')

    await openModuleTab(state.page, 'Vesta')

    const publishButton = state.page.getByTestId('vesta-publish-project')
    await publishButton.waitFor({ state: 'attached', timeout: 30000 })
    await publishButton.evaluate((node) => node.scrollIntoView({ block: 'center', behavior: 'instant' }))
    const [publishResponse] = await Promise.all([
      state.page.waitForResponse((response) => {
        const request = response.request()
        return (
          request.method() === 'POST' &&
          response.url().includes(`/vesta/projects/${projectId}/publish`) &&
          response.status() < 400
        )
      }),
      publishButton.evaluate((node) => node.click()),
    ])
    const publishEnvelope = await publishResponse.json()
    if (String(publishEnvelope?.revision_id || '').trim()) {
      reached.push('vesta_publish_triggered')
    }
    await state.page.screenshot({ path: screenshotVesta, fullPage: true })

    await openModuleTab(state.page, 'Mercurio')
    await waitForVisible(state.page, 'mercurio-export-ifc', 30000)
    reached.push('mercurio_opened')

    const mercurioExportButton = state.page.getByTestId('mercurio-export-ifc')
    await mercurioExportButton.waitFor({ state: 'attached', timeout: 30000 })
    await mercurioExportButton.evaluate((node) => node.scrollIntoView({ block: 'center', behavior: 'instant' }))
    const [exportResponse] = await Promise.all([
      state.page.waitForResponse((response) => {
        const request = response.request()
        return (
          request.method() === 'POST' &&
          response.url().includes(`/projects/${projectId}/export-ifc`) &&
          response.status() < 400
        )
      }),
      mercurioExportButton.evaluate((node) => node.click()),
    ])
    const exportEnvelope = await exportResponse.json()
    if (String(exportEnvelope?.ifc_path || '').trim()) {
      reached.push('mercurio_export_completed')
    }
    await state.page.screenshot({ path: screenshotMercurio, fullPage: true })

    const unexpectedConsoleErrors = state.consoleErrors.filter((message) => !isExpectedConsoleNoise(message))
    const unexpectedNetworkFailures = state.networkFailures.filter((message) => !isExpectedNetworkNoise(message))

    const pass =
      familyBound &&
      reached.includes('catalog_authoring_armed') &&
      reached.includes('wall_drawn') &&
      reached.includes('wall_length_edited') &&
      reached.includes('view_switched_3d') &&
      reached.includes('scale_switched_1_50') &&
      reached.includes('technical_module_opened') &&
      reached.includes('technical_browser_visible') &&
      reached.includes('technical_catalog_visible') &&
      reached.includes('vesta_publish_triggered') &&
      reached.includes('mercurio_export_completed') &&
      unexpectedConsoleErrors.length === 0 &&
      unexpectedNetworkFailures.length === 0

    return {
      scenario,
      pass,
      project_id: projectId,
      wall_id: wallId,
      ui_state_reached: reached,
      console_errors: state.consoleErrors,
      unexpected_console_errors: unexpectedConsoleErrors,
      ignored_console_errors: state.consoleErrors.filter((message) => isExpectedConsoleNoise(message)),
      network_failures: state.networkFailures,
      unexpected_network_failures: unexpectedNetworkFailures,
      ignored_network_failures: state.networkFailures.filter((message) => isExpectedNetworkNoise(message)),
      screenshot_path: [
        relativeToRoot(screenshotHub),
        relativeToRoot(screenshotVesta),
        relativeToRoot(screenshotMercurio),
      ],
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
    const scenario = await runScenario(browser, options)
    const payload = {
      generated_at: new Date().toISOString(),
      base_url: options.baseUrl,
      scenario,
      passed: scenario.pass,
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
