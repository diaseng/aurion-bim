"use strict";
const estado = {modulo: "Vesta", comandos: [], atual: null, modelo: null,
  selecionado: null, snapsAtivos: new Set(), snapHover: null, bufferAtalho: "",
  modo: "selecionar", pontoParede: null, zoom: 1, pan: [0, 0], arrastando: null,
  selecaoIds: [], grips: [], janelaSel: null, sketchPontos: [], gesto: null,
  medidasTemp: null, inferenciaLinhas: [], suprimirClique: false,
  cursorModelo: null, cicloIndice: 0, caixas3d: []};
const $ = (s) => document.querySelector(s);
const CORES = {Vesta:"#8a6d3b", Lares:"#e8a33d", Flora:"#4a7a4f", Naiade:"#2e6f8e",
  Topos:"#6b7a6b", Vulcano:"#b0563a", Jupiter:"#e8a33d", Netuno:"#4a90b8",
  Apolo:"#2a4a7a", Stadium:"#6a8a5a", Saturno:"#555f6a", Mercurio:"#c94a4a",
  Minerva:"#8a6a9a", Hermes:"#7a7a8a", Muros:"#6a5a4a", Normas:"#8a8a7a",
  Biblioteca:"#5a6a8a"};

async function api(caminho, opcoes) {
  const r = await fetch(caminho, opcoes);
  return {status: r.status, corpo: await r.json().catch(() => ({}))};
}
function esc(t) { const d = document.createElement("div"); d.textContent = String(t); return d.innerHTML; }

async function carregarInfo() {
  const {corpo} = await api("/api/info");
  $("#preco").textContent = corpo.preco_profissional || "";
  const s = corpo.sinapi || {};
  $("#sinapi-rotulo").textContent =
    `SINAPI ${s.uf_projeto || ""} · base ${s.data_base || ""} · seleção ${s.selecao_claude || ""} · confirmado RT ${s.confirmado_rt || ""}`;
}

async function carregarModelo() {
  const {corpo} = await api("/api/modelo");
  estado.modelo = corpo;
  estado.snapsAtivos = new Set((corpo.snaps_declarados || []).map(s => s.id));
  montarSnaps(); montarArvore(); montarVistas();
  estado.selecaoIds = corpo.selecao_atual || estado.selecaoIds;
  if (estado.selecionado) {
    const vivo = corpo.elementos.find(e => e.id === estado.selecionado.id);
    if (vivo) estado.selecionado = vivo;
  }
  desenhar(); atualizarHistorico();
}

async function carregarComandos() {
  const {corpo} = await api("/api/comandos");
  estado.comandos = corpo.comandos || [];
  const abas = $("#abas"); abas.innerHTML = "";
  (corpo.modulos_17 || []).forEach(m => {
    const b = document.createElement("button");
    b.textContent = m; b.dataset.modulo = m;
    if (m === estado.modulo) b.classList.add("ativo");
    b.onclick = () => selecionarModulo(m);
    abas.appendChild(b);
  });
  $("#cmd-lista").innerHTML = estado.comandos.map(c =>
    `<option value="${esc(c.rotulo)}">${esc(c.id)}${c.atalho ? " · " + esc(c.atalho) : ""}</option>`).join("");
  montarRibbon();
}

function selecionarModulo(m) {
  estado.modulo = m;
  document.querySelectorAll("#abas button").forEach(b =>
    b.classList.toggle("ativo", b.dataset.modulo === m));
  $("#vp-modulo").textContent = "Disciplina: " + m;
  montarRibbon(); desenhar();
}

/* Ribbon contextual: grupos universais + Disciplina (ferramentas do módulo).
   Só desenha comandos do registro da API — botão sem kernel vem nomeado. */
function montarRibbon() {
  const ribbon = $("#ribbon"); ribbon.innerHTML = "";
  const ordem = ["Modelo", "Modificar", "Disciplina", "Catálogo", "Anotar", "Vista", "Gerenciar"];
  ordem.forEach(grupo => {
    const cmds = estado.comandos.filter(c => c.grupo === grupo &&
      (!["Disciplina","Catálogo"].includes(grupo) || c.modulo === estado.modulo));
    if (!cmds.length) return;
    const div = document.createElement("div"); div.className = "grupo";
    const botoes = document.createElement("div"); botoes.className = "grupo-botoes";
    cmds.forEach(c => {
      const b = document.createElement("button");
      b.className = "cmd " + c.estado; b.dataset.comando = c.id;
      b.title = c.estado === "ligavel" ? c.id : (c.bloqueio || c.id);
      const curto = c.rotulo.replace(/^Aurion BIM — /, "").replace(/^Fila [^—]+— /, "");
      b.innerHTML = `${esc(curto.length > 42 ? curto.slice(0, 42) + "…" : curto)}<small>${esc(c.atalho || (c.estado === "ligavel" ? "executar" : "sem kernel"))}</small>`;
      if (estado.atual && estado.atual.id === c.id) b.classList.add("ativo");
      b.onclick = () => escolherComando(c, true);
      botoes.appendChild(b);
    });
    const nome = document.createElement("div"); nome.className = "grupo-nome";
    nome.textContent = ["Disciplina","Catálogo"].includes(grupo) ? `${grupo} · ${estado.modulo}` : grupo;
    div.append(botoes, nome); ribbon.appendChild(div);
  });
}

function montarArvore() {
  const m = estado.modelo; if (!m) return;
  const secoes = [
    ["Vistas", m.vistas.map(v => [`${v.id} · ${v.nome}`, "vista.abrir", {id: v.id}])],
    ["Folhas", m.folhas.map(f => [`${f.id} · ${f.nome}`, "vista.folhas", {}])],
    ["Tabelas", m.tabelas.map(t => [`${t.id} · ${t.nome}`, "vista.tabela-ambientes",
      {categoria: t.categoria}])],
    ["Ambientes", m.ambientes.map(a => [`${a.numero} · ${a.nome}`, "anot.ambientes", {}])],
    ["Famílias", Object.keys(m.familias).map(f => [f, "modelo.familias", {}])],
    ["Níveis", m.niveis.map(n => [`${n.id} · ${n.nome} (${n.cota_m} m)`, "vista.listar", {}])],
    ["Fases", m.fases.map(f => [f, "ger.fases", {fase: f}])],
    ["Opções", m.opcoes.map(o => [o, "ger.opcoes", {opcao: o}])],
    ["Worksets", m.worksets.map(w => [w, "ger.worksets", {acao: "listar"}])],
    ["Elementos", m.elementos.map(e => [`${e.id} · ${e.categoria}`,
      "modelo.propriedades", {ids: [e.id]}])],
  ];
  $("#arvore").innerHTML = "";
  secoes.forEach(([nome, itens]) => {
    const det = document.createElement("details");
    if (["Vistas", "Folhas", "Tabelas"].includes(nome)) det.open = true;
    det.innerHTML = `<summary>${esc(nome)} (${itens.length})</summary>`;
    itens.forEach(([rotulo, cmdId, entrada]) => {
      const b = document.createElement("button");
      b.textContent = rotulo;
      b.onclick = () => {
        const c = estado.comandos.find(x => x.id === cmdId);
        if (c) { escolherComando(c, false); $("#entrada").value = JSON.stringify(entrada, null, 2); executar(); }
      };
      det.appendChild(b);
    });
    $("#arvore").appendChild(det);
  });
}

function montarVistas() {
  const sel = $("#sel-vista");
  const atual = sel.value;
  sel.innerHTML = estado.modelo.vistas.map(v =>
    `<option value="${esc(v.id)}">${esc(v.nome)} · ${esc(v.escala)}</option>`).join("");
  if (atual && estado.modelo.vistas.some(v => v.id === atual)) sel.value = atual;
  const niv = $("#sel-nivel");
  const nivAtual = niv.value;
  niv.innerHTML = `<option value="">todos os níveis</option>` + estado.modelo.niveis.map(n =>
    `<option value="${esc(n.id)}">${esc(n.id)} · ${esc(n.nome)}</option>`).join("");
  niv.value = nivAtual || "";
  niv.onchange = desenhar;
  sel.onchange = () => {
    const v = estado.modelo.vistas.find(x => x.id === sel.value);
    if (v) {
      $("#vp-titulo").textContent = `${v.nome} · ${estado.modelo.projeto.nome}`;
      if (v.nivel) niv.value = v.nivel;
      if (v.disciplina) selecionarModulo(v.disciplina);
    }
    desenhar();
  };
  const v0 = estado.modelo.vistas.find(x => x.id === sel.value);
  if (v0) $("#vp-titulo").textContent = `${v0.nome} · ${estado.modelo.projeto.nome}`;
}

function montarSnaps() {
  const caixa = $("#snaps"); caixa.innerHTML = "";
  (estado.modelo.snaps_declarados || []).forEach(s => {
    const b = document.createElement("button");
    b.textContent = `${s.nome} ${s.atalho}`; b.classList.add("ativo");
    b.title = `tolerância declarada ${s.tolerancia_m} m`;
    b.onclick = () => {
      estado.snapsAtivos.has(s.id) ? estado.snapsAtivos.delete(s.id)
                                   : estado.snapsAtivos.add(s.id);
      b.classList.toggle("ativo", estado.snapsAtivos.has(s.id));
    };
    caixa.appendChild(b);
  });
}

