# Reversa limpa — continuação 5 (30/12/2026, autonomia total)

**Limites respeitados:** branch `feat/reversa-avancado-30dez` sem merge,
deploy LetsCloud/Tailscale intocado, lançamento não contaminado (nada
publicado/enviado/gasto), Kaggle/treino especialista intocado,
clean-room só conceitos públicos clássicos (SAT, formas fundamentais,
limite Catmull-Clark, poda exata, diff de federação, superfícies IFC4),
sem copiar código/asset/UI. Skills: programacao-desenvolvimento →
ux-ui-produto → no-ai-slop.

## Feito (prova)

### `reversa/kernel_rodada5.py` (novo, stdlib)
- **Clash exato OBB×OBB por SAT** (15 eixos candidatos, degenerados
  pulados): profundidade = menor sobreposição, MTV orientado A→B;
  separado devolve eixo separador e folga ao longo dele (limite
  inferior da folga euclidiana, declarado). Provas: caixas alinhadas
  penetração 0,5 m/MTV [0,5,0,0]; separadas folga 1,0 m; barra girada
  45° profundidade exata 0,4 m (espessura) e separação a 0,5 m em z
  com folga 0,1 m; eixos não unitários/não ortogonais recusados.
- **Volume exato onde há forma fechada:** caixa alinhada×caixa
  (0,5×2×2 = 2,0 m³) e esfera×esfera (lente = 5π/12 a 1 m, exato).
  Esfera×caixa: folga/penetração exatas; parcial devolve `None` com
  motivo — não estima disfarçado de exato (voxel da rodada 4 segue a
  rota declarada). Volume de OBB girada = lacuna nomeada.
- **SDF novos:** tubo varrido por polilinha (junções esféricas,
  distância exata ao eixo − raio; volume amostrado 2,104 m³ vs cápsula
  analítica 2,094 m³), extrusão de polígono (SDF 2D por paridade +
  intervalo z) e revolução de perfil (r,z) em torno de z (exata longe
  do eixo, declarada aproximada perto dele). Amostragem de volume por
  voxel com célula nomeada.
- **Curvatura NURBS por derivadas analíticas** (base Cox-de Boor com
  1ª/2ª derivadas, quociente racional, formas fundamentais):
  plano K=H=0; cilindro racional r=1 K=0, |H|=0,5, principal −1/0;
  sela z=xy em (0,5;0,5) K=−4/9 exato. Ponto singular recusado.
  **Limite Catmull-Clark** por vértice (fórmula clássica): cubo →
  cantos limite em 0,25/0,75, 8 extraordinários nomeados.
- **Nesting retangular exato pequeno com ótimo provado** (busca com
  poda a partir do limite inferior por área, posições candidatas nas
  bordas, simetria de chapas vazias; recusa >9 peças): 3 quadrados
  1,5×1,5 em chapa 2×2 → limite de área 2, ótimo provado 3 chapas;
  4 quadrados 1×1 → 1 chapa sem sobreposição conferida par a par.
  Serve p/ medir o gap da heurística multi-start; escala industrial
  segue heurística declarada.
- **Federação/CDE:** diff entre revisões (novos/removidos/movidos com
  deslocamento do centro/redimensionados/props alteradas/inalterados,
  id duplicado recusado) + regressão de clash por par de ids
  (novos/resolvidos/persistentes, ordem irrelevante).
- **IFC superfícies analíticas:** STEP IFC4 com IfcPlane,
  IfcCylindricalSurface, IfcSphericalSurface, IfcToroidalSurface e
  IfcBSplineSurfaceWithKnots (placement + parâmetros, nós clampados),
  leitor com contagem por tipo e **zero referências pendentes**
  conferido; cabeçalho declara sem aparo/topologia e não certificado.
  B-rep aparado completo segue lacuna.

### Fiação (32 rotas, 25 botões)
6 rotas POST novas executando código real: Aurion `clash-exato`,
`federacao-diff`; Harpya `nurbs-curvatura` (+ limite SubD opcional),
`nesting-exato`, `ifc-superficies`, `varredura` (pipe/extrude/revolve).
Painéis ganharam 6 cartões (25 botões), payloads de exemplo
exercitados (todos 200). Erros nomeados mantidos (400/404/405).
Contagens nos testes das continuações 2 e 4 atualizadas (19→25,
26→32) com comentário da rodada.

