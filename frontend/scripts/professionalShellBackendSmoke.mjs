import { chromium } from "playwright";
import { writeFileSync } from "node:fs";

const reportPath = process.argv[2];
const screenshotPath = process.argv[3];
const targetUrl = process.argv[4] || "http://127.0.0.1:3100/";

if (!reportPath || !screenshotPath) {
  throw new Error(
    "usage: node professionalShellBackendSmoke.mjs <report.json> <screenshot.png> [url]"
  );
}

const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 1600, height: 1100 } });
const result = {
  checked_at: new Date().toISOString(),
  url: targetUrl,
  productHub: false,
  smallDemo: false,
  templates: false,
  outdoorShowcase: false,
  commandPalette: false,
  inspectorVisible: false,
  statusDockVisible: false,
  catalogPanelVisible: false,
  floraActive: false,
  naiadeActive: false,
  stadiumActive: false,
  vestaBridgeWorking: false,
  seedImported: false,
  compactShell: false,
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

async function clickModule(moduleName) {
  const button = page.getByRole("button", { name: new RegExp(`^${moduleName}\\b`, "i") }).first();
  await button.click({ force: true });
  await page.waitForTimeout(800);
}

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

  result.productHub = await page.getByText("Aurion BIM Product Hub").isVisible().catch(() => false);
  result.smallDemo = await page.getByText("Small BIM editor demo").isVisible().catch(() => false);
  result.templates = await page.getByText("Templates carregaveis").isVisible().catch(() => false);
  result.outdoorShowcase = await page
    .getByText("Showcase outdoor e templates reais")
    .isVisible()
    .catch(() => false);
  result.commandPalette = await page
    .getByPlaceholder("Command palette: modulo, layout ou acao")
    .isVisible()
    .catch(() => false);
  result.inspectorVisible = await page.getByText("Inspector").first().isVisible().catch(() => false);
  result.statusDockVisible = await page.getByText(/Status dock/i).first().isVisible().catch(() => false);

  const paisagismoButton = page.getByRole("button", { name: "Paisagismo" }).first();
  if (await paisagismoButton.isVisible().catch(() => false)) {
    await paisagismoButton.click();
    await page.waitForTimeout(400);
  }

  await clickModule("Flora");
  result.floraActive = await page
    .getByText("Flora Pro em SAFE MODE", { exact: false })
    .isVisible()
    .catch(() => false);
  result.catalogPanelVisible = await page
    .getByPlaceholder("Buscar item do catalogo")
    .isVisible()
    .catch(() => false);

  await clickModule("Naiade");
  result.naiadeActive = await page
    .getByText("Outdoor schema Naiade", { exact: false })
    .isVisible()
    .catch(() => false);

  await clickModule("Stadium");
  result.stadiumActive = await page
    .getByText("Outdoor schema Stadium", { exact: false })
    .isVisible()
    .catch(() => false);

  await clickModule("Projetos");
  const openVestaButton = page
    .getByRole("button", { name: /Abrir no Vesta/i })
    .first();
  await openVestaButton.click({ force: true });
  await page.waitForTimeout(800);

  result.vestaBridgeWorking = await page
    .getByText("Product seeds", { exact: false })
    .isVisible()
    .catch(() => false);

  const importSeedButton = page.getByRole("button", { name: /Importar seed pendente/i }).first();
  if (await importSeedButton.isVisible().catch(() => false)) {
    await importSeedButton.click({ force: true });
    await page.waitForTimeout(2500);
    result.seedImported = await page
      .getByText(/importado como seed real do Vesta/i)
      .isVisible()
      .catch(() => false);
  }

  await page.setViewportSize({ width: 1180, height: 900 });
  await page.waitForTimeout(500);
  result.compactShell = await page
    .getByText("SaaS ribbon shell active", { exact: false })
    .isVisible()
    .catch(() => false);

  await page.screenshot({ path: screenshotPath, fullPage: false });
} catch (error) {
  result.errors.push(String(error));
}

writeFileSync(reportPath, `${JSON.stringify(result, null, 2)}\n`);
await browser.close();
