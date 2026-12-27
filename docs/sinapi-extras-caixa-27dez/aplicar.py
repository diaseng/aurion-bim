#!/usr/bin/env python3
"""Prova real dos extras Caixa/SINAPI (27/12/2026): ZIP oficial
11/2026 em disco -> API (MG) -> extras como referência sem preço
(analítico/famílias/%MO/manutenções), 1 composição expandida, 5
rotas HTTP com papéis. Dados temporários; base não redistribuída.
Cobertura 0/147, RT 0/21, Asaas off, tela congelada, cron não
instalado."""
import hashlib, json, sys, tempfile, threading, time
import urllib.error, urllib.request
from datetime import date
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
import aurion_sinapi_api as api

SAIDA = BASE / "saida-exemplo"; SAIDA.mkdir(exist_ok=True)
ZIP_OFICIAL = (BASE.parent / "kernel-federado-25dez-noite" / "sinapi" /
               "SINAPI-2026-11-formato-xlsx.zip")

def gravar(nome, obj):
    (SAIDA / nome).write_text(json.dumps(
        obj, ensure_ascii=False, indent=2, default=str), encoding="utf-8")

if not ZIP_OFICIAL.exists():
    estado = {"estado_real": "AUSÊNCIA DECLARADA — ZIP oficial não "
              "encontrado; nada baixado", "cobertura_confirmada": "0/147",
              "selo": api.SELO}
    gravar("estado.json", estado); print(json.dumps(estado)); raise SystemExit(0)

data = ZIP_OFICIAL.read_bytes()
resumo = {"arquivo_oficial": ZIP_OFICIAL.name,
          "sha256": hashlib.sha256(data).hexdigest()}
with tempfile.TemporaryDirectory() as tmp:
    svc = api.ServicoSinapi(Path(tmp) / "dados", hoje=lambda: date(2026, 12, 27))
    t0 = time.time(); ing = svc.ingerir(ZIP_OFICIAL.name, data, ufs=["MG"])
    resumo["ingestao_mg_s"] = round(time.time() - t0, 2)
    resumo["cobertura_confirmada_mg"] = ing["vinculo_147_por_uf"]["MG"]["cobertura_confirmada"]
    t0 = time.time(); er = svc.extras_resumo()
    resumo["extras_s"] = round(time.time() - t0, 2)
    resumo["extras_contagens"] = er["manifesto"]["contagens"]
    resumo["extras_ausencias"] = er["manifesto"]["ausencias"]
    gravar("extras-resumo-mg-2026-11.json", er)
    gravar("manutencoes-resumo-2026-11.json", svc.manutencoes())
    extras = svc._extras_ativa()
    cod = next(c for c, v in extras["analitico"].items() if v["afericao"])
    comp = svc.composicao_analitica(cod, expandir=True)
    resumo["exemplo_composicao"] = {"codigo": cod,
        "afericao": comp["composicao"]["afericao"],
        "itens": len(comp["composicao"]["itens"]),
        "insumos_folha_expandidos": len(comp["expansao_insumos"])}
    gravar("composicao-analitica-exemplo.json", comp)
    insumo = comp["expansao_insumos"][0]["codigo"]
    fam = svc.familia_insumo(insumo, "MG")
    resumo["exemplo_familia"] = {"insumo": insumo, "uf": "MG",
        "coeficiente_cr_mg": fam.get("coeficiente_cr_uf"),
        "ausencia": fam.get("ausencia")}
    mo = svc.mao_de_obra(cod, "MG", "sem_desoneracao")
    resumo["exemplo_mao_de_obra"] = {"codigo": cod, "uf": "MG",
        "regime": "sem_desoneracao",
        "pct_mao_de_obra": mo.get("pct_mao_de_obra"),
        "ausencia": mo.get("ausencia")}
    srv = api.criar_servidor(svc, porta=0, tokens={"viewer-teste": "viewer"})
    porta = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    def req(rota, token=None):
        r = urllib.request.Request(f"http://127.0.0.1:{porta}{rota}",
            headers={"Authorization": f"Bearer {token}"} if token else {})
        try:
            with urllib.request.urlopen(r, timeout=10) as resp:
                return resp.status
        except urllib.error.HTTPError as e:
            return e.code
    rotas = ["/v1/sinapi/extras",
             f"/v1/sinapi/composicao-analitica?codigo={cod}&expandir=1",
             f"/v1/sinapi/familia?insumo={insumo}&uf=MG",
             f"/v1/sinapi/mao-de-obra?codigo={cod}&uf=MG&regime=sem_desoneracao",
             "/v1/sinapi/manutencoes"]
    resumo["http"] = {r.split("?")[0]: req(r, "viewer-teste") for r in rotas}
    resumo["http_sem_token"] = req("/v1/sinapi/extras")
    assert all(v == 200 for v in resumo["http"].values())
    assert resumo["http_sem_token"] == 401
    srv.shutdown(); svc.fechar()
resumo["cobertura_confirmada"] = "0/147"
resumo["rt"] = "0/21 — selo vazio, veredito do profissional"
resumo["selo"] = api.SELO
gravar("estado.json", resumo)
print(json.dumps(resumo, ensure_ascii=False, indent=2))
