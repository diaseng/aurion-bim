import React from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'

interface OnboardingCreateProjectProps {
  defaultName?: string
  loading?: boolean
  errorMessage?: string
  projectId?: string
  onCreateProject: (name: string) => Promise<void> | void
}

export const OnboardingCreateProject: React.FC<OnboardingCreateProjectProps> = ({
  defaultName,
  loading = false,
  errorMessage,
  projectId,
  onCreateProject,
}) => {
  useI18nTick() // re-render ao trocar idioma/país
  const [projectName, setProjectName] = React.useState(defaultName ?? t('aurion.ob_my_first_project'))

  const handleSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (loading || !projectName.trim()) {
      return
    }
    await onCreateProject(projectName.trim())
  }

  return (
    <section className="bg-white border border-gray-200 rounded-lg p-6 space-y-4">
      <header>
        <h3 className="text-xl font-semibold text-gray-900">{t('aurion.ob_create_title')}</h3>
        <p className="text-sm text-gray-600 mt-1">
          {t('aurion.ob_create_desc')}
        </p>
      </header>

      <form className="space-y-3" onSubmit={handleSubmit} data-testid="onboarding-create-project-form">
        <div>
          <label htmlFor="onboarding-project-name" className="block text-sm font-medium text-gray-700 mb-1">
            {t('aurion.ob_project_name')}
          </label>
          <input
            id="onboarding-project-name"
            name="projectName"
            value={projectName}
            onChange={(event) => setProjectName(event.target.value)}
            className="w-full h-10 px-3 rounded-md border border-gray-300 focus:outline-none focus:ring-2 focus:ring-blue-500"
            placeholder={t('aurion.ob_my_first_project')}
          />
        </div>

        {errorMessage ? (
          <div className="text-sm text-red-600" role="alert">
            {errorMessage}
          </div>
        ) : null}

        {projectId ? (
          <div className="text-sm text-green-700">
            {t('aurion.ob_project_created')} <span className="font-mono">{projectId}</span>
          </div>
        ) : null}

        <button
          type="submit"
          disabled={loading}
          className="h-10 px-4 rounded-md bg-blue-600 text-white font-medium hover:bg-blue-700 disabled:opacity-50"
        >
          {loading ? t('aurion.ob_creating') : t('aurion.ob_create_project')}
        </button>
      </form>
    </section>
  )
}

