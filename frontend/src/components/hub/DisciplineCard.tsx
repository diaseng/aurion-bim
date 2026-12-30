import React from 'react'
import { t, translateServerLabel, useI18nTick } from '@/i18n/LanguageSelector'
import { aurionBrand } from '@/theme/aurionBrand'

export interface DisciplineCardProps {
  id: string
  name: string
  description: string
  iconSrc?: string
  status: string
  planAvailability: string
  actionLabel: string
  available: boolean
  actionDisabled?: boolean
  onAction: () => void
}

export const DisciplineCard: React.FC<DisciplineCardProps> = ({
  id,
  name,
  description,
  iconSrc,
  status,
  planAvailability,
  actionLabel,
  available,
  actionDisabled = false,
  onAction,
}) => {
  useI18nTick() // re-render ao trocar idioma/país
  return (
    <article
      data-testid={`discipline-card-${id}`}
      className="bg-white border border-gray-200 rounded-lg p-4 flex flex-col gap-3"
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-start gap-3">
          {iconSrc ? (
            <img
              src={iconSrc}
              alt=""
              className="h-10 w-10 rounded-xl border border-slate-200 bg-slate-50 p-1 object-contain"
            />
          ) : null}
          <div>
            <h3 className="text-base font-semibold text-gray-900">{translateServerLabel(name)}</h3>
            <p className="text-sm text-gray-600 mt-1">{translateServerLabel(description)}</p>
          </div>
        </div>
        <span
          className={`text-xs font-medium px-2 py-1 rounded ${
            available ? 'bg-emerald-100 text-emerald-700' : 'bg-amber-100 text-amber-700'
          }`}
        >
          {translateServerLabel(status)}
        </span>
      </div>

      <div className="text-xs text-gray-500">
        {t('aurion.hub_plan_availability')} <span className="font-medium text-gray-700">{translateServerLabel(planAvailability)}</span>
      </div>

      <button
        type="button"
        className="h-9 px-3 rounded-md text-sm font-medium border"
        style={
          actionDisabled
            ? {
                backgroundColor: '#f5f5f5',
                borderColor: '#d1d5db',
                color: '#6b7280',
              }
            : available
            ? {
                backgroundColor: aurionBrand.colors.primary,
                borderColor: aurionBrand.colors.primary,
                color: '#ffffff',
              }
            : {
                backgroundColor: '#ffffff',
                borderColor: aurionBrand.colors.secondary,
                color: aurionBrand.colors.primary,
              }
        }
        onClick={onAction}
        disabled={actionDisabled}
      >
        {translateServerLabel(actionLabel)}
      </button>
    </article>
  )
}
