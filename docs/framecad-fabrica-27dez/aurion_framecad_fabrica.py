"""Planta 2D -> painel LSF -> maquina generica Aurion.

Inspiracao FRAMECAD (planta 2D -> painel -> perfiladeira de bobina) em
engenharia reversa limpa: fluxo publico estudado, nada copiado de tela/
texto/dataset/biblioteca/formato proprietario. Saida de maquina e lista
neutra propria JSON/CSV de operacoes genericas (desbobinar, endireitar,
puncionar furo de servico declarado, cortar no comprimento, etiquetar);
pos-processador de fabricante e ausencia declarada. Normas citadas:
NBR 16970:2022 (LSF), NBR 14762, NBR 6355, SiNAT 003 - citacao +
premissa RT fonte/data; nenhuma tabela paga transcrita. Preco fora do
modulo: SINAPI sempre por estado. RT vazio, prefeitura NAO APROVADO.
Interface congelada: cobertura atras da tela.
"""
import csv, hashlib, io, json, math

def _premissa(p, nome):
    if not p or not p.get("fonte") or not p.get("data"):
        raise ValueError(f"PREMISSA_SEM_FONTE_DATA:{nome}")
    return p

def _posicoes(comprimento, esp):
    if esp <= 0 or esp > 1.2:
        raise ValueError("ESPACAMENTO_FORA_FAIXA_DECLARADA")
    n = math.floor(comprimento / esp + 1e-9) + 1
    xs = [round(i * esp, 4) for i in range(n)]
    if xs[-1] < comprimento - 1e-9:
        xs.append(round(comprimento, 4))
    return xs

def planta_para_paineis(planta, premissas):
    """planta: {paredes:[{id, comprimento_m, altura_m,
    aberturas:[{x_m, largura_m, altura_m, peitoril_m}]}]}
    premissas fonte/data: espacamento_montante, painel_max_m, perfil
    {nome, largura_desenvolvida_m, espessura_m}, densidade_aco,
    furo_servico_cada_m, parafusos_por_no."""
    for k in ("espacamento_montante", "painel_max_m", "perfil",
              "densidade_aco", "furo_servico_cada_m", "parafusos_por_no"):
        _premissa(premissas.get(k), k)
    if not planta.get("paredes"):
        raise ValueError("PLANTA_SEM_PAREDES")
    esp = premissas["espacamento_montante"]["valor_m"]
    pmax = premissas["painel_max_m"]["valor_m"]
    if pmax <= 0:
        raise ValueError("PAINEL_MAX_INVALIDO")
    perfil = premissas["perfil"]["nome"]
    paineis, pecas = [], []
    for parede in planta["paredes"]:
        L, H = parede["comprimento_m"], parede["altura_m"]
        if L <= 0 or H <= 0:
            raise ValueError(f"PAREDE_INVALIDA:{parede.get('id')}")
        for a in parede.get("aberturas", []):
            if (a["x_m"] < 0 or a["largura_m"] <= 0 or a["altura_m"] <= 0
                    or a["peitoril_m"] < 0
                    or a["x_m"] + a["largura_m"] > L
                    or a["peitoril_m"] + a["altura_m"] > H):
                raise ValueError(f"ABERTURA_FORA_PAREDE:{parede.get('id')}")
        n_paineis = math.ceil(L / pmax - 1e-9)
        comp_painel = L / n_paineis
        for i in range(n_paineis):
            pid = f"{parede['id']}-P{i+1}"
            x0 = i * comp_painel
            do_painel = []
            # guias superior/inferior do painel
            for tipo in ("guia_inferior", "guia_superior"):
                do_painel.append({"tipo": tipo, "comprimento_m": round(comp_painel, 4)})
            # montantes no espacamento declarado, extremos incluidos
            for x in _posicoes(comp_painel, esp):
                do_painel.append({"tipo": "montante", "x_m": round(x0 + x, 4),
                                  "comprimento_m": H})
            # aberturas que caem neste painel: verga, peitoril, ombreiras
            for a in parede.get("aberturas", []):
                centro = a["x_m"] + a["largura_m"] / 2
                if x0 - 1e-9 <= centro < x0 + comp_painel - 1e-9 or (
                        i == n_paineis - 1 and x0 - 1e-9 <= centro <= L):
                    do_painel.append({"tipo": "verga",
                                      "comprimento_m": a["largura_m"]})
                    if a["peitoril_m"] > 0:
                        do_painel.append({"tipo": "peitoril",
                                          "comprimento_m": a["largura_m"]})
                        for _ in range(2):
                            do_painel.append({"tipo": "montante_curto_peitoril",
                                              "comprimento_m": a["peitoril_m"]})
                    acima = H - a["peitoril_m"] - a["altura_m"]
                    if acima > 0:
                        for _ in range(2):
                            do_painel.append({"tipo": "montante_curto_verga",
                                              "comprimento_m": round(acima, 4)})
                    for _ in range(2):
                        do_painel.append({"tipo": "ombreira",
                                          "comprimento_m": a["altura_m"]})
            for p in do_painel:
                p.update({"painel": pid, "parede": parede["id"],
                          "perfil": perfil})
            pecas.extend(do_painel)
            paineis.append({"id": pid, "parede": parede["id"],
                            "x0_m": round(x0, 4),
                            "comprimento_m": round(comp_painel, 4),
                            "altura_m": H, "pecas": len(do_painel)})
    linear = round(sum(p["comprimento_m"] for p in pecas), 4)
    lista = {}
    for p in pecas:
        chave = (p["tipo"], p["perfil"], p["comprimento_m"])
        lista[chave] = lista.get(chave, 0) + 1
    lista_corte = [{"tipo": t, "perfil": s, "comprimento_m": c, "quantidade": q}
                   for (t, s, c), q in sorted(lista.items())]
    nos = sum(2 for p in pecas if p["tipo"].startswith("montante")
              or p["tipo"] == "ombreira")
    r = {"paineis": paineis, "n_paineis": len(paineis),
         "pecas": len(pecas), "linear_m": linear,
         "lista_corte": lista_corte, "pecas_detalhe": pecas,
         "parafusos": nos * premissas["parafusos_por_no"]["valor"],
         "rt": "", "prefeitura": "NÃO APROVADO",
         "preco": "fora_do_modulo_sinapi_por_estado"}
    r["hash"] = hashlib.sha256(json.dumps(
        {"lista": lista_corte, "linear": linear},
        sort_keys=True).encode()).hexdigest()
    return r

