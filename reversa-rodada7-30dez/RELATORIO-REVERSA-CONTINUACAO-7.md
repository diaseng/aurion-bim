# Reversa limpa — continuação 7 (30/12/2026, autonomia total)

**Limites respeitados:** branch `feat/reversa-avancado-30dez` sem merge,
deploy LetsCloud/Tailscale intocado, lançamento não contaminado (nada
publicado/enviado/gasto), Kaggle/treino intocado, clean-room só
conceitos públicos clássicos (topologia de casca do IFC4, Euler
V−E+F=2−2g, divergência, área paramétrica cilíndrica/esférica, ear
clipping, inclusão-exclusão), sem copiar código/asset/UI de
Autodesk/CATIA/SolidWorks/Alias/InfraWorks. Skills:
programacao-desenvolvimento → ux-ui-produto → no-ai-slop.

## Feito (prova)

### `reversa/kernel_rodada7.py` (novo, 712 linhas, stdlib)
- **Casca fechada de faces planares IFC4 costurada** (fecha "casca
  fechada e costura" da rodada 6): `IfcAdvancedBrep` +
  `IfcClosedShell` de `IfcAdvancedFace`/`IfcPlane`, com vértices e
  arestas **compartilhados** entre faces vizinhas — cada aresta é uma
  única `IfcEdgeCurve` usada 2× em sentidos opostos. Valida antes de
  escrever e revalida do zero na releitura do STEP: manifold orientada
  (aresta dirigida 1× + reversa 1×), faces planares simples, casca
  conexa, Euler χ=V−E+F e gênero g=(2−χ)/2, volume assinado > 0 por
  divergência, zero refs pendentes. Provas: cubo V8/E12/F6, χ=2, g=0,
  volume 1, área 6; prisma em L não convexo V12/E18/F8, volume 3,
  centroide 5/6; **anel gênero 1** V16/E32/F16, χ=0, volume 8;
  6 recusas nomeadas (aberta, face virada, invertida, não planar,
  vértice duplicado, desconexa). Declarado: auto-interseção entre
  faces não detectada; face curva/furo dentro da casca fora.
- **Superfície curva aparada IFC4** (primeiro aparo curvo; rodada 6 era
  só planar): retalho retangular em parâmetros (θ,z) de
  `IfcCylindricalSurface` e (θ,φ) de `IfcSphericalSurface`, bound de
  4 arestas reais sobre a superfície (arcos `IfcTrimmedCurve`/
  `IfcCircle` + geratrizes `IfcLine` no cilindro; latitude/meridiano
  na esfera), **área exata fechada** R·Δθ·Δz e R²·Δθ·(sinφ1−sinφ0)
  recomputada na releitura a partir dos parâmetros do STEP, com
  extremidades conferidas sobre a superfície (desvio < 1e-9 m nas
  provas). Provas: quarto de cilindro R=0,5 h=2 → π/2; faixa esférica
  R=2, Δθ=90°, φ −30°..30° → 2π; cilindro com eixo girado 190°×1,5.
  Recusas nomeadas: volta completa 360° (costura/seam fora), polo
  esférico incluído, θ invertido, tipo desconhecido, raio ≤ 0.
  Subconjunto declarado: sem furo no retalho, sem bound arbitrário,
  sem B-spline aparada, sem certificação.
- **Booleana não convexa exata via decomposição declarada** (fecha
  "booleanas não convexas fora" no recorte provado): prisma reto sobre
  polígono simples não convexo sem furos, triangulado por ear clipping
  (vértice sobre a diagonal bloqueia a orelha — bug achado e corrigido
  pela prova de área no entalhe do L) em prismas triangulares convexos
  de interiores disjuntos; interseção com convexo (caixa/OBB
  girada/poliedro) = soma exata das interseções da rodada 6; união e
  diferenças por inclusão-exclusão, centroides por momentos. Provas:
  L×caixa interseção 0,75 (= 1 − entalhe 0,25), união 4,25, diferenças
  2,25/1,25; contido = 3,0; disjunto união 11,0; OBB girada contendo
  = 3,0; seta base 7 × altura 2 = 14,0; recusas CW, auto-intersectante,
  z invertido, outro não convexo. Fora: dois não convexos gerais, furo
  na base.

### Fiação (40 rotas, 33 botões)
4 rotas POST novas executando código real: Aurion
`casca-fechada-ifc`, `booleana-nao-convexa`; Harpya
`superficie-aparada-ifc`, `casca-fechada-validar`. Painéis ganharam
4 cartões (33 botões), payloads de exemplo exercitados (todos 200).
Erros nomeados mantidos (400 com "seam", 404, 405). Contagens nos
testes das continuações 2, 4, 5 e 6 atualizadas (36→40, 29→33).

### Testes
- **128/128 OK** (111 anteriores + 17 novos em
  `test_continuacao7.py`), ~58 s. Novos: casca cubo/L/anel gênero 1/
  roundtrip costura/6 recusas, retalho cilindro/esfera/eixo girado/
  5 recusas, booleana L/contido/disjunto/OBB girada/seta/4 recusas,
  fiação 40/33 e erros.

## Push sem merge (lido de volta)

Método das rodadas anteriores (snapshot `push-files`, pasta nova
`reversa-rodada7-30dez/`, nenhum arquivo existente tocado, sem
merge/PR), mesma branch `feat/reversa-avancado-30dez` nos três repos
`diaseng` (heads conferidos antes e iguais aos commits da continuação
6: aurion `9a6bb1cb…`, harpya `65ed43e2…`, themis `af44b272…`);
deploy LetsCloud/Tailscale não tocado.

| Repo | Commit | Leitura de volta |
|---|---|---|
| `diaseng/aurion-bim` | _a preencher_ | _a preencher_ |
| `diaseng/harpya` | _a preencher_ | _a preencher_ |
| `diaseng/themis-ai` (Verilastro) | _a preencher_ | _a preencher_ |

Pacotes locais em `~/workspace/reversa-push7-30dez/`. (A cópia do
relatório dentro do push é anterior aos SHAs; este arquivo local é o
vigente.)

## % honesto

| Leitura | Antes | Agora | Base |
|---|---|---|---|
| Profundidade vs escopo completo dos sprints | ~56–61% | **~59–64%** | casca fechada costurada validada, primeiro aparo curvo (cilindro/esfera, retalho paramétrico) e primeira booleana não convexa exata (prisma×convexo) fecham três lacunas nomeadas da rodada 6 no recorte declarado; B-rep aparado geral, DWG, SfM completo, Classe-A, nesting em escala, dano laminado, solver validado, catálogo e dado real seguem fora |
| Merge interno | adaptadores 36 rotas/29 botões; nativo 0% | **adaptadores 40 rotas/33 botões provados; merge nativo 0%** | por decisão do usuário, reversa só entra nos produtos depois dos primeiros clientes/lançado |
| Paridade de ecossistema | — | **não mudou** | biblioteca/solver/PLM/rede = lacuna externa |
| Aurion ~99,68% / Harpya ~99,76% / Verilastro ~73,5% internos | — | **sem alteração** | reversa em branch não altera deploy nem maturidade de produto |

## Concorrentes à frente (leituras dez/2026 do inventário — reconfirmar antes de uso comercial)

AEC Collection US$ 3.675/ano · PDMC US$ 3.375 · M&E US$ 2.790 ·
InfraWorks US$ 2.155 · Fusion US$ 680 · CATIA a partir de US$ 7.229 ·
SolidWorks US$ 2.820–4.716 · Alias ⚠ divergente, não usar sem
reconfirmar. Autodesk/CATIA/SolidWorks seguem à frente em kernel
B-rep analítico aparado geral (bound arbitrário sobre superfície
curva, furo/seam, casca mista plano+curvo com tolerância de costura —
aqui casca só planar e retalho curvo retangular em parâmetros),
Classe-A, fotogrametria completa de produto, nesting industrial
otimizado, dano de laminado validado, catálogo licenciado,
ecossistema e base instalada. O avanço é núcleo clean-room exato onde
há forma fechada e declarado onde não há — não paridade. Gargalo
competitivo real inalterado: prova externa (RT, fabricante, produção
TLS/domínio, primeiro cliente até 27/01/2027).

## Lacunas nomeadas / próximo passo

1. **DWG binário proprietário: não implementado** (por decisão, não
   implementar formato proprietário). **B-rep aparado geral: lacuna**
   (casca só planar sem furo, retalho curvo só retangular em
   parâmetros sem seam/furo, sem B-spline aparada, sem tolerância de
   costura, auto-interseção de casca não detectada, booleana só
   prisma não convexo × convexo).
2. SfM completo, nesting ótimo em escala, Classe-A/SubD→NURBS
   aparado, dano/delaminação de laminado: lacunas.
3. Merge das branches `feat/reversa-*` nos produtos: só depois dos
   primeiros clientes/lançado, por decisão do usuário — deploy atual
   intocado.
4. Nada disto substitui produção, RT/fabricante e primeiro cliente.
