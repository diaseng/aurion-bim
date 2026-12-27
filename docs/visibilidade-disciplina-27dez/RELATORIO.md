# Visibilidade por disciplina — Aurion ~98,50% → ~98,51% (falta ~1,49%)

Ordem dono 27/12/2026 20:21. Interface congelada, cobertura atrás da tela.
Nada publicado/contatado/gasto, sem merge, PR #2 intocado, RT vazio,
prefeitura NÃO APROVADO, SINAPI por estado com preço fora do módulo.
Técnicas de projeto tipo AltoQi adaptadas em engenharia reversa limpa —
símbolos e biblioteca próprios, nada copiado.

## Regra implementada
Cada disciplina vê **sólidos só os elementos dela** (tubos só no Netuno,
eletrodutos só no Jupiter, dutos só no MEP etc.). **Alvenaria fantasma**
translúcida (alpha 0,18) como guia em todos os módulos; **arquitetura 2D
de base** (porta/janela/escada/cozinha, alpha 0,35) presente na prancha
alheia. Mercurio vê tudo fantasma + marcador de clash sólido; Saturno vê
geometria fantasma e tabela sólida. Ocultar nunca apaga: **clash e
quantitativo seguem federados sobre o modelo completo**.

## Catálogo
56 elementos em 13 módulos, **14 condutos** (eletroduto, eletrocalha,
SPDA, AF/AQ/esgoto/pluvial, incêndio, sprinkler, duto HVAC, gás, cascata,
cabo solar, via), cada um com **símbolo 2D próprio estilo ABNT** para
prancha e **sólido 3D proxy/render** para viewport, mesma GUID.

## Prova ensaio declarado (kitnets 12×25)
Matriz 13×56 completa. Netuno: 7 sólidos, 1 fantasma, 4 base2d, 44 ocultos.
Clash federado detecta **viga×tubo-esgoto** mesmo com a viga oculta na tela
do Netuno, nomeando disciplinas e GUIDs. **14/14 testes OK.**

Pendentes nomeadas: aplicar filtro na tela ao descongelar interface,
símbolos ABNT completos por disciplina com fonte, geometria real além de
AABB no clash, merge/CI/PR #2 do dono, cliente.
