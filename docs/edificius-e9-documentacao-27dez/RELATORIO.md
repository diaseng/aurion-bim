# E9 Documentação terreno/pranchas — Aurion ~98,48% → ~98,49% (falta ~1,51%)
Interface congelada, cobertura atrás da tela. Inspiração de fluxo
Edificius/ACCA em engenharia reversa limpa, nada copiado de
tela/texto/dataset/biblioteca. Nada publicado/contatado/gasto, sem merge,
PR #2 intocado, RT vazio, prefeitura NÃO APROVADO.

Kernel `aurion_documentacao_e9.py`: pranchas terreno (TOP), paisagismo
(PAI), vias (VIA), lago/praia (PIS) e compatibilização exterior (CMP) do
mesmo modelo federado, mesmo GUID entre pranchas, vista geométrica ensaio
declarada em polilinhas (curvas de nível, plataforma, canteiro, eixo da
via, contorno do lago), selo Lavras genérico declarado (modelo oficial
não localizado), caixa prefeitura vazia NÃO APROVADO, RT/ART-RRT vazios,
norte com referência declarada verdadeiro|magnético|projeto (magnético
exige declinação+fonte+data; projeto exige ângulo+declarante+data;
mistura sem conversão recusada no seletor Apolo), lista de pranchas
CSV/JSON, manifesto SHA-256, export SVG por prancha + PDF conjunto +
DXF ASCII R12 com POLYLINE por camada (DWG não gerado, declarado).
Recusas sem clamp: RT/prefeitura preenchidos, status sem NÃO APROVADO,
código fora do prefixo, GUID órfão/duplicado, formato/escala inválidos,
kitnets/multifamiliar 10x20 citando LC 156/2008 Anexo III.

Prova ensaio declarado kitnets 12x25 exterior (números E1-E7): 5 pranchas
A1 (TOP/PAI/VIA/CMP 1:100, PIS 1:50), 12 elementos documentados,
0 sem prancha, 5 GUIDs em várias pranchas (plataforma TOP-0004 em
TOP/VIA/CMP), hash do modelo f3ef8ef1… determinístico, norte verdadeiro
com coordenadas ausência declarada. 10/10 testes OK.

Prancha não carrega preço; SINAPI sempre por estado quando orçamento
acompanha (E8 MG). Pendentes nomeadas: vista geométrica real do modelo
(hoje polilinha ensaio declarada), modelo oficial do selo Lavras, DWG
binário convertido/conferido pelo RT, biblioteca de símbolos ABNT
completa, coordenadas/declinação reais do lote, tela→API ao descongelar,
merge/CI/PR #2 do dono, gateway/produção/cliente.
Próximo E10 biblioteca objetos externos própria.
