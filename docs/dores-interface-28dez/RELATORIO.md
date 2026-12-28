# Aurion — dores de interface dos concorrentes (28/12/2026)

Ordem do dono (autonomia total, interface descongelada): pesquisar dores
públicas de usuários Revit, Archicad, AltoQi, Edificius e SketchUp
(lentidão, cliques, famílias, pranchas, warnings, seleção, templates,
colaboração, aprendizado), clean-room sem copiar código/layout/ícone/texto,
e implementar as soluções adaptadas ao Aurion. Base: ~99,50%, 280 comandos,
17 módulos, viewport branca. Software é ferramenta; veredito é do
profissional habilitado. Selo RT vazio 0/21 · prefeitura NÃO APROVADO ·
SINAPI sempre por estado (MG, base 2026-11, seleção 54/147, confirmado
RT 0/147) · Asaas desligado · nada publicado/gasto/contatado.

## Implementado (tela → API, zero botão falso)
Novo kernel `aurion_ux.py` + 14 comandos `ux.*` (**294 no total**):
- **Paleta/busca de comando (Ctrl+K):** busca no registro real da API, sem
  acento, por token/prefixo/atalho/id ("prancha", "eletrica", "TP" acham);
  ↑↓/Enter/Esc, ★ favorita na própria paleta. Antes Ctrl+K só focava o input.
- **Favoritos/recentes:** painel esquerdo, recente registrado a cada execução,
  paleta vazia mostra favoritos+recentes.
- **Atalhos personalizáveis:** `ux.atalho-custom` com conflito nomeado
  (409 dizendo quem já usa), listar/remover.
- **Onboarding guiado:** 8 passos verificados no modelo real (não tour
  decorativo), progresso honesto, cada passo é botão que executa o comando.
- **Templates de projeto:** residencial 10×20, misto/kitnets 12×25 (ou
  remembrar 2×10×20) e reforma por fases — dentro do zoneamento de Lavras,
  aplicando cria vistas+folha+tabela de verdade.
- **Warnings acionáveis:** severidade alta/média/baixa, duplicado exato,
  fora do lote-base 10×20, folha sem vista, hospedeiro ausente, parâmetro
  fora da faixa, workset reservado — cada warning com botão que executa a ação.
- **Seleção inteligente:** categoria/módulo/nível/texto/similar/hospedados/
  com-warning/inverter, botões na tela + comando.
- **Layout de painéis salvo:** ocultar painel direito, persistido no
  navegador e na API (`ux.layout`).
- **Acessibilidade:** contraste alto + fonte maior, foco visível, alvo de
  clique, `prefers-reduced-motion`, aria na paleta/banner, prefs salvas.
- **Performance da viewport:** modo leve real (desenho pula grade fina e
  rótulos), `ux.performance` mede elementos/vistas/folhas e nomeia a causa
  típica (warning duplicado/família repetida pesa mais que o desenho).
- **Recuperação/autosave:** autosave a cada 60s com hash (sem mudança não
  duplica), banner de recuperação ao abrir, erro de tela oferece recuperar
  o último autosave; recuperar passa pelo kernel com histórico.
- **Ajuda contextual por módulo:** os 17 módulos com para-quê, primeiro
  passo e comando sugerido executável, atualiza ao trocar de aba.

Matriz dor→solução com fontes públicas em `MATRIZ-DORES-INTERFACE.md`.

## Prova
- **294 comandos executando** (280 + 14 ux), zero botão falso: a tela só
  desenha comandos do registro da API; teste executa cada um.
- Testes locais **57/57** (47 herdados + 10 ux), incluindo busca sem acento,
  conflito de atalho, warning cuja ação executa 200, template aplicando,
  autosave→recuperar com hash.
- Screenshots 30–35 com gestos reais no navegador local (paleta "prancha",
  warnings+onboarding 7/8, seleção inteligente 6 paredes, template aplicado,
  contraste alto, viewport leve sem painéis), sem erro de página, sem overflow.
- Marketing interno atualizado (`MARKETING-INTERNO.md` + nota na campanha),
  nada publicado/gasto/contatado, Asaas desligado, push sem PR (economia
  de Actions) em branch nova.

## Limites restantes honestos
Preferências/autosave vivem na sessão de ensaio + navegador (persistência
de cliente é gate separado); atalho custom vale no registro/API e a tela
ainda executa o atalho padrão no buffer de teclas; colaboração multiusuário
de produção, kernel CAD exato B-Rep, render fotorrealista executado
(Colab), catálogos licenciados, deploy desta tela no staging, demo refeita,
merges/CI, RT 0/21, SINAPI confirmado 0/147, selo prefeitura NÃO APROVADO,
produção TLS/domínio e cliente seguem abertos.

## % honesto
Aurion ~99,50% → **~99,55%**, falta **~0,45%**. A fricção de uso diário
(achar comando, warning sem ação, começar do zero, perder trabalho) deixou
de ser lacuna; o restante é produção/RT/cliente e os limites nomeados.
Frente aos concorrentes: paleta com busca tolerante, warning que já traz a
ação e template dentro da lei do lote são o diferencial demonstrável —
sem prometer o que a central multiusuário e o catálogo ainda não entregam.
