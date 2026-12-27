#!/usr/bin/env python3
"""Smoke de staging LOCAL (loopback, porta efêmera): sobe o servidor
de staging existente com a interface congelada e confere health/
ready/info/hash/traversal. Não publica, não toca LetsCloud, sem
dado real, BILLING=off. Deploy remoto só com acesso+aprovação."""
import hashlib, json, os, subprocess, sys, time, urllib.request, urllib.error
from pathlib import Path
BASE=Path(__file__).resolve().parent
APP=BASE.parent/"sprint-deploy-27dez"/"deploy-letscloud-staging"/"app"
env={**os.environ,"ALLOW_REAL_DATA":"0","BILLING":"off","HOST":"127.0.0.1","PORT":"18177","AURION_ENV":"staging"}
proc=subprocess.Popen([sys.executable,"server.py"],cwd=APP,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
def get(path):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:18177{path}",timeout=3) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
try:
    for _ in range(50):
        try:
            if get("/healthz")[0]==200: break
        except Exception: time.sleep(0.1)
    health=get("/healthz"); ready=get("/readyz"); info=get("/api/info")
    raiz=get("/"); traversal=get("/../server.py")
    resultado={
      "staging":"local loopback 127.0.0.1:18177 (efêmero, encerrado ao fim)",
      "healthz":[health[0],json.loads(health[1])],
      "readyz":[ready[0],json.loads(ready[1])],
      "api_info_cobranca":json.loads(info[1])["cobranca"],
      "interface_sha256":hashlib.sha256(raiz[1]).hexdigest(),
      "interface_congelada_confere":hashlib.sha256(raiz[1]).hexdigest()==hashlib.sha256((BASE/"index.html").read_bytes()).hexdigest(),
      "traversal_status":traversal[0],
      "letscloud":"não tocada — deploy remoto exige acesso à instância e aprovação do passo; pacote segue pronto",
      "asaas":"off","dado_real":False}
    assert health[0]==ready[0]==raiz[0]==200 and traversal[0]==404
    assert resultado["interface_congelada_confere"], resultado
    (BASE/"evidencia-staging.txt").write_text(json.dumps(resultado,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(resultado,ensure_ascii=False,indent=2))
finally:
    proc.terminate(); proc.wait(timeout=5)
