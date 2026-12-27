"""Topos OA as-is — nuvem/fotogrametria celular, terreno, certidão, Lavras.
Atrás da tela congelada. Software ferramenta; veredito RT/prefeitura.
SINAPI sempre por estado (preço fora deste módulo)."""
import hashlib, json, math
from dataclasses import dataclass, field

class Recusa(Exception): pass

@dataclass
class Levantamento:
    pontos: list  # [(x,y,z)]
    fonte: str = ""          # ex fotogrametria_celular / nuvem_pontos / topografia
    sensores: str = ""       # declarado; vazio = ausência
    data: str = ""
    hash_arquivo: str = ""
    def validar(self):
        if len(self.pontos) < 4: raise Recusa("PONTOS_INSUFICIENTES")
        if not self.fonte or not self.data: raise Recusa("LEVANTAMENTO_SEM_FONTE_DATA")
        if not self.hash_arquivo: raise Recusa("LEVANTAMENTO_SEM_HASH")
        for p in self.pontos:
            if len(p)!=3 or any(not math.isfinite(v) for v in p): raise Recusa("PONTO_INVALIDO")

def grade(lev, nx=13, ny=25):
    lev.validar()
    xs=[p[0] for p in lev.pontos]; ys=[p[1] for p in lev.pontos]
    x0,x1,y0,y1=min(xs),max(xs),min(ys),max(ys)
    cel=[]
    for j in range(ny):
        y=y0+(y1-y0)*j/(ny-1)
        for i in range(nx):
            x=x0+(x1-x0)*i/(nx-1)
            num=den=0.0
            for px,py,pz in lev.pontos:
                d2=(x-px)**2+(y-py)**2
                w=1.0/(d2+1e-9); num+=w*pz; den+=w
            cel.append((round(x,3),round(y,3),round(num/den,3)))
    zs=[c[2] for c in cel]
    return {"nx":nx,"ny":ny,"celulas":len(cel),"z_min":min(zs),"z_max":max(zs),
            "desnivel":round(max(zs)-min(zs),3),"grade":cel}

def curvas_nivel(g, intervalo=0.5):
    if intervalo<=0: raise Recusa("INTERVALO_CURVA_INVALIDO")
    niveis=[]; z=math.ceil(g["z_min"]/intervalo)*intervalo
    while z<=g["z_max"]:
        niveis.append(round(z,2)); z+=intervalo
    return niveis

@dataclass
class Certidao:
    fonte: str=""; data: str=""; hash_doc: str=""; zona: str=""
    def presente(self): return bool(self.fonte and self.data and self.hash_doc and self.zona)

def zoneamento_lavras(frente, fundo, uso, area_construida, projecao,
                      recuos, vagas, certidao, premissas):
    """premissas declaradas fonte/data: to_max, ca_max, recuo_min, vagas_min.
    Sem certidão/premissa: recusa veredito. Multifamiliar 10x20 recusa lei."""
    area=frente*fundo
    if uso in ("multifamiliar","misto","economico_local","kitnets") and area<300:
        raise Recusa("MULTIFAMILIAR_10X20_RECUSADO_LC156_2008_ANEXO_III_MIN_300M2_12M")
    if uso=="hotelaria" and area<1000:
        raise Recusa("HOTELARIA_MIN_1000M2_20M_LC156_2008_ANEXO_III")
    if not certidao.presente(): raise Recusa("SEM_CERTIDAO_FONTE_DATA_HASH_SEM_VEREDITO")
    for k in ("to_max","ca_max","recuo_min","vagas_min","fonte","data"):
        if k not in premissas or premissas[k] in ("",None):
            raise Recusa(f"PREMISSA_AUSENTE_{k.upper()}")
    to=projecao/area; ca=area_construida/area
    checks={"TO":(round(to,4), to<=premissas["to_max"]),
            "CA":(round(ca,4), ca<=premissas["ca_max"]),
            "RECUO_MIN":(min(recuos.values()), min(recuos.values())>=premissas["recuo_min"]),
            "VAGAS":(vagas, vagas>=premissas["vagas_min"])}
    return {"area_lote":area,"frente":frente,"uso":uso,"checks":checks,
            "veredito":"PREMISSA_DECLARADA_RT_CONFIRMA" if all(v[1] for v in checks.values()) else "NAO_ATENDE_PREMISSA",
            "certidao":{"fonte":certidao.fonte,"data":certidao.data,"zona":certidao.zona},
            "rt":"","prefeitura":"NÃO APROVADO"}

def prova_kitnets():
    # terreno ensaio 12x25 declarado, pontos sintéticos rotulados ensaio
    pts=[]
    for j in range(6):
        for i in range(4):
            x=i*4.0; y=j*5.0; z=round(100.0+0.08*y+0.03*x,3); pts.append((x,y,z))
    lev=Levantamento(pts,"fotogrametria_celular_ensaio_declarado",
                     "camera+IMU celular declarado","2026-12-27",
                     hashlib.sha256(json.dumps(pts).encode()).hexdigest())
    g=grade(lev); curvas=curvas_nivel(g,0.5)
    cert=Certidao("certidao_ensaio_declarada","2026-12-27","hash_ensaio","zona_ensaio")
    prem={"to_max":0.60,"ca_max":1.50,"recuo_min":1.50,"vagas_min":4,
          "fonte":"premissa_ensaio_declarada_nao_normativa","data":"2026-12-27"}
    z=zoneamento_lavras(12,25,"kitnets",360,150,
                        {"frontal":3,"fundos":2,"laterais":1.5},4,cert,prem)
    return {"pontos":len(pts),"grade_celulas":g["celulas"],"desnivel_m":g["desnivel"],
            "curvas":curvas,"zoneamento":z,
            "hash":hashlib.sha256(json.dumps([pts,z],sort_keys=True).encode()).hexdigest()}

if __name__=="__main__":
    print(json.dumps(prova_kitnets(),ensure_ascii=False,indent=1))
