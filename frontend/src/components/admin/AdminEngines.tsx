import React from 'react'
import { t, translateServerLabel, useI18nTick } from '@/i18n/LanguageSelector'
import type { AdminEngineRow } from '../../api/admin'

interface AdminEnginesProps {
  engines: AdminEngineRow[]
  loading?: boolean
  errorMessage?: string
  onRefresh?: () => void
}

export const AdminEngines: React.FC<AdminEnginesProps> = ({
  engines,
  loading = false,
  errorMessage,
  onRefresh,
}) => {
  useI18nTick() // re-render ao trocar idioma/país
  return (
    <section className="space-y-4">
      <div className="flex items-start justify-between">
        <div>
          <h3 className="text-lg font-semibold text-gray-900">{t('aurion.admin_engines')}</h3>
          <p className="text-sm text-gray-600">{t('aurion.admin_engines_desc')}</p>
        </div>
        {onRefresh ? (
          <button
            type="button"
            className="h-9 px-3 rounded-md border border-gray-300 text-sm text-gray-700 hover:bg-gray-50"
            onClick={onRefresh}
          >
            {t('aurion.update')}
          </button>
        ) : null}
      </div>

      {errorMessage ? <div className="text-sm text-red-600">{errorMessage}</div> : null}
      {loading ? <div className="text-sm text-gray-600">{t('aurion.admin_loading_engines')}</div> : null}

      <div className="bg-white border border-gray-200 rounded-lg overflow-hidden">
        <table className="min-w-full text-sm">
          <thead className="bg-gray-50">
            <tr>
              <th className="text-left px-4 py-3 font-medium text-gray-700">{t('aurion.admin_engine')}</th>
              <th className="text-left px-4 py-3 font-medium text-gray-700">{t('aurion.admin_status')}</th>
            </tr>
          </thead>
          <tbody>
            {engines.length === 0 ? (
              <tr>
                <td className="px-4 py-4 text-gray-500" colSpan={2}>
                  {t('aurion.admin_no_engine')}
                </td>
              </tr>
            ) : (
              engines.map((engine) => (
                <tr key={engine.name} className="border-t border-gray-200">
                  <td className="px-4 py-3 font-medium text-gray-900">{engine.name}</td>
                  <td className="px-4 py-3 text-gray-700">{translateServerLabel(engine.status)}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </section>
  )
}