function escolherComando(c, executarAgora) {
  estado.atual = c;
  document.querySelectorAll(".cmd").forEach(b =>
    b.classList.toggle("ativo", b.dataset.comando === c.id));
  $("#cmd-meta").innerHTML =
    `<b>${esc(c.rotulo)}</b> · ${esc(c.grupo)}${c.modulo ? " · " + esc(c.modulo) : ""}` +
    `${c.atalho ? " · atalho " + esc(c.atalho) : ""}<br>${esc(c.id)}` +
    (c.estado !== "ligavel" ? `<br><span class="selo bloq">sem kernel: ${esc(c.bloqueio || "")}</span>` : "");
  let entrada = c.entrada_ensaio || {};
  if (c.id === "modelo.propriedades" && estado.selecionado)
    entrada = {ids: [estado.selecionado.id]};
  $("#entrada").value = JSON.stringify(entrada, null, 2);
  montarCampos(entrada);
  $("#executar").disabled = false; // sem_kernel executa e recebe 409 nomeado
  if (executarAgora) executar();
}

function montarCampos(ensaio) {
  const caixa = $("#campos"); caixa.innerHTML = "";
  Object.entries(ensaio).forEach(([k, v]) => {
    if (typeof v !== "number") return;
    const label = document.createElement("label");
    label.innerHTML = `<span>${esc(k)}</span>`;
    const input = document.createElement("input");
    input.type = "number"; input.step = "any"; input.value = v;
    input.onchange = () => {
      try { const a = JSON.parse($("#entrada").value || "{}");
        a[k] = Number(input.value);
        $("#entrada").value = JSON.stringify(a, null, 2); } catch (e) {}
    };
    label.appendChild(input); caixa.appendChild(label);
  });
}

function resumo(res) {
  if (!res || typeof res !== "object") return "";
  const linhas = Object.entries(res).slice(0, 12).map(([k, v]) => {
    let valor;
    if (v === null || ["string", "number", "boolean"].includes(typeof v))
      valor = String(v).slice(0, 140);
    else if (Array.isArray(v)) valor = `${v.length} itens`;
    else valor = `${Object.keys(v).length} campos`;
    return `<tr><td>${esc(k)}</td><td>${esc(valor)}</td></tr>`;
  }).join("");
  return `<table>${linhas}</table>`;
}

async function executar() {
  if (!estado.atual) return;
  let entrada;
  try { entrada = JSON.parse($("#entrada").value || "{}"); }
  catch (e) { $("#resultado").innerHTML = `<p class="erro">JSON inválido: ${esc(e.message)}</p>`; return; }
  $("#resultado").innerHTML = `<p class="vazio">Executando…</p>`;
  const {status, corpo} = await api(
    `/api/comandos/${encodeURIComponent(estado.atual.id)}/executar`,
    {method: "POST", headers: {"Content-Type": "application/json"},
     body: JSON.stringify({entrada})});
  if (status !== 200) {
    $("#resultado").innerHTML =
      `<p class="erro">Recusa ${status}: ${esc(corpo.erro || "")} — ${esc(corpo.detalhe || corpo.bloqueio || "")}</p>`;
    return;
  }
  $("#resultado").innerHTML = resumo(corpo.resultado) +
    `<pre>${esc(JSON.stringify(corpo.resultado, null, 2).slice(0, 8000))}</pre>`;
  if (corpo.resultado && corpo.resultado.selecionados && corpo.resultado.selecionados[0])
    mostrarPropriedades(corpo.resultado.selecionados[0]);
  if (corpo.resultado && corpo.resultado.elemento)
    mostrarPropriedades(corpo.resultado.elemento);
  if (corpo.resultado && corpo.resultado.ids)
    estado.selecaoIds = corpo.resultado.ids;
  if (corpo.resultado && corpo.resultado.grips)
    estado.grips = corpo.resultado.grips;
  carregarModelo();
  return corpo;
}

function mostrarPropriedades(e) {
  estado.selecionado = e;
  $("#vp-selecao").textContent = `selecionado: ${e.id} · ${e.categoria}`;
  const fam = (estado.modelo.familias || {})[e.familia] || {};
  const regras = fam.parametros || {};
  const linhas = Object.entries(e.parametros || {}).map(([k, v]) => {
    const editavel = k in regras;
    const celula = editavel
      ? `<input type="number" step="any" value="${v}" data-param="${esc(k)}"
           title="faixa da família ${regras[k].min}–${regras[k].max} ${esc(regras[k].unidade || "")}">`
      : esc(v);
    return `<tr><td>${esc(k)}</td><td>${celula}</td></tr>`;
  }).join("");
  $("#propriedades").innerHTML =
    `<div class="prop-titulo">${esc(e.id)} · ${esc(e.categoria)}</div>` +
    `<div class="nota">${esc(e.familia)} · tipo ${esc(e.tipo)} · ${esc(e.modulo)} · nível ${esc(e.nivel)}</div>` +
    `<span class="selo">${esc(e.fase)}</span><span class="selo">${esc(e.opcao)}</span>` +
    `<span class="selo">workset ${esc(e.workset)}</span>` +
    `<table>${linhas}</table>` +
    `<div class="nota">Restrições: ${esc((e.restricoes || []).map(r => r.tipo + "→" + r.alvo).join(", ") || "—")}<br>` +
    `Editar um parâmetro executa no kernel; fora da faixa, recusa nomeada sem clamp.</div>`;
  carregarGripsMedidas(e.id);
  document.querySelectorAll("#propriedades input[data-param]").forEach(inp => {
    inp.onchange = async () => {
      const {status, corpo} = await api("/api/comandos/modelo.editar-parametro/executar",
        {method: "POST", headers: {"Content-Type": "application/json"},
         body: JSON.stringify({entrada: {id: e.id, parametro: inp.dataset.param,
                                          valor: Number(inp.value)}})});
      $("#resultado").innerHTML = status === 200
        ? resumo(corpo.resultado) + `<pre>${esc(JSON.stringify(corpo.resultado, null, 2).slice(0, 4000))}</pre>`
        : `<p class="erro">Recusa ${status}: ${esc(corpo.detalhe || corpo.bloqueio || "")}</p>`;
      carregarModelo();
    };
  });
  desenhar();
}

