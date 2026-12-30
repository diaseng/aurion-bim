import React from 'react'
import { t, translateServerLabel, useI18nTick } from '@/i18n/LanguageSelector'
import { PlatformEngineModule } from './PlatformEngineModule'

export const AtlasModule: React.FC = () => {
  useI18nTick() // re-render ao trocar idioma/país
  return (
  <PlatformEngineModule
    moduleId="atlas"
    summary={t('aurion.atlas_summary')}
    productGoal={t('aurion.atlas_goal')}
    pipelineRole={t('aurion.atlas_role')}
    upstream={['Vesta', 'Jupiter', 'Netuno', 'Vulcano', 'Lares', 'Apolo'].map((label) => translateServerLabel(label))}
    downstream={['Chronos', 'Hermes', 'Hephaestus', 'Saturno'].map((label) => translateServerLabel(label))}
  />
  )
}
