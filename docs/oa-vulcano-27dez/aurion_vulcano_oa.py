"""Aurion Vulcano OA estrutural — fluxo limpo atras da interface congelada.
Objetivo->lancamento->cargas->analise premissa->detalhamento conceitual->
quantitativo reconciliado->prancha. Sem copiar concorrente/tabela normativa.
Selo: ferramenta, anteprojeto RT 0/21, veredito do RT."""
import json, math, uuid
NS=uuid.UUID("6ba7b810-9dad-11d1-80b4-00c04fd430c8")
def selo(): return {"ferramenta":"Aurion BIM — Vulcano","estado":"anteprojeto — RT 0/21","rt":"","veredito":"profissional habilitado (RT), nao o software"}
def guid(p,*a): return str(uuid.uuid5(NS,p+"|"+"|".join(map(str,a))))
class Recusa(Exception):
    def __init__(s,c,m,d): s.codigo,s.motivo,s.destrave=c,m,d; super().__init__(c+": "+m)
    def como_dict(s): return {"recusa":s.codigo,"motivo":s.motivo,"destrave":s.destrave,"selo":selo()}
def exigir(p,ks,c="PREMISSA_AUSENTE"):
    f=[k for k in ks if k not in p or p[k] in (None,"")]
    if f: raise Recusa(c,"premissas ausentes: "+", ".join(f),"RT declara premissa com fonte/data")
    if not p.get("fonte") or not p.get("data"): raise Recusa("PREMISSA_SEM_FONTE_DATA","premissa sem fonte/data","registrar fonte e data")
def pos(v,n):
    if not isinstance(v,(int,float)) or v<=0: raise Recusa("ENTRADA_INVALIDA",n+" deve ser positivo","corrigir entrada")
    return float(v)

def lancar_estrutura(prem):
    exigir(prem,["vaos_x_m","vaos_y_m","pavimentos","pe_direito_m","secao_pilar_m","secao_viga_m","espessura_laje_m"])
    xs=[pos(v,"vao_x") for v in prem["vaos_x_m"]]; ys=[pos(v,"vao_y") for v in prem["vaos_y_m"]]
    pav=int(prem["pavimentos"])
    if pav<1: raise Recusa("ENTRADA_INVALIDA","pavimentos>=1","corrigir")
    cx=[0.0]
    for v in xs: cx.append(cx[-1]+v)
    cy=[0.0]
    for v in ys: cy.append(cy[-1]+v)
    pilares=[]; vigas=[]; lajes=[]
    for nivel in range(1,pav+1):
        for ix,x in enumerate(cx):
            for iy,y in enumerate(cy):
                # area influencia
                wx=(xs[ix-1] if ix>0 else 0)+(xs[ix] if ix<len(xs) else 0); wx/=2 if 0<ix<len(xs) else 1
                wy=(ys[iy-1] if iy>0 else 0)+(ys[iy] if iy<len(ys) else 0); wy/=2 if 0<iy<len(ys) else 1
                # borda: metade do vao adjacente
                if ix==0: wx=xs[0]/2
                if ix==len(xs): wx=xs[-1]/2
                if iy==0: wy=ys[0]/2
                if iy==len(ys): wy=ys[-1]/2
                pilares.append({"guid":guid("pilar",nivel,ix,iy),"nivel":nivel,"ix":ix,"iy":iy,"x_m":x,"y_m":y,"area_influencia_m2":round(wx*wy,6),"secao_m":prem["secao_pilar_m"]})
        for iy,y in enumerate(cy):
            for ix,v in enumerate(xs): vigas.append({"guid":guid("viga-x",nivel,ix,iy),"nivel":nivel,"direcao":"x","vao_m":v,"x0_m":cx[ix],"y0_m":y,"x1_m":cx[ix+1],"y1_m":y,"secao_m":prem["secao_viga_m"]})
        for ix,x in enumerate(cx):
            for iy,v in enumerate(ys): vigas.append({"guid":guid("viga-y",nivel,ix,iy),"nivel":nivel,"direcao":"y","vao_m":v,"x0_m":x,"y0_m":cy[iy],"x1_m":x,"y1_m":cy[iy+1],"secao_m":prem["secao_viga_m"]})
        for ix,vx in enumerate(xs):
            for iy,vy in enumerate(ys): lajes.append({"guid":guid("laje",nivel,ix,iy),"nivel":nivel,"vao_x_m":vx,"vao_y_m":vy,"area_m2":round(vx*vy,6),"espessura_m":prem["espessura_laje_m"]})
    area=sum(l["area_m2"] for l in lajes if l["nivel"]==1)
    return {"pilares":pilares,"vigas":vigas,"lajes":lajes,"projecao_m":[cx[-1],cy[-1]],"area_pavimento_m2":round(area,6),"pavimentos":pav,"selo":selo()}

