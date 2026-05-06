# Aurion BIM - Security Baseline (v1.0.0)

## 1. Objetivo

Checklist minimo de seguranca para lancamento inicial.

## 2. Baseline de configuracao

- [ ] `AURION_ENV` definido corretamente (`staging`/`prod`)
- [ ] `AURION_ADMIN_TOKEN` definido e forte
- [ ] `AURION_AUDIT_PATH` definido em storage controlado
- [ ] `AURION_BACKUP_PATH` definido em storage controlado
- [ ] `AURION_AUDIT_RETENTION_DAYS` definido conforme politica interna

## 3. Auth/RBAC

- [ ] endpoints administrativos exigem bearer token valido
- [ ] roles administrativos aplicados (`admin`, `operator`, `viewer`)
- [ ] headers de ator/role auditaveis no fluxo administrativo

## 4. Auditoria e rastreabilidade

- [ ] auditoria ativa para `/admin/*`, `/plugins/*`, `/simulation/*`
- [ ] rotacao e retencao de logs ativas
- [ ] leitura administrativa de logs validada (`/admin/audit/logs`)

## 5. Backup e recovery

- [ ] endpoint de backup operacional validado (`POST /admin/system/backup`)
- [ ] endpoint de restore minimo validado (`POST /admin/system/restore`)
- [ ] manifest e checksum presentes nos backups

## 6. Runtime health/integrity

- [ ] `GET /system/health` ok
- [ ] `GET /system/ready` ok
- [ ] `GET /system/integrity` ok
- [ ] `GET /system/metrics/basic` e `/system/metrics/history` ok

## 7. Licensing/Billing

- [ ] `ENABLE_LICENSING_API` habilitada conforme estrategia comercial
- [ ] `ENABLE_ASAAS_BILLING` inicialmente desabilitada por padrao
- [ ] se billing habilitado: `ASAAS_API_KEY` protegido e rotacionavel
- [ ] webhook billing com idempotencia validada em ambiente controlado

## 8. Demo publica

- [ ] demo HF isolada do backend real
- [ ] sem segredos no pacote `demo/hf_space`
- [ ] links oficiais e contato validados

## 9. Gate de validacao

- [ ] `python -m compileall apps tests tools -q`
- [ ] `python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration`
