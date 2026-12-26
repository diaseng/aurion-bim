# Aurion BIM, rodada 52 de 26/12/2026

Aceleração máxima com aprovação do dono para tudo que é
seguro. Quatro entregas: (a) **push da rodada 51** no PR#1
draft, conferido; (b) **tentativa segura de destravar CI**:
push dos workflows propostos retornou **403** e check runs
seguem **0** após o push da R51 (Actions desligado);
(c) **merge do PR#1 NÃO feito** — sem check verde lido e com
hf_deploy automático na main, violaria a condição do dono e
poderia publicar a demo; (d) **ensaio IFC de prontidão para
visualizador de terceiro** + índice R52 de 41 folhas e PDF
A3 de 42 páginas. Sem gasto, contato ou deploy de produção.
Rota: Muse local; código sensível fora do pool/Colab (GPU
autorizada não usada, unidades nenhuma, nada comprado).

Selo: anteprojeto; executivo só com RT habilitado e ART/RRT
em cada folha, selo RT vazio. Cleber é projetista, nunca
engenheiro ou arquiteto. Software é ferramenta, veredito é
do profissional habilitado. Identidade vigente (grafite/
aço, acentos por disciplina, Minerva âmbar), tela limpa.

## (a) Push da rodada 51 — conferido, sem merge

Repo `diaseng/aurion-bim`, PR#1 draft, branch
`fase0/ci-sem-mascara-glb-gitignore`: head
`75ef7537cb507d79f91fb9e59e98344043d635f0` (R50) →
`b26ff0533d92b84b14efa748a4f354b92de52fa9` (R51, 195
arquivos de texto em `docs/rodada51-26dez/`, identidade não
duplicada, varredura de segredo limpa). Arquivos do PR
2259 → 2454, commits 33 → 34, `draft=true`, `merged=false`
(conferido após o push; ausência remota conferida antes).
Binários locais: PDF e PNG da R51. Staging em
`workspace/aurion-rodada51-push/` + registro de sync.

## (b) CI/Actions — tentativa segura, bloqueios nomeados

1. Push de `.github/workflows/python-validate.yml` (sem
   máscara, `permissions: contents: read`, timeout, cache) e
   `.github/workflows/hf_deploy.yml` (só `workflow_dispatch`)
   retornou **403 Resource not accessible by integration**
   (permissão de workflows do app). Nada enfraquecido nem
   remascarado. Staging em `workspace/aurion-ci52-push/`.
2. **Check runs após o push da R51: 0.** Actions desligado;
   conector não liga. **Passo do dono:** repo → Settings →
   Actions → General → "Allow all actions and reusable
   workflows" → Save; depois push/Re-run e ler o check.
3. **hf_deploy revisado na branch**: dispara em push na
   `main`/`master` + manual e publica a demo se `HF_TOKEN` e
   `AURION_HF_REPO_ID` existirem (secrets ilegíveis pelo
   conector). Dono cola os dois arquivos de `ci-proposto/`
   pela interface, ou confirma que secrets/vars não existem,
   antes do merge.

## (c) Merge — não feito, por condição do dono

Só com verde lido e hf_deploy revisado. Estado: check 0 e
hf_deploy automático sem correção pelo conector. Ordem
segura segue `checklist-ci-merge.json` (R51).

## (d) Ensaio IFC para visualizador de terceiro

**`ensaio_ifc.py` + `aurion.py ifc-ensaio <arquivo.ifc>`**
sobre o federado 20–51 intacto; aba **Ensaio IFC** (grupo
Projeto): **36 abas em 6 grupos** (maior: Estrutura, 11).
Lê o STEP sem o exportador (parser R47; inválido = recusa
sem clamp, CLI código 2) e julga **10 critérios**:

- **Passam (7/10)**: moldura STEP + IFC4, referências
  (109 entidades), GlobalId único (82), árvore espacial
  (3 agregações, 2 pavimentos), contenção 71/71, unidades
  SI em metro, conjunto de propriedades.
- **Falha nomeada com número (2)**: **0 representações
  geométricas para 71 elementos**; **70 de 71 são proxy
  genérico** — visualizador externo abriria árvore sem
  forma. Correção: sólido/perfil e tipos na fonte, sem
  inventar geometria.
- **Ausência declarada (1)**: abertura em terceiro.
  `registro-abertura-ifc.json` em campo vazio para o dono
  preencher após abrir de verdade. Ensaio local não é
  abertura externa nem certificação buildingSMART (false).

