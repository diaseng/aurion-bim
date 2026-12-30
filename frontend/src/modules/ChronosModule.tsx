import React from 'react'
import { t, translateServerLabel, useI18nTick } from '@/i18n/LanguageSelector'
import { PlatformEngineModule } from './PlatformEngineModule'

export const ChronosModule: React.FC = () => {
  useI18nTick() // re-render ao trocar idioma/país
  return (
  <PlatformEngineModule
    moduleId="chronos"
    summary={t('aurion.chronos_summary')}
    productGoal={t('aurion.chronos_goal')}
    pipelineRole={t('aurion.chronos_role')}
    upstream={['Atlas', 'Hub operacional'].map((label) => translateServerLabel(label))}
    downstream={['Hermes', 'Hephaestus', 'Saturno'].map((label) => translateServerLabel(label))}
  />
  )
}
