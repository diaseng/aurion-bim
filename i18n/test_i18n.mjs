// Node tests for selector/format/apply (pure parts + fake DOM). Run: node test_i18n.mjs
import assert from "node:assert";
import { readFileSync } from "node:fs";
import { resolveLocale, localeForCountry } from "./selector.js";
import { formatCurrency, formatDate, formatLength, formatArea, formatMass } from "./format.js";
import { applyTranslations, translator, interpolate, observeTranslations, translate, parseI18nParams, serverLabel, reverseIndex } from "./loader.js";

const pack = (c) => JSON.parse(readFileSync(new URL(`./countries/${c}.json`, import.meta.url)));
const dict = (l) => JSON.parse(readFileSync(new URL(`./locales/${l}.json`, import.meta.url)));
const ref = Object.keys(dict("pt-BR"));
assert.ok(ref.length >= 3107, ref.length); // meta continuação 18 (2647+460)
for (const l of ["pt-BR", "pt-PT", "en", "es"]) {
  assert.deepEqual(Object.keys(dict(l)).sort(), [...ref].sort(), l);
  assert.ok(Object.values(dict(l)).every((v) => typeof v === "string" && v.trim()), l);
}
assert.equal(resolveLocale(["pt-PT"]), "pt-PT");
assert.equal(resolveLocale(["fr-FR"]), "pt-BR");
assert.equal(localeForCountry("MX"), "es");
assert.equal(translator(dict("en"))("harpya.wingspan"), "Wingspan");
assert.match(formatCurrency(1234.56, pack("BR")), /1\.234,56/);
assert.match(formatCurrency(1234.56, pack("US")), /\$1,234\.56/);
assert.equal(formatDate("2026-12-30T12:00:00", pack("BR")), "30/12/2026");
assert.equal(formatDate("2026-12-30T12:00:00", pack("US")), "12/30/2026");
assert.equal(formatLength(10, pack("BR")), "10,00 m");
assert.equal(formatLength(10, pack("US")), "10.00 m (32.81 ft)");
assert.ok(formatArea(72, pack("US")).includes("ft²"));
assert.ok(formatMass(100, pack("US")).includes("lb"));
// applyTranslations with a minimal fake DOM
const mk = (dataset, attrs = {}) => ({
  dataset, textContent: "", _attrs: { ...attrs },
  setAttribute(k, v) { this._attrs[k] = v; },
  getAttribute(k) { return this._attrs[k]; },
});
const els = {
  "[data-i18n]": [mk({ i18n: "harpya.wing" })],
  "[data-i18n-template]": [mk({ i18nTemplate: "aurion.undo_redo_available_template", i18nParams: "{\"undo\":2,\"redo\":1}" })],
  "[data-i18n-aria-template]": [mk({ i18nAriaTemplate: "harpya.numeric_value_label", i18nParams: "{\"label\":\"Wingspan\"}" })],
  "[data-i18n-aria]": [mk({ i18nAria: "app.language_selector" })],
  "[data-i18n-placeholder]": [mk({ i18nPlaceholder: "verilastro.ask_placeholder" })],
  "[data-i18n-title]": [],
  "[data-i18n-content]": [mk({ i18nContent: "harpya.viewer_meta_description" })],
  "[data-format-currency]": [mk({}, { "data-format-currency": "1234.56" })],
  "[data-format-date]": [mk({}, { "data-format-date": "2026-12-30T12:00:00" })],
  "[data-format-length]": [mk({}, { "data-format-length": "10" })],
  "[data-format-area]": [], "[data-format-mass]": [],
};
const root = { querySelectorAll: (s) => els[s] || [] };
applyTranslations(root, dict("en"), pack("US"));
assert.equal(els["[data-i18n]"][0].textContent, "Wing");
assert.equal(els["[data-i18n-template]"][0].textContent, "undo available: 2 · redo: 1");
assert.equal(els["[data-i18n-aria-template]"][0]._attrs["aria-label"], "Wingspan (numeric value)");
assert.deepEqual(parseI18nParams("not json"), {});
const nested = mk({ i18nTemplate: "verilastro.tour_milestone",
  i18nParams: JSON.stringify({ minute: 2, step: 1, total: 13, label: { key: "verilastro.assign_internal_task", fallback: "atribuir tarefa interna (preview → confirmar)" } }) });
applyTranslations({ querySelectorAll: (sel) => sel === "[data-i18n-template]" ? [nested] : [] }, dict("en"), pack("US"));
assert.match(nested.textContent, /assign internal task/);
assert.equal(els["[data-i18n-aria]"][0]._attrs["aria-label"], "Select language");
assert.match(els["[data-i18n-placeholder]"][0]._attrs.placeholder, /Type your question/);
assert.match(els["[data-format-currency]"][0].textContent, /\$1,234\.56/);
assert.equal(els["[data-format-date]"][0].textContent, "12/30/2026");
assert.equal(els["[data-format-length]"][0].textContent, "10.00 m (32.81 ft)");
assert.match(els["[data-i18n-content]"][0]._attrs.content, /conceptual parametric viewer/);
// interpolation for JS templates + dynamic-node observer (fake DOM/observer)
assert.equal(interpolate("Olá {nome}, {n} itens", { nome: "Ana", n: 3 }), "Olá Ana, 3 itens");
assert.equal(interpolate("Olá {nome}", {}), "Olá {nome}");
assert.equal(translator({ k: "Hi {who}" })("k", { who: "Ana" }), "Hi Ana");
// root itself is translated, not only descendants
const selfEl = mk({ i18n: "harpya.wing" });
selfEl.matches = (sel) => sel === "[data-i18n]";
selfEl.querySelectorAll = () => [];
applyTranslations(selfEl, dict("en"), pack("US"));
assert.equal(selfEl.textContent, "Wing");
// observer applies to added subtrees with current state, disconnect/reconnect
let cb; const seen = [];
class FakeObserver {
  constructor(fn) { cb = fn; }
  observe() { seen.push("observe"); }
  disconnect() { seen.push("disconnect"); }
}
const dyn = mk({ i18n: "aurion.discipline" });
dyn.matches = (sel) => sel === "[data-i18n]";
dyn.querySelectorAll = () => [];
const obs = observeTranslations({ querySelectorAll: () => [] },
  () => ({ dict: dict("en"), pack: pack("US") }), FakeObserver);
