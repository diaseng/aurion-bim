// Country-pack formatting (original, no dependencies): currency/date/number/unit.
// No silent conversion: imperial is shown dual with the metric original declared.
export function formatNumber(value, pack, opts = {}) {
  return new Intl.NumberFormat(pack.number_locale, opts).format(value);
}
export function formatCurrency(value, pack) {
  return new Intl.NumberFormat(pack.number_locale, {
    style: "currency", currency: pack.currency,
  }).format(value);
}
export function formatDate(date, pack) {
  const d = date instanceof Date ? date : new Date(date);
  if (Number.isNaN(d.getTime())) return String(date);
  // honour the pack pattern (dd/MM/yyyy | MM/dd/yyyy) instead of guessing
  const p = (n) => String(n).padStart(2, "0");
  return pack.date_format
    .replace("dd", p(d.getDate())).replace("MM", p(d.getMonth() + 1))
    .replace("yyyy", String(d.getFullYear()));
}
const FT_PER_M = 3.280839895;
export function formatLength(metres, pack, digits = 2) {
  const m = `${formatNumber(metres, pack, { minimumFractionDigits: digits, maximumFractionDigits: digits })} m`;
  if (pack.country === "US" || /imperial|dual/.test(pack.units || "")) {
    const ft = formatNumber(metres * FT_PER_M, pack, { minimumFractionDigits: digits, maximumFractionDigits: digits });
    return `${m} (${ft} ft)`; // dual declarado, original métrico primeiro
  }
  return m;
}
export function formatArea(m2, pack, digits = 2) {
  const base = `${formatNumber(m2, pack, { minimumFractionDigits: digits, maximumFractionDigits: digits })} m²`;
  if (pack.country === "US" || /imperial|dual/.test(pack.units || "")) {
    const ft2 = formatNumber(m2 * FT_PER_M * FT_PER_M, pack, { minimumFractionDigits: digits, maximumFractionDigits: digits });
    return `${base} (${ft2} ft²)`;
  }
  return base;
}
export function formatMass(kg, pack, digits = 1) {
  const base = `${formatNumber(kg, pack, { minimumFractionDigits: digits, maximumFractionDigits: digits })} kg`;
  if (pack.country === "US" || /imperial|dual/.test(pack.units || "")) {
    const lb = formatNumber(kg * 2.204622622, pack, { minimumFractionDigits: digits, maximumFractionDigits: digits });
    return `${base} (${lb} lb)`;
  }
  return base;
}