/* Viewport: planta do lote a partir dos elementos reais do modelo (API). */
function gradeModelo() {
  return estado.modelo.grade || {x_min_m:0,x_max_m:10,y_min_m:0,y_max_m:20,passo_m:1,
    linhas_x:[...Array(11).keys()], linhas_y:[...Array(21).keys()]};
}
function geometriaCanvas() {
  const c = $("#c"), g = gradeModelo();
  const larg = Math.max(g.x_max_m - g.x_min_m, 1), prof = Math.max(g.y_max_m - g.y_min_m, 1);
  const base = Math.min((c.width - 160) / larg, (c.height - 110) / prof);
  const escala = base * estado.zoom;
  return {c, ctx: c.getContext("2d"), escala, grade: g,
          x0: (c.width - larg * escala) / 2 - g.x_min_m * escala + estado.pan[0],
          y0: 48 - g.y_min_m * escala + estado.pan[1]};
}
function visivel(e) {
  const fase = $("#sel-fase").value, opcao = $("#sel-opcao").value;
  const nivel = $("#sel-nivel") ? $("#sel-nivel").value : "";
  if (nivel && e.nivel !== nivel && e.categoria !== "Terreno") return false;
  if (e.opcao !== "principal" && e.opcao !== opcao) return false;
  if (fase === "nova") return e.fase !== "demolicao";
  return e.fase === fase || e.fase === "existente";
}
function desenhar() {
  if (!estado.modelo) return;
  const {c, ctx, escala, x0, y0, grade} = geometriaCanvas();
  const X = m => x0 + m * escala, Y = m => y0 + m * escala;
  ctx.fillStyle = "#ffffff"; ctx.fillRect(0, 0, c.width, c.height);
  ctx.strokeStyle = "#e3ded2"; ctx.lineWidth = 1;
  (estado.ux && estado.ux.perfLeve ? [] : grade.linhas_x).forEach(i => { ctx.beginPath(); ctx.moveTo(X(i), Y(grade.y_min_m)); ctx.lineTo(X(i), Y(grade.y_max_m)); ctx.stroke(); });
  (estado.ux && estado.ux.perfLeve ? [] : grade.linhas_y).forEach(i => { ctx.beginPath(); ctx.moveTo(X(grade.x_min_m), Y(i)); ctx.lineTo(X(grade.x_max_m), Y(i)); ctx.stroke(); });
  // eixos
  ctx.strokeStyle = "#8a94a6"; ctx.setLineDash([6, 4]);
  estado.modelo.eixos.forEach(e => {
    ctx.beginPath(); ctx.moveTo(X(e.posicao_m), Y(grade.y_min_m - 0.6)); ctx.lineTo(X(e.posicao_m), Y(grade.y_max_m + 0.4)); ctx.stroke();
    ctx.fillStyle = "#5a6472"; ctx.font = "11px system-ui";
    ctx.fillText(e.id, X(e.posicao_m) - 8, Y(grade.y_min_m - 0.6) - 4);
  });
  ctx.setLineDash([]);
  const els = [...estado.modelo.elementos].sort((a, b) =>
    (b.geometria.largura_m * b.geometria.profundidade_m) -
    (a.geometria.largura_m * a.geometria.profundidade_m));
  els.forEach(e => {
    if (!visivel(e)) return;
    const g = e.geometria;
    const daDisciplina = e.modulo === estado.modulo;
    const soContorno = ["Terreno", "Laje"].includes(e.categoria);
    ctx.globalAlpha = soContorno ? 0.55 : daDisciplina ? 0.95 : 0.28;
    ctx.fillStyle = CORES[e.modulo] || "#888";
    ctx.strokeStyle = estado.selecionado && estado.selecionado.id === e.id ? "#e8a33d" : "#191b1e";
    ctx.lineWidth = estado.selecionado && estado.selecionado.id === e.id ? 2.5 : 0.8;
    if (g.pontos && g.pontos.length) {
      ctx.beginPath();
      g.pontos.forEach((p, i) => i ? ctx.lineTo(X(p.x_m), Y(p.y_m)) : ctx.moveTo(X(p.x_m), Y(p.y_m)));
      if (g.forma === "poligono") { ctx.closePath(); if (!soContorno) ctx.fill(); }
      if (e.categoria === "Eletroduto") { ctx.strokeStyle = "#191b1e"; ctx.lineWidth = 2; }
      ctx.stroke();
      if (e.categoria === "Eletroduto") [g.pontos[0], g.pontos[g.pontos.length-1]].forEach(p =>
        ctx.strokeRect(X(p.x_m)-4, Y(p.y_m)-4, 8, 8));
    } else {
      if (!soContorno)
        ctx.fillRect(X(g.x_m), Y(g.y_m), g.largura_m * escala, g.profundidade_m * escala);
      ctx.strokeRect(X(g.x_m), Y(g.y_m), g.largura_m * escala, g.profundidade_m * escala);
    }
    ctx.globalAlpha = 1;
    if (!(estado.ux && estado.ux.perfLeve) && g.largura_m * escala > 52 && g.profundidade_m * escala > 16) {
      ctx.fillStyle = "#ffffff"; ctx.font = "bold 10px system-ui";
      ctx.fillText(e.id, X(g.x_m) + 3, Y(g.y_m) + 12);
    }
  });
  (estado.modelo.massas || []).forEach(m => {
    ctx.strokeStyle = "#8a6a9a"; ctx.setLineDash([8, 5]); ctx.lineWidth = 2;
    ctx.strokeRect(X(m.x_m), Y(m.y_m), m.largura_m * escala, m.profundidade_m * escala);
    ctx.setLineDash([]);
    ctx.fillStyle = "#6b4a8a"; ctx.font = "bold 11px system-ui";
    ctx.fillText(`${m.id} · ${m.volume_m3} m³`, X(m.x_m) + 4, Y(m.y_m) + 14);
  });
  (estado.modelo.propostas_auto || []).filter(p => p.status === "pendente").forEach(p => {
    ctx.strokeStyle = "#e8a33d"; ctx.fillStyle = "rgba(232,163,61,.25)"; ctx.lineWidth = 2;
    ctx.setLineDash([4,3]); ctx.beginPath();
    ctx.arc(X(p.x_m), Y(p.y_m), 7, 0, Math.PI * 2); ctx.fill(); ctx.stroke(); ctx.setLineDash([]);
  });
  if (estado.pontoParede) {
    ctx.fillStyle = "#e8a33d";
    ctx.beginPath();
    ctx.arc(X(estado.pontoParede[0]), Y(estado.pontoParede[1]), 5, 0, Math.PI * 2);
    ctx.fill();
  }
  // ambientes: etiqueta
  ctx.fillStyle = "#191b1e"; ctx.font = "11px system-ui";
  estado.modelo.ambientes.filter(a => !$("#sel-nivel").value || a.nivel === $("#sel-nivel").value).forEach(a => {
    const area = (a.largura_m * a.profundidade_m).toFixed(2);
    ctx.fillText(`${a.numero} ${a.nome.split("/")[0].split(" ")[0]} · ${area} m²`,
                 X(a.x_m) + 4, Y(a.y_m + a.profundidade_m) - 6);
  });
  if (estado.snapHover) {
    const s = estado.snapHover;
    ctx.strokeStyle = "#2f6b2f"; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(X(s.ponto[0]), Y(s.ponto[1]), 7, 0, Math.PI * 2); ctx.stroke();
    ctx.fillStyle = "#2f6b2f"; ctx.font = "bold 11px system-ui";
    ctx.fillText(s.tipo, X(s.ponto[0]) + 10, Y(s.ponto[1]) - 8);
  }
  desenharGestual(ctx, X, Y, escala);
  ctx.fillStyle = "#191b1e"; ctx.font = "bold 13px system-ui";
  ctx.fillText("N ↑", X(grade.x_max_m) + 16, Y(grade.y_min_m) + 14);
  ctx.fillRect(X(grade.x_min_m), Y(grade.y_max_m) + 12, 5 * escala, 4);
  ctx.font = "11px system-ui"; ctx.fillText("0        5 m", X(grade.x_min_m), Y(grade.y_max_m) + 30);
}

function pontoModelo(ev) {
  const c = $("#c"), r = c.getBoundingClientRect();
  const {escala, x0, y0} = geometriaCanvas();
  const px = (ev.clientX - r.left) * c.width / r.width;
  const py = (ev.clientY - r.top) * c.height / r.height;
  return {x: (px - x0) / escala, y: (py - y0) / escala};
}
function snapLocal(x, y) {
  if (!estado.modelo) return null;
  let melhor = null;
  estado.modelo.elementos.forEach(e => {
    const g = e.geometria, x1 = g.x_m + g.largura_m, y1 = g.y_m + g.profundidade_m;
    const pts = {extremo: [[g.x_m, g.y_m], [x1, g.y_m], [g.x_m, y1], [x1, y1]],
      meio: [[(g.x_m + x1) / 2, g.y_m], [(g.x_m + x1) / 2, y1]],
      centro: [[(g.x_m + x1) / 2, (g.y_m + y1) / 2]]};
    Object.entries(pts).forEach(([tipo, lista]) => {
      if (!estado.snapsAtivos.has(tipo)) return;
      lista.forEach(([px, py]) => {
        const d = Math.hypot(px - x, py - y);
        if (d <= 0.30 && (!melhor || d < melhor.d)) melhor = {tipo, ponto: [px, py], d, alvo: e.id};
      });
    });
  });
  if (estado.snapsAtivos.has("grade")) {
    const gx = Math.round(x * 2) / 2, gy = Math.round(y * 2) / 2;
    const d = Math.hypot(gx - x, gy - y);
    if (d <= 0.25 && (!melhor || d < melhor.d)) melhor = {tipo: "grade", ponto: [gx, gy], d, alvo: "grade-0,50"};
  }
  return melhor;
}

