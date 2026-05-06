# Aurion BIM - Launch Checklist (v1.0.0)

## 1. Produto

- [ ] VERSION definido como `Aurion BIM 1.0.0`
- [ ] release notes publicadas (`docs/RELEASE_NOTES_v1.md`)
- [ ] overview de produto publicado (`docs/PRODUCT_OVERVIEW.md`)

## 2. Runtime/backend

- [ ] endpoints canonicos de projetos, plugins, simulacao e licensing verificados
- [ ] probes de runtime (`health`, `ready`, `integrity`, `metrics`) verificados
- [ ] RBAC e auditoria ativos
- [ ] backup/restore operacional validado

## 3. Comercial SaaS

- [ ] Product Hub renderizando planos e disciplinas
- [ ] licensing backend respondendo status/trial/update/check
- [ ] billing SAFE MODE revisado (flag e fallback)

## 4. Frontend e UX

- [ ] branding oficial aplicado
- [ ] bloco legal/comercial visivel
- [ ] fallback previsivel quando licensing/billing estiver indisponivel

## 5. Demo publica

- [ ] demo HF estaticamente publicavel (`demo/hf_space`)
- [ ] sem backend real, sem segredos, sem checkout real na demo
- [ ] docs de demo atualizadas (`docs/DEMO.md`, `docs/HF_SPACES_DEMO_GUIDE.md`)

## 6. Seguranca

- [ ] checklist de `docs/SECURITY_BASELINE.md` aprovado
- [ ] token admin e variaveis sensiveis revisados
- [ ] paths de auditoria/backup revisados

## 7. Qualidade e validacao

- [ ] `python -m compileall apps tests tools -q` PASS
- [ ] `python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration` PASS

## 8. Comunicacao de lancamento

- [ ] mensagem de release para usuarios internos
- [ ] notas de limitacoes conhecidas explicitas
- [ ] plano de suporte inicial definido (contato/comercial/tecnico)
