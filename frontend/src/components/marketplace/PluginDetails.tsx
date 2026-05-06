import React from 'react'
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
  if (!plugin) {
    return (
      <section className="bg-white border border-gray-200 rounded-lg p-4 text-sm text-gray-600">
        Selecione um plugin para visualizar detalhes.
      </section>
    )
  }

  return (
    <section className="bg-white border border-gray-200 rounded-lg p-4 space-y-3">
      <div>
        <h3 className="text-lg font-semibold text-gray-900">{plugin.name}</h3>
        <p className="text-sm text-gray-600">{plugin.description ?? 'Sem descricao.'}</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-2 text-sm">
        <div className="border border-gray-200 rounded p-2">
          <p className="text-gray-500">Version</p>
          <p className="font-medium text-gray-900">{plugin.version ?? '0.1.0'}</p>
        </div>
        <div className="border border-gray-200 rounded p-2">
          <p className="text-gray-500">Author</p>
          <p className="font-medium text-gray-900">{plugin.author ?? 'unknown'}</p>
        </div>
        <div className="border border-gray-200 rounded p-2 md:col-span-2">
          <p className="text-gray-500">Entrypoint</p>
          <p className="font-mono text-xs text-gray-800">{plugin.entrypoint ?? 'n/a'}</p>
        </div>
      </div>

      <button
        type="button"
        className="h-9 px-3 rounded-md border border-blue-300 text-blue-700 text-sm hover:bg-blue-50 disabled:opacity-60"
        disabled={plugin.status === 'available' || executionLoading}
        onClick={() => onExecute(plugin.name)}
      >
        {executionLoading ? 'Executando...' : 'Execute plugin'}
      </button>
    </section>
  )
}