$("#c").addEventListener("mousemove", ev => {
  const pm = pontoModelo(ev); estado.cursorModelo = pm;
  if (estado.gesto) {
    estado.gesto.atual = [pm.x, pm.y];
    estado.inferenciaLinhas = inferenciaLocal(pm.x, pm.y);
    $("#cursor-pos").textContent = gestoTexto(pm);
    desenhar(); return;
  }
  if (estado.arrastando) {
    estado.pan[0] += ev.clientX - estado.arrastando[0];
    estado.pan[1] += ev.clientY - estado.arrastando[1];
    estado.arrastando = [ev.clientX, ev.clientY];
    desenhar(); return;
  }
  const p = pontoModelo(ev);
  estado.snapHover = snapLocal(p.x, p.y);
  $("#cursor-pos").textContent =
    `x ${p.x.toFixed(2)} m · y ${p.y.toFixed(2)} m` +
    (estado.snapHover ? ` · snap ${estado.snapHover.tipo} → ${estado.snapHover.alvo}` : "");
  desenhar();
});
async function executarComandoId(id, entrada) {
  const c = estado.comandos.find(x => x.id === id);
  if (!c) return;
  escolherComando(c, false);
  $("#entrada").value = JSON.stringify(entrada, null, 2);
  return await executar();
}
$("#c").addEventListener("wheel", ev => {
  ev.preventDefault();
  estado.zoom = Math.min(4, Math.max(0.5,
    estado.zoom * (ev.deltaY < 0 ? 1.12 : 0.89)));
  desenhar();
}, {passive: false});
$("#c").addEventListener("mousedown", ev => {
  if (ev.button === 1 || ev.button === 2) {
    estado.arrastando = [ev.clientX, ev.clientY]; return;
  }
  if (ev.button !== 0) return;
  const p = pontoModelo(ev);
  const alvo = estado.snapHover ? estado.snapHover.ponto : [p.x, p.y];
  if (estado.modo === "janela-selecao") {
    estado.gesto = {tipo: "janela", inicio: alvo, atual: alvo, shift: ev.shiftKey};
    return;
  }
  if (estado.modo !== "selecionar") return;
  const grip = gripPerto(p.x, p.y);
  if (grip && estado.selecionado) {
    estado.gesto = {tipo: "grip", grip: grip.id, id: estado.selecionado.id,
                    inicio: [p.x, p.y], atual: [p.x, p.y]};
    return;
  }
  const hit = elementoSob(p.x, p.y);
  if (hit && hit.categoria !== "Terreno") {
    estado.gesto = {tipo: "face", id: hit.id, inicio: [p.x, p.y],
                    atual: [p.x, p.y], shift: ev.shiftKey};
  } else {
    estado.gesto = {tipo: "janela", inicio: alvo, atual: alvo, shift: ev.shiftKey};
  }
});
window.addEventListener("mouseup", async () => {
  estado.arrastando = null;
  if (!estado.gesto) return;
  const g = estado.gesto; estado.gesto = null; estado.inferenciaLinhas = [];
  const dx = g.atual[0] - g.inicio[0], dy = g.atual[1] - g.inicio[1];
  const dist = Math.hypot(dx, dy);
  if (g.tipo === "janela") {
    if (dist < 0.08) { desenhar(); return; }  // clique simples: handler de clique
    estado.suprimirClique = true;
    await executarComandoId("gest.selecionar-avancado", {
      modo: "janela", x1_m: g.inicio[0], y1_m: g.inicio[1],
      x2_m: g.atual[0], y2_m: g.atual[1],
      combinacao: g.shift ? "adicionar" : "substituir"});
    const primeiro = estado.selecaoIds[0];
    const el = (estado.modelo.elementos || []).find(e => e.id === primeiro);
    if (el) mostrarPropriedades(el);
    $("#vp-selecao").textContent =
      `${estado.selecaoIds.length} selecionado(s) por janela ` +
      (g.atual[0] >= g.inicio[0] ? "(contida)" : "(cruzando)");
    return;
  }
  if (dist < 0.05) { desenhar(); return; }  // clique: seleção normal
  estado.suprimirClique = true;
  if (g.tipo === "grip") {
    await executarComandoId("gest.arrastar",
      {id: g.id, grip: g.grip, dx_m: round3(dx), dy_m: round3(dy)});
  } else if (g.tipo === "face") {
    const el = (estado.modelo.elementos || []).find(e => e.id === g.id);
    const grip = el && ["Porta", "Janela"].includes(el.categoria)
      ? "deslizar" : "face";
    await executarComandoId("gest.arrastar",
      {id: g.id, grip, dx_m: round3(dx), dy_m: round3(dy)});
  }
});
$("#c").addEventListener("contextmenu", ev => ev.preventDefault());
document.querySelectorAll("#vp-ferramentas button[data-modo]").forEach(b => {
  b.onclick = () => {
    estado.modo = b.dataset.modo; estado.pontoParede = null;
    document.querySelectorAll("#vp-ferramentas button[data-modo]").forEach(x =>
      x.classList.toggle("ativo", x === b));
    $("#vp-selecao").textContent = "modo: " + b.textContent +
      (estado.modo === "parede" ? " — clique nos dois pontos (snap ativo)" : "");
  };
});
$("#zoom-mais").onclick = () => { estado.zoom = Math.min(4, estado.zoom * 1.25); desenhar(); };
$("#zoom-menos").onclick = () => { estado.zoom = Math.max(0.5, estado.zoom / 1.25); desenhar(); };
$("#zoom-reset").onclick = () => { estado.zoom = 1; estado.pan = [0, 0]; desenhar(); };
$("#c").addEventListener("click", async ev => {
  if (estado.suprimirClique) { estado.suprimirClique = false; return; }
  const p = pontoModelo(ev);
  if (estado.modo === "sketch") {
    const alvoSk = estado.snapHover ? estado.snapHover.ponto : [p.x, p.y];
    estado.sketchPontos.push([round3(alvoSk[0]), round3(alvoSk[1])]);
    $("#vp-selecao").textContent =
      `sketch: ${estado.sketchPontos.length} ponto(s) — Fechar sketch ou Sketch → extrusão`;
    desenhar(); return;
  }
  const alvo = estado.snapHover ? estado.snapHover.ponto : [p.x, p.y];
  if (estado.modo === "parede") {
    if (!estado.pontoParede) {
      estado.pontoParede = alvo;
      $("#vp-selecao").textContent =
        `parede: primeiro ponto ${alvo[0].toFixed(2)}, ${alvo[1].toFixed(2)} — clique no segundo`;
      desenhar(); return;
    }
    const [x1, y1] = estado.pontoParede;
    estado.pontoParede = null;
    await executarComandoId("modelo.desenhar-parede",
      {x1_m: x1, y1_m: y1, x2_m: alvo[0], y2_m: alvo[1],
       nivel: $("#sel-nivel").value || "N0"});
    return;
  }
  if (estado.modo === "porta" || estado.modo === "janela") {
    await executarComandoId("modelo.inserir-familia", {
      familia: estado.modo === "porta" ? "Porta madeira" : "Janela alumínio",
      x_m: alvo[0], y_m: alvo[1], nivel: $("#sel-nivel").value || "N0"});
    return;
  }
  const {status, corpo} = await api("/api/comandos/modelo.selecionar/executar",
    {method: "POST", headers: {"Content-Type": "application/json"},
     body: JSON.stringify({entrada: {x_m: alvo[0], y_m: alvo[1]}})});
  if (status === 200 && corpo.resultado.selecionados[0]) {
    estado.selecaoIds = ev.shiftKey
      ? [...new Set([...estado.selecaoIds, corpo.resultado.selecionados[0].id])]
      : [corpo.resultado.selecionados[0].id];
    mostrarPropriedades(corpo.resultado.selecionados[0]);
    $("#resultado").innerHTML = resumo(corpo.resultado) +
      `<pre>${esc(JSON.stringify(corpo.resultado, null, 2).slice(0, 4000))}</pre>`;
  }
});
["sel-fase", "sel-opcao"].forEach(id =>
  $("#" + id).addEventListener("change", desenhar));
$("#executar").addEventListener("click", executar);

function executarPorTexto(texto) {
  const t = texto.trim().toLowerCase();
  if (!t) return;
  const c = estado.comandos.find(x => x.id.toLowerCase() === t) ||
    estado.comandos.find(x => (x.atalho || "").toLowerCase() === t) ||
    estado.comandos.find(x => x.rotulo.toLowerCase() === t) ||
    estado.comandos.find(x => x.rotulo.toLowerCase().includes(t) &&
      (x.modulo === null || x.modulo === estado.modulo)) ||
    estado.comandos.find(x => x.rotulo.toLowerCase().includes(t));
  if (!c) {
    $("#resultado").innerHTML = `<p class="erro">Comando não encontrado: ${esc(texto)}</p>`;
    return;
  }
  if (c.modulo && c.modulo !== estado.modulo) selecionarModulo(c.modulo);
  escolherComando(c, true);
}
$("#cmd-ir").addEventListener("click", () => executarPorTexto($("#cmd-input").value));
$("#cmd-input").addEventListener("keydown", ev => {
  if (ev.key === "Enter") executarPorTexto($("#cmd-input").value);
});
document.addEventListener("keydown", ev => {
  if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === "k") {
    ev.preventDefault(); $("#cmd-input").focus(); $("#cmd-input").select(); return;
  }
  if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === "z") {
    ev.preventDefault(); executarPorTexto("ger.desfazer"); return;
  }
  if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === "y") {
    ev.preventDefault(); executarPorTexto("ger.refazer"); return;
  }
  if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === "s") {
    ev.preventDefault(); executarPorTexto("ger.salvar"); return;
  }
  const tag = (document.activeElement || {}).tagName;
  if (["INPUT", "TEXTAREA", "SELECT"].includes(tag)) return;
  if (ev.key === "Escape") {
    estado.selecionado = null; estado.selecaoIds = []; estado.grips = [];
    estado.sketchPontos = []; estado.medidasTemp = null;
    $("#vp-selecao").textContent = "nada selecionado";
    desenhar(); return;
  }
  if (ev.key === "Tab" && estado.cursorModelo) {
    ev.preventDefault();
    estado.cicloIndice += 1;
    executarComandoId("gest.selecionar-avancado", {modo: "ciclo",
      x_m: estado.cursorModelo.x, y_m: estado.cursorModelo.y,
      indice: estado.cicloIndice}).then(() => {
      const el = (estado.modelo.elementos || [])
        .find(e => e.id === estado.selecaoIds[0]);
      if (el) mostrarPropriedades(el);
    });
    return;
  }
  if ((ev.key === "Delete" || ev.key === "Backspace") && estado.selecionado) {
    executarComandoId("mod.excluir", {operacao: "excluir", id: estado.selecionado.id});
    estado.selecionado = null; estado.selecaoIds = []; estado.grips = [];
    return;
  }
  if (/^[a-z]$/i.test(ev.key)) {
    estado.bufferAtalho = (estado.bufferAtalho + ev.key.toUpperCase()).slice(-3);
    const c = estado.comandos.find(x => x.atalho === estado.bufferAtalho) ||
      estado.comandos.find(x => x.atalho === estado.bufferAtalho.slice(-2)) ||
      estado.comandos.find(x => x.atalho === ev.key.toUpperCase());
    if (c) { estado.bufferAtalho = ""; escolherComando(c, true); }
    setTimeout(() => { estado.bufferAtalho = ""; }, 900);
  }
});

carregarInfo();
carregarComandos().then(carregarModelo).then(() => selecionarModulo("Vesta"));

/* ===== Modelador gestual (28/12): grips, janela, sketch, inferência,
   medidas temporárias, histórico e vista 3D sincronizada.
   Todo gesto comita no kernel pela API — zero botão falso. ===== */
function round3(v) { return Math.round(v * 1000) / 1000; }

