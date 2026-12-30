import React from 'react'
import { t, translateServerLabel, useI18nTick } from '@/i18n/LanguageSelector'
import type { CatalogItem } from '@/api/catalog'
import { Button } from '@/components/ui'
import { generateCatalogPlaceholderDataUri, resolveCatalogPreviewImageSrc } from './catalogAssetFallback'

interface CatalogItemCardProps {
  item: CatalogItem
  isSelected: boolean
  isFavorite: boolean
  onSelect: (item: CatalogItem) => void
  onInsert: (item: CatalogItem) => void
  onToggleFavorite?: (item: CatalogItem) => void
  onDragStart?: (event: React.DragEvent<HTMLDivElement>) => void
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

function getCategoryColor(item: CatalogItem): { bg: string; accent: string; mark: string } {
  const category = String(item.category || '').toLowerCase()
  const discipline = String(item.discipline || '').toLowerCase()
  return CATEGORY_COLORS[category] || CATEGORY_COLORS[discipline] || CATEGORY_COLORS.default
}

export const CatalogItemCard: React.FC<CatalogItemCardProps> = ({
  item,
  isSelected,
  isFavorite,
  onSelect,
  onInsert,
  onToggleFavorite,
  onDragStart,
}) => {
  useI18nTick() // re-render ao trocar idioma/país
  const [imageError, setImageError] = React.useState(false)
  const [isHovering, setIsHovering] = React.useState(false)
  const [cursorPos, setCursorPos] = React.useState({ x: 0, y: 0 })
  const { bg } = getCategoryColor(item)
  const imageUrl = resolveCatalogPreviewImageSrc(item)
  const fallbackImageUrl = generateCatalogPlaceholderDataUri(item)
  const familyLabel = item.family_type || item.proxy_type || item.category
  const productLine = item.manufacturer || item.product_line || item.source_type

  const handleMouseMove = (event: React.MouseEvent<HTMLDivElement>) => {
    const rect = event.currentTarget.getBoundingClientRect()
    setCursorPos({
      x: event.clientX - rect.left,
      y: event.clientY - rect.top,
    })
  }

  const handleInsertClick = (event: React.MouseEvent) => {
    event.stopPropagation()
    onInsert(item)
  }

  const handleFavoriteClick = (event: React.MouseEvent) => {
    event.stopPropagation()
    onToggleFavorite?.(item)
  }

  const handleDragStart = (event: React.DragEvent<HTMLDivElement>) => {
    event.dataTransfer.effectAllowed = 'copy'
    event.dataTransfer.setData('application/aurion-catalog-item', item.id)
    onDragStart?.(event)
  }

  return (
    <div
      draggable
      onDragStart={handleDragStart}
      onClick={() => onSelect(item)}
      onMouseEnter={() => setIsHovering(true)}
      onMouseLeave={() => setIsHovering(false)}
      onMouseMove={handleMouseMove}
      className={`group relative cursor-pointer overflow-hidden rounded-2xl border bg-white transition duration-200 ${
        isSelected
          ? 'border-sky-500 shadow-[0_30px_70px_rgba(14,165,233,0.32)] ring-4 ring-sky-100 -translate-y-1'
          : 'border-slate-200 shadow-sm hover:-translate-y-0.5 hover:border-slate-300 hover:shadow-xl'
      }`}
      data-testid={`catalog-card-${item.id}`}
    >
      <div className="relative aspect-[4/3] w-full overflow-hidden" style={{ backgroundColor: bg }}>
        <img
          alt={item.name}
          src={imageError ? fallbackImageUrl : imageUrl}
          onError={() => setImageError(true)}
          className={`h-full w-full object-cover transition-transform duration-300 ${
            isHovering || isSelected ? 'scale-105' : 'group-hover:scale-105'
          }`}
        />
        {isHovering ? (
          <div
            className="pointer-events-none absolute inset-0 transition-opacity duration-200"
            style={{
              background: `radial-gradient(circle at ${cursorPos.x}px ${cursorPos.y}px, rgba(255,255,255,0.36) 0%, rgba(255,255,255,0) 70%)`,
            }}
          />
        ) : null}
          <div className="pointer-events-none absolute left-2 top-2">
          <span
            className={`inline-flex rounded-full border px-2 py-1 text-[11px] font-semibold ${
              item.placeholder
                ? 'border-amber-200 bg-amber-50/95 text-amber-700'
                : 'border-emerald-200 bg-emerald-50/95 text-emerald-700'
            }`}
          >
            {item.placeholder ? t('aurion.catcard_draft') : t('aurion.ws_ready')}
          </span>
        </div>
        {isSelected ? (
          <div className="pointer-events-none absolute right-2 top-2 rounded-full border border-sky-200 bg-white/95 px-3 py-1.5 text-[11px] font-semibold uppercase tracking-[0.14em] text-sky-700 shadow-sm">
            {t('aurion.badge_active')}
          </div>
        ) : null}
        {isHovering || isSelected ? (
          <div className="absolute inset-x-0 bottom-0 flex justify-center bg-gradient-to-t from-slate-950/52 to-transparent px-3 pb-3 pt-10">
            <Button
              type="button"
              size="sm"
              className="rounded-full bg-white/95 px-4 text-slate-900 hover:bg-white"
              onClick={handleInsertClick}
              data-testid={`catalog-quick-insert-${item.id}`}
            >
              {t('aurion.catcard_insert_now')}
            </Button>
          </div>
        ) : null}
      </div>

      <div className="space-y-3 p-3">
        <div>
          <div className="line-clamp-2 text-sm font-semibold leading-snug text-slate-950">{translateServerLabel(item.name)}</div>
          <div className="mt-1 text-xs text-slate-500">{familyLabel ? translateServerLabel(familyLabel) : familyLabel}</div>
          {productLine ? <div className="mt-1 truncate text-[11px] text-slate-400">{translateServerLabel(productLine)}</div> : null}
        </div>

        {(item.tags ?? []).length ? (
          <div className="flex flex-wrap gap-1">
            {(item.tags ?? []).slice(0, 2).map((tag) => (
              <span key={tag} className="rounded-full border border-slate-200 bg-slate-50 px-2 py-0.5 text-[10px] text-slate-600">
                {translateServerLabel(tag)}
              </span>
            ))}
          </div>
        ) : null}

        <div className="flex gap-2 pt-1">
          <Button
            type="button"
            size="sm"
            className="flex-1 rounded-full"
            onClick={handleInsertClick}
            data-testid={`catalog-insert-${item.id}`}
          >
            {t('aurion.insert')}
          </Button>

          {onToggleFavorite ? (
            <Button
              type="button"
              size="sm"
              variant={isFavorite ? 'default' : 'outline'}
              onClick={handleFavoriteClick}
              className="rounded-full px-3"
              title={isFavorite ? t('aurion.catcard_remove_favorite') : t('aurion.catcard_add_favorite')}
            >
              {isFavorite ? t('aurion.catcard_fav') : '+'}
            </Button>
          ) : null}
        </div>
      </div>
    </div>
  )
}
