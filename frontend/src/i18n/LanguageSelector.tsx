import React from 'react'
import { COUNTRY_PACKS, MESSAGES, type CountryCode, type Locale, type MessageKey } from './messages'

// Seletor idioma+país ligado ao Header. Estado persiste em localStorage,
// define document.lang e avisa a tela via evento 'aurion-i18n' (re-render).
// País troca o locale para o do pacote (declarado) e a formatação (format.ts).
export const LOCALES = Object.keys(MESSAGES) as Locale[]
export const COUNTRIES = Object.keys(COUNTRY_PACKS) as CountryCode[]
export const I18N_EVENT = 'aurion-i18n'

function stored(key: string): string | null {
  try { return localStorage.getItem(key) } catch { return null }
}
export function currentLocale(): Locale {
  const s = stored('i18n.locale')
  if (s && (LOCALES as string[]).includes(s)) return s as Locale
  const nav = typeof navigator !== 'undefined' ? navigator.language : 'pt-BR'
  const exact = LOCALES.find((l) => l.toLowerCase() === nav.toLowerCase())
  if (exact) return exact
  const lang = nav.toLowerCase().split('-')[0]
  return lang === 'en' || lang === 'es' ? (lang as Locale) : 'pt-BR'
}
export function currentCountry(): CountryCode {
  const s = stored('i18n.country')
  return s && (COUNTRIES as string[]).includes(s) ? (s as CountryCode) : 'BR'
}
export function interpolate(text: string, params?: Record<string, string | number>): string {
  if (!params) return text
  return text.replace(/\{(\w+)\}/g, (m, name) =>
    params[name] === undefined ? m : String(params[name]))
}
export function t(
  key: MessageKey,
  locale: Locale = currentLocale(),
  params?: Record<string, string | number>,
): string {
  return interpolate(MESSAGES[locale][key] ?? MESSAGES['pt-BR'][key] ?? key, params)
}
let reverseIndex: Map<string, MessageKey> | null = null
export function translateServerLabel(label: string, locale: Locale = currentLocale()): string {
  // Rótulo vindo de dados/servidor em pt-BR (ex. ação do ribbon): traduz só a
  // exibição via lookup reverso; o valor de contrato fica intacto e
  // desconhecido permanece como veio.
  if (!reverseIndex) {
    reverseIndex = new Map()
    for (const [key, value] of Object.entries(MESSAGES['pt-BR'])) {
      if (!reverseIndex.has(value)) reverseIndex.set(value, key as MessageKey)
    }
  }
  const key = reverseIndex.get(label)
  return key ? t(key, locale) : label
}
export function useI18nTick(): number {
  const [tick, setTick] = React.useState(0)
  React.useEffect(() => {
    const on = () => setTick((n) => n + 1)
    window.addEventListener(I18N_EVENT, on)
    return () => window.removeEventListener(I18N_EVENT, on)
  }, [])
  return tick
}

export const LanguageSelector: React.FC = () => {
  const [locale, setLocale] = React.useState<Locale>(() => currentLocale())
  const [country, setCountry] = React.useState<CountryCode>(() => currentCountry())
  React.useEffect(() => { document.documentElement.lang = locale }, [locale])
  const apply = (nextLocale: Locale, nextCountry: CountryCode) => {
    setLocale(nextLocale); setCountry(nextCountry)
    try {
      localStorage.setItem('i18n.locale', nextLocale)
      localStorage.setItem('i18n.country', nextCountry)
    } catch { /* private mode: escolha vale só na sessão */ }
    document.documentElement.lang = nextLocale
    window.dispatchEvent(new CustomEvent(I18N_EVENT, { detail: { locale: nextLocale, country: nextCountry } }))
  }
  const selectClass = 'rounded-full border border-white/10 bg-white/8 px-2 py-1 text-[10px] text-slate-100'
  return (
    <span className="flex items-center gap-1">
      <select aria-label={t('app.language_selector', locale)} className={selectClass} value={locale}
        onChange={(e) => apply(e.target.value as Locale, country)}>
        {LOCALES.map((l) => <option key={l} value={l}>{l}</option>)}
      </select>
      <select aria-label={t('app.country_selector', locale)} className={selectClass} value={country}
        onChange={(e) => {
          const c = e.target.value as CountryCode
          apply(COUNTRY_PACKS[c].locale as Locale, c)
        }}>
        {COUNTRIES.map((c) => <option key={c} value={c}>{c}</option>)}
      </select>
    </span>
  )
}
