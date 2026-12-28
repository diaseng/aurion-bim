"""Aurion exterior: DeckBuild -> Realtime -> Chief, clean-room flow only.
Interface frozen; backend kernels. Premise source/date mandatory where a
normative/catalogue value would otherwise be invented. No clamp: refusal.
Price outside module (Saturno SINAPI by state). RT verdict empty.
"""
import hashlib, json, math, random
from dataclasses import dataclass, field

def _hash(obj): return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def _premise(p,name):
    if not p or not p.get("fonte") or not p.get("data"):
        raise ValueError(f"PREMISSA_SEM_FONTE_DATA:{name}")
    return p
def _pos(v,name):
    if v is None or v<=0: raise ValueError(f"VALOR_INVALIDO:{name}")
    return float(v)

# ---------- 1 DeckBuild: outline -> framing -> takeoff ----------
def deck_structure(largura, profundidade, altura, premissa, modo="freestanding",
                   picture_frame=False, direcao_tabua_deg=0):
    """Rectangular deck (L/multi-level = composition of rectangles upstream).
    premissa: espacamento_barrote, vao_max_barrote, vao_max_viga,
    espacamento_poste_max, carga_total_kpa, capacidade_solo_kpa,
    largura_tabua, folga_tabua, altura_contraventamento (trigger), fonte,data."""
    _premise(premissa,"deck")
    L=_pos(largura,"largura"); D=_pos(profundidade,"profundidade"); H=_pos(altura,"altura")
    if modo not in ("freestanding","ledger"): raise ValueError("MODO_INVALIDO")
    esp=_pos(premissa["espacamento_barrote"],"espacamento")
    # joists span depth direction; beam lines split depth into spans <= vao_max
    vao_j=_pos(premissa["vao_max_barrote"],"vao_barrote")
    n_vaos=max(1,math.ceil(D/vao_j)); vao_real=D/n_vaos
    if vao_real>vao_j+1e-9: raise ValueError("VAO_BARROTE_EXCEDE_PREMISSA")
    n_barrotes=math.floor(L/esp)+1
    # beam lines: freestanding both edges+internal; ledger house edge carries
    linhas_viga=n_vaos+1 if modo=="freestanding" else n_vaos
    esp_poste=_pos(premissa["espacamento_poste_max"],"esp_poste")
    postes_por_linha=math.floor(L/esp_poste)+1
    n_postes=linhas_viga*postes_por_linha
    area=L*D
    carga=_pos(premissa["carga_total_kpa"],"carga")*area  # kN total
    # tributary: internal lines carry full span, edge half; ledger edge to house
    trib=[]
    for i in range(linhas_viga):
        frac=(0.5 if i in (0,linhas_viga-1) and modo=="freestanding" else 1.0)/n_vaos
        if modo=="ledger" and i==linhas_viga-1: frac=0.5/n_vaos
        trib.append(carga*frac/postes_por_linha)
    cap=_pos(premissa["capacidade_solo_kpa"],"solo")
    sapatas=[{"poste":i+1,"carga_kn":round(c,4),"area_min_m2":round(c/cap,4),
              "lado_quadrado_m":round(math.sqrt(c/cap),4)} for i,c in enumerate(
              [t for t in trib for _ in range(postes_por_linha)])]
    # blocking rows between joists at each beam line + midspan if premise
    bloqueios=(n_barrotes-1)*linhas_viga
    contraventamento = H>=_pos(premissa["altura_contraventamento"],"h_bracing")
    # decking boards
    lt=_pos(premissa["largura_tabua"],"tabua"); folga=premissa.get("folga_tabua",0)
    passo=lt+folga
    if direcao_tabua_deg not in (0,45,90): raise ValueError("DIRECAO_TABUA_INVALIDA")
    diag=math.sqrt(2) if direcao_tabua_deg==45 else 1.0
    cobertura = D if direcao_tabua_deg in (0,45) else L
    comp_tabua = (L if direcao_tabua_deg in (0,45) else D)*diag
    n_tabuas=math.ceil(cobertura/passo)
    pf_m=2*(L+D) if picture_frame else 0.0
    parafusos=n_tabuas*n_barrotes*2
    pecas=[
        {"tipo":"barrote","qtd":n_barrotes,"comp_m":round(D,4)},
        {"tipo":"viga","qtd":linhas_viga,"comp_m":round(L,4)},
        {"tipo":"poste","qtd":n_postes,"comp_m":round(H,4)},
        {"tipo":"bloqueio","qtd":bloqueios,"comp_m":round(esp,4)},
        {"tipo":"tabua_deck","qtd":n_tabuas,"comp_m":round(comp_tabua,4)},
    ]
    if picture_frame: pecas.append({"tipo":"picture_frame","qtd":4,"comp_m":round(pf_m/4,4)})
    if contraventamento: pecas.append({"tipo":"contraventamento_diagonal","qtd":n_postes,
                                       "comp_m":round(math.hypot(H,esp_poste),4)})
    total_m=round(sum(p["qtd"]*p["comp_m"] for p in pecas),4)
    r={"area_m2":round(area,4),"modo":modo,"vaos_barrote":n_vaos,
       "vao_real_m":round(vao_real,4),"barrotes":n_barrotes,
       "linhas_viga":linhas_viga,"postes":n_postes,"sapatas":sapatas,
       "carga_total_kn":round(carga,4),"bloqueios":bloqueios,
       "contraventamento":contraventamento,"tabuas":n_tabuas,
       "picture_frame_m":round(pf_m,4),"parafusos_tabua":parafusos,
       "pecas":pecas,"total_linear_m":total_m,
       "veredito_rt":None,"preco":"fora_modulo_saturno_sinapi_estado"}
    r["hash"]=_hash({k:v for k,v in r.items() if k!="hash"})
    return r