assert.ok(obs);
cb([{ addedNodes: [dyn, { nodeType: 3 }] }]);
assert.equal(dyn.textContent, "Discipline");
assert.deepEqual(seen, ["observe", "disconnect", "observe"]);
// translate() before initI18n: honest fallback to original screen text
assert.equal(translate("verilastro.ai_active_chain", { chain: "a→b" }, "IA ativa · {chain}"), "IA ativa · a→b");
assert.equal(translate("chave.inexistente"), "chave.inexistente");
assert.equal(translator(dict("en"))("verilastro.ai_active_chain", { chain: "a→b" }), "AI active · a→b");
assert.equal(translator(dict("es"))("harpya.premise_template", { material: "mixto", wing: 1, fuselage: 2, tail: 3 }).includes("mixto"), true);
assert.equal(translator(dict("en"))("verilastro.gateway_compatible_key", { fingerprint: "••••1234" }), "compatible gateway on · key ••••1234");
assert.equal(translator(dict("es"))("harpya.empennage_note"), "empenaje");
assert.equal(translate("aurion.gesture_drag", { id: "P1", dx: "1.00", dy: "2.00", inference: "" }, "arrastar {id}: Δx {dx} m · Δy {dy} m{inference}"), "arrastar P1: Δx 1.00 m · Δy 2.00 m");
assert.equal(translator(dict("en"))("verilastro.ai_suggestion_badge"), "AI SUGGESTION");
assert.equal(translator(dict("es"))("harpya.no_sizing_suffix"), ", sin dimensionamiento.");
assert.equal(translator(dict("en"))("aurion.electrical_star_trunk_template",{star:1,trunk:2,saving:3,recorded:"x"}).startsWith("Electrical: star 1"), true);
// server/API labels: reverse lookup from pt-BR base, unknown stays as sent
assert.equal(serverLabel(dict("en"), dict("pt-BR"), "Editar parâmetro"), "Edit parameter");
assert.equal(serverLabel(dict("es"), dict("pt-BR"), "Catálogo: buscar/filtrar famílias"), "Catálogo: buscar/filtrar familias");
assert.equal(serverLabel(dict("en"), dict("pt-BR"), "rótulo desconhecido"), "rótulo desconhecido");
assert.equal(reverseIndex(dict("pt-BR")).get("Desfazer"), "aurion.cmd_ger_desfazer");
const srv = mk({ i18nServer: "Nova planta" });
applyTranslations({ querySelectorAll: (sel) => sel === "[data-i18n-server]" ? [srv] : [] }, dict("en"), pack("US"), dict("pt-BR"));
assert.equal(srv.textContent, "New floor plan");
assert.equal(pack("US").paper_size, "Letter"); assert.equal(pack("GB").week_start, "monday");
assert.equal(serverLabel(dict("en"), dict("pt-BR"), "Cadastra um processo e o vincula a um cliente."), "Registers a case and links it to a client.");
assert.equal(serverLabel(dict("es"), dict("pt-BR"), "pesquisa"), "investigación");
assert.equal(translator(dict("en"))("aurion.console_workspace_status"), "Workspace status");
assert.equal(translator(dict("en"))("aurion.tree_foundations"), "Foundations");
assert.equal(translator(dict("es"))("aurion.pipeline_workflow_desc").startsWith("Flujo entre"), true);
assert.equal(translator(dict("pt-PT"))("aurion.sidebar_project_browser"), "Navegador de projeto");
assert.equal(serverLabel(dict("en"), dict("pt-BR"), "Sem itens disponiveis."), "No items available.");
assert.equal(translator(dict("en"))("aurion.toolbar_hint_wall").startsWith("Build walls"), true);
assert.equal(translator(dict("es"))("aurion.props_quick_actions"), "Acciones Rápidas");
assert.equal(serverLabel(dict("en"), dict("pt-BR"), "Parede"), "Wall");
assert.equal(translator(dict("en"))("aurion.router_workspace_loading"), "Workspace loading");
assert.equal(translator(dict("es"))("aurion.walltool_draw"), "Dibujar pared");
assert.equal(serverLabel(dict("en"), dict("pt-BR"), "Pilares"), "Columns");
assert.equal(translator(dict("en"))("aurion.lares_cabinetry"), "Cabinetry");
assert.equal(translator(dict("es"))("aurion.minerva_run_minerva"), "Ejecutar Minerva");
assert.equal(translator(dict("pt-PT"))("aurion.merc_open_federation"), "Abrir federação");
assert.equal(translator(dict("en"))("aurion.insp_thickness"), "Thickness");
console.log(`i18n JS OK ${ref.length} keys x 4 locales, selector+format+apply+dynamic OK`);
