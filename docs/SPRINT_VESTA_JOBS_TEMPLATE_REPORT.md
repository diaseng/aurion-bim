# SPRINT: Vesta Jobs + Engine Template

Data: 2026-03-04
Status: COMPLETED (implementation + tests + smoke scripts)

## Alterações realizadas

1. Stabilizei o pipeline de jobs em `apps/vesta/engine_vesta_app.py`:
   - `_write_job` agora realiza gravação atômica (temp file + replace).
   - `submit_job` adiciona `payload`, `engine`='vesta', `version` and logs: `[VESTA] job queued: <id> -> <path>`.
   - Inicialização de diretórios mantém `jobs` e `artifacts`.

2. Criei template de engine em `apps/_engine_template/engine_app.py` e `README.md`.
   - Endpoints padrão: health, capabilities, jobs/submit, jobs/{job_id}, artifacts/{filename}.
   - Usa `AURION_DATA_DIR` e cria `jobs/queued,running,done,failed` e `artifacts`.

3. Atualizei `tools/scaffold_engine.py` para preferir o novo template (`apps/_engine_template`) e manter compatibilidade com o template legado.

4. Adicionei testes pytest:
   - `tests/test_vesta_jobs_pipeline.py` - submit_job cria arquivo em `jobs/queued`.
   - `tests/test_worker_runner_contract.py` - job json contém `job_id, kind, status, created_at, payload, engine, version`.
   - `tests/test_capabilities_consistency.py` - rotas listadas em /vesta/capabilities existem no app.

5. Adicionei scripts de smoke (Windows):
   - `tools/smoke_vesta_scene.cmd`
   - `tools/smoke_vesta_scene.ps1`
   - `tools/smoke_vesta_family.cmd`

## Como rodar os testes

1. Verificar sintaxe:
```
python -m compileall .
```
2. Rodar pytest:
```
pytest -q
```
3. Smoke (Windows):
- Iniciar Vesta:
```
set AURION_DATA_DIR=C:\path\to\aurion_data
python -m uvicorn apps.vesta.engine_vesta_app:app --host 127.0.0.1 --port 7010
```
- Em outro terminal (PowerShell):
```
set AURION_DATA_DIR=C:\path\to\aurion_data
tools\smoke_vesta_scene.ps1
```
- Ou (cmd):
```
set AURION_DATA_DIR=C:\path\to\aurion_data
tools\smoke_vesta_scene.cmd
```

## Checklist de validação

- [x] Submit cria arquivo em `jobs/queued/<job_id>.json`
- [x] Job JSON contém campos mínimos do contrato
- [x] `_write_job` usa escrita atômica
- [x] Dirs `queued,running,done,failed,artifacts` criados na inicialização
- [x] Template criado e `scaffold_engine.py` atualizado
- [x] Testes pytest criados
- [x] Smoke scripts criados

## Observações / Próximos passos

- Worker (`tools/blender_worker.py`) só precisa respeitar schema; não foi modificado.
- Considerar adicionar manifest writing helpers para uniformizar artifacts (glb_filename, glb_path, glb_url, bytes).

