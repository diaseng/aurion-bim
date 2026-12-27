# Aurion BIM — aberturas/luz-ventilação por ambiente, Lavras (27/12/2026, noite5)

Partida relatada pelo pai: **~98,12%**, interface congelada, SINAPI confirmado
**0/147**, RT **0/21**, zero cliente, Asaas desligado/por último, PR #2
intocado, cron SINAPI não instalado, nada publicado/contatado/gasto.
Lacuna fechada: o item **PAS-09** do checklist DAP — o modelo não declarava
aberturas e luz/ventilação não eram avaliadas. Agora há validador por
ambiente atrás da tela, fail-closed. Cleber Dias, projetista.

## % honesto

**+0,02 → ~98,14% do produto, falta ~1,86%** (faixa 97,8–98,4%). O validador
transforma "indicar aberturas" (PAS) em quadro com déficit nomeado por
ambiente, que é onde projeto de Lavras volta da análise. O que o mercado
compra não se moveu: **SINAPI 0/147, RT 0/21, modelo oficial do selo não
localizado, DWG não gerado, merge+CI/PR #2 pendente, gateway/NF/chave/termos
live 0, produção/TLS 0, corpus Minerva 0, cliente 0.**

## Fonte e ausência declarada (sem inventar norma)

- **LC 425/2021** (Código de Obras de Lavras, PDF oficial SAPL consultado
  27/12/2026): o PAS exige indicar as aberturas nas peças. Na busca textual
  do PDF ("ventilação", "iluminação", "permanência prolongada") **não foi
  localizada razão numérica abertura/piso** — ausência declarada, não
  preenchida com número de outra cidade.
- Critério do ensaio é **premissa declarada**: permanência prolongada 1/6 do
  piso, transitória/serviço 1/8, proporções relatadas como prática em
  portfólio acadêmico Unilavras 2023 (fonte secundária). Sem critério
  declarado pelo RT, o estado é **"sem critério — não avaliar"** e bloqueia.
  Critério sem fonte é recusado. "Atende" = só contra a premissa ao lado.
- Zoneamento LC 156/2008 Anexo III (LC 377/2018): 200 m²/10 m só residencial
  popular/unifamiliar; multifamiliar/misto/econômico local 300 m²/12 m;
  hotelaria 1.000 m²/20 m — recusas nomeadas no 10×20.

## Entregue — `aurion_aberturas_lavras.py` + `gerar_pacote.py`

- **Quadro por ambiente** (golden 10×20, aberturas premissa declaradas):
  sala 3,41 m² efetivos ≥ 3,00 exigidos da premissa; cozinha 1,35 ≥ 1,31;
  área de serviço 0,72 ≥ 0,62; **Quarto 1 abaixo (1,35 < 2,00, déficit
  0,65 m²), Quarto 2 abaixo (0,90 < 1,67, déficit 0,77 m²), Banheiro sem
  abertura declarada (déficit 0,56 m²)** → veredito **"ABERTURAS NÃO FECHAM
  AINDA"**, 3 bloqueantes nomeados. O ensaio reprova o próprio golden —
  é a prova, não defeito escondido.
- **Área efetiva** = largura × altura × coeficiente de abertura declarado;
  sem coeficiente, área bruta entra marcada como teto. Abertura voltada p/
  interno conta 0 na premissa de luz/ventilação diretas e é nomeada.
  Ventilação mecânica só vira "parcial declarada" se o responsável declarar
  (não verificada); nunca fecha o veredito sozinha.
- **Recusas nomeadas, sem clamp**: multifamiliar/misto/econômico local e
  hotelaria no 10×20, quadro de áreas que não fecha, ambiente
  duplicado/desconhecido, classe desconhecida, altura > pé-direito,
  coeficiente fora de (0,1], preço no pacote (SINAPI 0/147), RT ou campo da
  prefeitura preenchido, status sem NÃO APROVADO, critério sem fonte.
- **Pacote** em `pacote/`: quadro Markdown + CSV, PDF A4 de ensaio
  (conferido visualmente; A4 não é protocolo — físico é A1/A0) e
  `manifesto.json` com SHA-256. Hash do modelo `c07d41f8e38650aa…`.
  Sem preço: SINAPI 0/147 não entra, candidato não precifica. Selo RT
  vazio, caixa prefeitura vazia NÃO APROVADO.

