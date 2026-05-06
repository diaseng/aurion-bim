import React from 'react'
import { PlatformEngineModule } from './PlatformEngineModule'

export const HermesModule: React.FC = () => (
  <PlatformEngineModule
    moduleId="hermes"
    summary="Hermes materializa o fluxo de mensageria e handoff intermodular com sinais reais de engine e queue."
    productGoal="O modulo passa a comunicar integracao e eventos de plataforma de forma honesta, tornando a interdependencia entre modulos mais rastreavel."
    pipelineRole="Explicita os eventos e transicoes de estado entre jobs, modulos e consumidores."
    upstream={['Atlas', 'Chronos', 'Gaia']}
    downstream={['Saturno', 'Federacao', 'Documentacao']}
  />
)
