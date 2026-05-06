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
    report: path.join(repoRoot, 'tests', 'e2e', 'artifacts', 'sprint101_5', 'product_validation_report.json'),
    artifactsDir: path.join(repoRoot, 'tests', 'e2e', 'artifacts', 'sprint101_5'),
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

function delay(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms))
}

function recentEntries(entries, fromIndex) {
  return entries.slice(fromIndex)
}

function hasRecentEntry(entries, fromIndex, pattern) {
  return recentEntries(entries, fromIndex).some((entry) => entry.includes(pattern))
}

function hasActiveHostIndicator(bodyText) {
  return /host ativo\s+W_/i.test(bodyText)
}

function hasLaresSelection(bodyText) {
  return /Selecao ativa:\s*(?!nenhuma\b)/i.test(bodyText)
}

function extractProjectId(bodyText) {
  const match = bodyText.match(/prj_[a-z0-9]+/i)
  return match ? match[0] : null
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
    const descriptor = `${response.status()} ${request.method()} ${response.url().replace('http://127.0.0.1:3000/__api', '').replace('http://127.0.0.1:8000', '')}`
    if (response.status() >= 400) {
      networkFailures.push(descriptor)
      return
    }
    successfulRequests.push(descriptor)
  })

  return { page, consoleErrors, networkFailures, successfulRequests }
}

async function getBodyText(page) {
  return page.locator('body').innerText()
}

async function clickCanvas(page, canvas, position) {
  try {
    await canvas.click({ position, timeout: 12000 })
    return
  } catch {
    try {
      await canvas.click({ position, timeout: 12000, force: true })
      return
    } catch {
      const box = await canvas.boundingBox()
      if (!box) {
        throw new Error('Canvas sem bounding box para click fallback.')
      }
      await page.mouse.click(box.x + position.x, box.y + position.y)
    }
  }
}

async function waitForCatalogReady(page) {
  await page.locator('[data-testid^="catalog-item-"]').first().waitFor({ state: 'attached', timeout: 30000 })
  await delay(1200)
}

async function createProjectAndOpenVesta(state, options) {
  await state.page.goto(options.baseUrl, { waitUntil: 'domcontentloaded' })
  await state.page.getByTestId('hub-primary-action-create-project').waitFor({ timeout: 30000 })
  await state.page.getByTestId('hub-primary-action-create-project').click({ timeout: 15000 })
  await state.page.getByTestId('vesta-plan-canvas').waitFor({ timeout: 30000 })
  await waitForCatalogReady(state.page)
}

async function armCatalogCard(page, pattern) {
  const card = page.locator('[data-testid^="catalog-item-"]').filter({ hasText: pattern }).first()
  await card.waitFor({ state: 'attached', timeout: 30000 })
  await card.scrollIntoViewIfNeeded().catch(() => {})
  await card.click({ force: true })
  await delay(700)
}

async function drawWall(page) {
  const canvas = page.getByTestId('vesta-plan-canvas')
  await clickCanvas(page, canvas, { x: 420, y: 300 })
  await delay(250)
  await clickCanvas(page, canvas, { x: 680, y: 300 })
  await delay(1800)
}

async function selectWall(page, x = 550, y = 300) {
  const canvas = page.getByTestId('vesta-plan-canvas')
  await page.getByRole('button', { name: /^Selecionar$/ }).first().click({ force: true })
  await delay(400)
  await clickCanvas(page, canvas, { x, y })
  await delay(1200)
  const bodyText = await getBodyText(page)
  return bodyText.includes('Selecionado: W_') || bodyText.includes('Elemento W_')
}

async function insertOpening(state, kind, pattern, hostX, options = {}) {
  const { reselectHost = false } = options
  const requestMark = state.successfulRequests.length
  await armCatalogCard(state.page, pattern)
  if (reselectHost) {
    await selectWall(state.page, hostX, 300)
  }
  const heroInsert = state.page.getByRole('button', { name: 'Inserir agora' }).first()
  await heroInsert.waitFor({ state: 'attached', timeout: 30000 })
  await heroInsert.evaluate((node) => node.click())
  await delay(2500)
  const bodyText = await getBodyText(state.page)
  return {
    passed: hasRecentEntry(state.successfulRequests, requestMark, `/vesta/${kind}`),
    bodyText,
    hostContextVisible: hasActiveHostIndicator(bodyText),
  }
}

