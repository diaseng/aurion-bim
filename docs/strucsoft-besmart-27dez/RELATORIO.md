# Fila steel/wood — Strucsoft/Be.Smart executado · Aurion ~98,62% → ~98,63% (falta ~1,37%)

Interface congelada, cobertura atrás da tela. Inspiração Strucsoft
Metal/MWF e Be.Smart Metal (ex-AGACAD) — automação de painelização LSF
sobre o modelo arquitetônico — em engenharia reversa limpa: fluxo público
arquitetura → paredes → painéis/montantes → lista/saída estudado, nada
copiado de tela/texto/dataset/biblioteca/formato proprietário e sem
dependência de Revit. Nada publicado/contatado/gasto, sem merge,
PR #2 intocado, RT vazio, prefeitura NÃO APROVADO.

## Cobertura
Entrada genérica própria em dois caminhos: JSON de arquitetura
(paredes/aberturas validadas, abertura fora da parede recusa nomeada) e
subconjunto IFC STEP declarado (IfcWall/IfcOpeningElement com dimensões
na descrição; sem dimensão = quarentena nomeada, nunca inventada).
Automação: parede dividida em painéis pelo comprimento máximo declarado,
montantes por espaçamento declarado, montante interrompido por abertura
vira montante curto sobre verga/sob peitoril, guias, verga, peitoril e
ombreiras, área líquida e chapas reconciliadas, abertura cruzando junta
de painel nomeada sem mover elemento. Saída genérica própria JSON/CSV
de painéis e peças com GUID determinístico. Normas citadas:
NBR 16970:2022, NBR 14762, NBR 6355, SiNAT 003 — citação + premissa RT
fonte/data; premissa sem fonte recusa nomeada. Preço fora do módulo:
SINAPI sempre por estado no Saturno, BDI do perfil declarado, auditoria RT.

## Prova ensaio declarado
Arquitetura ensaio 2 paredes (8 m com janela+porta, 5 m cega), painel
máx. 3 m, montante 0,40 m: **5 painéis, 59 peças, 141,3002 m lineares,
261,405 kg, 14 chapas, área líquida 33,0701 m²**.
IFC ensaio: 1 parede válida + 1 abertura, 1 parede em quarentena sem
dimensão → **2 painéis, 25 peças, 63,4 m, 117,29 kg**. **12/12 testes OK.**

## Fila steel/wood
mCalcLSF ✓ · Vertex BD ✓ · FRAMECAD ✓ · Strucsoft/Be.Smart ✓ ·
**SEMA madeira — próximo** · cadwork/Dietrich's/hsbcad · MiTek ·
ArchiFrame · residencial/mobile.

Pendentes nomeadas: IFC geométrico completo (extrusão/placement real),
verificação barra/ligação/ancoragem pelo RT, camadas
fechamento/desempenho, folha de montagem por painel, tela→API ao
descongelar, merge/CI/PR #2, cliente.
