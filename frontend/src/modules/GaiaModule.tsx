import React from 'react'
import { PlatformEngineModule } from './PlatformEngineModule'

export const GaiaModule: React.FC = () => (
  <PlatformEngineModule
    moduleId="gaia"
    summary="Gaia agora apresenta suas fontes de dados e o pipeline geoespacial como camada visivel da plataforma."
    productGoal="O objetivo aqui e transformar o suporte territorial de Urban e Topos em uma superficie compreensivel, sem anunciar um GIS full-stack inexistente."
    pipelineRole="Fornece contexto geografico e proveniencia territorial para modulos de implantacao e simulacao."
    upstream={['Topos', 'Urban', 'Datasets']}
    downstream={['Apolo', 'Hermes', 'Saturno']}
  />
)
