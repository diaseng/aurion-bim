"""Cozinha planejada paramétrica Aurion — fila Promob, engenharia reversa limpa.
Inspiração de fluxo (módulos/ferragens/materiais/plano de corte), biblioteca e
regra construtiva próprias, nada copiado de tela/texto/dataset/biblioteca.
Interface congelada: cobertura atrás da tela. Premissa sem fonte/data = recusa
nomeada; dimensão fora da faixa recusa sem clamp; preço só SINAPI por estado
no Saturno, fora do módulo. RT selo vazio, veredito do RT/marceneiro.
"""
import hashlib, json, math, uuid
from decimal import Decimal, ROUND_HALF_UP

# tipo: (largura faixa m, altura faixa m, profundidade faixa m)
TIPOS = {
    "balcao":    ((0.30, 1.20), (0.70, 0.95), (0.50, 0.65)),
    "gaveteiro": ((0.30, 0.90), (0.70, 0.95), (0.50, 0.65)),
    "aereo":     ((0.30, 1.20), (0.40, 1.00), (0.28, 0.40)),
    "torre":     ((0.40, 0.80), (1.80, 2.40), (0.50, 0.65)),
    "canto":     ((0.80, 1.00), (0.70, 0.95), (0.80, 1.00)),
}
FOLGA_PORTA = 0.003      # m, premissa declarada de ensaio
RECUO_FUNDO = 0.02       # m
ESP_FUNDO = 0.006        # m (6 mm)
ESP_GAVETA = 0.015       # m (15 mm caixa)


def _guid(nome, params):
    h = hashlib.sha256(json.dumps([nome, params], sort_keys=True,
                       ensure_ascii=False).encode()).hexdigest()
    return str(uuid.UUID(h[:32])), h


def _premissa(p, nome):
    if not p or not p.get("fonte") or not p.get("data"):
        raise ValueError(f"PREMISSA_SEM_FONTE_DATA:{nome}")
    return p


