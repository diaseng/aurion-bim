# Fila steel/wood — FRAMECAD executado · Aurion ~98,61% → ~98,62% (falta ~1,38%)

Interface congelada, cobertura atrás da tela. Inspiração FRAMECAD
(planta 2D → painel → perfiladeira de bobina) em engenharia reversa
limpa — fluxo público estudado, nada copiado de tela/texto/dataset/
biblioteca/formato proprietário. Nada publicado/contatado/gasto, sem
merge, PR #2 intocado, RT vazio, prefeitura NÃO APROVADO.

## Cobertura
Planta 2D (paredes com aberturas) → painéis LSF por comprimento máximo
declarado: guias, montantes no espaçamento declarado, verga/peitoril/
ombreiras/montantes curtos por abertura, lista de corte reconciliada,
parafusos por nó declarado. Bobina: kg/m pela largura desenvolvida ×
espessura × densidade declaradas, consumo com perda e kerf declarados,
bobinas por massa declarada, recusa bobina estreita para o perfil.
Máquina genérica própria JSON/CSV de operações neutras — desbobinar/
endireitar, puncionar furo de serviço no passo declarado, cortar no
comprimento, etiquetar. Pós-processador de fabricante é ausência
declarada, nenhum formato proprietário gerado.
Normas citadas: NBR 16970:2022, NBR 14762, NBR 6355, SiNAT 003 —
citação + premissa RT fonte/data; premissa sem fonte recusa nomeada.
Quantitativo para Saturno, preço fora do módulo — SINAPI sempre por
estado, BDI perfil declarado, auditoria RT.

## Prova ensaio declarado
Planta 2 paredes (8 m com janela+porta, 6 m lisa), altura 2,8 m,
montante 0,40 m, painel máx. 3,0 m: **5 painéis, 65 peças,
160,1002 m lineares, 208 parafusos**. Perfil Ue90 ensaio
1,4915 kg/m: **massa peças 238,789 kg, consumo bobina 165,0332 m /
246,147 kg, 1 bobina** de 1.000 kg declarada. Máquina genérica:
**305 operações, 110 furos de serviço**. **12/12 testes OK.**

## Fila steel/wood
mCalcLSF ✓ · Vertex BD ✓ · FRAMECAD ✓ · **Strucsoft/Be.Smart —
próximo** · SEMA · cadwork/Dietrich's/hsbcad · MiTek · ArchiFrame ·
residencial/mobile.

Pendentes nomeadas: dimensionamento barra/ligação/ancoragem pelo RT,
camadas fechamento/desempenho, otimização de corte da bobina por
estoque real, pós-processador de máquina da fábrica, tela→API ao
descongelar, merge/CI/PR #2, cliente.
