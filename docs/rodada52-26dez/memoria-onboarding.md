# Primeiro projeto e CI — rodada 51

Versao 0.51.0-anteprojeto · 35 abas · 39 folhas · PDF 40 paginas A3.

Anteprojeto; selo RT vazio. CI nao afirmado: check runs 0, Actions desligado (clique do dono).

## Ordem de merge
- 1. Dono liga Actions (passo acima) e aprova a proposta de workflow (python-validate com cache/timeout/permissions; hf_deploy so manual) ou mantem os atuais sabendo do disparo na main.
- 2. Push da proposta na branch draft (permissao de workflows do app pode dar 403: nesse caso o dono cola os dois arquivos de ci-proposto/ pela interface).
- 3. Primeiro check run lido: vermelho esperado na primeira rodada; corrigir por blocos na fonte, nunca remascarar (sem || true, sem continue-on-error).
- 4. Checks verdes ou vermelhos nomeados e aceitos pelo dono, um a um (build/node/playwright/python/test).
- 5. Conferir HF_TOKEN/AURION_HF_REPO_ID: se existirem e hf_deploy seguir automatico, o merge publica a demo.
- 6. So entao merge do PR#1 com aprovacao explicita nomeada do dono; sem auto-merge.

## Ausencias declaradas
- intake de cliente real e certidao de zoneamento (cliente/prefeitura; exemplo ficticio 10x20 nao e levantamento)
- GitHub Actions ligado, primeiro check lido e merge do PR#1 (clique e aprovacao do dono; CI nao afirmado)
- revisao do hf_deploy.yml antes do merge: dispara em push na main e publica se HF_TOKEN e AURION_HF_REPO_ID estiverem definidos (proposta: so manual, dono decide)
- licenca, cobranca, assinatura digital, viewer de terceiro, SINAPI real e BDI (dono/terceiros, R49/R50)
- 21 campos do RT (0/21), ART/RRT e teste com usuario real