def explodir_modulo(mod, material):
    """Módulo paramétrico -> peças de corte + ferragens. Sem clamp."""
    tipo = mod.get("tipo")
    if tipo not in TIPOS:
        raise ValueError(f"TIPO_DESCONHECIDO:{tipo}")
    _premissa(material, "material")
    if material.get("bitola_mm") not in (15, 18, 25):
        raise ValueError(f"BITOLA_FORA_CATALOGO:{material.get('bitola_mm')}")
    L, A, P = mod["largura_m"], mod["altura_m"], mod["profundidade_m"]
    for nome, v, (lo, hi) in zip(("largura", "altura", "profundidade"),
                                 (L, A, P), TIPOS[tipo]):
        if not (lo <= v <= hi):
            raise ValueError(f"DIMENSAO_FORA_FAIXA:{tipo}.{nome}={v} faixa {lo}-{hi}")
    portas = int(mod.get("portas", 0)); gavetas = int(mod.get("gavetas", 0))
    prateleiras = int(mod.get("prateleiras", 0))
    if portas < 0 or gavetas < 0 or prateleiras < 0 or portas + gavetas == 0:
        raise ValueError("FRENTE_INVALIDA:portas+gavetas>=1")
    e = material["bitola_mm"] / 1000.0
    pecas = []  # (nome, comp_m, larg_m, qtd, fita_m_por_peca)
    def add(nome, c, l, q, fita=0.0, bitola=None):
        if c <= 0 or l <= 0 or q < 1:
            raise ValueError(f"PECA_INVALIDA:{nome}")
        pecas.append({"peca": nome, "modulo": mod["id"], "comp_m": round(c, 4),
                      "larg_m": round(l, 4), "qtd": q,
                      "fita_borda_m": round(fita * q, 4),
                      "bitola_mm": bitola or material["bitola_mm"],
                      "material": f"MDF {bitola or material['bitola_mm']}mm {material.get('cor','cor premissa')}"})
    add("lateral", A, P, 2, fita=A)                       # fita na frente
    add("base", L - 2 * e, P, 1, fita=L - 2 * e)
    add("topo-travessa", L - 2 * e, 0.10, 2)
    add("fundo", L - 2 * e, A - 2 * e, 1, bitola=6)                 # bitola fundo à parte
    if prateleiras:
        add("prateleira", L - 2 * e, P - RECUO_FUNDO - 0.02, prateleiras,
            fita=L - 2 * e)
    # frentes: portas e gavetas dividem a altura útil declarada
    alt_frente_total = A - FOLGA_PORTA
    if gavetas and portas:
        alt_gav = alt_frente_total * float(mod.get("fracao_gavetas", 0.5))
    elif gavetas:
        alt_gav = alt_frente_total
    else:
        alt_gav = 0.0
    ferragens = {"dobradicas": 0, "corredicas_pares": 0, "puxadores": 0,
                 "pes_regulaveis": 0, "pistao_basculante": 0}
    if portas:
        larg_porta = (L - FOLGA_PORTA * (portas + 1)) / portas
        alt_porta = alt_frente_total - alt_gav
        add("porta", alt_porta, larg_porta, portas,
            fita=2 * (alt_porta + larg_porta))
        ferragens["dobradicas"] = portas * (3 if alt_porta > 0.90 else 2)
        ferragens["puxadores"] += portas
        if tipo == "aereo" and mod.get("basculante"):
            ferragens["pistao_basculante"] = portas
            ferragens["dobradicas"] = 0
    if gavetas:
        alt_frente_gav = alt_gav / gavetas
        larg_frente = L - 2 * FOLGA_PORTA
        add("frente-gaveta", alt_frente_gav - FOLGA_PORTA, larg_frente, gavetas,
            fita=2 * (alt_frente_gav + larg_frente))
        # caixa da gaveta: laterais, frente interna, fundo
        prof_caixa = P - 0.05
        alt_caixa = max(0.08, alt_frente_gav - 0.06)
        add("gaveta-lateral", prof_caixa, alt_caixa, 2 * gavetas, bitola=15)
        add("gaveta-frente-interna", L - 2 * e - 0.026, alt_caixa, gavetas, bitola=15)
        add("gaveta-fundo", prof_caixa, L - 2 * e - 0.026, gavetas, bitola=6)
        ferragens["corredicas_pares"] = gavetas
        ferragens["puxadores"] += gavetas
    if tipo in ("balcao", "gaveteiro", "torre", "canto"):
        ferragens["pes_regulaveis"] = 4
    guid, h = _guid("modulo-cozinha", {k: mod[k] for k in sorted(mod)})
    return {"id": mod["id"], "tipo": tipo, "guid": guid, "hash": h,
            "dim_m": [L, A, P], "pecas": pecas, "ferragens": ferragens,
            "area_frente_m2": round(L * A, 4)}


