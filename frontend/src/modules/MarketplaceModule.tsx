import React from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'
import {
  pluginsAPI,
  type ListPluginsResponse,
  type MarketplacePlugin,
  type PluginOperationResponse,
} from '../api/plugins'
import {
  PluginDetails,
  PluginList,
} from '../components/marketplace'

export const MarketplaceModule: React.FC = () => {
  useI18nTick() // re-render ao trocar idioma/país
  const [plugins, setPlugins] = React.useState<MarketplacePlugin[]>([])
  const [selectedPlugin, setSelectedPlugin] = React.useState<MarketplacePlugin | null>(null)
  const [source, setSource] = React.useState<ListPluginsResponse['source']>('fallback')
  const [loading, setLoading] = React.useState(false)
  const [installingPlugin, setInstallingPlugin] = React.useState<string>('')
  const [executingPlugin, setExecutingPlugin] = React.useState<string>('')
  const [errorMessage, setErrorMessage] = React.useState('')
  const [statusMessage, setStatusMessage] = React.useState('')

  const updatePluginStatus = React.useCallback(
    (pluginName: string, nextStatus: MarketplacePlugin['status']) => {
      setPlugins((rows) =>
        rows.map((row) => (row.name === pluginName ? { ...row, status: nextStatus } : row))
      )
      setSelectedPlugin((current) =>
        current && current.name === pluginName ? { ...current, status: nextStatus } : current
      )
    },
    []
  )

  const syncSelection = React.useCallback((rows: MarketplacePlugin[]) => {
    if (!rows.length) {
      setSelectedPlugin(null)
      return
    }

    setSelectedPlugin((current) => {
      if (!current) {
        return rows[0]
      }
      const updated = rows.find((row) => row.name === current.name)
      return updated ?? rows[0]
    })
  }, [])

  const loadPlugins = React.useCallback(async () => {
    setLoading(true)
    setErrorMessage('')
    try {
      const payload = await pluginsAPI.listPlugins()
      setPlugins(payload.plugins)
      setSource(payload.source)
      syncSelection(payload.plugins)
      if (payload.source === 'fallback') {
        setStatusMessage((current) => current || t('aurion.mp_fallback_mode'))
      }
    } catch {
      setErrorMessage(t('aurion.mp_err_load'))
    } finally {
      setLoading(false)
    }
  }, [syncSelection])

  React.useEffect(() => {
    void loadPlugins()
  }, [loadPlugins])

  const handleInstall = React.useCallback(
    async (pluginName: string) => {
      setInstallingPlugin(pluginName)
      setErrorMessage('')
      setStatusMessage('')
      try {
        const result: PluginOperationResponse = await pluginsAPI.installPlugin(pluginName)
        if (!result.ok) {
          updatePluginStatus(pluginName, 'error')
          setErrorMessage(result.message ?? t('aurion.mp_err_install'))
          return
        }

      updatePluginStatus(pluginName, result.status)
      setStatusMessage(
        result.source === 'api'
          ? t('aurion.mp_installed_ok_template', undefined, { plugin: result.plugin })
          : t('aurion.mp_installed_fallback_template', undefined, { plugin: result.plugin })
      )
      await loadPlugins()
      } catch {
        setErrorMessage(t('aurion.mp_err_install'))
      } finally {
        setInstallingPlugin('')
      }
    },
    [loadPlugins, updatePluginStatus]
  )

  const handleExecute = React.useCallback(async (pluginName: string) => {
    setExecutingPlugin(pluginName)
    setErrorMessage('')
    setStatusMessage('')
    try {
      const result = await pluginsAPI.executePlugin(pluginName, {
        trigger: 'marketplace_ui',
      })
      if (!result.ok) {
        updatePluginStatus(pluginName, 'error')
        setErrorMessage(result.message ?? t('aurion.mp_err_execute'))
        return
      }

      updatePluginStatus(pluginName, result.status)
      setStatusMessage(
        result.source === 'api'
          ? t('aurion.mp_executed_ok_template', undefined, { plugin: result.plugin })
          : t('aurion.mp_executed_fallback_template', undefined, { plugin: result.plugin })
      )
    } catch {
      updatePluginStatus(pluginName, 'error')
      setErrorMessage(t('aurion.mp_err_execute'))
    } finally {
      setExecutingPlugin('')
    }
  }, [updatePluginStatus])

  return (
    <div className="h-full w-full p-5 space-y-4 bg-gray-100 overflow-auto">
      <header className="bg-white border border-gray-200 rounded-lg p-4 flex items-start justify-between">
        <div>
          <h2 className="text-xl font-semibold text-gray-900">{t('aurion.mp_plugins')}</h2>
          <p className="text-sm text-gray-600">
            {t('aurion.mp_subtitle')}
          </p>
        </div>
        <button
          type="button"
          className="h-9 px-3 rounded-md border border-gray-300 text-sm text-gray-700 hover:bg-gray-50"
          onClick={() => {
            void loadPlugins()
          }}
        >
          {t('aurion.update')}
        </button>
      </header>

      <div className="text-xs text-gray-500" data-testid="marketplace-source">
        {t('aurion.mp_source_template', undefined, { source })}
      </div>

      {errorMessage ? <div className="text-sm text-red-600">{errorMessage}</div> : null}
      {statusMessage ? <div className="text-sm text-emerald-700">{statusMessage}</div> : null}

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        <section className="space-y-2">
          <h3 className="text-sm font-semibold text-gray-700">{t('aurion.mp_plugins')}</h3>
          <PluginList
            plugins={plugins}
            selectedPluginName={selectedPlugin?.name}
            loading={loading || installingPlugin.length > 0}
            onSelect={setSelectedPlugin}
            onInstall={handleInstall}
          />
        </section>

        <section className="space-y-2">
          <h3 className="text-sm font-semibold text-gray-700">{t('aurion.mp_details')}</h3>
          <PluginDetails
            plugin={selectedPlugin}
            executionLoading={executingPlugin.length > 0}
            onExecute={handleExecute}
          />
        </section>
      </div>
    </div>
  )
}
