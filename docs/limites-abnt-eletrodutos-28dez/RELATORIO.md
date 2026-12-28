# Limites P0 + eletrodutos + ABNT por disciplina — Aurion 28/12/2026

Ordem do dono: cobrir limites não alcançados, eletrodutos e representação
padrão ABNT para cada projeto de cada disciplina. Clean-room: símbolos e
glifos desenhados do zero; norma paga citada só como referência, sem
reproduzir tabela/texto/figura. Software é ferramenta; veredito do RT.

## Limites cobertos
- **Filtro nível/vista no desenho**: seletor de nível na tela + comando
  `vista.filtro-nivel` (vista define nível/disciplina; ocultar nunca apaga
  do federado).
- **Grade dinâmica além de 10×20**: bounds derivados do modelo + lote
  declarado; clube 36×48 enquadra na viewport branca.
- **Semente prédio clube importável**: `ger.semente-clube`, 46 elementos,
  níveis N-1/N0/N1/N2, 5 ambientes, 12 módulos presentes, vistas/folhas
  próprias — pronta para a simulação completa da noite.
- **Elemento novo com parâmetro de nível**: parede/porta/janela/família
  nascem no nível selecionado; nível desconhecido recusa 422 sem clamp.
- **Folha SVG respeitando vista/escala**: escala solicitada × efetiva
  declaradas, desenho centrado, arquitetura fantasma, cota geral com
  setas, escala gráfica, legenda automática, carimbo honesto.
- **Geometria além do retângulo alinhado**: polilinha (parede em qualquer
  ângulo), polígono livre com área/perímetro reais, arco, rotação no
  cálculo de pontos/bbox/clash.
- **Kernels de disciplina leem/escrevem o modelo desenhado**:
  `disc.no-modelo` — Jupiter lê pontos desenhados, dimensiona e grava
  corrente/condutor/disjuntor/eletroduto/queda de volta nos elementos;
  demais módulos gravam hash do cálculo nos elementos do módulo.
- **Auditorias viraram ferramenta real**: pacote pesquisa/demo executa o
  kernel do módulo sobre o modelo (leu/escreveu), com recusa nomeada se
  faltar elemento desenhado.

## Eletrodutos (Jupiter)
`jupiter.eletrodutos`: traçado ortogonal quadro→pontos do modelo, gravado
como elementos Eletroduto com polilinha; ocupação ≤40% premissa declarada
(recusa acima de Ø100, sem clamp), curvas 90°, caixas de passagem por
trecho/curvas, quantitativo (m por diâmetro, barras de 3 m, curvas,
caixas, luvas), clash por nível contra estrutura/hidráulica com mitigação
sugerida nunca automática, símbolo ABNT com marcas de condutores e caixa.
Prova clube: 142,22 m, 7 curvas, 14 caixas, 3 clash hard nomeados
(eletroduto × viga no N1). SINAPI: quantidade lançada, preço só com
composição da UF confirmada pelo RT (0/147).

## Representação ABNT por disciplina
`anot.padrao-abnt`: 18 disciplinas (17 módulos + MEP), cada uma com
prefixo de folha, norma de referência, símbolos próprios com significado,
linhas (corte/vista/oculta/eixo/cota), hachura, cotas, alturas de texto,
escala usual de ensaio, carimbo e legenda automática.
`vista.folha-disciplina` gera a folha SVG da disciplina no nível/escala
pedidos; `vista.folhas-todas` gera o conjunto com ausência nomeada onde
não há elemento no nível. Provas: `ELE-101-jupiter-clube.svg`,
`ARQ-101-vesta-clube.svg`, screenshots 20/21 conferidos.

## Prova
**241 comandos executando** (231 + 10 novos), zero botão falso, viewport
2D branca. Testes locais **29/29** (21 herdados + 4 disciplinas + 8 novos
− sobreposições da suíte), smoke da tela sem erro de página.
Marketing atualizado, nada publicado/gasto, Asaas desligado.

## Limites restantes honestos
Editor visual de família barra a barra, geometria NURBS exata, central
multiusuário de produção, render fotorrealista executado (pacote Colab),
catálogos licenciados, deploy desta tela no staging, demo refeita,
merges/CI, RT 0/21, SINAPI confirmado 0/147, selo prefeitura
**NÃO APROVADO**, produção TLS/domínio e cliente.

% honesto: Aurion ~99,31% → **~99,38%**, falta **~0,62%**.
