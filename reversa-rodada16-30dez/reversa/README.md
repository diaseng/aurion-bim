# reversa/ — módulos originais clean-room (30/12/2026)

Código novo, isolado, só conceitos públicos genéricos. Sem código, asset,
UI ou nome de ferramenta de terceiros. Protótipos demonstrados com testes
próprios — **não** é paridade com incumbentes, não está integrado aos
produtos, nada publicado.

## Rodar os testes (só este código)

```bash
cd workspace/your_files/reversa-i18n-30dez
python3 -m unittest discover -s reversa/tests -v
```

Python 3, só biblioteca padrão. 18 testes.

## Módulos × sprint do inventário

| Módulo | Sprints | Núcleo demonstrado |
|---|---|---|
| `viewer.py` | APS-1/2/3 | link só-leitura assinado com expiração, manifesto, webhook assinado, configurador validado |
| `cde.py` | FM-2, ME-4 | estados WIP→compartilhado→publicado→arquivado, revisão, issues com dono/prazo, auditoria, quadro de produção |
| `clash.py` | NV-1, NV-2, CT-6 | interferência por caixa envolvente, folga mínima, envelope de movimento, 4D por dependências |
| `interop.py` | DWG/IFC, PL-1, ME-1 | DXF ASCII ida-e-volta, IFC STEP mínimo ida-e-volta, GeoJSON, manifesto glTF, CSV de locação |
| `contexto.py` | IW-1..6, VT-1 | camada com proveniência, propostas comparáveis, perfil de via, corte/aterro, escoamento racional, visada, storyboard, vagas, raio de giro |
| `ambiente.py` | FM-1 | posição solar, sombra, horas de sol por fachada, pressão dinâmica do vento, carbono com fator+fonte |
| `captura.py` | RC-1, PI-1, AL-3 | escala por referência de trena, desvio RMS/máximo, estatística de nuvem, conferência de medidas |
| `benchmarks.py` | RB-1, CF-1, SW-6 | viga analítica × FE 1D próprio com convergência, placa plana Blasius, escada de simulação |
| `config_plm.py` | CT-1, PLM-1, SW-5 | BOM com efetividade por variante, onde-usado, massa, ECO com aprovador, dossiê por configuração |
| `forma.py` | AL-1, AL-2, AL-4, CT-4, SW-4 | subdivisão Catmull-Clark própria, continuidade por ângulo de normais, folgas, stack-up, checker de regras |
| `fabricacao.py` | SW-1/2/3, FU-1, NF-1, FB-1, AS-1 | planificação com K-factor + DXF, lista de corte, custo de peça com fonte, G-code de bolso, aditivo, duto, conexão indicativa, nesting 1D |
| `sistemas.py` | CT-2, CT-3, FU-2, IN-1 | laminado (massa/simetria), chicote (queda de tensão), caixa p/ PCB, layout por área |
| `receitas.py` | DY-1, FU-3, TD-1, ED-1/2, ME-2, CT-5 | receitas DAG, variantes com restrição, dossiê vivo, trilho maker/estudante, multidão leve, regras versionadas |

## Limites honestos

- Caixa envolvente ≠ geometria exata; DXF/IFC são subconjuntos mínimos;
  DWG binário proprietário não implementado.
- SubD demonstrado; conversão SubD→NURBS/Classe-A é lacuna.
- Fotogrametria (SfM) em si roda no celular/Colab; aqui está a matemática
  de escala/erro que acompanha a nuvem.
- Simulação é ferramenta; veredito é do RT/autoridade. Fator/taxa sem
  fonte declarada é recusado pelo código.

## Continuação 2 (30/12/2026): fiação UI/API + profundidade

- `api.py`: 16 rotas reais (WSGI stdlib) — Aurion coordenar/clash/IFC
  geométrico, Harpya avaliar-peça/laminado/nesting-irregular/SubD/dossiê,
  Verilastro fluxo documental + status segurado, health/routes/painéis.
- `painel.py`: tela mínima por produto; cada botão dispara a rota real
  com o JSON editável do cartão (sem botão falso, conferido por teste).
