import { chromium } from "/home/hatch/workspace/tools/omniroute/node_modules/playwright-core/index.mjs";
import path from "node:path";
import { fileURLToPath } from "node:url";
const BASE = path.dirname(fileURLToPath(import.meta.url));
const ORIGEM = process.env.AURION_URL || "http://127.0.0.1:8088";
const browser = await chromium.launch();
const relatorio = [];
try {
  const page = await (await browser.newContext({ viewport: { width: 1440, height: 900 } })).newPage();
  const erros = [];
  page.on("pageerror", e => erros.push("" + e));
  await page.goto(ORIGEM + "/");
  await page.waitForSelector("#ribbon .cmd");
  await page.waitForTimeout(1200);
  const shot = async (nome) => {
    await page.waitForTimeout(650);
    await page.screenshot({ path: path.join(BASE, "screenshots", nome) });
    relatorio.push({ nome, selecao: await page.$eval("#vp-selecao", el => el.textContent),
      autosave: await page.$eval("#ux-autosave", el => el.textContent) });
  };
  // 30 paleta Ctrl+K buscando "prancha"
  await page.keyboard.press("Control+k");
  await page.waitForTimeout(500);
  await page.fill("#ux-paleta-input", "prancha");
  await page.waitForTimeout(700);
  await shot("30-ux-paleta-busca.png");
  await page.keyboard.press("Escape");
  // 31 warnings acionáveis + onboarding (painel direito)
  await page.click("#ux-warnings-atualizar");
  await shot("31-ux-warnings-onboarding.png");
  // 32 seleção inteligente: paredes
  await page.click('#ux-selecao button[data-sel="categoria:Parede"]');
  await shot("32-ux-selecao-inteligente.png");
  // 33 template aplicado + favoritos/recentes
  await page.click("#ux-template-aplicar");
  await page.waitForTimeout(600);
  await shot("33-ux-template-favoritos.png");
  // 34 acessibilidade contraste alto
  await page.click("#ux-contraste");
  await shot("34-ux-acessibilidade.png");
  await page.click("#ux-contraste");
  // 35 viewport leve + painéis ocultos (planta branca protagonista)
  await page.click("#ux-perf");
  await page.click("#ux-paineis");
  await shot("35-ux-viewport-leve-sem-paineis.png");
  const overflow = await page.evaluate(() =>
    document.documentElement.scrollWidth > window.innerWidth + 1);
  console.log(JSON.stringify({ erros, overflow, relatorio }, null, 1));
} finally { await browser.close(); }
