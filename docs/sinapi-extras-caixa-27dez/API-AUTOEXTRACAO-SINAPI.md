# API local de autoextração SINAPI — Aurion BIM

A CAIXA não publica API oficial do SINAPI. Esta é a API do Aurion,
local e privada, sobre o ZIP mensal oficial que o dono baixa no
navegador e entrega por upload ou inbox. Autoextração aqui é pipeline
determinístico: conferir hash e layout, ingerir as UFs, vincular os
147 elementos, revalidar decisões do RT e publicar manifesto e
cobertura internamente. Nada de scraping da consulta web, nada de
contorno de robots.

## Subir (staging privado, loopback)

```bash
AURION_SINAPI_TOKENS_JSON='{"<token>":"owner"}' \
python3 aurion_sinapi_api.py servir --dados ./dados-sinapi --porta 8766
```

Bind só em loopback nesta camada. Expor fora pede proxy com TLS e a
conta do backend. Token nunca vai para o repositório: vem do cofre
para a variável de ambiente da instância.

## Rotas

| Rota | Papel | O que faz |
|---|---|---|
| `GET /healthz` | — | vida do processo |
| `GET /v1/sinapi/status` | viewer+ | mês, UFs, hash, fingerprint, cobertura confirmada, gatilhos |
| `GET /v1/sinapi/ufs` | viewer+ | cobertura por UF: localidade, encargos, com/sem preço, origem C/CR, %AS |
| `GET /v1/sinapi/metodologia` | viewer+ | metodologia CAIXA/IBGE com grau de fonte |
| `GET /v1/sinapi/atualizacao` | viewer+ | gatilhos mensais e próximas tentativas (10/13/16) |
| `GET /v1/sinapi/fila-rt?uf=MG` | viewer+ | fila v2 importável da UF, sem preço |
| `GET /v1/sinapi/progresso?uf=MG` | viewer+ | cobertura por prioridade/categoria |
| `POST /v1/sinapi/ingestoes?ufs=MG,SP&nome=SINAPI-2026-11-formato-xlsx.zip` | editor+ | corpo = ZIP oficial; idempotente por mês+sha+UFs |
| `POST /v1/sinapi/inbox?ufs=MG` | editor+ | processa ZIPs da inbox do dono |
| `POST /v1/sinapi/decisoes?uf=MG&aplicar=0` | editor+ | corpo = CSV da fila; dry-run por padrão, `aplicar=1` atômico |
| `POST /v1/sinapi/orcamentos` | editor+ | JSON com UF, regime e BDI declarados + elementos do modelo |

## Regras que a API impõe

- Layout divergente do baseline: recusa 409 antes de gravar.
  Aceitar layout novo é ato explícito (`X-Aceitar-Layout-Novo: sim`),
  depois de conferir o mapeamento item a item.
- Mesmo arquivo de novo: no-op auditado. Retificação do mesmo mês:
  versão nova ao lado da antiga; de-para cujo código sumiu, mudou ou
  perdeu preço no regime confirmado fica suspenso até o RT decidir.
- Nenhuma resposta leva tabela de preços. Preço só em item de
  orçamento com vínculo confirmado vigente. Ausência é declarada,
  nunca zero nem preço de outra UF.
- Orçamento exige UF da obra, regime e BDI declarados pelo
  profissional. A fila em branco não confirma nada.
- Cron mensal é proposta (`cron.example`), não está instalado.

## CLI equivalente

```bash
python3 aurion_sinapi_api.py ingerir <zip-oficial> --ufs MG,SP --dados ./dados-sinapi
python3 aurion_sinapi_api.py inbox --ufs MG --dados ./dados-sinapi
python3 aurion_sinapi_api.py status --dados ./dados-sinapi
python3 aurion_sinapi_api.py atualizacao --dados ./dados-sinapi
```

## Extras Caixa (27/12/2026, rodada sinapi-extras-caixa)

`aurion_sinapi_extras.py` + 5 rotas de leitura (viewer/editor/owner):
`GET /v1/sinapi/extras`, `GET /v1/sinapi/composicao-analitica?codigo=&expandir=1`,
`GET /v1/sinapi/familia?insumo=&uf=`, `GET /v1/sinapi/mao-de-obra?codigo=&uf=&regime=`,
`GET /v1/sinapi/manutencoes?codigo=`. Referência técnica sem preço:
estrutura/coeficiente da composição analítica (aba "Analítico";
"Analítico com Custo" recusada), família + coeficiente CR por UF,
% mão de obra por UF/regime, manutenções do mês, aferição AF_MM/AAAA
nomeada (caderno não baixado/redistribuído). Mês divergente entre
arquivos recusa; extra ausente é ausência declarada no manifesto.
