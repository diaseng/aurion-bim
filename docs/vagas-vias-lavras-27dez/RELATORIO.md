# Aurion BIM — vagas numeradas + vias/rebaixamento cotados, Lavras (27/12/2026, noite6)

Partida relatada pelo pai: **~98,14%**, interface congelada, SINAPI confirmado
**0/147**, RT **0/21**, zero cliente, Asaas por último, PR #2 intocado,
nada publicado/contatado/gasto. Lacuna fechada: itens **PAS-05/PAS-06** do
checklist DAP — o modelo não declarava vagas, via nem rebaixamento. Agora
há validador atrás da tela, fail-closed, com geometria conferida no lote.
Cleber Dias, projetista.

## % honesto

**+0,02 → ~98,16% do produto, falta ~1,84%** (faixa 97,8–98,4%). Fecha o
último par de itens geométricos do PAS que faltava declarar (aberturas
PAS-09 foi a rodada anterior). O que o mercado compra não se moveu:
**SINAPI 0/147, RT 0/21, modelo oficial do selo não localizado, DWG não
gerado, merge+CI/PR #2 pendente, gateway/NF/chave/termos live 0,
produção/TLS 0, corpus Minerva 0, cliente 0.**

## Fonte e ausência declarada (sem inventar norma)

- **LC 425/2021** (Código de Obras de Lavras, PDF oficial SAPL): PAS exige
  vias e rebaixamento de guia cotados e vagas demarcadas com dimensões e
  numerações.
- **LC 156/2008 arts. 39–40 + Anexos IV/V/VI**, consultada 27/12/2026 em
  cópia do documento da Assessoria Jurídica da Prefeitura hospedada em
  fonte secundária (SlideShare) — **confirmar texto consolidado e certidão
  antes de uso real**; alterações da LC 377/2018 (Anexo III e art. 40 VIII,
  vagas bloqueadas) lidas no Diário Oficial via SAPL.
- Regras transcritas: art. 39 §1º **isenta o residencial unifamiliar** das
  exigências do caput; Anexo IV (residencial 1 vaga/unidade; não
  residencial 1/50 m² líquidos em via regional/arterial/central/coletora,
  1/100 m² em via local; misto soma); art. 40 (rampa ≤0,50 m perpendicular;
  esquina ≥5 m; rebaixamento máx. 4,80 m/10 m de testada; acessos ≥5,20 m
  entre si; vaga mín. 2,30×4,50 m; corredor 3,00/3,50/5,00 m p/
  30°/45°/90°); Anexo VI (faixa de acumulação) e art. 39 §2º (pista p/
  >60 vagas não residencial/misto).
- Ausências declaradas: Anexo V transcrito só nas linhas legíveis
  (shopping 1/25 m², mercado/supermercado 1/35 m², campus/escola superior
  1/10 m², sempre "ou fração"); hospital/estádio/sacolões/hotéis e
  carga/descarga **não transcritos** (tabela ambígua na cópia). Anexo IV
  não traz "ou fração" no trecho localizado — fração como vaga inteira é
  premissa declarada fail-closed. Rebaixamento p/ testada não múltipla de
  10 m: leitura proporcional declarada. Ângulo fora de 30/45/90°: sem
  parâmetro localizado, bloqueia. Geometria conferida só p/ vaga a 90°.
- Zoneamento LC 156/2008 Anexo III (LC 377/2018): 200 m²/10 m só
  residencial popular/unifamiliar; multifamiliar/misto/econômico local
  300 m²/12 m; hotelaria 1.000 m²/20 m — recusas nomeadas no 10×20.

## Entregue — `aurion_vagas_vias_lavras.py` + `gerar_pacote.py`

- **Golden 10×20** (via local e recuo frontal 3,00 m = premissas
  declaradas, sem endereço): exigidas **0** (isenção art. 39 §1º
  declarada), declarada 1 numerada (V-01, 2,50×5,00 m a 90°), computáveis
  **0** — a vaga invade a projeção declarada 8×12 em **4,00 m²**
  (comprimento 5,00 m > recuo-premissa 3,00 m) → veredito **"VAGAS/VIAS
  NÃO FECHAM AINDA"**, 1 bloqueante nomeado. Rebaixamento cotado 3,00 m
  dentro do teto 4,80 m, rampa 0,50 m perpendicular. O ensaio reprova o
  próprio golden — é a prova, não defeito escondido: no 10×20 com essa
  projeção, vaga perpendicular na frente não existe sem redesenhar.
- **Cálculo de exigidas** p/ multifamiliar (1/unidade), não residencial
  por classificação de via e área líquida, misto (soma), atividade
  especial do Anexo V transcrito; sem classificação de via, "não avaliar"
  bloqueia (nunca presume via local p/ exigir menos).
- **Geometria**: vaga dentro do lote, sem invadir projeção nem outra vaga
  (sobreposição em m² nomeada); vaga bloqueada só computa nas condições
  do art. 40 VIII (mesma unidade residencial ou manobrista em planta).
