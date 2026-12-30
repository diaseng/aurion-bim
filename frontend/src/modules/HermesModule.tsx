import React from 'react'
import { t, translateServerLabel, useI18nTick } from '@/i18n/LanguageSelector'
import { PlatformEngineModule } from './PlatformEngineModule'

export const HermesModule: React.FC = () => {
  useI18nTick() // re-render ao trocar idioma/país
  return (
  <PlatformEngineModule
    moduleId="hermes"
    summary={t('aurion.hermes_summary')}
    productGoal={t('aurion.hermes_goal')}
    pipelineRole={t('aurion.hermes_role')}
    upstream={['Atlas', 'Chronos', 'Gaia'].map((label) => translateServerLabel(label))}
    downstream={['Saturno', 'Federacao', 'Documentacao'].map((label) => translateServerLabel(label))}
  />
  )
}
