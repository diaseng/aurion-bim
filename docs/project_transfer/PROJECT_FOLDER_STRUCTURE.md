# PROJECT_FOLDER_STRUCTURE.md

## Estrutura Completa de Pastas do Aurion BIM

```
<repo>/
├── apps/                          # Aplicações modulares
│   ├── core/                      # Núcleo do sistema
│   ├── kernel/                    # Kernel BIM
│   ├── editor/                    # Editor paramétrico
│   ├── engines/                   # Engines disciplinares
│   │   ├── vesta/                 # Arquitetura
│   │   ├── saturno/               # Orçamento
│   │   ├── mercurio/              # IFC
│   │   ├── netuno/                # MEP
│   │   ├── vulcano/               # Simulação
│   │   ├── atlas/                 # Jobs
│   │   ├── chronos/               # Agendamento
│   │   ├── hermes/                # Mensagens
│   │   ├── gaia/                  # Data
│   │   ├── flora/                 # Paisagismo
│   │   ├── topos/                 # Terreno
│   │   ├── lares/                 # Interiores
│   │   ├── stadium/               # Esportes
│   │   └── apolo/                 # Solar
│   ├── ai/                        # IA integrada
│   ├── urban/                     # Simulação urbana
│   └── plugins/                   # Marketplace
├── tests/                         # Testes
│   ├── unit/                      # Testes unitários
│   ├── integration/               # Testes de integração
│   └── e2e/                       # Testes end-to-end
├── tools/                         # Ferramentas de desenvolvimento
├── docs/                          # Documentação
│   └── project_transfer/          # Pacote de transição
├── scripts/                       # Scripts de automação
├── aurion_data/                   # Dados persistentes
├── public/                        # Assets estáticos
├── monitoring/                    # Monitoramento
├── load_tests/                    # Testes de carga
├── sdk/                           # SDK para desenvolvedores
├── shared/                        # Código compartilhado
├── sinapi/                        # Dados SINAPI
├── frontend/                      # Frontend React
├── deploy/                        # Configurações de deployment
├── libs/                          # Bibliotecas customizadas
├── setup/                         # Scripts de setup
└── __pycache__/                   # Cache Python
```

### Descrição das Pastas Principais

#### apps/
Contém todos os módulos da aplicação organizados por funcionalidade.

#### tests/
Suite completa de testes dividida por tipo (unit, integration, e2e).

#### tools/
Ferramentas de desenvolvimento, workers, e utilitários.

#### docs/
Documentação completa do projeto, incluindo o pacote de transição.

#### scripts/
Scripts de automação para build, deploy, e manutenção.

#### aurion_data/
Dados persistentes gerados pelo sistema (modelos, jobs, etc.).

#### public/
Assets estáticos servidos pelo frontend.

#### monitoring/
Configurações de monitoramento e observabilidade.

#### load_tests/
Testes de performance e carga.

#### sdk/
SDK para integração de terceiros.

#### shared/
Código compartilhado entre módulos.

#### sinapi/
Dados e ferramentas relacionadas ao sistema SINAPI de custos.

#### frontend/
Aplicação React para interface do usuário.

#### deploy/
Configurações para deployment em produção.

#### libs/
Bibliotecas e utilitários customizados.

#### setup/
Scripts e configurações para setup do ambiente de desenvolvimento.