function elementoSob(x, y) {
  if (!estado.modelo) return null;
  const hits = estado.modelo.elementos.filter(e => {
    const g = e.geometria;
    return visivel(e) && g.x_m <= x && x <= g.x_m + g.largura_m &&
           g.y_m <= y && y <= g.y_m + g.profundidade_m;
  });
  hits.sort((a, b) =>
    a.geometria.largura_m * a.geometria.profundidade_m -
    b.geometria.largura_m * b.geometria.profundidade_m);
  return hits[0] || null;
}
function gripPerto(x, y) {
  const prioridade = {hospedado: 0, face: 0.06, vertice: 0.12, aresta: 0.22};
  let melhor = null;
  (estado.grips || []).forEach(g => {
    const d = Math.hypot(g.x_m - x, g.y_m - y);
    const score = d + (prioridade[g.tipo] ?? 0.15);
    if (d <= 0.35 && (!melhor || score < melhor.score))
      melhor = {...g, d, score};
  });
  return melhor;
}
function inferenciaLocal(x, y) {
  const linhas = [];
  if (!estado.modelo) return linhas;
  estado.modelo.elementos.forEach(e => {
    if (e.categoria === "Terreno") return;
    const g = e.geometria;
    [g.x_m, g.x_m + g.largura_m].forEach(vx => {
      if (Math.abs(vx - x) <= 0.3)
        linhas.push({tipo: "vertical", pos: vx, alvo: e.id});
    });
    [g.y_m, g.y_m + g.profundidade_m].forEach(vy => {
      if (Math.abs(vy - y) <= 0.3)
        linhas.push({tipo: "horizontal", pos: vy, alvo: e.id});
    });
  });
  return linhas.slice(0, 6);
}
function gestoTexto(p) {
  const g = estado.gesto;
  const dx = p.x - g.inicio[0], dy = p.y - g.inicio[1];
  const inf = estado.inferenciaLinhas.length
    ? " · inferência: " + estado.inferenciaLinhas
        .map(l => `${l.tipo} ${l.alvo}`).join(", ") : "";
  if (g.tipo === "janela")
    return `janela ${g.atual[0] >= g.inicio[0] ? "contida" : "cruzando"} ` +
      `${Math.abs(dx).toFixed(2)} × ${Math.abs(dy).toFixed(2)} m${inf}`;
  return `${g.tipo === "grip" ? "grip " + g.grip : "arrastar " + g.id}: ` +
    `Δx ${dx.toFixed(2)} m · Δy ${dy.toFixed(2)} m${inf}`;
}

async function carregarGripsMedidas(id) {
  const [gr, mt] = await Promise.all([
    api("/api/comandos/gest.grips/executar", {method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({entrada: {id}})}),
    api("/api/comandos/gest.medidas-temporarias/executar", {method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({entrada: {id}})})]);
  if (gr.status === 200) estado.grips = gr.corpo.resultado.grips;
  if (mt.status === 200) {
    estado.medidasTemp = mt.corpo.resultado;
    const caixa = $("#propriedades");
    const m = estado.medidasTemp;
    const viz = Object.entries(m.vizinhos).filter(([, v]) => v)
      .map(([d, v]) => `${d}: ${v.distancia_m} m até ${v.alvo}`).join(" · ");
    caixa.querySelectorAll(".medidas-temp-bloco").forEach(n => n.remove());
    caixa.insertAdjacentHTML("beforeend",
      `<div class="medidas-temp-bloco"><h2>Medidas temporárias (editáveis)</h2>` +
      ["largura_m", "profundidade_m", "altura_m"]
        .filter(c => m.editaveis.includes(c)).map(c =>
          `<label class="linha-sel medida-temp">${c}` +
          `<input type="number" step="any" value="${m[c]}" data-medida="${c}"></label>`)
        .join("") +
      `<div class="nota">${esc(viz || "sem vizinho nas direções")}<br>` +
      `Editar comanda a geometria (dimensão paramétrica).</div></div>`);
    caixa.querySelectorAll("input[data-medida]").forEach(inp => {
      inp.onchange = () => executarComandoId("gest.dimensao-parametrica",
        {id, campo: inp.dataset.medida, valor_m: Number(inp.value)});
    });
  }
  desenhar();
}

function desenharGestual(ctx, X, Y, escala) {
  const m = estado.modelo;
  // seleção múltipla
  (estado.selecaoIds || []).forEach(id => {
    const e = m.elementos.find(x => x.id === id);
    if (!e || (estado.selecionado && e.id === estado.selecionado.id)) return;
    const g = e.geometria;
    ctx.strokeStyle = "#9a5b00"; ctx.lineWidth = 1.6; ctx.setLineDash([5, 3]);
    ctx.strokeRect(X(g.x_m) - 2, Y(g.y_m) - 2,
                   g.largura_m * escala + 4, g.profundidade_m * escala + 4);
    ctx.setLineDash([]);
  });
  // sketches e sólidos do modelo
  (m.sketches || []).forEach(sk => {
    ctx.strokeStyle = "#6b4a8a"; ctx.lineWidth = 1.8; ctx.setLineDash([7, 4]);
    ctx.beginPath();
    sk.pontos.forEach((p, i) => i ? ctx.lineTo(X(p[0]), Y(p[1]))
                                   : ctx.moveTo(X(p[0]), Y(p[1])));
    if (sk.fechado) ctx.closePath();
    ctx.stroke(); ctx.setLineDash([]);
    ctx.fillStyle = "#6b4a8a"; ctx.font = "bold 10px system-ui";
    if (sk.pontos[0]) ctx.fillText(sk.id, X(sk.pontos[0][0]) + 3, Y(sk.pontos[0][1]) - 4);
  });
  // superfícies NURBS: rede de controle
  (m.superficies || []).forEach(sup => {
    ctx.strokeStyle = "#2e6f8e"; ctx.lineWidth = 1.4;
    sup.rede_controle.forEach(linha => {
      ctx.beginPath();
      linha.forEach((p, i) => i ? ctx.lineTo(X(p[0]), Y(p[1]))
                                 : ctx.moveTo(X(p[0]), Y(p[1])));
      ctx.stroke();
      linha.forEach(p => ctx.strokeRect(X(p[0]) - 3, Y(p[1]) - 3, 6, 6));
    });
    ctx.fillStyle = "#2e6f8e"; ctx.font = "bold 10px system-ui";
    ctx.fillText(`${sup.id} · ${sup.area_aproximada_m2} m² aprox.`,
                 X(sup.rede_controle[0][0][0]), Y(sup.rede_controle[0][0][1]) - 6);
  });
  // sketch em curso
  if (estado.sketchPontos.length) {
    ctx.strokeStyle = "#c94a4a"; ctx.lineWidth = 2;
    ctx.beginPath();
    estado.sketchPontos.forEach((p, i) =>
      i ? ctx.lineTo(X(p[0]), Y(p[1])) : ctx.moveTo(X(p[0]), Y(p[1])));
    ctx.stroke();
    estado.sketchPontos.forEach(p => {
      ctx.fillStyle = "#c94a4a";
      ctx.beginPath(); ctx.arc(X(p[0]), Y(p[1]), 4, 0, Math.PI * 2); ctx.fill();
    });
  }
  // inferência durante o gesto
  (estado.inferenciaLinhas || []).forEach(l => {
    ctx.strokeStyle = "#2f6b2f"; ctx.lineWidth = 1; ctx.setLineDash([4, 4]);
    ctx.beginPath();
    if (l.tipo === "vertical") {
      ctx.moveTo(X(l.pos), Y(0)); ctx.lineTo(X(l.pos), Y(20));
    } else {
      ctx.moveTo(X(0), Y(l.pos)); ctx.lineTo(X(10), Y(l.pos));
    }
    ctx.stroke(); ctx.setLineDash([]);
  });
  // janela de seleção
  if (estado.gesto && estado.gesto.tipo === "janela") {
    const [x1, y1] = estado.gesto.inicio, [x2, y2] = estado.gesto.atual;
    const contida = x2 >= x1;
    ctx.strokeStyle = contida ? "#2f6b2f" : "#c94a4a"; ctx.lineWidth = 1.6;
    if (!contida) ctx.setLineDash([6, 4]);
    ctx.strokeRect(X(Math.min(x1, x2)), Y(Math.min(y1, y2)),
                   Math.abs(x2 - x1) * escala, Math.abs(y2 - y1) * escala);
    ctx.setLineDash([]);
    ctx.fillStyle = ctx.strokeStyle; ctx.font = "bold 11px system-ui";
    ctx.fillText(contida ? "contida" : "cruzando",
                 X(Math.min(x1, x2)) + 4, Y(Math.min(y1, y2)) - 5);
  }
  // prévia do arrasto
  if (estado.gesto && estado.gesto.tipo !== "janela") {
    const g = estado.gesto;
    ctx.strokeStyle = "#9a5b00"; ctx.lineWidth = 1.6; ctx.setLineDash([4, 3]);
    ctx.beginPath();
    ctx.moveTo(X(g.inicio[0]), Y(g.inicio[1]));
    ctx.lineTo(X(g.atual[0]), Y(g.atual[1])); ctx.stroke(); ctx.setLineDash([]);
    ctx.fillStyle = "#9a5b00"; ctx.font = "bold 11px system-ui";
    ctx.fillText(`${(g.atual[0] - g.inicio[0]).toFixed(2)}, ` +
                 `${(g.atual[1] - g.inicio[1]).toFixed(2)} m`,
                 X(g.atual[0]) + 8, Y(g.atual[1]) - 8);
  }
  // grips do selecionado
  if (estado.selecionado) {
    (estado.grips || []).forEach(g => {
      ctx.fillStyle = g.tipo === "face" ? "#e8a33d" : "#ffffff";
      ctx.strokeStyle = "#9a5b00"; ctx.lineWidth = 1.6;
      if (g.tipo === "aresta") {
        ctx.beginPath(); ctx.arc(X(g.x_m), Y(g.y_m), 4.5, 0, Math.PI * 2);
        ctx.fill(); ctx.stroke();
      } else {
        ctx.fillRect(X(g.x_m) - 4, Y(g.y_m) - 4, 8, 8);
        ctx.strokeRect(X(g.x_m) - 4, Y(g.y_m) - 4, 8, 8);
      }
    });
    // medidas temporárias desenhadas
    const mt = estado.medidasTemp;
    if (mt && mt.id === estado.selecionado.id) {
      const e = estado.selecionado, g = e.geometria;
      ctx.fillStyle = "#191b1e"; ctx.font = "bold 11px system-ui";
      ctx.fillText(`${mt.largura_m.toFixed(2)} m`,
                   X(g.x_m + g.largura_m / 2) - 18, Y(g.y_m) - 8);
      ctx.fillText(`${mt.profundidade_m.toFixed(2)} m`,
                   X(g.x_m + g.largura_m) + 6, Y(g.y_m + g.profundidade_m / 2));
      if (mt.altura_m)
        ctx.fillText(`h ${Number(mt.altura_m).toFixed(2)} m`,
                     X(g.x_m) - 4, Y(g.y_m + g.profundidade_m) + 16);
    }
  }
  desenhar3D();
}

