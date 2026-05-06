import fs from 'node:fs'
import path from 'node:path'
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'

const __filename = fileURLToPath(import.meta.url)
const __dirname = path.dirname(__filename)
const repoRoot = path.resolve(__dirname, '..', '..')
const require = createRequire(import.meta.url)
const { chromium } = require(path.join(repoRoot, 'frontend', 'node_modules', 'playwright'))

function parseArgs(argv) {
  const options = {
    baseUrl: 'http://127.0.0.1:3000/?panel=hub',
    screenshotDir: path.join(repoRoot, 'docs', 'screenshots', 'sprint92'),
    indexPath: path.join(repoRoot, 'docs', 'reports', 'sprint92_screenshot_index.md'),
    reportPath: path.join(repoRoot, 'tests', 'e2e', 'artifacts', 'sprint92', 'screenshot_harvest_report.json'),
  }
  for (let index = 0; index < argv.length; index += 1) {
    const arg = argv[index]
    const next = argv[index + 1]
    if (arg === '--base-url' && next) {
      options.baseUrl = next
      index += 1
    } else if (arg === '--screenshot-dir' && next) {
      options.screenshotDir = next
      index += 1
    } else if (arg === '--index' && next) {
      options.indexPath = next
      index += 1
    } else if (arg === '--report' && next) {
      options.reportPath = next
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

function isKnownNoise(text) {
  return (
    text.includes('/abnt/module-matrix') ||
    text.includes('404 (Not Found)') ||
    text.includes('favicon')
  )
}

async function waitForText(page, text, timeout = 30000) {
  await page.waitForFunction((value) => document.body.innerText.includes(value), text, { timeout })
}

async function openModule(page, moduleName) {
  const button = page.getByRole('button', { name: new RegExp(moduleName, 'i') }).first()
  await button.waitFor({ state: 'visible', timeout: 30000 })
  await button.scrollIntoViewIfNeeded().catch(() => {})
  try {
    await button.click({ timeout: 15000 })
  } catch {
    await button.click({ timeout: 15000, force: true })
  }
  await page.evaluate(() => window.scrollTo(0, 0))
  await page.waitForTimeout(1200)
}

async function ensurePanelVisible(page, panelTestId, toggleTestId) {
  const panel = page.getByTestId(panelTestId)
  const visible = await panel.isVisible({ timeout: 1500 }).catch(() => false)
  if (visible) {
    return
  }
  const toggle = page.getByTestId(toggleTestId)
  if (await toggle.isVisible({ timeout: 3000 }).catch(() => false)) {
    await toggle.click({ timeout: 10000 })
  }
  await panel.waitFor({ state: 'visible', timeout: 30000 })
}

async function ensureWorkstationMode(page) {
  const toggle = page.getByTestId('workspace-focus-toggle')
  if (!(await toggle.isVisible({ timeout: 3000 }).catch(() => false))) {
    return
  }
  const label = (await toggle.textContent().catch(() => '')) || ''
  if (label.toLowerCase().includes('focus mode')) {
    await toggle.click({ timeout: 10000 })
    await page.waitForTimeout(800)
  }
}

async function chooseWallFamily(page) {
  await page.getByText('BIM library picker').waitFor({ state: 'attached', timeout: 30000 })
  const cards = page.locator('[data-testid^="catalog-item-"]')
  await cards.first().waitFor({ state: 'attached', timeout: 30000 })
  const wallCard = cards.filter({ hasText: /wall|parede/i }).first()
  const target = (await wallCard.count()) > 0 ? wallCard : cards.first()
  await target.scrollIntoViewIfNeeded().catch(() => {})
  try {
    await target.click({ timeout: 15000 })
  } catch {
    try {
      await target.click({ timeout: 15000, force: true })
    } catch {
      await target.evaluate((node) => node.click())
    }
  }
}

async function capture(page, targetPath, entry, entries) {
  await page.evaluate(() => window.scrollTo(0, 0))
  await page.screenshot({ path: targetPath, fullPage: true })
  entries.push({
    file: relativeToRoot(targetPath),
    module: entry.module,
    description: entry.description,
    captured_state: entry.captured_state,
    captured_at: new Date().toISOString(),
    notes: entry.notes,
  })
}

function writeIndex(indexPath, entries) {
  const lines = [
    '# Sprint 92 Screenshot Index',
    '',
    '| Image filename | Module | Screen description | Captured state | Date/time | Notes |',
    '|---|---|---|---|---|---|',
  ]
  entries.forEach((entry) => {
    lines.push(`| ${entry.file} | ${entry.module} | ${entry.description} | ${entry.captured_state} | ${entry.captured_at} | ${entry.notes} |`)
  })
  fs.writeFileSync(indexPath, `${lines.join('\n')}\n`, 'utf-8')
}

async function main() {
  const options = parseArgs(process.argv.slice(2))
  ensureDir(options.screenshotDir)
  ensureDir(path.dirname(options.indexPath))
  ensureDir(path.dirname(options.reportPath))

  const browser = await chromium.launch({ headless: true })
  const page = await browser.newPage({ viewport: { width: 1600, height: 960 } })
  const consoleErrors = []
  const networkFailures = []
  const entries = []

  page.on('console', (message) => {
    if (message.type() === 'error' && !isKnownNoise(message.text())) {
      consoleErrors.push(message.text())
    }
  })
  page.on('requestfailed', (request) => {
    const failure = `${request.method()} ${request.url()} :: ${request.failure()?.errorText || 'unknown'}`
    if (!isKnownNoise(failure)) {
      networkFailures.push(failure)
    }
  })

  try {
    await page.goto(options.baseUrl, { waitUntil: 'domcontentloaded' })
    await page.getByTestId('hub-primary-action-create-project').waitFor({ timeout: 30000 })
    await capture(page, path.join(options.screenshotDir, '01_product_hub_launcher.png'), {
      module: 'Product Hub',
      description: 'Launcher and project entry surface',
      captured_state: 'hub idle with primary actions visible',
      notes: 'Use for launch-surface clarity and workstation entry analysis.',
    }, entries)

    await page.getByTestId('hub-primary-action-create-project').click({ timeout: 15000 })
    await page.getByTestId('vesta-plan-canvas').waitFor({ timeout: 30000 })
    await ensureWorkstationMode(page)
    await ensurePanelVisible(page, 'workspace-browser', 'workspace-toggle-browser')
    await ensurePanelVisible(page, 'workspace-inspector', 'workspace-toggle-inspector')

    await capture(page, path.join(options.screenshotDir, '02_vesta_workspace.png'), {
      module: 'Vesta',
      description: 'Vesta workspace with ribbon, browser, inspector and canvas',
      captured_state: 'project opened in architecture workspace',
      notes: 'Baseline workstation composition after hub entry.',
    }, entries)

    await chooseWallFamily(page)
    const wallAction = page.getByTestId('ribbon-action-parede')
    if (await wallAction.isVisible({ timeout: 5000 }).catch(() => false)) {
      await wallAction.click({ timeout: 10000 })
    }
    await capture(page, path.join(options.screenshotDir, '03_vesta_catalog_authoring.png'), {
      module: 'Vesta',
      description: 'Catalog-first authoring state in Vesta',
      captured_state: 'family selected and wall tool armed',
      notes: 'Shows catalog-first entry before geometry commit.',
    }, entries)

    await ensurePanelVisible(page, 'workspace-browser', 'workspace-toggle-browser')
    await ensurePanelVisible(page, 'workspace-inspector', 'workspace-toggle-inspector')
    await capture(page, path.join(options.screenshotDir, '04_vesta_inspector_palette.png'), {
      module: 'Vesta',
      description: 'Inspector/palette state during Vesta authoring',
      captured_state: 'authoring context with palette, browser and shell visible',
      notes: 'Focus on palette richness, standards and quick actions.',
    }, entries)

    const publishButton = page.getByTestId('vesta-publish-project')
    await publishButton.waitFor({ state: 'attached', timeout: 30000 })
    await publishButton.evaluate((node) => node.scrollIntoView({ block: 'center', behavior: 'instant' }))
    await Promise.all([
      page.waitForResponse((response) => response.request().method() === 'POST' && response.url().includes('/publish'), { timeout: 30000 }).catch(() => null),
      publishButton.evaluate((node) => node.click()),
    ])
    await page.waitForTimeout(2000)

    const moduleShots = [
      ['Vulcano', '05_vulcano_workspace.png', 'structural revision-aware workspace'],
      ['Jupiter', '06_jupiter_workspace.png', 'electrical workspace'],
      ['Netuno', '07_netuno_workspace.png', 'hydraulic workspace'],
      ['Lares', '08_lares_workspace.png', 'interiors workspace'],
      ['Saturno', '09_saturno_workspace.png', 'cost and SINAPI workspace'],
      ['Mercurio', '10_mercurio_workspace.png', 'federation and export workspace'],
      ['Flora', '11_flora_workspace.png', 'landscape workspace'],
      ['Topos', '12_topos_workspace.png', 'terrain workspace'],
      ['Naiade', '13_naiade_workspace.png', 'water systems workspace'],
      ['Apolo', '14_apolo_workspace.png', 'solar workspace'],
      ['Minerva', '15_minerva_workspace.png', 'AI review workspace'],
    ]

    for (const [label, filename, description] of moduleShots) {
      await openModule(page, label)
      await waitForText(page, label === 'Minerva' ? 'Minerva' : label, 30000).catch(() => {})
      await ensureWorkstationMode(page)
      await ensurePanelVisible(page, 'workspace-browser', 'workspace-toggle-browser')
      await ensurePanelVisible(page, 'workspace-inspector', 'workspace-toggle-inspector')
      await capture(page, path.join(options.screenshotDir, filename), {
        module: label,
        description: `${label} workspace with shared shell visible`,
        captured_state: description,
        notes: 'Use for module-by-module UI productization review.',
      }, entries)
    }

    writeIndex(options.indexPath, entries)
    const report = {
      generated_at: new Date().toISOString(),
      base_url: options.baseUrl,
      screenshot_dir: relativeToRoot(options.screenshotDir),
      index_path: relativeToRoot(options.indexPath),
      screenshots: entries,
      console_errors: consoleErrors,
      network_failures: networkFailures,
      pass: entries.length >= 15 && consoleErrors.length === 0,
    }
    fs.writeFileSync(options.reportPath, `${JSON.stringify(report, null, 2)}\n`, 'utf-8')
    process.stdout.write(`${JSON.stringify(report, null, 2)}\n`)
    process.exitCode = report.pass ? 0 : 1
  } finally {
    await page.close()
    await browser.close()
  }
}

main().catch((error) => {
  process.stderr.write(`${String(error?.stack || error)}\n`)
  process.exitCode = 1
})
