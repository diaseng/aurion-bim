# Reversa limpa — continuação 4 (30/12/2026, autonomia total)

**Limites respeitados (confirmação do usuário):** reversas/idiomas NÃO
alteram os softwares deployados — só depois dos primeiros clientes/
lançado · branch sem merge, deploy LetsCloud/Tailscale intocado ·
lançamento nacional não contaminado (nada publicado/enviado/gasto) ·
treino especialista v7/Kaggle intocado · clean-room só conceitos
públicos clássicos, sem copiar código/asset/UI de terceiros · parcial
e estimativa sempre declarados.

## Feito (prova)

### `reversa/kernel_avancado.py` (594 linhas, stdlib)
- **Penetração volumétrica estimada declarada:** centros de voxel
  dentro de ambos os elementos (SDF p/ sólido CSG, paridade de raio
  p/ malha) em duas resoluções, com célula, contagem, diferença entre
  resoluções e profundidade de penetração amostrada (máximo de
  min(−dA,−dB), limite inferior amostrado). Provas contra analítico:
  cubos com sobreposição de 0,5 m → volume 0,500 m³, profundidade
  amostrada 0,238 m (verdadeira 0,25); esferas r=1 a 1 m → 1,304 m³
  vs 5π/12 = 1,309 exato (erro 0,35%), diferença entre resoluções
  0,013 m³ declarada, profundidade 0,478 (verdadeira 0,5); caixas
  disjuntas → zero exato nomeado; malha × sólido ≈ 0,5 m³.
  **Volume/depth exatos de B-rep seguem lacuna.**
- **Nesting multi-start determinístico:** ordenações por área/
  perímetro/maior dimensão/área crescente + embaralhamentos com
  semente declarada (16 tentativas no padrão), objetivo lexicográfico
  (não colocadas → chapas → bbox da última), **ângulos permitidos por
  peça (direção de fibra)** e maior retalho retangular vazio da última
  chapa (candidatos de bordas, conservador p/ côncava, declarado).
  Provas: barra 1,8×0,2 em 1,5×1,5 entra a 45°; com fibra [0°,90°]
  vira não colocada (respeita a restrição); mesma semente → mesmo
  resultado; multi-start nunca pior que a ordenação única da
  continuação 3 no caso de teste. Ótimo global = lacuna.
- **SfM parcial:** matriz fundamental de 8 pontos normalizada
  (Hartley) com posto 2 forçado (Jacobi próprio), erro de Sampson;
  triangulação DLT com erro de reprojeção e quiralidade;
  refinamento Gauss-Newton **só de estrutura** (câmeras fixas);
  escala por referência de trena declarada. Provas em cena sintética
  declarada (30 pontos, câmeras conhecidas): Sampson máx ~1e-12 px,
  reprojeção RMS ~1e-13 px, 30/30 à frente, escala recuperada 1,0 e
  erro 3D < 1e-6 m; com ruído σ=0,5 px, Sampson médio 0,25 px e
  refinamento não piora o RMS. **Lacunas nomeadas:** detecção/
  casamento de feições, calibração/pose estimadas, bundle completo,
  cena planar degenerada, escala absoluta sem trena — não é
  fotogrametria ponta a ponta (celular/Colab segue a rota de campo).
- **B-rep facetado — validar/reparar:** diagnóstico (degeneradas,
  duplicadas, arestas abertas/não-manifold, orientação inconsistente
  por aresta dirigida repetida, componentes, Euler/gênero estimado,
  volume sinalizado) e reparo declarado (soldagem por tolerância,
  remoção de degeneradas/duplicadas, orientação consistente por BFS,
  inversão de casca virada p/ dentro, laços de borda e fechamento em
  leque pelo centroide só quando pedido — face nova declarada, pode
  não ser plana; sem pedido, buraco continua aberto, não inventa).
  Provas: cubo válido gênero 0 volume 1,0; face virada detectada
  (4 arestas inconsistentes) e reparada com 1 flip; cubo sem uma
  face → laço de borda de 4, fechado em leque volta a watertight
  volume 1,0; vértice duplicado soldado + duplicada/degenerada
  removidas; casca invertida corrigida. Superfície analítica segue
  lacuna.

