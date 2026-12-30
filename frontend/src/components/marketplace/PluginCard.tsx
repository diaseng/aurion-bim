import React from 'react'
import { t, translateServerLabel, useI18nTick } from '@/i18n/LanguageSelector'
import type { MarketplacePlugin } from '../../api/plugins'
import { PluginInstallButton } from './PluginInstallButton'

interface PluginCardProps {
  plugin: MarketplacePlugin
  selected: boolean
  loading?: boolean
  onSelect: (plugin: MarketplacePlugin) => void
  onInstall: (pluginName: string) => void
}

export const PluginCard: React.FC<PluginCardProps> = ({
  plugin,
  selected,
  loading = false,
  onSelect,
  onInstall,
}) => {
  useI18nTick() // re-render ao trocar idioma/país
  return (
    <article
      className={`border rounded-lg p-3 space-y-2 cursor-pointer ${
        selected ? 'border-blue-400 bg-blue-50' : 'border-gray-200 bg-white'
      }`}
      onClick={() => onSelect(plugin)}
      role="button"
      tabIndex={0}
      onKeyDown={(event) => {
        if (event.key === 'Enter' || event.key === ' ') {
          event.preventDefault()
          onSelect(plugin)
        }
      }}
    >
      <div className="flex items-start justify-between gap-2">
        <div>
          <h4 className="font-semibold text-gray-900">{plugin.name}</h4>
          <p className="text-xs text-gray-500">v{plugin.version ?? '0.1.0'}</p>
        </div>
        <span
          className={`text-xs px-2 py-1 rounded ${
            plugin.status === 'installed'
              ? 'bg-emerald-100 text-emerald-700'
              : plugin.status === 'executed'
                ? 'bg-blue-100 text-blue-700'
                : plugin.status === 'error'
                  ? 'bg-red-100 text-red-700'
                  : 'bg-gray-100 text-gray-700'
          }`}
        >
          {translateServerLabel(plugin.status)}
        </span>
      </div>

      <p className="text-sm text-gray-600">{plugin.description ? translateServerLabel(plugin.description) : t('aurion.mp_no_description')}</p>

      <div className="flex justify-end">
        <PluginInstallButton
          pluginName={plugin.name}
          installed={plugin.status === 'installed' || plugin.status === 'executed'}
          loading={loading}
          onInstall={onInstall}
        />
      </div>
    </article>
  )
}
