import React from 'react'
import type {
  AdminBasicMetricsResponse,
  AdminEngineHealthEntry,
  AdminSystemHealthResponse,
} from '../../api/admin'
import { BasicMetricsCard } from './BasicMetricsCard'

interface AdminDashboardProps {
  health: AdminSystemHealthResponse | null
  metrics: AdminBasicMetricsResponse | null
  loading?: boolean
  errorMessage?: string
  onRefresh?: () => void
}

function summarizeEngineHealth(
  engines: Record<string, AdminEngineHealthEntry> | undefined
): { total: number; online: number; offline: number; unknown: number } {
  if (!engines) {
    return { total: 0, online: 0, offline: 0, unknown: 0 }
  }

  const entries = Object.values(engines)
  let online = 0
  let offline = 0
  let unknown = 0

  entries.forEach((entry) => {
    if (entry.ok === true) {
      online += 1
      return
    }
    if (entry.ok === false) {
      offline += 1
      return
    }

    const statusText = String(entry.status ?? '').toLowerCase()
    if (statusText === 'online') {
      online += 1
    } else if (statusText === 'offline') {
      offline += 1
    } else {
      unknown += 1
    }
  })

  return { total: entries.length, online, offline, unknown }
}

export const AdminDashboard: React.FC<AdminDashboardProps> = ({
  health,
  metrics,
  loading = false,
  errorMessage,
  onRefresh,
}) => {
  const summary = summarizeEngineHealth(health?.engines)

  return (
    <section className="space-y-4">
      <div className="flex items-start justify-between">
        <div>
          <h3 className="text-lg font-semibold text-gray-900">Admin Dashboard</h3>
          <p className="text-sm text-gray-600">
            Health geral do sistema e m&eacute;tricas operacionais b&aacute;sicas.
          </p>
        </div>
        {onRefresh ? (
          <button
            type="button"
            className="h-9 px-3 rounded-md border border-gray-300 text-sm text-gray-700 hover:bg-gray-50"
            onClick={onRefresh}
          >
            Atualizar
          </button>
        ) : null}
      </div>

      {errorMessage ? <div className="text-sm text-red-600">{errorMessage}</div> : null}
      {loading ? <div className="text-sm text-gray-600">Carregando dashboard...</div> : null}

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
        <BasicMetricsCard
          label="Status geral"
          value={health?.status ?? 'unknown'}
          hint={`Orchestrator: ${health?.orchestrator ?? 'n/a'}`}
        />
        <BasicMetricsCard
          label="Engines summary"
          value={`${summary.online}/${summary.total} online`}
          hint={`offline: ${summary.offline} | unknown: ${summary.unknown}`}
        />
        <BasicMetricsCard
          label="Active jobs"
          value={metrics?.active_jobs ?? 0}
        />
        <BasicMetricsCard
          label="Projects total"
          value={metrics?.projects_total ?? 0}
        />
        <BasicMetricsCard
          label="Engines total"
          value={metrics?.engines_total ?? 0}
        />
        <BasicMetricsCard
          label="Admin API uptime"
          value={health?.uptime ?? 'n/a'}
        />
      </div>
    </section>
  )
}