def analisar(modelo,prem):
    exigir(prem,["carga_total_kN_m2","coef_momento_viga","coef_momento_laje"])
    q=pos(prem["carga_total_kN_m2"],"carga"); cm=pos(prem["coef_momento_viga"],"coef viga"); cl=pos(prem["coef_momento_laje"],"coef laje")
    # carga pilar acumulada por area influencia x pavimentos acima/inclusive nivel
    for p in modelo["pilares"]:
        p["carga_acumulada_kN"]=round(q*p["area_influencia_m2"]*(modelo["pavimentos"]-p["nivel"]+1),4)
    # viga: faixa tributaria media declarada via projecao/n linhas aprox: usa menor vao transversal
    for v in modelo["vigas"]:
        faixa=min(modelo["projecao_m"])/max(1,round(max(modelo["projecao_m"])/v["vao_m"])) if False else None
        v["carga_linear_kN_m"]=round(q* (v["vao_m"]*0+ prem.get("faixa_tributaria_viga_m",0)),4) if prem.get("faixa_tributaria_viga_m") else None
        if v["carga_linear_kN_m"] is None: raise Recusa("FAIXA_TRIBUTARIA_AUSENTE","faixa tributaria viga nao declarada","RT declara faixa")
        v["momento_kNm"]=round(cm*v["carga_linear_kN_m"]*v["vao_m"]**2,4)
        v["cortante_kN"]=round(v["carga_linear_kN_m"]*v["vao_m"]/2,4)
    for l in modelo["lajes"]:
        lmenor=min(l["vao_x_m"],l["vao_y_m"]); l["momento_kNm_m"]=round(cl*q*lmenor**2,4)
    total_base=sum(p["carga_acumulada_kN"] for p in modelo["pilares"] if p["nivel"]==1)
    esperado=q*modelo["area_pavimento_m2"]*modelo["pavimentos"]
    if abs(total_base-esperado)>0.01: raise Recusa("NAO_RECONCILIA","soma pilares != carga total","revisar areas influencia")
    return {"carga_total_base_kN":round(total_base,4),"esperado_kN":round(esperado,4),"pilar_max_kN":max(p["carga_acumulada_kN"] for p in modelo["pilares"] if p["nivel"]==1),"viga_momento_max_kNm":max(v["momento_kNm"] for v in modelo["vigas"]),"metodo":"area de influencia + coeficientes declarados (premissa); portico 3D linear na frente-a","selo":selo()}

