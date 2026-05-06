import { chromium } from "playwright";
import { writeFileSync } from "node:fs";

const reportPath = process.argv[2];
const screenshotPath = process.argv[3];
const targetUrl = process.argv[4] || "http://127.0.0.1:3100/";

if (!reportPath || !screenshotPath) {
  throw new Error(
    "usage: node vestaEntrySmoke.mjs <report.json> <screenshot.png> [url]"
  );
}

const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 1600, height: 1100 } });
const result = {
  checked_at: new Date().toISOString(),
  url: targetUrl,
  projectCreated: false,
  redirectedToVesta: false,
  canvasVisible: false,
  wallToolActive: false,
  wallDrawn: false,
  bodyTextSample: "",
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

  await page.goto(targetUrl, { waitUntil: "networkidle", timeout: 90000 });
  await page.waitForTimeout(3000);
  result.bodyTextSample = ((await page.locator("body").innerText().catch(() => "")) || "").slice(0, 1200);

  const newProjectButton = page.locator("button").filter({ hasText: /Novo Projeto/i }).first();
  await newProjectButton.click({ force: true });
  result.projectCreated = true;

  await page.waitForTimeout(1200);
  result.redirectedToVesta = await page.getByText(/Fluxo arquitetonico minimo/i).isVisible().catch(() => false);
  result.canvasVisible = await page.getByText(/Canvas editavel do Vesta|Projeto prj_/i).first().isVisible().catch(() => false);
  result.wallToolActive = await page.getByRole("button", { name: /Wall|2D ativo/i }).first().isVisible().catch(() => false);

  const canvas = page.locator('svg[viewBox="0 0 1080 720"]').first();
  await canvas.evaluate((element, point) => {
    const rect = element.getBoundingClientRect();
    element.dispatchEvent(
      new MouseEvent("click", {
        bubbles: true,
        clientX: rect.left + point.x,
        clientY: rect.top + point.y,
      })
    );
  }, { x: 140, y: 330 });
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
  }, { x: 320, y: 330 });
  await page.waitForTimeout(2000);

  result.wallDrawn = await page.getByText(/1 parede\(s\)|2 parede\(s\)|parede criada/i).first().isVisible().catch(() => false);

  await page.screenshot({ path: screenshotPath, fullPage: false });
} catch (error) {
  result.errors.push(String(error));
}

writeFileSync(reportPath, `${JSON.stringify(result, null, 2)}\n`);
await browser.close();
