# Auditoria Pool Studio/Vip3D — engenharia reversa limpa (27/12/2026)

Candidato 1 da fila lagos/praias. Só fontes públicas, resumo curto com atribuição;
nada copiado de tela, texto, dataset ou biblioteca. Um candidato por vez.

## Fluxo público auditado
Structure Studios posiciona Pool Studio para projeto/venda de piscina customizada
e Vip3D para documentação de construção e visualização avançada. Recursos
públicos citados: piscina/spa/lago forma livre, contorno de profundidade
customizável, perfil lateral de profundidade, water features (cascata, sheer
descent, deck jets, bubblers), koi pond, área/perímetro e cálculos, plano de
construção cotado com cortes e takeoff de materiais, exportação DXF/PDF,
spec sheets automáticas (Vip3D), símbolo de norte automático, importação de
planta/AutoCAD. Preço público dez/2026: Pool Studio US$147/mês (US$1.497/ano),
Vip3D US$1.997/ano, +US$95 setup — confirmar no fornecedor.

Fontes consultadas 27/12/2026:
- https://www.structurestudios.com/landscape-design-software-and-pool-design-software-pricing-compare
- https://plan7architect.com/best-pool-design-software-cla1/
- https://appgradeo.com/blog/best-pool-design-software/

## Mapa objetivo → operação → lacuna Naiade → cobertura
| Fluxo concorrente | Lacuna antes | Cobertura atrás da tela |
|---|---|---|
| Contorno de profundidade | só batimetria IDW/volume (E5) | faixas de profundidade com área/% reconciliadas |
| Perfil lateral de profundidade | ausente | perfil ao longo de eixo, dentro/fora nomeado |
| Borda infinita | ausente | transbordo por vertedouro premissa + tanque compensação |
| Cascata/water feature | vazão declarada solta (E5) | cascata dimensionada por largura/lâmina/queda premissa |
| Plano cotado | prancha exterior genérica (E9) | plano cotado SVG com cotas por aresta + DXF contorno |
| Takeoff | orçamento E8 sem item lago detalhado | quantitativo revestimento/borda/escavação, preço SINAPI por estado fora |
| Spec sheet | ausente | resumo JSON com premissas/hash (ensaio declarado) |

## Não adotado
Render fotorrealista/VR como prova técnica, biblioteca de assets do concorrente,
preço fechado sem SINAPI por estado, equivalência prometida sem prova.
Estrutura/impermeabilização/qualidade da água seguem RT/norma com fonte.
