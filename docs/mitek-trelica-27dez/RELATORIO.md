# Fila steel/wood — MiTek treliça/painel fábrica executado · Aurion ~98,65% → ~98,66% (falta ~1,34%)

Interface congelada, cobertura atrás da tela. Inspiração MiTek SAPPHIRE
(treliça/painel de fábrica: geometria → nós → barras → chapas
conectoras → lista de corte → montagem em gabarito) em engenharia
reversa limpa de fluxo público: nada copiado de tela/texto/dataset/
biblioteca/formato proprietário, nenhuma chapa/dente/capacidade de
fabricante embutida. Nada publicado/contatado/gasto, sem merge,
PR #2 intocado, RT vazio, prefeitura NÃO APROVADO.

## Cobertura
Gerador de treliça de madeira fink/how/pratt/paralela por vão, altura
e painéis pares: nós (apoio/banzo inferior/banzo superior/cumeeira),
barras com papel, comprimento, ângulo de corte e seção, GUID
determinístico por barra e pela treliça. **Chapa conectora só com
premissa do RT declarada com fonte/data** (dimensão, espessura,
material, área mínima por nó, dois lados); sem premissa, sem fonte
ou área abaixo do mínimo do RT recusa nomeada, sem clamp — o
software não dimensiona a ligação nem dá veredito. Lista de corte
agrupada papel+seção+comprimento+ângulo reconciliada com as barras
e repetições (CSV/JSON). Folha de montagem com pontos de gabarito
(x,y por nó), nós com chapa, sequência de montagem e hash;
contraventamento/ancoragem só com premissa RT, sem ela ausência
declarada. Volume, perda declarada, massa por densidade declarada,
área de chapas. Normas citadas: NBR 7190:2022, NBR 16936:2023,
SiNAT 005 — citação + premissa RT, nenhuma tabela paga transcrita;
verificação estrutural/ligação/ancoragem é do RT. Preço fora do
módulo: SINAPI sempre por estado no Saturno, BDI do perfil
declarado, auditoria RT.

## Prova ensaio declarado
Treliça fink vão 8,0 m, altura 2,0 m, 8 painéis, chapa de ensaio
declarada 0,15×0,20 m (não é tabela de fabricante): **20 nós,
35 barras, 16 nós com chapa, 42,7132 m lineares, 0,255927 m³
(0,281519 m³ com perda de 10% declarada), 153,5559 kg** à
densidade de ensaio 600 kg/m³, área de chapas 0,96 m²; 9 repetições
= 2,303339 m³. Lista de corte e folha de montagem reconciliadas.
**11/11 testes OK.**

## Fila steel/wood
mCalcLSF ✓ · Vertex BD ✓ · FRAMECAD ✓ · Strucsoft/Be.Smart ✓ ·
SEMA madeira ✓ · cadwork/Dietrich's/hsbcad ✓ · **MiTek ✓** ·
**ArchiFrame residencial — próximo** · residencial/mobile.

Pendentes nomeadas: verificação barra/ligação/ancoragem e
contraventamento pelo RT, chapa/capacidade de fabricante com
fonte/data/licença, espécie/classe/umidade com fonte, painel de
parede/piso de fábrica, saída de máquina só formato aberto/
licenciado, tela→API ao descongelar, merge/CI/PR #2, cliente.
