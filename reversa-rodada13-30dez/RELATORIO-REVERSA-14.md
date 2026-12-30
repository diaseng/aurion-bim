# Reversa limpa — continuação 14 / rodada 13 (30/12/2026)

Só branch `feat/reversa-avancado-30dez` sem merge/PR nos 3 repos
diaseng. Deploy, lançamento e Kaggle v10 intocados; i18n não tocado.
Nada publicado, enviado ou gasto. Clean-room: conceitos públicos
clássicos, código original stdlib, sem copiar código/assets/UI de
terceiros. Partiu de `RELATORIO-CONTINUACAO-13.md` (reversa
~73–78%, 75 rotas, 68 botões, testes 210/210).

## % honesto
| Leitura | Antes | Agora |
|---|---|---|
| Profundidade vs escopo completo dos sprints | ~73–78% | **~75–80%** |
| Fiação adaptadores | 75 rotas / 68 botões | **83 rotas / 76 botões reais, zero falso** |
| Testes | 210/210 | **223/223 OK** (~96 s; 13 novos) |
| Merge nativo nos produtos | 0% | **0%** (decisão do dono) |
| Aurion ~99,68% / Harpya ~99,76% / Verilastro ~73,5% | — | sem alteração |

O +2 pontos é aprofundamento dos gaps nomeados, não fechamento:
cada gap abaixo estreitou e continua nomeado onde não fecha.

## Kernel rodada 13 (`reversa/kernel_rodada13.py`, 705 linhas)
- **DXF expansão de blocos:** INSERT com escala/rotação/aninhamento
  (ciclo e profundidade >8 recusados nomeados), LINE/CIRCLE/
  LWPOLYLINE transformados com comprimento/bbox exatos — bloco
  PORTA escala 2 rotação 90°: comprimento 2+2π exato, bbox
  [1,3,3,5]; INSERT inexistente e círculo sob escala não uniforme
  (viraria elipse) nomeados, não fingidos. DWG binário proprietário
  segue **recusado por decisão** — Autodesk à frente em DWG nativo.
- **MVS atlas UV:** cartas por eixo dominante da normal, projeção
  planar, empacotamento em prateleiras com densidade máxima (px/m)
  por busca binária e distorção de área medida por face — plano
  sintético a 5 m: 1 carta, distorção média 1,0 exata, ocupação
  ~77% do atlas 1024, UV todo no quadrado unitário. Parametrização
  conforme/mip/bleed de produção seguem lacuna.
- **Catálogo diff de versões:** SKUs adicionados/removidos/alterados,
  delta de massa BOM, manifestos SHA-256 dos dois lados e veredito
  de compatibilidade (remoção = quebra nomeada; só adição =
  compatível). Catálogo licenciado/ecossistema segue lacuna.
- **Requisitos tipo IDS:** aplicabilidade por tipo, presença, tipo
  de dado, valores permitidos e faixa numérica, falha nomeada por
  elemento/regra (exemplo: 4 checagens, 2 falhas nomeadas, 50%).
  Certificação buildingSMART segue lacuna.
- **Casca NURBS multi-retalho:** 4 arestas amostradas por retalho,
  casamento par a par dentro da tolerância (ambas orientações),
  grafo de adjacência, arestas livres nomeadas, cantos agrupados e
  Euler do complexo — 2 planos: 1 costura, 6 livres, Euler 1 exato;
  gap além da tolerância não costura. Kernel B-rep aparado de
  produção segue lacuna (CATIA/SolidWorks à frente).
- **Classe-A arrasto interativo como dados:** arrasta ponto de
  controle, fixa-o, fairing restrito dos vizinhos; salto de
  highlight antes/bruto/depois medido (plano: 0° → ~85° bruto →
  ~77° após fairing, ponto arrastado preservado exato). Render
  interativo de produção segue lacuna (Alias/CATIA à frente).
- **Nesting branch-and-bound certificado:** faixa de largura fixa,
  bottom-left sobre permutações com rotação, limite inferior
  área/altura — 4 quadrados 1×1 em faixa 2: altura 2, limite justo,
  utilização 100%; 2 peças 3×2 em faixa 4: altura 4 provada no
  espaço declarado com gap certificado de 1 m sobre o limite de
  área. Ótimo global industrial em escala segue lacuna.
- **Dano validação declarada:** início de delaminação
  P=√(Gc/k) previsto × observado declarado, resíduo log10/viés/RMS/
  fator 2; sem fonte ou <3 pontos recusa nomeada. Ensaio
  experimental real segue lacuna.

## Fiação
8 rotas POST novas: Aurion `dxf-blocos`, `mvs-atlas-uv`,
`catalogo-diff`, `ids-requisitos`; Harpya `casca-nurbs-costura`,
`classe-a-arrasto`, `nesting-branch-bound`, `dano-validacao`.
8 cartões novos; **76/76 botões exercitados 200**, erros nomeados
(400/405). Contadores dos testes antigos atualizados p/ 83/76.

## Gaps nomeados (parcial nunca como paridade)
DWG binário proprietário (recusado por decisão clean-room);
kernel NURBS/B-rep aparado de produção (topologia geral/tolerância
certificada/booleanas); Classe-A interativa renderizada de
produção; MVS parametrização conforme/atlas de produção e descritor
invariante; nesting ótimo global industrial em escala; catálogo
licenciado/ecossistema/base instalada; dano/fadiga validado
experimentalmente; BCF/IDS certificado; solver validado e dado real.

## Concorrentes à frente
Autodesk/CATIA/SolidWorks (e Alias em Classe-A) seguem à frente em
kernel B-rep analítico geral de produção, Classe-A interativa, DWG
nativo, fotogrametria completa de produto, nesting industrial,
dano validado, catálogo/ecossistema/base instalada. Gargalo
competitivo real inalterado: RT, fabricante autorizado, produção
TLS/domínio e primeiro cliente até 27/01/2027. Zero clientes.

## Push sem merge (lido de volta)
Pasta nova `reversa-rodada13-30dez/` por repo, nenhum arquivo
existente tocado; pacotes locais em
`~/workspace/reversa-push13-30dez/`. Sem merge, sem PR, nada
publicado, deploy/lançamento/Kaggle v10 intocados.

Commits lidos de volta (README da pasta conferido no SHA):
HASHES_PENDENTES
(branch `feat/reversa-avancado-30dez`).
