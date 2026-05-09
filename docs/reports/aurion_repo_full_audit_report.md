# AURION REPO FULL AUDIT REPORT — FACTUAL v7

## Método
Auditoria técnica via GitHub API com leitura direta de arquivos confirmados.

## Limitação
A busca indexada do connector GitHub não retornou resultados úteis para code search do repo. Esta auditoria usa leitura direta de arquivos conhecidos/prováveis. Listagem de diretórios não está disponível no conector usado.

## Arquivos auditados

### Infra, build e CI
- package.json
- frontend/package.json
- .github/workflows/build.yml
- .github/workflows/test.yml
- .github/workflows/hf_deploy.yml
- playwright.config.ts
- scripts/ci/package_hf.sh
- scripts/deploy/publish_hf.sh
- scripts/colab/bootstrap_workspace.sh
- notebooks/aurion_oneclick_workspace.ipynb

### Deploy HF demo
- deploy/hf_demo/README.md
- deploy/hf_demo/Dockerfile
- deploy/hf_demo/app.py

### Backend/camada runtime
- backend/main.py — não encontrado por caminho esperado
- backend/app/main.py — não encontrado por caminho esperado
- apps/api/main.py — não encontrado por caminho esperado
- frontend/src/api/demoBackend.ts
- frontend/src/api/base.ts

### Core BIM
- frontend/src/modules/shared/vestaParametricCore.test.ts
- frontend/src/modules/shared/vestaDocumentationEngine.test.ts

### Módulos frontend
- LaresModule.tsx
- NaiadeModule.tsx
- SaturnoModule.tsx
- ToposModule.tsx
- MercurioModule.tsx
- JupiterModule.tsx
- NetunoModule.tsx
- VulcanoModule.tsx
- FloraModule.tsx
- StadiumModule.tsx
- ApoloModule.tsx

### API clients
- frontend/src/api/client.ts
- frontend/src/api/saturno.ts
- frontend/src/api/mercurio.ts
- frontend/src/api/apolo.ts
- frontend/src/api/topos.ts

## Achados confirmados

### Infra
CONFIRMADO:
- monorepo root `aurion-bim`.
- workspace principal `frontend`.
- React/Vite/TypeScript/Vitest/Playwright.
- build demo separado.
- scripts CI para build/test/playwright/HF package.

### GitHub Actions
CONFIRMADO:
- `build.yml` roda npm install, build, typecheck, unit tests, Playwright e upload de artefatos.
- `test.yml` roda unit tests em pull request/workflow dispatch.
- `hf_deploy.yml` empacota demo HF em push/main e publica se `HF_TOKEN` e `AURION_HF_REPO_ID` existirem.

### Playwright
CONFIRMADO:
- `playwright.config.ts` aponta para `frontend/tests/e2e`.
- Web server roda `cd frontend && npm run build && npx vite preview --host 127.0.0.1 --port 4173`.
- BaseURL `http://127.0.0.1:4173`.
- Report HTML em `frontend/tests/e2e/artifacts/playwright-report`.

NÃO CONFIRMADO:
- Specs E2E concretas, porque os nomes testados não foram localizados e o conector não permite listagem de diretório.

### API client central
CONFIRMADO:
- resolve base URL.
- cache GET seletivo.
- modo demo/public demo.
- mock browser demo backend.
- restrições de endpoint em demo.
- sessão pública via header `X-Aurion-Demo-Session`.
- sanitização de erros para superfície de produto.
- fallback local runtime em `localhost/127.0.0.1:8000` fora do modo demo.

### Browser demo backend
CONFIRMADO:
- `frontend/src/api/demoBackend.ts` implementa backend mockado no navegador.
- Estado por sessão via `stateBySession`.
- Catálogo demo reduzido com Vesta, Lares e Naiade.
- Usa Vesta Parametric Core real no browser.
- Implementa rotas de saúde/licenciamento/catálogo.
- Implementa várias rotas Vesta: scene summary, views, solver, grips, transform, split e CRUD de entidades.
- Implementa budget demo com quantidades reais e preços mockados.