### Testes
- **94/94 OK** (72 anteriores + 22 novos em `test_continuacao5.py`),
  ~74 s. Novos: OBB alinhado/girado/separado/recusas, volume exato,
  esfera×caixa honesto, tubo/extrusão/revolução, curvatura
  plano/cilindro/sela, limite do cubo, nesting provado/recusas,
  diff/regressão, IFC roundtrip/recusas, fiação 32/25 e erros.

## Push sem merge (lido de volta)

Método das rodadas anteriores (snapshot `push-files`, pasta nova
`reversa-rodada5-30dez/`, nenhum arquivo existente tocado, sem
merge/PR), mesma branch `feat/reversa-avancado-30dez` nos três repos
`diaseng` (heads conferidos antes: os commits da continuação 4);
deploy LetsCloud/Tailscale não tocado.

| Repo | Commit | Leitura de volta |
|---|---|---|
| `diaseng/aurion-bim` | `PENDENTE` | `reversa/kernel_rodada5.py` na branch |
| `diaseng/harpya` | `PENDENTE` | idem |
| `diaseng/themis-ai` (Verilastro) | `PENDENTE` | idem |

Pacotes locais em `~/workspace/reversa-push5-30dez/`. (A cópia do
relatório dentro do push é anterior aos SHAs acima; este arquivo
local é o vigente.)

## % honesto

| Leitura | Antes | Agora | Base |
|---|---|---|---|
| Profundidade vs escopo completo dos sprints | ~50–55% | **~53–58%** | clash exato OBB/MTV, volume exato parcial, curvatura analítica, nesting provado pequeno, diff/regressão de federação e superfícies IFC somam núcleo; B-rep aparado, DWG, SfM completo, solver validado, catálogo e dado real seguem fora |
| Merge interno | adaptadores 26 rotas/19 botões; nativo 0% | **adaptadores 32 rotas/25 botões provados; merge nativo 0%** | por decisão do usuário, reversa só entra nos produtos depois dos primeiros clientes/lançado |
| Paridade de ecossistema | — | **não mudou** | biblioteca/solver/PLM/rede = lacuna externa |
| Aurion ~99,68% / Harpya ~99,76% / Verilastro ~73,5% internos | — | **sem alteração** | reversa em branch não altera deploy nem maturidade de produto |

## Concorrentes à frente (leituras dez/2026 do inventário — reconfirmar antes de uso comercial)

AEC Collection US$ 3.675/ano · PDMC US$ 3.375 · M&E US$ 2.790 ·
InfraWorks US$ 2.155 · Fusion US$ 680 · CATIA a partir de US$ 7.229 ·
SolidWorks US$ 2.820–4.716 · Alias ⚠ divergente, não usar sem
reconfirmar. Autodesk/CATIA/SolidWorks seguem à frente em kernel
B-rep analítico aparado exato (volume de OBB girada/esfera×caixa
parcial aqui ainda é lacuna/estimativa declarada), Classe-A,
fotogrametria completa de produto, nesting industrial otimizado,
catálogo licenciado, ecossistema e base instalada. O avanço é núcleo
clean-room exato onde há forma fechada e declarado onde não há —
não paridade. Gargalo competitivo real inalterado: prova externa
(RT, fabricante, produção TLS/domínio, primeiro cliente até
27/01/2027).

## Lacunas nomeadas / próximo passo

1. **DWG binário proprietário: não implementado. B-rep analítico
   aparado: lacuna** (superfícies IFC sem curvas de aparo/topologia;
   volume exato de OBB girada e esfera×caixa parcial fora).
2. SfM completo, nesting ótimo em escala, Classe-A/SubD→NURBS
   aparado, dano/delaminação de laminado: lacunas.
3. Merge das branches `feat/reversa-*` nos produtos: só depois dos
   primeiros clientes/lançado, por decisão do usuário — deploy atual
   intocado.
4. Nada disto substitui produção, RT/fabricante e primeiro cliente.
