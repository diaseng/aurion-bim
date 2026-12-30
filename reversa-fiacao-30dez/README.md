# Reversa limpa — fiação UI/API + profundidade (continuação 2, 30/12/2026)

Código original clean-room (conceitos públicos genéricos, stdlib),
branch sem merge. Rotas/handlers reais (`reversa/api.py`, WSGI) +
painel mínimo por produto (`reversa/painel.py`, sem botão falso) +
profundidade (`reversa/profundidade.py`): laminado ABD completo e
falha declarada, IFC geométrico extrudado, nesting irregular côncavo,
SubD curvatura/convergência/OBJ.

Rodar: `cd reversa-fiacao-30dez && python3 -m unittest discover -s reversa/tests`
(38/38) · servir local: `python3 -m reversa.server 8765` (127.0.0.1).

Limites: lançamento segurado; Verilastro 31/12 não antecipado (status
segurado, sem billing/dado real); DWG binário e B-rep livre = lacuna;
merge dentro do código do produto e produção = decisão posterior.
