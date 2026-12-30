import React from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'

interface OnboardingImportSampleProps {
  projectId?: string
  importId?: string
  loading?: boolean
  errorMessage?: string
  onImportSample: () => Promise<void> | void
}

export const OnboardingImportSample: React.FC<OnboardingImportSampleProps> = ({
  projectId,
  importId,
  loading = false,
  errorMessage,
  onImportSample,
}) => {
  useI18nTick() // re-render ao trocar idioma/país
  return (
    <section className="bg-white border border-gray-200 rounded-lg p-6 space-y-4">
      <header>
        <h3 className="text-xl font-semibold text-gray-900">{t('aurion.ob_import_title')}</h3>
        <p className="text-sm text-gray-600 mt-1">
          {t('aurion.ob_import_desc')}
        </p>
      </header>

      <div className="text-sm text-gray-700">
        {projectId ? (
          <p>
            {t('aurion.ob_target_project')} <span className="font-mono">{projectId}</span>
          </p>
        ) : (
          <p>{t('aurion.ob_create_before_import')}</p>
        )}
      </div>

      {errorMessage ? (
        <div className="text-sm text-red-600" role="alert">
          {errorMessage}
        </div>
      ) : null}

      {importId ? (
        <div className="text-sm text-green-700">
          {t('aurion.ob_import_done')} <span className="font-mono">{importId}</span>
        </div>
      ) : null}

      <button
        type="button"
        disabled={loading || !projectId}
        className="h-10 px-4 rounded-md bg-blue-600 text-white font-medium hover:bg-blue-700 disabled:opacity-50"
        onClick={onImportSample}
      >
        {loading ? t('aurion.ob_importing_ifc') : t('aurion.ob_import_sample')}
      </button>
    </section>
  )
}

