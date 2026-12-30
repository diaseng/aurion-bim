# Reversa limpa — continuação 8 (30/12/2026, autonomia total)

**Limites respeitados:** branch `feat/reversa-avancado-30dez` sem merge,
deploy LetsCloud/Tailscale intocado, lançamento não contaminado (nada
publicado/enviado/gasto), Kaggle/treino intocado, clean-room só
conceitos públicos clássicos (bound interno de face aparada IFC4 e
área paramétrica, RANSAC/bundle adjustment de livro-texto, retângulos
máximos livres + limite inferior por área, ply discount sobre CLT),
sem copiar código/asset/UI de Autodesk/CATIA/SolidWorks/Alias/
InfraWorks. Skills: programacao-desenvolvimento → ux-ui-produto →
no-ai-slop.

## Feito (prova)

### `reversa/kernel_rodada8.py` (novo, 1.008 linhas, stdlib)
- **Retalho curvo aparado com furos IFC4** (fecha "furo em retalho
  curvo" da rodada 7 no recorte retangular em parâmetros):
  `IfcAdvancedFace` sobre `IfcCylindricalSurface`/
  `IfcSphericalSurface` com 1 `IfcFaceOuterBound` + N `IfcFaceBound`
  (≤16) em orientação oposta, arestas reais sobre a superfície, área
  **exata** externo − furos (R·Δθ·Δz; R²·Δθ·(sinφ1−sinφ0))
  recomputada na releitura do STEP, com furos revalidados
  estritamente dentro do externo e disjuntos entre si a partir dos
  parâmetros lidos, extremidades sobre a superfície (<1e-9 m nas
  provas). Provas: cilindro R=0,5 90°×2 com furo 30°×0,5 →
  π/2 − 0,5·(π/6)·0,5; esfera R=2 com 2 furos; eixo girado; 5 recusas
  nomeadas (sem furo, furo fora/tocando borda, furos sobrepostos,
  seam 360°). Declarado: bound arbitrário, seam, B-spline aparada e
  casca mista plano+curvo seguem fora.
- **SfM: RANSAC + bundle adjustment completo** (rodada 4 era só F +
  triangulação + refinamento de estrutura): RANSAC determinístico
  sobre F de 8 pontos com distância de Sampson e refit nos inliers —
  prova com 3 outliers plantados em 30 correspondências rejeita
  exatamente os 3. Bundle adjustment poses+estrutura por
  Levenberg-Marquardt próprio (Jacobiano numérico esparso por
  observação, intrínsecos declarados fixos, câmera 1 fixa como
  gauge, escala ancorada na base inicial + trena opcional pós-BA,
  priors declarados opcionais de ponto/câmera, recorte ≤400
  parâmetros): prova 3 câmeras/20 pontos com ruído — RMS de
  reprojeção 4,35 → 0,096 px e erro médio dos pontos 2,83 → 1,37 cm
  com trena no par mais distante; sem ruído, recuperação exata
  (RMS ~2e-14 px). Achado honesto registrado: BA puro sobreajusta
  ruído em profundidade com geometria fraca — priors declarados
  entram como opção, não como padrão escondido. Fora: detecção/
  casamento de feições, calibração, distorção, SfM denso.
- **Nesting em escala com gap certificado** (antes: irregular 1
  chapa, multi-start pequeno, exato só retângulos pequenos):
  retângulos em múltiplas chapas por retângulos máximos livres,
  multi-estratégia determinística (ordenações × critérios de encaixe
  + embaralhamentos com semente), qty, fibra por peça
  (`rotatable=False`), folga, validação peça a peça de
  não-sobreposição/dentro da chapa e **certificado de gap** contra o
  limite inferior por área (ótimo só afirmado se chapas == limite).
  Prova: 240 peças aleatórias determinísticas em chapa 2,44×1,22 com
  folga 3 mm → 35 chapas vs limite inferior 33 (gap 2), utilização
  93,1%, ~0,5 s; ladrilhamento perfeito prova ótimo; recusas de peça
  maior que a chapa, fibra sem rotação e recorte >2.000 peças.
  Declarado: retângulos — poligonal ótimo em escala segue lacuna.
- **Dano progressivo de laminado** (antes: ABD + índice de falha
  estático): ply discount por modo (fibra/matriz/cisalhamento,
  máxima tensão) com fatores de degradação e resistências declarados
  com **fonte obrigatória**, redistribuição via ABD a cada evento,
  cascatas no mesmo fator registradas, curva fator × Ex efetivo, do
  FPF ao colapso de rigidez declarado (Ex ≤10% do inicial, critério
  parametrizável). Correção conceitual achada pela prova: "última
  fibra de todas as camadas" não fecha em cross-ply sob Nx (fibra da
  camada 90° não falha) — LPF virou colapso de rigidez declarado.
  Provas: [0/90]s sob Nx FPF 3,29 (matriz 90°, cascata da gêmea) →
  colapso 7,56, Ex 65,4 → 3,8 GPa, Ex inicial confere com o ABD da
  profundidade; [±45]s cisalhamento primeiro em 1,40 exato; recusas
  sem fonte/fator inválido/carga nula. Fora: delaminação
  interlaminar (modelo 3D/coesivo + ensaio), fadiga, impacto,
  validação experimental.

