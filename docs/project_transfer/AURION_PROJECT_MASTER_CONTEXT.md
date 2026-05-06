# AURION_PROJECT_MASTER_CONTEXT.md

## SECTION 1 — Project Overview

### O que é o Aurion BIM
Aurion BIM é uma plataforma completa de Building Information Modeling (BIM) como serviço (SaaS), desenvolvida para oferecer uma alternativa acessível e inteligente ao Revit. A plataforma integra modelagem paramétrica, estimativa de custos, simulações e inteligência artificial em uma solução unificada.

### Objetivo do SaaS
Fornecer uma plataforma BIM democratizada que permite:
- Importação e processamento de modelos IFC
- Criação de cenas 3D paramétricas
- Estimativa automática de custos via SINAPI
- Simulações de energia, urbana e solar
- Colaboração em tempo real
- Marketplace de plugins
- Integração com IA para otimização de layouts

### Diferença em relação ao Revit
- **Acessibilidade**: SaaS baseado em web, sem instalação local
- **Custo**: Modelo de assinatura acessível vs licença perpétua cara
- **Especialização**: Engines dedicados para domínios específicos (MEP, custos, simulações)
- **Integração**: API-first design com marketplace de plugins
- **IA**: Assistente inteligente integrado para tomada de decisões

### Principais pilares tecnológicos
- **Backend**: FastAPI com engines modulares
- **Frontend**: React + Three.js para visualização BIM
- **Processamento**: Queue-based architecture para jobs assíncronos
- **Dados**: Estrutura federada com central model
- **IA**: Sistema RAG para consultas inteligentes
- **Infra**: Docker + Kubernetes para escalabilidade

## SECTION 2 — System Architecture

### Core
- **apps/core**: Componentes fundamentais do sistema
- Gerenciamento de projetos, autenticação, autorização

### Kernel BIM
- **apps/kernel**: Núcleo BIM com geometria paramétrica
- Families, elementos paramétricos, constraints

### Editor
- **apps/editor**: Editor visual paramétrico
- Interface para criação e modificação de elementos

### Engines disciplinares

#### Vesta — arquitetura
- **apps/vesta**: Engine de arquitetura
- Walls, doors, windows, slabs, roofs, families
- Geração de GLB para visualização 3D

#### Saturno — orçamento
- **apps/saturno**: Engine de estimativa de custos
- Integração SINAPI, cálculo de quantidades, agregação de custos

#### Mercurio — IFC
- **apps/mercurio**: Gateway de importação IFC
- Parsing de arquivos IFC, extração de metadados, bounding box

#### Netuno — MEP
- **apps/netuno**: Sistemas MEP (Mechanical, Electrical, Plumbing)
- Design e análise de sistemas de construção

#### Vulcano — simulação
- **apps/vulcano**: Engine de simulação
- Análise de performance, simulações térmicas

#### Atlas — sistemas
- **apps/atlas**: Gerenciamento de jobs e tarefas
- Orquestração de processos assíncronos

#### Chronos — jobs
- **apps/chronos**: Agendamento e dependências
- Gerenciamento de cronogramas de projeto

#### Hermes — orchestration
- **apps/hermes**: Sistema de mensagens e notificações
- Comunicação entre componentes

#### Gaia — data
- **apps/gaia**: Gerenciamento de dados e terreno
- Processamento de dados geográficos

#### Flora — paisagismo
- **apps/flora**: Elementos de paisagismo
- Plantas, irrigação, elementos de terreno

#### Topos — terreno
- **apps/topos**: Modelagem de terreno
- Edição de terrenos, escavações

#### Lares — interiores
- **apps/lares**: Design de interiores
- Mobiliário, ergonomia

#### Stadium — esportes
- **apps/stadium**: Instalações esportivas
- Quadras, equipamentos, iluminação

#### Apolo — solar
- **apps/apolo**: Sistemas solares fotovoltaicos
- Design e simulação de painéis solares

### IA
- **apps/ai**: Sistema de IA integrado
- Assistente RAG, geração de projetos, otimização de layouts

### Urban Simulation
- **apps/urban**: Simulações urbanas
- Análise de impacto urbano, simulações de tráfego

### Plugins
- **apps/plugins**: Arquitetura de marketplace
- Sistema de sandbox para execução de plugins

## SECTION 3 — Data Model

### central_model
Modelo central unificado que contém todos os elementos do projeto em uma estrutura hierárquica.

### federation
Sistema de federação que permite combinar modelos de diferentes disciplinas em uma vista unificada.

### revisions
Controle de versões para rastrear mudanças no modelo ao longo do tempo.

### disciplines
Separação por disciplinas (arquitetura, estrutura, MEP, etc.) com isolamento de dados.

### parametric elements
Elementos definidos por parâmetros que podem ser modificados dinamicamente.

### families
Bibliotecas de famílias paramétricas reutilizáveis para elementos comuns.

## SECTION 4 — Frontend
- **React + ThreeJS viewer**: Visualizador 3D interativo para modelos BIM
- **Parametric editor**: Interface para edição de parâmetros de elementos
- **Snapping system**: Sistema de alinhamento automático durante modelagem
- **BIM viewer**: Visualizador especializado para dados BIM

## SECTION 5 — Collaboration System
- **Sessions**: Sessões de trabalho colaborativo
- **Locks**: Sistema de bloqueio para evitar conflitos de edição
- **Change stream**: Stream de mudanças em tempo real
- **Conflict detection**: Detecção automática de conflitos entre edições

## SECTION 6 — Marketplace
- **Plugin architecture**: Framework para desenvolvimento de plugins
- **Sandbox execution**: Ambiente seguro para execução de código de terceiros

## SECTION 7 — AI
- **Project generator**: Geração automática de projetos baseada em requisitos
- **Layout optimizer**: Otimização de layouts usando algoritmos de IA

## SECTION 8 — Simulation
- **Energy**: Simulações de consumo energético
- **Urban**: Análise de impacto urbano
- **Solar**: Simulação de geração solar fotovoltaica

## SECTION 9 — SaaS Infrastructure
- **Auth**: Sistema de autenticação e autorização
- **Projects**: Gerenciamento de projetos
- **Issues**: Sistema de tracking de problemas
- **Tasks**: Gerenciamento de tarefas
- **Dashboard**: Painel de controle e analytics

## SECTION 10 — Deployment Stack
- **Docker**: Containerização de todos os componentes
- **Prometheus**: Monitoramento de métricas
- **Grafana**: Visualização de dashboards
- **CI/CD**: Pipeline de integração e deployment contínuo