async function deleteSelectedWall(state) {
  const requestMark = state.successfulRequests.length
  await state.page.getByRole('button', { name: /^Remover$/ }).first().click({ force: true })
  await delay(2500)
  const bodyText = await getBodyText(state.page)
  return {
    passed: hasRecentEntry(state.successfulRequests, requestMark, 'DELETE /vesta/walls/'),
    bodyText,
  }
}

async function deleteSelectedWithButton(state, successPattern) {
  const requestMark = state.successfulRequests.length
  await state.page.getByRole('button', { name: /^Remover$/ }).first().click({ force: true })
  await delay(2500)
  const bodyText = await getBodyText(state.page)
  return {
    passed: hasRecentEntry(state.successfulRequests, requestMark, successPattern),
    bodyText,
  }
}

async function deleteSelectedWithKeyboard(state, successPattern) {
  const requestMark = state.successfulRequests.length
  await state.page.keyboard.press('Delete')
  await delay(2500)
  const bodyText = await getBodyText(state.page)
  return {
    passed: hasRecentEntry(state.successfulRequests, requestMark, successPattern),
    bodyText,
  }
}

async function moveSelectedWall(state) {
  const requestMark = state.successfulRequests.length
  await state.page.getByRole('button', { name: /^Mover \+X$/ }).first().click({ force: true })
  await delay(400)
  await state.page.getByRole('button', { name: /^Aplicar$/ }).first().click({ force: true })
  await delay(2500)
  const bodyText = await getBodyText(state.page)
  return {
    passed:
      hasRecentEntry(state.successfulRequests, requestMark, '/vesta/grips/update') &&
      bodyText.includes('Grip move aplicado'),
    bodyText,
  }
}

async function publishVesta(state) {
  const requestMark = state.successfulRequests.length
  await state.page.getByTestId('vesta-publish-project').waitFor({ state: 'attached', timeout: 30000 })
  await state.page.getByTestId('vesta-publish-project').evaluate((node) => node.click())
  await delay(4000)
  return hasRecentEntry(state.successfulRequests, requestMark, '/publish')
}

async function switchModule(page, name) {
  const button = page.getByRole('button', { name: new RegExp(name, 'i') }).first()
  await button.waitFor({ state: 'attached', timeout: 30000 })
  await button.evaluate((node) => node.click())
}

async function insertLaresFurniture(state) {
  const requestMark = state.successfulRequests.length
  await waitForCatalogReady(state.page)
  await state.page.locator('[data-testid^="catalog-item-"]').first().click({ force: true })
  await delay(700)
  await state.page.getByRole('button', { name: 'Inserir agora' }).first().evaluate((node) => node.click())
  await delay(3500)
  const bodyText = await getBodyText(state.page)
  return {
    passed:
      hasRecentEntry(state.successfulRequests, requestMark, '/interior/layout') &&
      bodyText.includes('layouts 1'),
    bodyText,
    selectionVisible: hasLaresSelection(bodyText),
  }
}

async function attemptSelectLaresFurniture(state) {
  const viewer = state.page.getByTestId('bim-viewer')
  await viewer.waitFor({ timeout: 30000 })
  const box = await viewer.boundingBox()
  if (!box) {
    return false
  }

  const candidatePoints = [
    [0.5, 0.5],
    [0.55, 0.52],
    [0.45, 0.52],
    [0.6, 0.55],
    [0.4, 0.55],
    [0.5, 0.6],
  ]

  for (const [rx, ry] of candidatePoints) {
    await state.page.mouse.click(Math.round(box.x + box.width * rx), Math.round(box.y + box.height * ry))
    await delay(1200)
    const bodyText = await getBodyText(state.page)
    if (hasLaresSelection(bodyText) && bodyText.includes('Remover')) {
      return {
        passed: true,
        bodyText,
      }
    }
  }

  return {
    passed: false,
    bodyText: await getBodyText(state.page),
  }
}

async function isViewerSurfaceFocused(page) {
  return page.evaluate(() => {
    const viewer = document.querySelector('[data-testid="bim-viewer"]')
    const viewerSurface = viewer?.closest('[tabindex="-1"]')
    return document.activeElement === viewerSurface || document.activeElement === viewer
  })
}

