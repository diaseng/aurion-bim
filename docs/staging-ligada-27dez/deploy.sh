#!/usr/bin/env bash
# Deploy staging privado Aurion ligada — rodar com acesso SSH ao lc-worker-01.
# Uso: ./deploy.sh [chave_ssh]   (sem senha, sem porta pública)
set -euo pipefail
HOST=root@187.102.245.61
SSH=(ssh -o BatchMode=yes -o IdentitiesOnly=yes -o UserKnownHostsFile="$HOME/.ssh/letscloud_known_hosts")
[ $# -ge 1 ] && SSH+=(-i "$1")
cd "$(dirname "$0")"
tar czf /tmp/aurion-staging-ligada.tgz Dockerfile docker-compose.yml smoke.py app
scp -o BatchMode=yes -o IdentitiesOnly=yes -o UserKnownHostsFile="$HOME/.ssh/letscloud_known_hosts" ${1:+-i "$1"} /tmp/aurion-staging-ligada.tgz "$HOST:/tmp/"
"${SSH[@]}" "$HOST" bash -s <<'REMOTE'
set -euo pipefail
TS=$(date +%Y%m%d-%H%M%S)
# backup/rollback do Aurion atual (não toca Harpya/Verilastro)
docker inspect aurion-staging-app-1 > /root/aurion-backup-$TS.json 2>/dev/null || true
IMG=$(docker inspect -f '{{.Image}}' aurion-staging-app-1 2>/dev/null || true)
[ -n "$IMG" ] && docker tag "$IMG" aurion-staging:rollback-$TS && echo "rollback: aurion-staging:rollback-$TS"
mkdir -p /opt/aurion-staging-ligada && cd /opt/aurion-staging-ligada
tar xzf /tmp/aurion-staging-ligada.tgz
docker compose build
rollback() {
  echo "ROLLBACK aurion-staging:rollback-$TS" >&2
  docker rm -f aurion-staging-app-1 2>/dev/null || true
  docker run -d --name aurion-staging-app-1 --restart unless-stopped \
    -e ALLOW_REAL_DATA=0 -e AURION_ENV=staging -e BILLING=off -e HOST=0.0.0.0 -e PORT=8080 \
    -p 127.0.0.1:8081:8080 "aurion-staging:rollback-$TS" >/dev/null
  for i in $(seq 1 30); do curl -sf http://127.0.0.1:8081/healthz >/dev/null && break; sleep 2; done
  curl -sf http://127.0.0.1:8081/healthz; echo
}
docker rm -f aurion-staging-app-1 2>/dev/null || true
if ! docker compose up -d; then rollback; exit 1; fi
OK=0
for i in $(seq 1 30); do if curl -sf http://127.0.0.1:8081/healthz >/dev/null; then OK=1; break; fi; sleep 2; done
if [ "$OK" != 1 ]; then docker logs --tail 50 aurion-staging-app-1 || true; rollback; exit 1; fi
curl -sf http://127.0.0.1:8081/healthz; echo
if ! python3 smoke.py http://127.0.0.1:8081; then docker logs --tail 50 aurion-staging-app-1 || true; rollback; exit 1; fi
ss -ltn | grep 8081
docker ps --filter name=aurion-staging --format '{{.Names}} {{.Ports}} {{.Status}}'
docker logs --tail 20 aurion-staging-app-1
REMOTE
echo "OK staging privado. Acesso: ssh -L 8081:127.0.0.1:8081 $HOST"
