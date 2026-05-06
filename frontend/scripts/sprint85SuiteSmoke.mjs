import { chromium } from "playwright";
import { writeFileSync } from "node:fs";

const reportPath = process.argv[2];
const screenshotPath = process.argv[3];
const targetUrl = process.argv[4] || "http://127.0.0.1:3000/?panel=hub";

if (!reportPath || !screenshotPath) {
  throw new Error(
    "usage: node sprint85SuiteSmoke.mjs <report.json> <screenshot.png> [url]"
  );
}

async function safeVisible(locator) {
  return locator.isVisible().catch(() => false);
}

async function safeClick(locator) {
  try {
    await locator.click({ force: true, timeout: 15000 });
    return true;
  } catch {
    return false;
  }
}

async function captureBody(page) {
  return ((await page.locator("body").innerText().catch(() => "")) || "").slice(0, 2000);
}

async function clickFirstAvailable(locators) {
  for (const locator of locators) {
    if (await safeClick(locator)) {
      return true;
    }
  }
  return false;
}

const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 1600, height: 1100 } });
const result = {
  checked_at: new Date().toISOString(),
  url: targetUrl,
  hubVisible: false,
  vestaOpened: false,
  catalogVisible: false,
  familyBrowserVisible: false,
  standardsVisibleInCatalog: false,
  wallCreatedOrLoaded: false,
  inspectorVisible: false,
  inspectorMetadataVisible: false,
  inspectorParametricEditable: false,
  technicalModuleOpened: false,
  technicalCatalogWorkflowVisible: false,
  bodyTextSample: "",
  errors: [],
  requestFailures: [],
};

page.on("pageerror", (error) => {
  result.errors.push(`pageerror:${error.message}`);
});
page.on("console", (message) => {
  if (message.type() === "error") {
    result.errors.push(`console:${message.text()}`);
  }
});
page.on("requestfailed", (request) => {
  result.requestFailures.push(
    `${request.method()} ${request.url()} ${request.failure()?.errorText || "unknown"}`
  );
});

try {
  await page.addInitScript(() => {
    window.localStorage.setItem(
      "aurion_onboarding_state_v1",
      JSON.stringify({
        firstRun: false,
        currentStep: "open_editor",
        completed: true,
      })
    );
  });

  await page.goto(targetUrl, { waitUntil: "networkidle", timeout: 90000 });
  await page.waitForTimeout(2500);

  result.hubVisible = await safeVisible(page.getByText("Aurion BIM Product Hub"));

  const vestaEntryButton =
    page.locator('[data-testid="discipline-card-vesta"] button').first();
  const fallbackOpenButton = page.getByRole("button", { name: /Abrir no Vesta|Novo Projeto/i }).first();
  if (!(await safeClick(vestaEntryButton))) {
    await safeClick(fallbackOpenButton);
  }

  await page.waitForTimeout(5000);
  result.vestaOpened =
    (await safeVisible(page.getByText(/Fluxo arquitetonico minimo/i))) ||
    (await safeVisible(page.getByText(/Vesta/i).first()));
  const canvas = page.locator('svg[viewBox="0 0 1080 720"]').first();
  if (await safeVisible(canvas)) {
    await canvas.evaluate((element, point) => {
      const rect = element.getBoundingClientRect();
      element.dispatchEvent(
        new MouseEvent("click", {
          bubbles: true,
          clientX: rect.left + point.x,
          clientY: rect.top + point.y,
        })
      );
    }, { x: 160, y: 330 });
    await page.waitForTimeout(250);
    await canvas.evaluate((element, point) => {
      const rect = element.getBoundingClientRect();
      element.dispatchEvent(
        new MouseEvent("click", {
          bubbles: true,
          clientX: rect.left + point.x,
          clientY: rect.top + point.y,
        })
      );
    }, { x: 360, y: 330 });
    await page.waitForTimeout(1800);
    result.wallCreatedOrLoaded = /1 parede\(s\)|parede criada/i.test(await captureBody(page));
    await canvas.evaluate((element, point) => {
      const rect = element.getBoundingClientRect();
      element.dispatchEvent(
        new MouseEvent("click", {
          bubbles: true,
          clientX: rect.left + point.x,
          clientY: rect.top + point.y,
        })
      );
    }, { x: 260, y: 330 });
    await page.waitForTimeout(1200);
  }

  result.inspectorVisible =
    (await safeVisible(page.getByText("Properties Inspector"))) ||
    (await safeVisible(page.locator('[data-testid="viewer-element-inspector"]')));
  result.inspectorMetadataVisible =
    (await safeVisible(page.getByText("Identidade BIM"))) ||
    (await safeVisible(page.getByText("Classificacao tecnica")));

  const wallLengthInput = page.locator('[data-testid="inspector-param-wall-length"]').first();
  if (await safeVisible(wallLengthInput)) {
    await wallLengthInput.fill("6");
    await page.waitForTimeout(900);
    result.inspectorParametricEditable = (await wallLengthInput.inputValue().catch(() => "")) === "6";
  }

  await clickFirstAvailable([
    page.getByRole("button", { name: /^Jupiter$/i }).first(),
    page.locator("button").filter({ hasText: /^Jupiter$/i }).first(),
    page.getByText(/^Jupiter$/i).first(),
  ]);
  await page.waitForTimeout(2600);

  result.technicalModuleOpened =
    (await safeVisible(page.getByText(/Jupiter/i).first())) &&
    ((await safeVisible(page.getByText(/Fluxo eletr/i).first())) ||
      (await safeVisible(page.getByText(/Eletrico e SPDA/i).first())));
  result.catalogVisible = await safeVisible(page.getByPlaceholder("Buscar item do catalogo"));
  result.familyBrowserVisible =
    (await safeVisible(page.getByText("Family Browser"))) ||
    (await safeVisible(page.getByText("Quick Presets")));
  result.standardsVisibleInCatalog = /SINAPI|IFC|ABNT/.test(await captureBody(page));
  result.technicalCatalogWorkflowVisible =
    (await safeVisible(page.getByText("Catalogo visivel no workflow"))) ||
    (await safeVisible(page.getByText("Family Browser")));

  result.bodyTextSample = await captureBody(page);
  await page.screenshot({ path: screenshotPath, fullPage: false });
} catch (error) {
  result.errors.push(String(error));
}

writeFileSync(reportPath, `${JSON.stringify(result, null, 2)}\n`);
await browser.close();