CLASSIFICAÇÃO:
- Demo pública pode funcionar como aplicação frontend com browser-backend robusto.
- Isso permite fluxo de demonstração sem backend de produção.
- Não substitui backend servidor real para produção.

### HF demo server
CONFIRMADO:
- `deploy/hf_demo` é um Hugging Face Space Docker.
- `Dockerfile` usa `python:3.11-slim`, instala `requirements.txt`, expõe porta 7860 e roda `uvicorn app:app`.
- `app.py` usa FastAPI, CORS, static files, runtime config e estado por sessão.
- Implementa endpoints demo para health, reset, catalog, licensing, Vesta walls, Lares furniture, Naiade pools/spas/water-features, Topos terrain/excavation e feedback.
- README declara explicitamente que é uma demo pública reduzida, sem engines privadas, APIs de produção, credenciais ou fonte completa.

CLASSIFICAÇÃO:
- Existe backend servidor FastAPI para a demo HF.
- Ele é deliberadamente reduzido e público.
- Ainda não é backend de produção do Aurion completo.

### Backend servidor de produção
NÃO CONFIRMADO:
- `backend/main.py` não localizado.
- `backend/app/main.py` não localizado.
- `apps/api/main.py` não localizado.
- Pode existir em outro caminho não localizado pela ausência de listagem/índice, mas não há evidência factual nesta auditoria.

### Vesta Core BIM
FORTEMENTE CONFIRMADO:
- family/type/instance.
- dependency graph.
- propagation engine.
- hosted openings.
- walls with relations.
- floor generation.
- roof generation.
- constraints.
- type batching/debounce.
- model validation.
- IFC semantics.

### Documentation Engine
CONFIRMADO:
- planta corte 1.20m.
- seções.
- elevações.
- cotas.
- quantitativos.
- sheet preview.
- validation with VIEW INCONSISTENCY.

### 12 módulos canônicos
CONFIRMADO:
Todos os 12 módulos canônicos têm implementação frontend concreta ou engine/teste relevante.

### HF demo package/deploy
CONFIRMADO:
- package script roda `npm install`.
- build demo com env `VITE_AURION_APP_MODE=demo` e `VITE_AURION_PUBLIC_DEMO=true`.
- copia `frontend/dist` para deploy target.
- escreve `aurion-runtime-config.js` em modo public_demo.
- bloqueia arquivos secret-like antes do pacote.
- publish script chama `huggingface_hub.HfApi().upload_folder` para repo tipo `space`.
- publish sai sem erro se token/repo id ausentes, gerando pacote local apenas.

### Colab workspace
CONFIRMADO:
- bootstrap monta Drive se necessário.
- instala git/curl/rsync/ssh/node/code-server.
- clona/sincroniza repo.
- usa npm ci.
- instala Playwright Chromium.
- instala extensões VSCode.
- roda preview.
- inicia code-server.
- imprime links Colab.
- salva/restaura estado.
- notebook `aurion_oneclick_workspace.ipynb` monta Drive, configura `AURION_CLOUD_ROOT` e chama `scripts/colab/bootstrap_workspace.sh` local ou baixado do GitHub.

## Não confirmado ainda
Ainda precisa de auditoria direta:
- backend servidor real de produção / rotas completas.
- arquivos API para Lares/Naiade/Jupiter/Netuno/Vulcano/Flora/Stadium, se existirem separados.
- E2E specs concretas.
- execução real no runtime.

## Diagnóstico atualizado
Aurion tem produto frontend amplo, contratos API formais, core BIM Vesta real, demo browser-backend robusta, backend FastAPI reduzido para HF demo, scripts HF, scripts Colab, notebook one-click e workflows CI/HF. A demo pública pode rodar sem backend de produção. Para produção completa, o maior gap factual é localizar/confirmar backend servidor real e specs E2E concretas.

## Próxima auditoria recomendada
1. Rodar auditoria local no Colab com `find . -maxdepth 4` para localizar backend/specs.
2. Rodar `npm run build`, `npm test`, `npx playwright test`.
3. Validar Space HF publicado.
4. Criar uma issue/roadmap para backend produção, se não existir.