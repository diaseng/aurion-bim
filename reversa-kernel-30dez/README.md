# Reversa limpa — kernel aproximado + merge interno provado (continuação 3, 30/12/2026)

Código original clean-room (conceitos públicos clássicos, stdlib),
branch sem merge. Kernel SDF/CSG amostrado (`reversa/kernel.py`):
marching tetrahedra, clash de malha BVH, B-spline/NURBS com desvio
medido, IFC faceted B-rep, nesting ângulo livre; adaptadores dos 3
produtos chamam o kernel; 22 rotas WSGI + painéis sem botão falso.

Rodar: `cd reversa-kernel-30dez && python3 -m unittest discover -s reversa/tests`
(54/54) · servir local: `python3 -m reversa.server 8765` (127.0.0.1).

Limites: lançamento segurado; Verilastro 31/12 não antecipado (status
segurado, sem billing/dado real); DWG binário e B-rep analítico livre
= lacuna (kernel é aproximação declarada); merge dentro do código
nativo do produto e produção = decisão posterior.