## Testes / interface congelada

- **11/11 novos OK** (`evidencia-testes.txt`): bloqueantes do golden,
  aritmética/déficit, sem critério bloqueia, critério sem fonte recusado,
  abertura interna conta 0, mecânica declarada = parcial, coeficiente
  ausente marca teto, recusas de uso/RT/prefeitura/preço/dimensão, tudo
  atendendo fecha só contra a premissa, hash estável/sensível, quadro sem
  R$. Regressões: DAP **12/12**, pranchas **8/8**.
- **Interface congelada provada**: screenshot 1440×900
  (`screenshots/01-viewport-congelada.png`, erros/rede/overflow = 0,
  conferida visualmente) e SHA-256 idêntico ao sprint100b:
  `843f17724f7d3ca935b56461004cf1690e5fa8a27e097b019ca046658f35156d`.
  Nenhum arquivo de UI tocado.
- Regeneração: `python3 gerar_pacote.py && python3 -m unittest discover -s
  tests && node gerar_screenshots.mjs`

## Marketing (onda 0 Lavras, rascunho)

`MARKETING-ATUALIZACAO-27DEZ.md`: prova do quadro que reprova os quartos do
próprio ensaio, legenda sem percentual, 0/147 e RT 0/21 declarados, lista
do que não dizer. **Nada publicado, ninguém contatado.**

## Concorrentes — onde cada um ainda ganha

Valores relatados pelo dono (27/12; não reverificados nesta rodada).

| Concorrente | Ganha em | Aurion responde |
|---|---|---|
| AltoQi (~R$ 10.704/ano) | base de custos própria, orçamento pronto | SINAPI oficial + extras Caixa atrás da tela; falta RT confirmar (0/147) |
| Revit (~R$ 10.735/ano) | autoria BIM, famílias, DWG maduro | modelo federado + DAP Lavras + aberturas por ambiente; DWG/famílias = falta |
| Archicad (~R$ 8.205–9.652/ano) | autoria/render/biblioteca | render gratuito próprio + validadores municipais locais; assets = falta |

Diferencial sustentado: nenhum dos três diz ao escritório de Lavras, ambiente
a ambiente e com a ausência da lei declarada, quanto de abertura falta p/ a
premissa que o RT declarou — e barra o pacote quando falta.

## Rota de delegação / descartado

Skills da casa: programação-desenvolvimento → terrenos-lavras-dentro-da-lei →
no-ai-slop no texto. Código local direto (CPU, stdlib + matplotlib da casa);
pool gratuito e Colab não usados. Descartado: inventar razão normativa,
importar número de outro município como lei de Lavras, fingir DWG, preço
SINAPI, preencher RT/prefeitura, tocar UI, publicar/contatar, Asaas live,
merge, PR #2, instalar cron.

## Falta / próximos passos (dono/RT/prefeitura)

1. **RT habilitado**: declarar critério com fonte (ou confirmar a premissa),
   dimensionar as aberturas dos quartos/banheiro, assinar (0/21), ART/RRT.
2. **Dono/prefeitura**: modelo oficial do selo (DWG) + decreto do DAP;
   confirmar se há decreto/instrução com razão abertura/piso p/ Lavras.
3. **Software (próxima lacuna fechável)**: exportação DWG/DXF real das
   peças (FORM-03) e vagas/vias cotadas (PAS-05/06).
4. Merge+CI verde lido ao produto; **PR #2 só com o dono**. Gateway/NF/
   chave/termos (Asaas por último), produção/TLS, corpus Minerva, cliente.

## Push/commit (regra pétrea)

**PENDENTE DE APROVAÇÃO (não repetido):** a chamada ao conector GitHub
(listar branches p/ criar `aurion/aberturas-luz-ventilacao-lavras-27dez` em
diaseng/aurion-bim e push dos textos em
`docs/aberturas-luz-ventilacao-lavras-27dez/`, sem PNG/PDF) expirou sem
aprovação (`approval_expired`) e **nada foi enviado**. Retomar só com nova
aprovação do dono/pai. PR #2 não tocado; nenhum merge feito.
