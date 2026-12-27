"""Hellomob+CorteCloud Aurion — engenharia reversa limpa de fluxo.
Engenharia do módulo (forma construtiva), MDF bitola/cor, fita de borda,
ajuste paramétrico XYZ e pedido de corte terceirizado consentido (export
auditável, sem enviar). Biblioteca/regra próprias, nada copiado de
tela/texto/dataset/biblioteca. Interface congelada, atrás da tela.
Premissa sem fonte/data recusa; fora de faixa recusa sem clamp; preço só
SINAPI por estado no Saturno; RT/marceneiro confirma, selo vazio.
"""
import csv, hashlib, io, json, uuid

FORMAS = {  # forma construtiva: base/topo entre laterais ou sobrepostos
    "laterais_externas": {"base_entre": True,  "topo_entre": True},
    "base_sobreposta":   {"base_entre": False, "topo_entre": True},
    "caixa_sobreposta":  {"base_entre": False, "topo_entre": False},
}
FAIXAS = {"largura_m": (0.25, 1.50), "altura_m": (0.30, 2.60),
          "profundidade_m": (0.25, 0.70)}
BITOLAS = (6, 9, 12, 15, 18, 25)
FOLGA = 0.003; RECUO_FUNDO = 0.02

def _premissa(p, nome):
    if not p or not p.get("fonte") or not p.get("data"):
        raise ValueError(f"PREMISSA_SEM_FONTE_DATA:{nome}")
    return p

def _hash(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True,
                          ensure_ascii=False).encode()).hexdigest()

def validar_material(mat):
    _premissa(mat, "mdf")
    if mat.get("bitola_mm") not in BITOLAS:
        raise ValueError(f"BITOLA_FORA_CATALOGO:{mat.get('bitola_mm')}")
    if not mat.get("cor"):
        raise ValueError("COR_MDF_AUSENTE")
    fita = _premissa(mat.get("fita"), "fita_borda")
    if fita.get("largura_mm", 0) < mat["bitola_mm"]:
        raise ValueError("FITA_MENOR_QUE_BITOLA")
    if not fita.get("cor"):
        raise ValueError("COR_FITA_AUSENTE")
    return mat

def explodir(mod, mat):
    validar_material(mat)
    forma = mod.get("forma_construtiva", "laterais_externas")
    if forma not in FORMAS:
        raise ValueError(f"FORMA_CONSTRUTIVA_DESCONHECIDA:{forma}")
    for k, (lo, hi) in FAIXAS.items():
        v = mod.get(k)
        if v is None or not (lo <= v <= hi):
            raise ValueError(f"DIMENSAO_FORA_FAIXA:{k}={v} faixa {lo}-{hi}")
    L, A, P = mod["largura_m"], mod["altura_m"], mod["profundidade_m"]
    e = mat["bitola_mm"] / 1000.0
    portas, gavetas = int(mod.get("portas", 0)), int(mod.get("gavetas", 0))
    prat = int(mod.get("prateleiras", 0))
    if portas < 0 or gavetas < 0 or prat < 0 or portas + gavetas == 0:
        raise ValueError("FRENTE_INVALIDA:portas+gavetas>=1")
    f = FORMAS[forma]
    larg_base = L - 2 * e if f["base_entre"] else L
    larg_topo = L - 2 * e if f["topo_entre"] else L
    alt_lateral = A - (0 if f["base_entre"] else e) - (0 if f["topo_entre"] else e)
    pecas = []
    def add(nome, c, l, q, fita=0.0, bitola=None, veio="livre"):
        if c <= 0 or l <= 0 or q < 1:
            raise ValueError(f"PECA_INVALIDA:{nome}")
        b = bitola or mat["bitola_mm"]
        pecas.append({"peca": nome, "modulo": mod["id"],
                      "comp_m": round(c, 4), "larg_m": round(l, 4), "qtd": q,
                      "bitola_mm": b, "cor": mat["cor"],
                      "fita_borda_m": round(fita * q, 4),
                      "fita_cor": mat["fita"]["cor"], "veio": veio})
    add("lateral", alt_lateral, P, 2, fita=alt_lateral, veio="vertical")
    add("base", larg_base, P, 1, fita=larg_base)
    add("topo", larg_topo, P, 1, fita=larg_topo)
    add("fundo", L - 2 * e, A - 2 * e, 1, bitola=6)
    if prat:
        add("prateleira", L - 2 * e, P - RECUO_FUNDO - 0.02, prat,
            fita=L - 2 * e)
    alt_util = A - FOLGA
    alt_gav = alt_util * float(mod.get("fracao_gavetas", 0.5)) if (portas and gavetas) \
        else (alt_util if gavetas else 0.0)
    ferr = {"dobradicas": 0, "corredicas_pares": 0, "puxadores": 0, "pes": 4}
    if portas:
        lp = (L - FOLGA * (portas + 1)) / portas; ap = alt_util - alt_gav
        add("porta", ap, lp, portas, fita=2 * (ap + lp), veio="vertical")
        ferr["dobradicas"] = portas * (3 if ap > 0.90 else 2)
        ferr["puxadores"] += portas
    if gavetas:
        af = alt_gav / gavetas; lf = L - 2 * FOLGA
        add("frente-gaveta", af - FOLGA, lf, gavetas, fita=2 * (af + lf))
        pc, ac = P - 0.05, max(0.08, af - 0.06)
        add("gaveta-lateral", pc, ac, 2 * gavetas, bitola=15)
        add("gaveta-frente-interna", L - 2 * e - 0.026, ac, gavetas, bitola=15)
        add("gaveta-fundo", L - 2 * e - 0.026, pc, gavetas, bitola=6)
        ferr["corredicas_pares"] = gavetas; ferr["puxadores"] += gavetas
    guid = str(uuid.UUID(_hash([mod, mat])[:32]))
    return {"modulo": mod["id"], "guid": guid, "forma_construtiva": forma,
            "pecas": pecas, "ferragens": ferr,
            "fita_total_m": round(sum(p["fita_borda_m"] for p in pecas), 4),
            "area_pecas_m2": round(sum(p["comp_m"] * p["larg_m"] * p["qtd"]
                                       for p in pecas), 4)}

