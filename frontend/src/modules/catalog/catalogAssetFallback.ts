import type { CatalogItem } from '@/api/catalog'

type CatalogAssetLike = Partial<
  Pick<CatalogItem, 'thumbnail' | 'preview_asset' | 'category' | 'discipline' | 'family_type' | 'name'>
> & {
  display_name?: string | null
}

const CATEGORY_COLORS: Record<string, { bg: string; accent: string; mark: string }> = {
  structural: { bg: 'rgb(241 245 249)', accent: '#3b82f6', mark: 'ST' },
  walls: { bg: 'rgb(241 245 249)', accent: '#2563eb', mark: 'WL' },
  wall: { bg: 'rgb(241 245 249)', accent: '#2563eb', mark: 'WL' },
  doors: { bg: 'rgb(254 243 199)', accent: '#d97706', mark: 'DR' },
  door: { bg: 'rgb(254 243 199)', accent: '#d97706', mark: 'DR' },
  windows: { bg: 'rgb(224 242 254)', accent: '#0284c7', mark: 'WN' },
  window: { bg: 'rgb(224 242 254)', accent: '#0284c7', mark: 'WN' },
  furniture: { bg: 'rgb(240 253 250)', accent: '#0f766e', mark: 'FR' },
  interior: { bg: 'rgb(255 247 237)', accent: '#ea580c', mark: 'IN' },
  electrical: { bg: 'rgb(254 243 199)', accent: '#f97316', mark: 'EL' },
  lighting: { bg: 'rgb(254 249 195)', accent: '#ca8a04', mark: 'LT' },
  hydraulic: { bg: 'rgb(224 242 254)', accent: '#06b6d4', mark: 'HY' },
  plumbing: { bg: 'rgb(224 242 254)', accent: '#0284c7', mark: 'PL' },
  flora: { bg: 'rgb(240 253 244)', accent: '#16a34a', mark: 'FL' },
  vegetation: { bg: 'rgb(240 253 244)', accent: '#22c55e', mark: 'VG' },
  landscape: { bg: 'rgb(240 253 250)', accent: '#0d9488', mark: 'LS' },
  naiade: { bg: 'rgb(224 242 254)', accent: '#0891b2', mark: 'AQ' },
  water: { bg: 'rgb(224 242 254)', accent: '#0284c7', mark: 'WT' },
  pools: { bg: 'rgb(224 242 254)', accent: '#06b6d4', mark: 'PL' },
  pool: { bg: 'rgb(224 242 254)', accent: '#06b6d4', mark: 'PL' },
  stadium: { bg: 'rgb(243 232 255)', accent: '#9333ea', mark: 'SP' },
  sports: { bg: 'rgb(243 232 255)', accent: '#c026d3', mark: 'SP' },
  default: { bg: 'rgb(248 250 252)', accent: '#64748b', mark: 'BIM' },
}

function svgText(value: unknown): string {
  return String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .slice(0, 28)
}

function getPlaceholderColor(item?: CatalogAssetLike | null): { bg: string; accent: string; mark: string } {
  const category = String(item?.category || '').toLowerCase()
  const discipline = String(item?.discipline || '').toLowerCase()
  return CATEGORY_COLORS[category] || CATEGORY_COLORS[discipline] || CATEGORY_COLORS.default
}

export function isUsableCatalogImageSrc(value?: string | null): boolean {
  const src = String(value || '').trim()
  return /^(data:image\/|blob:|https?:\/\/|\/)/i.test(src)
}

export function generateCatalogPlaceholderDataUri(item?: CatalogAssetLike | null): string {
  const { bg, accent, mark } = getPlaceholderColor(item)
  const label = svgText(item?.category || item?.family_type || item?.display_name || item?.name || 'Produto')
  const svg = `
    <svg viewBox="0 0 240 180" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stop-color="${bg}" />
          <stop offset="100%" stop-color="#ffffff" />
        </linearGradient>
        <radialGradient id="glow" cx="28%" cy="18%" r="80%">
          <stop offset="0%" stop-color="${accent}" stop-opacity="0.22" />
          <stop offset="100%" stop-color="${accent}" stop-opacity="0" />
        </radialGradient>
      </defs>
      <rect width="240" height="180" rx="24" fill="url(#bg)" />
      <rect width="240" height="180" rx="24" fill="url(#glow)" />
      <rect x="18" y="18" width="204" height="144" rx="20" fill="#ffffff" opacity="0.54" />
      <circle cx="76" cy="72" r="34" fill="${accent}" opacity="0.14" />
      <text x="76" y="82" font-family="Arial, sans-serif" font-size="30" font-weight="800" text-anchor="middle" fill="${accent}">${mark}</text>
      <text x="118" y="126" font-family="Arial, sans-serif" font-size="15" font-weight="700" text-anchor="middle" fill="#0f172a">${label}</text>
    </svg>
  `.trim()
  return `data:image/svg+xml;utf8,${encodeURIComponent(svg)}`
}

export function resolveCatalogPreviewImageSrc(item?: CatalogAssetLike | null): string {
  const thumbnail = String(item?.thumbnail || '').trim()
  if (isUsableCatalogImageSrc(thumbnail)) {
    return thumbnail
  }

  const preview = String(item?.preview_asset || '').trim()
  if (isUsableCatalogImageSrc(preview)) {
    return preview
  }

  return generateCatalogPlaceholderDataUri(item)
}
