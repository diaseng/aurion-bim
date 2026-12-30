# Reversa limpa — rodada 10 (30/12/2026)

Só branch `feat/reversa-avancado-30dez` sem merge/PR nos 3 repos.
Deploy/LetsCloud/Tailscale, lançamento e Kaggle v10 intocados. Nada
publicado/enviado/gasto. Clean-room: conceitos públicos clássicos,
código original stdlib. Skills: programacao-desenvolvimento →
simulacao-cfd-fea → geracao-3d-jogo → no-ai-slop.

## % honesto
| Leitura | Antes | Agora |
|---|---|---|
| Profundidade vs escopo completo dos sprints | ~65–70% | **~68–73%** |
| Fiação adaptadores | 51 rotas / 44 botões | **59 rotas / 52 botões reais, zero falso** |
| Testes | 161/161 | **179/179 OK** (~82 s; 18 novos) |
| Merge nativo nos produtos | 0% | **0%** (decisão do dono) |
| Aurion ~99,68% / Harpya ~99,76% / Verilastro ~73,5% | — | sem alteração |

## Kernel rodada 10 (`reversa/kernel_rodada10.py`, 775 linhas)
- **Seam B-rep:** bound poligonal cilindro/esfera cruzando theta=0
  (unwrap), furo cruzando seam, faixa de volta completa
  anular/zona, área exata Green — retângulo 350°→10° = rad(20°)·2;
  esfera 350°→10° exata; volta completa cilindro 2πR·dz e zona
  esférica 2πR². Recusas: largura ≥360 sem ser faixa, polo.
- **B-spline aparada:** bound poligonal em (u,v), inclusive não
  convexo (ear clipping), área por quadratura de Gauss sobre a
  triangulação + delta de refinamento declarado — plano com trim
  triangular 0,5 e trim em L 0,75 exatos no teste.
- **Casca mista plano+curvo:** costura corda planar × arco
  cilíndrico, gap amostrado por comprimento de arco (máx =
  1−√2/2 no quarto de círculo r=1), tolerância, diedro, aresta
  invertida detectada.
- **Classe-A fairing iterativo:** laplaciano discreto, borda fixa,
  energia de fairness cai a <1% em 50 passos no bump de teste,
  histórico monotônico conferido.
- **SfM denso (recorte):** estéreo retificado SAD em janela,
  disparidade/profundidade/confiança — par sintético disparidade
  3 px recuperada em todos os pixels válidos, z=32 m exato.
- **Nesting não convexo:** polígonos simples não convexos,
  rotações 0/90/180/270, candidatos bottom-left por vértice,
  colisão poligonal exata, gap certificado — 2 peças em L
  intertravadas 100%/ótimo provado em 3×2; 3 peças = 2 chapas =
  limite por área.
- **Fadiga Paris:** integração analítica fechada (m≠2 e m=2),
  limiar declarado, fonte obrigatória — conferida contra
  integração numérica independente (200 mil passos, <0,1%).
- **BCF zip/XML:** markup/viewpoint escritos e relidos com parse,
  GUID determinístico, zip íntegro — subconjunto declarado.
- Achados corrigidos pela prova: área cilíndrica 2× (shoelace),
  overlap de polígono idêntico não detectado no nesting, ear
  clipping com vértice reflexo sobre a diagonal, unidades Paris
  (MPa declarados).

## Fiação
8 rotas POST novas: Aurion `seam-brep`, `casca-mista-costura`,
`sfm-denso`, `bcf-pacote`; Harpya `bspline-aparada`,
`classe-a-fairing`, `nesting-nao-convexo`, `fadiga-paris`.
8 cartões novos, payloads de exemplo exercitados (todos 200,
inclusive os 52 cartões), erros nomeados (400/405). Contadores
exatos de rotas/botões dos testes antigos atualizados p/ 59/52.

## Gaps nomeados (parcial nunca como paridade)
DWG binário proprietário (só assinatura, parse recusado); bound
B-spline livre/pesos racionais no aparo e tolerância de costura de
produção; Classe-A interativa/fairing de produção com highlight;
detecção de feições e MVS multi-vista/malha densa texturizada;
nesting não convexo ótimo industrial com ângulos livres; dano/
fadiga validado experimentalmente e espectro real; BCF completo
certificado; catálogo licenciado, solver validado, ecossistema e
dado real.

## Concorrentes à frente
Autodesk/CATIA/SolidWorks (e Alias em Classe-A) seguem à frente em
kernel B-rep analítico geral de produção, Classe-A interativa, DWG
nativo, fotogrametria completa de produto, nesting industrial,
dano validado, catálogo/ecossistema/base instalada. O avanço é
núcleo clean-room exato onde há forma fechada e declarado onde
não há. Gargalo competitivo real inalterado: RT, fabricante
autorizado, produção TLS/domínio e primeiro cliente até 27/01/2027.
