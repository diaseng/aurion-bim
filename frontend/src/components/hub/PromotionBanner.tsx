import React from 'react'
import { translateServerLabel, useI18nTick } from '@/i18n/LanguageSelector'

export interface PromotionBannerProps {
  title: string
  description: string
  cta: string
  tone: 'trial' | 'monthly' | 'annual' | 'premium'
  onAction: () => void
}

const toneClasses: Record<PromotionBannerProps['tone'], string> = {
  trial: 'border-emerald-200 bg-emerald-50 text-emerald-900',
  monthly: 'border-blue-200 bg-blue-50 text-blue-900',
  annual: 'border-indigo-200 bg-indigo-50 text-indigo-900',
  premium: 'border-amber-200 bg-amber-50 text-amber-900',
}

export const PromotionBanner: React.FC<PromotionBannerProps> = ({
  title,
  description,
  cta,
  tone,
  onAction,
}) => {
  useI18nTick() // re-render ao trocar idioma/país
  return (
    <div className={`border rounded-lg p-4 flex flex-col md:flex-row md:items-center md:justify-between gap-3 ${toneClasses[tone]}`}>
      <div>
        <h3 className="text-sm font-semibold">{translateServerLabel(title)}</h3>
        <p className="text-xs opacity-90 mt-1">{translateServerLabel(description)}</p>
      </div>
      <button
        type="button"
        className="h-9 px-3 rounded-md border border-current text-sm font-medium hover:bg-white/50"
        onClick={onAction}
      >
        {translateServerLabel(cta)}
      </button>
    </div>
  )
}
