import React from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'

interface OnboardingOpenEditorProps {
  projectId?: string
  importId?: string
  loading?: boolean
  errorMessage?: string
  onOpenEditor: () => Promise<void> | void
}

export const OnboardingOpenEditor: React.FC<OnboardingOpenEditorProps> = ({
  projectId,
  importId,
  loading = false,
  errorMessage,
  onOpenEditor,
}) => {
  useI18nTick() // re-render ao trocar idioma/país
  return (
    <section className="bg-white border border-gray-200 rounded-lg p-6 space-y-4">
      <header>
        <h3 className="text-xl font-semibold text-gray-900">{t('aurion.ob_open_title')}</h3>
        <p className="text-sm text-gray-600 mt-1">
          {t('aurion.ob_open_desc')}
        </p>
      </header>

      <div className="text-sm text-gray-700 space-y-1">
        <p>
          {t('aurion.ob_project_colon')} <span className="font-mono">{projectId || t('aurion.pipeline_na')}</span>
        </p>
        <p>
          {t('aurion.ob_import_colon')} <span className="font-mono">{importId || t('aurion.pipeline_na')}</span>
        </p>
      </div>

      {errorMessage ? (
        <div className="text-sm text-red-600" role="alert">
          {errorMessage}
        </div>
      ) : null}

      <button
        type="button"
        disabled={loading || !projectId || !importId}
        className="h-10 px-4 rounded-md bg-emerald-600 text-white font-medium hover:bg-emerald-700 disabled:opacity-50"
        onClick={onOpenEditor}
      >
        {loading ? t('aurion.ob_opening_editor') : t('aurion.ob_open_editor')}
      </button>
    </section>
  )
}

