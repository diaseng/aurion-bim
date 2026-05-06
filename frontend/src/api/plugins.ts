import { resolveApiBaseUrl } from './base'

export type MarketplacePluginStatus = 'available' | 'installed' | 'executed' | 'error'

export interface MarketplacePlugin {
  name: string
  version?: string
  author?: string
  description?: string
  entrypoint?: string
  status: MarketplacePluginStatus
}

export interface ListPluginsResponse {
  plugins: MarketplacePlugin[]
  source: 'api' | 'fallback'
}

export interface PluginOperationResponse {
  ok: boolean
  plugin: string
  status: MarketplacePluginStatus
  source: 'api' | 'fallback'
  message?: string
  result?: Record<string, unknown>
}

const API_BASE_URL = resolveApiBaseUrl()

const FALLBACK_PLUGINS: MarketplacePlugin[] = [
  {
    name: 'ifc_validator',
    version: '0.1.0',
    author: 'Aurion',
    description: 'Valida estrutura basica IFC antes da importacao.',
    entrypoint: 'plugins.ifc_validator.run',
    status: 'available',
  },
  {
    name: 'quantities_quick_report',
    version: '0.1.0',
    author: 'Aurion',
    description: 'Gera relatorio resumido de quantitativos.',
    entrypoint: 'plugins.quantities_quick_report.run',
    status: 'available',
  },
]

const fallbackPluginNames = new Set(FALLBACK_PLUGINS.map((plugin) => plugin.name))
const installedPlugins = new Set<string>()
const executedPlugins = new Set<string>()

async function parseJsonSafe(response: Response): Promise<any> {
  try {
    return await response.json()
  } catch {
    return {}
  }
}

function isKnownStatus(value: string): value is MarketplacePluginStatus {
  return value === 'available' || value === 'installed' || value === 'executed' || value === 'error'
}

function statusForPlugin(name: string, defaultStatus: MarketplacePluginStatus): MarketplacePluginStatus {
  if (executedPlugins.has(name)) {
    return 'executed'
  }
  if (installedPlugins.has(name)) {
    return 'installed'
  }
  return defaultStatus
}

function normalizeApiPlugin(raw: any): MarketplacePlugin {
  const pluginName = String(raw?.name ?? raw?.plugin ?? '').trim() || `plugin_${Date.now()}`
  const candidateStatus = String(raw?.status ?? '').trim().toLowerCase()
  const baseStatus: MarketplacePluginStatus = isKnownStatus(candidateStatus)
    ? candidateStatus
    : 'available'

  return {
    name: pluginName,
    version: raw?.version ? String(raw.version) : '0.1.0',
    author: raw?.author ? String(raw.author) : 'unknown',
    description: raw?.description ? String(raw.description) : 'Plugin sem descricao',
    entrypoint: raw?.entrypoint ? String(raw.entrypoint) : undefined,
    status: statusForPlugin(pluginName, baseStatus),
  }
}

function mergeOperationStatus(plugins: MarketplacePlugin[]): MarketplacePlugin[] {
  return plugins.map((plugin) => ({
    ...plugin,
    status: statusForPlugin(plugin.name, plugin.status),
  }))
}

function fallbackPluginsResponse(): ListPluginsResponse {
  return {
    plugins: mergeOperationStatus(FALLBACK_PLUGINS),
    source: 'fallback',
  }
}

function extractErrorMessage(payload: any, fallbackMessage: string): string {
  const detail = payload?.detail
  if (typeof detail === 'string' && detail.trim()) {
    return detail.trim()
  }
  const message = payload?.message
  if (typeof message === 'string' && message.trim()) {
    return message.trim()
  }
  return fallbackMessage
}

