# Reversa limpa — continuação 3 (30/12/2026, autonomia total)

**Limites respeitados:** lançamento segurado · Verilastro 31/12 não
antecipado (status/cadeia declaram segurado, sem billing/dado
real/campanha) · treino v7/Kaggle intocado · nada publicado/enviado/
gasto · clean-room só conceitos públicos clássicos, sem copiar
código/asset/UI de Autodesk/CATIA/SolidWorks · parcial nomeado ·
DWG binário e B-rep analítico livre seguem lacuna declarada.

## Feito (prova)

### Kernel geométrico aproximado declarado (`reversa/kernel.py`, 839 linhas)
- **SDF/CSG:** primitivas analíticas (esfera, caixa com arredondamento,
  cilindro, toro, semi-espaço) e árvore união/interseção/subtração;
  isosuperfície por marching tetrahedra com vértices soldados.
  Métricas da malha: volume (divergência), área, centroide, caixa,
  Euler V−E+F, arestas abertas/não-manifold, watertight; corte por
  plano coordenado com comprimento e laços conferidos.
  Provas: esfera r=1 (res. 24) volume 4,169 vs 4,189 exato (erro
  0,47%), área 12,536 vs 12,566, Euler 2, fechada; caixa−furo
  cilíndrico volume 3,497 vs 3,497 exato, **Euler 0 (gênero 1)**,
  corte z=0 comprimento 10,496 vs 10,513 (perímetro+furo), laços
  fechados; união+interseção de esferas fecha inclusão-exclusão.
  Resolução e célula declaradas no relatório; halfspace solto e
  resolução fora de 4–64 são recusados com erro nomeado.
- **Clash sólido de malha:** BVH de caixas (broadphase) +
  triângulo×triângulo (Möller–Trumbore) + contenção por paridade de
  raio podada pela BVH + folga mínima vértice×triângulo com
  branch-and-bound. Provas: cubos sobrepostos = clash com pares
  intersectantes; cubo contido = 8/8 vértices dentro sem interseção;
  cubos separados folga exata 0,500 m; esfera CSG × caixa CSG clash,
  elemento longe sem violação de folga. Penetração volumétrica
  exata = lacuna.
- **B-spline/NURBS:** Cox-de Boor, nós clamped uniformes, pesos
  racionais; área tesselada, **desvio máximo de tesselação medido**
  contra amostragem densa 4×, curvatura média/gaussiana no centro
  (formas fundamentais, diferenças finitas), loft como rede de
  controle declarada. Provas: plano 4×4 área exata 1,0, desvio 0,
  curvatura 0; elevação central área 1,076, centro z=0,169 (aproxima
  o controle 0,3, não interpola), desvio 5,1 mm na tesselação 9×9;
  peso racional maior puxa a superfície (conferido). Aparagem/
  topologia B-rep e Classe-A = lacuna/RT.
- **IFC faceted B-rep:** `IfcFacetedBrep`/`IfcClosedShell`/
  `IfcFace`/`IfcPolyLoop` por elemento (mesh ou solid CSG amostrado),
  propriedades ligadas, leitor confere contagens e **zero
  referências pendentes**. Facetado declarado ≠ superfície analítica.
- **Nesting ângulo livre:** polígonos côncavos, ângulos candidatos
  0–165° passo 15° (ou lista declarada), bottom-left por candidatos
  de vértices, folga, várias chapas, utilização. Prova: barra
  1,8×0,2 em chapa 1,5×1,5 só entra a **45°** (0°/90° = não colocada,
  conferido); 4 peças com folga 0,02 sem sobreposição. Heurística;
  ótimo global/no-fit-polygon exato = lacuna.

### Merge interno onde seguro (adaptadores provados nos 3 produtos)
- **Aurion** (`integracao/aurion.py`): `coordenar_modelo` agora roda
  clash sólido + IFC B-rep quando o elemento traz `mesh`/`solid`,
  somando ao clash bbox/footprint→CDE→gate→viewer→IFC/DXF existente.
- **Harpya** (`integracao/harpya.py`): `avaliar_peca` inclui relatório
  do kernel (`solid` CSG ou `mesh`) e da superfície NURBS quando
  declarados na peça.
- **Verilastro** (`integracao/verilastro.py`): cadeia de integridade
  por hash encadeado (SHA-256) das mudanças + verificação;
  adulterar um registro quebra a cadeia no ponto exato (provado).
  Lançamento segue segurado — nada antecipado.
- **Honesto:** merge interno = adaptadores/rotas/painéis provados
  ponta a ponta; merge dentro do código nativo de cada produto
  (tela/API nativas, autenticação, persistência, produção) continua
  **0%** e decisão posterior — não inflar.

