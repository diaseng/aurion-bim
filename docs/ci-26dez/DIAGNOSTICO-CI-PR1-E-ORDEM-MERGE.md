# CI PR #1 — diagnostico 26/12/2026 (sem merge, sem deploy)

## Estado real conferido via GitHub (26/12/2026 ~12:40 America/Sao_Paulo)
- PR #1 draft, aberto, mergeable_state=clean, head fase0/ci-sem-mascara-glb-gitignore
  em cb05a520 (rodada 48 ja pushada), base main 7b7a9a57, 30 commits, 1903 arquivos.
- get_check_runs: total_count=0. get_status: pending, 0 statuses.
- Repo publico, nao arquivado: minutos de Actions nao sao a causa.
- Workflows presentes na head e na main, triggers corretos:
  build.yml (push main + pull_request + workflow_dispatch),
  node-build.yml (push + pull_request), playwright.yml (pull_request + dispatch),
  python-validate.yml (push + pull_request; head ja sem `|| true`, main ainda com).
  Draft NAO bloqueia pull_request/push. Trigger NAO e a causa.
- Conclusao: GitHub Actions esta desligado no nivel do repositorio (ou workflows
  desabilitados na aba Actions). Nenhum run e criado, nem falho.

## Bloqueio do Muse GitHub App (confirmado nesta data)
- Editar .github/workflows/* retorna 403 Resource not accessible by integration:
  o app nao tem permissao de workflows. Por isso a correcao abaixo precisa do dono
  (ou conceder permissao de workflows ao app na instalacao).

## Passo do dono (2 min, destrava tudo)
1. github.com/diaseng/aurion-bim -> Settings -> Actions -> General ->
   selecionar "Allow all actions and reusable workflows" (se estiver em
   "Disable actions", e essa a causa) e salvar.
2. Aba Actions: se algum workflow aparecer desabilitado, "Enable workflow".
3. Disparar teste: Actions -> Build -> Run workflow na branch
   fase0/ci-sem-mascara-glb-gitignore (ou novo push qualquer na branch).
4. Opcional recomendado: conceder permissao de workflows ao Muse GitHub App
   para as proximas correcoes de CI nao dependerem de edicao manual.

## Correcao pronta para colar em .github/workflows/python-validate.yml
Sem enfraquecer teste: pytest continua obrigatorio e sem mascara; ganha
workflow_dispatch, permissoes minimas, concurrency (cancela run obsoleto),
cache de pip e timeout.

```yaml
name: Python Validate
on:
  push:
  pull_request:
  workflow_dispatch:
permissions:
  contents: read
concurrency:
  group: python-validate-${{ github.ref }}
  cancel-in-progress: true
jobs:
  validate:
    runs-on: ubuntu-latest
    timeout-minutes: 20
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
          cache: pip
      - name: Install dependencies
        run: |
          if [ -f requirements.txt ]; then pip install -r requirements.txt; fi
      - name: Run tests
        run: python -m pytest tests -q
```

## O que esperar quando o Actions ligar (verde nao e garantido)
- Python Validate: pytest esta em requirements.txt; suite local relatada 403
  testes. Risco: testes que dependem de arquivos locais nao versionados.
- Node Build / Build / Playwright: npm install + build + tsc + testes +
  Playwright. Sao os mais provaveis de vermelhar primeiro (frontend grande,
  e2e). Vermelho aqui e verdade aparecendo: corrigir por blocos, nao mascarar.
- hf_deploy.yml: conferir indentacao do bloco env na aba Actions (arquivo pode
  estar invalido; nao bloqueia os outros workflows). Nao disparar deploy.

## Ordem de merge proposta (aguardando aprovacao explicita do dono)
1. Ligar Actions (passo acima) e obter primeira rodada de checks no PR #1.
2. Corrigir vermelhos por blocos na propria branch draft, sem `|| true`,
   sem remover teste, sem scanner enfraquecido.
3. Checks verdes (ou vermelhos nomeados e aceitos pelo dono) -> tirar do draft
   (ready for review) somente com aprovacao.
4. Merge do PR #1 em main somente com aprovacao explicita nomeando o PR;
   metodo sugerido: merge commit (historico das rodadas preservado; squash
   apagaria a trilha de 30 commits). Sem deploy automatico apos merge:
   hf_deploy dispara em push na main — revisar/desabilitar antes do merge
   se nao quiser publicacao no Hugging Face.
5. Pos-merge: conferir checks na main e so entao abrir a proxima branch curta
   por frente, em vez de acumular 1903 arquivos num PR so.
