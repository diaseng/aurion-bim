# Auditoria OA documentação — item 5 fila OA (27/12/2026)

Fonte pública: OA de "Documentação" do Projeto Construa Brasil, uso do
BIM geração de documentação, plataformas Archicad × Revit (ANTAC/ENEBIM,
artigo Objetos de Aprendizagem BIM do Projeto Construa Brasil; canal
GT TIC ANTAC). Engenharia reversa limpa de fluxo: nenhuma tela/texto/
dataset/biblioteca/template de Archicad/Revit copiado ou baixado.
Licença dos datasets não confirmada, nada baixado.

Mapa objetivo → operação → Aurion documentação:
modelo federado → vistas por disciplina (planta/corte/detalhe) →
pranchas com código/formato/escala/revisão → selo/carimbo → lista de
pranchas → revisão controlada → exportação PDF/CAD → entrega.

Lacuna que o fluxo pedia: conjunto de pranchas por disciplina com o
mesmo GUID do modelo, selo honesto e lista reconciliada com hash —
antes havia pranchas soltas (DAP/DXF Lavras) sem o conjunto OA fechado.
Cobertura atrás da tela congelada em `aurion_documentacao_oa.py`:
9 pranchas A1 1:100, 148 elementos documentados, 0 sem prancha,
PDF/DXF/SVG + lista CSV/JSON + manifesto SHA-256.

Regras mantidas: selo Lavras genérico declarado (modelo oficial não
localizado), caixa da prefeitura vazia NÃO APROVADO, RT vazio 0/21,
DWG não gerado (DXF ASCII R12 aberto), kitnets 10×20 recusado citando
LC 156/2008 Anexo III. SINAPI não entra em prancha; orçamento que
acompanha segue a regra permanente do dono: SINAPI sempre por estado.
