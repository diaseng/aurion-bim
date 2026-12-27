"""Aurion Civil: TIN, breaklines, grading, detencao, corredor.
Inspiracao de fluxo Civil 3D, engenharia reversa limpa, codigo proprio.
Premissa sem fonte/data recusa; RT vazio; SINAPI por estado fora daqui."""
import hashlib, json, math

def _hash(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()

def _circumcircle(a,b,c):
    ax,ay=a[:2]; bx,by=b[:2]; cx,cy=c[:2]
    d=2*(ax*(by-cy)+bx*(cy-ay)+cx*(ay-by))
    if abs(d)<1e-12: return None
    ux=((ax*ax+ay*ay)*(by-cy)+(bx*bx+by*by)*(cy-ay)+(cx*cx+cy*cy)*(ay-by))/d
    uy=((ax*ax+ay*ay)*(cx-bx)+(bx*bx+by*by)*(ax-cx)+(cx*cx+cy*cy)*(bx-ax))/d
    return ux,uy,math.hypot(ax-ux,ay-uy)

def delaunay(points):
    """Bowyer-Watson. points: [(x,y,z),...] -> triangulos indices."""
    pts=[tuple(map(float,p)) for p in points]
    if len(pts)<3: raise ValueError("TIN_MINIMO_3_PONTOS")
    if len({(p[0],p[1]) for p in pts})!=len(pts): raise ValueError("PONTO_DUPLICADO_XY")
    xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
    cx,cy=(min(xs)+max(xs))/2,(min(ys)+max(ys))/2
    r=max(max(xs)-min(xs),max(ys)-min(ys),1.0)*10
    sup=[(cx-2*r,cy-r,0),(cx,cy+2*r,0),(cx+2*r,cy-r,0)]
    allp=pts+sup; n=len(pts)
    tris=[(n,n+1,n+2)]
    for i in range(n):
        bad=[]
        for t in tris:
            cc=_circumcircle(allp[t[0]],allp[t[1]],allp[t[2]])
            if cc and math.hypot(allp[i][0]-cc[0],allp[i][1]-cc[1])<cc[2]-1e-9:
                bad.append(t)
        edges={}
        for t in bad:
            for e in [(t[0],t[1]),(t[1],t[2]),(t[2],t[0])]:
                k=tuple(sorted(e)); edges[k]=edges.get(k,0)+1
        tris=[t for t in tris if t not in bad]
        for e,c in edges.items():
            if c==1: tris.append((e[0],e[1],i))
    tris=[t for t in tris if all(v<n for v in t)]
    if not tris: raise ValueError("TIN_VAZIO")
    return pts,tris

def densify_breakline(line, max_seg):
    if max_seg<=0: raise ValueError("BREAKLINE_SEG_INVALIDO")
    out=[]
    for a,b in zip(line,line[1:]):
        d=math.dist(a[:2],b[:2]); k=max(1,math.ceil(d/max_seg))
        for j in range(k):
            f=j/k; out.append(tuple(a[m]+(b[m]-a[m])*f for m in range(3)))
    out.append(tuple(map(float,line[-1]))); return out

def tin_with_breaklines(points,breaklines=(),max_seg=2.0):
    pts=list(points); inserted=0
    for line in breaklines:
        for p in densify_breakline(line,max_seg):
            if all(math.hypot(p[0]-q[0],p[1]-q[1])>1e-9 for q in pts):
                pts.append(p); inserted+=1
    P,T=delaunay(pts)
    return {"points":P,"triangles":T,"breakline_points_inserted":inserted,
            "hash":_hash({"p":P,"t":sorted(T)})}

def tri_area(a,b,c):
    return abs((b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1]))/2

def volume_to_plane(tin,cota):
    """Volume prisma por triangulo: corte acima, aterro abaixo da cota."""
    corte=aterro=area=0.0
    for t in tin["triangles"]:
        vs=[tin["points"][i] for i in t]; A=tri_area(*vs); area+=A
        # integra parte positiva/negativa subdividindo nos cruzamentos da cota
        poly=list(vs)
        def clip(poly,keep_above):
            out=[]
            for a,b in zip(poly,poly[1:]+poly[:1]):
                da,db=a[2]-cota,b[2]-cota
                ina=da>=0 if keep_above else da<=0
                inb=db>=0 if keep_above else db<=0
                if ina: out.append(a)
                if ina!=inb:
                    f=da/(da-db); out.append(tuple(a[m]+(b[m]-a[m])*f for m in range(3)))
            return out
        for keep in (True,False):
            sub=clip(poly,keep)
            for i in range(1,len(sub)-1):
                tri=(sub[0],sub[i],sub[i+1]); a2=tri_area(*tri)
                v=a2*sum(abs(p[2]-cota) for p in tri)/3
                if keep: corte+=v
                else: aterro+=v
    return {"cota":cota,"area_m2":round(area,4),"corte_m3":round(corte,4),
            "aterro_m3":round(aterro,4),"saldo_m3":round(corte-aterro,4)}

def stage_storage(tin,cotas):
    """Lago de detencao: volume armazenado abaixo de cada cota (aterro)."""
    rows=[]
    for c in sorted(cotas):
        v=volume_to_plane(tin,c)
        rows.append({"cota":c,"volume_m3":v["aterro_m3"],"area_m2":v["area_m2"]})
    return rows

def grading_pad(tin,cota_pad,talude_h_por_v,premissa):
    if not premissa.get("fonte") or not premissa.get("data"):
        raise ValueError("GRADING_SEM_PREMISSA_FONTE_DATA")
    if talude_h_por_v<=0: raise ValueError("TALUDE_INVALIDO")
    v=volume_to_plane(tin,cota_pad)
    # faixa de transicao media: altura media * talude (declarado simplificado)
    h=(v["corte_m3"]+v["aterro_m3"])/v["area_m2"] if v["area_m2"] else 0
    return {**v,"talude_h_por_v":talude_h_por_v,
            "faixa_transicao_media_m":round(h*talude_h_por_v,4),
            "premissa":premissa,"rt":"","prefeitura":"NAO APROVADO"}

def corridor(alignment,widths,premissa):
    """alignment [(x,y,z_eixo)], widths largura por estacao.
    Area secao simplificada largura*altura declarada premissa; volume prismoidal."""
    if not premissa.get("fonte") or not premissa.get("data"):
        raise ValueError("CORREDOR_SEM_PREMISSA_FONTE_DATA")
    if len(alignment)!=len(widths) or len(alignment)<2:
        raise ValueError("CORREDOR_ESTACOES_INVALIDAS")
    h=premissa["altura_secao_m"]; stations=[]; dist=0.0; vol=0.0
    for i,(p,w) in enumerate(zip(alignment,widths)):
        if i: dist+=math.dist(alignment[i-1][:2],p[:2])
        stations.append({"estacao":i,"dist_m":round(dist,4),"cota_eixo":p[2],
                         "largura_m":w,"area_secao_m2":round(w*h,4)})
    for a,b in zip(stations,stations[1:]):
        d=b["dist_m"]-a["dist_m"]
        vol+=d*(a["area_secao_m2"]+b["area_secao_m2"])/2
    return {"comprimento_m":round(dist,4),"volume_prismoidal_m3":round(vol,4),
            "estacoes":stations,"premissa":premissa,"rt":""}
