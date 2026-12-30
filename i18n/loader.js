// i18n loader + screen wiring (browser/node): fetch JSON packs, fallback pt-BR.
// Screens mark strings with data-i18n / data-i18n-aria / data-i18n-placeholder and
// values with data-format-currency|date|length|area|mass="<raw value>".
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
export function translator(dict, fallback = {}) {
  return (key) => dict?.[key] ?? fallback?.[key] ?? key;
}
export function applyTranslations(root, dict, pack) {
  const t = translator(dict);
  root.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
  root.querySelectorAll("[data-i18n-aria]").forEach((el) => el.setAttribute("aria-label", t(el.dataset.i18nAria)));
  root.querySelectorAll("[data-i18n-placeholder]").forEach((el) => el.setAttribute("placeholder", t(el.dataset.i18nPlaceholder)));
  root.querySelectorAll("[data-i18n-content]").forEach((el) => el.setAttribute("content", t(el.dataset.i18nContent)));
  root.querySelectorAll("[data-i18n-title]").forEach((el) => el.setAttribute("title", t(el.dataset.i18nTitle)));
  if (pack) {
    const kinds = { formatCurrency, formatDate, formatLength, formatArea, formatMass };
    for (const [name, fn] of Object.entries(kinds)) {
      const attr = "data-" + name.replace(/[A-Z]/g, (c) => "-" + c.toLowerCase());
      root.querySelectorAll(`[${attr}]`).forEach((el) => {
        const raw = el.getAttribute(attr);
        el.textContent = fn(name === "formatDate" ? raw : Number(raw), pack);
      });
    }
  }
}
// Mount language+country selectors into `mount`, load packs, apply to document.
// Country change also switches locale to the pack locale (declared in the pack).
export async function initI18n({ base = "./i18n", mount, root = document } = {}) {
  let country = "BR";
  try { country = localStorage.getItem("i18n.country") || "BR"; } catch { /* private mode */ }
  if (!COUNTRIES.includes(country)) country = "BR";
  let locale = resolveLocale([(() => { try { return localStorage.getItem("i18n.locale"); } catch { return null; } })(),
    ...(navigator.languages || [navigator.language])]);
  const apply = async () => {
    const [dict, pack] = await Promise.all([loadLocale(locale, base), loadCountry(country, base)]);
    document.documentElement.lang = locale;
    applyTranslations(root, dict, pack);
    return { locale, country, dict, pack };
  };
  const langSel = createLanguageSelector({ onChange: (l) => { locale = l; apply().catch(() => {}); } });
  const countrySel = createCountrySelector({ initial: country, onChange: (c) => {
    country = c; locale = localeForCountry(c); langSel.select.value = locale;
    apply().catch(() => {});
  } });
  if (mount) { mount.append(langSel.element, countrySel.element); }
  return apply();
}
