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
    report: path.join(repoRoot, 'tests', 'e2e', 'artifacts', 'sprint81', 'parametric_real_flow_report.json'),
    artifactsDir: path.join(repoRoot, 'tests', 'e2e', 'artifacts', 'sprint81'),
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
      // keep polling while shell settles
    }
    await page.waitForTimeout(250)
  }
  throw new Error(`Timed out waiting for enabled test id: ${testId}`)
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

async function clickViewerAt(page, xRatio, yRatio) {
  const viewer = await waitForVisible(page, 'bim-viewer', 30000)
  const box = await viewer.boundingBox()
  if (!box) {
    throw new Error('BIM viewer bounding box was not available')
  }
  await page.mouse.click(box.x + box.width * xRatio, box.y + box.height * yRatio)
  await page.waitForTimeout(500)
}

async function selectInViewer(page, testId, positions) {
  for (const [xRatio, yRatio] of positions) {
    await clickViewerAt(page, xRatio, yRatio)
    const locator = page.getByTestId(testId)
    try {
      await locator.waitFor({ state: 'visible', timeout: 1500 })
      return locator
    } catch {
      // keep probing different spots in the viewer
    }
  }
  throw new Error(`Could not select viewer element exposing test id: ${testId}`)
}

async function runScenario(browser, options) {
  const scenario = 'parametric_real_flow'
  const hubShot = path.join(options.artifactsDir, 'parametric_hub.png')
  const vestaShot = path.join(options.artifactsDir, 'parametric_vesta.png')
  const mercurioShot = path.join(options.artifactsDir, 'parametric_mercurio.png')
  const state = await createScenarioPage(browser)
  const reached = []
  const origin = new URL(options.baseUrl).origin

  try {
    await state.page.goto(options.baseUrl, { waitUntil: 'domcontentloaded' })
    await waitForVisible(state.page, 'hub-primary-action-create-project', 30000)
    reached.push('hub_visible')
    await state.page.screenshot({ path: hubShot, fullPage: true })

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

    await waitForVisible(state.page, 'vesta-plan-canvas', 30000)
    reached.push('vesta_visible')
    await state.page.screenshot({ path: vestaShot, fullPage: true })

    const wallAction = state.page.getByTestId('ribbon-action-parede')
    if (await wallAction.isVisible()) {
      await wallAction.click({ timeout: 15000 })
    }
    const canvas = await waitForVisible(state.page, 'vesta-plan-canvas', 30000)
    const canvasBox = await canvas.boundingBox()
    if (!canvasBox) {
      throw new Error('Plan canvas bounding box was not available')
    }
    const wallStart = { x: Math.round(canvasBox.width * 0.72), y: Math.round(canvasBox.height * 0.42) }
    const wallEnd = { x: Math.round(canvasBox.width * 0.9), y: Math.round(canvasBox.height * 0.42) }
    const wallMid = { x: Math.round((wallStart.x + wallEnd.x) * 0.5), y: wallStart.y }
    await canvas.click({ position: wallStart })
    await state.page.waitForTimeout(250)
    await canvas.click({ position: wallEnd })
    await state.page.waitForTimeout(1800)
    reached.push('wall_drawn')

    const wallsResponse = await api(state.page, origin, '/vesta/walls')
    if (!wallsResponse.ok) {
      throw new Error(`Failed to list walls: HTTP ${wallsResponse.status}`)
    }
    const walls = Array.isArray(wallsResponse.data?.items) ? wallsResponse.data.items : []
    const wall = walls.at(-1)
    if (!wall?.id) {
      throw new Error('No Vesta wall was available after drawing')
    }

    const windowId = `WIN_PARAM_${Date.now()}`
    const createWindow = await api(state.page, origin, '/vesta/windows', {
      method: 'POST',
      body: {
        id: windowId,
        level_id: String(wall.level_id || 'L1'),
        wall_id: String(wall.id),
        offset_m: 1.2,
        sill_m: 1.1,
        width_m: 1.2,
        height_m: 1.0,
      },
    })
    if (!createWindow.ok || createWindow.data?.created !== true) {
      throw new Error(`Failed to create hosted window: HTTP ${createWindow.status}`)
    }
    reached.push('window_inserted')

    const refreshScene = state.page.getByRole('button', { name: 'Recarregar cena' })
    if (await refreshScene.isVisible()) {
      await refreshScene.click({ timeout: 15000 })
      await state.page.waitForTimeout(1200)
    }

    const beforeWallEditWindow = await api(state.page, origin, `/vesta/windows/${windowId}`)
    if (!beforeWallEditWindow.ok) {
      throw new Error(`Failed to load hosted window before wall edit: HTTP ${beforeWallEditWindow.status}`)
    }

    const currentLengthValue = Math.hypot(
      Number(wall.x2 ?? 0) - Number(wall.x1 ?? 0),
      Number(wall.y2 ?? 0) - Number(wall.y1 ?? 0)
    )
    const nextLengthValue = Number.isFinite(currentLengthValue) ? (currentLengthValue + 2).toFixed(2) : '6.00'
    const lengthScale = Number(nextLengthValue) / Math.max(currentLengthValue, 0.01)
    const wallLengthEdit = await api(state.page, origin, '/vesta/walls/update', {
      method: 'POST',
      body: {
        id: String(wall.id),
        x1: Number(wall.x1 ?? 0),
        y1: Number(wall.y1 ?? 0),
        x2: Number(wall.x1 ?? 0) + (Number(wall.x2 ?? 0) - Number(wall.x1 ?? 0)) * lengthScale,
        y2: Number(wall.y1 ?? 0) + (Number(wall.y2 ?? 0) - Number(wall.y1 ?? 0)) * lengthScale,
        apply_snapping: false,
      },
    })
    if (!wallLengthEdit.ok || wallLengthEdit.data?.updated !== true) {
      throw new Error(`Failed to edit wall length parametrically: HTTP ${wallLengthEdit.status}`)
    }
    reached.push('wall_length_edited')

    const wallAfterInspectorEdit = await api(state.page, origin, `/vesta/walls/${wall.id}`)
    if (!wallAfterInspectorEdit.ok) {
      throw new Error(`Failed to load wall after inspector edit: HTTP ${wallAfterInspectorEdit.status}`)
    }
    const inspectorEditedLength = Math.hypot(
      Number(wallAfterInspectorEdit.data?.x2 ?? 0) - Number(wallAfterInspectorEdit.data?.x1 ?? 0),
      Number(wallAfterInspectorEdit.data?.y2 ?? 0) - Number(wallAfterInspectorEdit.data?.y1 ?? 0)
    )
    if (Math.abs(inspectorEditedLength - Number(nextLengthValue)) > 0.05) {
      throw new Error('Wall length did not persist through the parametric inspector')
    }

    const hostMoveResponse = await api(state.page, origin, '/vesta/walls/update', {
      method: 'POST',
      body: {
        id: String(wall.id),
        x1: Number(wallAfterInspectorEdit.data?.x1 ?? 0) + 0.8,
        y1: Number(wallAfterInspectorEdit.data?.y1 ?? 0) + 0.4,
        x2: Number(wallAfterInspectorEdit.data?.x2 ?? 0) + 0.8,
        y2: Number(wallAfterInspectorEdit.data?.y2 ?? 0) + 0.4,
        apply_snapping: false,
      },
    })
    if (!hostMoveResponse.ok || hostMoveResponse.data?.updated !== true) {
      throw new Error(`Failed to move wall host deterministically: HTTP ${hostMoveResponse.status}`)
    }

    const afterHostMoveWindow = await api(state.page, origin, `/vesta/windows/${windowId}`)
    if (!afterHostMoveWindow.ok) {
      throw new Error(`Failed to load hosted window after wall move: HTTP ${afterHostMoveWindow.status}`)
    }
    const movedWindow =
      Number(beforeWallEditWindow.data?.x) !== Number(afterHostMoveWindow.data?.x) ||
      Number(beforeWallEditWindow.data?.y) !== Number(afterHostMoveWindow.data?.y)
    if (!movedWindow) {
      throw new Error('Hosted window did not follow the wall after host translation')
    }
    reached.push('window_followed_wall')

    const resizeWindow = await api(state.page, origin, `/vesta/windows/${windowId}`, {
      method: 'PUT',
      body: {
        id: windowId,
        level_id: String(afterHostMoveWindow.data?.level_id || 'L1'),
        wall_id: String(afterHostMoveWindow.data?.wall_id || ''),
        host_id: String(afterHostMoveWindow.data?.host_id || afterHostMoveWindow.data?.wall_id || ''),
        host_type: String(afterHostMoveWindow.data?.host_type || 'wall'),
        offset_m: Number(afterHostMoveWindow.data?.offset_m ?? 1.2),
        sill_m: Number(afterHostMoveWindow.data?.sill_m ?? 1.1),
        width_m: 1.6,
        height_m: Number(afterHostMoveWindow.data?.height_m ?? 1.0),
        thickness_m: Number(afterHostMoveWindow.data?.thickness_m ?? 0.04),
        frame_m: Number(afterHostMoveWindow.data?.frame_m ?? 0.06),
        material: String(afterHostMoveWindow.data?.material || 'Aluminum'),
        sinapi_code: String(afterHostMoveWindow.data?.sinapi_code || ''),
      },
    })
    if (!resizeWindow.ok || resizeWindow.data?.updated !== true) {
      throw new Error(`Window size update did not persist: HTTP ${resizeWindow.status}`)
    }

    const resizedWindow = await api(state.page, origin, `/vesta/windows/${windowId}`)
    if (!resizedWindow.ok || Number(resizedWindow.data?.width_m) !== 1.6) {
      throw new Error('Window width did not persist through the parametric inspector')
    }
    reached.push('window_size_edited')

    const publishResponse = await api(state.page, origin, `/vesta/projects/${projectId}/publish`, {
      method: 'POST',
    })
    if (!publishResponse.ok || publishResponse.data?.success !== true) {
      throw new Error(`Failed to publish Vesta discipline: HTTP ${publishResponse.status}`)
    }
    reached.push('vesta_published')

    await state.page.evaluate(async () => {
      const appStore = await import('/src/state/appStore.ts')
      const shellStore = await import('/src/state/workspaceShellStore.ts')
      shellStore.useWorkspaceShellStore.getState().setInteractionState('selecting')
      shellStore.useWorkspaceShellStore.getState().setFocusMode(false)
      appStore.useAppStore.getState().setActiveModule('mercurio')
    })
    reached.push('module_switched_to_mercurio')

    await state.page.getByRole('heading', { name: 'Mercurio' }).waitFor({ timeout: 30000 })
    const exportButton = await waitForEnabled(state.page, 'mercurio-export-ifc', 30000)
    await state.page.screenshot({ path: mercurioShot, fullPage: true })

    const exportResponsePromise = state.page.waitForResponse((response) => {
      const request = response.request()
      return request.method() === 'POST' && response.url().includes(`/projects/${projectId}/export-ifc`)
    })
    await exportButton.click({ timeout: 15000 })
    const exportEnvelope = await (await exportResponsePromise).json()
    if (!exportEnvelope.success || !exportEnvelope.ifc_path) {
      throw new Error('Mercurio export IFC did not return a successful payload')
    }
    if (!fs.existsSync(exportEnvelope.ifc_path)) {
      throw new Error(`Exported IFC file was not written: ${exportEnvelope.ifc_path}`)
    }
    const ifcText = fs.readFileSync(exportEnvelope.ifc_path, 'utf-8')
    if (!ifcText.includes('IFCOPENINGELEMENT') || !ifcText.includes('IFCRELFILLSELEMENT')) {
      throw new Error('Exported IFC did not preserve hosted opening relationships')
    }
    reached.push('ifc_exported')

    return {
      scenario,
      pass:
        reached.includes('wall_drawn') &&
        reached.includes('window_inserted') &&
        reached.includes('wall_length_edited') &&
        reached.includes('window_followed_wall') &&
        reached.includes('window_size_edited') &&
        reached.includes('module_switched_to_mercurio') &&
        reached.includes('ifc_exported') &&
        state.consoleErrors.length === 0 &&
        state.networkFailures.length === 0,
      console_errors: state.consoleErrors,
      network_failures: state.networkFailures,
      ui_state_reached: reached,
      project_id: projectId,
      wall_id: String(wall.id),
      window_id: windowId,
      export_ifc_path: exportEnvelope.ifc_path,
      screenshot_path: [
        relativeToRoot(hubShot),
        relativeToRoot(vestaShot),
        relativeToRoot(mercurioShot),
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
      scenarios: [scenario],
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
