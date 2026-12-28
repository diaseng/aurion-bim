# Matriz dores de interface — clean-room (28/12/2026)

Pesquisa pública (suporte Autodesk, notas AltoQi, fóruns/reviews SketchUp,
Archicad, Edificius). Nenhum código, layout, ícone ou texto copiado: só a
dor nomeada vira solução própria do Aurion.

| Dor pública | Quem sofre | Solução Aurion (tela→API) |
|---|---|---|
| Lentidão: warnings acumulados recomputam, famílias pesadas repetidas, CAD importado/explodido, vistas demais | Revit, Edificius (modelos grandes) | `ux.warnings` ordenado por severidade com ação; `ux.performance` modo leve (sem grade fina/rótulos) + dica da causa real |
| Muitos cliques / achar comando em ribbon gigante | Revit, Archicad avançado, AltoQi | Paleta Ctrl+K `ux.busca`: sem acento, por token/prefixo/atalho/id sobre os 294 comandos; Enter executa |
| Famílias: pesadas, recarregar demora, tipos confusos | Revit | Favoritos/recentes + busca por família na seleção inteligente (`texto`/`similar`); editor de família já existia (gestual) |
| Pranchas: selo/margem quebram, folha sem vista, fallback p/ CAD no carimbo | AltoQi, Revit | Warning "folha sem vista" com botão que monta; template já cria vistas+folha+tabela |
| Warnings: lista enorme sem prioridade nem ação | Revit | `ux.warnings`: alta/média/baixa, duplicado exato, fora do lote 10×20, cada um com comando executável |
| Seleção: caixa perde itens, similar/hospedados difíceis | AltoQi, SketchUp (aninhados) | `ux.selecao-inteligente`: categoria/módulo/nível/texto/similar/hospedados/com-warning/inverter |
| Templates: começar do zero, template pesado herdado | Todos | `ux.templates` enxutos dentro do zoneamento de Lavras (10×20 unifamiliar; 12×25 misto/kitnet; reforma por fases) |
| Colaboração: central lenta, workset travado sem aviso | Revit, Archicad Teamwork | Warning de workset reservado acionável (já no modelo) + autosave/recuperação; central multiusuário de produção segue lacuna nomeada |
| Aprendizado: curva íngreme no avançado, suporte lento, fallback p/ ferramenta antiga | AltoQi, Archicad, Edificius | `ux.onboarding` verificado no modelo (8 passos), `ux.ajuda-modulo` nos 17 módulos com primeiro passo executável |
| Perder trabalho: queda ao imprimir/abrir, salvar lento | AltoQi, Revit | `ux.autosave` a cada 60s + hash, banner de recuperação, erro de tela oferece recuperar |
| Acessibilidade/personalização fracas | Geral | `ux.acessibilidade` (contraste, fonte 11–20, foco visível, alvo ≥28px, reduced-motion), `ux.layout` salvo, `ux.atalho-custom` com conflito nomeado |

Fontes públicas consultadas em 28/12/2026: suporte Autodesk (lentidão de
modelo/famílias), documentação AltoQi Builder/Eberick (atualizações 2026-02/
2026-05, JTBD), fórum SketchUp, reviews G2/SaaSHub Archicad/Edificius.
