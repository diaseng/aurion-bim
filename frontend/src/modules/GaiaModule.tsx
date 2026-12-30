import React from 'react'
import { t, translateServerLabel, useI18nTick } from '@/i18n/LanguageSelector'
import { PlatformEngineModule } from './PlatformEngineModule'

export const GaiaModule: React.FC = () => {
  useI18nTick() // re-render ao trocar idioma/país
  return (
  <PlatformEngineModule
    moduleId="gaia"
    summary={t('aurion.gaia_summary')}
    productGoal={t('aurion.gaia_goal')}
    pipelineRole={t('aurion.gaia_role')}
    upstream={['Topos', 'Urban', 'Datasets'].map((label) => translateServerLabel(label))}
    downstream={['Apolo', 'Hermes', 'Saturno'].map((label) => translateServerLabel(label))}
  />
  )
}
