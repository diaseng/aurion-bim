// i18n loader (browser/node): fetch JSON packs, fallback pt-BR
export const LOCALES = ["pt-BR", "pt-PT", "en", "es"];
export const COUNTRIES = ["BR", "PT", "ES", "MX", "US", "GB"];
export async function loadLocale(locale = "pt-BR", base = "./i18n") {
  if (!LOCALES.includes(locale)) locale = "pt-BR";
  const r = await fetch(`${base}/locales/${locale}.json`); return r.json();
}
export async function loadCountry(code = "BR", base = "./i18n") {
  if (!COUNTRIES.includes(code)) code = "BR";
  const r = await fetch(`${base}/countries/${code}.json`); return r.json();
}
