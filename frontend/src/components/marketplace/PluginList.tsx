import React from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'
import type { MarketplacePlugin } from '../../api/plugins'
import { PluginCard } from './PluginCard'

interface PluginListProps {
  plugins: MarketplacePlugin[]
  selectedPluginName?: string
  loading?: boolean
  onSelect: (plugin: MarketplacePlugin) => void
  onInstall: (pluginName: string) => void
}

export const PluginList: React.FC<PluginListProps> = ({
  plugins,
  selectedPluginName,
  loading = false,
  onSelect,
  onInstall,
}) => {
  useI18nTick() // re-render ao trocar idioma/país
  if (!plugins.length) {
    return (
      <div className="bg-white border border-gray-200 rounded-lg p-4 text-sm text-gray-600">
        {t('aurion.mp_none_available')}
      </div>
    )
  }

  return (
    <div className="space-y-3">
      {plugins.map((plugin) => (
        <PluginCard
          key={plugin.name}
          plugin={plugin}
          selected={selectedPluginName === plugin.name}
          loading={loading}
          onSelect={onSelect}
          onInstall={onInstall}
        />
      ))}
    </div>
  )
}