def deck_candidate_search(largura,profundidade,altura,base,candidatos):
    """DeckBuild-style solver: try declared joist spacings/sections with
    declared unit costs; keep cheapest passing span premise. No invented
    span table: each candidate carries its own vao_max + fonte/data."""
    resultados=[]
    for c in candidatos:
        _premise(c,"candidato")
        p=dict(base); p.update({k:c[k] for k in
            ("espacamento_barrote","vao_max_barrote") if k in c})
        try: d=deck_structure(largura,profundidade,altura,p)
        except ValueError as e:
            resultados.append({"candidato":c["nome"],"recusado":str(e)}); continue
        custo=round(d["total_linear_m"]*_pos(c["custo_m_linear_declarado"],"custo"),2)
        resultados.append({"candidato":c["nome"],"custo_declarado":custo,
                           "total_linear_m":d["total_linear_m"],"postes":d["postes"]})
    validos=[r for r in resultados if "custo_declarado" in r]
    if not validos: raise ValueError("SEM_CANDIDATO_VALIDO")
    melhor=min(validos,key=lambda r:r["custo_declarado"])
    return {"candidatos":resultados,"escolhido":melhor,
            "criterio":"menor custo declarado entre os que atendem premissa"}

def stair_deck(desnivel,largura,premissa):
    """Stringers/treads/risers; handrail trigger + footing by premise."""
    _premise(premissa,"escada")
    h=_pos(desnivel,"desnivel"); w=_pos(largura,"largura")
    espelho_max=_pos(premissa["espelho_max"],"espelho")
    n_espelhos=math.ceil(h/espelho_max); espelho=h/n_espelhos
    piso=_pos(premissa["piso"],"piso"); n_pisos=n_espelhos-1
    comp_longarina=math.hypot(h,n_pisos*piso)
    esp_long=_pos(premissa["espacamento_longarina_max"],"esp_long")
    n_long=math.floor(w/esp_long)+1
    corrimao=n_espelhos>=premissa.get("corrimao_a_partir_espelhos",4)
    return {"espelhos":n_espelhos,"espelho_m":round(espelho,4),"pisos":n_pisos,
            "piso_m":piso,"projecao_m":round(n_pisos*piso,4),
            "longarinas":n_long,"comp_longarina_m":round(comp_longarina,4),
            "tabuas_piso":n_pisos,"corrimao_obrigatorio_premissa":corrimao,
            "sapatas_escada":n_long,"veredito_rt":None}

