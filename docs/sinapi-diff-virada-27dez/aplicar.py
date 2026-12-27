#!/usr/bin/env python3
"""Prova real do diff entre meses + prévia de virada SINAPI (27/12/2026).

Ingere o ZIP mensal oficial CAIXA 11/2026 já em disco (MG) pela API,
prova auto-diff zero sobre os 15.795 registros reais, prévia dry-run
da primeira versão (ausência de mês anterior declarada, impacto na
fila RT calculado sem gravar), diff de retificação em fixture
sintética rotulada e rotas HTTP de leitura com papéis. Dados em
diretório temporário: a base oficial não é copiada nem redistribuída,
nenhuma saída leva preço. Cobertura real segue 0/147, RT 0/21, Asaas
off, interface congelada intacta, cron não instalado.
"""
import hashlib
import io
import json
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import zipfile
from datetime import date
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(BASE / "tests"))
import aurion_sinapi_api as api
import aurion_sinapi_diff as diffmod
from test_sinapi_api import zip_variante
from test_sinapi_uf import zip_fixture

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
resumo = {"arquivo_oficial": ZIP_OFICIAL.name, "sha256": sha}

with tempfile.TemporaryDirectory() as tmp:
    svc = api.ServicoSinapi(Path(tmp) / "dados-sinapi",
                            hoje=lambda: date(2026, 12, 27))
    t0 = time.time()
    ing = svc.ingerir(ZIP_OFICIAL.name, data, ufs=["MG"])
    resumo["ingestao_mg_s"] = round(time.time() - t0, 2)
    resumo["chave"] = ing["chave"]
    resumo["cobertura_confirmada_mg"] = \
        ing["vinculo_147_por_uf"]["MG"]["cobertura_confirmada"]

    # Auto-diff da base real contra ela mesma: zero em tudo.
    ingerida_mg = svc._resultado_ativa()["por_uf"]["MG"]
    t0 = time.time()
    auto = diffmod.diff_bases(ingerida_mg, ingerida_mg)
    resumo["auto_diff_mg_s"] = round(time.time() - t0, 2)
    resumo["auto_diff"] = {
        "tipo_virada": auto["tipo_virada"],
        "registros": auto["de"]["registros"],
        "entraram": auto["codigos"]["entraram"]["total"],
        "sairam": auto["codigos"]["sairam"]["total"],
        "descricao_mudou": auto["descricao_mudou"]["total"],
        "movimento_sem_desoneracao":
            auto["preco_por_regime"]["sem_desoneracao"]["movimento"],
        "movimento_com_desoneracao":
            auto["preco_por_regime"]["com_desoneracao"]["movimento"]}
    gravar("auto-diff-mg-2026-11.json", auto)

    # Prévia da primeira versão: sem mês anterior (declarado), impacto
    # na fila calculado em dry-run (confirmados 0, nada suspenso).
    previa = svc.virada_previa("MG")
    resumo["previa_primeira_versao"] = {
        "diff_ausencia": previa["diff_ausencia"],
        "confirmados_que_seguem":
            previa["impacto_fila_rt"]["confirmados_vigentes_que_seguem"],
        "suspensos_previstos":
            len(previa["impacto_fila_rt"]["suspensos_previstos"]),
        "candidatos_afetados":
            len(previa["impacto_fila_rt"]["candidatos_afetados"]),
        "dry_run": previa["dry_run"]}
    gravar("virada-previa-mg.json", previa)
    try:
        svc.diff("MG")
        resumo["diff_uma_versao"] = "ERRO: deveria recusar"
    except api.RecusaAPI as e:
        resumo["diff_uma_versao"] = f"recusado {e.status}: {e}"

    # Retificação em fixture sintética rotulada (preço fictício):
    # diff + CSV + HTTP com papéis, sem preço em saída alguma.
    svc2 = api.ServicoSinapi(Path(tmp) / "fixture",
                             hoje=lambda: date(2026, 12, 27))
    svc2.ingerir("SINAPI-2026-11-formato-xlsx.zip", zip_fixture(),
                 ufs=["MG"])
    svc2.ingerir("SINAPI-2026-11-formato-xlsx.zip",
                 zip_variante(preco_mg="55.00", com_composicao=True),
                 ufs=["MG"])
    d = svc2.diff("MG")
    resumo["fixture_sintetica_retificacao"] = {
        "rotulo": "fixture sintética de teste, preço fictício",
        "tipo_virada": d["tipo_virada"],
        "maiores_altas_sem_desoneracao":
            d["preco_por_regime"]["sem_desoneracao"]["movimento"]
             ["maiores_altas"]}
    (SAIDA / "relatorio-virada-fixture.csv").write_text(
        svc2.diff_csv("MG"), encoding="utf-8")
    srv = api.criar_servidor(svc2, porta=0,
                             tokens={"viewer-teste": "viewer"})
    porta = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    def req(rota, token=None):
        r = urllib.request.Request(
            f"http://127.0.0.1:{porta}{rota}",
            headers={"Authorization": f"Bearer {token}"}
            if token else {})
        try:
            with urllib.request.urlopen(r, timeout=5) as resp:
                return resp.status, resp.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()

    resumo["http"] = {
        "diff_sem_token": req("/v1/sinapi/diff?uf=MG")[0],
        "diff_viewer": req("/v1/sinapi/diff?uf=MG",
                           "viewer-teste")[0],
        "virada_previa_viewer": req("/v1/sinapi/virada-previa?uf=MG",
                                    "viewer-teste")[0],
        "diff_csv_viewer": req("/v1/sinapi/diff.csv?uf=MG",
                               "viewer-teste")[0]}
    srv.shutdown()
    svc2.fechar()
    svc.fechar()

resumo["cobertura_confirmada"] = "0/147"
resumo["rt"] = "0/21 — selo vazio, veredito do profissional"
resumo["selo"] = api.SELO
gravar("estado.json", resumo)
print(json.dumps(resumo, ensure_ascii=False, indent=2))
