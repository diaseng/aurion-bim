import React from 'react'
import { PlatformEngineModule } from './PlatformEngineModule'

export const HephaestusModule: React.FC = () => (
  <PlatformEngineModule
    moduleId="hephaestus"
    summary="Hephaestus revela processamento pesado, detailing e estado de execucao por jobs, com feedback operacional direto."
    productGoal="O modulo deixa de parecer apenas interno e passa a explicar claramente a camada de computacao pesada que sustenta workflows especializados."
    pipelineRole="Executa computacao pesada e detailing especializado a partir de jobs reais da plataforma."
    upstream={['Atlas', 'Chronos', 'Hermes']}
    downstream={['Artifacts', 'Saturno', 'Documentacao']}
  />
)