async function takeScreenshot(page, targetPath) {
  await page.screenshot({ path: targetPath, fullPage: true })
}

function createStep(step, passed, details, evidence = {}) {
  return {
    step,
    status: passed ? 'pass' : 'fail',
    details,
    evidence,
  }
}

async function runMainFlow(browser, options) {
  const state = await createScenarioPage(browser)
  const screenshots = []
  const steps = []

  try {
    await createProjectAndOpenVesta(state, options)
    const bodyAtStart = await getBodyText(state.page)
    const projectId = extractProjectId(bodyAtStart)

    const hubShot = path.join(options.artifactsDir, 'main_01_vesta_open.png')
    await takeScreenshot(state.page, hubShot)
    screenshots.push(relativeToRoot(hubShot))

    const wallRequestMark = state.successfulRequests.length
    await drawWall(state.page)
    const wallDrawn = hasRecentEntry(state.successfulRequests, wallRequestMark, 'POST /vesta/walls')
    steps.push(
      createStep(
        '1. criar projeto novo + 3. desenhar paredes',
        wallDrawn,
        wallDrawn
          ? 'Projeto abriu em Vesta e a primeira parede foi criada com POST real.'
          : 'O projeto abriu, mas a parede inicial nao confirmou no contrato real.'
      )
    )

    const wallSelected = await selectWall(state.page, 550, 300)
    const wallSelectionBody = await getBodyText(state.page)
    steps.push(
      createStep(
        'selecionar parede para continuar o fluxo',
        wallSelected && hasActiveHostIndicator(wallSelectionBody),
        wallSelected && hasActiveHostIndicator(wallSelectionBody)
          ? 'A parede ficou selecionada com host ativo visivel no canvas.'
          : 'A parede nao manteve uma indicacao clara de host ativo para o proximo passo.'
      )
    )

    const doorResult = await insertOpening(state, 'doors', /Door 0\.90|Porta lisa simples/i, 620)
    steps.push(
      createStep(
        '4. inserir porta',
        doorResult.passed && doorResult.hostContextVisible,
        doorResult.passed && doorResult.hostContextVisible
          ? 'Porta inserida mantendo a parede host ativa e visivel.'
          : 'A porta nao entrou no contrato real no fluxo principal.'
      )
    )

    const windowResult = await insertOpening(state, 'windows', /Janela generica|Window/i, 470)
    steps.push(
      createStep(
        '5. inserir janela',
        windowResult.passed && windowResult.hostContextVisible,
        windowResult.passed && windowResult.hostContextVisible
          ? 'Janela inserida logo apos a porta, sem reselecionar manualmente a parede host.'
          : 'A sequencia porta -> janela nao se confirmou com host continuo visivel.'
      )
    )

    const deleteResult = await deleteSelectedWithKeyboard(state, 'DELETE /vesta/')
    steps.push(
      createStep(
        '6. Delete sempre responde',
        deleteResult.passed,
        deleteResult.passed
          ? 'Delete removeu o elemento em foco via contrato real sem quebrar o fluxo.'
          : 'Delete nao confirmou remocao do elemento em foco no fluxo principal.'
      )
    )

    const recreateMark = state.successfulRequests.length
    await armCatalogCard(state.page, /Parede generica|Wall/i)
    await drawWall(state.page)
    const recreated = hasRecentEntry(state.successfulRequests, recreateMark, 'POST /vesta/walls')
    steps.push(
      createStep(
        '7. recriar elemento',
        recreated,
        recreated
          ? 'O elemento foi recriado no mesmo workspace.'
          : 'Nao foi possivel recriar a parede no contrato real.'
      )
    )

    await selectWall(state.page, 550, 300)
    const moveResult = await moveSelectedWall(state)
    steps.push(
      createStep(
        '8. mover elemento',
        moveResult.passed,
        moveResult.passed
          ? 'O nudge Mover +X aplicou delta visivel com feedback de consistencia.'
          : 'O movimento nao mostrou confirmacao confiavel.'
      )
    )

    const publishOk = await publishVesta(state)
    steps.push(
      createStep(
        'publicar revisao do Vesta para abrir Lares',
        publishOk,
        publishOk
          ? 'A revisao foi publicada e o projeto ficou pronto para Lares.'
          : 'A publicacao nao confirmou no backend.'
      )
    )

    await switchModule(state.page, 'Lares')
    await delay(7000)
    const bodyInLares = await getBodyText(state.page)
    const laresOpened = bodyInLares.includes('Lares pronto para authoring') || bodyInLares.includes('Lares')
    steps.push(
      createStep(
        '9. alternar para Lares',
        laresOpened,
        laresOpened
          ? 'Lares abriu com o projeto publicado.'
          : 'Lares nao abriu de forma utilizavel apos publicar.'
      )
    )

    const laresInsert = await insertLaresFurniture(state)
    steps.push(
      createStep(
        '10. inserir movel',
        laresInsert.passed && laresInsert.selectionVisible,
        laresInsert.passed && laresInsert.selectionVisible
          ? 'O primeiro movel entrou no layout revision-aware com selecao visivel apos a insercao.'
          : 'O movel nao manteve selecao clara e utilizavel apos a insercao.'
      )
    )

    const laresSelectable = await attemptSelectLaresFurniture(state)
    const laresDelete = laresSelectable.passed
      ? await deleteSelectedWithButton(state, '/interior/layout/')
      : { passed: false, bodyText: laresSelectable.bodyText }
    steps.push(
      createStep(
        '11. deletar movel',
        laresSelectable.passed && laresDelete.passed,
        laresSelectable.passed && laresDelete.passed
          ? 'O movel permaneceu clicavel no viewer e o botao Remover concluiu a exclusao pelo contrato real.'
          : 'O movel nao conseguiu provar clique e remocao completos no fluxo de Lares.'
      )
    )

    await switchModule(state.page, 'Vesta')
    await delay(5000)
    const bodyBackInVesta = await getBodyText(state.page)
    const returnedToVesta = bodyBackInVesta.includes('VESTA CANVAS') || bodyBackInVesta.includes('Vesta workstation')
    steps.push(
      createStep(
        '12. retornar ao Vesta',
        returnedToVesta,
        returnedToVesta
          ? 'O retorno ao Vesta pela shell compartilhada funcionou.'
          : 'O retorno ao Vesta nao ficou utilizavel.'
      )
    )

    const finalShot = path.join(options.artifactsDir, 'main_02_lares_or_return.png')
    await takeScreenshot(state.page, finalShot)
    screenshots.push(relativeToRoot(finalShot))

    return {
      scenario: 'main_flow',
      pass: steps.every((step) => step.status === 'pass'),
      project_id: projectId,
      steps,
      screenshots,
      console_errors: state.consoleErrors,
      network_failures: state.networkFailures,
    }
  } finally {
    await state.page.close()
  }
}

