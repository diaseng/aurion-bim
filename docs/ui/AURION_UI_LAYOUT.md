# AURION UI LAYOUT

## Objetivo

Restaurar uma entrada clara no editor BIM e alinhar o shell com uma leitura de mercado inspirada em Revit e Edificius, preservando os nomes canônicos de produto na UI e os nomes técnicos internamente.

## Layout ASCII

```text
--------------------------------------------------------------------------------
| Top Bar: Project name | Save status | Module switcher | View mode | Command |
--------------------------------------------------------------------------------
| Ribbon: Create | Modify | Analyze | Annotate | Catalog | View | Export      |
--------------------------------------------------------------------------------
| Modules / Browser    | Canvas BIM Vesta                     | Properties     |
| - Product Hub        | - 2D grid                            | - Selection    |
| - Vesta              | - origin                             | - Dimensions   |
| - Vulcano            | - scale indicator                    | - Materials    |
| - Jupiter            | - wall click-click                   | - Constraints  |
| - Netuno             | - select + move                      | - Diagnostics  |
| - Saturno            | - snap preview                       |                |
| - Mercurio           | - dimensions                         |                |
| - Flora/Topos/...    | - 2D/3D switch                       |                |
--------------------------------------------------------------------------------
| Status / Logs: project loaded | canvas loaded | drawing started | API state   |
--------------------------------------------------------------------------------
```

## Posicionamento dos módulos

- Top bar: nome do projeto, estado de salvamento e switch de contexto.
- Left browser: navegação entre módulos canônicos e entrada do Product Hub.
- Center canvas: superfície principal do Vesta, sempre visível mesmo com cena vazia.
- Right properties: inspector contextual por seleção.
- Bottom status: logs operacionais, alertas e mensagens de debug.

## Comportamento

- `Novo Projeto` no Product Hub cria projeto real, prepara seed padrão do Vesta e redireciona automaticamente.
- Ao entrar no Vesta, a experiência abre em `2D` e com ferramenta de `Parede` ativa por padrão.
- Se não houver geometria, o usuário vê um canvas editável com grid, origem e escala, em vez de um estado vazio confuso.
- O ribbon superior deve refletir o fluxo principal: criar, modificar, analisar e visualizar sem depender do painel lateral.
- O inspector à direita deve responder à seleção de parede, porta, janela, piso e cobertura sem trocar o layout principal.
- O status dock deve contar a história operacional: projeto carregado, canvas carregado, desenho iniciado, erros e sucessos.

## UX Flow

1. Usuário clica em `Novo Projeto`.
2. O Product Hub cria o projeto e prepara a seed/cena inicial.
3. O sistema abre o Vesta com canvas 2D visível.
4. O usuário desenha a primeira parede com fluxo click-click.
5. A parede pode ser selecionada e movida.
6. O ribbon e o inspector guiam o próximo passo para custo, disciplinas e documentação.