- **Recusas nomeadas, sem clamp**: usos acima do mínimo no 10×20, vaga sem
  número/duplicada, dimensão ≤0, posição não declarada, rebaixamento >
  testada, atividade especial sem linha transcrita, preço no pacote
  (SINAPI 0/147), RT ou campo da prefeitura preenchido, status sem NÃO
  APROVADO.
- **Pacote** em `pacote/`: quadro Markdown + CSV, PDF A4 de ensaio em 2
  páginas (quadro + implantação esquemática cotada com a invasão marcada,
  conferido visualmente; A4 não é protocolo — físico é A1/A0) e
  `manifesto.json` com SHA-256. Hash do modelo `729099d0710ac25c…`. Sem
  preço. Selo RT vazio, caixa prefeitura vazia NÃO APROVADO.

## Testes / interface congelada

- **12/12 novos OK** (`evidencia-testes.txt`): isenção + geometria do
  golden, aritmética da invasão (4,00 m²), vaga que cabe fecha, multi
  1/unidade + recusa de lote, não residencial por via/sem via, misto +
  Anexo V, art. 40 (dimensão/rebaixamento/rampa/esquina), dois acessos e
  ângulo sem parâmetro, vaga bloqueada VIII, sobreposição, recusas,
  faixa de acumulação/hash/quadro sem R$. Regressões: aberturas **11/11**,
  DAP **12/12**, pranchas **8/8**.
- **Interface congelada provada**: screenshot 1440×900
  (`screenshots/01-viewport-congelada.png`, erros/rede/overflow = 0) com
  SHA-256 idêntico ao da rodada aberturas
  (`81d072b2ae27950f…`) e `index.html` idêntico ao sprint100b:
  `843f17724f7d3ca935b56461004cf1690e5fa8a27e097b019ca046658f35156d`.
  Nenhum arquivo de UI tocado.
- Regeneração: `python3 gerar_pacote.py && python3 -m unittest discover -s
  tests && node gerar_screenshots.mjs`

## Marketing (onda 0 Lavras, rascunho)

`MARKETING-ATUALIZACAO-27DEZ.md`: prova da vaga que não cabe no próprio
ensaio, legenda sem percentual, isenção do unifamiliar declarada, 0/147 e
RT 0/21 declarados, lista do que não dizer. **Nada publicado, ninguém
contatado.**

## Concorrentes — onde cada um ainda ganha

Valores relatados pelo dono (27/12; não reverificados nesta rodada).

| Concorrente | Ganha em | Aurion responde |
|---|---|---|
| AltoQi (~R$ 10.704/ano) | base de custos própria, orçamento pronto | SINAPI oficial + extras Caixa atrás da tela; falta RT confirmar (0/147) |
| Revit (~R$ 10.735/ano) | autoria BIM, famílias, DWG maduro | modelo federado + DAP/aberturas/vagas Lavras validados; DWG/famílias = falta |
| Archicad (~R$ 8.205–9.652/ano) | autoria/render/biblioteca | render gratuito próprio + validadores municipais locais; assets = falta |

Diferencial sustentado: nenhum dos três diz ao escritório de Lavras, com
artigo e anexo citados, que a vaga desenhada invade a casa em 4,00 m² e
que o unifamiliar é isento — e barra o pacote quando não fecha.

## Rota de delegação / descartado

Skills da casa: programação-desenvolvimento → terrenos-lavras-dentro-da-lei
→ no-ai-slop no texto. Código local direto (CPU, stdlib + matplotlib da
casa); pool gratuito e Colab não usados. Descartado: inventar dimensão/
quantidade de vaga, transcrever linha ambígua do Anexo V, presumir via
local, fingir DWG, preço SINAPI, preencher RT/prefeitura, tocar UI,
publicar/contatar, Asaas live, merge, PR #2, instalar cron.

## Falta / próximos passos (dono/RT/prefeitura)

1. **RT habilitado**: redesenhar vaga/implantação do golden (ou declarar
   sem vaga, amparado na isenção), assinar (0/21), ART/RRT.
2. **Dono/prefeitura**: texto consolidado da LC 156/2008 + Anexos IV/V/VI
   legíveis (carga/descarga e atividades restantes), modelo oficial do
   selo (DWG) e decreto do DAP.
3. **Software (próxima lacuna fechável)**: exportação DXF real das peças
   (FORM-03 pede DWG; DXF é o passo honesto atrás da tela) ou memorial de
   complementares.
4. Merge+CI verde lido ao produto; **PR #2 só com o dono**. Gateway/NF/
   chave/termos (Asaas por último), produção/TLS, corpus Minerva, cliente.

## Push/commit (regra pétrea)

Registro ao fim da rodada no relatório ao pai: branch nova
`aurion/vagas-vias-lavras-27dez` em diaseng/aurion-bim, textos em
`docs/vagas-vias-lavras-27dez/` (sem PNG/PDF), sem merge. PR #2 não
tocado.