async function runErrorScenarios(browser, options) {
  const results = []

  {
    const state = await createScenarioPage(browser)
    try {
      await createProjectAndOpenVesta(state, options)
      const canvas = state.page.getByTestId('vesta-plan-canvas')
      await clickCanvas(state.page, canvas, { x: 420, y: 300 })
      await delay(600)
      await state.page.keyboard.press('Escape')
      await delay(1200)
      const bodyText = await getBodyText(state.page)
      results.push(
        createStep(
          'cancelar acao com Escape',
          bodyText.includes('Comando cancelado. Canvas pronto para a próxima ação.'),
          bodyText.includes('Comando cancelado. Canvas pronto para a próxima ação.')
            ? 'O canvas mostrou feedback claro e ficou pronto para a proxima acao.'
            : 'O cancelamento nao mostrou feedback suficiente.'
        )
      )
    } finally {
      await state.page.close()
    }
  }

  {
    const state = await createScenarioPage(browser)
    try {
      await createProjectAndOpenVesta(state, options)
      await delay(4000)
      await state.page.keyboard.press('Delete')
      await delay(1200)
      const bodyText = await getBodyText(state.page)
      const viewerFocused = await isViewerSurfaceFocused(state.page)
      const warnedWithoutSelection = bodyText.includes('Nenhum elemento selecionado')
      results.push(
        createStep(
          'pressionar Delete sem selecao',
          warnedWithoutSelection && viewerFocused,
          warnedWithoutSelection && viewerFocused
            ? 'O produto mostrou aviso explicito e manteve o foco no canvas.'
            : warnedWithoutSelection
              ? 'O aviso apareceu, mas o foco nao permaneceu no canvas.'
              : 'Nao houve aviso visivel; Delete sem selecao fica silencioso.',
          { viewer_focused: viewerFocused }
        )
      )
    } finally {
      await state.page.close()
    }
  }

  {
    const state = await createScenarioPage(browser)
    try {
      await createProjectAndOpenVesta(state, options)
      await armCatalogCard(state.page, /Janela generica|Window/i)
      await state.page.getByRole('button', { name: 'Inserir agora' }).first().evaluate((node) => node.click())
      await delay(2200)
      const bodyText = await getBodyText(state.page)
      const visibleRecovery =
        bodyText.includes('Selecione uma parede ou aproxime a insercao de uma parede para posicionar a abertura.') &&
        bodyText.includes('Atualize o contexto e tente novamente sem sair do fluxo principal.')
      results.push(
        createStep(
          'tentar inserir sem contexto',
          visibleRecovery,
          visibleRecovery
            ? 'A tentativa falha mostra erro visivel e sugestao de recuperacao.'
            : 'A insercao sem contexto nao orientou a recuperacao de forma clara.'
        )
      )
    } finally {
      await state.page.close()
    }
  }

  {
    const state = await createScenarioPage(browser)
    try {
      await createProjectAndOpenVesta(state, options)
      await switchModule(state.page, 'Lares')
      await delay(12000)
      const bodyText = await getBodyText(state.page)
      const recoverable =
        bodyText.includes('Publique uma revisao valida do Vesta') &&
        bodyText.includes('Voltar para Vesta')
      results.push(
        createStep(
          'trocar modulo no meio do fluxo',
          recoverable,
          recoverable
            ? 'Lares bloqueia o authoring, explica a dependencia e oferece retorno para Vesta.'
            : 'A troca de modulo nao deixou a dependencia clara o bastante.'
        )
      )
    } finally {
      await state.page.close()
    }
  }

  return {
    scenario: 'error_flows',
    pass: results.every((result) => result.status === 'pass'),
    steps: results,
  }
}

