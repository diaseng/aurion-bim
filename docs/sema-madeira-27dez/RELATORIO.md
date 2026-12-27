# Fila steel/wood — SEMA madeira executado · Aurion ~98,63% → ~98,64% (falta ~1,36%)

Interface congelada, cobertura atrás da tela. Inspiração SEMA
(CAD/CAM de madeira pesada: peças, encaixes, operações de usinagem,
lista de corte) em engenharia reversa limpa: fluxo público
peça → encaixe → operação genérica → lista de corte estudado, nada
copiado de tela/texto/dataset/biblioteca/formato proprietário e sem
gerar arquivo de máquina de terceiro. Nada publicado/contatado/gasto,
sem merge, PR #2 intocado, RT vazio, prefeitura NÃO APROVADO.

## Cobertura
Peças de madeira pesada (pilar/viga/terça/caibro/diagonal/frechal/
montante/travessa) com seção, comprimento e ângulo de corte validados;
encaixes espiga-furo, rabo de andorinha, meia-madeira, entalhe,
cavilha, corte angulado e topo simples, com operações genéricas
próprias por lado do encaixe (espiga na peça A, furo retangular na B,
furo de cavilha, entalhe, rebaixo, corte reto/angulado). Encaixe mais
profundo que a fração de seção declarada pelo RT recusa nomeado, sem
clamp. Lista de corte agrupada seção+comprimento+ângulo, volume,
volume com perda declarada e massa por densidade/espécie declaradas,
GUID determinístico, saída genérica JSON/CSV. Normas citadas:
NBR 7190:2022, NBR 16936:2023, SiNAT 005 — citação + premissa RT
fonte/data, nenhuma tabela paga transcrita; verificação
estrutural/ligação/ancoragem é do RT. Preço fora do módulo: SINAPI
sempre por estado no Saturno, BDI do perfil declarado, auditoria RT.

## Prova ensaio declarado
Pórtico/pergolado ensaio (4 pilares 15×15, 2 vigas 15×25, 7 terças,
4 diagonais 45°): **17 peças, 15 encaixes, 57,6568 m lineares,
1,110305 m³ (1,221336 m³ com perda de 10% declarada), 666,1832 kg**
à densidade de ensaio 600 kg/m³. Operações reconciliadas: espiga 4,
furo retangular 4, furo cavilha 8, entalhe 15, corte reto 13,
corte angulado 4. **9/9 testes OK.**

## Fila steel/wood
mCalcLSF ✓ · Vertex BD ✓ · FRAMECAD ✓ · Strucsoft/Be.Smart ✓ ·
**SEMA madeira ✓** · **cadwork/Dietrich's/hsbcad — próximo** ·
MiTek · ArchiFrame · residencial/mobile.

Pendentes nomeadas: verificação barra/ligação pelo RT, espécie/classe
de resistência e umidade com fonte, folha de montagem por pórtico,
exportação de máquina só com formato aberto/licenciado, tela→API ao
descongelar, merge/CI/PR #2, cliente.
