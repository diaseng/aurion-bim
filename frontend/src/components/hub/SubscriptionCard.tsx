import React from 'react'
import { t, translateServerLabel, useI18nTick } from '@/i18n/LanguageSelector'
import { aurionBrand } from '@/theme/aurionBrand'

export interface SubscriptionCardProps {
  title: string
  priceLabel: string
  subtitle: string
  highlights: string[]
  cta: string
  featured?: boolean
  current?: boolean
  disabled?: boolean
  onAction: () => void
}

export const SubscriptionCard: React.FC<SubscriptionCardProps> = ({
  title,
  priceLabel,
  subtitle,
  highlights,
  cta,
  featured = false,
  current = false,
  disabled = false,
  onAction,
}) => {
  useI18nTick() // re-render ao trocar idioma/país
  return (
    <article
      className={`rounded-lg border p-4 flex flex-col gap-3 ${
        featured ? 'bg-blue-50' : 'border-gray-200 bg-white'
      }`}
      style={featured ? { borderColor: aurionBrand.colors.secondary } : undefined}
    >
      <div>
        <div className="flex items-center justify-between">
          <h3 className="text-base font-semibold text-gray-900">{translateServerLabel(title)}</h3>
          {current ? (
            <span
              className="text-[11px] px-2 py-1 rounded text-white"
              style={{ backgroundColor: '#059669' }}
            >
              {t('aurion.hub_current')}
            </span>
          ) : featured ? (
            <span
              className="text-[11px] px-2 py-1 rounded text-white"
              style={{ backgroundColor: aurionBrand.colors.primary }}
            >
              {t('aurion.hub_featured')}
            </span>
          ) : null}
        </div>
        <p className="text-2xl font-bold text-gray-900 mt-2">{priceLabel}</p>
        <p className="text-xs text-gray-600 mt-1">{translateServerLabel(subtitle)}</p>
      </div>

      <ul className="text-sm text-gray-700 space-y-1">
        {highlights.map((item) => (
          <li key={item}>- {translateServerLabel(item)}</li>
        ))}
      </ul>

      <button
        type="button"
        className="h-9 px-3 rounded-md border text-sm font-medium"
        style={
          disabled
            ? {
                backgroundColor: '#f5f5f5',
                color: '#6b7280',
                borderColor: '#d1d5db',
              }
            : featured
            ? {
                backgroundColor: aurionBrand.colors.primary,
                color: '#ffffff',
                borderColor: aurionBrand.colors.primary,
              }
            : {
                backgroundColor: '#ffffff',
                color: aurionBrand.colors.textPrimary,
                borderColor: aurionBrand.colors.border,
              }
        }
        onClick={onAction}
        disabled={disabled}
      >
        {translateServerLabel(cta)}
      </button>
    </article>
  )
}
