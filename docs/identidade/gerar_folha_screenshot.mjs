import { chromium } from "/home/hatch/workspace/tools/omniroute/node_modules/playwright-core/index.mjs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
const BASE = path.dirname(fileURLToPath(import.meta.url));
const url = pathToFileURL(path.join(BASE, "folha-identidade.html")).href;
const browser = await chromium.launch();
try {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await ctx.newPage();
  const erros = [], rede = [];
  page.on("pageerror", e => erros.push("" + e));
  page.on("console", m => { if (m.type() === "error") erros.push(m.text()); });
  page.on("request", r => { if (!r.url().startsWith("file://")) rede.push(r.url()); });
  await page.goto(url);
  const corpo = await page.locator("body").innerText();
  const deveTer = ["vigente", "Aprovada pelo dono em 26/12/2026",
    "LOGOS DOS MÓDULOS (20)", "Minerva — aguardando", "PALETA VIGENTE"];
  const ausentes = deveTer.filter(t => !corpo.includes(t));
  const imagens = await page.locator("img").count();
  await page.screenshot({ path: path.join(BASE, "..", "screenshots", "identidade-vigente.png") });
  console.log(`erros=${erros.length} rede=${rede.length} ausentes=${ausentes.length} imagens=${imagens}`);
  if (erros.length || rede.length || ausentes.length || imagens !== 23) process.exit(1);
  console.log("E2E folha OK: 20 logos + 3 estados da Minerva, zero rede.");
} finally { await browser.close(); }
