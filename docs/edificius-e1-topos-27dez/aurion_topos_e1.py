"""Topos E1 terreno/movimentacao — inspiracao fluxo Edificius, eng. reversa limpa.
Sem copiar ACCA tela/texto/dataset/biblioteca. Atras tela congelada.
Software ferramenta; veredito RT/prefeitura. SINAPI por estado (preco fora)."""
import hashlib, json, math
from dataclasses import dataclass

class Recusa(Exception): pass

@dataclass
class Terreno:
    pontos: list  # [(x,y,z)] levantamento
    fonte: str=""; data: str=""; hash_arquivo: str=""; sensores: str=""
    def validar(self):
        if len(self.pontos)<4: raise Recusa("PONTOS_INSUFICIENTES")
        if not self.fonte or not self.data: raise Recusa("TERRENO_SEM_FONTE_DATA")
        if not self.hash_arquivo: raise Recusa("TERRENO_SEM_HASH")
        for p in self.pontos:
            if len(p)!=3 or any(not math.isfinite(v) for v in p): raise Recusa("PONTO_INVALIDO")

def grade(t, nx=25, ny=25):
    t.validar()
    xs=[p[0] for p in t.pontos]; ys=[p[1] for p in t.pontos]
    x0,x1,y0,y1=min(xs),max(xs),min(ys),max(ys)
    if x1<=x0 or y1<=y0: raise Recusa("EXTENSAO_INVALIDA")
    cel=[]
    for j in range(ny):
        y=y0+(y1-y0)*j/(ny-1)
        for i in range(nx):
            x=x0+(x1-x0)*i/(nx-1); num=den=0.0
            for px,py,pz in t.pontos:
                w=1.0/((x-px)**2+(y-py)**2+1e-9); num+=w*pz; den+=w
            cel.append((round(x,4),round(y,4),round(num/den,4)))
    zs=[c[2] for c in cel]
    return {"nx":nx,"ny":ny,"x0":x0,"x1":x1,"y0":y0,"y1":y1,
            "dx":(x1-x0)/(nx-1),"dy":(y1-y0)/(ny-1),
            "z_min":min(zs),"z_max":max(zs),"desnivel":round(max(zs)-min(zs),4),
            "celulas":cel}

def curvas_nivel(g, intervalo=0.5):
    """Marching squares simplificado: segmentos por celula da grade."""
    if intervalo<=0: raise Recusa("INTERVALO_CURVA_INVALIDO")
    nx,ny,cel=g["nx"],g["ny"],g["celulas"]
    niveis=[]; z=math.ceil(g["z_min"]/intervalo)*intervalo
    while z<=g["z_max"]+1e-9:
        niveis.append(round(z,4)); z+=intervalo
    por_nivel={}
    for nv in niveis:
        seg=0; comp=0.0
        for j in range(ny-1):
            for i in range(nx-1):
                quad=[cel[j*nx+i],cel[j*nx+i+1],cel[(j+1)*nx+i+1],cel[(j+1)*nx+i]]
                cruz=[]
                for a,b in [(0,1),(1,2),(2,3),(3,0)]:
                    (xa,ya,za),(xb,yb,zb)=quad[a],quad[b]
                    if (za-nv)*(zb-nv)<0:
                        f=(nv-za)/(zb-za); cruz.append((xa+f*(xb-xa),ya+f*(yb-ya)))
                if len(cruz)>=2:
                    seg+=1; comp+=math.dist(cruz[0],cruz[1])
        por_nivel[str(nv)]={"segmentos":seg,"comprimento_m":round(comp,3)}
    return {"intervalo_m":intervalo,"niveis":niveis,"por_nivel":por_nivel,
            "segmentos_total":sum(v["segmentos"] for v in por_nivel.values())}

@dataclass
class Plataforma:
    nome: str; x0: float; x1: float; y0: float; y1: float; cota: float
    def validar(self,g):
        if not(self.x1>self.x0 and self.y1>self.y0): raise Recusa("PLATAFORMA_AREA_INVALIDA")
        if self.x0<g["x0"] or self.x1>g["x1"] or self.y0<g["y0"] or self.y1>g["y1"]:
            raise Recusa("PLATAFORMA_FORA_TERRENO")
        if not math.isfinite(self.cota): raise Recusa("COTA_INVALIDA")