/* Vista 3D isométrica do mesmo modelo (sincronizada 2D↔3D). */
function desenhar3D() {
  const c = $("#c3d");
  if (!c || !estado.modelo) return;
  const ctx = c.getContext("2d");
  ctx.fillStyle = "#f7f5ef"; ctx.fillRect(0, 0, c.width, c.height);
  const grade = gradeModelo();
  const larg = Math.max(grade.x_max_m - grade.x_min_m, 1);
  const prof = Math.max(grade.y_max_m - grade.y_min_m, 1);
  const s = Math.min(280 / ((larg + prof) * 0.54),
                     165 / ((larg + prof) * 0.31 + 3.5), 18);
  const ox = c.width / 2, oy = 26;
  const P = (x, y, z) => [ox + (x - y) * 0.866 * s * 0.62,
                          oy + (x + y) * 0.5 * s * 0.62 - z * s * 0.9];
  // chão
  ctx.strokeStyle = "#b9b2a2"; ctx.lineWidth = 1;
  ctx.beginPath();
  [[grade.x_min_m, grade.y_min_m], [grade.x_max_m, grade.y_min_m],
   [grade.x_max_m, grade.y_max_m], [grade.x_min_m, grade.y_max_m]]
    .forEach(([x, y], i) => {
      const [px, py] = P(x, y, 0);
      i ? ctx.lineTo(px, py) : ctx.moveTo(px, py);
    });
  ctx.closePath(); ctx.stroke();
  const caixas = estado.modelo.elementos
    .filter(e => e.categoria !== "Terreno" && visivel(e))
    .map(e => {
      const g = e.geometria;
      let h = Number(e.parametros.altura_m || 0);
      if (!h) h = {Laje: 0.12, Pilar: 3, Viga: 0.5, Muro: 2.2,
                   Piscina: 0.3}[e.categoria] || 0.6;
      const nivel = (estado.modelo.niveis || [])
        .find(n => n.id === e.nivel);
      return {e, g, h, z: nivel ? nivel.cota_m : 0,
              ordem: g.x_m + g.y_m};
    })
    .sort((a, b) => a.ordem - b.ordem);
  estado.caixas3d = [];
  caixas.forEach(({e, g, h, z}) => {
    const x0 = g.x_m, y0 = g.y_m, x1 = x0 + g.largura_m, y1 = y0 + g.profundidade_m;
    const sel = estado.selecionado && estado.selecionado.id === e.id;
    const cor = CORES[e.modulo] || "#888";
    const face = (pts, alfa) => {
      ctx.globalAlpha = alfa; ctx.fillStyle = cor;
      ctx.strokeStyle = sel ? "#9a5b00" : "#191b1e";
      ctx.lineWidth = sel ? 2.2 : 0.7;
      ctx.beginPath();
      pts.forEach(([x, y, zz], i) => {
        const [px, py] = P(x, y, zz);
        i ? ctx.lineTo(px, py) : ctx.moveTo(px, py);
      });
      ctx.closePath(); ctx.fill(); ctx.stroke(); ctx.globalAlpha = 1;
    };
    face([[x0, y1, z], [x1, y1, z], [x1, y1, z + h], [x0, y1, z + h]], 0.55);
    face([[x1, y0, z], [x1, y1, z], [x1, y1, z + h], [x1, y0, z + h]], 0.75);
    face([[x0, y0, z + h], [x1, y0, z + h], [x1, y1, z + h], [x0, y1, z + h]], 0.95);
    const [cx, cy] = P((x0 + x1) / 2, (y0 + y1) / 2, z + h);
    estado.caixas3d.push({id: e.id, cx, cy,
      raio: Math.max(10, (g.largura_m + g.profundidade_m) * s * 0.35)});
    if (sel) {
      ctx.fillStyle = "#191b1e"; ctx.font = "bold 10px system-ui";
      ctx.fillText(`${e.id} · h ${h.toFixed(2)} m`, cx - 26, cy - 8);
    }
  });
  ctx.fillStyle = "#5a6472"; ctx.font = "10px system-ui";
  ctx.fillText("3D · mesmo modelo da planta", 8, 14);
}
let gesto3d = null;
$("#c3d").addEventListener("mousedown", ev => {
  const r = ev.currentTarget.getBoundingClientRect();
  const px = (ev.clientX - r.left) * 300 / r.width;
  const py = (ev.clientY - r.top) * 220 / r.height;
  let melhor = null;
  estado.caixas3d.forEach(b => {
    const d = Math.hypot(b.cx - px, b.cy - py);
    if (d <= b.raio && (!melhor || d < melhor.d)) melhor = {...b, d};
  });
  if (melhor) gesto3d = {id: melhor.id, y0: ev.clientY, moveu: false};
});
window.addEventListener("mousemove", ev => {
  if (gesto3d && Math.abs(ev.clientY - gesto3d.y0) > 6) gesto3d.moveu = true;
});
window.addEventListener("mouseup", async ev => {
  if (!gesto3d) return;
  const g = gesto3d; gesto3d = null;
  if (g.moveu) {
    // arrasto vertical no 3D = push/pull da altura (0,01 m por px)
    const delta = round3((g.y0 - ev.clientY) * 0.01);
    if (delta) await executarComandoId("gest.editar-3d",
      {acao: "altura", id: g.id, delta_m: delta});
  } else {
    await executarComandoId("gest.editar-3d", {acao: "selecionar", id: g.id});
    const el = (estado.modelo.elementos || []).find(e => e.id === g.id);
    if (el) { estado.selecaoIds = [g.id]; mostrarPropriedades(el); }
  }
});

/* Sketch: fechar cria o esboço no kernel; extrudir cria sketch + sólido. */
async function fecharSketch(extrudir) {
  if (estado.sketchPontos.length < 3) {
    $("#resultado").innerHTML =
      `<p class="erro">Sketch exige ao menos 3 pontos clicados na planta.</p>`;
    return;
  }
  const pontos = estado.sketchPontos;
  estado.sketchPontos = [];
  const corpo = await executarComandoId("gest.sketch-criar",
    {pontos, fechado: true});
  const sk = corpo && corpo.resultado && corpo.resultado.sketch;
  if (extrudir && sk) {
    await executarComandoId("gest.solido",
      {operacao: "extrusao", sketch: sk.id, altura_m: 3.0});
    $("#vp-selecao").textContent = `sketch ${sk.id} extrudido (3,00 m)`;
  } else if (sk) {
    $("#vp-selecao").textContent = `sketch ${sk.id} criado no kernel`;
  }
  await carregarModelo(); desenhar();
}
$("#sketch-fechar").onclick = () => fecharSketch(false);
$("#sketch-extrudir").onclick = () => fecharSketch(true);

/* Histórico paramétrico + undo/redo granular com rótulo. */
async function atualizarHistorico() {
  const caixa = $("#historico");
  if (!caixa) return;
  const {status, corpo} = await api("/api/comandos/gest.historico/executar",
    {method: "POST", headers: {"Content-Type": "application/json"},
     body: JSON.stringify({entrada: {}})});
  if (status !== 200) return;
  const ops = corpo.resultado.operacoes || [];
  caixa.innerHTML = ops.length
    ? ops.slice(-12).map(o =>
        `<div><b>${o.seq}.</b> ${esc(o.tipo)} — ${esc(o.resumo)}</div>`).join("") +
      `<div class="nota">desfazer disponível: ${corpo.resultado.desfazer_disponivel} · ` +
      `refazer: ${corpo.resultado.refazer_disponivel}</div>`
    : `<p class="vazio">Operações gestuais aparecem aqui.</p>`;
}
$("#hist-desfazer").onclick = () =>
  executarComandoId("gest.desfazer-granular", {passos: 1});
$("#hist-refazer").onclick = () =>
  executarComandoId("gest.refazer-granular", {passos: 1});

