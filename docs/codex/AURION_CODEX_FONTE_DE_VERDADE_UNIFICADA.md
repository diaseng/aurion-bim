# AURION CODEX - FONTE DE VERDADE UNIFICADA

Data base: 2026-03-11  
Modo: SAFE MODE  
Escopo canonicamente suportado: contratos HTTP extraidos do codigo em `apps/**`

## 1) Objetivo

Este documento e o ponto de entrada canonicamente tecnico da documentacao Codex do Aurion BIM.

A fonte primaria de verdade e o codigo real em `apps/**`, com extracao automatica por script:
- `tools/extract_fastapi_endpoints.py`

Todos os documentos derivados devem ser tratados como apoio e nunca como contrato tecnico primario.

## 2) Dominios principais

A extracao canonica classifica endpoints nos dominios:
- `runtime`
- `admin`
- `plugins`
- `simulation`
- `projects`
- `registry`
- `ai`
- `urban`
- `engines`

## 3) Artefatos canonicos gerados

Gerados automaticamente em `docs/codex/GERADO/`:
- `fastapi_endpoints.json` (indice canonico estruturado)
- `runtime_endpoints.md`
- `admin_endpoints.md`
- `plugins_endpoints.md`
- `simulation_endpoints.md`
- `projects_endpoints.md`
- `registry_endpoints.md`
- `ai_endpoints.md`
- `urban_endpoints.md`
- `engines_endpoints.md`

## 4) Arquitetura documental

Camada canonicamente tecnica:
1. Codigo em `apps/**`
2. Extracao automatica (`tools/extract_fastapi_endpoints.py`)
3. Artefatos em `docs/codex/GERADO/*`
4. Este documento como indice unificado

Camada derivada (nao canonica, sujeita a ruido):
- `docs/codex/AURION_MODULOS_E_FUNCOES.md`
- `docs/codex/AURION_TABELA_MESTRA_MODULOS_ENDPOINTS.md`
- `docs/codex/AURION_TABELA_MESTRA_MODULOS_ENDPOINTS.csv`

## 5) Processo de atualizacao

1. Regenerar endpoint map:

```bash
python tools/extract_fastapi_endpoints.py
```

2. Checar drift documentacao x codigo:

```bash
python tools/check_doc_code_drift.py
```

3. Para CI com falha em divergencia:

```bash
python tools/check_doc_code_drift.py --fail-on-drift
```

## 6) Regras de uso

- Contratos de API devem ser validados no JSON gerado.
- Atualizacao manual de endpoint em documento derivado nao substitui geracao automatica.
- Em caso de divergencia, prevalece o codigo.

## 7) Limitacoes atuais

- A extracao e estatica (AST), sem executar servidores.
- Endpoints dinamicos complexos podem aparecer com placeholders.
- Arquivos legados em `apps/` continuam sendo parte do inventario ate limpeza de codigo obsoleto.
