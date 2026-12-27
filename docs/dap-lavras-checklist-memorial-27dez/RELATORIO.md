# Aurion BIM — pacote DAP Lavras: checklist validador + memorial (27/12/2026)

Partida relatada pelo pai: **~98,10%**, interface congelada, SINAPI confirmado
**0/147**, RT **0/21**, zero cliente, Asaas off/por último, PR #2 intocado,
cron SINAPI não instalado. Lacuna fechada nesta rodada: as pranchas com selo
existiam, mas nada dizia ao early adopter de Lavras **o que falta para
protocolar** nem gerava o memorial do modelo. Agora o pacote DAP/PAS é
validado item a item atrás da tela, com veredito fail-closed. Cleber Dias,
projetista. Preço aprovado: R$ 1.490 licença + R$ 1.490 implantação +
R$ 299/mês.

## % honesto

**+0,02 → ~98,12% do produto, falta ~1,88%** (faixa 97,8–98,4%). O checklist
transforma a lei municipal em fila de pendências com responsável e ação, que
é o que um escritório de Lavras sente na prática. O que o mercado compra não
se moveu: **cobertura SINAPI 0/147, RT 0/21, modelo oficial do selo não
localizado, DWG não gerado, merge+CI/PR #2 pendente, gateway/NF/chave/termos
live 0, produção/TLS 0, corpus Minerva 0, cliente 0.**

## Entregue — `aurion_dap_lavras.py` + `gerar_pacote.py`

- **Checklist DAP/PAS de 23 itens** (LC 425/2021 Cap. III + formato/escala +
  zoneamento LC 156/2008 Anexo III): cada item com fonte, responsável
  (software/proprietário/RT/prefeitura/dono), estado
  presente/parcial/ausente/não aplicável, evidência e ação. Golden case
  10×20: **presente 4, parcial 8, ausente 10, não aplicável 1** (corte
  esquemático, 1 pavimento) → veredito **"NÃO PROTOCOLAR AINDA — pacote de
  ensaio"**, 18 bloqueantes nomeados.
- **Evidência externa só declarada**: matrícula ≤365 dias, certidão,
  assinaturas, selo oficial, DWG e termo só viram "presente" se o responsável
  declarar via `evidencias`, e a evidência registra "declarado pelo
  responsável" — o software não verifica documento nem assina por ninguém.
  Mesmo declarando tudo, parciais do modelo (aberturas, vagas, vias, faixas
  non aedificandi) seguem bloqueando: teste prova.
- **Recusas nomeadas, sem clamp**: multifamiliar/misto/econômico local e
  hotelaria no 10×20 (300 m²/12 m e 1.000 m²/20 m), quadro de áreas que não
  fecha, permeável impossível, escala fora de 1:1/1:100, formato físico A3
  como protocolo (A1/A0, LC 425/2021), RT ou campo da prefeitura preenchido,
  status sem NÃO APROVADO.
- **Quadro de parâmetros urbanísticos** calculado × exigido: lote 200,00 m²,
  frente 10,00 m, TO 48,0%, CA 0,48, permeável premissa 62,00 m² (31,0%),
  recuo frontal premissa 3,00 m. Exigido de TO/CA/permeabilidade/recuos/
  vagas/gabarito fica **"aguarda certidão"** — sem certidão não há "conforme".
- **Memorial descritivo gerado do modelo**: identificação vazia/declarada,
  lote/uso, edificação, ambientes (soma 96,00 m² fecha), e os 10 sistemas
  (estrutura, vedação, cobertura, aberturas, hidráulica, elétrica,
  acabamentos, permeável, acessibilidade, incêndio) como **NÃO DECLARADO**
  quando o modelo não tem — ausência nunca vira especificação inventada.
- **Pacote gerado** em `pacote/`: checklist, memorial e quadro em Markdown,
  PDF A4 de ensaio (4 páginas, conferido visualmente; A4 não é protocolo —
  físico é A1/A0) e `manifesto.json` com SHA-256 de cada arquivo. Hash do
  modelo `508ddddd705e290f…`. Sem preço no pacote: SINAPI 0/147 não entra.

