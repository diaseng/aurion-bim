# Aurion BIM, rodada 53 de 26/12/2026

Aceleração máxima com autonomia total do dono. Maior fatia
segura atacada: **geometria sólida IFC + elementos tipados**,
a falha nomeada da R52 (0 sólidos/71 elementos, 70 proxy).
Estado de partida conferido: PR #1 mergeado na main
`5fb8372`, hf_deploy só manual. Sem gasto, contato ou deploy
de produção. Rota: Muse local; código do produto fora do
pool/Colab (saldo Colab intacto, nada comprado).
IfcOpenShell gratuito instalado local só para abrir o arquivo
fictício gerado — nenhum código do produto enviado.

Selo: anteprojeto; executivo só com RT habilitado e ART/RRT
em cada folha, selo RT vazio (0/21). Cleber é projetista,
nunca engenheiro ou arquiteto. Software é ferramenta,
veredito é do profissional habilitado. Identidade vigente
(grafite/aço, Minerva âmbar), tela limpa, viewport do projeto.

## Feito — evidência

**`ifc_solidos.py` + `aurion.py ifc-solidos --saida`** sobre o
federado 20–52 intacto; aba **IFC sólidos** (grupo Projeto):
**37 abas em 6 grupos**. Sólido extrudado
(IfcExtrudedAreaSolid) só onde a dimensão já existe no
modelo; dimensão que falta sai ausência nomeada, nunca
presumida:

- **22 sólidos em 12 elementos**: laje (3,6×2,4×0,12),
  4 pilares, 2 vigas, baldrame no perímetro, 4 sapatas,
  escada perfil degrau a degrau (15 degraus), rampa
  2 lances+patamar, telhado duas águas, piscina, torre
  quente, pia e aéreo (peças da marcenaria).
- **43 tipados de 72 elementos** (antes 1/71): IfcSlab,
  IfcColumn, IfcBeam, IfcFooting, IfcStair, IfcRamp,
  IfcRoof, IfcDoor, IfcWindow, IfcCovering ×9, IfcRailing
  ×4, IfcFurnishingElement ×7, IfcGeographicElement ×3,
  IfcMember ×3, IfcLightFixture, IfcOutlet, IfcTank,
  IfcSolarDevice, IfcWall. **29 proxy**: 17 registros do
  processo (cálculo/orçamento/ensaio — proxy honesto) +
  12 físicos sem classe IFC4 direta ou sem seção declarada.
- **Volume 26,54484 m³** recalculado do STEP por parser
  independente e conferido contra o volume geométrico bruto
  já declarado: baldrame 0,96 · sapata 1,024 · pilar 0,448 ·
  viga 0,576 · piscina 8,4 · laje 1,0368 m³ — todos batem.
- **Ensaio v2: 9/10 critérios** (R52: 7/10). Passam moldura,
  referências (1.047+ entidades), GlobalId único de todos os
  elementos com round-trip GUID, árvore, contenção, SI,
  propriedades por elemento (fonte/ausência/volume),
  geometria e tipos. Falta só abertura em visualizador
  gráfico de terceiro — ausência declarada.
- **Abertura em biblioteca de terceiro registrada**:
  IfcOpenShell 0.9.0.post1 abriu `modelo-solidos.ifc`
  (IFC4, 72 IfcElement), `validate` com **0 ocorrências**,
  tessellou **12/12 geometrias**, volume tessellado
  26,5448 m³ idêntico. Registro em
  `registro-abertura-ifcopenshell.json`. Biblioteca não é
  visualizador gráfico: BlenderBIM/GUI segue campo vazio.
- Ausências nomeadas por elemento em propriedade IFC:
  parede sem espessura do RT (tipada, sem sólido);
  vigota/corrimao/calha/piso/forro sem seção; escada/
  rampa/piscina sem posição em planta (origem do
  pavimento, não posição de obra); material/armadura do RT.
- **Índice R53: 43 folhas** (41 + GEO-01/GEO-02), PDF A3
  **44 páginas**, 257.062 bytes, SHA-256
  `8bc5167292bb63659e9db8b94d6bd3f97af49854e0e8264a53fdbaa5c9872675`,
  pdfinfo A3 1190.55×841.89 pt. Pranchas GEO-01/GEO-02
  1:20 Rev. R53, selo anteprojeto, RT vazio.
- Lavras 10×20 intacta (intake recusa multifamiliar/
  hotelaria sem clamp, regressão verde); um GUID federado;
  proxy na viewport, render real.

## Screenshot

`screenshots/desktop.png` 1440×900, SHA-256
`950251cdc4c0ebe4b0bd5afeb914a29dcbc4e72727b4138f952c1df4ca7b357b`,
conferido visualmente: grupos (Projeto ativo), IFC sólidos
ativa, planta 10×20 inteira, ficha "IFC sólidos — forma dos
elementos" (43 folhas, 9/10, 22 sólidos, ausências, RT
0/21), Minerva contida, selo/ART-RRT, OpenStreetMap (ODbL).
Viewport do projeto, não painel. E2E: zero erro/rede/
bastidor, sem rolagem, planta inteira (SVG 736×669).

## Testes

487 passando (`evidencia-testes.txt`): 14 novos R53 +
473 regressão 20–52 (242 unittest + 245 funções). Asserções
de pacote R50/R51/R52 → 44 páginas R53 e abas visíveis
Projeto 10→11 no E2E, hash exato mantido (índice/aba novos,
não enfraquecimento).

## Pronto comercial (estimativa honesta)

**~81% pronto, falta ~19%** (R52: ~79%, +2 pontos). Prova:
geometria sólida e tipos saíram do papel e abriram em
biblioteca de terceiro com validate limpo e volume
conferido; ensaio 7/10 → 9/10. Segura o resto: abertura
gráfica externa, espessura/seção/posição do RT, licença/
cobrança sem decisão, SINAPI real 0/5 + vínculos + BDI,
RT 0/21, certidão/cliente/teste com usuário ausentes.
Prova demonstrável forte, ainda não prateleira.

**Concorrentes** (referência do dono): Revit
(R$ 10.735/ano) segue muito à frente em modelagem/famílias/
colaboração e geometria completa de todos os elementos;
AltoQi (~R$ 10.704/ano) em cálculo brasileiro e executivas
com RT; Archicad (R$ 8.205–9.652/ano) em arquitetura/
documentação. Aurion encurtou a distância de
interoperabilidade: IFC tipado com sólido que terceiro abre
e valida, pacote auditável (SBOM, PDF com hash, GUID
federado, intake que recusa fora da lei) — sem licença/
cobrança/SINAPI real/cliente, segue prova.

## Falta / pendências do dono

Abrir `modelo-solidos.ifc` em visualizador gráfico
(BlenderBIM) e preencher registro; licença, cobrança/
instalador assinado, assinatura digital; SINAPI real +
vínculos + BDI; RT 21 campos (espessura da parede destrava
o sólido dela); certidão + cliente real; teste com usuário;
branding frontend, nomes Topos/Janus. Próximo: SINAPI
vínculos reais ou licença/cobrança ensaio.

## Descartado

Geometria inventada, espessura/seção/posição presumida,
abertura gráfica afirmada sem registro, certificação
presumida, licença/cobrança/assinatura presumidas,
executivo sem RT/ART-RRT, conformidade pelo software, norma
copiada/inventada, veredito pelo software, espelho por
disciplina, identidade pessoal, bastidor na tela, pool/
Colab com código do produto, vídeo, dado real/contato/
gasto/deploy de produção, merge sem CI verde lido.