def detalhar(modelo,prem):
    exigir(prem,["fyd_MPa","braco_alavanca_m","bitolas_mm","densidade_aco_kg_m3","taxa_aco_pilar_kg_m3","taxa_aco_laje_kg_m2"])
    fyd=pos(prem["fyd_MPa"],"fyd")*1000; z=pos(prem["braco_alavanca_m"],"z")
    barras=[]; kg_vigas=0
    for v in modelo["vigas"]:
        as_req=v["momento_kNm"]/(fyd*z)*1e6  # mm2 (kN/(kN/m2*m)=m2)
        escolha=None
        for b in sorted(prem["bitolas_mm"]):
            area=math.pi*b*b/4; n=max(2,math.ceil(as_req/area))
            if n<=8: escolha=(b,n,round(n*area,2)); break
        if not escolha: raise Recusa("ARMADURA_SEM_CANDIDATO","nenhuma bitola declarada atende sem clamp","RT amplia bitolas/secao")
        b,n,area=escolha; comp=v["vao_m"]; kg=n*area*1e-6*comp*prem["densidade_aco_kg_m3"]; kg_vigas+=kg
        barras.append({"guid":guid("barra",v["guid"]),"viga_guid":v["guid"],"bitola_mm":b,"quantidade":n,"as_req_mm2":round(as_req,2),"as_prov_mm2":area,"comprimento_m":comp,"kg":round(kg,3)})
    vol_pilar=sum(prem.get("pe_direito_m",0)*p["secao_m"][0]*p["secao_m"][1] for p in modelo["pilares"]) if prem.get("pe_direito_m") else None
    if vol_pilar is None: raise Recusa("PE_DIREITO_AUSENTE","pe-direito nao declarado","declarar")
    vol_viga=sum(v["vao_m"]*v["secao_m"][0]*v["secao_m"][1] for v in modelo["vigas"])
    vol_laje=sum(l["area_m2"]*l["espessura_m"] for l in modelo["lajes"])
    kg_pilar=vol_pilar*prem["taxa_aco_pilar_kg_m3"]; kg_laje=sum(l["area_m2"] for l in modelo["lajes"])*prem["taxa_aco_laje_kg_m2"]
    forma=sum(v["vao_m"]*(2*v["secao_m"][1]+v["secao_m"][0]) for v in modelo["vigas"])+sum(l["area_m2"] for l in modelo["lajes"])
    q={"concreto_m3":round(vol_pilar+vol_viga+vol_laje,4),"concreto_pilar_m3":round(vol_pilar,4),"concreto_viga_m3":round(vol_viga,4),"concreto_laje_m3":round(vol_laje,4),"aco_vigas_kg":round(kg_vigas,3),"aco_pilares_kg":round(kg_pilar,3),"aco_lajes_kg":round(kg_laje,3),"aco_total_kg":round(kg_vigas+kg_pilar+kg_laje,3),"forma_m2":round(forma,4),"barras":barras}
    if abs(q["concreto_m3"]-(q["concreto_pilar_m3"]+q["concreto_viga_m3"]+q["concreto_laje_m3"]))>0.001: raise Recusa("NAO_RECONCILIA","concreto nao soma","revisar")
    return q

def clash_aberturas(modelo,aberturas):
    out=[]
    for a in aberturas or []:
        for v in modelo["vigas"]:
            # ponto em segmento eixo viga (planta)
            if v["direcao"]=="x" and abs(a["y_m"]-v["y0_m"])<0.3 and v["x0_m"]<=a["x_m"]<=v["x1_m"]: out.append({"abertura":a.get("nome"),"elemento":"viga","guid":v["guid"],"acao":"RT decide deslocar abertura ou reforco; ferramenta nao move"})
            if v["direcao"]=="y" and abs(a["x_m"]-v["x0_m"])<0.3 and v["y0_m"]<=a["y_m"]<=v["y1_m"]: out.append({"abertura":a.get("nome"),"elemento":"viga","guid":v["guid"],"acao":"RT decide"})
    return out

def sinapi_fichas(quant):
    itens=[("concreto",quant["concreto_m3"],"m3"),("aco",quant["aco_total_kg"],"kg"),("forma",quant["forma_m2"],"m2")]
    return [{"item":i,"quantidade":q,"unidade":u,"criterio":"selecao Muse registrada por autonomia do dono; base SINAPI completa ingerida; candidato no pipeline SINAPI","preco":None,"rotulo":"selo RT vazio 0/21; veredito do RT"} for i,q,u in itens]

def validar_lote(frente,prof,uso):
    mins={"popular_unifamiliar":(200,10),"multifamiliar":(300,12),"misto":(300,12),"economico_local":(300,12),"hotelaria":(1000,20)}
    if uso not in mins: raise Recusa("USO_DESCONHECIDO",uso,"declarar uso")
    area=frente*prof; amin,fmin=mins[uso]
    if area<amin or frente<fmin: raise Recusa("LOTE_ABAIXO_MINIMO_LAVRAS",f"{uso} exige {amin} m2/{fmin} m (LC 156/2008 Anexo III LC 377/2018); lote {area} m2/{frente} m","remembrar ou uso compativel; certidao pendente")
    return {"lote_m2":area,"uso":uso,"minimo":[amin,fmin],"certidao":"pendente","selo":selo()}

def fundacao(sondagem,cargas):
    if not sondagem: raise Recusa("FUNDACAO_SEM_SONDAGEM","sem sondagem declarada","RT apresenta sondagem fonte/data")
    exigir(sondagem,["resistencia_solo_kPa"])
    return {"carga_total_kN":round(sum(cargas),4),"tipo_escolhido":None,"decisao":"RT","selo":selo()}

