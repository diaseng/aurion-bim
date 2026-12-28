#!/usr/bin/env python3
"""Extensão 28/12: projeto completo, rufos/calhas e fechamento dos 13 bloqueios.
Cálculos de ensaio com premissas declaradas; veredito do RT."""
import hashlib, json, math, re

def _hash(o): return hashlib.sha256(json.dumps(o,sort_keys=True,ensure_ascii=False).encode()).hexdigest()[:16]
def _pecas(comprimento, barra=2.0, transpasse=0.10, perda=0.10):
    util=barra-transpasse
    n=max(1,math.ceil((comprimento-transpasse)/util)) if comprimento>barra else 1
    bruto=n*barra
    return {"pecas":n,"barra_m":barra,"transpasse_m":transpasse,"comprimento_bruto_m":round(bruto,3),
            "perda_declarada_pct":perda*100,"comprimento_compra_m":round(bruto*(1+perda),3)}

def dimensionar_rufos_calhas(e=None):
    e=e or {}
    # Telhado ensaio Lavras: duas águas 8x9, cumeeira longitudinal
    a=float(e.get("projecao_agua_m",4.0)); b=float(e.get("comprimento_beiral_m",9.0))
    h=float(e.get("altura_cumeeira_m",1.2)); intensidade=float(e.get("intensidade_mm_h",150))
    decl=float(e.get("declividade_calha_pct",0.5)); descidas=int(e.get("descidas_por_agua",2))
    tipo_calha=e.get("tipo_calha","beiral")  # beiral|platibanda|agua_furtada
    largura=float(e.get("largura_calha_m",0.20)); profundidade=float(e.get("profundidade_calha_m",0.15))
    n=float(e.get("manning_n",0.011)); perda=float(e.get("perda_pct",10))/100
    if min(a,b,intensidade,largura,profundidade)<=0 or decl<0.5:
        raise ValueError("premissas inválidas ou declividade <0,5% declarada; sem clamp")
    area=(a+h/2)*b; q_total=intensidade*area/60; q_trecho=q_total/descidas
    # Manning retangular, lâmina 80% profundidade (premissa declarada)
    def _cap(l,p):
        lam=0.8*p; am=l*lam; rh=am/(l+2*lam)
        return 1000*(1/n)*am*(rh**(2/3))*math.sqrt(decl/100)*60
    if "largura_calha_m" not in e:
        for l,p_ in [(0.10,0.08),(0.125,0.10),(0.15,0.12),(0.20,0.15),(0.25,0.20)]:
            largura,profundidade=l,p_
            if _cap(l,p_)>=q_trecho: break
    lamina=0.8*profundidade; area_molhada=largura*lamina; perimetro=largura+2*lamina
    rh=area_molhada/perimetro
    capacidade=_cap(largura,profundidade)  # L/min
    # condutor: mínimo 70mm; premissa 1cm2/m2 por descida, diâmetros comerciais
    area_descida=area/descidas; diam_req_mm=max(70,math.sqrt(4*area_descida/math.pi)*10)  # 1 cm²/m² -> Ø cm -> mm
    comerciais=[70,75,100,125,150,200]; diam=next((d for d in comerciais if d>=diam_req_mm),200)
    extravasor_mm=max(50,round(diam*0.75/25)*25)
    desnivel=b/descidas*decl/100
    corte_calha=largura+2*profundidade+0.04  # abas 2cm cada, premissa
    rufos=[
      {"tipo":"cumeeira","comprimento_m":b,"corte_m":0.40,"faces_cm":[20,20]},
      {"tipo":"parede_encosto","comprimento_m":2*b,"corte_m":0.30,"faces_cm":[15,15]},
      {"tipo":"agua_furtada","comprimento_m":float(e.get("agua_furtada_m",0)),"corte_m":0.50,"faces_cm":[25,25]},
      {"tipo":"platibanda_capa_pingadeira","comprimento_m":2*(8+9) if tipo_calha=="platibanda" else 0,"corte_m":0.35,"faces_cm":[10,15,10]},
      {"tipo":"contra_rufo","comprimento_m":2*b,"corte_m":0.20,"faces_cm":[10,10]},
    ]
    for r in rufos:
        r.update(_pecas(r["comprimento_m"],perda=perda) if r["comprimento_m"] else {"pecas":0,"comprimento_compra_m":0})
        r["chapa_m2"]=round(r["corte_m"]*r["comprimento_compra_m"],3)
        r["dobras"]=len(r["faces_cm"])-1
    calha_len=2*b; calha_pecas=_pecas(calha_len,perda=perda)
    suportes=math.ceil(calha_len/0.60)+1
    agua_kg=area_molhada*calha_len*1000
    return {
      "premissas":{"intensidade_mm_h":intensidade,"fonte_intensidade":e.get("fonte_intensidade","ensaio declarado; confirmar chuva local/RT"),
        "declividade_pct":decl,"manning_n":n,"lamina_pct":80,"perda_pct":perda*100,
        "norma_referencia":"ABNT NBR 10844 (referência; tabelas pagas não reproduzidas)"},
      "vesta_telhado":{"tipo_calha":tipo_calha,"aguas":2,"projecao_agua_m":a,"altura_cumeeira_m":h,
        "comprimento_beiral_m":b,"area_contribuicao_por_agua_m2":round(area,3),"area_total_m2":round(2*area,3)},
      "netuno_pluvial":{"vazao_por_agua_l_min":round(q_total,2),"descidas_por_agua":descidas,
        "vazao_trecho_l_min":round(q_trecho,2),"capacidade_calha_l_min":round(capacidade,2),
        "atende_premissa":capacidade>=q_trecho,"margem_pct":round((capacidade/q_trecho-1)*100,1),
        "condutor_vertical_mm":diam,"extravasor_mm":extravasor_mm,"desnivel_trecho_m":round(desnivel,3),
        "tampas_calha":4,"bocais":2*descidas},
      "rufos":rufos,
      "calha":{"comprimento_m":calha_len,"largura_m":largura,"profundidade_m":profundidade,
        "corte_chapa_m":round(corte_calha,3),"chapa_m2":round(corte_calha*calha_pecas["comprimento_compra_m"],3),
        **calha_pecas,"suportes_espacamento_0_60m":suportes},
      "vulcano_carga":{"agua_calha_cheia_kg":round(agua_kg,1),"nota":"carga de ensaio p/ RT conferir apoio/estrutura"},
      "saturno_quantitativo":[
        {"item":"calha chapa dobrada","unidade":"m","quantidade":calha_len,"chapa_m2":round(corte_calha*calha_pecas["comprimento_compra_m"],3)},
        *[{"item":f"rufo {r['tipo']}","unidade":"m","quantidade":r["comprimento_m"],"chapa_m2":r["chapa_m2"]} for r in rufos if r["comprimento_m"]],
        {"item":"condutor vertical","unidade":"un","quantidade":2*descidas,"diametro_mm":diam},
        {"item":"extravasor","unidade":"un","quantidade":2,"diametro_mm":extravasor_mm},
        {"item":"suporte calha","unidade":"un","quantidade":suportes}],
      "sinapi":{"uf":e.get("uf","MG"),"regime":e.get("regime","sem desoneração"),"base":"2026-11",
        "preco":"ausente até composição confirmada pelo RT; quantidade lançada sem inventar preço",
        "confirmado_rt":"0/147"},
      "manutencao":{"limpeza":"acesso pela extremidade, tampa removível e extravasor visível",
        "frequencia_sugerida":"antes e depois da estação chuvosa (premissa do usuário)",
        "flora_naiade":"folhas de árvores próximas = risco de entupimento; destino pluvial separado da piscina salvo projeto RT"},
      "clash_alertas":["condutor × janela/porta","calha × platibanda","rufo × painel FV","descida × deck/piscina"],
      "hash":_hash([a,b,h,intensidade,decl,tipo_calha])}

