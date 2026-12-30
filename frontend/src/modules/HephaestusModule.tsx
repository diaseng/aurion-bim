import React from 'react'
import { t, translateServerLabel, useI18nTick } from '@/i18n/LanguageSelector'
import { PlatformEngineModule } from './PlatformEngineModule'

export const HephaestusModule: React.FC = () => {
  useI18nTick() // re-render ao trocar idioma/país
  return (
  <PlatformEngineModule
    moduleId="hephaestus"
    summary={t('aurion.hephaestus_summary')}
    productGoal={t('aurion.hephaestus_goal')}
    pipelineRole={t('aurion.hephaestus_role')}
    upstream={['Atlas', 'Chronos', 'Hermes'].map((label) => translateServerLabel(label))}
    downstream={['Artifacts', 'Saturno', 'Documentacao'].map((label) => translateServerLabel(label))}
  />
  )
}