def bobina_e_maquina(resultado, premissas):
    """Bobina + operacoes genericas de perfiladeira a partir das pecas.
    premissas fonte/data: perfil, densidade_aco, bobina
    {largura_m, massa_kg}, perda_pct, kerf_m, furo_servico_cada_m."""
    for k in ("perfil", "densidade_aco", "bobina", "perda_pct", "kerf_m",
              "furo_servico_cada_m"):
        _premissa(premissas.get(k), k)
    perfil = premissas["perfil"]
    dens = premissas["densidade_aco"]["valor_kg_m3"]
    kg_por_m = (perfil["largura_desenvolvida_m"] * perfil["espessura_m"]
                * dens)
    linear = resultado["linear_m"]
    massa_pecas = linear * kg_por_m
    perda = premissas["perda_pct"]["valor"] / 100.0
    kerf = premissas["kerf_m"]["valor_m"]
    if perda < 0 or kerf < 0:
        raise ValueError("PERDA_KERF_INVALIDOS")
    consumo_m = linear * (1 + perda) + kerf * resultado["pecas"]
    massa_bobina_consumo = consumo_m * kg_por_m
    bobina_kg = premissas["bobina"]["massa_kg"]
    if bobina_kg <= 0:
        raise ValueError("BOBINA_INVALIDA")
    # largura da bobina precisa cobrir a largura desenvolvida do perfil
    if premissas["bobina"]["largura_m"] + 1e-9 < perfil["largura_desenvolvida_m"]:
        raise ValueError("BOBINA_ESTREITA_PARA_PERFIL")
    cada = premissas["furo_servico_cada_m"]["valor_m"]
    if cada <= 0:
        raise ValueError("FURO_SERVICO_INVALIDO")
    ops = []
    for i, p in enumerate(resultado["pecas_detalhe"], 1):
        base = {"painel": p["painel"], "peca": i, "tipo": p["tipo"],
                "perfil": p["perfil"], "comprimento_m": p["comprimento_m"]}
        ops.append({**base, "operacao": "desbobinar_endireitar", "posicao_m": 0.0})
        n_furos = int(p["comprimento_m"] // cada)
        for j in range(n_furos):
            ops.append({**base, "operacao": "puncionar_furo_servico",
                        "posicao_m": round((j + 1) * cada, 4)})
        ops.append({**base, "operacao": "cortar_no_comprimento",
                    "posicao_m": p["comprimento_m"]})
        ops.append({**base, "operacao": "etiquetar", "posicao_m": 0.0})
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(ops[0].keys()))
    w.writeheader(); w.writerows(ops)
    return {"kg_por_m": round(kg_por_m, 4),
            "massa_pecas_kg": round(massa_pecas, 3),
            "consumo_bobina_m": round(consumo_m, 4),
            "massa_consumo_kg": round(massa_bobina_consumo, 3),
            "bobinas": math.ceil(massa_bobina_consumo / bobina_kg),
            "operacoes": ops, "n_operacoes": len(ops),
            "furos_servico": sum(1 for o in ops
                                 if o["operacao"] == "puncionar_furo_servico"),
            "csv": buf.getvalue(),
            "formato": "generico_aurion_json_csv",
            "pos_processador_fabricante": "ausencia_declarada",
            "rt": "", "prefeitura": "NÃO APROVADO",
            "preco": "fora_do_modulo_sinapi_por_estado"}
