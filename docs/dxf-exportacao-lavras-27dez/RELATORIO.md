# Aurion BIM — exportação DXF real das peças, Lavras (27/12/2026, noite7)

Partida relatada pelo pai: **~98,16%**, interface congelada, SINAPI confirmado
**0/147**, RT **0/21**, zero cliente, Asaas desligado/por último, PR #2
intocado, cron SINAPI não instalado, nada publicado/contatado/gasto. Lacuna
fechada: a próxima nomeada nas rodadas DAP/vagas — **nenhuma exportação
existia** e o FORM-03 da LC 425/2021 pede cópia digital DWG. Agora há DXF
real atrás da tela. Cleber Dias, projetista.

## % honesto

**+0,02 → ~98,18% do produto, falta ~1,82%** (faixa 97,8–98,4%). Intercâmbio
CAD é capacidade que escritório usa todo dia, mas o que o mercado compra não
se moveu: **SINAPI 0/147, RT 0/21, DWG binário não gerado, modelo oficial do
selo não localizado, merge+CI/PR #2 pendente, gateway/NF/chave/termos live 0,
produção/TLS 0, corpus Minerva 0, cliente 0.**

## Fonte e ausência declarada (sem fingir DWG)

- **LC 425/2021** (Código de Obras de Lavras, Cap. III): escala digital 1:1
  ou 1:100; físico A1/A0; modelo de selos para download + **cópia digital
  DWG** anexada ao processo (FORM-03 do checklist DAP).
- **Modelo oficial do selo não localizado** (busca pública 27/12/2026) =
  selo genérico declarado dentro do DXF, caixa prefeitura vazia
  "AGUARDANDO PROTOCOLO — NÃO APROVADO", RT vazio. Nunca "aprovado pela
  prefeitura".
- **DWG não gerado**: DXF ASCII R12 é o formato aberto que qualquer CAD lê
  e converte para DWG; o item FORM-03 só fecha de verdade com o DWG
  convertido/conferido pelo RT. Declarado no arquivo, no quadro e aqui.
- Zoneamento LC 156/2008 Anexo III (LC 377/2018): 200 m²/10 m só
  residencial popular/unifamiliar; multifamiliar/misto/econômico local
  300 m²/12 m; hotelaria 1.000 m²/20 m — recusa nomeada no 10×20.

## Entregue — `aurion_dxf_lavras.py` + `gerar_pacote.py`

- **Escritor DXF R12 (AC1009) em stdlib**, metros 1:1 (`$INSUNITS=6`),
  9 camadas (LOTE, EDIFICACAO, VAGA, CONFLITO, ACESSO_REBAIXAMENTO, COTAS,
  SELO_GENERICO, PREFEITURA_NAO_APROVADO, TEXTO), 37 entidades, 6
  polilinhas fechadas, 5.693 bytes, SHA-256
  `5701f0eeadc57cdc3252f66c9bfe8012ce5791c9cbedcdfc65ff5cf09b22d21d`.
  Acentos com escape `\U+XXXX` (ASCII puro). Determinístico: mesmo modelo,
  mesmo DXF byte a byte.
- **Golden 10×20 desenhado como ele é**: lote 10×20, projeção 8×12 (recuo
  frontal-premissa 3,00 m), vaga V-01 2,50×5,00 numerada, rebaixamento
  3,00 m cotado, selo genérico com campos vazios e hash do modelo
  `65aca7435bcbd070…`. O **conflito da rodada vagas vai desenhado** na
  camada CONFLITO: V-01 invade a projeção em **4,00 m²**, texto "NAO
  COMPUTA" — exportar não esconde o que não fecha.
- **Parser próprio relê o DXF (round-trip)**: versão, unidades, camadas,
  entidades, geometria exata do golden, textos obrigatórios, ausência de
  R$. A página 2 do PDF de ensaio é desenhada **do DXF relido**, conferida
  visualmente.
- **Recusas nomeadas, sem clamp e sem arquivo parcial**: uso fora do Anexo
  III no lote, projeção fora do lote, vaga fora de 90° (geometria não
  conferida — não desenha sem conferir), vaga sem número/duplicada, preço
  em qualquer nível (SINAPI 0/147), RT ou prefeitura preenchidos, status
  sem NÃO APROVADO, escala fora de 1:1/1:100.
- **Limitação declarada**: cotas são LINE+TEXT (sem DIMENSION
  associativa); sem blocos/hachuras/estilos de cota do modelo oficial.