def plano_corte(pecas, chapa, kerf_m=0.004):
    """Guilhotina por prateleiras (shelf) determinística, peça pode girar.
    Reconcilia: área peças + perda = área chapas."""
    _premissa(chapa, "chapa")
    CW, CH = chapa["comp_m"], chapa["larg_m"]
    if CW <= 0 or CH <= 0 or kerf_m < 0:
        raise ValueError("CHAPA_INVALIDA")
    bitolas = sorted({p.get("bitola_mm", 18) for p in pecas})
    if len(bitolas) > 1:  # chapa é por bitola, nunca misturar na mesma chapa
        grupos = {b: plano_corte([p for p in pecas if p.get("bitola_mm", 18) == b],
                                 chapa, kerf_m) for b in bitolas}
        return {"chapa_m": [CW, CH], "kerf_m": kerf_m,
                "n_chapas": sum(g["n_chapas"] for g in grupos.values()),
                "n_pecas": sum(g["n_pecas"] for g in grupos.values()),
                "area_pecas_m2": round(sum(g["area_pecas_m2"] for g in grupos.values()), 4),
                "area_chapas_m2": round(sum(g["area_chapas_m2"] for g in grupos.values()), 4),
                "perda_m2": round(sum(g["perda_m2"] for g in grupos.values()), 4),
                "aproveitamento_pct": round(100 * sum(g["area_pecas_m2"] for g in grupos.values())
                                            / sum(g["area_chapas_m2"] for g in grupos.values()), 2),
                "por_bitola_mm": {str(b): {k: g[k] for k in ("n_chapas", "n_pecas",
                                   "aproveitamento_pct")} for b, g in grupos.items()},
                "chapas": [c for g in grupos.values() for c in g["chapas"]]}
    itens = []
    for p in pecas:
        for i in range(p["qtd"]):
            itens.append((p["peca"], p["modulo"], p["comp_m"], p["larg_m"]))
    itens.sort(key=lambda t: -(t[2] * t[3]))  # maior área primeiro, best-fit abaixo
    chapas = []  # guilhotina: retângulos livres por chapa, best-area-fit
    for nome, modulo, c, l in itens:
        melhor = None  # (sobra_area, chapa_idx, ret_idx, w, h, girada)
        for ci, ch in enumerate(chapas):
            for ri, (rx, ry, rw, rh) in enumerate(ch["livres"]):
                for w, hh, girada in ((c, l, False), (l, c, True)):
                    if w <= rw + 1e-9 and hh <= rh + 1e-9:
                        sobra = rw * rh - w * hh
                        if melhor is None or sobra < melhor[0]:
                            melhor = (sobra, ci, ri, w, hh, girada)
        if melhor is None:
            if min(c, l) > min(CW, CH) or max(c, l) > max(CW, CH):
                raise ValueError(f"PECA_MAIOR_QUE_CHAPA:{nome} {c}x{l}")
            chapas.append({"livres": [(0.0, 0.0, CW, CH)], "colocacoes": []})
            ci = len(chapas) - 1
            w, hh, girada = (c, l, False) if c <= CW and l <= CH else (l, c, True)
            melhor = (0, ci, 0, w, hh, girada)
        _, ci, ri, w, hh, girada = melhor
        ch = chapas[ci]
        rx, ry, rw, rh = ch["livres"].pop(ri)
        ch["colocacoes"].append({"peca": nome, "modulo": modulo,
                                 "x_m": round(rx, 4), "y_m": round(ry, 4),
                                 "comp_m": w, "larg_m": hh, "girada": girada})
        # corte guilhotina: sobra direita e sobra acima, com kerf
        if rw - w - kerf_m > 0.001:
            ch["livres"].append((rx + w + kerf_m, ry, rw - w - kerf_m, hh))
        if rh - hh - kerf_m > 0.001:
            ch["livres"].append((rx, ry + hh + kerf_m, rw, rh - hh - kerf_m))
    area_pecas = sum(c * l for _, _, c, l in itens)
    area_chapas = len(chapas) * CW * CH
    return {"chapa_m": [CW, CH], "kerf_m": kerf_m, "n_chapas": len(chapas),
            "n_pecas": len(itens), "area_pecas_m2": round(area_pecas, 4),
            "area_chapas_m2": round(area_chapas, 4),
            "perda_m2": round(area_chapas - area_pecas, 4),
            "aproveitamento_pct": round(100 * area_pecas / area_chapas, 2) if area_chapas else 0,
            "chapas": [{"colocacoes": ch["colocacoes"]} for ch in chapas]}


def quantitativo_sinapi(resumo, projeto):
    """Linhas p/ Saturno: preço fora do módulo, SINAPI sempre por estado.
    Preço só entra de tabela importada com UF/regime/data-base do projeto."""
    for campo in ("uf", "regime", "data_base"):
        if not projeto.get(campo):
            raise ValueError(f"SINAPI_SEM_{campo.upper()}")
    tabela = projeto.get("tabela_precos") or {}
    linhas = []
    def linha(item, qtd, unidade):
        preco = tabela.get(item)
        if preco is not None:
            if preco.get("uf") != projeto["uf"] or preco.get("regime") != projeto["regime"] \
               or preco.get("data_base") != projeto["data_base"]:
                raise ValueError(f"UF_DIVERGENTE:{item}")
            total = (Decimal(str(qtd)) * Decimal(str(preco["preco"]))).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP)
            linhas.append({"item": item, "qtd": qtd, "unidade": unidade,
                           "uf": projeto["uf"], "regime": projeto["regime"],
                           "data_base": projeto["data_base"], "codigo": preco.get("codigo"),
                           "preco_unit": preco["preco"], "total": str(total),
                           "selecao": "Muse registrada, auditoria RT pendente"})
        else:
            linhas.append({"item": item, "qtd": qtd, "unidade": unidade,
                           "uf": projeto["uf"], "regime": projeto["regime"],
                           "data_base": projeto["data_base"], "codigo": None,
                           "preco_unit": None, "total": None,
                           "ausencia": "SEM_PRECO_NA_TABELA_UF fora do total"})
    for bitola, g in resumo["plano_corte"].get("por_bitola_mm", {}).items():
        linha(f"chapa-mdf-{bitola}mm", g["n_chapas"], "un")
    linha("fita-borda", resumo["fita_borda_m"], "m")
    for f, q in resumo["ferragens"].items():
        if q:
            linha(f"ferragem-{f}", q, "un")
    total = sum(Decimal(l["total"]) for l in linhas if l["total"] is not None)
    return {"linhas": linhas, "total_parcial": str(total),
            "rotulo": "TOTAL PARCIAL DE LANCAMENTO, item sem preco fora do total",
            "bdi": "ausente, so entra declarado no perfil do escritorio",
            "confirmado_rt": "0, auditoria RT pendente, selo vazio"}


