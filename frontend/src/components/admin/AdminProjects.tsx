import React from 'react'
import { t, translateServerLabel, useI18nTick } from '@/i18n/LanguageSelector'
import type { AdminProjectRow } from '../../api/admin'

interface AdminProjectsProps {
  projects: AdminProjectRow[]
  loading?: boolean
  errorMessage?: string
  onRefresh?: () => void
}

export const AdminProjects: React.FC<AdminProjectsProps> = ({
  projects,
  loading = false,
  errorMessage,
  onRefresh,
}) => {
  useI18nTick() // re-render ao trocar idioma/país
  return (
    <section className="space-y-4">
      <div className="flex items-start justify-between">
        <div>
          <h3 className="text-lg font-semibold text-gray-900">{t('aurion.admin_projects')}</h3>
          <p className="text-sm text-gray-600">{t('aurion.admin_projects_desc')}</p>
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
      {loading ? <div className="text-sm text-gray-600">{t('aurion.admin_loading_projects')}</div> : null}

      <div className="bg-white border border-gray-200 rounded-lg overflow-hidden">
        <table className="min-w-full text-sm">
          <thead className="bg-gray-50">
            <tr>
              <th className="text-left px-4 py-3 font-medium text-gray-700">project_id</th>
              <th className="text-left px-4 py-3 font-medium text-gray-700">name</th>
              <th className="text-left px-4 py-3 font-medium text-gray-700">created_at</th>
              <th className="text-left px-4 py-3 font-medium text-gray-700">status</th>
            </tr>
          </thead>
          <tbody>
            {projects.length === 0 ? (
              <tr>
                <td className="px-4 py-4 text-gray-500" colSpan={4}>
                  {t('aurion.admin_no_project')}
                </td>
              </tr>
            ) : (
              projects.map((project) => (
                <tr key={project.project_id} className="border-t border-gray-200">
                  <td className="px-4 py-3 font-mono text-xs text-gray-800">{project.project_id}</td>
                  <td className="px-4 py-3 text-gray-900">{project.name}</td>
                  <td className="px-4 py-3 text-gray-700">{project.created_at}</td>
                  <td className="px-4 py-3 text-gray-700">{translateServerLabel(project.status)}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </section>
  )
}