def movimentacao(g, plataformas, premissas):
    """Corte/aterro por prisma de celula. premissas declaradas fonte/data:
    empolamento (fator>1), compactacao (fator 0-1), talude_max_hv (H:V),
    arrimo_acima_m. Sem premissa: recusa. Reconcilia soma celulas=total."""
    for k in ("empolamento","compactacao","talude_max_hv","arrimo_acima_m","fonte","data"):
        if k not in premissas or premissas[k] in ("",None):
            raise Recusa(f"PREMISSA_AUSENTE_{k.upper()}")
    if premissas["empolamento"]<1: raise Recusa("EMPOLAMENTO_INVALIDO")
    if not 0<premissas["compactacao"]<=1: raise Recusa("COMPACTACAO_INVALIDA")
    if premissas["talude_max_hv"]<=0: raise Recusa("TALUDE_INVALIDO")
    area_cel=g["dx"]*g["dy"]; resultados=[]
    for p in plataformas:
        p.validar(g); corte=aterro=0.0; n=0; hmax=0.0
        for x,y,z in g["celulas"]:
            if p.x0<=x<=p.x1 and p.y0<=y<=p.y1:
                n+=1; d=z-p.cota; hmax=max(hmax,abs(d))
                if d>0: corte+=d*area_cel
                else: aterro+=-d*area_cel
        if n==0: raise Recusa("PLATAFORMA_SEM_CELULAS")
        # talude: largura necessaria p/ altura max na razao declarada
        largura_talude=hmax*premissas["talude_max_hv"]
        resultados.append({
            "plataforma":p.nome,"cota":p.cota,"celulas":n,
            "area_m2":round((p.x1-p.x0)*(p.y1-p.y0),3),
            "corte_m3":round(corte,4),"aterro_m3":round(aterro,4),
            "saldo_m3":round(corte-aterro,4),
            "corte_solto_m3":round(corte*premissas["empolamento"],4),
            "aterro_compactado_m3":round(aterro/premissas["compactacao"],4),
            "altura_max_m":round(hmax,4),
            "largura_talude_m":round(largura_talude,3),
            "arrimo_necessario":hmax>premissas["arrimo_acima_m"],
            "arrimo":"PREMISSA_RT_DIMENSIONA" if hmax>premissas["arrimo_acima_m"] else "talude_premissa_declarada"})
    tot_c=round(sum(r["corte_m3"] for r in resultados),4)
    tot_a=round(sum(r["aterro_m3"] for r in resultados),4)
    return {"plataformas":resultados,"corte_total_m3":tot_c,"aterro_total_m3":tot_a,
            "saldo_total_m3":round(tot_c-tot_a,4),
            "reconciliado":abs((tot_c-tot_a)-round(sum(r["saldo_m3"] for r in resultados),4))<1e-6,
            "premissas":premissas,"rt":"","prefeitura":"NÃO APROVADO"}

def checar_leis_municipais(perfil, projeto):
    """perfil leis municipais confirmadas {regra:{limite,citacao,confirmado}}.
    Ausente/nao confirmado = ausencia declarada sem veredito."""
    checks={}
    for regra,valor in projeto.items():
        r=perfil.get(regra)
        if not r or not r.get("confirmado"):
            checks[regra]={"valor":valor,"veredito":"AUSENCIA_DECLARADA_SEM_VEREDITO"}
        else:
            checks[regra]={"valor":valor,"limite":r["limite"],"citacao":r.get("citacao",""),
                           "veredito":"ATENDE" if valor<=r["limite"] else "NAO_ATENDE"}
    return checks

def prova_kitnets():
    pts=[]
    for j in range(6):
        for i in range(4):
            x=i*4.0; y=j*5.0; pts.append((x,y,round(100.0+0.08*y+0.03*x,3)))
    t=Terreno(pts,"fotogrametria_celular_ensaio_declarado","2026-12-27",
              hashlib.sha256(json.dumps(pts).encode()).hexdigest(),
              "camera+IMU celular declarado")
    g=grade(t); curvas=curvas_nivel(g,0.5)
    plats=[Plataforma("platô_edificio",2,10,5,20,101.0),
           Plataforma("platô_estacionamento",2,10,20,24,102.0)]
    prem={"empolamento":1.25,"compactacao":0.90,"talude_max_hv":1.5,
          "arrimo_acima_m":1.5,"fonte":"premissa_ensaio_declarada_nao_normativa",
          "data":"2026-12-27"}
    mov=movimentacao(g,plats,prem)
    perfil={"altura_maxima_m":{"limite":12,"citacao":"lei_ensaio_art_x","confirmado":True}}
    leis=checar_leis_municipais(perfil,{"altura_maxima_m":9.0,"permeavel_min_pct":20})
    return {"pontos":len(pts),"desnivel_m":g["desnivel"],"curvas":curvas,
            "movimentacao":mov,"leis_municipais":leis,
            "hash":hashlib.sha256(json.dumps([pts,mov],sort_keys=True).encode()).hexdigest()}