**Índice R52**: **41 folhas** (39 + ENS-01/ENS-02), página
e SHA-256 por folha em teste; PDF A3 **42 páginas**,
245.782 bytes, SHA-256
`97f507b9e157feceb0d85420b3642e63f24e2be077fa6e22c64fdbb0be170adc`,
validado com `pdfinfo` (A3 1190.55×841.89 pt). Matriz par a
par com GUIDs; proxy na viewport, render real; Lavras
10×20 intacta. **Pranchas** A3 1:20 Rev. R52, selo
anteprojeto, RT vazio: ENS-01 prontidão (7/10, falha com
número); ENS-02 registro/merge em campo vazio. Viewport:
ficha "Ensaio IFC — prontidão do arquivo aberto" (41
folhas, 7/10, 0 sólidos/71, ausências, RT 0/21).

## Screenshot

`screenshots/desktop.png` 1440×900, SHA-256
`5fc5cb3ae0c02a6c578c446769af78e3588c0c7f16bf259a4c0a0f4a4e435eb2`,
conferido visualmente: grupos (Projeto ativo), Ensaio IFC
ativa, planta 10×20 inteira, overlay e ficha, Minerva
contida, selo/ART-RRT, OpenStreetMap (ODbL). Viewport do
projeto, não painel.

## Testes

473 passando (`evidencia-testes.txt`): 14 novos R52 +
459 regressão 20–51. Asserções de pacote R50/R51 → 42
páginas R52 e abas visíveis Projeto 9→10 no E2E, hash
exato mantido (índice/aba novos, não enfraquecimento).
E2E: zero erro/rede/bastidor, sem rolagem, planta inteira
(SVG 736×669), abas anteriores intactas.

## Arquivos

`ensaio_ifc.py`, `aurion.py` (CLI `ifc-ensaio`),
`pranchas_rodada52.py`, `pranchas/ENS-01/02-*.svg`,
`indice-ensaio-ifc.csv`, `memoria-ensaio-ifc.md/.json`,
`registro-abertura-ifc.json`, PDF + `manifesto-pdf.json`
R52 (binário local), `propriedades.py`, `gerar_viewport.py`,
`index.html`, `gerar_screenshot.mjs`, testes R50/R51
atualizados, `tests/test_rodada52.py`, evidências, PNG.
Base 20–51 + `identidade/` sem retrabalho. **Push da R52**
no mesmo PR#1 draft (204 arquivos de texto em
`docs/rodada52-26dez/`; PDF/PNG locais), sem merge.

## Pronto comercial (estimativa honesta)

**~79% pronto, falta ~21%** (R51: ~78%, +1 ponto). Prova:
push R51 no PR; bloqueios de CI nomeados com clique/cola
do dono; prontidão IFC virou ensaio repetível com falha
quantificada e registro pronto. Segura o resto: check 0,
hf_deploy automático, sem merge, geometria/tipos ausentes,
abertura externa não registrada, licença/cobrança sem
decisão, SINAPI real 0/5, RT 0/21, certidão/cliente/teste
com usuário ausentes. Prova demonstrável, não prateleira.

**Concorrentes** (referência do dono): Revit
(R$ 10.735/ano) muito à frente em modelagem/famílias/
colaboração — inclusive geometria sólida que nosso IFC
não tem; AltoQi (~R$ 10.704/ano) em cálculo brasileiro e
executivas com RT; Archicad (R$ 8.205–9.652/ano) em
arquitetura/documentação. Aurion avança no pacote aberto
auditável (SBOM, IFC pré-checado com falha nomeada, PDF
com hash, GUID federado, intake que recusa fora da lei) —
sem check/merge/geometria/licença/cliente, segue prova.

## Pendências do dono

Ligar Actions e ler o check; colar workflows de
`ci-proposto/` (403 no conector) ou confirmar secrets
inexistentes; merge só com verde + hf_deploy revisado;
abrir IFC em visualizador e preencher o registro; licença,
cobrança/instalador assinado, assinatura digital; branding
frontend, nomes Topos/Janus; SINAPI real + vínculos + BDI;
RT 21 campos; certidão + cliente real; conferência A3;
teste com usuário. Próximo: geometria sólida/tipos no IFC
ou SINAPI vínculos reais; com Actions, corrigir check por
blocos.

## Descartado

Merge sem verde/hf_deploy corrigido, deploy surpresa,
workflow remascarado, CI verde sem check, geometria
inventada, abertura em terceiro afirmada sem registro,
certificação presumida, licença/cobrança/assinatura
presumidas, executivo sem RT/ART-RRT, conformidade pelo
software, norma copiada/inventada, veredito pelo software,
espelho por disciplina, identidade pessoal, bastidor na
tela, pool/Colab com código do produto, vídeo, dado real/
contato/gasto/deploy de produção.
