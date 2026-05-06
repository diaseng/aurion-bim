import React from 'react'
import { PlatformEngineModule } from './PlatformEngineModule'

export const ChronosModule: React.FC = () => (
  <PlatformEngineModule
    moduleId="chronos"
    summary="Chronos expoe o estado temporal das rotinas, permitindo ler fila, dependencias e disponibilidade do scheduler."
    productGoal="Nesta consolidacao o foco e clarificar dependencias e visibilidade de execucao, nao prometer planejamento completo fora dos contratos reais."
    pipelineRole="Ordena janelas e dependencias das rotinas reais antes da execucao pesada."
    upstream={['Atlas', 'Hub operacional']}
    downstream={['Hermes', 'Hephaestus', 'Saturno']}
  />
)
