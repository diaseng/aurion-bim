# Aurion interface ligada — staging privado (27/12/2026, noite)

## Estado: deploy executado e provado no servidor
- Chave vinculada no console LetsCloud; SSH só com identidade explícita
  (`-i ~/.ssh/id_ed25519 -o IdentitiesOnly=yes`) em root@187.102.245.61
  (lc-worker-01), host key conferida.
- Backup/rollback: inspect salvo e tag `aurion-staging:rollback-*` da
  imagem anterior antes da troca. Primeira tentativa falhou por
  permissão de diretório no COPY do Dockerfile; rollback automático
  restaurou o Aurion anterior saudável; Dockerfile corrigido
  (`chmod -R a+rX`) e redeploy concluído.
- Container `aurion-staging-app-1` (imagem aurion-staging-ligada-app)
  **healthy**, publica só `127.0.0.1:8081->8081/tcp`; porta pública
  8081 testada de fora: fechada/timeout. Acesso só por túnel SSH.
- Harpya (127.0.0.1:8080, healthy) e Verilastro/Caddy intocados.
  Sem instância nova, gasto, produção pública; billing/dado real off.

## Prova remota (no servidor)
- `GET /healthz` 200 `{"status":"ok"}`.
- `GET /api/info`: ambiente staging-privado, dado_real=false,
  cobranca=off, registro **143 ferramentas, 134 ligáveis, 9 sem
  kernel**, 17 módulos, 96 pacotes, 47 candidatos; SINAPI MG
  2026-11 sem desoneração, seleção 54/147, confirmado RT 0/147;
  selo RT vazio 0/21, prefeitura NÃO APROVADO.
- Smoke remoto: **17/17 módulos executando ferramenta real via HTTP,
  200 em todos, 0 falhas** (Apolo, Biblioteca, Flora, Hermes,
  Jupiter, Lares, Mercurio, Minerva, Muros, Naiade, Netuno, Normas,
  Saturno, Stadium, Topos, Vesta, Vulcano).
- Screenshot da viewport via túnel SSH conferida visualmente:
  `evidencia/viewport-staging-ligada.png` — 17 módulos no topo,
  ferramenta Vesta ligada à API, selo RT vazio, SINAPI MG no rodapé.
- Logs do container vazios (servidor sem log de acesso); healthcheck
  Docker healthy.

## Percentual honesto
Aurion **~99,04% → ~99,09% (falta ~0,91%)**: item staging ligado
fechado. Falta: merges/CI, RT/SINAPI confirmado 0/147, selo oficial,
catálogos licenciados, editor gestual maduro, produção TLS/domínio,
cliente 0, Asaas por último. Selo RT vazio, prefeitura NÃO APROVADO,
SINAPI sempre por estado.
