# SPRINT 124 — Auditoria de Segurança (Demo Companheiro)

**Alvo:** `demo/sprint124_web_mvp/` (React CRA + FastAPI + MongoDB)
**Escopo:** apenas o Web MVP companheiro. O produto real (`frontend/`, `apps/`, `engines/`) NÃO foi auditado nesta sprint.
**Data:** 2026-02
**Verdict inicial:** ❌ FAIL — 1 HIGH + 1 MEDIUM + 3 hardening

---

## Achados

| ID       | Severidade | Descrição                                                     | Status    |
|----------|-----------|---------------------------------------------------------------|-----------|
| SEC-001  | HIGH      | Nenhuma autenticação em `/api/projects*` — CRUD anônimo       | ⏳ ABERTO — decisão de arquitetura |
| SEC-002  | MEDIUM    | Payloads ilimitados permitem DoS                              | ✅ CORRIGIDO |
| HARD-01  | LOW/P3    | CORS wildcard + `allow_credentials=True`                      | ✅ CORRIGIDO |
| HARD-02  | LOW/P3    | `saturno_report` KeyError em geometria malformada             | ✅ CORRIGIDO |
| HARD-03  | LOW/P3    | Deps não-usadas (`python-jose`, `passlib`, `bcrypt`, `pyjwt`) | ⏸ MANTIDO — necessário para SEC-001 futuro |
| —        | —         | Extra: `project_id` sem validação de formato UUID             | ✅ CORRIGIDO |

---

## Correções aplicadas neste PR

### SEC-002 · Limite de tamanho de payload (DoS mitigation)
- `backend/server.py` — `ProjectData` agora usa `conlist(..., max_length=5000)` para walls/doors/windows/furniture/pools/decks/outdoor, e `max_length=50` para levels.
- Requisições com `walls` > 5000 elementos retornam **HTTP 422** (validado).

### HARD-01 · CORS restrito
- `backend/.env` — `CORS_ORIGINS` mudou de `"*"` para a URL real do frontend.
- `backend/server.py` — middleware agora usa `allow_credentials=False`, métodos e headers explícitos (não wildcard).

### HARD-02 · Validação de geometria em Saturno
- Novo helper `_pt()` valida silenciosamente pontos `{x, y}` antes do cálculo.
- Paredes malformadas são **ignoradas** ao invés de crashar o endpoint com KeyError/500.

### Extra · Validação de UUID no path
- Novo helper `_validate_id()` rejeita qualquer `project_id` que não seja um UUID canônico.
- Aplicado em `GET/PUT/DELETE /api/projects/{project_id}` e `GET /api/projects/{project_id}/saturno`.
- IDs malformados agora retornam **HTTP 400** ao invés de 404 tardio.

### Validação executada (curl)

```bash
# 1. UUID inválido → 400 (antes retornava 404 tardio)
$ curl -w "%{http_code}" /api/projects/not-a-uuid
{"detail":"ID de projeto inválido"} 400

# 2. Payload > 5000 elementos → 422 (antes: 200, aceitava)
$ curl -X PUT /api/projects/{id} -d '{"data":{"walls":[<5001 items>]...}}'
HTTP 422

# 3. Geometria malformada → agora ignora (antes: 500)
$ curl /api/projects/{id}/saturno
{"quantities":{...,"wall_length_m":1.0},...}  # ignora walls sem a/b válidos

# 4. Happy path ainda funciona
wall_length_m: 8.0, total BRL: 1440.0
```

---

## Achado em aberto — SEC-001 (auth)

**Não foi corrigido neste PR pois exige decisão arquitetural:**

Opções apresentadas ao product owner:
- **(a) JWT custom** — email + senha, ownership por projeto, brute-force protection
- **(b) Emergent-managed Google Auth** — login social, sem gestão de senhas
- **(c) Aceitar o risco** — MVP é apenas demo pública, dados são efêmeros

**Recomendação técnica:** (a) ou (b) antes de qualquer publicação em Hugging Face Spaces com CTA para leads reais. Para uso interno/POC, (c) é aceitável desde que:
- Nenhum PII seja armazenado
- Dados sejam considerados descartáveis
- O banco não seja compartilhado com o produto real

## HARD-03 · Deps não-usadas

Mantidas em `requirements.txt` (`python-jose`, `passlib`, `bcrypt`, `pyjwt`) por serem pré-requisito da implementação futura de SEC-001. Serão consumidas na próxima sprint quando o auth for definido.

---

## Confirmações positivas (não são vulnerabilidades)

- ✅ Sem NoSQL injection — path params são strings tipadas
- ✅ Sem XSS — React auto-escapa; nenhum `dangerouslySetInnerHTML`
- ✅ Sem secrets em código — `.env` só tem localhost Mongo
- ✅ Sem CSRF exploitable — sem cookies/sessão

---

## Referência do relatório do agente

- Framework: OWASP Top 10 2025 (A01, A04), OWASP API 2023 (API4, API5), CWE-862, CWE-770, CWE-400, CWE-942, CWE-755, CWE-1104
- Executor: security_audit_agent (read-only static analysis; live exploitation não realizada)