if __name__=="__main__":
    print(json.dumps(prova_kitnets(),ensure_ascii=False,indent=1))

# --- Importacao mapa aereo/ortofoto (dono 27/12 20:01) ---
FONTES_COMERCIAIS={"osm_odbl","fotogrametria_usuario","imagem_autorizada","levantamento_proprio"}
FONTES_REFERENCIA={"google_earth","google_maps","street_view","youtube"}
@dataclass
class MapaAereo:
    fonte: str=""; licenca: str=""; data: str=""; hash_arquivo: str=""
    escala_m_por_px: float=0.0; norte_graus: float=0.0
    origem_xy: tuple=(0.0,0.0); uso: str="comercial"  # comercial|referencia
    def validar(self):
        if not self.fonte or not self.data or not self.hash_arquivo:
            raise Recusa("MAPA_SEM_FONTE_DATA_HASH")
        if self.escala_m_por_px<=0: raise Recusa("MAPA_SEM_ESCALA")
        if not math.isfinite(self.norte_graus): raise Recusa("NORTE_INVALIDO")
        if self.uso=="comercial":
            if self.fonte in FONTES_REFERENCIA:
                raise Recusa("FONTE_REFERENCIA_NAO_TEXTURA_COMERCIAL")
            if self.fonte not in FONTES_COMERCIAIS or not self.licenca:
                raise Recusa("MAPA_SEM_LICENCA_USO_COMERCIAL_RECUSADO")
        elif self.uso!="referencia":
            raise Recusa("USO_MAPA_INVALIDO")
        return {"fonte":self.fonte,"licenca":self.licenca or "referencia_declarada",
                "data":self.data,"escala_m_por_px":self.escala_m_por_px,
                "norte_graus":self.norte_graus,"origem_xy":self.origem_xy,
                "uso":self.uso,"comercial_ok":self.uso=="comercial"}

def alinhar_imagem_modelo(mapa, pontos_controle):
    """pontos_controle [(px,py,x_m,y_m)]; residuo RMS, recusa sem controle.
    Transforma pixel->modelo por escala/norte/origem declarados."""
    mapa.validar()
    if len(pontos_controle)<3: raise Recusa("ALINHAMENTO_SEM_PONTOS_CONTROLE")
    th=math.radians(mapa.norte_graus); residuos=[]
    for px,py,xm,ym in pontos_controle:
        # pixel: x direita, y baixo; modelo: norte rotacionado
        dx=px*mapa.escala_m_por_px; dy=-py*mapa.escala_m_por_px
        x=mapa.origem_xy[0]+dx*math.cos(th)-dy*math.sin(th)
        y=mapa.origem_xy[1]+dx*math.sin(th)+dy*math.cos(th)
        residuos.append(math.hypot(x-xm,y-ym))
    rms=math.sqrt(sum(r*r for r in residuos)/len(residuos))
    return {"pontos":len(pontos_controle),"rms_m":round(rms,4),
            "residuo_max_m":round(max(residuos),4),
            "veredito":"ALINHADO_PREMISSA_RT_CONFIRMA" if rms<=0.5 else "DESALINHADO_REVISAR_CONTROLE"}

def terreno_3d_curvas(t, mapa=None, pontos_controle=None, intervalo=0.5):
    """Terreno 3D + curvas nivel, com mapa aereo opcional validado/alinhado."""
    g=grade(t); out={"desnivel_m":g["desnivel"],"grade_celulas":len(g["celulas"]),
                      "curvas":curvas_nivel(g,intervalo),"mapa":None,"alinhamento":None}
    if mapa is not None:
        out["mapa"]=mapa.validar()
        if pontos_controle:
            out["alinhamento"]=alinhar_imagem_modelo(mapa,pontos_controle)
    return out
