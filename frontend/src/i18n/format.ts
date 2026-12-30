// Formatação por pacote país (espelho de /i18n/format.js). Sem conversão silenciosa:
// imperial vai dual, com o métrico original primeiro.
import { COUNTRY_PACKS, type CountryCode } from './messages'

export type CountryPack = (typeof COUNTRY_PACKS)[CountryCode]
const FT_PER_M = 3.280839895
const dual = (pack: CountryPack) => pack.country === 'US' || /imperial|dual/.test(pack.units)

export function formatNumber(value: number, pack: CountryPack, opts: Intl.NumberFormatOptions = {}): string {
  return new Intl.NumberFormat(pack.number_locale, opts).format(value)
}
export function formatCurrency(value: number, pack: CountryPack): string {
  return new Intl.NumberFormat(pack.number_locale, { style: 'currency', currency: pack.currency }).format(value)
}
export function formatDate(date: Date | string, pack: CountryPack): string {
  const d = date instanceof Date ? date : new Date(date)
  if (Number.isNaN(d.getTime())) return String(date)
  const p = (n: number) => String(n).padStart(2, '0')
  return pack.date_format.replace('dd', p(d.getDate())).replace('MM', p(d.getMonth() + 1)).replace('yyyy', String(d.getFullYear()))
}
export function formatLength(metres: number, pack: CountryPack, digits = 2): string {
  const opts = { minimumFractionDigits: digits, maximumFractionDigits: digits }
  const m = `${formatNumber(metres, pack, opts)} m`
  return dual(pack) ? `${m} (${formatNumber(metres * FT_PER_M, pack, opts)} ft)` : m
}
export function formatArea(m2: number, pack: CountryPack, digits = 2): string {
  const opts = { minimumFractionDigits: digits, maximumFractionDigits: digits }
  const base = `${formatNumber(m2, pack, opts)} m²`
  return dual(pack) ? `${base} (${formatNumber(m2 * FT_PER_M * FT_PER_M, pack, opts)} ft²)` : base
}
export function formatMass(kg: number, pack: CountryPack, digits = 1): string {
  const opts = { minimumFractionDigits: digits, maximumFractionDigits: digits }
  const base = `${formatNumber(kg, pack, opts)} kg`
  return dual(pack) ? `${base} (${formatNumber(kg * 2.204622622, pack, opts)} lb)` : base
}