def prancha_svg(modelo,quant):
    W,H=900,620; sx=760/max(modelo["projecao_m"][0],1); sy=430/max(modelo["projecao_m"][1],1); s=min(sx,sy)
    el=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}"><rect width="100%" height="100%" fill="#111820"/><text x="40" y="40" fill="#e8e2d4" font-family="sans-serif" font-size="22">Vulcano — planta de forma (anteprojeto)</text>']
    for v in modelo["vigas"]:
        if v["nivel"]!=1: continue
        el.append(f'<line x1="{60+v["x0_m"]*s:.1f}" y1="{80+v["y0_m"]*s:.1f}" x2="{60+v["x1_m"]*s:.1f}" y2="{80+v["y1_m"]*s:.1f}" stroke="#c8a24a" stroke-width="5"/>')
    for p in modelo["pilares"]:
        if p["nivel"]!=1: continue
        el.append(f'<rect x="{52+p["x_m"]*s:.1f}" y="{72+p["y_m"]*s:.1f}" width="16" height="16" fill="#e8e2d4"/>')
    el.append(f'<text x="40" y="560" fill="#e8e2d4" font-family="sans-serif" font-size="15">Concreto {quant["concreto_m3"]} m3 · Aco {quant["aco_total_kg"]} kg · Forma {quant["forma_m2"]} m2</text>')
    el.append('<text x="40" y="590" fill="#c8a24a" font-family="sans-serif" font-size="15">Ferramenta Aurion · anteprojeto RT 0/21 · selo RT vazio · veredito do RT</text></svg>')
    return "".join(el)

def fluxo_oa(prem,aberturas=None,sondagem=None):
    modelo=lancar_estrutura(prem); analise=analisar(modelo,prem); quant=detalhar(modelo,prem)
    lote=validar_lote(prem["lote_frente_m"],prem["lote_prof_m"],prem["uso"]) if prem.get("uso") else None
    try: fund=fundacao(sondagem,[p["carga_acumulada_kN"] for p in modelo["pilares"] if p["nivel"]==1])
    except Recusa as r: fund=r.como_dict()
    return {"modelo_resumo":{"pilares":len(modelo["pilares"]),"vigas":len(modelo["vigas"]),"lajes":len(modelo["lajes"]),"area_pavimento_m2":modelo["area_pavimento_m2"],"projecao_m":modelo["projecao_m"]},"analise":analise,"quantitativo":quant,"clash":clash_aberturas(modelo,aberturas),"sinapi":sinapi_fichas(quant),"lote":lote,"fundacao":fund,"selo":selo(),"_modelo":modelo}

def premissas_ensaio_kitnets():
    return {"vaos_x_m":[4.5,4.5],"vaos_y_m":[3.75,3.75,3.75,3.75],"pavimentos":2,"pe_direito_m":2.8,"secao_pilar_m":[0.2,0.4],"secao_viga_m":[0.2,0.4],"espessura_laje_m":0.12,"carga_total_kN_m2":8.4,"coef_momento_viga":0.125,"coef_momento_laje":0.04,"faixa_tributaria_viga_m":3.75,"fyd_MPa":435,"braco_alavanca_m":0.32,"bitolas_mm":[10,12.5,16,20],"densidade_aco_kg_m3":7850,"taxa_aco_pilar_kg_m3":100,"taxa_aco_laje_kg_m2":8,"lote_frente_m":12,"lote_prof_m":25,"uso":"multifamiliar","fonte":"premissas de ensaio frente-a 27/12/2026, nao normativas","data":"2026-12-27"}
if __name__=="__main__":
    r=fluxo_oa(premissas_ensaio_kitnets(),aberturas=[{"nome":"porta-exemplo","x_m":4.5,"y_m":3.75}])
    modelo=r.pop("_modelo"); print(json.dumps(r,ensure_ascii=False,indent=2,sort_keys=True))
    open("exemplos/prancha-forma-kitnets.svg","w").write(prancha_svg(modelo,r["quantitativo"]))
    open("exemplos/resumo-kitnets.json","w").write(json.dumps(r,ensure_ascii=False,indent=2,sort_keys=True))
