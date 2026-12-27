#!/usr/bin/env python3
"""Prova real da API de autoextração SINAPI (27/12/2026).

Ingere o ZIP mensal oficial CAIXA 11/2026 já em disco nas 27 UFs pela
API nova (serviço + HTTP loopback com papéis), prova idempotência,
fila RT 111 linhas sem preço, orçamento 0 precificado sem confirmação
e gatilhos mensais. Dados em diretório temporário: a base oficial não
é copiada para a saída nem redistribuída. Cobertura real segue 0/147,
RT 0/21, Asaas off, interface congelada intacta, cron não instalado.
"""
import hashlib
import json
import tempfile
import threading
import time
import urllib.request
from datetime import date
from pathlib import Path

import aurion_sinapi_api as api
import aurion_sinapi_uf as ufmod

BASE = Path(__file__).resolve().parent
SAIDA = BASE / "saida-exemplo"
SAIDA.mkdir(exist_ok=True)
ZIP_OFICIAL = (BASE.parent / "kernel-federado-25dez-noite" / "sinapi" /
               "SINAPI-2026-11-formato-xlsx.zip")


def gravar(nome, obj):
    (SAIDA / nome).write_text(
        json.dumps(obj, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8")


if not ZIP_OFICIAL.exists():
    estado = {"estado_real": "AUSÊNCIA DECLARADA — ZIP oficial SINAPI "
                             "não encontrado em disco; nada baixado, "
                             "nenhum preço inventado",
              "cobertura_confirmada": "0/147", "selo": api.SELO}
    gravar("estado.json", estado)
    print(json.dumps(estado, ensure_ascii=False))
    raise SystemExit(0)

data = ZIP_OFICIAL.read_bytes()
sha = hashlib.sha256(data).hexdigest()

with tempfile.TemporaryDirectory() as tmp:
    svc = api.ServicoSinapi(Path(tmp) / "dados-sinapi",
                            hoje=lambda: date(2026, 12, 27))
    t0 = time.time()
    ing = svc.ingerir(ZIP_OFICIAL.name, data,
                      ufs=sorted(ufmod.UFS_INFO))
    t_ing = round(time.time() - t0, 2)
    noop = svc.ingerir(ZIP_OFICIAL.name, data, ufs=["MG"])
    status = svc.status()
    atualizacao = svc.atualizacao()
    fila_csv = svc.fila_csv("MG")
    progresso = svc.progresso("MG")
    orc = svc.orcamento({
        "uf": "MG", "regime": "sem_desoneracao",
        "bdi": {"ac": "0.04", "df": "0.01", "r": "0.01",
                "sg": "0.005", "l": "0.07", "tributos": "0.08"},
        "elementos": [
            {"guid": "ex-parede-1", "elemento_id": "fam64-961927d835",
             "quantidade": "46,71"},
            {"guid": "ex-porta-1", "elemento_id": "arq-porta-giro-90"},
            {"guid": "ex-tubo-1", "elemento_id": "net-tubo-agua-fria",
             "quantidade": 1250, "unidade": "cm"}]})
    decisoes_branco = svc.decisoes("MG", fila_csv, aplicar=True)

    # HTTP loopback com papéis sobre o mesmo serviço.
    srv = api.criar_servidor(svc, porta=0, tokens={
        "viewer-teste": "viewer", "editor-teste": "editor"})
    porta = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    def req(metodo, rota, token=None, corpo=None):
        r = urllib.request.Request(f"http://127.0.0.1:{porta}{rota}",
                                   method=metodo, data=corpo)
        if token:
            r.add_header("Authorization", f"Bearer {token}")
        try:
            with urllib.request.urlopen(r, timeout=15) as resp:
                return resp.status, resp.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()

    http = {
        "healthz": req("GET", "/healthz")[0],
        "status_sem_token": req("GET", "/v1/sinapi/status")[0],
        "status_viewer": req("GET", "/v1/sinapi/status",
                             "viewer-teste")[0],
        "ufs_viewer": req("GET", "/v1/sinapi/ufs", "viewer-teste")[0],
        "atualizacao_viewer": req("GET", "/v1/sinapi/atualizacao",
                                  "viewer-teste")[0],
        "fila_rt_mg_linhas": len(
            req("GET", "/v1/sinapi/fila-rt?uf=MG",
                "viewer-teste")[1].splitlines()) - 1,
        "ingestao_viewer_recusada": req(
            "POST", "/v1/sinapi/ingestoes?ufs=MG&nome=" +
            ZIP_OFICIAL.name, "viewer-teste", data)[0],
        "ingestao_editor_noop": req(
            "POST", "/v1/sinapi/ingestoes?ufs=MG&nome=" +
            ZIP_OFICIAL.name, "editor-teste", data)[0],
        "rota_inexistente": req("GET", "/v1/sinapi/nada",
                                "viewer-teste")[0],
    }
    srv.shutdown()
    srv.server_close()
    svc.fechar()

gravar("ingestao-27-ufs.json", {
    k: ing[k] for k in ("resultado", "chave", "mes", "sha256", "ufs",
                        "layout_fingerprint", "retificacao",
                        "avisos_localidade", "aviso", "selo")})
gravar("cobertura-27-ufs.json", ing["cobertura_por_uf"])
gravar("status.json", status)
gravar("atualizacao.json", atualizacao)
gravar("progresso-fila-mg.json", progresso)
gravar("orcamento-sem-confirmacao.json", orc)
gravar("http-smoke.json", http)

estado = {
    "arquivo_oficial": {"nome": ZIP_OFICIAL.name, "sha256": sha,
                        "procedencia": "ZIP mensal oficial CAIXA em "
                                       "disco desde 25/12/2026; nada "
                                       "baixado nesta sprint"},
    "ingestao_api": {"resultado": ing["resultado"], "mes": ing["mes"],
                     "ufs": len(ing["ufs"]),
                     "tempo_s_27_ufs_uma_passagem": t_ing,
                     "mg_registros": ing["cobertura_por_uf"]["MG"]
                     ["contagens"],
                     "reingestao_mg": noop["resultado"],
                     "vinculo_mg": ing["vinculo_147_por_uf"]["MG"]
                     ["resumo_vinculos"],
                     "cobertura_confirmada_mg":
                         ing["vinculo_147_por_uf"]["MG"]
                         ["cobertura_confirmada"]},
    "fila_rt_mg": {"linhas": len(fila_csv.splitlines()) - 1,
                   "importacao_em_branco": {
                       k: decisoes_branco[k] for k in
                       ("linhas_csv", "em_branco_ignoradas",
                        "aplicadas", "erros")},
                   "cobertura_apos": decisoes_branco
                   ["cobertura_depois"]["cobertura"]},
    "orcamento_sem_confirmacao": {
        k: orc[k] for k in ("cobertura_itens", "subtotal_precificado",
                            "fonte", "uf_obra", "regime_declarado")},
    "atualizacao": {"gatilhos": atualizacao["gatilhos"],
                    "proximas_tentativas":
                        atualizacao["proximas_tentativas"],
                    "cron": atualizacao["cron"]},
    "http_loopback": http,
    "estado_real": {"cobertura_confirmada": "0/147 (0/111 mapeáveis)",
                    "rt": "selo vazio 0/21", "cliente": 0,
                    "asaas": "desligado",
                    "proximo_ato": "RT decide na fila; dono aprova "
                                   "cron/deploy staging"},
    "interface_congelada_sha256": hashlib.sha256(
        (BASE / "index.html").read_bytes()).hexdigest(),
}
gravar("estado.json", estado)
print(json.dumps(estado, ensure_ascii=False, indent=2))
