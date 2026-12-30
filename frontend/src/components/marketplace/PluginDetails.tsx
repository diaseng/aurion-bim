import React from 'react'
import { t, translateServerLabel, useI18nTick } from '@/i18n/LanguageSelector'
import type { MarketplacePlugin } from '../../api/plugins'

interface PluginDetailsProps {
  plugin: MarketplacePlugin | null
  executionLoading?: boolean
  onExecute: (pluginName: string) => void
}

export const PluginDetails: React.FC<PluginDetailsProps> = ({
  plugin,
  executionLoading = false,
  onExecute,
}) => {
  useI18nTick() // re-render ao trocar idioma/país
  if (!plugin) {
    return (
      <section className="bg-white border border-gray-200 rounded-lg p-4 text-sm text-gray-600">
        {t('aurion.mp_select_plugin')}
      </section>
    )
  }

  return (
    <section className="bg-white border border-gray-200 rounded-lg p-4 space-y-3">
      <div>
        <h3 className="text-lg font-semibold text-gray-900">{plugin.name}</h3>
        <p className="text-sm text-gray-600">{plugin.description ? translateServerLabel(plugin.description) : t('aurion.mp_no_description')}</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-2 text-sm">
        <div className="border border-gray-200 rounded p-2">
          <p className="text-gray-500">{t('aurion.mp_version')}</p>
          <p className="font-medium text-gray-900">{plugin.version ?? '0.1.0'}</p>
        </div>
        <div className="border border-gray-200 rounded p-2">
          <p className="text-gray-500">{t('aurion.mp_author')}</p>
          <p className="font-medium text-gray-900">{plugin.author ?? t('aurion.mp_unknown')}</p>
        </div>
        <div className="border border-gray-200 rounded p-2 md:col-span-2">
          <p className="text-gray-500">{t('aurion.mp_entrypoint')}</p>
          <p className="font-mono text-xs text-gray-800">{plugin.entrypoint ?? t('aurion.pipeline_na')}</p>
        </div>
      </div>

      <button
        type="button"
        className="h-9 px-3 rounded-md border border-blue-300 text-blue-700 text-sm hover:bg-blue-50 disabled:opacity-60"
        disabled={plugin.status === 'available' || executionLoading}
        onClick={() => onExecute(plugin.name)}
      >
        {executionLoading ? t('aurion.mp_executing') : t('aurion.mp_execute')}
      </button>
    </section>
  )
}
