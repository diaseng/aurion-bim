"""Painelização LSF Aurion — inspiração mCalcLSF, engenharia reversa limpa.
Normas citadas (NBR 16970, 14762, 6355, 15575): citação + premissa RT
fonte/data; nenhuma tabela paga transcrita, coeficiente sem fonte = recusa.
Preço fora do módulo: SINAPI sempre por estado no Saturno. RT vazio.
"""
import hashlib, json, math

def _premissa(p, nome):
    if not p or not p.get("fonte") or not p.get("data"):
        raise ValueError(f"PREMISSA_SEM_FONTE_DATA:{nome}")
    return p

def painelizar(parede, premissas):
    """parede: comprimento_m, altura_m, aberturas[{x,largura,altura,peitoril,tipo}]
    premissas: espacamento_m, perfil{...}, carga_axial_kn_m, capacidade_montante_kn,
    contraventamento_cada_m — todas com fonte/data."""
    for k in ("espacamento","perfil","carga","capacidade","contraventamento"):
        _premissa(premissas.get(k), k)
    L,H = parede["comprimento_m"], parede["altura_m"]
    if L<=0 or H<=0: raise ValueError("PAREDE_INVALIDA")
    esp = premissas["espacamento"]["valor_m"]
    if esp<=0 or esp>1.0: raise ValueError("ESPACAMENTO_FORA_FAIXA_DECLARADA")
    pecas=[]  # tipo, comprimento_m, painel
    # guias inferior/superior
    for tipo in ("guia_inferior","guia_superior"):
        pecas.append({"tipo":tipo,"comprimento_m":round(L,4)})
    # montantes regulares
    n = math.floor(L/esp)+1
    xs = [round(i*esp,4) for i in range(n)]
    if xs[-1] < L-1e-9: xs.append(L)
    aberturas = parede.get("aberturas",[])
    def dentro_abertura(x):
        return any(a["x"]+0.01 < x < a["x"]+a["largura"]-0.01 for a in aberturas)
    montantes=[x for x in xs if not dentro_abertura(x)]
    for x in montantes:
        pecas.append({"tipo":"montante","x_m":x,"comprimento_m":H})
    # aberturas: ombreiras, verga, peitoril, montantes curtos (cripples)
    for a in aberturas:
        if a["x"]<0 or a["x"]+a["largura"]>L or a["peitoril"]+a["altura"]>H:
            raise ValueError("ABERTURA_FORA_PAREDE")
        for lado in ("ombreira_esq","ombreira_dir"):
            pecas.append({"tipo":lado,"comprimento_m":H})
        pecas.append({"tipo":"verga","comprimento_m":round(a["largura"]+0.2,4)})
        if a["peitoril"]>0:
            pecas.append({"tipo":"peitoril","comprimento_m":round(a["largura"]+0.2,4)})
            pecas.append({"tipo":"montante_curto_inferior","comprimento_m":a["peitoril"]})
        topo = H-(a["peitoril"]+a["altura"])
        if topo>0.01:
            pecas.append({"tipo":"montante_curto_superior","comprimento_m":round(topo,4)})
    # contraventamento diagonal por trecho declarado
    cada = premissas["contraventamento"]["valor_m"]
    n_diag = max(1, math.ceil(L/cada))
    diag = round(math.hypot(L/n_diag, H),4)
    for _ in range(n_diag):
        pecas.append({"tipo":"contraventamento_diagonal","comprimento_m":diag})
    # verificação por premissa: carga por montante vs capacidade declarada
    carga_montante = premissas["carga"]["valor_kn_m"]*esp
    cap = premissas["capacidade"]["valor_kn"]
    utilizacao = carga_montante/cap if cap>0 else None
    if utilizacao is None: raise ValueError("CAPACIDADE_INVALIDA")
    veredito = "ATENDE_PREMISSA_RT" if utilizacao<=1 else "NAO_ATENDE_PREMISSA_RT"
    # lista de corte reconciliada
    corte={}
    for p in pecas:
        chave=(p["tipo"],p["comprimento_m"])
        corte[chave]=corte.get(chave,0)+1
    lista_corte=[{"tipo":t,"comprimento_m":c,"qtd":q,
                  "linear_m":round(c*q,4)} for (t,c),q in sorted(corte.items())]
    linear_total=round(sum(i["linear_m"] for i in lista_corte),4)
    massa_m = premissas["perfil"]["massa_kg_m"]
    resultado={
      "parede":{"comprimento_m":L,"altura_m":H,"area_m2":round(L*H,4),
                "aberturas":len(aberturas)},
      "montantes_regulares":len(montantes),"pecas_total":len(pecas),
      "lista_corte":lista_corte,"linear_total_m":linear_total,
      "massa_total_kg":round(linear_total*massa_m,3),
      "verificacao":{"carga_montante_kn":round(carga_montante,3),
        "capacidade_premissa_kn":cap,"utilizacao":round(utilizacao,4),
        "veredito":veredito,
        "normas_citadas":["ABNT NBR 16970:2022","ABNT NBR 14762:2010",
                          "ABNT NBR 6355:2012","ABNT NBR 15575"],
        "flambagem":"local/distorcional/global nomeadas — coeficiente RT, sem tabela paga"},
      "parafusos_estimados":len(pecas)*4,
      "ancoragem":"premissa RT — quantidade por guia declarada no perfil",
      "sinapi":"preço fora do módulo; Saturno SINAPI por estado UF/regime/data-base",
      "rt":"vazio — veredito do RT","prefeitura":"NÃO APROVADO"}
    resultado["hash"]=hashlib.sha256(json.dumps(
        {k:v for k,v in resultado.items()},sort_keys=True).encode()).hexdigest()[:16]
    return resultado

def folha_montagem(painel_id, resultado):
    return {"painel":painel_id,"sequencia":["guias","montantes","ombreiras/verga/peitoril",
            "contraventamento","fechamento","ancoragem"],
            "pecas":resultado["pecas_total"],"hash":resultado["hash"],
            "etiqueta_qr":f"AURION-LSF-{painel_id}-{resultado['hash']}"}

if __name__=="__main__":
    prem={"espacamento":{"valor_m":0.4,"fonte":"ensaio declarado","data":"2026-12-27"},
          "perfil":{"massa_kg_m":1.85,"fonte":"ensaio declarado","data":"2026-12-27"},
          "carga":{"valor_kn_m":8.0,"fonte":"ensaio declarado","data":"2026-12-27"},
          "capacidade":{"valor_kn":12.0,"fonte":"premissa RT ensaio","data":"2026-12-27"},
          "contraventamento":{"valor_m":3.0,"fonte":"ensaio declarado","data":"2026-12-27"}}
    parede={"comprimento_m":6.0,"altura_m":2.8,
            "aberturas":[{"x":1.2,"largura":1.2,"altura":1.2,"peitoril":1.0,"tipo":"janela"},
                         {"x":4.0,"largura":0.9,"altura":2.1,"peitoril":0.0,"tipo":"porta"}]}
    r=painelizar(parede,prem)
    print(json.dumps({"resumo":r,"folha":folha_montagem("P-01",r)},
                     ensure_ascii=False,indent=1))
