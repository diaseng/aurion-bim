import React from 'react'
import { translateServerLabel, useI18nTick } from '@/i18n/LanguageSelector'

interface BasicMetricsCardProps {
  label: string
  value: string | number
  hint?: string
}

export const BasicMetricsCard: React.FC<BasicMetricsCardProps> = ({ label, value, hint }) => {
  useI18nTick() // re-render ao trocar idioma/país
  return (
    <div className="bg-white border border-gray-200 rounded-lg p-4">
      <p className="text-sm text-gray-500">{translateServerLabel(label)}</p>
      <p className="text-2xl font-semibold text-gray-900 mt-1">{value}</p>
      {hint ? <p className="text-xs text-gray-500 mt-1">{translateServerLabel(hint)}</p> : null}
    </div>
  )
}

