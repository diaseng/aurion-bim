# Auditoria OA nº 9 — Colaboração em CDE (Construa Brasil)

Fonte pública consultada 27/12/2026: avaliação dos OAs BIM do Projeto
Construa Brasil (ANTAC/SBTIC 2025) — OA 9 "Colaboração em CDE",
competências colaboração de projeto e gerenciamento de fluxo de
trabalho, plataformas AltoQi Visus Collab × Trimble Connect.
https://eventos.antac.org.br/sbtic/article/download/7565/5890/34264

Engenharia reversa limpa de fluxo, um candidato por vez: nada de
tela, texto, dataset ou biblioteca copiados/baixados.

## Mapa objetivo → operação → lacuna → cobertura

| Objetivo OA | Operação | Lacuna Aurion | Cobertura item 8 |
|---|---|---|---|
| Conta do escritório | usuários e papéis | conta sem papéis por disciplina | 5 papéis, permissão por disciplina, recusa nomeada |
| Fluxo de trabalho | estados do documento | sem WIP/compartilhado/publicado | máquina de estados, publicar só admin/RT |
| Versões | histórico sem sobrescrever | versão sem encadeamento | hash SHA-256 encadeado, duplicado recusado |
| Comunicação | comentários no modelo | BCF só no clash (item 3) | tópico BCF por GUID de elemento + versão do documento |
| Compartilhamento | acesso externo controlado | sem consentimento registrado | consentimento com finalidade, por versão, revogável |
| Rastreabilidade | quem fez o quê | trilha parcial | auditoria append-only com hash encadeado verificável |

Limites honestos: ensaio só com usuários fictícios, dado real
bloqueado; sem servidor multiusuário real, sem .bcfzip round-trip,
sem notificação; tela de conta/CDE ao descongelar interface.