def ajustar_xyz(mod, mat, dx=0.0, dy=0.0, dz=0.0):
    """Ajuste paramétrico XYZ: X largura, Y altura, Z profundidade.
    Recalcula a explosão; fora de faixa recusa sem clamp, original intacto."""
    novo = dict(mod)
    novo["largura_m"] = round(mod["largura_m"] + dx, 4)
    novo["altura_m"] = round(mod["altura_m"] + dy, 4)
    novo["profundidade_m"] = round(mod["profundidade_m"] + dz, 4)
    antes, depois = explodir(mod, mat), explodir(novo, mat)
    return {"modulo_antes": mod, "modulo_depois": novo,
            "delta": {"dx": dx, "dy": dy, "dz": dz},
            "area_antes_m2": antes["area_pecas_m2"],
            "area_depois_m2": depois["area_pecas_m2"],
            "fita_antes_m": antes["fita_total_m"],
            "fita_depois_m": depois["fita_total_m"],
            "explosao_depois": depois}

def pedido_corte(modulos, mat, consentimento, uf):
    """Pedido terceirizado consentido: export auditável, NADA enviado.
    Sem consentimento registrado com finalidade, recusa."""
    if not consentimento or not consentimento.get("autorizado") \
            or not consentimento.get("finalidade") \
            or not consentimento.get("data"):
        raise ValueError("PEDIDO_SEM_CONSENTIMENTO_REGISTRADO")
    if consentimento.get("revogado"):
        raise ValueError("CONSENTIMENTO_REVOGADO")
    if not uf or len(uf) != 2:
        raise ValueError("UF_AUSENTE_SINAPI_POR_ESTADO")
    explosoes = [explodir(m, mat) for m in modulos]
    linhas = [p for ex in explosoes for p in ex["pecas"]]
    pedido = {"tipo": "pedido_corte_terceirizado", "enviado": False,
              "uf": uf.upper(), "material": {k: mat[k] for k in
                      ("bitola_mm", "cor")},
              "fita": mat["fita"], "consentimento": consentimento,
              "modulos": [ex["modulo"] for ex in explosoes],
              "linhas": linhas,
              "total_pecas": sum(p["qtd"] for p in linhas),
              "fita_total_m": round(sum(p["fita_borda_m"] for p in linhas), 4),
              "area_total_m2": round(sum(p["comp_m"] * p["larg_m"] * p["qtd"]
                                         for p in linhas), 4),
              "preco": None, "preco_ausencia": "SINAPI_POR_ESTADO_NO_SATURNO",
              "rt_marceneiro_confirma": True, "selo_rt": ""}
    pedido["hash"] = _hash({k: v for k, v in pedido.items() if k != "hash"})
    buf = io.StringIO(); w = csv.writer(buf)
    w.writerow(["modulo", "peca", "comp_m", "larg_m", "qtd", "bitola_mm",
                "cor", "fita_borda_m", "fita_cor", "veio"])
    for p in linhas:
        w.writerow([p["modulo"], p["peca"], p["comp_m"], p["larg_m"],
                    p["qtd"], p["bitola_mm"], p["cor"], p["fita_borda_m"],
                    p["fita_cor"], p["veio"]])
    pedido["csv"] = buf.getvalue()
    return pedido

if __name__ == "__main__":
    mat = {"bitola_mm": 18, "cor": "branco premissa",
           "fonte": "ensaio declarado", "data": "2026-12-27",
           "fita": {"largura_mm": 22, "cor": "branco premissa",
                    "fonte": "ensaio declarado", "data": "2026-12-27"}}
    mods = [
        {"id": "balcao-2p4g", "largura_m": 1.20, "altura_m": 0.86,
         "profundidade_m": 0.55, "portas": 2, "gavetas": 4,
         "prateleiras": 1, "forma_construtiva": "base_sobreposta"},
        {"id": "aereo-2p", "largura_m": 0.80, "altura_m": 0.70,
         "profundidade_m": 0.32, "portas": 2, "prateleiras": 1},
    ]
    cons = {"autorizado": True, "finalidade": "cotacao corte terceirizado",
            "data": "2026-12-27"}
    ped = pedido_corte(mods, mat, cons, "MG")
    aj = ajustar_xyz(mods[0], mat, dx=0.10, dz=-0.05)
    resumo = {"pedido": {k: v for k, v in ped.items() if k != "csv"},
              "ajuste_xyz": {k: v for k, v in aj.items()
                             if k != "explosao_depois"}}
    print(json.dumps(resumo, ensure_ascii=False, indent=1))
    with open("exemplos/pedido-corte.json", "w") as fh:
        json.dump(resumo, fh, ensure_ascii=False, indent=1)
    with open("exemplos/pedido-corte.csv", "w") as fh:
        fh.write(ped["csv"])