- `server.py`: `python3 -m reversa.server [porta]` serve em 127.0.0.1.
- `profundidade.py`: laminado ABD completo (A/B/D) + falha com
  resistências declaradas; IFC geométrico extrudado (perfil retangular/
  poligonal, placement, relação de propriedades, refs conferidas);
  nesting irregular côncavo com rotação 90° e folga; SubD curvatura
  discreta, convergência e OBJ ida-e-volta.
- Testes: 38/38 (`test_continuacao2.py` inclui E2E: painel → botão →
  rota → resultado, via dispatch, WSGI e HTTP real em porta efêmera).
- Lacunas nomeadas: DWG binário, B-rep livre, merge dentro do código de
  cada produto, autenticação/persistência de produção, lançamento
  segurado (Verilastro 31/12 não antecipado).

## Continuação 3 (30/12/2026): kernel aproximado + merge interno provado

- `kernel.py`: SDF/CSG (esfera/caixa/cilindro/toro/semi-espaço, união/
  interseção/subtração) amostrado por marching tetrahedra com volume/
  área/centroide/Euler/manifold e corte por plano; clash sólido de malha
  com BVH + triângulo×triângulo + contenção por paridade + folga;
  B-spline/NURBS (Cox-de Boor, pesos racionais) com área, desvio de
  tesselação medido e curvatura no centro; IFC faceted B-rep
  (IfcClosedShell) com leitor e zero referências pendentes; nesting
  poligonal com ângulos livres candidatos (passo 15°).
- Merge interno onde seguro: adaptadores `integracao/` chamam o kernel
  (Aurion clash sólido + IFC B-rep no coordenar; Harpya kernel/NURBS no
  avaliar-peça; Verilastro cadeia de integridade por hash encadeado,
  lançamento segurado). Merge no código nativo de cada produto
  (auth/persistência/tela nativa) segue posterior — não inflar.
- API: 22 rotas (6 novas), painéis com 15 botões, todos para rota real.
- Lacunas nomeadas: B-rep analítico livre (faces NURBS aparadas), DWG
  binário, Classe-A, ótimo global de nesting, penetração volumétrica
  exata. Aproximação do kernel é declarada com resolução/desvio.

## Continuação 4 (30/12/2026): penetração estimada, nesting multi-start, SfM parcial, casca facetada

- `kernel_avancado.py`: penetração volumétrica estimada por voxel/SDF
  em duas resoluções (diferença e profundidade amostrada declaradas);
  nesting multi-start determinístico (ordenação/embaralhamento com
  semente, fibra por peça, retalho retangular conservador); SfM
  parcial (F de 8 pontos normalizada, triangulação DLT, refinamento
  só de estrutura, escala por trena — sem feições/calibração);
  validação/reparo de casca facetada (soldagem, duplicadas/
  degeneradas, orientação BFS, laços de borda, fechamento em leque
  declarado).
- API: 26 rotas (4 novas), painéis com 19 botões, todos p/ rota real.
- Lacunas nomeadas: volume/depth exatos de B-rep, ótimo global de
  nesting, SfM completo (feições/pose/calibração/bundle completo),
  B-rep analítico livre, DWG binário, Classe-A.

## Rodada 5 (30/12/2026): clash exato, curvatura, nesting provado, federação

- `kernel_rodada5.py`: clash exato OBB×OBB por SAT (15 eixos, MTV,
  folga de eixo declarada); volume exato caixa×caixa e esfera×esfera,
  esfera×caixa parcial recusado como exato (estimativa voxel segue a
  rota declarada); SDF de tubo varrido por polilinha, extrusão de
  polígono e revolução de perfil; curvatura NURBS por derivadas
  analíticas (plano K=H=0, cilindro racional K=0/|H|=0,5, sela z=xy
  K=−4/9 conferidos); ponto limite Catmull-Clark; nesting retangular
  exato pequeno com ótimo provado por poda (mede o gap da heurística);
  diff de federação entre revisões + regressão de clash; registro STEP
  IFC4 de superfícies analíticas (plano/cilindro/esfera/toro/B-spline)
  com leitor e zero refs pendentes.
- API: 32 rotas (6 novas), painéis com 25 botões, todos p/ rota real.
- Lacunas nomeadas: B-rep aparado completo (curvas de aparo/topologia),
  volume exato de OBB girada e esfera×caixa parcial, DWG binário,
  Classe-A, nesting ótimo em escala, certificação buildingSMART.

