# AURION REPO FULL AUDIT REPORT — FACTUAL v5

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

## Não confirmado ainda
Ainda precisa de auditoria direta:
- backend real / rotas implementadas.
- arquivos API para Lares/Naiade/Jupiter/Netuno/Vulcano/Flora/Stadium, se existirem separados.
- E2E specs concretas.
- deploy HF repository contents.
- notebooks Colab.
- execução real no runtime.

## Diagnóstico
Aurion tem superfície frontend ampla, contratos API formais, core BIM Vesta real, scripts HF, scripts Colab e workflows CI/HF. O risco atual não é ausência de produto, mas confirmar execução end-to-end do backend, existência dos specs E2E e deploy real publicado.

## Próxima auditoria recomendada
1. Localizar backend por caminhos prováveis.
2. Localizar specs E2E por nomes reais ou índice.
3. Ler deploy/hf_demo ou deploy/hf_space_publish.
4. Ler notebooks.
5. Rodar validações no Colab/runtime quando disponível.