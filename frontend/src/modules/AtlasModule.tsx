import React from 'react'
import { PlatformEngineModule } from './PlatformEngineModule'

export const AtlasModule: React.FC = () => (
  <PlatformEngineModule
    moduleId="atlas"
    summary="Atlas torna visivel a fila operacional de jobs, artifacts e estados de execucao da plataforma."
    productGoal="O objetivo deste modulo e deixar a orquestracao legivel para operacao e suporte, sem fingir um scheduler comercial maior do que o backend atual entrega."
    pipelineRole="Recebe pedidos tecnicos e materializa jobs reais para a camada operacional."
    upstream={['Vesta', 'Jupiter', 'Netuno', 'Vulcano', 'Lares', 'Apolo']}
    downstream={['Chronos', 'Hermes', 'Hephaestus', 'Saturno']}
  />
)