## Rodada 7 (30/12/2026): casca fechada costurada, superfície aparada, booleana não convexa

- `kernel_rodada7.py`: casca fechada de faces planares IFC4
  (IfcAdvancedBrep/IfcClosedShell, vértices/arestas compartilhados na
  costura, validação manifold orientada/Euler/gênero/volume e releitura
  que revalida do STEP); retalho retangular em parâmetros de
  IfcCylindricalSurface/IfcSphericalSurface aparado por 4 arestas
  reais, área exata fechada recomputada na releitura (volta completa/
  seam e polo recusados nomeados); booleana exata prisma reto não
  convexo × convexo via ear clipping + soma das interseções convexas
  da rodada 6 (interseção/união/diferenças/centroides).
- API: 40 rotas (4 novas), painéis com 33 botões, todos p/ rota real.
- Lacunas nomeadas: B-rep aparado geral (bound arbitrário/furo em
  retalho curvo/seam/B-spline aparada/tolerância de costura),
  auto-interseção de casca, dois não convexos gerais, DWG binário,
  Classe-A, nesting ótimo em escala, dano de laminado, certificação.

## Rodada 8 (30/12/2026): furo em retalho curvo, SfM RANSAC+bundle, nesting em escala, dano progressivo

- `kernel_rodada8.py`: retalho cilíndrico/esférico aparado COM furos
  retangulares em parâmetros (IfcFaceOuterBound + IfcFaceBound em
  orientação oposta, área exata externo − furos recomputada e furos
  revalidados dentro/disjuntos na releitura do STEP); SfM com RANSAC
  sobre F (Sampson + refit nos inliers) e bundle adjustment completo
  poses+estrutura (LM próprio, intrínsecos fixos declarados, gauge na
  1ª câmera, escala ancorada + trena opcional, priors declarados
  opcionais); nesting retangular em escala multi-chapa (retângulos
  máximos livres, multi-estratégia determinística, fibra/folga, gap
  certificado contra limite inferior por área — ótimo só se igualar);
  dano progressivo de laminado por ply discount (eventos por modo
  fibra/matriz/cisalhamento, redistribuição ABD, FPF → colapso de
  rigidez declarado, fonte obrigatória p/ resistências/fatores).
- API: 44 rotas (4 novas), painéis com 37 botões, todos p/ rota real.
- Lacunas nomeadas: bound arbitrário/seam/B-spline aparada/casca mista
  plano+curvo, detecção/casamento de feições e calibração, nesting
  poligonal ótimo em escala, delaminação interlaminar e dano validado
  experimentalmente, DWG binário, Classe-A, certificação.

## Rodada 10 (30/12/2026): seam, B-spline aparada, casca mista, fairing, SfM denso, nesting não convexo, fadiga, BCF

- `kernel_rodada10.py`: bound cilindro/esfera cruzando a seam
  theta=0 (unwrap) e faixa de volta completa, área exata Green;
  superfície B-spline aparada por bound poligonal em (u,v) (área
  Gauss + delta de refinamento); costura de casca mista plano+curvo
  (gap amostrado + tolerância + diedro); fairing Classe-A iterativo
  com borda fixa (energia antes/depois); estéreo denso SAD
  (disparidade/profundidade/confiança); nesting não convexo
  bottom-left com colisão poligonal exata e gap certificado;
  fadiga Paris analítica com fonte obrigatória; pacote BCF zip/XML
  (subconjunto declarado) com releitura.
- API: 59 rotas (8 novas), painéis com 52 botões, todos p/ rota real.
- Lacunas nomeadas: DWG binário, bound B-spline livre/pesos racionais
  no aparo, tolerância de costura de produção, Classe-A interativa
  de produção, feições/MVS multi-vista, nesting ótimo industrial,
  dano validado experimentalmente, BCF certificado, catálogo/
  ecossistema.

## Rodada 11 (30/12/2026): DWG recusa, NURBS livre, Classe-A produção, feições/MVS, nesting industrial, catálogo, rainflow

