// i18n loader + screen wiring (browser/node): fetch JSON packs, fallback pt-BR.
// Screens mark strings with data-i18n / data-i18n-aria / data-i18n-placeholder,
// dynamic templates with data-i18n-template / data-i18n-aria-template plus
// data-i18n-params='{"name":value}' (retranslated on locale change), and
// values with data-format-currency|date|length|area|mass="<raw value>".
// Dynamic nodes added after init are translated via MutationObserver
// (observeTranslations); translator() interpolates {name} params for JS templates.
// Server/API labels: data-i18n-server="<original pt-BR label>" retranslates by
// reverse lookup in the pt-BR base dict; unknown labels stay as sent (honest).
// initI18n dispatches "i18n:change" {locale,country} after each apply so
// canvas/imperative screens redraw in the new locale.
// If packs cannot be fetched, original screen text stays (honest fallback).
import { createLanguageSelector, createCountrySelector, resolveLocale, localeForCountry } from "./selector.js";
import { formatCurrency, formatDate, formatLength, formatArea, formatMass } from "./format.js";

export const LOCALES = ["pt-BR", "pt-PT", "en", "es"];
export const COUNTRIES = ["BR", "PT", "ES", "MX", "US", "GB"];
export async function loadLocale(locale = "pt-BR", base = "./i18n") {
  if (!LOCALES.includes(locale)) locale = "pt-BR";
  const r = await fetch(`${base}/locales/${locale}.json`);
  if (!r.ok) throw new Error(`locale ${locale}: ${r.status}`);
  return r.json();
}
export async function loadCountry(code = "BR", base = "./i18n") {
  if (!COUNTRIES.includes(code)) code = "BR";
  const r = await fetch(`${base}/countries/${code}.json`);
  if (!r.ok) throw new Error(`country ${code}: ${r.status}`);
  return r.json();
}
export function interpolate(text, params) {
  if (!params) return text;
  return String(text).replace(/\{(\w+)\}/g, (m, name) =>
    params[name] === undefined ? m : String(params[name]));
}
export function translator(dict, fallback = {}) {
  return (key, params) => interpolate(dict?.[key] ?? fallback?.[key] ?? key, params);
}
// Active dict from the last initI18n apply; classic (non-module) screen scripts
// reach it via globalThis.__i18nT(key, params, fallbackText). Before packs load
// (or if they fail) the original screen text (fallback) is returned unchanged,
// so dynamic innerHTML/template strings degrade honestly to the source text.
let activeDict = null;
export function translate(key, params, fallback) {
  if (!activeDict || !(key in activeDict)) {
    return fallback === undefined ? key : interpolate(fallback, params);
  }
  return interpolate(activeDict[key], params);
}
// querySelectorAll misses the root itself; include it when it matches.
function collect(root, selector) {
  const found = [...root.querySelectorAll(selector)];
  if (typeof root.matches === "function" && root.matches(selector)) found.unshift(root);
  return found;
}
export function parseI18nParams(raw) {
  if (!raw) return {};
  try { const v = JSON.parse(raw); return v && typeof v === "object" ? v : {}; }
  catch { return {}; } // invalid params: placeholders stay visible, never invented
}
// Param values may be {key, fallback} for a nested translated label (e.g. tour
// milestone label, material name): resolved in the current dict on re-apply,
// so locale change retranslates the nested part too, not only the template.
function resolveParams(raw, dict) {
  const params = parseI18nParams(raw);
  for (const [name, v] of Object.entries(params)) {
    if (v && typeof v === "object" && typeof v.key === "string") {
      params[name] = dict && v.key in dict ? dict[v.key] : (v.fallback ?? v.key);
    }
  }
  return params;
}
const reverseCache = new WeakMap();
export function reverseIndex(baseDict) {
  if (!baseDict) return new Map();
  let idx = reverseCache.get(baseDict);
  if (!idx) {
    idx = new Map();
    for (const [key, value] of Object.entries(baseDict)) {
      if (!idx.has(value)) idx.set(value, key); // first key wins, declared
    }
    reverseCache.set(baseDict, idx);
  }
  return idx;
}
export function serverLabel(dict, baseDict, label) {
  const key = reverseIndex(baseDict).get(label);
  return key && dict && key in dict ? dict[key] : label;
}
export function applyTranslations(root, dict, pack, baseDict) {
  const t = translator(dict);
  collect(root, "[data-i18n-template]").forEach((el) => {
    el.textContent = t(el.dataset.i18nTemplate, resolveParams(el.dataset.i18nParams, dict)); });
  collect(root, "[data-i18n-aria-template]").forEach((el) =>
    el.setAttribute("aria-label", t(el.dataset.i18nAriaTemplate, resolveParams(el.dataset.i18nParams, dict))));
  collect(root, "[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
  collect(root, "[data-i18n-server]").forEach((el) => {
    el.textContent = serverLabel(dict, baseDict, el.dataset.i18nServer); });
  collect(root, "[data-i18n-aria]").forEach((el) => el.setAttribute("aria-label", t(el.dataset.i18nAria)));
  collect(root, "[data-i18n-placeholder]").forEach((el) => el.setAttribute("placeholder", t(el.dataset.i18nPlaceholder)));
  collect(root, "[data-i18n-content]").forEach((el) => el.setAttribute("content", t(el.dataset.i18nContent)));
  collect(root, "[data-i18n-title]").forEach((el) => el.setAttribute("title", t(el.dataset.i18nTitle)));
  if (pack) {
    const kinds = { formatCurrency, formatDate, formatLength, formatArea, formatMass };
    for (const [name, fn] of Object.entries(kinds)) {
      const attr = "data-" + name.replace(/[A-Z]/g, (c) => "-" + c.toLowerCase());
      collect(root, `[${attr}]`).forEach((el) => {
        const raw = el.getAttribute(attr);
        el.textContent = fn(name === "formatDate" ? raw : Number(raw), pack);
      });
    }
  }
}
// Watch for nodes added at runtime (JS-rendered lists, cards, table rows) and
// translate/format only the added subtrees, using the current dict/pack from
// getState(). Disconnects while applying so its own text writes do not loop.
// Returns the observer (call .disconnect() to stop), or null when unavailable.
export function observeTranslations(root, getState, ObserverCtor) {
  const Ctor = ObserverCtor || (typeof MutationObserver !== "undefined" ? MutationObserver : null);
  if (!Ctor || !root) return null;
  const target = root.body || root;
  const observer = new Ctor((mutations) => {
    const state = getState();
    if (!state?.dict) return;
    observer.disconnect();
    try {
      for (const m of mutations) {
        for (const node of m.addedNodes || []) {
          if (node && typeof node.querySelectorAll === "function") {
            applyTranslations(node, state.dict, state.pack, state.baseDict);
          }
        }
      }
    } finally {
      observer.observe(target, { childList: true, subtree: true });
    }
  });
  observer.observe(target, { childList: true, subtree: true });
  return observer;
}
// Mount language+country selectors into `mount`, load packs, apply to document.
// Country change also switches locale to the pack locale (declared in the pack).
// Runtime-added nodes keep being translated in the current locale/country.
export async function initI18n({ base = "./i18n", mount, root = document } = {}) {
  let country = "BR";
  try { country = localStorage.getItem("i18n.country") || "BR"; } catch { /* private mode */ }
  if (!COUNTRIES.includes(country)) country = "BR";
  let locale = resolveLocale([(() => { try { return localStorage.getItem("i18n.locale"); } catch { return null; } })(),
    ...(navigator.languages || [navigator.language])]);
  let current = null;
  const observer = observeTranslations(root, () => current);
  let baseDict = null;
  const apply = async () => {
    const [dict, pack] = await Promise.all([loadLocale(locale, base), loadCountry(country, base)]);
    if (!baseDict) baseDict = locale === "pt-BR" ? dict : await loadLocale("pt-BR", base).catch(() => null);
    document.documentElement.lang = locale;
    current = { locale, country, dict, pack, baseDict, observer, t: translator(dict),
      serverLabel: (label) => serverLabel(dict, baseDict, label) };
    activeDict = dict;
    globalThis.__i18nT = translate;
    globalThis.__i18nState = current;
    applyTranslations(root, dict, pack, baseDict);
    try {
      const target = root.dispatchEvent ? root : document;
      target.dispatchEvent(new CustomEvent("i18n:change", { detail: { locale, country } }));
    } catch { /* non-DOM root in tests */ }
    return current;
  };
  const langSel = createLanguageSelector({ onChange: (l) => { locale = l; apply().catch(() => {}); } });
  const countrySel = createCountrySelector({ initial: country, onChange: (c) => {
    country = c; locale = localeForCountry(c); langSel.select.value = locale;
    apply().catch(() => {});
  } });
  if (mount) { mount.append(langSel.element, countrySel.element); }
  return apply();
}
