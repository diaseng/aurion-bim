import { chromium } from "/home/hatch/workspace/tools/omniroute/node_modules/playwright-core/index.mjs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
const BASE = path.dirname(fileURLToPath(import.meta.url));
const browser = await chromium.launch();
try {
  const page = await (await browser.newContext({ viewport: { width: 1440, height: 900 } })).newPage();
  const erros = [], rede = [];
  page.on("pageerror", e => erros.push("" + e));
  page.on("request", r => { if (!r.url().startsWith("file://")) rede.push(r.url()); });
  await page.goto(pathToFileURL(path.join(BASE, "index.html")).href);
  await page.waitForTimeout(500);
  await page.screenshot({ path: path.join(BASE, "screenshots", "01-viewport-existente-congelada.png") });
  const overflow = await page.evaluate(() =>
    document.documentElement.scrollWidth > window.innerWidth + 1 ||
    document.documentElement.scrollHeight > window.innerHeight + 1);
  console.log(JSON.stringify({ erros, rede, overflow }));
} finally { await browser.close(); }
