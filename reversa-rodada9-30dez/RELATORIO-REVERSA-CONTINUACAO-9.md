# Reversa limpa — continuação 9 (30/12/2026, autonomia total)

**Limites respeitados:** branch `feat/reversa-avancado-30dez` sem merge,
deploy LetsCloud/Tailscale intocado, lançamento segurado (nada
publicado/enviado/gasto), Kaggle v10 intocado, clean-room só conceitos
públicos clássicos (Green/área paramétrica, formas fundamentais,
DXF ASCII documentado, DLT/Brown, SAT/bottom-left, Benzeggagh-Kenane,
BVH AABB), sem copiar código/asset/UI de
Autodesk/CATIA/SolidWorks/Alias/InfraWorks. Skills:
programacao-desenvolvimento → ux-ui-produto → no-ai-slop.

## Feito (prova)

### `reversa/kernel_rodada9.py` (novo, 935 linhas, stdlib)
- **B-rep aparado geral no recorte paramétrico** (fecha "bound
  arbitrário" da rodada 8): bound poligonal qualquer em (θ,z)/(θ,φ)
  sobre cilindro/esfera, furos poligonais CW ≤16, área **exata** por
  integral de linha (Green; esfera −R²∮sinφ dθ), validação de bound
  simples/furo estritamente dentro/disjunto, IFC4 `IfcAdvancedFace`
  com `IfcPcurve` paramétrica por aresta e releitura que recomputa
  área e confere vértices 3D sobre a superfície (<1e-9 m). Provas:
  triângulo cilíndrico com furo triangular = π/2 − ½·rad(20°)·0,4;
  pentágono esférico confere com integração numérica independente;
  4 recusas (auto-intersectante, seam 360°, furo fora, polo).
  Fora: seam, B-spline aparada, casca mista plano+curvo, costura.
- **Classe-A (análise)**: Bézier bicúbico, curvaturas principais via
  formas fundamentais, energia de fairness ∫(κ1²+κ2²)dA, isófotas
  n·l amostradas, continuidade G0/G1/G2 na aresta comum com limiares
  declarados. Provas: dois planos G2 exato/fairness 0/área 1; plano
  inclinado quebra G1 (>40°) detectada; bump fairness>0. Fora:
  fairing interativo/highlight de produção.
- **DXF ASCII + assinatura DWG**: parser do formato documentado
  (HEADER $ACADVER, LINE/CIRCLE/ARC/LWPOLYLINE/TEXT/POINT/INSERT),
  comprimento total, área fechada, bbox, textos. DWG binário: só
  assinatura pública AC10xx → versão, parse recusado nomeado.
  Prova: linha 3-4-5 + círculo r1 + polilinha 2×1 → 5+2π+6, área 2.
- **SfM calibração**: DLT homogêneo (iteração inversa própria) +
  RQ por Gram-Schmidt → K/R/centro; distorção Brown k1/k2/p1/p2
  inversa iterativa. Provas: câmera girada 10°/transladada recupera
  focal 900/850, principal 300/200, centro (0,5;0,2;0), RMS <1e-5 px;
  inverso de distorção recupera ponto exato. Fora: feições, denso.
  (Achados corrigidos pela prova: gauge p34=1 inválido com centro na
  origem; sinal da integral esférica; contenção de furo ≠ disjunção.)
- **Nesting poligonal convexo em escala**: rotações declaradas,
  bottom-left sobre candidatos de contato, offset de folga, validação
  SAT par a par, multi-chapa, gap certificado vs limite por área.
  Provas: 8 triângulos em 2×2 utilização 100% ótimo provado; 60
  hexágonos folga 2 mm → 5 chapas vs limite 3 (gap 2), utilização
  51,96%. Fora: não convexo/NFP ótimo industrial.
- **Delaminação Benzeggagh-Kenane**: Gc misto declarado com fonte
  obrigatória, fator crítico √(Gc/G), G por complacência
  P²/(2b)·dC/da e curva de crescimento. Provas: limites puros exatos
  (200/800), misto 50% = 200+600·0,5^1,5, G complacência = 0,012.
  Fora: coesivo 3D, fadiga, validação experimental.
- **Clash BVH + CDE/IFC**: BVH AABB federado, folga exata entre
  caixas, issues estilo BCF (GUID determinístico, viewpoint), máquina
  CDE WIP/SHARED/PUBLISHED/ARCHIVED com gate de publicação. Prova:
  302 elementos, resultado idêntico à força bruta, candidatos <1/5
  dos pares; gate bloqueia publicar com clash; transição inválida
  nomeada. Fora: BCF zip/XML completo, certificação ISO 19650.

### Fiação (51 rotas, 44 botões)
7 rotas POST novas executando código real: Aurion
`brep-aparado-geral`, `dxf-leitura`, `sfm-calibracao`,
`clash-bvh-cde`; Harpya `classe-a`, `nesting-poligonal`,
`delaminacao`. Painéis ganharam 7 cartões (44 botões), payloads de
exemplo exercitados (todos 200). Contagens antigas atualizadas
(44→51, 37→44).

### Testes
- **161/161 OK** (143 anteriores + 18 novos em
  `test_continuacao9.py`), ~80 s.

## Push sem merge
Método das rodadas anteriores (snapshot `push-files`, pasta nova
`reversa-rodada9-30dez/`, nenhum arquivo existente tocado, sem
merge/PR), mesma branch `feat/reversa-avancado-30dez` nos três repos
`diaseng` (heads antes = rodada 8: aurion `3ebea1ab…`, harpya
`ceaf4ccb…`, themis `4d5df1b8…`). SHAs finais na seção local
`secao-reversa-10.md` (esta cópia é anterior aos SHAs).

## % honesto
Profundidade ~62–67% → **~65–70%**: bound poligonal arbitrário,
Classe-A análise, DXF documentado, calibração SfM, nesting poligonal
convexo, delaminação B-K e clash BVH/CDE fecham sete frentes no
recorte declarado; DWG binário, seam/B-spline aparada/casca mista,
Classe-A interativa, feições/SfM denso, nesting não convexo ótimo,
dano validado, catálogo/ecossistema seguem fora. Merge nativo 0%.
Aurion ~99,68% / Harpya ~99,76% / Verilastro ~73,5% sem alteração.

## Concorrentes à frente
Autodesk/CATIA/SolidWorks seguem à frente em kernel B-rep analítico
geral (seam, B-spline aparada, casca mista com tolerância), Classe-A
interativa (Alias/CATIA), DWG nativo, fotogrametria completa,
nesting industrial não convexo, dano validado experimentalmente,
catálogo licenciado, ecossistema e base instalada. Avanço é núcleo
clean-room exato/declarado — não paridade. Gargalo real inalterado:
RT, fabricante, produção, primeiro cliente até 27/01/2027.