export const pluginsAPI = {
  async listPlugins(): Promise<ListPluginsResponse> {
    try {
      const response = await fetch(`${API_BASE_URL}/plugins/list`, {
        method: 'GET',
        headers: {
          Accept: 'application/json',
        },
      })

      if (!response.ok) {
        throw new Error(`list plugins failed (${response.status})`)
      }

      const payload = await parseJsonSafe(response)
      const pluginRows = Array.isArray(payload?.plugins)
        ? payload.plugins
        : Array.isArray(payload)
          ? payload
          : []

      if (!pluginRows.length) {
        return fallbackPluginsResponse()
      }

      const normalized = pluginRows.map(normalizeApiPlugin)
      return {
        plugins: mergeOperationStatus(normalized),
        source: 'api',
      }
    } catch {
      return fallbackPluginsResponse()
    }
  },

  async installPlugin(pluginName: string): Promise<PluginOperationResponse> {
    const normalizedName = pluginName.trim()
    if (!normalizedName) {
      return {
        ok: false,
        plugin: pluginName,
        status: 'error',
        source: 'fallback',
        message: 'plugin_name is required.',
      }
    }

    try {
      const response = await fetch(`${API_BASE_URL}/plugins/install`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Accept: 'application/json',
        },
        body: JSON.stringify({
          plugin_name: normalizedName,
          name: normalizedName,
        }),
      })

      const payload = await parseJsonSafe(response)
      if (!response.ok) {
        if (response.status === 404) {
          throw new Error(`install plugin fallback (${response.status})`)
        }
        if (response.status >= 400 && response.status < 500) {
          return {
            ok: false,
            plugin: normalizedName,
            status: 'error',
            source: 'api',
            message: extractErrorMessage(payload, 'Falha ao instalar plugin.'),
          }
        }
        throw new Error(`install plugin failed (${response.status})`)
      }

      installedPlugins.add(normalizedName)
      return {
        ok: true,
        plugin: normalizedName,
        status: 'installed',
        source: 'api',
        message: typeof payload?.status === 'string' ? payload.status : 'installed',
      }
    } catch {
      if (!fallbackPluginNames.has(normalizedName)) {
        return {
          ok: false,
          plugin: normalizedName,
          status: 'error',
          source: 'fallback',
          message: `Plugin '${normalizedName}' not found.`,
        }
      }

      installedPlugins.add(normalizedName)
      return {
        ok: true,
        plugin: normalizedName,
        status: 'installed',
        source: 'fallback',
        message: 'Operacao confirmada em modo fallback local.',
      }
    }
  },

  async executePlugin(
    pluginName: string,
    payload: Record<string, unknown> = {}
  ): Promise<PluginOperationResponse> {
    const normalizedName = pluginName.trim()
    if (!normalizedName) {
      return {
        ok: false,
        plugin: pluginName,
        status: 'error',
        source: 'fallback',
        message: 'plugin_name is required.',
      }
    }

    try {
      const response = await fetch(`${API_BASE_URL}/plugins/execute`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Accept: 'application/json',
        },
        body: JSON.stringify({
          plugin_name: normalizedName,
          name: normalizedName,
          payload,
        }),
      })

      const responsePayload = await parseJsonSafe(response)
      if (!response.ok) {
        if (response.status === 404) {
          throw new Error(`execute plugin fallback (${response.status})`)
        }
        if (response.status >= 400 && response.status < 500) {
          return {
            ok: false,
            plugin: normalizedName,
            status: 'error',
            source: 'api',
            message: extractErrorMessage(responsePayload, 'Falha ao executar plugin.'),
          }
        }
        throw new Error(`execute plugin failed (${response.status})`)
      }

      installedPlugins.add(normalizedName)
      executedPlugins.add(normalizedName)

      return {
        ok: true,
        plugin: normalizedName,
        status: 'executed',
        source: 'api',
        message: typeof responsePayload?.status === 'string' ? responsePayload.status : 'executed',
        result:
          responsePayload?.result && typeof responsePayload.result === 'object'
            ? responsePayload.result
            : {},
      }
    } catch {
      if (!installedPlugins.has(normalizedName)) {
        return {
          ok: false,
          plugin: normalizedName,
          status: 'error',
          source: 'fallback',
          message: 'Plugin nao instalado.',
        }
      }

      executedPlugins.add(normalizedName)
      return {
        ok: true,
        plugin: normalizedName,
        status: 'executed',
        source: 'fallback',
        message: 'Execucao simulada em modo fallback local.',
        result: { echo: payload },
      }
    }
  },
}
