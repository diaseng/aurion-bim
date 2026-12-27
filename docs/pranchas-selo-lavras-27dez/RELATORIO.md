# Aurion BIM — pranchas com selo/carimbo p/ Prefeitura de Lavras (MG), 27/12/2026

Partida relatada pelo pai: ~98,08%. Interface congelada intacta (hash abaixo),
zero cliente, Asaas desligado/por último, nada publicado/contatado/gasto,
SINAPI não tocado (frente paralela). Software é ferramenta; veredito é do
profissional habilitado e da autoridade competente. RT vazio 0/21.

## Fonte oficial de Lavras (consultada 27/12/2026)

**Lei Complementar nº 425, de 02/07/2021 — Código de Obras de Lavras**
(SAPL/Câmara): https://sapl.lavras.mg.leg.br/media/sapl/public/normajuridica/2021/7762/lei_complementar_425_2021_codigo_de_obras.pdf

O que ela diz (Cap. III, DAP/PAS):
- Processo de liberação do **DAP** (Documento de Aprovação de Projetos),
  regulamentado por decreto, no mínimo: título/matrícula ≤365 dias; **peças
  gráficas apresentadas e identificadas de acordo com o modelo de selo a ser
  adotado pela Administração Municipal**; identificação e assinatura do
  proprietário e do RT pelo projeto; informações básicas da Prefeitura
  (parâmetros de uso/ocupação do Plano Diretor).
- **PAS** (Projeto Arquitetônico Simplificado): implantação/locação cotada,
  pavimentos/níveis, áreas permeáveis c/ materiais, faixas non aedificandi/
  servidão, vias e rebaixamento de guia cotados, vagas numeradas, acessos,
  edificações independentes/usos, aberturas, planta de situação; corte
  esquemático p/ 2+ pavimentos; memória de cálculo (áreas computáveis/não
  computáveis por pavimento, projeção, úteis/comuns); Termo de
  Responsabilidade (download no site).
- **Escala**: digital 1:1 ou **1:100**; **físico A1 ou A0 (ABNT)**, com
  **modelo de selos para download no site da Administração Municipal e cópia
  digital DWG anexada ao processo**. ⚠️ Logo **A3 não é formato de protocolo
  físico em Lavras** — a prancha A3 aqui é ensaio declarado na folha; também
  foi gerada a versão **A1**.
- Análise com taxa por área×UFML; aprovado → **DAP eletrônico**; depois
  alvará (validade 2 anos) com ART/RRT de execução; pronunciamento em até
  30 dias. Alvará traz proprietário, RTs, endereço, código cadastral, prazos.
- Só profissional habilitado (CAU/CREA) figura como RT; responsabilidade é
  dele via ART/RRT; município não assume responsabilidade pela aprovação.

**Ausência declarada:** o **modelo oficial do selo (download/DWG) não foi
localizado** na busca pública desta rodada (site lavras.mg.gov.br sem
resultado indexado p/ selo/DAP). Não inventei modelo oficial: o selo gerado é
**genérico declarado** (ABNT/prática + campos citados em portfólios Unilavras
2021/2022 sobre Lavras: RT+CREA, área de projeção, proprietário,
lote/quadra/bairro, quadro de áreas por cômodo/parede/total do pavimento).
Antes de protocolar: baixar/conferir o modelo oficial e o decreto do DAP.

## Entregue (pasta própria, atrás da tela congelada)

Reutilizado o padrão folha/carimbo A3 das rodadas R66/R78 (matplotlib).
- `aurion_prancha_lavras.py` — modelo golden case 10×20, áreas, validação
  com recusas nomeadas (multifamiliar/hotelaria no 10×20 pela LC 156/2008
  Anexo III; quadro que não fecha; permeável impossível; **RT ou campo da
  prefeitura preenchido = recusa**), selo completo, espaço da prefeitura.
- `gerar_pranchas.py` → `pranchas/pranchas-selo-lavras-A3-ensaio.pdf` e
  `pranchas/pranchas-selo-lavras-A1-protocolo.pdf` (ARQ-01 implantação cotada
  10×20/projeção 8×12; ARQ-02 quadro de áreas/memória). Cada folha: selo com
  título, uso, proprietário/endereço/lote-quadra-bairro/inscrição cadastral
  **vazios/declarados**, áreas do modelo com premissa ao lado (terreno
  200,00 m², projeção/construída 96,00 m², permeável 62,00 m² premissa,
  TO 48%/CA 0,48 premissa), RT vazio 0/21, projetista Cleber Dias (não RT),
  escala 1:100, data 27/12/2026, revisão R00, folha 01/02–02/02, hash
  SHA-256 do modelo `0886ac13d8407977…`; e caixa tracejada **"ESPAÇO PARA
  CARIMBO/APROVAÇÃO — PREFEITURA DE LAVRAS · AGUARDANDO PROTOCOLO/APROVAÇÃO
  — NÃO APROVADO"** com protocolo/DAP/alvará vazios.
- Screenshots conferidas visualmente: `screenshots/prancha-ARQ01.png`,
  `prancha-ARQ02.png` (sobreposição inicial corrigida e regenerada) e
  `viewport-congelada.png`.
- **Interface congelada provada:** `sprint100b-27dez/index.html` SHA-256
  `843f17724f7d3ca935b56461004cf1690e5fa8a27e097b019ca046658f35156d`
  (idêntico ao registrado no sprint100b; nenhum arquivo de UI tocado).
- `estado.json`, `evidencia-testes.txt`, `MARKETING-ATUALIZACAO.md` (rascunho).

## Testes

**8/8 OK** (`python3 -m unittest discover -s tests`): áreas fecham
(200/96/96), campos do selo presentes e vazios declarados, prefeitura
vazio/NÃO APROVADO + ausência do modelo oficial, recusa RT/aprovação
preenchidos, recusa multifamiliar/hotelaria no 10×20, quadro/permeável
inválidos, hash estável/sensível, formatos A1/A3. Regeneração:
`python3 gerar_pranchas.py && python3 -m unittest discover -s tests`.

## % honesto

**+0,02 → ~98,10%** (faixa 97,8–98,4%). Justificativa contida: prancha de
protocolo municipal era lacuna nomeável p/ early adopter de Lavras e agora
existe gerador testado com a lei certa (incl. correção A3→A1) — mas sem o
modelo oficial do selo, sem certidão, sem RT e sem cliente, é capacidade de
ensaio, não protocolo real. SINAPI/gateway/NF/cliente/merge não se moveram.

## O que só dono/RT/prefeitura destrava

1. **Dono/prefeitura:** baixar o modelo oficial do selo (DWG) + decreto do
   DAP no site/secretaria e me entregar → troco o selo genérico pelo oficial.
2. **RT habilitado:** assinar (0/21), ART/RRT, termo de responsabilidade.
3. **Proprietário real:** endereço, inscrição cadastral, matrícula ≤365 dias,
   informações básicas/certidão de zoneamento (recuos/índices reais).
4. Merge+CI/PR #2 (pai/dono); nada aqui foi mergeado.