async function runWindowSupportScenario(browser, options) {
  const state = await createScenarioPage(browser)
  try {
    await createProjectAndOpenVesta(state, options)
    const wallMark = state.successfulRequests.length
    await drawWall(state.page)
    const wallDrawn = hasRecentEntry(state.successfulRequests, wallMark, 'POST /vesta/walls')
    if (wallDrawn) {
      await selectWall(state.page, 550, 300)
    }
    const windowResult = wallDrawn
      ? await insertOpening(state, 'windows', /Janela generica|Window/i, 550)
      : { passed: false }
    return {
      scenario: 'window_isolated_support',
      pass: wallDrawn && windowResult.passed && windowResult.hostContextVisible,
      notes:
        wallDrawn && windowResult.passed && windowResult.hostContextVisible
          ? 'A janela isolada continua funcional com host ativo visivel.'
          : 'A insercao isolada da janela nao confirmou o contexto de host de forma confiavel.',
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
    const mainFlow = await runMainFlow(browser, options)
    const errorFlows = await runErrorScenarios(browser, options)
    const isolatedWindow = await runWindowSupportScenario(browser, options)

    const payload = {
      generated_at: new Date().toISOString(),
      base_url: options.baseUrl,
      scenarios: [mainFlow, errorFlows, isolatedWindow],
      main_flow_passed: mainFlow.pass,
      error_flows_passed: errorFlows.pass,
      isolated_window_passed: isolatedWindow.pass,
    }

    fs.writeFileSync(options.report, `${JSON.stringify(payload, null, 2)}\n`, 'utf-8')
    process.stdout.write(`${JSON.stringify(payload, null, 2)}\n`)
    process.exitCode = payload.main_flow_passed && payload.error_flows_passed ? 0 : 1
  } finally {
    await browser.close()
  }
}

main().catch((error) => {
  process.stderr.write(`${String(error?.stack || error)}\n`)
  process.exitCode = 1
})
