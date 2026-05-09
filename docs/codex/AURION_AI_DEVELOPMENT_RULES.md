# AURION AI DEVELOPMENT RULES

## Regras absolutas
- Produto real é a fonte da verdade.
- HF demo é build derivado.
- Nunca criar demo paralela.
- GitHub é source of truth.
- Colab é runtime oficial.
- Toda mudança relevante precisa de relatório.
- Separar IMPLEMENTADO / PARCIAL / PLANEJADO.
- Preservar ProjectStore central.
- 2D = edição; 3D = visualização.
- Nenhuma ação pode falhar silenciosamente.

## Ritual antes de cada sprint
1. git status
2. git remote -v
3. git branch --show-current
4. git fetch origin
5. validar tree limpa
6. ler bíblia canônica
7. ler roadmap relevante

## Regras de implementação
- Mudanças pequenas e auditáveis.
- Não reescrever módulos sem motivo.
- Não mascarar bug estrutural com fallback sem relatório.
- Se demo falhar, corrigir no produto real.
- Preservar testes.

## QA obrigatório
- build
- typecheck
- tests
- E2E quando aplicável
- smoke de produto

## Regras para IA
- preferir evidência do repo
- não tratar prompts antigos como verdade final
- documentar decisões arquiteturais
