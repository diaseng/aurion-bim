# Item 8 fila OA — Colaboração CDE conta/PDM (27/12/2026)

Aurion ~98,39% → ~98,40% (falta ~1,60%), +0,01 honesto, atrás da
tela congelada (index sha256 843f1772… idêntico, UI intocada).
Último item: **fila OA 1–8 completa**. RT 0/21 selo vazio, zero
cliente, dado real bloqueado (ensaio fictício), nada
publicado/contatado/gasto, Asaas por último, PR #2 intocado,
SINAPI por estado permanente.

Auditoria OA nº 9 Colaboração em CDE (Visus Collab × Trimble
Connect nas fontes), engenharia reversa limpa, nada copiado.

Kernel `aurion_cde_oa.py`: conta do escritório com 5 papéis
(admin/projetista/RT/cliente leitura/convidado) e permissão por
disciplina; documentos versionados com hash SHA-256 encadeado,
versão nova nunca sobrescreve e conteúdo idêntico recusa; estados
wip → compartilhado → publicado → arquivado, publicar só
admin/RT; comentários estilo BCF ligados a GUID de elemento e à
versão do documento; compartilhamento só com consentimento
registrado com finalidade, válido para a versão consentida e
revogável; trilha de auditoria append-only com hash encadeado,
adulteração detectada em teste.

Prova fictícia declarada: 4 usuários, modelo kitnets 12×25 com
2 versões publicado pelo RT, prancha em wip, 1 tópico BCF com
2 comentários, consentimento ativo e envio ao cliente leitura,
13 eventos de trilha íntegra. **12/12 testes OK.**

Pendentes nomeadas: servidor multiusuário real/autenticação,
.bcfzip round-trip, notificações, tela conta/CDE ao descongelar,
dado real só com decisão separada, merge/CI/PR #2, gateway/
produção/cliente. Panorama completo em PANORAMA-FALTA-AURION.md.
