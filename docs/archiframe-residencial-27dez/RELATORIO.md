# Fila steel/wood — ArchiFrame residencial executado · Aurion ~98,66% → ~98,67% (falta ~1,33%)

Interface congelada, cobertura atrás da tela. Inspiração ArchiFrame
(automação residencial de frame a partir de paredes/lajes/telhado do
modelo arquitetônico) em engenharia reversa limpa: fluxo público
parede → montantes/guias/vergas automáticos → painel → lista de
corte estudado, nada copiado de tela/texto/dataset/biblioteca/formato
proprietário. Nada publicado/contatado/gasto, sem merge, PR #2
intocado, RT vazio, prefeitura NÃO APROVADO.

## Cobertura
Parede wood frame ou light steel frame gera automaticamente guia
inferior/superior, montantes na grade de espaçamento declarado,
montantes de apoio e reforço nas bordas de abertura, verga e
contraverga (janela), montantes curtos sob peitoril; abertura fora
da parede e vão de montante acima do espaçamento declarado recusam
nomeado, sem clamp. Piso gera barrotes na grade; telhado gera
caibros nas duas águas por inclinação declarada e cumeeira. Painéis
por parede com área e contagem reconciliadas, lista de corte
agrupada seção+comprimento+tipo, volume/perda/massa por premissa
fonte/data, GUID determinístico, saída genérica JSON/CSV. Normas
citadas: NBR 16936:2023, NBR 16970:2022, NBR 7190:2022 — citação +
premissa RT; nenhuma tabela paga transcrita, verificação
estrutural/ligação/ancoragem é do RT. Preço fora do módulo: SINAPI
sempre por estado no Saturno, BDI do perfil declarado, auditoria RT.

## Prova ensaio declarado
Casa ensaio 8×6 m, pé-direito 2,8 m, 4 paredes (3 wood frame,
1 light steel frame), 2 janelas + 1 porta, piso e telhado 30°:
**116 peças, 4 painéis, 420,27306 m lineares, 1,702106 m³
(1,838274 m³ com perda de 8% declarada), 851,053 kg** à densidade
de ensaio 500 kg/m³. Por tipo: montante 49, caibro 30, barrote 11,
apoio/reforço 6+6, guias 4+4, verga 3, contraverga 2, cumeeira 1.
**9/9 testes OK.**

## Fila steel/wood + residencial
mCalcLSF ✓ · Vertex BD ✓ · FRAMECAD ✓ · Strucsoft/Be.Smart ✓ ·
SEMA ✓ · cadwork/Dietrich's/hsbcad ✓ · MiTek ✓ ·
**ArchiFrame residencial ✓** · **residencial/mobile — próximo
sequencial: Chief Architect → Medeek → Plan7 → Wood Framing
Planner**, um candidato por vez, engenharia reversa limpa.

Pendentes nomeadas: verificação barra/ligação/ancoragem pelo RT,
folha de montagem por painel, camadas de fechamento/desempenho,
exportação de máquina só com formato aberto/licenciado, tela→API
ao descongelar, merge/CI/PR #2, cliente.
