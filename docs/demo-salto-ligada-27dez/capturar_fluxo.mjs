// Captura do fluxo real da interface ligada (servidor local, mesma origem).
// Cada cena: abre o módulo, busca a ferramenta, clica, edita entrada quando
// declarado, clica em Executar e fotografa a tela com o resultado renderizado.
import { chromium } from "/home/hatch/workspace/tools/omniroute/node_modules/playwright-core/index.mjs";
import path from "node:path";
import fs from "node:fs";
import { fileURLToPath } from "node:url";
const BASE = path.dirname(fileURLToPath(import.meta.url));
const ORIGEM = process.env.AURION_URL || "http://127.0.0.1:18081";
fs.mkdirSync(path.join(BASE, "capturas"), { recursive: true });

const CENAS = [
  { arquivo: "01-topos-projeto.png", modulo: "Topos", busca: "oa-topos-27dez" },
  { arquivo: "02-topos-terreno.png", modulo: "Topos", busca: "edificius-e1-topos" },
  { arquivo: "03-lei-municipal.png", modulo: "Topos", busca: "leis-municipais" },
  { arquivo: "04-vulcano.png", modulo: "Vulcano", busca: "oa-vulcano" },
  { arquivo: "05-jupiter.png", modulo: "Jupiter", busca: "item-1-jupiter", unidades: 8 },
  { arquivo: "06-netuno.png", modulo: "Netuno", busca: "netuno-hidrossanitario", unidades: 8 },
  { arquivo: "07-visibilidade.png", modulo: "Jupiter", busca: "item-1-jupiter", unidades: 8, vis: "fantasma" },
  { arquivo: "08-flora-exterior.png", modulo: "Flora", busca: "flora-exterior" },
  { arquivo: "09-lares-cozinha.png", modulo: "Lares", busca: "promob-cozinha" },
  { arquivo: "10-frame.png", modulo: "Vulcano", busca: "framecad-fabrica" },
  { arquivo: "11-sinapi-auditoria.png", modulo: "Saturno", busca: "sinapi-xls-auditoria" },
  { arquivo: "12-saturno-orcamento.png", modulo: "Saturno", busca: "oa-saturno" },
];

const browser = await chromium.launch();
const relatorio = [];
try {
  const page = await (await browser.newContext({ viewport: { width: 1440, height: 900 } })).newPage();
  const erros = [], redeFora = [], respostas = [];
  page.on("pageerror", e => erros.push("" + e));
  page.on("request", r => { if (!r.url().startsWith(ORIGEM)) redeFora.push(r.url()); });
  page.on("response", r => { if (r.url().includes("/executar")) respostas.push({ url: r.url(), status: r.status() }); });
  await page.goto(ORIGEM + "/");
  await page.waitForSelector("#abas button");
  await page.waitForTimeout(800);
  for (const cena of CENAS) {
    await page.click(`#abas button[data-modulo="${cena.modulo}"]`);
    await page.waitForTimeout(200);
    await page.fill("#busca", cena.busca);
    await page.waitForTimeout(200);
    const botoes = page.locator("#ferramentas button");
    const n = await botoes.count();
    if (!n) throw new Error("sem ferramenta para " + cena.busca);
    await botoes.first().click();
    await page.waitForTimeout(200);
    if (cena.unidades) {
      await page.evaluate((u) => {
        const input = document.querySelector('#campos input[data-chave="unidades"]');
        if (input) { input.value = u; input.dispatchEvent(new Event("change", { bubbles: true })); }
        const ta = document.querySelector("#entrada");
        const atual = JSON.parse(ta.value || "{}"); atual.unidades = u;
        ta.value = JSON.stringify(atual, null, 2);
      }, cena.unidades);
    }
    if (cena.vis) {
      await page.click(`#vis-modos button[data-modo="${cena.vis}"]`);
      await page.waitForTimeout(200);
    }
    const titulo = await page.$eval("#ferr-titulo", el => el.textContent);
    const entrada = await page.$eval("#entrada", el => el.value);
    await page.click("#executar");
    await page.waitForFunction(() => {
      const t = document.querySelector("#resultado").textContent;
      return t && !t.includes("Calculando") && !t.includes("Execute a ferramenta");
    }, null, { timeout: 15000 });
    await page.waitForTimeout(400);
    const resultado = await page.$eval("#resultado", el => el.textContent.slice(0, 220).replace(/\s+/g, " "));
    // limpa a busca para a foto ser a tela de trabalho, sem termo de bastidor
    await page.fill("#busca", "");
    await page.waitForTimeout(250);
    await page.screenshot({ path: path.join(BASE, "capturas", cena.arquivo) });
    if (cena.vis) { await page.click('#vis-modos button[data-modo="solido"]'); await page.waitForTimeout(150); }
    relatorio.push({ ...cena, titulo, entrada: entrada.replace(/\s+/g, " ").slice(0, 160), resultado });
    await page.fill("#busca", "");
    await page.waitForTimeout(150);
  }
  const saida = { origem: ORIGEM, viewport: "1440x900", erros, redeFora, respostas_executar: respostas, cenas: relatorio };
  fs.writeFileSync(path.join(BASE, "capturas", "registro-capturas.json"), JSON.stringify(saida, null, 1));
  console.log(JSON.stringify(saida, null, 1));
} finally { await browser.close(); }
