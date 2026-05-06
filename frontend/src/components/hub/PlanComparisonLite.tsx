import React from 'react'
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
  return (
    <section className="bg-white border border-gray-200 rounded-lg p-4 overflow-auto">
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-sm font-semibold text-gray-900">Comparativo rapido de planos</h3>
        <span className="text-xs text-gray-500">
          Plano atual: {currentPlan} | modulos liberados: {licensedModuleCount}
        </span>
      </div>

      <table className="w-full text-xs text-left">
        <thead>
          <tr className="text-gray-600 border-b border-gray-200">
            <th className="py-2 pr-2">Recurso</th>
            <th className="py-2 pr-2">Trial</th>
            <th className="py-2 pr-2">Starter</th>
            <th className="py-2 pr-2">Pro</th>
            <th className="py-2">Enterprise</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.feature} className="border-b border-gray-100">
              <td className="py-2 pr-2 text-gray-900">{row.feature}</td>
              <td className="py-2 pr-2 text-gray-700">{row.trial}</td>
              <td className="py-2 pr-2 text-gray-700">{row.starter}</td>
              <td className="py-2 pr-2 text-gray-700">{row.pro}</td>
              <td className="py-2 text-gray-700">{row.enterprise}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  )
}
