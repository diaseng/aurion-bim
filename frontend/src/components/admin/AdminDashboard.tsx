import React from 'react'
import { t, translateServerLabel, useI18nTick } from '@/i18n/LanguageSelector'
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
  useI18nTick() // re-render ao trocar idioma/país
  const summary = summarizeEngineHealth(health?.engines)

  return (
    <section className="space-y-4">
      <div className="flex items-start justify-between">
        <div>
          <h3 className="text-lg font-semibold text-gray-900">{t('aurion.admin_dashboard_title')}</h3>
          <p className="text-sm text-gray-600">
            {t('aurion.admin_dashboard_desc')}
          </p>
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
      {loading ? <div className="text-sm text-gray-600">{t('aurion.admin_loading_dashboard')}</div> : null}

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
        <BasicMetricsCard
          label={t('aurion.admin_overall_status')}
          value={health?.status ? translateServerLabel(health.status) : t('aurion.mp_unknown')}
          hint={t('aurion.admin_orchestrator_template', undefined, { name: health?.orchestrator ?? t('aurion.pipeline_na') })}
        />
        <BasicMetricsCard
          label={t('aurion.admin_engines_summary')}
          value={t('aurion.admin_online_template', undefined, { online: summary.online, total: summary.total })}
          hint={t('aurion.admin_offline_unknown_template', undefined, { offline: summary.offline, unknown: summary.unknown })}
        />
        <BasicMetricsCard
          label={t('aurion.admin_active_jobs')}
          value={metrics?.active_jobs ?? 0}
        />
        <BasicMetricsCard
          label={t('aurion.admin_projects_total')}
          value={metrics?.projects_total ?? 0}
        />
        <BasicMetricsCard
          label={t('aurion.admin_engines_total')}
          value={metrics?.engines_total ?? 0}
        />
        <BasicMetricsCard
          label={t('aurion.admin_api_uptime')}
          value={health?.uptime ?? t('aurion.pipeline_na')}
        />
      </div>
    </section>
  )
}