### Fiação (26 rotas, 19 botões)
4 rotas POST novas executando código real: Aurion `penetracao`,
`sfm-parcial`; Harpya `nesting-multistart`, `casca-facetada`.
Painéis ganharam 4 cartões (19 botões), payloads de exemplo
exercitados no E2E (SfM de exemplo é cena sintética declarada com
trena de 2,0 m). Erros nomeados mantidos (400/404/405).

### Testes
- **72/72 OK** (54 anteriores + 18 novos em `test_continuacao4.py`),
  ~51 s. Novos: penetração (cubos/esferas analítico/disjuntos/
  malha×sólido/recusas), nesting (diagonal/fibra/determinismo/
  não-piora), SfM (exato/ruído/recusas), casca (válida/virada/
  buraco/soldagem/invertida), fiação 26/19 e erros nomeados.
  Contagem de botões do teste da continuação 2 atualizada 15→19.

## Push sem merge (lido de volta)

Método das rodadas anteriores (snapshot `push-files`, pasta nova
`reversa-avancado-30dez/`, nenhum arquivo existente tocado, sem
merge/PR), branch nova `feat/reversa-avancado-30dez` nos três repos
`diaseng`; branches das rodadas anteriores não tocadas; deploy
LetsCloud/Tailscale não tocado.

| Repo | Commit | Leitura de volta |
|---|---|---|
| `diaseng/aurion-bim` | TBD | TBD |
| `diaseng/harpya` | TBD | TBD |
| `diaseng/themis-ai` (Verilastro) | TBD | TBD |

Pacotes locais em `~/workspace/reversa-push4-30dez/`.

## % honesto

| Leitura | Antes | Agora | Base |
|---|---|---|---|
| Profundidade vs escopo completo dos sprints | ~47–52% | **~50–55%** | penetração estimada c/ erro declarado, nesting multi-start c/ fibra, SfM parcial provado em sintético e reparo de casca somam núcleo; B-rep analítico, DWG, SfM completo, solver validado, catálogo e dado real seguem fora |
| Merge interno | adaptadores provados; nativo 0% | **adaptadores 26 rotas/19 botões provados; merge nativo 0%** | por decisão do usuário, reversa só entra nos produtos depois dos primeiros clientes/lançado |
| Paridade de ecossistema | — | **não mudou** | biblioteca/solver/PLM/rede = lacuna externa |
| Aurion ~99,68% / Harpya ~99,76% / Verilastro ~73,5% internos | — | **sem alteração** | reversa em branch não altera deploy nem maturidade de produto |

## Concorrentes à frente (leituras dez/2026 do inventário — reconfirmar antes de uso comercial)

AEC Collection US$ 3.675/ano · PDMC US$ 3.375 · M&E US$ 2.790 ·
InfraWorks US$ 2.155 · Fusion US$ 680 · CATIA a partir de US$ 7.229 ·
SolidWorks US$ 2.820–4.716 · Alias ⚠ divergente, não usar sem
reconfirmar. Autodesk/CATIA/SolidWorks seguem à frente em kernel
B-rep analítico exato (penetração exata, não estimada), fotogrametria
completa de produto, nesting industrial otimizado, catálogo
licenciado, ecossistema e base instalada. O avanço é núcleo
clean-room aproximado declarado, fiado e demonstrável — não
paridade. Gargalo competitivo real inalterado: prova externa (RT,
fabricante, produção TLS/domínio, primeiro cliente até 27/01/2027).

## Lacunas nomeadas / próximo passo

1. **DWG binário proprietário: não implementado. B-rep analítico
   livre: lacuna** (kernel SDF/CSG amostrado; IFC facetado; NURBS sem
   aparagem/topologia; penetração é estimativa voxel declarada).
2. SfM completo (feições, pose/calibração, bundle completo, campo no
   celular), nesting ótimo global, Classe-A/SubD→NURBS aparado,
   dano/delaminação de laminado: lacunas.
3. Merge das branches `feat/reversa-*` nos produtos: só depois dos
   primeiros clientes/lançado, por decisão do usuário — deploy atual
   intocado.
4. Nada disto substitui produção, RT/fabricante e primeiro cliente.
