import React from 'react'

interface PluginInstallButtonProps {
  pluginName: string
  installed: boolean
  loading?: boolean
  onInstall: (pluginName: string) => void
}

export const PluginInstallButton: React.FC<PluginInstallButtonProps> = ({
  pluginName,
  installed,
  loading = false,
  onInstall,
}) => {
  if (installed) {
    return (
      <span className="inline-flex h-8 items-center px-3 rounded-md border border-emerald-300 bg-emerald-50 text-emerald-700 text-sm">
        Installed
      </span>
    )
  }

  return (
    <button
      type="button"
      className="h-8 px-3 rounded-md border border-blue-300 text-blue-700 text-sm hover:bg-blue-50 disabled:opacity-60"
      disabled={loading}
      onClick={() => onInstall(pluginName)}
    >
      {loading ? 'Instalando...' : 'Install'}
    </button>
  )
}
