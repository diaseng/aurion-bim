import { chromium } from "/home/hatch/workspace/tools/omniroute/node_modules/playwright-core/index.mjs";
import path from "node:path";
import { fileURLToPath } from "node:url";
const BASE = path.dirname(fileURLToPath(import.meta.url));
const ORIGEM = process.env.AURION_URL || "http://127.0.0.1:8091";
const browser = await chromium.launch();
const relatorio = [];
try {
  const page = await (await browser.newContext({ viewport: { width: 1440, height: 900 } })).newPage();
  const erros = [];
  page.on("pageerror", e => erros.push("" + e));
  await page.goto(ORIGEM + "/");
  await page.waitForSelector("#ribbon .cmd");
  await page.waitForSelector("#cat-lista .cat-item");
  await page.waitForTimeout(800);
  const shot = async (nome) => {
    await page.waitForTimeout(600);
    await page.screenshot({ path: path.join(BASE, "screenshots", nome) });
    relatorio.push({ nome,
      catalogo: await page.$eval("#cat-lista", el => el.textContent.slice(0, 120)),
      detalhe: await page.$eval("#cat-detalhe", el => el.textContent.slice(0, 160)) });
  };
  // 36 catálogo: busca "tomada" sem acento + filtro módulo Jupiter
  await page.fill("#cat-busca", "tomada");
  await page.selectOption("#cat-modulo", "Jupiter");
  await page.$eval("#cat-painel", el => el.scrollIntoView());
  await shot("36-catalogo-busca-filtro.png");
  // 37 detalhe da família: fonte/licença/data/LOD/hash/SINAPI/RT
  await page.click("#cat-lista [data-cat]");
  await page.$eval("#cat-detalhe", el => el.scrollIntoView());
  await shot("37-catalogo-detalhe-familia.png");
  // 38 inserir proxy + favoritar (recentes/favoritos no painel)
  await page.click("#cat-inserir");
  await page.waitForTimeout(700);
  await page.fill("#cat-busca", "");
  await page.selectOption("#cat-modulo", "");
  await page.$eval("#cat-painel", el => el.scrollIntoView());
  await shot("38-catalogo-inserir-recente.png");
  // 39 Ctrl+K rápido achando família do catálogo
  await page.keyboard.press("Control+k");
  await page.waitForTimeout(400);
  await page.fill("#ux-paleta-input", "arvore");
  await page.waitForTimeout(900);
  await shot("39-catalogo-ctrlk-familia.png");
  await page.keyboard.press("Escape");
  // 40 auditoria RT (decisão vazia) no resultado
  await page.click("#cat-auditar");
  await page.waitForTimeout(700);
  await shot("40-catalogo-auditoria-rt.png");
  const overflow = await page.evaluate(() =>
    document.documentElement.scrollWidth > window.innerWidth + 1);
  console.log(JSON.stringify({ erros, overflow, relatorio }, null, 1));
} finally { await browser.close(); }
