# Reversa limpa — continuação 6 (30/12/2026, autonomia total)

**Limites respeitados:** branch `feat/reversa-avancado-30dez` sem merge,
deploy LetsCloud/Tailscale intocado, lançamento não contaminado (nada
publicado/enviado/gasto), Kaggle/treino v8 intocado, clean-room só
conceitos públicos clássicos (clipping de Sutherland–Hodgman,
divergência, antiderivada circular, Simpson adaptativo, pares de
feições, topologia de face do IFC4), sem copiar código/asset/UI de
Autodesk/CATIA/SolidWorks/Alias/InfraWorks. Skills:
programacao-desenvolvimento → ux-ui-produto → no-ai-slop.

## Feito (prova)

### `reversa/kernel_rodada6.py` (novo, 778 linhas, stdlib)
- **Volume exato de interseção convexa por clipping poliédrico**
  (fecha a lacuna "volume exato de OBB girada" da rodada 5): recorta A
  contra cada semi-espaço de B (Sutherland–Hodgman por face + tampa no
  plano de corte), mede volume/centroide/área por divergência e
  devolve a malha da interseção. Aceita OBB/box e poliedro convexo
  genérico validado (casca fechada orientada, convexidade e normais
  conferidas; aberto/não convexo/invertido recusado). Provas: caixas
  alinhadas 2,0 m³ (confere rodada 5); cubo × cubo girado 45° =
  16√2−16 ≈ 6,6274 m³ exato (prisma octogonal), centroide na origem,
  16 vértices/10 faces; OBB girada contida = volume próprio; tetraedro
  1/6 e cortado 1/6−1/48; disjunto/toque = 0 declarado.
- **Distância euclidiana exata entre convexos** (a rodada 5 só dava a
  folga ao longo do eixo separador, limite inferior): mínimo sobre
  pares de feições vértice×face e aresta×aresta, com pontos
  testemunhas nos dois sólidos. Provas: caixas na diagonal √5 m com
  testemunhas conferindo a distância; cubo girado afastado em z =
  0,5 m; sobreposto devolve 0 + volume de interseção.
- **Volume esfera×caixa parcial, OBB girada inclusa** (lacuna da
  rodada 5, que devolvia `None`): referencial local da caixa; casos
  triviais exatos (disjunto, esfera contida, caixa contida); parcial
  por Simpson adaptativo 1D com área disco×retângulo analítica
  (antiderivada circular + inclusão-exclusão de quadrantes) e
  estimativa de erro declarada — numérico, não forma fechada. Provas:
  meia esfera 2π/3, quarto π/3, oitavo π/6 (erro estimado < 1e-9);
  caixa girada 45° devolve o mesmo volume; folga exata esfera×OBB
  girada (antes recusada).
- **Face planar aparada IFC4 validada** (primeiro aparo; rodada 5 era
  superfície sem aparo): `IfcAdvancedFace` sobre `IfcPlane`, bound
  externo + furos poligonais (retas `IfcLine`) ou circulares
  (`IfcTrimmedCurve`/`IfcCircle`), loops `IfcEdgeLoop`/
  `IfcOrientedEdge`/`IfcEdgeCurve`. Valida antes de escrever:
  polígono simples, externo CCW/furo CW, furo dentro do externo sem
  cruzar borda, furos circulares sem sobreposição, ref perpendicular
  ao eixo. Leitor com parser STEP próprio resolve bounds/arestas,
  confere fechamento de loop, zero referências pendentes e área
  líquida recomputada (Newell/πr²). Provas: retângulo 2×1 com furo
  r=0,25 → 2−π·0,0625; círculo externo com furo poligonal em plano
  girado → π−0,16; 5 recusas nomeadas. Subconjunto declarado: sem
  casca/sólido, sem superfície curva aparada, sem certificação.

### Fiação (36 rotas, 29 botões)
4 rotas POST novas executando código real: Aurion `volume-convexo`
(+ distância quando vazio), `esfera-caixa`; Harpya `distancia-exata`,
`face-aparada-ifc`. Painéis ganharam 4 cartões (29 botões), payloads
de exemplo exercitados (todos 200, inclusive a suíte que executa
todos os cartões). Erros nomeados mantidos (400/404/405). Contagens
nos testes das continuações 2, 4 e 5 atualizadas (25→29, 32→36) com
comentário da rodada.

