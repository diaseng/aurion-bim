import React from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'
import {
  AdminApiError,
  adminAPI,
  type AdminBasicMetricsResponse,
  type AdminEnginesResponse,
  type AdminProjectsResponse,
  type AdminSystemHealthResponse,
} from '../api/admin'
import {
  clearAdminSessionToken,
  getAdminSessionToken,
  setAdminSessionToken,
} from '../state/adminSession'
import {
  AdminDashboard,
  AdminEngines,
  AdminLogin,
  AdminProjects,
} from '../components/admin'

type AdminView = 'dashboard' | 'engines' | 'projects'

function isUnauthorizedError(error: unknown): boolean {
  return error instanceof AdminApiError && error.status === 401
}

export const AdminModule: React.FC = () => {
  useI18nTick() // re-render ao trocar idioma/país
  const [token, setToken] = React.useState<string | null>(() => getAdminSessionToken())
  const [activeView, setActiveView] = React.useState<AdminView>('dashboard')
  const [authError, setAuthError] = React.useState<string>('')
  const [isLoginLoading, setIsLoginLoading] = React.useState(false)

  const [dashboardLoading, setDashboardLoading] = React.useState(false)
  const [dashboardError, setDashboardError] = React.useState('')
  const [enginesLoading, setEnginesLoading] = React.useState(false)
  const [enginesError, setEnginesError] = React.useState('')
  const [projectsLoading, setProjectsLoading] = React.useState(false)
  const [projectsError, setProjectsError] = React.useState('')

  const [health, setHealth] = React.useState<AdminSystemHealthResponse | null>(null)
  const [metrics, setMetrics] = React.useState<AdminBasicMetricsResponse | null>(null)
  const [engines, setEngines] = React.useState<AdminEnginesResponse['engines']>([])
  const [projects, setProjects] = React.useState<AdminProjectsResponse['projects']>([])

  const handleUnauthorized = React.useCallback(() => {
    clearAdminSessionToken()
    setToken(null)
    setAuthError(t('aurion.admin_session_expired'))
  }, [])

  const loadDashboard = React.useCallback(
    async (authToken: string) => {
      setDashboardLoading(true)
      setDashboardError('')
      try {
        const [healthPayload, metricsPayload] = await Promise.all([
          adminAPI.getSystemHealth(authToken),
          adminAPI.getBasicMetrics(authToken),
        ])
        setHealth(healthPayload)
        setMetrics(metricsPayload)
      } catch (error) {
        if (isUnauthorizedError(error)) {
          handleUnauthorized()
          return
        }
        setDashboardError(t('aurion.admin_err_dashboard'))
      } finally {
        setDashboardLoading(false)
      }
    },
    [handleUnauthorized]
  )

  const loadEngines = React.useCallback(
    async (authToken: string) => {
      setEnginesLoading(true)
      setEnginesError('')
      try {
        const payload = await adminAPI.getEngines(authToken)
        setEngines(payload.engines ?? [])
      } catch (error) {
        if (isUnauthorizedError(error)) {
          handleUnauthorized()
          return
        }
        setEnginesError(t('aurion.admin_err_engines'))
      } finally {
        setEnginesLoading(false)
      }
    },
    [handleUnauthorized]
  )

  const loadProjects = React.useCallback(
    async (authToken: string) => {
      setProjectsLoading(true)
      setProjectsError('')
      try {
        const payload = await adminAPI.getProjects(authToken)
        setProjects(payload.projects ?? [])
      } catch (error) {
        if (isUnauthorizedError(error)) {
          handleUnauthorized()
          return
        }
        setProjectsError(t('aurion.admin_err_projects'))
      } finally {
        setProjectsLoading(false)
      }
    },
    [handleUnauthorized]
  )

  React.useEffect(() => {
    if (!token) {
      return
    }
    void loadDashboard(token)
    void loadEngines(token)
    void loadProjects(token)
  }, [token, loadDashboard, loadEngines, loadProjects])

  const handleLogin = React.useCallback(async (submittedToken: string) => {
    setIsLoginLoading(true)
    setAuthError('')
    try {
      await adminAPI.getSystemHealth(submittedToken)
      setAdminSessionToken(submittedToken)
      setToken(submittedToken)
    } catch (error) {
      clearAdminSessionToken()
      if (isUnauthorizedError(error)) {
        setAuthError(t('aurion.admin_token_invalid'))
      } else {
        setAuthError(t('aurion.admin_token_validate_err'))
      }
    } finally {
      setIsLoginLoading(false)
    }
  }, [])

  const handleLogout = React.useCallback(() => {
    clearAdminSessionToken()
    setToken(null)
    setAuthError('')
  }, [])

  if (!token) {
    return (
      <AdminLogin
        errorMessage={authError}
        isSubmitting={isLoginLoading}
        onLogin={handleLogin}
      />
    )
  }

  return (
    <div className="h-full w-full p-5 space-y-5 bg-gray-100 overflow-auto">
      <header className="bg-white border border-gray-200 rounded-lg p-4 flex items-start justify-between">
        <div>
          <h2 className="text-xl font-semibold text-gray-900">{t('aurion.admin_panel_title')}</h2>
          <p className="text-sm text-gray-600">
            {t('aurion.admin_panel_desc')}
          </p>
        </div>
        <button
          type="button"
          onClick={handleLogout}
          className="h-9 px-3 rounded-md border border-gray-300 text-sm text-gray-700 hover:bg-gray-50"
        >
          {t('aurion.admin_logout')}
        </button>
      </header>

      <nav className="flex gap-2">
        <button
          type="button"
          onClick={() => setActiveView('dashboard')}
          className={`h-9 px-3 rounded-md text-sm border ${
            activeView === 'dashboard'
              ? 'bg-blue-600 text-white border-blue-600'
              : 'bg-white text-gray-700 border-gray-300'
          }`}
        >
          {t('aurion.admin_dashboard')}
        </button>
        <button
          type="button"
          onClick={() => setActiveView('engines')}
          className={`h-9 px-3 rounded-md text-sm border ${
            activeView === 'engines'
              ? 'bg-blue-600 text-white border-blue-600'
              : 'bg-white text-gray-700 border-gray-300'
          }`}
        >
          {t('aurion.admin_engines')}
        </button>
        <button
          type="button"
          onClick={() => setActiveView('projects')}
          className={`h-9 px-3 rounded-md text-sm border ${
            activeView === 'projects'
              ? 'bg-blue-600 text-white border-blue-600'
              : 'bg-white text-gray-700 border-gray-300'
          }`}
        >
          {t('aurion.admin_projects')}
        </button>
      </nav>

      {activeView === 'dashboard' ? (
        <AdminDashboard
          health={health}
          metrics={metrics}
          loading={dashboardLoading}
          errorMessage={dashboardError}
          onRefresh={() => {
            if (token) {
              void loadDashboard(token)
            }
          }}
        />
      ) : null}

      {activeView === 'engines' ? (
        <AdminEngines
          engines={engines}
          loading={enginesLoading}
          errorMessage={enginesError}
          onRefresh={() => {
            if (token) {
              void loadEngines(token)
            }
          }}
        />
      ) : null}

      {activeView === 'projects' ? (
        <AdminProjects
          projects={projects}
          loading={projectsLoading}
          errorMessage={projectsError}
          onRefresh={() => {
            if (token) {
              void loadProjects(token)
            }
          }}
        />
      ) : null}
    </div>
  )
}

