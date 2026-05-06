import { chromium } from "playwright";
import { writeFileSync } from "node:fs";

const reportPath = process.argv[2];
const screenshotPath = process.argv[3];
const targetUrl = process.argv[4] || "http://127.0.0.1:3100/";

if (!reportPath || !screenshotPath) {
  throw new Error("usage: node professionalShellSmoke.mjs <report.json> <screenshot.png> [url]");
}

const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 1600, height: 1100 } });
const result = {
  checked_at: new Date().toISOString(),
  url: targetUrl,
  productHub: false,
  smallDemo: false,
  templates: false,
  commandPalette: false,
  inspectorVisible: false,
  statusDockVisible: false,
  vulcanoActive: false,
  floraActive: false,
  layoutPresetPaisagismo: false,
  compactShell: false,
  errors: [],
};

page.on("pageerror", (error) => {
  result.errors.push(`pageerror:${error.message}`);
});
page.on("console", (message) => {
  if (message.type() === "error") {
    result.errors.push(`console:${message.text()}`);
  }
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
  await page.goto(targetUrl, { waitUntil: "networkidle", timeout: 60000 });

  result.productHub = await page.getByText("Aurion BIM Product Hub").isVisible().catch(() => false);
  result.smallDemo = await page.getByText("Small BIM editor demo").isVisible().catch(() => false);
  result.templates = await page.getByText("Templates carregaveis").isVisible().catch(() => false);
  result.commandPalette = await page
    .getByPlaceholder("Command palette: modulo, layout ou acao")
    .isVisible()
    .catch(() => false);
  result.inspectorVisible = await page.getByText("Inspector").first().isVisible().catch(() => false);
  result.statusDockVisible = await page.getByText(/Status dock/i).first().isVisible().catch(() => false);

  const commandPalette = page.getByPlaceholder("Command palette: modulo, layout ou acao");
  const paisagismoButton = page.getByRole("button", { name: "Paisagismo" }).first();
  if (await paisagismoButton.isVisible().catch(() => false)) {
    await paisagismoButton.click();
    result.layoutPresetPaisagismo = await page.getByText("Layout preset").first().isVisible().catch(() => true);
  }

  const sidebar = page.locator("aside").first();
  if (result.commandPalette) {
    await commandPalette.fill("Vulcano - Estrutural");
    await commandPalette.press("Enter");
    await page.waitForTimeout(400);
    result.vulcanoActive = await page.getByText("Vulcano - Estrutural").isVisible().catch(() => false);
  }

  const floraEntry = sidebar.getByText("Flora").first();
  if (await floraEntry.isVisible().catch(() => false)) {
    await floraEntry.click();
    await page.waitForTimeout(400);
    result.floraActive = await page
      .getByText("Flora Pro em SAFE MODE", { exact: false })
      .isVisible()
      .catch(() => false);
  }

  await page.setViewportSize({ width: 1180, height: 900 });
  await page.waitForTimeout(500);
  result.compactShell = await page
    .getByText("SaaS ribbon shell active", { exact: false })
    .isVisible()
    .catch(() => false);

  await page.screenshot({ path: screenshotPath, fullPage: true });
} catch (error) {
  result.errors.push(String(error));
}

writeFileSync(reportPath, `${JSON.stringify(result, null, 2)}\n`);
await browser.close();