### Fiação (44 rotas, 37 botões)
4 rotas POST novas executando código real: Harpya
`superficie-furo-ifc`, `nesting-escala`, `dano-laminado`; Aurion
`sfm-bundle` (RANSAC e/ou bundle). Painéis ganharam 4 cartões (37
botões), payloads de exemplo exercitados (todos 200). Erros nomeados
mantidos (400 sem fonte, 405). Contagens nos testes das continuações
2, 4, 5, 6 e 7 atualizadas (40→44, 33→37).

### Testes
- **143/143 OK** (128 anteriores + 15 novos em
  `test_continuacao8.py`), ~67 s. Novos: furo cilindro/esfera 2
  furos/eixo girado/5 recusas, RANSAC outliers exatos, bundle
  RMS+erro+priors/recusas, nesting 240 peças gap/ótimo provado/
  fibra/recusas, dano cross-ply/angle-ply/recusas, fiação 44/37 e
  erros.

## Push sem merge (lido de volta)

Método das rodadas anteriores (snapshot `push-files`, pasta nova
`reversa-rodada8-30dez/`, nenhum arquivo existente tocado, sem
merge/PR), mesma branch `feat/reversa-avancado-30dez` nos três repos
`diaseng` (heads conferidos antes e iguais aos commits da continuação
7: aurion `689d407b…`, harpya `2407f3ad…`, themis `a85100c3…`);
deploy LetsCloud/Tailscale não tocado.

| Repo | Commit | Leitura de volta |
|---|---|---|
| `diaseng/aurion-bim` | _a preencher_ | _a preencher_ |
| `diaseng/harpya` | _a preencher_ | _a preencher_ |
| `diaseng/themis-ai` (Verilastro) | _a preencher_ | _a preencher_ |

Pacotes locais em `~/workspace/reversa-push8-30dez/`. (A cópia do
relatório dentro do push é anterior aos SHAs; este arquivo local é o
vigente.)

## % honesto

| Leitura | Antes | Agora | Base |
|---|---|---|---|
| Profundidade vs escopo completo dos sprints | ~59–64% | **~62–67%** | furo em retalho curvo, RANSAC+bundle completo, nesting em escala com gap certificado e dano progressivo fecham quatro lacunas nomeadas da rodada 7 no recorte declarado; B-rep aparado geral, DWG, feições/calibração SfM, Classe-A, nesting poligonal ótimo, delaminação, solver validado, catálogo e dado real seguem fora |
| Merge interno | adaptadores 40 rotas/33 botões; nativo 0% | **adaptadores 44 rotas/37 botões provados; merge nativo 0%** | por decisão do usuário, reversa só entra nos produtos depois dos primeiros clientes/lançado |
| Paridade de ecossistema | — | **não mudou** | biblioteca/solver/PLM/rede = lacuna externa |
| Aurion ~99,68% / Harpya ~99,76% / Verilastro ~73,5% internos | — | **sem alteração** | reversa em branch não altera deploy nem maturidade de produto |

## Concorrentes à frente (leituras dez/2026 do inventário — reconfirmar antes de uso comercial)

AEC Collection US$ 3.675/ano · PDMC US$ 3.375 · M&E US$ 2.790 ·
InfraWorks US$ 2.155 · Fusion US$ 680 · CATIA a partir de US$ 7.229 ·
SolidWorks US$ 2.820–4.716 · Alias ⚠ divergente, não usar sem
reconfirmar. Autodesk/CATIA/SolidWorks seguem à frente em kernel
B-rep analítico aparado geral (bound arbitrário, seam, casca mista com
tolerância de costura — aqui retalho retangular em parâmetros com
furos retangulares), Classe-A, fotogrametria completa de produto
(feições/calibração/denso — aqui RANSAC+bundle sobre correspondências
declaradas), nesting industrial poligonal otimizado (aqui retangular
com gap certificado), dano/delaminação validado experimentalmente
(aqui ply discount declarado), catálogo licenciado, ecossistema e
base instalada. O avanço é núcleo clean-room exato/declarado onde há
forma fechada ou critério explícito — não paridade. Gargalo
competitivo real inalterado: prova externa (RT, fabricante, produção
TLS/domínio, primeiro cliente até 27/01/2027).

## Lacunas nomeadas / próximo passo

1. **DWG binário proprietário: não implementado** (por decisão).
   **B-rep aparado geral: lacuna** (bound arbitrário/seam/B-spline
   aparada/casca mista plano+curvo/tolerância de costura,
   auto-interseção de casca, dois não convexos gerais).
2. Feições/calibração/SfM denso, nesting poligonal ótimo em escala,
   Classe-A/SubD→NURBS aparado, delaminação/fadiga de laminado:
   lacunas.
3. Merge das branches `feat/reversa-*` nos produtos: só depois dos
   primeiros clientes/lançado, por decisão do usuário — deploy atual
   intocado.
4. Nada disto substitui produção, RT/fabricante e primeiro cliente.
