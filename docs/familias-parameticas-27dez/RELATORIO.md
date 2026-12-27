# Fase final — famílias BIM paramétricas + marketing atualizado

Ordem dono 27/12/2026 20:19. Aurion ~98,49% → **~98,50%** (falta ~1,50%, interno, fora de legenda), +0,01 honesto. Interface congelada, cobertura atrás da tela, nada publicado/contatado/gasto, sem merge, PR #2 intocado, RT vazio, prefeitura NÃO APROVADO, SINAPI por estado.

## Famílias geradas (biblioteca própria, sem copiar concorrente)
25 famílias em 17 módulos: parede paginada, porta, janela, pilar, viga, laje, sapata, quadro, ponto luz/tomada, placa FV, vaso, caixa d'água, hidrante, árvore, canteiro, pedra, deck, pergolado, espelho d'água, quadra, via, aspersor, terreno/curvas, cozinha planejada, painel LSF. Cada família: parâmetros, dados para todos os módulos com mesma GUID determinística (hash dos parâmetros), selo RT vazio, preço fora da família (Saturno SINAPI por estado).

## Proxy viewport × modelo render
- Viewport: proxy leve, instancing, batching, LOD, frustum/occlusion culling, billboard longe, quantização só exibição com erro declarado, trim sheets, normal/roughness. DOF/motion blur/bloom forte proibidos na viewport.
- Render: modelo detalhado mesma GUID/hash, PBR procedural, HDRI próprio/licenciado, práticas Jupiter, sombras suaves, AO, refração Naiade, SSS Flora, grade grafite/âmbar. Render de ensaio esquemático declarado, não fotográfico, abaixo de Twinmotion sem inflar.

## Prova ensaio declarado
Cena: 1.274 blocos + 36 árvores + 34 pedras + 56 placas + 96 pontos + deck + lago + 8 módulos cozinha.
Proxy **22.640 tris, 8 draw calls**; sem instancing seriam 1.506 draw calls; render **8.636.440 tris** mesma GUID. Redução proxy **99,74%**. FPS não prometido, medir aparelho real. **10/10 testes OK.**

## Marketing/campanhas
Agente de marketing e plano completo atualizados com fase final, famílias/proxy/render como prova um número por vez, peças rascunho sem publicar, estreias 28–30/12 e meta 30 dias inalteradas, ofertas vigentes mantidas.

## Panorama final do que falta (~1,50%)
Dono/externo: RT confirmar SINAPI 54/147 e tabelas, certidão/selo oficial Lavras, levantamento/sondagem real, catálogos fabricante fonte/data, cliente early adopter, vincular @harpyabrasil, @aurionbim profissional, custo mensal estrutura.
Engenharia: tela→API ao descongelar, merges+CI/PR #2, CDE multiusuário real, MEF não-linear, geometria além AABB, quantitativo federado precificado completo, Minerva corpus licenciado, produção TLS/domínio, gateway/Asaas por último, filas Promob/Hellomob, steel/wood frame e lagos/praias um por vez.
