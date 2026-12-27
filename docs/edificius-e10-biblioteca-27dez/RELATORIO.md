# E10 Biblioteca objetos externos própria — Aurion ~98,49% → ~98,50% (falta ~1,50%)
Interface congelada, cobertura atrás da tela. Inspiração de fluxo
Edificius/ACCA em engenharia reversa limpa: biblioteca 100% própria,
nenhum asset/tela/texto/dataset de terceiro. Nada publicado/contatado/
gasto, sem merge, PR #2 intocado, RT vazio, prefeitura NÃO APROVADO.

Kernel `aurion_biblioteca_e10.py`: 15 famílias paramétricas exteriores
originais (árvore, arbusto, pedra, banco, luminária poste, pergolado,
deck, guarda-corpo, lixeira, bicicletário, cerca/alambrado,
fonte/cascata, espreguiçadeira, guarda-sol, playground), cada uma com
parâmetros em faixa declarada com unidade (fora da faixa recusa sem
clamp), materiais premissa, fonte/data/licença obrigatórias (ausência
recusa), dados de módulo (luminária alimenta Jupiter, sombra Flora),
proxy leve de viewport (caixa/cilindro/esfera/cruz) e modelo detalhado
de render LOD — proxy sempre mais leve, provado em teste. Preço fora
da biblioteca: SINAPI sempre por estado no orçamento Saturno.

Prova ensaio declarado: cena exterior 141 instâncias em 15 famílias →
viewport 15 draw calls por instancing, 10.928 tris proxy; render
1.709.600 tris detalhados; redução de viewport 99,36%; iluminação
600 W reconciliada para Jupiter; hash determinístico. 12/12 testes OK.

Fila Edificius E1–E10 COMPLETA. Pendentes nomeadas: geometria real
proxy/render por família (hoje tris declarados de ensaio), catálogo de
fabricante com fonte/data/licença, espécies reais Flora, tela→API ao
descongelar, merge/CI/PR #2 do dono, gateway/produção/cliente.
