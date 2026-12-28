# Aurion interface ligada — staging privado (27/12/2026, ordem do dono 21h48)

## Estado honesto: pacote pronto e provado local; deploy bloqueado por SSH
- Tentativa real nesta sessão: `ssh root@187.102.245.61` (lc-worker-01)
  com host key conferida (`~/.ssh/letscloud_known_hosts`) →
  **Permission denied (publickey)** para root/ubuntu/debian/admin/letscloud.
  A chave de sessão que executou os deploys anteriores não está nesta
  sessão (sem ssh-agent, sem chave em ~/.ssh além da padrão recusada).
  Conector LetsCloud é somente leitura por desenho. **Deploy não
  executado; nenhum sucesso inventado.** Staging atual segue como estava
  (Aurion estático em 127.0.0.1:8081, porta externa testada fechada,
  Harpya/Verilastro intocados).
- Destravar: fornecer a chave SSH pelo fluxo seguro/cofre ou autorizar a
  chave pública desta sessão no servidor pelo console LetsCloud. Depois:
  `./deploy.sh [chave]` neste pacote — um comando.

## Pacote pronto (provado localmente)
- Bundle enxuto: interface ligada + registro + kernels dos 96 pacotes
  (só .py/dados de ensaio ≤2 MB, ~13 MB, sem segredo/dado real;
  ci_local/testes removidos).
- `Dockerfile` python:3.12-slim, usuário não-root, fail-closed
  ALLOW_REAL_DATA=0/BILLING=off; `docker-compose.yml` publica só
  `127.0.0.1:8081`, read-only, cap_drop ALL, no-new-privileges, 1 GB.
- `deploy.sh`: backup inspect + tag rollback da imagem Aurion atual,
  build, troca só do container aurion-staging-app-1, health, smoke,
  ss/docker ps/logs. Não toca Harpya (8080) nem Verilastro (8502/Caddy).
- Smoke local do bundle (mesmo código que sobe): healthz 200,
  info dado_real=false/cobranca=off, **143 ferramentas, 134 ligáveis**,
  **17/17 módulos executando ferramenta real via HTTP, 0 falhas**.
  Docker local indisponível nesta máquina; build roda no servidor.

## Percentual honesto
Aurion segue **~99,04% (falta ~0,96%)**: o pacote fecha o preparo, mas
staging ligado só conta após deploy provado no servidor. Falta: chave
SSH → deploy+smoke remoto+screenshot via túnel, merges/CI, RT/SINAPI
confirmado 0/147, selo oficial, produção TLS/domínio, cliente, Asaas
por último. Selo RT vazio, prefeitura NÃO APROVADO, SINAPI por estado.