### Testes
- **111/111 OK** (94 anteriores + 17 novos em
  `test_continuacao6.py`), ~55 s. Novos: volume alinhado/girado 45°/
  contido/tetraedro/recusas, distância diagonal/girada/sobreposta,
  esfera meia/quarta/oitava/girada/triviais, face aparada roundtrip/
  plano girado/recusas, fiação 36/29 e erros.

## Push sem merge (lido de volta)

Método das rodadas anteriores (snapshot `push-files`, pasta nova
`reversa-rodada6-30dez/`, nenhum arquivo existente tocado, sem
merge/PR), mesma branch `feat/reversa-avancado-30dez` nos três repos
`diaseng` (heads conferidos antes: aurion `e4a87e4d…`, harpya
`d6fb010e…`, themis `b10ab691…` — os commits da continuação 5);
deploy LetsCloud/Tailscale não tocado.

| Repo | Commit | Leitura de volta |
|---|---|---|
| `diaseng/aurion-bim` | (preenchido na cópia local após o push) | `reversa-rodada6-30dez/reversa/kernel_rodada6.py` na branch |
| `diaseng/harpya` | idem | idem |
| `diaseng/themis-ai` (Verilastro) | idem | idem |

36 arquivos novos por repo. Pacotes locais em
`~/workspace/reversa-push6-30dez/`. (A cópia do relatório dentro do
push é anterior aos SHAs; este arquivo local é o vigente.)

## % honesto

| Leitura | Antes | Agora | Base |
|---|---|---|---|
| Profundidade vs escopo completo dos sprints | ~53–58% | **~56–61%** | volume exato convexo/OBB girada, distância exata, esfera×caixa parcial numérico declarado e primeiro aparo IFC (planar) fecham lacunas nomeadas da rodada 5; B-rep curvo aparado/casca, DWG, SfM completo, Classe-A, nesting em escala, dano laminado, solver validado, catálogo e dado real seguem fora |
| Merge interno | adaptadores 32 rotas/25 botões; nativo 0% | **adaptadores 36 rotas/29 botões provados; merge nativo 0%** | por decisão do usuário, reversa só entra nos produtos depois dos primeiros clientes/lançado |
| Paridade de ecossistema | — | **não mudou** | biblioteca/solver/PLM/rede = lacuna externa |
| Aurion ~99,68% / Harpya ~99,76% / Verilastro ~73,5% internos | — | **sem alteração** | reversa em branch não altera deploy nem maturidade de produto |

## Concorrentes à frente (leituras dez/2026 do inventário — reconfirmar antes de uso comercial)

AEC Collection US$ 3.675/ano · PDMC US$ 3.375 · M&E US$ 2.790 ·
InfraWorks US$ 2.155 · Fusion US$ 680 · CATIA a partir de US$ 7.229 ·
SolidWorks US$ 2.820–4.716 · Alias ⚠ divergente, não usar sem
reconfirmar. Autodesk/CATIA/SolidWorks seguem à frente em kernel
B-rep analítico aparado geral (superfície curva aparada, casca de
sólido com costura/tolerância — aqui só face planar e convexo),
Classe-A, fotogrametria completa de produto, nesting industrial
otimizado, dano de laminado validado, catálogo licenciado,
ecossistema e base instalada. O avanço é núcleo clean-room exato onde
há forma fechada e declarado onde não há — não paridade. Gargalo
competitivo real inalterado: prova externa (RT, fabricante, produção
TLS/domínio, primeiro cliente até 27/01/2027).

## Lacunas nomeadas / próximo passo

1. **DWG binário proprietário: não implementado** (por decisão, não
   implementar formato proprietário). **B-rep aparado geral: lacuna**
   (só face planar aparada e interseção convexa; superfície
   B-spline/cilíndrica aparada, casca fechada e booleanas não
   convexas fora).
2. SfM completo, nesting ótimo em escala, Classe-A/SubD→NURBS
   aparado, dano/delaminação de laminado: lacunas.
3. Merge das branches `feat/reversa-*` nos produtos: só depois dos
   primeiros clientes/lançado, por decisão do usuário — deploy atual
   intocado.
4. Nada disto substitui produção, RT/fabricante e primeiro cliente.
