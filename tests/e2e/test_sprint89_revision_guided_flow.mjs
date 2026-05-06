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
    report: path.join(repoRoot, 'tests', 'e2e', 'artifacts', 'sprint89', 'revision_guided_flow_report.json'),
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

function isKnownConsoleNoise(message) {
  return (
    message === 'Failed to load resource: the server responded with a status of 404 (Not Found)' ||
    message.includes('/abnt/module-matrix')
  )
}

async function openModule(page, moduleName) {
  const button = page.getByRole('button', { name: new RegExp(moduleName, 'i') }).first()
  await button.waitFor({ state: 'visible', timeout: 30000 })
  await button.scrollIntoViewIfNeeded().catch(() => {})
  try {
    await button.click({ timeout: 15000 })
    return
  } catch (_error) {
    await button.click({ force: true, timeout: 15000 })
  }
}

async function main() {
  const options = parseArgs(process.argv.slice(2))
  ensureDir(options.artifactsDir)
  ensureDir(path.dirname(options.report))

  const browser = await chromium.launch({ headless: true })
  const page = await browser.newPage({ viewport: { width: 1600, height: 960 } })
  const consoleErrors = []
  const ignoredConsoleErrors = []
  const networkFailures = []
  const reached = []
  const screenshots = []

  page.on('console', (message) => {
    if (message.type() === 'error') {
      const text = message.text()
      if (isKnownConsoleNoise(text)) {
        ignoredConsoleErrors.push(text)
        return
      }
      consoleErrors.push(text)
    }
  })

  page.on('requestfailed', (request) => {
    networkFailures.push(`${request.method()} ${request.url()} :: ${request.failure()?.errorText || 'unknown'}`)
  })

  try {
    await page.goto(options.baseUrl, { waitUntil: 'domcontentloaded' })
    await page.getByTestId('hub-primary-action-create-project').waitFor({ timeout: 30000 })
    await page.getByTestId('hub-primary-action-create-project').click({ timeout: 15000 })
    await page.getByTestId('vesta-plan-canvas').waitFor({ timeout: 30000 })
    reached.push('project_created_without_revision')

    const guidedModules = [
      {
        name: 'Vulcano',
        expectedTexts: [
          'Vulcano aguarda uma revisao valida',
          'Publique uma revisao valida da arquitetura antes de rodar o precheck estrutural ou authoring revision-aware.',
        ],
        screenshot: path.join(options.artifactsDir, 'sprint89_vulcano_guided.png'),
      },
      {
        name: 'Netuno',
        expectedTexts: [
          'Netuno aguarda uma revisao valida',
          'Publique uma revisao valida da arquitetura antes de calcular ou editar a disciplina hidraulica.',
        ],
        screenshot: path.join(options.artifactsDir, 'sprint89_netuno_guided.png'),
      },
      {
        name: 'Mercurio',
        expectedTexts: ['Mercurio ainda nao encontrou revisoes publicadas'],
        screenshot: path.join(options.artifactsDir, 'sprint89_mercurio_guided.png'),
      },
    ]

    const moduleResults = []
    for (const module of guidedModules) {
      await openModule(page, module.name)
      await page
        .waitForFunction(
          (texts) => texts.every((text) => document.body.innerText.includes(text)),
          module.expectedTexts,
          { timeout: 15000 }
        )
        .catch(() => undefined)
      const bodyText = await page.locator('body').innerText()
      const matched = module.expectedTexts.every((text) => bodyText.includes(text))
      if (matched) {
        reached.push(`${module.name.toLowerCase()}_guided_state_visible`)
      }
      await page.screenshot({ path: module.screenshot, fullPage: true })
      screenshots.push(relativeToRoot(module.screenshot))
      moduleResults.push({
        module: module.name,
        expected_texts: module.expectedTexts,
        matched,
      })
    }

    const payload = {
      generated_at: new Date().toISOString(),
      base_url: options.baseUrl,
      scenario: 'sprint89_revision_guided_flow',
      pass: moduleResults.every((item) => item.matched) && !consoleErrors.length && !networkFailures.length,
      reached,
      console_errors: consoleErrors,
      ignored_console_errors: ignoredConsoleErrors,
      network_failures: networkFailures,
      module_results: moduleResults,
      screenshots,
    }

    fs.writeFileSync(options.report, `${JSON.stringify(payload, null, 2)}\n`, 'utf-8')
    process.stdout.write(`${JSON.stringify(payload, null, 2)}\n`)
    process.exitCode = payload.pass ? 0 : 1
  } finally {
    await page.close()
    await browser.close()
  }
}

main().catch((error) => {
  process.stderr.write(`${String(error?.stack || error)}\n`)
  process.exitCode = 1
})