- **Pacote** em `pacote/`: DXF, quadro Markdown, PDF A4 de ensaio em 2
  páginas (A4 não é protocolo — físico é A1/A0) e `manifesto.json` com
  SHA-256 e `dwg_gerado: false`. Sem preço.

## Testes / interface congelada

- **10/10 novos OK** (`evidencia-testes.txt`): gera+relê, geometria exata
  (lote/projeção/vaga/conflito 4,00 m²), textos obrigatórios + ASCII puro
  + sem R$, recusa dos 4 usos fora da lei, vaga 45°/sem número, RT/
  prefeitura/preço/status/escala, vaga que cabe sem conflito, parser
  rejeita DXF quebrado, hash estável/sensível + determinismo, veredito
  declara DWG pendente. Regressões: vagas **12/12**, aberturas **11/11**,
  DAP **12/12**, pranchas **8/8**.
- **Interface congelada provada**: screenshot 1440×900
  (`screenshots/01-viewport-congelada.png`, erros/rede/overflow = 0) com
  SHA-256 idêntico ao da rodada vagas (`81d072b2ae27950f…`) e `index.html`
  idêntico ao sprint100b:
  `843f17724f7d3ca935b56461004cf1690e5fa8a27e097b019ca046658f35156d`.
  Nenhum arquivo de UI tocado.
- Regeneração: `python3 gerar_pacote.py && python3 -m unittest discover -s
  tests && node gerar_screenshots.mjs`

## Marketing (onda 0 Lavras, rascunho)

`MARKETING-ATUALIZACAO-27DEZ.md`: prova do DXF que desenha o próprio
conflito, legenda sem percentual, DWG pendente declarado, 0/147 e RT 0/21
declarados, lista do que não dizer. **Nada publicado, ninguém contatado.**

## Concorrentes — onde cada um ainda ganha

Valores relatados pelo dono (27/12; não reverificados nesta rodada).

| Concorrente | Ganha em | Aurion responde |
|---|---|---|
| AltoQi (~R$ 10.704/ano) | base de custos própria, orçamento pronto | SINAPI oficial + extras Caixa atrás da tela; falta RT confirmar (0/147) |
| Revit (~R$ 10.735/ano) | autoria BIM, famílias, DWG maduro | DXF real com camadas/conflito + validadores Lavras; DWG/famílias = falta |
| Archicad (~R$ 8.205–9.652/ano) | autoria/render/biblioteca | render gratuito próprio + intercâmbio CAD aberto; assets = falta |

Diferencial sustentado: o DXF que sai do Aurion já carrega, em camadas
nomeadas, o selo genérico declarado, a caixa da prefeitura vazia NÃO
APROVADO e o conflito da vaga que não cabe — o arquivo que o RT abre diz a
verdade do ensaio, não uma planta maquiada.

## Rota de delegação / descartado

Skills da casa: programação-desenvolvimento → terrenos-lavras-dentro-da-lei
→ no-ai-slop no texto. Código local direto (CPU, stdlib + matplotlib da
casa); pool gratuito e Colab não usados; ezdxf não instalado e não
instalado (stdlib basta p/ R12). Descartado: fingir DWG, inventar modelo
oficial do selo, DIMENSION associativa fingida, preço SINAPI, preencher
RT/prefeitura, tocar UI, publicar/contatar, Asaas live, merge, PR #2,
instalar cron.

## Falta / próximos passos (dono/RT/prefeitura)

1. **RT habilitado**: abrir o DXF no CAD dele, converter p/ DWG (FORM-03),
   redesenhar vaga/implantação do golden, assinar (0/21), ART/RRT.
2. **Dono/prefeitura**: modelo oficial do selo (DWG) + decreto do DAP;
   texto consolidado da LC 156/2008 + certidão do lote concreto.
3. **Software (próxima lacuna fechável)**: memorial de complementares ou
   permeabilidade/drenagem do PAS com premissas declaradas; DIMENSION
   associativa quando o modelo oficial chegar.
4. Merge+CI verde lido ao produto; **PR #2 só com o dono**. Gateway/NF/
   chave/termos (Asaas por último), produção/TLS, corpus Minerva, cliente.

## Push/commit (regra pétrea)

Branch nova `aurion/dxf-exportacao-lavras-27dez` em diaseng/aurion-bim,
arquivos de texto em `docs/dxf-exportacao-lavras-27dez/` (sem PNG/PDF),
sem merge, PR #2 não tocado. Commit e leitura de volta registrados no
relatório ao pai ao fim da rodada.