- `kernel_rodada11.py`: DWG diagnóstico de assinatura pública +
  recusa nomeada estruturada (parse do binário proprietário segue
  recusado, rota DXF/IFC indicada); NURBS racional aparada por curva
  B-spline livre em (u,v) com derivadas analíticas Cox-de Boor e
  deltas de refinamento/amostragem declarados (cilindro racional
  quarto área π conferida); Classe-A passo interativo com pontos
  fixados, peso de desvio, métrica de highlight e salto de costura;
  feições Harris + casamento mútuo com ratio test; MVS multi-vista
  plane-sweep fotométrico (3+ vistas, confiança/fração válida);
  nesting industrial com ângulos livres declarados, kerf por
  distância poligonal exata, multi-restart determinístico, gap
  certificado e comprimento de corte; catálogo paramétrico original
  (painel/perfil-L/flange) com variantes, recusas nomeadas e BOM;
  rainflow 4 pontos + dano de Miner com S-N declarada.
- API: 67 rotas (8 novas), painéis com 60 botões, todos p/ rota real.
- Lacunas nomeadas: DWG binário (recusado por decisão), kernel NURBS
  aparado de produção (topologia/tolerância), Classe-A interativa
  renderizada de produção, MVS com seleção de vistas/oclusão e malha
  densa texturizada, nesting ótimo global industrial, catálogo
  licenciado/ecossistema, dano validado experimentalmente.

## Rodada 12 / continuação 13 (30/12/2026): auditoria DXF, costura, highlight, MVS malha, common-line, intercâmbio, validação

- `kernel_rodada12.py`: auditoria DXF ASCII (seções/camadas/unidade/
  suportado×não suportado nomeado/prontidão de conversão; DWG binário
  segue recusado); costura NURBS u=1×u=0 com gap amostrado, ângulo G1
  e tolerância sugerida; Classe-A highlight/zebra como dados SVG +
  pente de curvatura; MVS com ranking de vistas por consistência,
  fração ocluída e malha densa triangulada com cor por vértice;
  nesting common-line exato + maior remanescente retangular;
  catálogo CSV+manifesto SHA-256 com reimportação conferida; fadiga
  previsto×observado declarado (resíduo log10/fator 2, fonte
  obrigatória); BCF validação profunda (GUID/câmera/status/avisos).
- API: 75 rotas (8 novas), painéis com 68 botões, todos p/ rota real.
- Lacunas nomeadas: DWG binário (recusado), kernel aparado de
  produção/topologia, Classe-A interativa renderizada de produção,
  MVS atlas UV/descritor invariante, nesting ótimo global industrial,
  catálogo licenciado/ecossistema, dano validado experimentalmente,
  BCF certificado.

## Rodada 13 / continuação 14 (30/12/2026): blocos DXF, atlas UV, diff, IDS, casca, arrasto, branch-and-bound, dano

- `kernel_rodada13.py`: expansão INSERT escala/rotação/aninhado;
  atlas UV MVS cartas/prateleiras/distorção; diff de catálogo com
  compatibilidade; requisitos tipo IDS; casca NURBS multi-retalho
  costurada/Euler; Classe-A arrasto + fairing restrito; nesting
  branch-and-bound certificado; dano previsto×observado declarado.
- API: 83 rotas, painéis com 76 botões, todos p/ rota real.

## Rodada 14 / continuação 15 (30/12/2026): DXF avançado, UV harmônico, licença, intervalos, SSI, render, defeitos, Weibull

- `kernel_rodada14.py`: ARC/ELLIPSE/SPLINE/HATCH/MINSERT/ATTRIB
  (DWG binário segue recusado); parametrização harmônica UV
  cotangente com distorção medida; gate de licença/proveniência de
  catálogo com recusa nomeada; clash certificado por intervalos de
  incerteza; SSI plano×NURBS marching squares + Newton; Classe-A
  renderizada SVG painter/Lambert/zebra; nesting com defeitos de
  chapa/grão travado/kerf multi-chapa; Weibull MLE com censura.
- API: 91 rotas, painéis com 84 botões, todos p/ rota real.
- Lacunas nomeadas: DWG binário (recusado), kernel B-rep aparado de
  produção/SSI geral, Classe-A interativa GPU, atlas de produção,
  nesting ótimo global industrial, catálogo licenciado/ecossistema,
  dano/fadiga validado experimentalmente.
