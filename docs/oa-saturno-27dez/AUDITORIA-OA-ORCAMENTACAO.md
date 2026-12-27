# Auditoria OA orçamentação — item 4 fila OA (27/12/2026)

Fonte pública: OA nº 8 do Projeto Construa Brasil, escopo
"Orçamentação", uso do BIM estimativa de custos, competência
quantificação e simulação, plataformas AltoQi Visus Cost × OrçaFascio
(ANTAC/ENEBIM, artigo Objetos de Aprendizagem BIM do Projeto Construa
Brasil). Engenharia reversa limpa de fluxo: nenhum tela/texto/dataset/
biblioteca de Visus/OrçaFascio copiado ou baixado.

Mapa objetivo → operação → Aurion Saturno:
quantitativo do modelo federado (GUID/módulo) → vínculo com composição
de custo → preço de base oficial → orçamento com curva ABC e BDI →
relatório/exportação → revisão.

Lacuna que a tela/fluxo pedia: fechar quantitativo→composição→preço
sem perder origem, com auditoria do RT e export. Cobertura atrás da
tela congelada em `aurion_saturno_oa.py`, reusando o circuito SINAPI
XLS/auditoria RT já lançado (R$ 9.484,09 parcial).

## Regra permanente do dono — SINAPI por estado (27/12/2026 19:45)

"Lembre sempre SINAPI por estado": preço sempre da UF do projeto,
regime declarado, data-base declarada; nunca preço nacional genérico
nem UF trocada. Cada linha do orçamento e da auditoria XLS carrega
UF+regime+data-base+fonte; divergência recusa a linha em quarentena
nomeada, sem conversão e sem média entre UFs. Vale para Saturno,
importação XLS, auditoria RT e marketing.
