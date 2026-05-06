# User Manual

## Start

1. Execute `run_aurion.cmd` or `run_aurion_full.cmd`.
2. Open `http://localhost:3000?panel=hub`.
3. Create or reopen a project in Product Hub.
4. Move into `Vesta` or the target module using the official icon cards or the Project Browser.

## Sprint 76 shell

The shell follows a canvas-first BIM layout:

- top header with project, tenant and command palette
- dynamic ribbon by module and workflow
- left Project Browser with views, families, disciplines, execution and documentation
- center canvas / viewer as the dominant surface
- right Inspector with shared selection context
- bottom status dock with workspace, pipeline and logs

## Project Browser flow

Use the left browser as the main navigation tree:

- `Projeto`
- `Vistas`
- `Famílias`
- `Disciplinas`
- `Execução`
- `Documentação`

This keeps the flow close to Revit-style operation without creating fake views or fake editors.

## Active-state cues

When a tool is active, Aurion keeps the same context in multiple places:

- ribbon highlight
- status / HUD
- inspector context
- module viewer overlay when available

Typical example:

- tool: `Parede`
- mode: `Vesta / 2D`
- measurement: `4.20 m`
- constraint: `aligned`

## Canonical module flow

1. `Hub`
2. `Projeto`
3. `Vesta`
4. `Jupiter` / `Netuno` / `Vulcano` / `Lares` / `Apolo` / outdoor modules as needed
5. `Atlas` / `Chronos` / `Hermes` / `Gaia` / `Hephaestus` when you need operational visibility
6. `Saturno` and `Mercurio` for closeout

## Local execution files

- `run_aurion.cmd`
- `run_aurion_full.cmd`
- `scripts/run_local_saas.ps1`

## Runtime operator notes

- Supervisor: `scripts/run_local_saas.ps1`
- Human log: `logs/runtime.*.log`
- Process manifest: `logs/runtime.*.processes.json`
- State manifest: `logs/runtime.*.state.json`
- Admin entrypoint: `http://localhost:3000?panel=admin`

Use the state manifest first when a module looks unavailable. It records readiness per service and the canonical browser surfaces for the active run.

## Module notes

### Lares

- use a real `project_id` and `revision_id`
- pull room context first
- edit cabinetry, materials and finishes from room context
- review circulation and collision before approval

### Apolo

- define roof reference, roof face, tilt and azimuth first
- then place panels, strings and inverter groups
- use the browser and inspector to review alignment and Saturno linkage

### Execution layer

- `Atlas` shows jobs and artifacts
- `Chronos` clarifies timing and dependency
- `Hermes` exposes transitions and events
- `Gaia` shows geo provenance
- `Hephaestus` surfaces heavy-compute artifacts

## Sprint 85

### Catalogo, families e standards

- o catalogo agora se comporta como browser de familias, nao apenas lista de itens
- chips de familia permitem focar tipos reais do registry
- quando uma disciplina ainda nao tem registry dedicado, o fallback aparece de forma honesta
- o inspector mostra familia, categoria, sistema, IFC, SINAPI, LOD e perfil tecnico quando o elemento veio do catalogo

### Como ler os modulos

- `Vesta` continua sendo a referencia de canvas e authoring
- `Jupiter`, `Netuno`, `Vulcano`, `Lares`, `Flora`, `Topos`, `Naiade` e `Stadium` compartilham browser/inspector/catalogo mais forte
- `Saturno` e `Mercurio` seguem superficies especializadas, mas mais alinhadas ao discurso tecnico-comercial

## Sprint 87

### Workstation BIM

- o shell agora funciona como uma estacao BIM com tabs, ribbon, browser, inspector e status mais coerentes
- vista ativa e escala ativa ficam visiveis no topo, no browser, no inspector e no HUD do workspace

### Authoring catalog-first

- em `Vesta`, escolha a familia/tipo primeiro e depois desenhe
- a familia ativa passa a acompanhar o elemento criado e aparece no inspector com IFC, SINAPI, LOD e material quando disponiveis

### Views e escala

- use `Floor Plan`, `3D`, `Section` e `Elevation`
- use `1:25`, `1:50`, `1:75`, `1:100`, `1:200` ou escala custom
- em SAFE MODE a escala muda o contexto visual e de grade, sem prometer prancha completa automatica

### Federacao e export

- `Vesta` publica manualmente a revisao
- `Mercurio` faz o handoff de interoperabilidade e export IFC
- a federacao nao e sincronismo magico em tempo real; ela depende de publish/load/export reais

## Sprint 88

### Shell comercial

- browser e properties agora ficam abertos por padrao fora do `Focus mode`
- `Focus mode` continua existindo, mas passa a ser escolha manual
- o topo da estacao foregrounda projeto, revisao, vista, escala, ferramenta e selecao

### Taxonomia e ribbons

- os tabs agora ficam agrupados em `NÚCLEO`, `DISCIPLINAS` e `PLATAFORMA / IA`
- os modulos fortes usam ribbons com linguagem propria de disciplina, em vez de uma navegacao generica

### Browser e properties como fluxo central

- o `Project Browser` agora organiza vistas, contexto do projeto, arvore disciplinar e handoff manual
- a `Properties palette` mostra familia, tipo, IFC, SINAPI, LOD, ABNT, custo e publish/federation quando esses dados existem

### Publish e federacao

- o fluxo oficial continua: `disciplina -> publish manual -> revisao -> Mercurio`
- `Minerva` ajuda com review e proximas acoes, sem prometer autoridade automatica sobre o modelo

## Sprint 89

### Primeiro fluxo real mais confiavel

- `Hub -> Novo Projeto -> Vesta -> desenhar parede -> inspecionar/editar` agora foi validado em browser local sem `HTTP 500` no caminho do Vesta
- se a entrada no Vesta falhar, o shell para com erro honesto em vez de abrir canvas falso

### Estados guiados de workspace

- modulos fortes agora mostram estados claros para:
  - carregando
  - pronto para authoring
  - falta publish/revisao
  - falta selecao/catalogo
  - sem selecao
  - backend indisponivel
  - warning de validacao
  - erro real

### Revisao e publish manual continuam oficiais

- `Vulcano`, `Netuno` e `Mercurio` agora explicam melhor quando ainda falta revisao publicada
- nenhuma revisao e criada em segredo
- o caminho oficial continua sendo `disciplina -> publish manual -> revisao -> Mercurio`

### Observacao de ambiente local

- se o ambiente de desenvolvimento estiver sem o proxy `ABNT`, o shell pode registrar ruido tecnico de `abnt/module-matrix`, mas isso nao fez parte do bloqueio Vesta corrigido no Sprint 89

## Sprint 92

### Local workstation continuation

- `run_aurion.cmd` continua sendo a entrada SAFE recomendada para estacao local
- `run_aurion_full.cmd` continua sendo a entrada local de cobertura profunda
- `run_aurion_desktop.cmd` agora aponta para o guia local e para o ultimo snapshot de readiness desktop
- quando houver duvida sobre startup local, confira primeiro:
  - `logs/runtime.*.state.json`
  - `logs/desktop/desktop_launcher.latest.json`
  - `docs/manuals/local_installer_and_update_flow.md`

### Ribbon e palette sincronizados

- as `Quick Actions` do inspector agora acionam o mesmo estado real do ribbon
- ferramenta ativa, HUD, modo de edicao e vista continuam sincronizados entre topo, canvas e palette
- SAFE MODE foi preservado: o shell ficou mais claro sem reescrever engines