## Testes / interface congelada

- **12/12 OK** (`python3 -m unittest discover -s tests`, evidência em
  `evidencia-testes.txt`): veredito e bloqueantes, presentes só do que o
  modelo prova, evidência declarada destrava só o item, tudo declarado ainda
  bloqueia, recusas de uso/formato/escala/RT/prefeitura, quadro que não
  fecha, corte exigido com 2 pavimentos, quadro sem "conforme" sem certidão,
  memorial com ausências, hash estável/sensível, áreas do golden case.
- **Interface congelada provada**: screenshot 1440×900
  (`screenshots/01-viewport-existente-congelada.png`, erros/rede/overflow=0,
  conferida visualmente) e SHA-256 idêntico ao sprint100b:
  `843f17724f7d3ca935b56461004cf1690e5fa8a27e097b019ca046658f35156d`.
  Nenhum arquivo de UI tocado; a tela ainda diz "sem base SINAPI" e "Prancha
  A3" — corrigir só ao descongelar.
- Regeneração: `python3 gerar_pacote.py && python3 -m unittest discover -s
  tests && node gerar_screenshots.mjs`

## Marketing (onda 0 Lavras, rascunho)

`MARKETING-ATUALIZACAO-27DEZ.md`: prova do checklist que barra o próprio
protocolo de teste, legenda sem percentual, 0/147 e RT 0/21 declarados,
lista do que não dizer. **Nada publicado, ninguém contatado.**

## Concorrentes — onde cada um ainda ganha

Valores relatados pelo dono (27/12; não reverificados nesta rodada).

| Concorrente | Ganha em | Aurion responde |
|---|---|---|
| AltoQi (~R$ 10.704/ano) | base de custos própria, orçamento pronto | SINAPI oficial + extras Caixa atrás da tela; falta RT confirmar (0/147) |
| Revit (~R$ 10.735/ano) | autoria BIM, famílias, DWG maduro | modelo federado + pacote DAP Lavras validado; DWG/famílias = falta |
| Archicad (~R$ 8.205–9.652/ano) | autoria/render/biblioteca | render gratuito próprio + checklist municipal local; assets = falta |

Diferencial sustentado: nenhum dos três diz ao escritório de Lavras, com a
lei da cidade citada item a item, o que falta para protocolar o DAP — e barra
o pacote quando falta, em vez de deixar descobrir na prefeitura.

## Rota de delegação / descartado

Skills da casa: programação-desenvolvimento → terrenos-lavras-dentro-da-lei →
no-ai-slop no texto. Código de produto = Muse direto local (CPU, stdlib +
matplotlib já da casa); pool gratuito e Colab não usados. Descartado:
inventar modelo oficial do selo, fingir DWG, declarar índice exigido sem
certidão, preencher RT/proprietário, preço SINAPI, tocar UI, publicar/
contatar, Asaas live, merge, PR #2.

## Falta / próximos passos (dono/RT/prefeitura)

1. **Dono/prefeitura**: baixar modelo oficial do selo (DWG) + decreto do DAP
   e entregar → DAP-02 sai de parcial e o selo genérico é trocado.
2. **RT habilitado**: assinar (0/21), ART/RRT, termo de responsabilidade,
   declarar materiais/aberturas/vagas e classificar área computável.
3. **Proprietário real**: matrícula ≤365 dias, endereço/inscrição, certidão
   de zoneamento/informações básicas do lote concreto.
4. **Software (próxima lacuna fechável)**: exportação DWG real das peças
   (FORM-03) e aberturas/luz-ventilação no modelo (PAS-09).
5. Merge+CI verde lido ao produto; **PR #2 só com o dono**. Gateway/NF/chave/
   termos (Asaas por último), produção/TLS, corpus Minerva, primeiro cliente.

## Push/commit (regra pétrea)

Branch nova em diaseng/aurion-bim, arquivos texto em
`docs/dap-lavras-checklist-memorial-27dez/` (sem PNG/PDF), commit lido de
volta — registro ao fim da rodada no relatório ao pai. PR #2 não tocado;
nenhum merge feito.
