# Fila steel/wood — cadwork/Dietrich's/hsbcad executado · Aurion ~98,64% → ~98,65% (falta ~1,35%)

Interface congelada, cobertura atrás da tela. Inspiração sequencial
cadwork (nó/eixo 3D → peça → encaixe → fabricação), Dietrich's
(conjunto → lista → saída de máquina) e hsbcad (painel/detalhamento
→ produção) em engenharia reversa limpa de fluxo público: nada
copiado de tela/texto/dataset/biblioteca/formato proprietário.
Nada publicado/contatado/gasto, sem merge, PR #2 intocado, RT vazio,
prefeitura NÃO APROVADO.

## Cobertura
Peça de madeira definida por **eixo 3D** (início/fim) + seção +
referência de orientação da seção; referencial local ortonormal
(x=eixo, y/z=seção), referência paralela ao eixo recusa nomeada,
8 cantos do sólido prismático na mesma GUID (proxy/render).
**Nós** por agrupamento de extremos dentro da tolerância declarada.
**Encaixes** espiga-furo, rabo de andorinha, meia-madeira, entalhe,
cavilha, parafuso e corte angulado posicionados por ponto sobre os
dois eixos: posição ao longo de cada peça, face declarada, ângulo
entre eixos; ponto fora do eixo ou profundidade além da fração de
seção declarada pelo RT recusa nomeada, sem clamp. **Operações
genéricas próprias** por peça (corte de extremidade, marcação,
espiga, furo retangular/cavilha/parafuso, entalhe, rebaixo de rabo)
ordenadas ao longo do eixo. **Conjuntos e painéis** de produção com
volume/massa reconciliados. **Proximidade entre eixos sem encaixe
declarado** vira alerta nomeado. **Intercâmbio XML próprio tipo BTL**
(conceito peça+operações), declarado não-BTL/BTLx, com reimportação
reconciliada; nenhum controlador/máquina prometido. Normas citadas:
NBR 7190:2022, NBR 16936:2023, SiNAT 005 — citação + premissa RT
fonte/data, nenhuma tabela paga transcrita; verificação
estrutural/ligação/ancoragem é do RT. Preço fora do módulo: SINAPI
sempre por estado no Saturno, BDI do perfil declarado, auditoria RT.

## Prova ensaio declarado
Pórtico 3D ensaio (4 pilares, 2 vigas, 2 frechais, 4 diagonais 45°,
1 terça): **13 peças, 18 nós, 20 encaixes, 43,6568 m lineares,
0,990304 m³, 594,1836 kg** à densidade de ensaio 600 kg/m³;
**79 operações** reconciliadas (corte extremidade 26, marcação 13,
entalhe 16, furo cavilha 16, espiga 4, furo retangular 4), zero
alerta de proximidade, XML próprio round-trip 13 peças/79 operações.
**12/12 testes OK.**

## Fila steel/wood
mCalcLSF ✓ · Vertex BD ✓ · FRAMECAD ✓ · Strucsoft/Be.Smart ✓ ·
SEMA madeira ✓ · **cadwork/Dietrich's/hsbcad ✓** · **MiTek — próximo** ·
ArchiFrame · residencial/mobile.

Pendentes nomeadas: conversão BTL/BTLx licenciada validada em
máquina, verificação barra/ligação/ancoragem pelo RT, espécie/
classe/umidade com fonte, folha de montagem por conjunto/painel,
geometria de encaixe além de operação posicionada (sólido recortado),
tela→API ao descongelar, merge/CI/PR #2, cliente.