### Fiação (22 rotas, 15 botões)
6 rotas POST novas, todas executando código real: Aurion
`clash-solido`, `ifc-brep`; Harpya `kernel-solido` (+corte), `nurbs`,
`nesting-angulo`; Verilastro `integridade`. Painéis ganharam 6
cartões (15 botões no total), cada um com `data-rota` para rota real
e payload de exemplo exercitado no E2E. Erros nomeados mantidos
(400 campo/JSON/valor, 404, 405).

### Testes E2E
- **54/54 OK** (38 anteriores + 16 novos em `test_continuacao3.py`),
  ~17 s na base. Novos: kernel (esfera/caixa-furo/união-interseção/
  recusas), clash de malha (sobreposição/contenção/folga/CSG),
  NURBS (plano exato/elevação/pesos), IFC B-rep sem referência
  pendente, nesting diagonal, adaptadores dos 3 produtos com kernel,
  E2E painel→botão→rota→resultado de todos os 15 cartões e erros
  nomeados das rotas novas. Código novo: 839 linhas de kernel +
  ~110 de fiação/adaptadores + 228 de testes.

## Push sem merge (lido de volta)

Método das rodadas anteriores (snapshot `push-files`, pasta nova,
nenhum arquivo existente tocado, sem merge/PR), branch nova
`feat/reversa-kernel-30dez` nos três repos `diaseng` — branch e pasta
`reversa-kernel-30dez/` conferidas ausentes antes; 30 arquivos novos
cada; testes 54/54 rodados também no pacote de push:

| Repo | Commit | Leitura de volta |
|---|---|---|
| `diaseng/aurion-bim` | `17f97a2da72ac5941a45df4e4829cffd73f91733` | `reversa/kernel.py` na branch |
| `diaseng/harpya` | `dd44ea8de8c36eaaf0fb60b21cfc68a0a9abefe8` | `reversa/kernel.py` na branch |
| `diaseng/themis-ai` (Verilastro) | `bb3fad2c1bdd6e3eb2ea94ed47957c39e2fec59c` | README na branch |

Pacotes locais em `~/workspace/reversa-push3-30dez/`. A branch da
rodada 2 (`feat/reversa-fiacao-30dez`) não foi tocada.

## % honesto

| Leitura | Antes | Agora | Base |
|---|---|---|---|
| Profundidade vs escopo completo dos sprints | ~40–45% | **~47–52%** | kernel SDF/CSG amostrado, clash de malha BVH, NURBS avaliada c/ desvio, IFC facetado e nesting ângulo livre somam núcleo; B-rep analítico, DWG, solver validado, catálogo e dado real seguem fora |
| Merge interno | adaptadores provados; nativo 0% | **adaptadores+kernel 3/3 provados (22 rotas/15 botões); merge nativo 0%** | tela/API nativas + auth/persistência/produção = merge posterior |
| Paridade de ecossistema | — | **não mudou** | biblioteca/solver/PLM/rede = lacuna externa |
| Aurion ~99,68% / Harpya ~99,76% / Verilastro ~73,5% internos | — | **sem alteração declarada** | reversa em branch não vira maturidade de produto |

## Concorrentes (leituras dez/2026 do inventário — reconfirmar antes de uso comercial)

AEC Collection US$ 3.675/ano · PDMC US$ 3.375 · M&E US$ 2.790 ·
InfraWorks US$ 2.155 · Fusion US$ 680 · CATIA a partir de US$ 7.229 ·
SolidWorks US$ 2.820–4.716 · Alias ⚠ divergente, não usar sem
reconfirmar. Autodesk/CATIA/SolidWorks seguem à frente em kernel
B-rep analítico exato, catálogo licenciado, ecossistema e base
instalada; o avanço é núcleo clean-room aproximado declarado, fiado
e demonstrável — não paridade. Pilha substituída estimada
R$ 15.142–24.577/ano; Aurion fundador R$ 299/mês. Gargalo
competitivo real inalterado: prova externa (RT, fabricante, produção
TLS/domínio, primeiro cliente até 27/01/2027). Marketing interno
atualizado sem publicar (`MARKETING-INTERNO.md` item 5).

## Lacunas nomeadas / próximo passo

1. **DWG binário proprietário: não implementado** (especificação/
   licença; rota honesta DXF + perdas). **B-rep analítico livre:
   lacuna** (kernel é SDF/CSG amostrado; IFC B-rep é facetado;
   NURBS sem aparagem/topologia).
2. Merge das branches `feat/reversa-*` dentro de cada produto + auth/
   persistência/produção: decisão posterior (lançamento segurado;
   Verilastro só destrava 31/12).
3. Classe-A/SubD→NURBS aparado, dano/delaminação de laminado,
   nesting ótimo global, penetração volumétrica exata, SfM celular
   ponta a ponta: lacunas.
4. Nada disto substitui produção, RT/fabricante e primeiro cliente.