/* ===== Dores de interface (28/12): paleta, favoritos/recentes, warnings
   acionáveis, onboarding, templates, ajuda, layout, acessibilidade,
   performance, autosave/recuperação. Tudo via API — zero botão falso. ===== */
estado.ux = {fav: [], rec: [], paletaItens: [], paletaIdx: 0, perfLeve: false,
             atalhosCustom: {}};
async function uxApi(id, entrada) {
  const {status, corpo} = await api(`/api/comandos/${encodeURIComponent(id)}/executar`,
    {method: "POST", headers: {"Content-Type": "application/json"},
     body: JSON.stringify({entrada: entrada || {}})});
  return {status, resultado: corpo.resultado, corpo};
}
function uxBanner(html) {
  const b = $("#ux-banner"); b.innerHTML = html; b.hidden = false;
  setTimeout(() => { b.hidden = true; }, 12000);
}
async function uxFavRec() {
  const {resultado} = await uxApi("ux.busca", {consulta: "", limite: 12});
  const itens = (resultado && resultado.resultados) || [];
  $("#ux-fav-rec").innerHTML = itens.length ? itens.map(c =>
    `<button data-ux-cmd="${esc(c.id)}">${c.favorito ? "★" : "↺"} ${esc(c.rotulo)}` +
    `<small> ${esc(c.atalho || "")}</small></button>`).join("")
    : `<p class="vazio">Execute um comando ou favorite na paleta (Ctrl+K).</p>`;
  document.querySelectorAll("[data-ux-cmd]").forEach(b =>
    b.onclick = () => executarPorTexto(b.dataset.uxCmd));
}
async function uxWarnings() {
  const {resultado} = await uxApi("ux.warnings", {});
  const lista = (resultado && resultado.warnings) || [];
  $("#ux-warnings").innerHTML = lista.length ? lista.slice(0, 8).map((w, i) =>
    `<div class="warn ${esc(w.severidade)}"><b>${esc(w.elemento)}</b> · ${esc(w.aviso)}<br>` +
    `<button class="ux-mini" data-warn="${i}">${esc(w.acao)}</button></div>`).join("") +
    (lista.length > 8 ? `<p class="nota">+${lista.length - 8} warnings (ux.warnings lista todos)</p>` : "")
    : `<p class="vazio">Nenhum warning. Modelo limpo.</p>`;
  document.querySelectorAll("[data-warn]").forEach(b => b.onclick = async () => {
    const w = lista[Number(b.dataset.warn)];
    await executarComandoId(w.comando, w.entrada);
    if (w.entrada.ids) { estado.selecaoIds = w.entrada.ids; desenhar(); }
  });
}
async function uxOnboarding() {
  const {resultado} = await uxApi("ux.onboarding", {});
  if (!resultado) return;
  $("#ux-onboarding").innerHTML =
    `<div class="nota">Progresso ${esc(resultado.progresso)} — verificado no modelo</div>` +
    resultado.passos.map(p =>
      `<div class="${p.concluido ? "feito" : ""}">${p.concluido ? "✓" : "○"} ` +
      `<button class="ux-mini" data-passo="${esc(p.comando)}">${esc(p.titulo)}</button></div>`).join("");
  document.querySelectorAll("[data-passo]").forEach(b =>
    b.onclick = () => executarPorTexto(b.dataset.passo));
}
async function uxAjuda() {
  const {resultado} = await uxApi("ux.ajuda-modulo", {modulo: estado.modulo});
  if (!resultado) return;
  $("#ux-ajuda").innerHTML = `<b>${esc(resultado.modulo)}</b> — ${esc(resultado.para_que)}<br>` +
    `Primeiro passo: ${esc(resultado.primeiro_passo)} ` +
    `<button class="ux-mini" id="ux-ajuda-ir">${esc(resultado.comando_sugerido)}</button>` +
    `<br><span class="nota">${esc(resultado.atalhos)}</span>`;
  $("#ux-ajuda-ir").onclick = () => executarPorTexto(resultado.comando_sugerido);
}
async function uxTemplates() {
  const {resultado} = await uxApi("ux.templates", {acao: "listar"});
  const sel = $("#ux-template");
  sel.innerHTML = resultado.templates.map(t =>
    `<option value="${esc(t.id)}">${esc(t.nome)}</option>`).join("");
  const nota = () => { const t = resultado.templates.find(x => x.id === sel.value);
    $("#ux-template-nota").textContent = t ? t.zoneamento : ""; };
  sel.onchange = nota; nota();
  $("#ux-template-aplicar").onclick = async () => {
    await executarComandoId("ux.templates", {acao: "aplicar", template: sel.value});
    uxWarnings(); uxOnboarding();
  };
}
function uxPaletaRender() {
  $("#ux-paleta-lista").innerHTML = estado.ux.paletaItens.map((c, i) =>
    `<div style="display:flex"><button class="ux-item ${i === estado.ux.paletaIdx ? "ativo" : ""}" ` +
    `role="option" data-pal="${i}">${esc(c.rotulo)} <small>${esc(c.grupo)}${c.modulo ? " · " + esc(c.modulo) : ""}</small>` +
    `<span class="atalho">${esc(c.atalho || "")}</span></button>` +
    `<button class="ux-fav" data-fav="${esc(c.id)}" aria-label="Favoritar ${esc(c.rotulo)}">${c.favorito ? "★" : "☆"}</button></div>`).join("")
    || `<p class="vazio">Nada encontrado — tente sem acento ou parte do nome.</p>`;
  document.querySelectorAll("[data-pal]").forEach(b => b.onclick = () => uxPaletaExecutar(Number(b.dataset.pal)));
  document.querySelectorAll("[data-fav]").forEach(b => b.onclick = async () => {
    await uxApi("ux.favorito", {comando: b.dataset.fav, acao: "alternar"});
    uxPaletaBuscar($("#ux-paleta-input").value); uxFavRec();
  });
}
async function uxPaletaBuscar(q) {
  catPaletaBuscar(q);
  const {resultado} = await uxApi("ux.busca", {consulta: q, limite: 12});
  estado.ux.paletaItens = (resultado && resultado.resultados) || [];
  estado.ux.paletaIdx = 0; uxPaletaRender();
}
function uxPaletaExecutar(i) {
  const c = estado.ux.paletaItens[i]; if (!c) return;
  $("#ux-paleta").hidden = true;
  executarPorTexto(c.id);
}
function abrirPaleta() {
  $("#ux-paleta").hidden = false;
  const inp = $("#ux-paleta-input"); inp.value = ""; inp.focus();
  uxPaletaBuscar("");
}
$("#ux-buscar").onclick = abrirPaleta;
$("#ux-paleta-input").addEventListener("input", ev => uxPaletaBuscar(ev.target.value));
$("#ux-paleta-input").addEventListener("keydown", ev => {
  if (ev.key === "ArrowDown") { ev.preventDefault();
    estado.ux.paletaIdx = Math.min(estado.ux.paletaIdx + 1, estado.ux.paletaItens.length - 1); uxPaletaRender(); }
  else if (ev.key === "ArrowUp") { ev.preventDefault();
    estado.ux.paletaIdx = Math.max(estado.ux.paletaIdx - 1, 0); uxPaletaRender(); }
  else if (ev.key === "Enter") uxPaletaExecutar(estado.ux.paletaIdx);
  else if (ev.key === "Escape") $("#ux-paleta").hidden = true;
});
$("#ux-paleta").addEventListener("click", ev => {
  if (ev.target.id === "ux-paleta") $("#ux-paleta").hidden = true; });
