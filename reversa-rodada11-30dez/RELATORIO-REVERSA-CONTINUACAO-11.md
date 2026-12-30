# Reversa limpa — rodada 11 (30/12/2026)

Só branch `feat/reversa-avancado-30dez` sem merge/PR nos 3 repos
diaseng. Deploy, lançamento e Kaggle intocados. Nada publicado,
enviado ou gasto. Clean-room: conceitos públicos clássicos, código
original stdlib, sem copiar código/assets/UI de terceiros.
Skills: programacao-desenvolvimento → simulacao-cfd-fea →
geracao-3d-jogo → no-ai-slop.

## % honesto
| Leitura | Antes | Agora |
|---|---|---|
| Profundidade vs escopo completo dos sprints | ~68–73% | **~71–76%** |
| Fiação adaptadores | 59 rotas / 52 botões | **67 rotas / 60 botões reais, zero falso** |
| Testes | 179/179 | **197/197 OK** (~84 s; 18 novos) |
| Merge nativo nos produtos | 0% | **0%** (decisão do dono) |
| Aurion ~99,68% / Harpya ~99,76% / Verilastro ~73,5% | — | sem alteração |

O +3 pontos é aprofundamento dos gaps nomeados, não fechamento:
cada gap abaixo estreitou e continua nomeado onde não fecha.

## Kernel rodada 11 (`reversa/kernel_rodada11.py`, 1.023 linhas)
- **DWG binário recusado nomeado:** diagnóstico de assinatura pública
  ACxxxx (AC1032→2018 conferido), fingerprint SHA-256 do cabeçalho,
  recusa estruturada com motivo clean-room e rota alternativa
  DXF ASCII/IFC; arquivo inteiro (>4 KB de cabeçalho) recusado.
  Parse do binário proprietário segue **recusado por decisão** —
  Autodesk segue à frente em DWG nativo.
- **B-spline livre/racional:** NURBS com pesos racionais e curva de
  aparo B-spline livre em (u,v), derivadas analíticas Cox-de Boor,
  área Gauss com delta de refinamento e de amostragem do aparo
  declarados — quarto de cilindro racional r=1 h=2 área π
  (erro <1e-4), centro exato √2/2. Topologia/tolerância de costura
  de produção seguem lacuna (CATIA/SolidWorks à frente).
- **Classe-A produção (passo interativo):** fairing com pontos
  fixados (pinned preservados exatos), peso de desvio declarado,
  métrica de highlight (ângulo entre normais de quads adjacentes
  cai no bump 5×5), salto de curvatura/gap na costura G0 conferido.
  Highlight renderizado interativo de produção segue lacuna
  (Alias/CATIA à frente).
- **Feições + MVS/SfM:** Harris + descritor de patch normalizado +
  casamento mútuo com ratio test (deslocamento sintético [3,2] px
  recuperado, >10 casamentos); MVS plane-sweep multi-vista (≥3
  vistas, câmeras pinhole declaradas) — plano sintético a 5 m
  recuperado (mediana exata, fração válida >0,5, confiança).
  Seleção de vistas/oclusão e malha densa texturizada seguem
  lacuna (fotogrametria de produto à frente).
- **Nesting industrial (recorte):** ângulos livres declarados por
  peça (fibra), kerf por distância poligonal exata com candidatos
  deslocados, multi-restart determinístico, gap certificado,
  comprimento de corte — barra 1,8×0,2 em 1,5×1,5 a 45°; 2 peças
  em L intertravadas 100%/ótimo provado; kerf 0,05 cabe e 0,2 não
  (2 quadrados em 2,1×1). Achados corrigidos pela prova: overlap
  de polígono idêntico não convexo (centroide no entalhe) e epsilon
  de rotação virando cruzamento falso (snap 1e-9). Ótimo global
  industrial (ângulo contínuo/common-line/remanescente) segue
  lacuna.
- **Catálogo paramétrico original:** famílias genéricas próprias
  (painel-retangular, perfil-L, flange-circular), grade de
  parâmetros com restrições validadas e recusas nomeadas, massa/
  área por fórmula fechada conferida, SKU determinístico, BOM
  (massa/qty totais). Catálogo licenciado/ecossistema de terceiros
  segue lacuna — nenhum conteúdo de catálogo alheio copiado.
- **Espectro de fadiga:** rainflow 4 pontos + dano de Miner com
  curva S-N declarada e fonte obrigatória — ciclo aninhado
  [0,10,4,6,0] = 1× faixa 2 + 1× faixa 10 conferido à mão.
  Validação experimental segue lacuna.

## Fiação
8 rotas POST novas: Aurion `dwg-diagnostico`, `sfm-feicoes`,
`mvs-multivista`, `catalogo-parametrico`; Harpya
`nurbs-livre-aparada`, `classe-a-producao`, `nesting-industrial`,
`fadiga-espectro`. 8 cartões novos; **60/60 botões exercitados
200**, erros nomeados (400/405). Contadores dos testes antigos
atualizados p/ 67/60.

## Gaps nomeados (parcial nunca como paridade)
DWG binário proprietário (recusado por decisão clean-room, só
diagnóstico); kernel NURBS aparado de produção
(topologia/tolerância de costura); Classe-A interativa renderizada
de produção; MVS com seleção de vistas/oclusão, malha densa
texturizada e descritor invariante a escala/rotação; nesting ótimo
global industrial; catálogo licenciado/ecossistema/base instalada;
dano/fadiga validado experimentalmente; BCF certificado; solver
validado e dado real.

## Concorrentes à frente
Autodesk/CATIA/SolidWorks (e Alias em Classe-A) seguem à frente em
kernel B-rep analítico geral de produção, Classe-A interativa, DWG
nativo, fotogrametria completa de produto, nesting industrial,
dano validado, catálogo/ecossistema/base instalada. O avanço é
núcleo clean-room exato onde há forma fechada e declarado onde
não há. Gargalo competitivo real inalterado: RT, fabricante
autorizado, produção TLS/domínio e primeiro cliente até 27/01/2027.

## Push sem merge (lido de volta)
Pasta nova `reversa-rodada11-30dez/` por repo, nenhum arquivo
existente tocado (ausência conferida antes nos 3 repos); heads
antes = rodada 10 (aurion `4a40ad3c…`, harpya `a4747fc3…`,
themis `4b744458…`). Commits e leitura de volta registrados no
relatório final da rodada; pacotes locais em
`~/workspace/reversa-push11-30dez/`. Sem merge, sem PR, nada
publicado, deploy/lançamento/Kaggle intocados.