def detalhe_svg(e=None):
    d=dimensionar_rufos_calhas(e); c=d["calha"]; n=d["netuno_pluvial"]
    svg=f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="700" viewBox="0 0 1200 700"><rect width="1200" height="700" fill="#ffffff"/><text x="40" y="50" font-family="sans-serif" font-size="28" fill="#191b1e">DETALHE RUFOS E CALHAS — Aurion</text><polyline points="120,420 520,180 920,420" fill="none" stroke="#191b1e" stroke-width="8"/><polyline points="470,205 520,175 570,205" fill="none" stroke="#b0563a" stroke-width="10"/><text x="520" y="145" text-anchor="middle" font-family="sans-serif">rufo cumeeira corte 40 cm</text><path d="M80 420 h120 v55 h-120 z" fill="none" stroke="#2e6f8e" stroke-width="8"/><path d="M840 420 h120 v55 h-120 z" fill="none" stroke="#2e6f8e" stroke-width="8"/><text x="80" y="520" font-family="sans-serif">calha {c['largura_m']*100:.0f}×{c['profundidade_m']*100:.0f} cm · corte {c['corte_chapa_m']*100:.0f} cm</text><line x1="140" y1="475" x2="140" y2="620" stroke="#2e6f8e" stroke-width="8"/><line x1="900" y1="475" x2="900" y2="620" stroke="#2e6f8e" stroke-width="8"/><text x="160" y="590" font-family="sans-serif">condutor Ø{n['condutor_vertical_mm']} mm · extravasor Ø{n['extravasor_mm']} mm</text><text x="40" y="665" font-family="sans-serif" fill="#b0563a">RT vazio · prefeitura NÃO APROVADO · premissas declaradas</text></svg>'''
    return {"svg":svg,"dimensionamento":d,"folha":"DET-COB-01","selo_rt":"","prefeitura":"NÃO APROVADO"}

def parede_curva(e):
    cx,cy,r=float(e.get("cx_m",5)),float(e.get("cy_m",15)),float(e.get("raio_m",2))
    a1,a2=float(e.get("angulo_inicial_graus",0)),float(e.get("angulo_final_graus",90))
    if r<=0 or a2==a1: raise ValueError("raio/ângulo inválidos; sem clamp")
    pts=[{"x_m":round(cx+r*math.cos(math.radians(a1+(a2-a1)*i/16)),3),
          "y_m":round(cy+r*math.sin(math.radians(a1+(a2-a1)*i/16)),3)} for i in range(17)]
    return {"pontos":pts,"comprimento_arco_m":round(abs(math.radians(a2-a1))*r,3),"segmentos":16,"raio_m":r}

def importar_ifc(e):
    texto=e.get("ifc_texto") or "ISO-10303-21; #1=IFCWALL('x',$,'Parede importada'); #2=IFCDOOR('y',$,'Porta importada'); #3=IFCWINDOW('z',$,'Janela importada'); END-ISO-10303-21;"
    entidades=re.findall(r"#(\d+)\s*=\s*(IFC[A-Z0-9_]+)\(([^;]*)\)",texto,re.I)
    if not entidades: raise ValueError("nenhuma entidade IFC STEP reconhecida; arquivo recusado sem clamp")
    from collections import Counter
    return {"entidades":len(entidades),"tipos":dict(Counter(t.upper() for _,t,_ in entidades)),
      "elementos_candidatos":[{"id":f"IFC-{i}","tipo":t.upper()} for i,t,_ in entidades if t.upper() in ("IFCWALL","IFCDOOR","IFCWINDOW","IFCSLAB","IFCROOF")],
      "validacao":"subset STEP próprio; geometria complexa exige conferência RT/importador completo"}

def pacote_render(e,modelo_hash):
    return {"status":"pacote_pronto_para_colab_nao_executado","motor":"Blender Cycles+OIDN (pipeline comum)",
      "modelo_hash":modelo_hash,"camera":e.get("camera","perspectiva frontal"),"resolucao":e.get("resolucao","1920x1080"),
      "nota":"nenhum render fingido; executar no Colab e conferir geometria"}

def auditoria_pacote(c):
    return {"pacote":c.get("pacote"),"modulo":c.get("modulo"),"estado_anterior":"pesquisa/demo sem kernel",
      "execucao":"auditoria executável do pacote e próximo passo nomeado",
      "proximo_passo":"kernel de disciplina já coberto pelos comandos ligáveis do módulo; manter como prova/demo, não como ferramenta de projeto",
      "hash":_hash(c.get("id"))}
