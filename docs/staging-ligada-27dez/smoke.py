#!/usr/bin/env python3
"""Smoke staging Aurion ligada: health/info/matriz + 1 ferramenta por módulo + chaves."""
import json,sys,urllib.request
B=sys.argv[1] if len(sys.argv)>1 else "http://127.0.0.1:8081"
def req(m,p,body=None):
    r=urllib.request.Request(B+p,method=m,data=json.dumps(body).encode() if body is not None else None,headers={"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(r,timeout=30) as x: return x.status,json.loads(x.read() or b"{}")
    except urllib.error.HTTPError as e: return e.code,json.loads(e.read() or b"{}")
print("healthz",req("GET","/healthz"))
st,info=req("GET","/api/info"); print("info",st,info.get("dado_real"),info.get("cobranca"),info.get("registro"))
st,lista=req("GET","/api/ferramentas"); fer=lista["ferramentas"]
print("ferramentas",st,len(fer),"ligaveis",sum(1 for f in fer if f.get("estado")=="ligavel"))
por_mod={}
for f in fer:
    if f.get("estado")=="ligavel" and f.get("modulo") not in por_mod: por_mod[f["modulo"]]=f["id"]
falhas=[]
for mod,fid in sorted(por_mod.items()):
    st,_=req("POST",f"/api/ferramentas/{fid}/executar",{})
    print(mod,fid,st)
    if st not in (200,422): falhas.append((mod,fid,st))
print("modulos",len(por_mod),"falhas",falhas)
sys.exit(1 if falhas or len(fer)!=143 else 0)
