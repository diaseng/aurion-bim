import React from 'react'
import { t, useI18nTick } from '@/i18n/LanguageSelector'

interface OnboardingWelcomeProps {
  onContinue: () => void
}

export const OnboardingWelcome: React.FC<OnboardingWelcomeProps> = ({ onContinue }) => {
  useI18nTick() // re-render ao trocar idioma/país
  return (
    <section className="bg-white border border-gray-200 rounded-lg p-6 space-y-4">
      <header>
        <h2 className="text-2xl font-semibold text-gray-900">{t('aurion.ob_welcome_title')}</h2>
        <p className="text-sm text-gray-600 mt-1">
          {t('aurion.ob_welcome_desc')}
        </p>
      </header>

      <ol className="text-sm text-gray-700 list-decimal pl-5 space-y-1">
        <li>{t('aurion.ob_step_create')}</li>
        <li>{t('aurion.ob_step_import')}</li>
        <li>{t('aurion.ob_step_open')}</li>
      </ol>

      <div>
        <button
          type="button"
          className="h-10 px-4 rounded-md bg-blue-600 text-white font-medium hover:bg-blue-700"
          onClick={onContinue}
        >
          {t('aurion.ob_start')}
        </button>
      </div>
    </section>
  )
}

