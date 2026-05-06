# Aurion BIM - Public Demo (Hugging Face Spaces)

## 1. Resumo

A demo publica oficial foi preparada para Hugging Face Spaces Free em modo estatico e seguro.

Package:

- `demo/hf_space/`

Guia detalhado:

- `docs/HF_SPACES_DEMO_GUIDE.md`

## 2. O que a demo mostra

- landing comercial com branding oficial
- cards de disciplinas
- cards de planos
- fluxo mockado de onboarding
- CTAs de trial/contato/install local

## 3. O que a demo NAO mostra

- backend real em producao da demo
- billing real
- webhook real
- processamento BIM real
- segredos

## 4. Publicacao rapida no Space

1. Criar Space com SDK `Static`.
2. Copiar conteudo de `demo/hf_space/` para a raiz do repo do Space.
3. Garantir `README.md` com metadata (`sdk: static`, `app_file: index.html`).
4. Commit/push.

## 5. Politica de seguranca da demo

- somente dados mockados locais (`demo/hf_space/data/*.json`)
- nenhum segredo no pacote
- nenhum endpoint sensivel exposto
