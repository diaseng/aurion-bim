# AURION MODULE FEATURE MATRIX — FACTUAL AUDIT v1

Atualizado por auditoria técnica inicial via GitHub API.

## Limitação da auditoria

A busca indexada do GitHub connector retornou vazio para o repo, então esta versão factual v1 usa leitura direta de arquivos confirmados e evidência de `package.json`, `frontend/package.json`, `vestaParametricCore.test.ts` e `vestaDocumentationEngine.test.ts`.

## Evidência técnica confirmada

- Repo raiz é `aurion-bim`, private, remote-first, com workspace único `frontend`.
- Scripts raiz confirmados: `dev`, `build`, `build:demo`, `typecheck`, `test`, `playwright`, `ci:build`, `ci:test`, `ci:playwright`, `ci:package:hf`.
- Frontend usa React/Vite/TypeScript/Vitest/Playwright/Three/Zustand.
- Build do frontend roda `tsc`, testes específicos do Vesta Parametric Core e Vesta Documentation Engine, depois `vite build`.

## Matriz geral por módulo

| Módulo | Missão | Status factual v1 | Evidência | Próxima auditoria |
|---|---|---|---|---|
| Vesta | Arquitetura / núcleo BIM | IMPLEMENTADO AVANÇADO | Testes reais de parametric core e documentation engine | Ler `VestaModule.tsx`, canvas e store real |
| Lares | Interiores | PARCIAL / NÃO CONFIRMADO NO CÓDIGO LIDO | Evidência documental histórica; não confirmado nesta leitura direta | Ler módulo Lares e catálogo |
| Naiade | Externo / piscina | PARCIAL / NÃO CONFIRMADO NO CÓDIGO LIDO | Evidência documental histórica; não confirmado nesta leitura direta | Ler módulo Naiade |
| Topos | Terreno | PLANEJADO/PARCIAL NÃO CONFIRMADO | Não confirmado por arquivo lido | Ler módulo Topos |
| Flora | Paisagismo | PLANEJADO | Não confirmado por arquivo lido | Ler módulo Flora |
| Jupiter | Elétrica | PLANEJADO | Não confirmado por arquivo lido | Ler módulo Jupiter |
| Netuno | Hidráulica | PLANEJADO | Não confirmado por arquivo lido | Ler módulo Netuno |
| Vulcano | Estrutura | PLANEJADO | Não confirmado por arquivo lido | Ler módulo Vulcano |
| Saturno | Orçamento / SINAPI | PARCIAL CONFIRMADO VIA DOC ENGINE | Documentation Engine gera `built_area_m2`, `perimeter_m`, `door_count`, `window_count` | Ler módulo Saturno |
| Mercurio | IFC / interoperabilidade | PARCIAL TÉCNICO EM VESTA | Parametric core usa classes IFC em walls/openings/floors/roof | Ler módulo Mercurio/IFC |
| Stadium | Esportivo | PLANEJADO | Não confirmado por arquivo lido | Ler módulo Stadium |
| Apolo | Energia | PLANEJADO | Não confirmado por arquivo lido | Ler módulo Apolo |

## Features Vesta — confirmadas por testes

| Feature | Status | Evidência |
|---|---|---|
| Normalização paramétrica | IMPLEMENTADO | `normalizeVestaParametricSnapshot` testado |
| Family/Type/Instance | IMPLEMENTADO | famílias, tipos e portas por type testados |
| Propagação de Type para Instances | IMPLEMENTADO | `updateVestaTypeAndPropagate` com 10 instances |
| Overrides por instance | IMPLEMENTADO | instances com override são preservadas |
| Constraints paramétricas | IMPLEMENTADO | lock/parallel e prioridade override/constraint/type/default |
| DependencyGraph | IMPLEMENTADO | `buildDependencyGraph`, `topologicalSort`, dirty propagation |
| Event bus BIM | IMPLEMENTADO | `createVestaBimEventBus` testado |
| Aberturas hospedadas em paredes | IMPLEMENTADO | `attachOpeningToWall`, `syncOpeningsWithWall` |
| Cascata ao deletar parede | IMPLEMENTADO | portas/janelas hospedadas removidas |
| Movimento de parede com dependentes | IMPLEMENTADO | portas seguem por offset |
| Floors derivados de paredes fechadas | IMPLEMENTADO | `generateFloorFromWalls` |
| Roof derivado de paredes fechadas | IMPLEMENTADO | `generateRoofFromWalls` |
| Recalculo de floor por mudança de parede | IMPLEMENTADO | floor recalculado por contorno |
| Detecção de ciclos | IMPLEMENTADO/PARCIAL | teste citado no arquivo, resposta truncada; precisa leitura completa |
| Validação de modelo | IMPLEMENTADO | `validateModel`, `validateSprint105ProfessionalFlow` importados |

## Documentation Engine — confirmado por testes

| Feature | Status | Evidência |
|---|---|---|
| Planta baixa 1.20m | IMPLEMENTADO | `cut_height_m = 1.2` |
| Paredes com espessura e polygon | IMPLEMENTADO | walls layer `cut`, thickness, polygon |
| Porta com arco | IMPLEMENTADO | `door_arc` com raio e ângulo |
| Janela no corte | IMPLEMENTADO | `window_opening` com jambs |
| Cotas de paredes e openings | IMPLEMENTADO | dimensions wall/opening |
| Seções automáticas A-A / B-B | IMPLEMENTADO | `generateSectionViews` |
| Elevações norte/sul/leste/oeste | IMPLEMENTADO | `generateElevationViews` |
| Quantitativos base Saturno | IMPLEMENTADO | built area, perimeter, door/window count |
| Views derivadas sem geometria fonte duplicada | IMPLEMENTADO | API `generatePlanView`, sections/elevations derivadas |
| Sheets A3 | IMPLEMENTADO/PARCIAL | sheet A3 landscape e preview primitives testados |
| Consistência de views | IMPLEMENTADO | `validateVestaDocumentConsistency` e `VIEW INCONSISTENCY` |

## Núcleo transversal

| Feature | Status factual v1 |
|---|---|
| Workspace root npm | IMPLEMENTADO |
| Frontend React/Vite | IMPLEMENTADO |
| TypeScript build | IMPLEMENTADO |
| Vitest | IMPLEMENTADO |
| Playwright script | IMPLEMENTADO |
| HF package script | IMPLEMENTADO |
| Zustand disponível | DEPENDÊNCIA CONFIRMADA |
| Three.js disponível | DEPENDÊNCIA CONFIRMADA |
| Backend | NÃO CONFIRMADO nesta leitura |
| Colab scripts | NÃO CONFIRMADO nesta leitura |
| HF deploy real | NÃO CONFIRMADO nesta leitura |

## Critério de uso

Esta matriz deve ser tratada como factual apenas para itens com evidência de arquivo lido. Itens marcados como não confirmados exigem próxima etapa de auditoria por arquivo.