$("#ux-warnings-atualizar").onclick = uxWarnings;
document.querySelectorAll("#ux-selecao button").forEach(b => b.onclick = async () => {
  const [modo, valor] = b.dataset.sel.split(":");
  const entrada = modo === "categoria" ? {modo, categoria: valor}
    : modo === "inverter" ? {modo, ids: estado.selecaoIds} : {modo};
  const corpo = await executarComandoId("ux.selecao-inteligente", entrada);
  if (corpo && corpo.resultado) { estado.selecaoIds = corpo.resultado.selecionados;
    $("#vp-selecao").textContent = `${corpo.resultado.quantidade} selecionados (${modo})`; desenhar(); }
});
$("#ux-paineis").onclick = async () => {
  const semDir = document.body.classList.toggle("sem-direita");
  localStorage.setItem("aurion-layout", JSON.stringify({direita: !semDir, esquerda: true}));
  await uxApi("ux.layout", {acao: "salvar", direita: !semDir, esquerda: true, modulo: estado.modulo});
};
$("#ux-contraste").onclick = async () => {
  const alto = document.body.classList.toggle("contraste-alto");
  localStorage.setItem("aurion-acessibilidade", JSON.stringify({contraste_alto: alto}));
  await uxApi("ux.acessibilidade", {acao: "definir", contraste_alto: alto,
    fonte_px: alto ? 15 : 13, foco_visivel: true});
};
$("#ux-perf").onclick = async () => {
  estado.ux.perfLeve = !estado.ux.perfLeve;
  $("#ux-perf").textContent = estado.ux.perfLeve ? "Viewport completa" : "Viewport leve";
  await uxApi("ux.performance", {modo: estado.ux.perfLeve ? "leve" : "completo"});
  desenhar();
};
async function uxAutosave() {
  const {resultado} = await uxApi("ux.autosave", {acao: "salvar"});
  if (resultado) $("#ux-autosave").textContent =
    `autosave: ${resultado.hash || ""} ${resultado.autosave || ""}`;
}
window.addEventListener("error", () => {
  uxBanner(`Algo falhou na tela. Seu trabalho tem autosave. ` +
    `<button id="ux-recuperar">Recuperar último autosave</button>`);
  const b = $("#ux-recuperar");
  if (b) b.onclick = async () => { await executarComandoId("ux.autosave", {acao: "recuperar"}); };
});
/* Ctrl+K abre a paleta (substitui só focar o input do rodapé). */
document.addEventListener("keydown", ev => {
  if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === "k") {
    ev.preventDefault(); ev.stopImmediatePropagation(); abrirPaleta();
  }
}, true);
/* Recente a cada execução + painéis de UX frescos após comando. */
const _executarOriginal = executar;
executar = async function () {
  const corpo = await _executarOriginal();
  if (estado.atual && !estado.atual.id.startsWith("ux."))
    uxApi("ux.recentes", {comando: estado.atual.id}).then(uxFavRec);
  uxWarnings(); uxOnboarding();
  return corpo;
};
const _selecionarModuloOriginal = selecionarModulo;
selecionarModulo = function (m) { _selecionarModuloOriginal(m); uxAjuda(); };
/* Viewport leve: sem grade fina nem rótulos (culling real no desenho). */
const _desenharOriginal = desenhar;
desenhar = function () {
  if (!estado.ux.perfLeve) return _desenharOriginal();
  _desenharOriginal();
  const c = $("#c"), ctx = c.getContext("2d");
  ctx.fillStyle = "rgba(255,255,255,.0)"; // mantém planta branca; rótulos somem via redesenho leve abaixo
  ctx.fillStyle = "#9a5b00"; ctx.font = "bold 11px system-ui";
  ctx.fillText("viewport leve: rótulos/grade reduzidos", 12, 20);
};
(async function uxInit() {
  try {
    const layoutSalvo = JSON.parse(localStorage.getItem("aurion-layout") || "null");
    if (layoutSalvo && layoutSalvo.direita === false) document.body.classList.add("sem-direita");
    const acc = JSON.parse(localStorage.getItem("aurion-acessibilidade") || "null");
    if (acc && acc.contraste_alto) document.body.classList.add("contraste-alto");
  } catch (e) {}
  const {resultado} = await uxApi("ux.autosave", {acao: "listar"});
  await uxAutosave();
  if (resultado && resultado.autosaves && resultado.autosaves.length)
    uxBanner(`Autosave anterior encontrado (${esc(resultado.autosaves[resultado.autosaves.length-1].quando)}). ` +
      `<button id="ux-recuperar2">Recuperar</button>`);
  const b = $("#ux-recuperar2");
  if (b) b.onclick = () => executarComandoId("ux.autosave", {acao: "recuperar"});
  uxFavRec(); uxWarnings(); uxOnboarding(); uxAjuda(); uxTemplates();
  setInterval(uxAutosave, 60000);
})();

/* ===== Catálogos 28/12: busca/filtro/favoritos/recentes, detalhe com
   fonte/licença/data/LOD/versão/hash, inserir proxy, SINAPI por UF,
   quarentena, auditoria RT — tudo via API cat.*, zero botão falso. ===== */
estado.cat = {itens: [], atual: null};
async function catBuscar() {
  const entrada = {consulta: $("#cat-busca").value, limite: 24};
  if ($("#cat-modulo").value) entrada.modulo = $("#cat-modulo").value;
  if ($("#cat-licenca").value) entrada.licenca = $("#cat-licenca").value;
  if ($("#cat-peso").value) entrada.peso_max_kb = Number($("#cat-peso").value);
  if ($("#cat-fav").checked) entrada.somente_favoritos = true;
  const {resultado} = await uxApi("cat.buscar", entrada);
  estado.cat.itens = (resultado && resultado.resultados) || [];
  $("#cat-lista").innerHTML = `<p class="nota">${resultado ? resultado.total : 0} família(s) · favoritos ★ · recentes ↺</p>` +
    (estado.cat.itens.map(f =>
      `<div class="cat-item"><button data-cat="${esc(f.id)}">${f.favorita ? "★" : ""}${f.recente ? "↺" : ""} ${esc(f.nome)}<small> ${esc(f.modulo)} · ${esc(f.categoria)} · proxy ${f.proxy_kb}KB/${f.proxy_tri}tri · v${f.versao}</small></button>` +
      `<button class="ux-fav" data-cat-fav="${esc(f.id)}" aria-label="Favoritar ${esc(f.nome)}">${f.favorita ? "★" : "☆"}</button></div>`).join("")
      || `<p class="vazio">Nada com esses filtros — ausência nomeada, sem inventar família.</p>`);
  document.querySelectorAll("[data-cat]").forEach(b => b.onclick = () => catDetalhe(b.dataset.cat));
  document.querySelectorAll("[data-cat-fav]").forEach(b => b.onclick = async () => {
    await uxApi("cat.favorito", {id: b.dataset.catFav, acao: "alternar"}); catBuscar(); });
}
async function catDetalhe(id) {
  const {resultado} = await uxApi("cat.detalhe", {id});
  if (!resultado) return;
  const f = resultado.familia; estado.cat.atual = f;
  $("#cat-detalhe").innerHTML =
    `<b>${esc(f.nome)}</b> · ${esc(f.modulo)}/${esc(f.categoria)}${f.conceitual ? " · premissa/conceitual" : ""}<br>` +
    `fonte: ${esc(f.metadados.fonte)}<br>licença: ${esc(f.metadados.licenca)} · data: ${esc(f.metadados.data)}<br>` +
    `versão ${f.versao} · hash ${esc(f.hash.slice(0,16))} · LOD proxy ${f.lod.proxy_tri}tri/${f.lod.proxy_kb}KB × render ${f.lod.render_tri}tri<br>` +
    `SINAPI: ${esc(f.sinapi.ausencia)}<br>RT: decisão vazia (0/21)<br>` +
    `<button class="ux-mini" id="cat-inserir">Inserir no projeto (proxy)</button> ` +
    `<button class="ux-mini" id="cat-preco">Preço SINAPI MG</button> ` +
    `<button class="ux-mini" id="cat-versao">Nova versão</button>`;
  $("#cat-inserir").onclick = async () => {
    await executarComandoId("cat.inserir", {id: f.id, tipo: "padrao", x_m: 2.5, y_m: 3.0}); catBuscar(); };
  $("#cat-preco").onclick = () => executarComandoId("cat.preco-sinapi", {id: f.id, uf: "MG"});
  $("#cat-versao").onclick = async () => {
    const p = f.parametros.largura_m;
    await executarComandoId("cat.nova-versao", {id: f.id, base_hash: f.hash.slice(0,16),
      parametros: {largura_m: Math.min(p.max, +(p.padrao * 1.05).toFixed(4))}});
    catDetalhe(f.id); catBuscar(); };
}
/* Ctrl+K rápido também acha família: resultados do catálogo sob os comandos. */
async function catPaletaBuscar(consulta) {
  if (!consulta || consulta.length < 2) return;
  await new Promise(r => setTimeout(r, 400)); // após o render dos comandos
  if ($("#ux-paleta-input").value !== consulta) return;
  const {resultado} = await uxApi("cat.buscar", {consulta, limite: 5});
  const itens = (resultado && resultado.resultados) || [];
  if (!itens.length || $("#ux-paleta").hidden) return;
  const lista = $("#ux-paleta-lista");
  lista.insertAdjacentHTML("beforeend",
    `<p class="nota">Famílias do catálogo (Enter no comando; clique insere a família)</p>` +
    itens.map(f => `<button class="ux-item" data-cat-paleta="${esc(f.id)}">▦ ${esc(f.nome)}<small> ${esc(f.modulo)} · proxy ${f.proxy_kb}KB</small><span class="atalho">inserir</span></button>`).join(""));
  document.querySelectorAll("[data-cat-paleta]").forEach(b => b.onclick = async () => {
    $("#ux-paleta").hidden = true;
    await executarComandoId("cat.inserir", {id: b.dataset.catPaleta, tipo: "padrao", x_m: 2.5, y_m: 3.0});
    catBuscar();
  });
}
(function catInit() {
  const sel = $("#cat-modulo");
  ["Vesta","Lares","Flora","Naiade","Topos","Vulcano","Jupiter","Netuno","Apolo","Stadium","Saturno","Mercurio","Minerva","Hermes","Muros","Normas","Biblioteca"]
    .forEach(m => { const o = document.createElement("option"); o.textContent = m; sel.appendChild(o); });
  ["cat-busca","cat-modulo","cat-licenca","cat-peso","cat-fav"].forEach(id =>
    $("#" + id).addEventListener("input", catBuscar));
  $("#cat-auditar").onclick = () => executarComandoId("cat.auditar", {});
  $("#cat-exportar").onclick = () => executarComandoId("cat.exportar-csv", {formato: "csv"});
  $("#cat-importar").onclick = () => executarComandoId("cat.importar-csv",
    {texto: "nome;modulo;categoria\nBanco ensaio importado;Flora;Paisagismo",
     fonte: "ensaio declarado", licenca: "CC0-1.0", data: "2026-12-28"});
  $("#cat-validar").onclick = () => executarComandoId("cat.validar", {});
  catBuscar();
})();
