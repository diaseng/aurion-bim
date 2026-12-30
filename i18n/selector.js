// Language/country selector (original module, no dependencies).
// Pure helpers are testable in Node; DOM part only runs in a browser.
export const LOCALES = ["pt-BR", "pt-PT", "en", "es"];
export const COUNTRIES = ["BR", "PT", "ES", "MX", "US", "GB"];
export const DEFAULT_LOCALE = "pt-BR";
export const STORAGE_KEY = "i18n.locale";

export function resolveLocale(preferred = []) {
  for (const raw of preferred) {
    if (!raw) continue;
    const tag = String(raw).trim();
    const exact = LOCALES.find((l) => l.toLowerCase() === tag.toLowerCase());
    if (exact) return exact;
    const lang = tag.toLowerCase().split("-")[0];
    if (lang === "pt") return "pt-BR"; // pt sem região: base do produto
    if (lang === "en" || lang === "es") return lang;
  }
  return DEFAULT_LOCALE;
}

export function localeForCountry(code) {
  return { BR: "pt-BR", PT: "pt-PT", ES: "es", MX: "es", US: "en", GB: "en" }[code] || DEFAULT_LOCALE;
}

// labels: {locale: {app.language_selector, app.country_selector}} optional
export function createLanguageSelector({ labels = {}, onChange, storage } = {}) {
  if (typeof document === "undefined") throw new Error("createLanguageSelector requires a DOM");
  const store = storage || (typeof localStorage !== "undefined" ? localStorage : null);
  const initial = resolveLocale([store?.getItem(STORAGE_KEY), ...(navigator.languages || [navigator.language])]);
  const wrap = document.createElement("label");
  const select = document.createElement("select");
  select.setAttribute("aria-label", labels[initial]?.["app.language_selector"] || "Selecionar idioma");
  for (const loc of LOCALES) {
    const opt = document.createElement("option");
    opt.value = loc; opt.textContent = loc; opt.selected = loc === initial;
    select.appendChild(opt);
  }
  document.documentElement.lang = initial;
  select.addEventListener("change", () => {
    const locale = resolveLocale([select.value]);
    document.documentElement.lang = locale;
    store?.setItem(STORAGE_KEY, locale);
    onChange?.(locale);
  });
  wrap.appendChild(select);
  return { element: wrap, select, locale: initial };
}

export const COUNTRY_STORAGE_KEY = "i18n.country";
export function createCountrySelector({ initial = "BR", labels = {}, onChange, storage } = {}) {
  if (typeof document === "undefined") throw new Error("createCountrySelector requires a DOM");
  const store = storage || (typeof localStorage !== "undefined" ? localStorage : null);
  const current = COUNTRIES.includes(initial) ? initial : "BR";
  const wrap = document.createElement("label");
  const select = document.createElement("select");
  select.setAttribute("aria-label", labels["app.country_selector"] || "Selecionar país");
  for (const code of COUNTRIES) {
    const opt = document.createElement("option");
    opt.value = code; opt.textContent = code; opt.selected = code === current;
    select.appendChild(opt);
  }
  select.addEventListener("change", () => {
    const code = COUNTRIES.includes(select.value) ? select.value : "BR";
    store?.setItem(COUNTRY_STORAGE_KEY, code);
    store?.setItem(STORAGE_KEY, localeForCountry(code));
    onChange?.(code);
  });
  wrap.appendChild(select);
  return { element: wrap, select, country: current };
}