def railing_run(comprimento,premissa,portao_m=0):
    _premise(premissa,"guarda_corpo")
    L=_pos(comprimento,"comprimento")
    if portao_m<0 or portao_m>=L: raise ValueError("PORTAO_INVALIDO")
    util=L-portao_m
    esp_poste=_pos(premissa["espacamento_poste_max"],"esp_poste")
    postes=math.floor(util/esp_poste)+1+(2 if portao_m else 0)
    vao_balaustre=_pos(premissa["vao_max_balaustre"],"vao_balaustre")
    balaustres=max(0,math.ceil(util/vao_balaustre)-1)
    return {"comprimento_m":L,"portao_m":portao_m,"postes":postes,
            "balaustres":balaustres,"corrimao_m":round(util,4),
            "altura_premissa_m":premissa["altura"],"veredito_rt":None}

def cut_list_stock(pecas,estoque_m,kerf_m=0.003):
    """First-fit decreasing into declared stock lengths; waste named."""
    _pos(estoque_m,"estoque")
    itens=[]
    for p in pecas: itens += [p["comp_m"]]*p["qtd"]
    itens.sort(reverse=True)
    if itens and itens[0]>estoque_m: raise ValueError("PECA_MAIOR_QUE_ESTOQUE")
    barras=[]
    for it in itens:
        for b in barras:
            if b["usado"]+kerf_m+it<=estoque_m+1e-9:
                b["pecas"].append(it); b["usado"]=round(b["usado"]+kerf_m+it,6); break
        else: barras.append({"pecas":[it],"usado":it})
    sobra=round(len(barras)*estoque_m-sum(itens),4)
    return {"barras_estoque":len(barras),"estoque_m":estoque_m,
            "pecas":len(itens),"sobra_total_m":sobra,
            "aproveitamento_pct":round(100*sum(itens)/(len(barras)*estoque_m),2)}

# ---------- 2 Realtime: rock border / stream / waterfall ----------
def rock_border(arestas,premissa,seed=42):
    """Per-edge toggle (Realtime flow). arestas:[{comp_m,ligada}].
    premissa: espacamento, mistura {pequena,media,grande} soma 1,
    diametros {..}, densidade fonte/data p/ peso."""
    _premise(premissa,"borda_pedras")
    mistura=premissa["mistura"]
    if abs(sum(mistura.values())-1)>1e-6: raise ValueError("MISTURA_NAO_SOMA_100")
    esp=_pos(premissa["espacamento"],"espacamento")
    rng=random.Random(seed); pedras=[]; comp_ligado=0
    for i,a in enumerate(arestas):
        if not a.get("ligada",True): continue
        comp=_pos(a["comp_m"],"aresta"); comp_ligado+=comp
        n=max(1,round(comp/esp))
        for j in range(n):
            u=rng.random(); acc=0; tam="grande"
            for k,v in mistura.items():
                acc+=v
                if u<=acc: tam=k; break
            d=_pos(premissa["diametros"][tam],"diametro")
            vol=4/3*math.pi*(d/2)**3  # esfera equivalente declarada
            pedras.append({"aresta":i,"pos_m":round((j+0.5)*comp/n,3),
                           "tamanho":tam,"diametro_m":d,"volume_m3":round(vol,6)})
    vol_total=round(sum(p["volume_m3"] for p in pedras),6)
    peso=None
    if premissa.get("densidade_kg_m3"):
        peso=round(vol_total*premissa["densidade_kg_m3"],2)
    cont={}
    for p in pedras: cont[p["tamanho"]]=cont.get(p["tamanho"],0)+1
    return {"comprimento_ligado_m":round(comp_ligado,4),"pedras":len(pedras),
            "por_tamanho":cont,"volume_equivalente_m3":vol_total,
            "peso_kg":peso,"seed":seed,"detalhe":pedras}

