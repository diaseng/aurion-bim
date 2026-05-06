# START HERE — Aurion BIM

## Quick Start

1. Instalar ambiente:
   - Python 3.10+
   - pip install -r requirements.txt

2. Rodar backend:
   - python apps/api/public_api.py
   - ou docker-compose up

3. Rodar testes:
   - pytest -q tests/

4. Rodar smoke tests:
   - python tools/smoke_full_platform.py

## Estrutura do Projeto

- apps/: engines, AI, plugins, auth, billing, metrics
- tests/: testes unitários e integração
- tools/: pipelines e smoke tests
- sdk/: SDK Python
- docs/: documentação
- deploy/: deployment Docker

## Como adicionar novos módulos

- Criar pasta em apps/<modulo>/
- Implementar funções principais
- Criar testes em tests/
- Documentar em docs/

## Como rodar pipelines

- Usar scripts em tools/
- Exemplo: python tools/smoke_full_platform.py

## SAFE MODE

- Não alterar contratos ou schemas existentes
- Usar os.path.join e os.makedirs(..., exist_ok=True)
- Testes offline, sem servidores

Documentação completa: docs/AURION_MASTER_DEV_DOCUMENT.md
