# Aurion BIM - Deployment Guide (Baseline)

## 1. Objetivo

Este guia define um baseline de deploy para Aurion BIM 1.0.0 sem alterar contratos canonicos.

## 2. Variaveis de ambiente principais

### Runtime/core

- `AURION_ENV`: `dev | staging | prod`
- `AURION_ADMIN_TOKEN`: token bearer para endpoints administrativos
- `AURION_AUDIT_PATH`: path dos logs de auditoria
- `AURION_AUDIT_RETENTION_DAYS`: retencao de auditoria (dias)
- `AURION_BACKUP_PATH`: path dos backups operacionais
- `AURION_METRICS_HISTORY_LIMIT`: limite de amostras em `/system/metrics/history`

### Feature flags

- `AURION_FEATURE_FLAGS`: override global
- `AURION_FEATURE_FLAGS_<ENV>`: override por ambiente (`DEV|STAGING|PROD`)

Flags suportadas:

- `ENABLE_AI` (default `true`)
- `ENABLE_SIMULATION` (default `true`)
- `ENABLE_PLUGINS` (default `true`)
- `ENABLE_LICENSING_API` (default `true`)
- `ENABLE_ASAAS_BILLING` (default `false`)

### Billing SAFE MODE (Asaas)

- `ASAAS_BASE_URL` (default seguro: `https://api.asaas.com/v3`)
- `ASAAS_API_KEY`
- `ASAAS_MOCK_MODE` (forca modo mock)

## 3. Licensing e billing em producao

Licensing canonico:

- `GET /licensing/status`
- `POST /licensing/trial/start`
- `POST /licensing/plan/update`
- `POST /licensing/check`

Billing SAFE MODE:

- manter `ENABLE_ASAAS_BILLING=false` por padrao ate go-live comercial controlado
- habilitar somente com `ASAAS_API_KEY` definido e webhook pipeline validado

## 4. Deploy basico (referencia)

1. Definir variaveis de ambiente no alvo (`staging` ou `prod`).
2. Instalar dependencias Python/Node conforme `docs/INSTALL.md`.
3. Subir backend orchestrator via processo gerenciado (systemd, supervisor, PM2-like ou equivalente).
4. Publicar frontend build estatico ou app server do frontend conforme stack do ambiente.
5. Validar probes:
   - `GET /system/health`
   - `GET /system/ready`
   - `GET /system/integrity`
   - `GET /system/metrics/basic`
6. Validar governanca:
   - RBAC ativo
   - auditoria em path esperado
   - backup/restore operacional disponivel

## 5. Gate de validacao recomendado pre-release

```bash
python -m compileall apps tests tools -q
python tools/pytest_sharded_gate.py --timeout 300 --include-unit --include-integration
```

## 6. Limitacoes deste baseline

- sem orchestracao cloud provider especifica neste documento
- sem topologia multi-tenant completa
- sem observabilidade distribuida completa
