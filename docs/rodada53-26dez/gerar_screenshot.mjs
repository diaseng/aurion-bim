import { chromium } from "/home/hatch/workspace/tools/omniroute/node_modules/playwright-core/index.mjs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
const BASE = path.dirname(fileURLToPath(import.meta.url));
const url = pathToFileURL(path.join(BASE, "index.html")).href;
const browser = await chromium.launch();
try {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } });
  const page = await ctx.newPage();
  const erros = [], rede = [];
  page.on("pageerror", e => erros.push("" + e));
  page.on("console", m => { if (m.type() === "error") erros.push(m.text()); });
  page.on("request", r => { if (!r.url().startsWith("file://")) rede.push(r.url()); });
  await page.goto(url);
  const GRUPO_DA_ABA = {"arquitetura": "projeto", "estrutura": "estrutura", "instalacoes": "instalacoes", "terreno": "projeto", "orcamento": "orcamento", "apolo": "instalacoes", "naiade": "instalacoes", "flora": "acabamentos", "acabamentos": "acabamentos", "piso-teto": "acabamentos", "esquadrias": "acabamentos", "cobertura": "acabamentos", "fundacao": "estrutura", "laje": "estrutura", "escada": "estrutura", "rampa": "estrutura", "pranchas": "projeto", "vento-torre": "estrutura", "contraventamento-sala": "estrutura", "carga-vertical": "estrutura", "resistencia-secoes": "estrutura", "armadura-rt": "estrutura", "fundacao-solo-rt": "estrutura", "pranchas-executivas": "projeto", "calculo-rt": "calculo-rt", "calculo-disciplinas": "calculo-rt", "combinacoes-rt": "calculo-rt", "calculo-completo-rt": "calculo-rt", "orcamento-mensal": "orcamento", "modelo-aberto": "projeto", "mep": "instalacoes", "navegacao": "projeto", "entrega": "projeto", "pacote-pdf": "projeto", "primeiro-projeto": "projeto", "ensaio-ifc": "projeto", "ifc-solidos": "projeto"};
  const aba = async id => {
    await page.locator(`[data-grupo-btn="${GRUPO_DA_ABA[id]}"]`).click();
    await page.locator(`[data-aba="${id}"]`).click();
  };

  // selecionar a escada na planta troca a ficha de propriedades
  await page.locator('g[data-sel="escada-declive"]').click({ force: true });
  const tituloEscada = await page.locator("#prop-titulo").innerText();
  // arvore geo: ficha com posicao/distancia do modelo e copa do caso
  await page.locator('g[data-sel="arvore"]').click({ force: true });
  const fichaArvore = await page.locator("#prop-corpo").innerText();
  const arvoreOk = fichaArvore.includes("x 8,9 m") &&
    fichaArvore.includes("0,90 m") && fichaArvore.includes("ausente");
  await page.locator('g[data-sel="arbusto"]').click({ force: true });
  const tituloArbusto = await page.locator("#prop-titulo").innerText();
  // editar a cota da cobertura recalcula altura e area da parede
  await page.locator('g[data-sel="parede-cozinha"]').click({ force: true });
  await page.fill("#cota-cobertura", "3.00");
  const corpoEditado = await page.locator("#prop-corpo").innerText();
  const propagou = corpoEditado.includes("3,00 m") && corpoEditado.includes("10,80 m²");
  // abas de disciplina no mesmo modelo: cota editada propaga
  await aba("orcamento");
  const tituloOrc = await page.locator("#prop-titulo").innerText();
  const fichaOrc = await page.locator("#prop-corpo").innerText();
  const orcOk = tituloOrc === "Orçamento — Saturno" &&
    fichaOrc.includes("10,80 m²") && fichaOrc.includes("ausente");
  await aba("instalacoes");
  const fichaIns = await page.locator("#prop-corpo").innerText();
  const insOk = fichaIns.includes("Tomada") && fichaIns.includes("ausente");
  await aba("terreno");
  const fichaTer = await page.locator("#prop-corpo").innerText();
  const terOk = fichaTer.includes("300 m² / 12 m");
  await aba("arquitetura");
  await page.fill("#cota-cobertura", "2.80");
  await aba("estrutura");
  const tituloEst = await page.locator("#prop-titulo").innerText();
  const fichaEst = await page.locator("#prop-corpo").innerText();
  const estOk = tituloEst === "Estrutura — Vulcano" &&
    fichaEst.includes("2,80 m") && fichaEst.includes("10,08 m²") &&
    fichaEst.includes("ausente");

  // modulos par a par rodada 24: Naiade/Flora/MEP/Apolo mesmo modelo
  await aba("naiade");
  const fichaNai = await page.locator("#prop-corpo").innerText();
  const naiOk = fichaNai.includes("8,40 m³") && fichaNai.includes("ausente");
  await aba("flora");
  const fichaFlo = await page.locator("#prop-corpo").innerText();
  const floOk = fichaFlo.includes("7,07 m²") && fichaFlo.includes("ausente");
  await aba("mep");
  const fichaMep = await page.locator("#prop-corpo").innerText();
  const mepOk = fichaMep.includes("Luminária") && fichaMep.includes("ausente");
  await aba("apolo");
  const tituloApo = await page.locator("#prop-titulo").innerText();
  const fichaApo = await page.locator("#prop-corpo").innerText();
  const apoOk = tituloApo === "Solar — Apolo" &&
    fichaApo.includes("2,00 m²") && fichaApo.includes("ausente");

  // acabamentos rodada 25: mesma parede, quantitativo na ficha
  await aba("acabamentos");
  const tituloAca = await page.locator("#prop-titulo").innerText();
  const fichaAca = await page.locator("#prop-corpo").innerText();
  const acaOk = tituloAca === "Acabamentos — parede" &&
    fichaAca.includes("5,40 m²") && fichaAca.includes("30 peças") &&
    fichaAca.includes("3,36 m²") && fichaAca.includes("ausente");
  // piso e teto rodada 26: mesmo ambiente, quantitativo na ficha
  await aba("piso-teto");
  const tituloPiso = await page.locator("#prop-titulo").innerText();
  const fichaPiso = await page.locator("#prop-corpo").innerText();
  const pisoOk = tituloPiso === "Piso e teto — cozinha" &&
    fichaPiso.includes("8,64 m²") && fichaPiso.includes("24 peças") &&
    fichaPiso.includes("2,65 m") && fichaPiso.includes("ausente");
  // esquadrias rodada 27: mesma parede, vaos na ficha
  await aba("esquadrias");
  const tituloEsq = await page.locator("#prop-titulo").innerText();
  const fichaEsq = await page.locator("#prop-corpo").innerText();
  const esqOk = tituloEsq === "Esquadrias — parede" &&
    fichaEsq.includes("1,89 m²") && fichaEsq.includes("1,80 m²") &&
    fichaEsq.includes("6,39 m²") && fichaEsq.includes("ausente");
  // cobertura rodada 28: telhado sobre o nivel cobertura
  await aba("cobertura");
  const tituloCob = await page.locator("#prop-titulo").innerText();
  const fichaCob = await page.locator("#prop-corpo").innerText();
  const cobOk = tituloCob === "Cobertura — telhado" &&
    fichaCob.includes("16,33 m²") && fichaCob.includes("3,31 m") &&
    fichaCob.includes("15,64 m²") && fichaCob.includes("ausente");
  // fundacao rodada 29: sapatas/baldrame sob o mesmo ambiente
  await aba("fundacao");
  const tituloFun = await page.locator("#prop-titulo").innerText();
  const fichaFun = await page.locator("#prop-corpo").innerText();
  const funOk = tituloFun === "Fundação — estrutura" &&
    fichaFun.includes("2,56 m²") && fichaFun.includes("12,00 m") &&
    fichaFun.includes("-1,00 m") && fichaFun.includes("ausente");
  // laje rodada 30: trelicada/vigotas sobre o mesmo ambiente
  await aba("laje");
  const tituloLaj = await page.locator("#prop-titulo").innerText();
  const fichaLaj = await page.locator("#prop-corpo").innerText();
  const lajOk = tituloLaj === "Laje — estrutura" &&
    fichaLaj.includes("8,64 m²") && fichaLaj.includes("9 un") &&
    fichaLaj.includes("2,68 m") && fichaLaj.includes("ausente");
  // escada interna rodada 31: lance entre terreo e cobertura
  await aba("escada");
  const tituloEsc = await page.locator("#prop-titulo").innerText();
  const fichaEsc = await page.locator("#prop-corpo").innerText();
  const escOk = tituloEsc === "Escada interna — circulação" &&
    fichaEsc.includes("15 un") && fichaEsc.includes("4,20 m") &&
    fichaEsc.includes("3,78 m²") && fichaEsc.includes("ausente");
  // rampa de acesso rodada 32: lances e patamar ate o terreo
  await aba("rampa");
  const tituloRam = await page.locator("#prop-titulo").innerText();
  const fichaRam = await page.locator("#prop-corpo").innerText();
  const ramOk = tituloRam === "Rampa de acesso — acessibilidade" &&
    fichaRam.includes("8,70 m") && fichaRam.includes("10,44 m²") &&
    fichaRam.includes("2 lances") && fichaRam.includes("ausente");
  // calculo, pranchas e sistemas rodada 34: mesmo modelo, folhas por disciplina
  await aba("pranchas");
  const tituloPra = await page.locator("#prop-titulo").innerText();
  const fichaPra = await page.locator("#prop-corpo").innerText();
  const praOk = tituloPra === "Cálculo e pranchas — projeto-tipo" &&
    fichaPra.includes("18,14 kN·m") && fichaPra.includes("1,19 cm²") &&
    fichaPra.includes("EST-01") && fichaPra.includes("HID-01/02") &&
    fichaPra.includes("17,8 mm") && fichaPra.includes("16,58 A") &&
    fichaPra.includes("ausente");
  // vento e torre quente rodada 35: mesmo modelo, ficha nova
  await aba("vento-torre");
  const tituloVen = await page.locator("#prop-titulo").innerText();
  const fichaVen = await page.locator("#prop-corpo").innerText();
  const venOk = tituloVen === "Vento e torre quente — projeto-tipo" &&
    fichaVen.includes("6,67 kN") && fichaVen.includes("850 mm") &&
    fichaVen.includes("14 peças") && fichaVen.includes("EST-03") &&
    fichaVen.includes("ausente");
  // contraventamento e sala inteira rodada 36: mesmo modelo, ficha nova
  await aba("contraventamento-sala");
  const tituloCon = await page.locator("#prop-titulo").innerText();
  const fichaCon = await page.locator("#prop-corpo").innerText();
  const conOk = tituloCon === "Contraventamento e cozinha inteira — projeto-tipo" &&
    fichaCon.includes("6,67 kN") && fichaCon.includes("4,23 kN") &&
    fichaCon.includes("59 peças") && fichaCon.includes("700 mm") &&
    fichaCon.includes("EST-04") && fichaCon.includes("ausente");
  // carga vertical rodada 37: cobertura/escada/rampa, mesmo modelo
  await aba("carga-vertical");
  const tituloCar = await page.locator("#prop-titulo").innerText();
  const fichaCar = await page.locator("#prop-corpo").innerText();
  const carOk = tituloCar === "Carga vertical — cobertura, escada e rampa" &&
    fichaCar.includes("20,33 kN") && fichaCar.includes("10,91 kN·m") &&
    fichaCar.includes("52,20 kN") && fichaCar.includes("93,32 kN") &&
    fichaCar.includes("EST-05") && fichaCar.includes("ausente");
  // resistencia/secoes rodada 38: demanda pronta, RT declarado
  await aba("resistencia-secoes");
  const tituloRes = await page.locator("#prop-titulo").innerText();
  const fichaRes = await page.locator("#prop-corpo").innerText();
  const resOk = tituloRes === "Resistência e seções — RT declarado" &&
    fichaRes.includes("0,20 kN·m") && fichaRes.includes("10,91 kN·m") &&
    fichaRes.includes("10,55 kN·m") && fichaRes.includes("4,23 kN") &&
    fichaRes.includes("93,32 kN") && fichaRes.includes("EST-06") &&
    fichaRes.includes("ausente");
  // armadura rodada 39: quadro P1-P3, RT declarado
  await aba("armadura-rt");
  const tituloArm = await page.locator("#prop-titulo").innerText();
  const fichaArm = await page.locator("#prop-corpo").innerText();
  const armOk = tituloArm === "Armadura e detalhamento — RT declarado" &&
    fichaArm.includes("10,91 kN·m") && fichaArm.includes("10,55 kN·m") &&
    fichaArm.includes("93,32 kN") && fichaArm.includes("P1 escada") &&
    fichaArm.includes("EST-07") && fichaArm.includes("ausente");
  // fundacao/solo rodada 40: demanda pronta, RT declarado
  await aba("fundacao-solo-rt");
  const tituloFunSolo = await page.locator("#prop-titulo").innerText();
  const fichaFunSolo = await page.locator("#prop-corpo").innerText();
  const funSoloOk = tituloFunSolo === "Fundação e solo — RT declarado" &&
    fichaFunSolo.includes("93,32 kN") && fichaFunSolo.includes("EST-08") &&
    fichaFunSolo.includes("ausente");
  // pranchas executivas rodada 41: fachadas, dobra RT, indice 16 folhas
  await aba("pranchas-executivas");
  const tituloExec = await page.locator("#prop-titulo").innerText();
  const fichaExec = await page.locator("#prop-corpo").innerText();
  const execOk = tituloExec === "Pranchas executivas — fachadas e dobra" &&
    fichaExec.includes("16 folhas") && fichaExec.includes("ARQ-01") &&
    fichaExec.includes("EST-09") && fichaExec.includes("ausente");
  // calculo RT rodada 42: quadro demanda x declaracao, indice 17 folhas
  await aba("calculo-rt");
  const tituloCalc = await page.locator("#prop-titulo").innerText();
  const fichaCalc = await page.locator("#prop-corpo").innerText();
  const calcOk = tituloCalc === "Cálculo RT — demanda e ancoragem" &&
    fichaCalc.includes("93,32 kN") && fichaCalc.includes("17 folhas") &&
    fichaCalc.includes("EST-10") && fichaCalc.includes("ausente");
  // calculo disciplinas rodada 43: quadro geral, indice 20 folhas
  await aba("calculo-disciplinas");
  const tituloDisc = await page.locator("#prop-titulo").innerText();
  const fichaDisc = await page.locator("#prop-corpo").innerText();
  const discOk = tituloDisc === "Cálculo completo — disciplinas RT" &&
    fichaDisc.includes("16 linhas") && fichaDisc.includes("20 folhas") &&
    fichaDisc.includes("CAL-01") && fichaDisc.includes("HID-03") &&
    fichaDisc.includes("ELE-03") && fichaDisc.includes("ausente");
  // combinacoes rodada 44: coeficientes/vaos RT, indice 22 folhas
  await aba("combinacoes-rt");
  const tituloComb = await page.locator("#prop-titulo").innerText();
  const fichaComb = await page.locator("#prop-corpo").innerText();
  const combOk = tituloComb === "Combinações e vãos — RT declarado" &&
    fichaComb.includes("7 ações") && fichaComb.includes("22 folhas") &&
    fichaComb.includes("EST-11") && fichaComb.includes("CAL-02") &&
    fichaComb.includes("93,32 kN") && fichaComb.includes("ausente");
  // calculo completo rodada 45: consolidado, indice 27 folhas
  await aba("calculo-completo-rt");
  const tituloComp = await page.locator("#prop-titulo").innerText();
  const fichaComp = await page.locator("#prop-corpo").innerText();
  const compOk = tituloComp === "Cálculo completo RT — consolidado" &&
    fichaComp.includes("16 linhas") && fichaComp.includes("0/21") &&
    fichaComp.includes("27 folhas") && fichaComp.includes("CAL-03") &&
    fichaComp.includes("EST-12") && fichaComp.includes("ausente");
  // orcamento mensal rodada 46: base importada, indice 29 folhas
  await aba("orcamento-mensal");
  const tituloMensal = await page.locator("#prop-titulo").innerText();
  const fichaMensal = await page.locator("#prop-corpo").innerText();
  const mensalOk = tituloMensal === "Orçamento mensal — base importada" &&
    fichaMensal.includes("5 itens") && fichaMensal.includes("0/5") &&
    fichaMensal.includes("29 folhas") && fichaMensal.includes("ORC-01") &&
    fichaMensal.includes("ORC-02") && fichaMensal.includes("ausente");
  // modelo aberto rodada 47: exportacao/leitura, indice 31 folhas
  await aba("modelo-aberto");
  const tituloAberto = await page.locator("#prop-titulo").innerText();
  const fichaAberto = await page.locator("#prop-corpo").innerText();
  const abertoOk = tituloAberto === "Modelo aberto — exportação e leitura" &&
    fichaAberto.includes("66 elementos") && fichaAberto.includes("67/67") &&
    fichaAberto.includes("31 folhas") && fichaAberto.includes("IFC-01") &&
    fichaAberto.includes("IFC-02") && fichaAberto.includes("ausente");
  // navegacao agrupada rodada 48: 6 grupos, 32 abas, indice 33 folhas
  await aba("navegacao");
  const tituloNav = await page.locator("#prop-titulo").innerText();
  const fichaNav = await page.locator("#prop-corpo").innerText();
  const visiveisProjeto = await page.evaluate(() =>
    [...document.querySelectorAll("[data-aba]")].filter(b => !b.hidden).length);
  await page.locator('[data-grupo-btn="estrutura"]').click();
  const visiveisEstrutura = await page.evaluate(() =>
    [...document.querySelectorAll("[data-aba]")].filter(b => !b.hidden).length);
  const semRolagemBarra = await page.evaluate(() => {
    const nav = document.querySelector(".abas");
    return nav.scrollWidth <= nav.clientWidth + 1;
  });
  await page.fill("#busca-disciplina", "armadura");
  await page.keyboard.press("Enter");
  const tituloBusca = await page.locator("#prop-titulo").innerText();
  await page.keyboard.press("ArrowRight");
  const tituloTecla = await page.locator("#prop-titulo").innerText();
  const navOk = tituloNav === "Navegação — disciplinas agrupadas" &&
    fichaNav.includes("6 grupos") && fichaNav.includes("32 abas") &&
    fichaNav.includes("33 folhas") && fichaNav.includes("INT-01") &&
    fichaNav.includes("ausente") && visiveisProjeto === 11 &&
    visiveisEstrutura === 11 && semRolagemBarra &&
    tituloBusca === "Armadura e detalhamento — RT declarado" &&
    tituloTecla === "Fundação e solo — RT declarado";
  await page.fill("#busca-disciplina", "");
  // entrega rodada 49: pacote, indice 35 folhas, ausencias nomeadas
  await aba("entrega");
  const tituloEnt = await page.locator("#prop-titulo").innerText();
  const fichaEnt = await page.locator("#prop-corpo").innerText();
  const entOk = tituloEnt === "Entrega — pacote do projeto" &&
    fichaEnt.includes("35 folhas") && fichaEnt.includes("ENT-01") &&
    fichaEnt.includes("0/21") && fichaEnt.includes("ausente");
  // pacote PDF rodada 50: 37 folhas, PDF-01, ausencias nomeadas
  await aba("pacote-pdf");
  const tituloPdf = await page.locator("#prop-titulo").innerText();
  const fichaPdf = await page.locator("#prop-corpo").innerText();
  const pdfOk = tituloPdf === "Pacote PDF — pranchas do projeto" &&
    fichaPdf.includes("37 folhas") && fichaPdf.includes("PDF-01") &&
    fichaPdf.includes("38 páginas") && fichaPdf.includes("ausente");
  await aba("primeiro-projeto");
  const tituloOnb = await page.locator("#prop-titulo").innerText();
  const fichaOnb = await page.locator("#prop-corpo").innerText();
  const onbOk = tituloOnb === "Primeiro projeto — começo guiado" &&
    fichaOnb.includes("39 folhas") && fichaOnb.includes("ONB-01") &&
    fichaOnb.includes("5 etapas") && fichaOnb.includes("ausente");
  await aba("ensaio-ifc");
  const tituloEns = await page.locator("#prop-titulo").innerText();
  const fichaEns = await page.locator("#prop-corpo").innerText();
  const ensOk = tituloEns === "Ensaio IFC — prontidão do arquivo aberto" &&
    fichaEns.includes("41 folhas") && fichaEns.includes("ENS-01") &&
    fichaEns.includes("7/10") && fichaEns.includes("ausente");
  await aba("ifc-solidos");
  const tituloGeo = await page.locator("#prop-titulo").innerText();
  const fichaGeo = await page.locator("#prop-corpo").innerText();
  const geoOk = tituloGeo === "IFC sólidos — forma dos elementos" &&
    fichaGeo.includes("43 folhas") && fichaGeo.includes("GEO-01") &&
    fichaGeo.includes("9/10") && fichaGeo.includes("22 sólidos") &&
    fichaGeo.includes("ausente");
  const corpo = await page.locator("body").innerText();
  const deveTer = ["Aurion BIM", "NAVEGADOR DO PROJETO", "PROPRIEDADES",
    "Planta — Térreo", "Minerva", "ART ou RRT",
    "OpenStreetMap", "Arbusto", "Banco",
    "copa do caso sobrepõe a casa",
    "IFC sólidos — forma dos elementos",
    "sólidos e tipos do arquivo aberto · índice de 43 folhas · GEO-01"];
  const ausentes = deveTer.filter(t => !corpo.includes(t));
  const bastidor = ["GUID", "SINAPI", "Clash", "Colab", "proxy", "render",
    "rodada", "Cartografia", "Instagram"];
  const vazou = bastidor.filter(t => corpo.toLowerCase().includes(t.toLowerCase()));
  const overflow = await page.evaluate(() =>
    document.documentElement.scrollWidth > window.innerWidth + 1 ||
    document.documentElement.scrollHeight > window.innerHeight + 1);
  const caixa = await page.locator("svg.planta").boundingBox();
  const plantaInteira = caixa && caixa.x >= 0 && caixa.y >= 0 &&
    caixa.x + caixa.width <= 1440 && caixa.y + caixa.height <= 900;
  await page.screenshot({ path: path.join(BASE, "screenshots", "desktop.png") });
  console.log(`erros=${erros.length} rede=${rede.length} ausentes=${ausentes.length}(${ausentes.join("|")}) bastidor=${vazou.length} overflow=${overflow} plantaInteira=${plantaInteira} svg=${Math.round(caixa.width)}x${Math.round(caixa.height)} tituloEscada="${tituloEscada}" arvoreOk=${arvoreOk} tituloArbusto="${tituloArbusto}" propagou=${propagou} orcOk=${orcOk} insOk=${insOk} terOk=${terOk} estOk=${estOk} naiOk=${naiOk} floOk=${floOk} mepOk=${mepOk} apoOk=${apoOk} acaOk=${acaOk} pisoOk=${pisoOk} esqOk=${esqOk} cobOk=${cobOk} funOk=${funOk} lajOk=${lajOk} escOk=${escOk} ramOk=${ramOk} praOk=${praOk} venOk=${venOk} conOk=${conOk} carOk=${carOk} resOk=${resOk} armOk=${armOk} funSoloOk=${funSoloOk} execOk=${execOk} calcOk=${calcOk} discOk=${discOk} combOk=${combOk} compOk=${compOk} mensalOk=${mensalOk} abertoOk=${abertoOk} navOk=${navOk} entOk=${entOk} pdfOk=${pdfOk} onbOk=${onbOk} ensOk=${ensOk} geoOk=${geoOk}`);
  if (erros.length || rede.length || ausentes.length || vazou.length || overflow ||
      !plantaInteira || tituloEscada !== "Escada do declive" || !arvoreOk || tituloArbusto !== "Arbusto — quintal" || !propagou || !orcOk || !insOk || !terOk || !estOk || !naiOk || !floOk || !mepOk || !apoOk || !acaOk || !pisoOk || !esqOk || !cobOk || !funOk || !lajOk || !escOk || !ramOk || !praOk || !venOk || !conOk || !carOk || !resOk || !armOk || !funSoloOk || !execOk || !calcOk || !discOk || !combOk || !compOk || !mensalOk || !abertoOk || !navOk || !entOk || !pdfOk || !onbOk || !ensOk || !geoOk) process.exit(1);
  console.log("E2E desktop OK: viewport inteira, selecao troca propriedades, abas Estrutura/Instalacoes/Terreno/Orcamento/Solar/Piscina/Flora/MEP/Acabamentos/Piso-e-teto/Esquadrias/Cobertura/Fundacao/Laje/Escada/Rampa/Pranchas/Vento-e-torre/Contraventamento-e-sala/Carga-vertical/Resistencia-secoes/Armadura/Fundacao-solo/Executivas/Calculo-RT/Disciplinas-RT/Combinacoes-RT/Calculo-completo-RT/Orcamento-mensal/Modelo-aberto/Navegacao agrupada (6 grupos, busca e teclado)/Entrega (pacote, 35 folhas)/Pacote PDF (37 folhas, 38 paginas)/Primeiro projeto (39 folhas, 5 etapas)/Ensaio IFC (41 folhas, 7/10 criterios)/IFC solidos (43 folhas, 9/10 criterios, 22 solidos) no mesmo modelo, cota propaga parede->orcamento, zero bastidor, zero rede.");
} finally { await browser.close(); }