def waterfall_stream(degraus,largura,premissa,riacho=None):
    """Custom waterfall: steps + weir flow by declared coefficient;
    stream path slope/direction; pump head = lift + declared friction."""
    _premise(premissa,"cascata")
    if not degraus: raise ValueError("SEM_DEGRAUS")
    w=_pos(largura,"largura")
    queda_total=sum(_pos(d,"degrau") for d in degraus)
    lamina=_pos(premissa["lamina_m"],"lamina")
    coef=_pos(premissa["coef_vertedouro"],"coef")
    vazao=coef*w*lamina**1.5  # m3/s, coeficiente premissa fonte/data
    r={"degraus":len(degraus),"queda_total_m":round(queda_total,4),
       "largura_m":w,"vazao_m3_s":round(vazao,6),
       "vazao_l_s":round(vazao*1000,3),"vazao_m3_h":round(vazao*3600,3)}
    if riacho:
        comp=sum(_pos(s["comp_m"],"trecho") for s in riacho)
        desnivel=sum(s["desnivel_m"] for s in riacho)
        r["riacho"]={"comprimento_m":round(comp,4),
                     "desnivel_m":round(desnivel,4),
                     "declividade_pct":round(100*desnivel/comp,3),
                     "sentido":"cascata_para_lago" if desnivel>=0 else "invertido_nomeado"}
    atrito=premissa.get("perda_carga_m")
    r["altura_manometrica_m"]=(round(queda_total+atrito,4) if atrito is not None
                               else None)
    if atrito is None: r["ausencia_declarada"]="perda_carga_sem_premissa_bomba_nao_dimensionada"
    r["ordem_render"]=premissa.get("ordem_render",1)
    r["material_planta"]=premissa.get("material_planta")
    r["material_perspectiva"]=premissa.get("material_perspectiva")
    return r

# ---------- 3 Chief: defaults, rebuild preserve manual, plank, railing, stair opening ----------
def chief_deck_room(defaults,manual=None):
    """Deck room from declared defaults; rebuild preserves manual members."""
    _premise(defaults,"defaults_deck")
    d=deck_structure(defaults["largura"],defaults["profundidade"],
                     defaults["altura"],defaults["premissa"],
                     modo=defaults.get("modo","freestanding"),
                     picture_frame=defaults.get("picture_frame",False),
                     direcao_tabua_deg=defaults.get("direcao_tabua_deg",0))
    manual=manual or []
    return {"automatico":d,"manuais_preservados":manual,
            "total_pecas":sum(p["qtd"] for p in d["pecas"])+len(manual),
            "hash_fonte":_hash({"defaults":{k:v for k,v in defaults.items()},
                                "manual":manual})}

def plank_pattern(largura,profundidade,premissa,padrao="reto"):
    """Herringbone/inlay/border quantification by declared board module."""
    _premise(premissa,"padrao_tabua")
    area=_pos(largura,"l")*_pos(profundidade,"p")
    lt=_pos(premissa["largura_tabua"],"tabua")
    perda=premissa.get("perda_pct",0)
    if padrao not in ("reto","espinha_peixe","moldura","inlay"): raise ValueError("PADRAO_INVALIDO")
    fator={"reto":1.0,"espinha_peixe":math.sqrt(2),"moldura":1.0,"inlay":1.0}[padrao]
    linear=area/lt*fator*(1+perda/100)
    r={"padrao":padrao,"area_m2":round(area,4),
       "linear_tabua_m":round(linear,4),"perda_pct_declarada":perda}
    if padrao=="moldura": r["moldura_m"]=round(2*(largura+profundidade),4)
    if padrao=="inlay":
        r["inlay_m"]=round(_pos(premissa["perimetro_inlay_m"],"inlay"),4)
    return r

def stair_to_terrain(desnivel,largura,premissa,guarda_corpo_m):
    """Chief flow: stair deck->terrain opens railing at top automatically."""
    esc=stair_deck(desnivel,largura,premissa)
    abertura=largura
    if abertura>=guarda_corpo_m: raise ValueError("ABERTURA_MAIOR_QUE_GUARDA_CORPO")
    return {"escada":esc,"abertura_guarda_corpo_m":abertura,
            "guarda_corpo_restante_m":round(guarda_corpo_m-abertura,4)}

def lattice_under_deck(perimetro_m,altura_m,premissa):
    _premise(premissa,"trelica_sob_deck")
    area=_pos(perimetro_m,"perimetro")*_pos(altura_m,"altura")
    modulo=_pos(premissa["area_modulo_m2"],"modulo")
    return {"area_m2":round(area,4),"modulos":math.ceil(area/modulo)}

def tiered_alignment(niveis):
    """Railings aligned above/below on tiered decks: same plan offset."""
    offsets={n["offset_m"] for n in niveis}
    return {"niveis":len(niveis),"alinhados":len(offsets)==1,
            "offsets":sorted(offsets)}