def cozinha_ensaio():
    material = {"bitola_mm": 18, "cor": "branco ensaio",
                "fonte": "premissa declarada de ensaio", "data": "2026-12-27"}
    modulos = [
        {"id": "B1-pia", "tipo": "balcao", "largura_m": 1.20, "altura_m": 0.86,
         "profundidade_m": 0.56, "portas": 2, "prateleiras": 1},
        {"id": "G1-gaveteiro", "tipo": "gaveteiro", "largura_m": 0.60,
         "altura_m": 0.86, "profundidade_m": 0.56, "gavetas": 4},
        {"id": "B2-cooktop", "tipo": "balcao", "largura_m": 0.80, "altura_m": 0.86,
         "profundidade_m": 0.56, "portas": 2, "gavetas": 1, "fracao_gavetas": 0.25},
        {"id": "A1-aereo", "tipo": "aereo", "largura_m": 1.20, "altura_m": 0.70,
         "profundidade_m": 0.35, "portas": 2, "prateleiras": 1},
        {"id": "A2-basculante", "tipo": "aereo", "largura_m": 0.80, "altura_m": 0.45,
         "profundidade_m": 0.35, "portas": 1, "basculante": True},
        {"id": "T1-torre-forno", "tipo": "torre", "largura_m": 0.60, "altura_m": 2.10,
         "profundidade_m": 0.56, "portas": 2, "prateleiras": 2},
    ]
    explodidos = [explodir_modulo(m, material) for m in modulos]
    pecas = [p for m in explodidos for p in m["pecas"]]
    chapa = {"comp_m": 2.75, "larg_m": 1.85,
             "fonte": "premissa declarada de ensaio", "data": "2026-12-27"}
    corte = plano_corte(pecas, chapa)
    ferragens = {}
    for m in explodidos:
        for k, v in m["ferragens"].items():
            ferragens[k] = ferragens.get(k, 0) + v
    resumo = {"ensaio_declarado": True, "material": material,
              "modulos": [{k: m[k] for k in ("id", "tipo", "guid", "dim_m",
                                             "area_frente_m2")} for m in explodidos],
              "n_modulos": len(explodidos),
              "n_pecas_corte": corte["n_pecas"],
              "fita_borda_m": round(sum(p["fita_borda_m"] for p in pecas), 4),
              "ferragens": ferragens,
              "plano_corte": {k: corte[k] for k in
                              ("chapa_m", "kerf_m", "n_chapas", "n_pecas",
                               "area_pecas_m2", "area_chapas_m2", "perda_m2",
                               "aproveitamento_pct", "por_bitola_mm")},
              "clash_federado": "cozinha dentro do modelo: Jupiter pontos e "
                                "Netuno pia conferidos no Mercurio, oculto nao apaga",
              "rt": {"selo": "vazio", "veredito": "RT/marceneiro"}}
    resumo["quantitativo"] = quantitativo_sinapi(
        resumo, {"uf": "MG", "regime": "sem_desoneracao", "data_base": "2026-11"})
    resumo["lista_corte"] = pecas
    return resumo


if __name__ == "__main__":
    print(json.dumps(cozinha_ensaio(), ensure_ascii=False, indent=1))
