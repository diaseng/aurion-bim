import React from 'react'
import { t, translateServerLabel, useI18nTick } from '@/i18n/LanguageSelector'
import type { LicensingPlan } from '@/api/licensing'

export interface PlanComparisonRow {
  feature: string
  trial: string
  starter: string
  pro: string
  enterprise: string
}

export interface PlanComparisonLiteProps {
  rows: PlanComparisonRow[]
  currentPlan: LicensingPlan
  licensedModuleCount?: number
}

export const PlanComparisonLite: React.FC<PlanComparisonLiteProps> = ({
  rows,
  currentPlan,
  licensedModuleCount = 0,
}) => {
  useI18nTick() // re-render ao trocar idioma/país
  return (
    <section className="bg-white border border-gray-200 rounded-lg p-4 overflow-auto">
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-sm font-semibold text-gray-900">{t('aurion.hub_plan_compare_title')}</h3>
        <span className="text-xs text-gray-500">
          {t('aurion.hub_current_plan_template', undefined, { plan: currentPlan, count: licensedModuleCount })}
        </span>
      </div>

      <table className="w-full text-xs text-left">
        <thead>
          <tr className="text-gray-600 border-b border-gray-200">
            <th className="py-2 pr-2">{t('aurion.hub_feature')}</th>
            <th className="py-2 pr-2">{t('aurion.hub_trial')}</th>
            <th className="py-2 pr-2">{t('aurion.hub_starter')}</th>
            <th className="py-2 pr-2">{t('aurion.hub_pro')}</th>
            <th className="py-2">{t('aurion.hub_enterprise')}</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={translateServerLabel(row.feature)} className="border-b border-gray-100">
              <td className="py-2 pr-2 text-gray-900">{translateServerLabel(row.feature)}</td>
              <td className="py-2 pr-2 text-gray-700">{translateServerLabel(row.trial)}</td>
              <td className="py-2 pr-2 text-gray-700">{translateServerLabel(row.starter)}</td>
              <td className="py-2 pr-2 text-gray-700">{translateServerLabel(row.pro)}</td>
              <td className="py-2 text-gray-700">{translateServerLabel(row.enterprise)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  )
}
