import { chromium } from 'playwright'
import { mkdirSync, readFileSync, writeFileSync, existsSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const frontendRoot = path.resolve(__dirname, '..')
const repoRoot = path.resolve(frontendRoot, '..')
const screenshotDir = path.resolve(repoRoot, 'docs', 'screenshots', 'sprint101_5C')
const reportDir = path.resolve(repoRoot, 'docs', 'reports')
const targetUrl = process.argv[2] || 'http://127.0.0.1:3000/'

const modules = [
  { id: 'vesta', initial: 'vesta_initial.png', action: 'vesta_action.png' },
  { id: 'lares', initial: 'lares_initial.png', action: 'lares_action.png' },
  { id: 'naiade', initial: 'naiade_initial.png', action: 'naiade_action.png' },
]

mkdirSync(screenshotDir, { recursive: true })
mkdirSync(reportDir, { recursive: true })

function contentTypeFor(filePath) {
  if (filePath.endsWith('.png')) return 'image/png'
  if (filePath.endsWith('.jpg') || filePath.endsWith('.jpeg')) return 'image/jpeg'
  if (filePath.endsWith('.webp')) return 'image/webp'
  if (filePath.endsWith('.glb')) return 'model/gltf-binary'
  if (filePath.endsWith('.json')) return 'application/json'
  return 'application/octet-stream'
}

async function installRoutes(page) {
  await page.route('**/catalog/**', async (route) => {
    const requestUrl = new URL(route.request().url())
    const relativePath = decodeURIComponent(requestUrl.pathname.replace(/^\/+/, ''))

    if (relativePath.startsWith('catalog/generated_assets/') || relativePath.startsWith('catalog/texture_sets/')) {
      const filePath = path.resolve(repoRoot, relativePath)
      if (existsSync(filePath)) {
        await route.fulfill({
          status: 200,
          contentType: contentTypeFor(filePath),
          body: readFileSync(filePath),
        })
        return
      }
    }

    if (requestUrl.pathname.startsWith('/catalog/')) {
      const upstream = `http://127.0.0.1:7081${requestUrl.pathname}${requestUrl.search}`
      const response = await route.fetch({ url: upstream, timeout: 45000 })
      await route.fulfill({ response })
      return
    }

    await route.continue()
  })
}

async function preparePage(browser, moduleId) {
  const page = await browser.newPage({ viewport: { width: 1600, height: 1100 }, deviceScaleFactor: 1 })

  page.on('console', (message) => {
    if (message.type() === 'error') {
      console.log(`[${moduleId}] console error: ${message.text().slice(0, 220)}`)
    }
  })

  await installRoutes(page)
  await page.addInitScript(() => {
    window.__AURION_RUNTIME_CONFIG__ = {
      ...(window.__AURION_RUNTIME_CONFIG__ || {}),
      apiBaseUrl: '/__api',
      runtimeMode: 'browser',
    }
    window.localStorage.setItem(
      'aurion_onboarding_state_v1',
      JSON.stringify({
        firstRun: false,
        currentStep: 'open_editor',
        completed: true,
      })
    )
    window.localStorage.removeItem('aurion.catalog.experience.v1')
    window.sessionStorage.clear()
  })

  return page
}

async function visibleText(page) {
  return ((await page.locator('body').innerText().catch(() => '')) || '').replace(/\s+/g, ' ').trim()
}

async function ensureCatalogVisible(page) {
  const browserToggle = page.getByTestId('minimal-toggle-browser')
  const minimalBrowser = page.getByTestId('minimal-catalog-browser')
  if (await minimalBrowser.isVisible().catch(() => false)) {
    return
  }
  if (await browserToggle.isVisible().catch(() => false)) {
    await browserToggle.click({ force: true })
  }
  await minimalBrowser.waitFor({ state: 'visible', timeout: 30000 }).catch(() => undefined)
}

async function selectRealCatalogItem(page) {
  const allCards = page.locator('[data-testid^="catalog-item-"]')
  await allCards.first().waitFor({ state: 'visible', timeout: 30000 })

  const cardCount = await allCards.count()
  for (let index = 0; index < cardCount; index += 1) {
    const candidate = allCards.nth(index)
    const cardText = ((await candidate.innerText().catch(() => '')) || '').toLowerCase()
    if (cardText.includes('real') && !cardText.includes('placeholder')) {
      await candidate.click({ force: true })
      return index
    }
  }

  await allCards.first().click({ force: true })
  return 0
}

async function captureModule(browser, moduleConfig) {
  const page = await preparePage(browser, moduleConfig.id)
  const moduleUrl = `${targetUrl.replace(/\/$/, '')}/?module=${moduleConfig.id}`
  const initialPath = path.join(screenshotDir, moduleConfig.initial)
  const actionPath = path.join(screenshotDir, moduleConfig.action)

  const result = {
    module: moduleConfig.id,
    url: moduleUrl,
    initial: initialPath,
    action: actionPath,
    initialHeroVisible: false,
    initialVisibleButtonCount: 0,
    initialHudVisible: false,
    initialCatalogVisible: false,
    actionCatalogVisible: false,
    actionCatalogItemCount: 0,
    actionSelectedItemVisible: false,
    actionRealItemVisible: false,
    actionCanvasVisible: false,
    bodyTextSample: '',
  }

  await page.goto(moduleUrl, { waitUntil: 'domcontentloaded', timeout: 90000 })
  await page.waitForLoadState('networkidle', { timeout: 90000 }).catch(() => undefined)
  await page.getByTestId('clarity-hero-action').waitFor({ state: 'visible', timeout: 90000 })
  await page.waitForTimeout(1200)

  const initialText = await visibleText(page)
  result.initialHeroVisible = await page.getByTestId('clarity-hero-action').isVisible().catch(() => false)
  result.initialVisibleButtonCount = await page.locator('button:visible').count().catch(() => 0)
  result.initialHudVisible = /Workspace HUD|Canvas HUD|Pronto para desenhar|Clique para iniciar a parede/i.test(initialText)
  result.initialCatalogVisible = /Catalogo real|Biblioteca|Preparar|Inserir/i.test(initialText)
  await page.screenshot({ path: initialPath, fullPage: false })

  await page.getByTestId('clarity-hero-action').click({ force: true })
  await ensureCatalogVisible(page)
  await page.waitForTimeout(1200)
  const selectedIndex = await selectRealCatalogItem(page)
  await page.waitForTimeout(1600)

  const actionText = await visibleText(page)
  result.actionCatalogVisible = /Catalogo real|Biblioteca/i.test(actionText)
  result.actionCatalogItemCount = await page.locator('[data-testid^="catalog-item-"]').count().catch(() => 0)
  result.actionSelectedItemVisible = /Ativo|Catalogo armado|INFO armado|ativo/i.test(actionText)
  result.actionRealItemVisible = /\breal\b/i.test(actionText)
  result.actionCanvasVisible = /canvas|Vista|3D|Floor Plan|Desenhe|Piscina|Movel|parede/i.test(actionText)
  result.bodyTextSample = `${actionText.slice(0, 2400)} | selected_index=${selectedIndex}`
  await page.screenshot({ path: actionPath, fullPage: false })

  await page.close()
  return result
}

const browser = await chromium.launch({ headless: true })
const results = []

try {
  for (const moduleConfig of modules) {
    results.push(await captureModule(browser, moduleConfig))
  }
} finally {
  await browser.close()
}

const report = {
  generatedAt: new Date().toISOString(),
  targetUrl,
  catalogSource: 'http://127.0.0.1:7081/catalog/marketplace with local generated asset previews routed from ./catalog',
  results,
}

writeFileSync(path.join(reportDir, 'sprint101_5C_capture_report.json'), `${JSON.stringify(report, null, 2)}\n`)

const failed = results.filter(
  (result) =>
    !result.initialHeroVisible ||
    result.initialHudVisible ||
    result.initialCatalogVisible ||
    !result.actionCatalogVisible ||
    result.actionCatalogItemCount <= 0 ||
    !result.actionSelectedItemVisible ||
    !result.actionRealItemVisible ||
    !result.actionCanvasVisible
)

if (failed.length) {
  process.exitCode = 1
}
