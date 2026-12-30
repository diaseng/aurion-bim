# Reversa limpa — continuação 13 / rodada 12 (30/12/2026)

Só branch `feat/reversa-avancado-30dez` sem merge/PR nos 3 repos
diaseng. Deploy, lançamento e Kaggle intocados; i18n não tocado.
Nada publicado, enviado ou gasto. Clean-room: conceitos públicos
clássicos, código original stdlib, sem copiar código/assets/UI de
terceiros. Partiu de `RELATORIO-CONTINUACAO-12.md` (reversa
~71–76%, 67 rotas, 60 botões, testes 197).

## % honesto
| Leitura | Antes | Agora |
|---|---|---|
| Profundidade vs escopo completo dos sprints | ~71–76% | **~73–78%** |
| Fiação adaptadores | 67 rotas / 60 botões | **75 rotas / 68 botões reais, zero falso** |
| Testes | 197/197 | **210/210 OK** (~93 s; 13 novos) |
| Merge nativo nos produtos | 0% | **0%** (decisão do dono) |
| Aurion ~99,68% / Harpya ~99,76% / Verilastro ~73,5% | — | sem alteração |

O +2 pontos é aprofundamento dos gaps nomeados, não fechamento:
cada gap abaixo estreitou e continua nomeado onde não fecha.

## Kernel rodada 12 (`reversa/kernel_rodada12.py`)
- **DXF auditoria p/ conversão:** seções, camadas, `$INSUNITS`
  (mm conferido), suportado × não suportado nomeado (SPLINE 1/2 =
  fração 0,5, prontidão falsa nomeada), plano de conversão. DWG
  binário proprietário segue **recusado por decisão** — Autodesk
  segue à frente em DWG nativo.
- **Costura NURBS medida:** arestas u=1 × u=0 por derivadas
  analíticas, gap máx/médio, ângulo entre normais (G1), veredito
  contra tolerância declarada e tolerância de costura sugerida —
  planos gap 0/G1 0° exatos; deslocamento 0,01 m medido e recusado
  a 1e-6. Achado corrigido pela prova: derivada degenera na borda
  u=1 (normal avaliada 1e-6 para dentro, gap segue exato na aresta).
  Topologia/tolerância certificada de produção seguem lacuna
  (CATIA/SolidWorks à frente).
- **Classe-A highlight como dados:** normais da rede declarada,
  intensidade |n·l|, faixas zebra, SVG renderizável e pente de
  curvatura da seção central — plano 1 faixa/pente 0, bump várias
  faixas. Highlight interativo de produção segue lacuna
  (Alias/CATIA à frente).
- **MVS vistas/oclusão/malha densa:** ranking de vistas por
  consistência fotométrica, fração ocluída declarada, malha
  triangulada com cor por vértice da referência — plano sintético
  a 5 m, vistas 1–2 consistentes, oclusão 0. Atlas UV de produção
  e descritor invariante a escala/rotação seguem lacuna.
- **Nesting common-line + remanescente:** corte compartilhado exato
  por sobreposição colinear (2 quadrados 1×1 em 2×1: common-line
  1 m, corte efetivo 7 m, ótimo provado, sem remanescente) e maior
  retângulo livre por candidatos de vértice (1 quadrado em 3×2:
  remanescente 4 m²). Achado corrigido: retângulo coincidente com
  a peça não é remanescente. Ótimo global industrial segue lacuna.
- **Catálogo intercâmbio:** CSV + manifesto SHA-256 + reimportação
  conferida (SKU únicos, massa BOM idêntica, roundtrip OK).
  Catálogo licenciado/ecossistema segue lacuna.
- **Fadiga validação declarada:** previsto × observado com resíduo
  log10, viés/RMS e fração dentro do fator 2; sem fonte ou <3
  pontos recusa nomeada. Ensaio experimental real segue lacuna.
- **BCF validação profunda:** versão, GUIDs válidos/únicos, câmera
  finita, status e campos ausentes nomeados (assignee/due_date/
  labels). Certificação buildingSMART segue lacuna.

## Fiação
8 rotas POST novas: Aurion `dxf-auditoria`, `mvs-malha-densa`,
`catalogo-intercambio`, `bcf-validacao`; Harpya `costura-nurbs`,
`classe-a-highlight`, `nesting-common-line`, `fadiga-validacao`.
8 cartões novos; **68/68 botões exercitados 200**, erros nomeados
(400/405). Contadores dos testes antigos atualizados p/ 75/68.

## Gaps nomeados (parcial nunca como paridade)
DWG binário proprietário (recusado por decisão clean-room);
kernel NURBS aparado de produção (topologia geral/tolerância
certificada); Classe-A interativa renderizada de produção; MVS
atlas UV/descritor invariante; nesting ótimo global industrial;
catálogo licenciado/ecossistema/base instalada; dano/fadiga
validado experimentalmente; BCF certificado; solver validado e
dado real.

## Concorrentes à frente
Autodesk/CATIA/SolidWorks (e Alias em Classe-A) seguem à frente em
kernel B-rep analítico geral de produção, Classe-A interativa, DWG
nativo, fotogrametria completa de produto, nesting industrial,
dano validado, catálogo/ecossistema/base instalada. Gargalo
competitivo real inalterado: RT, fabricante autorizado, produção
TLS/domínio e primeiro cliente até 27/01/2027.

## Push sem merge (lido de volta)
Pasta nova `reversa-rodada12-30dez/` por repo, nenhum arquivo
existente tocado; commits e leitura de volta registrados abaixo
na versão final desta pasta; pacotes locais em
`~/workspace/reversa-push12-30dez/`. Sem merge, sem PR, nada
publicado, deploy/lançamento/Kaggle intocados.
