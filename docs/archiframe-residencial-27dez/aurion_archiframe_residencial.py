"""Automação de frame residencial — Aurion.

Inspiração ArchiFrame (add-on residencial que gera elementos de frame
a partir de paredes/lajes/telhado do modelo arquitetônico), em
engenharia reversa limpa: fluxo público parede -> montantes/guias/
vergas automáticos -> painel -> lista de corte estudado, nada copiado
de tela/texto/dataset/biblioteca/formato proprietário. Vocabulário e
saída genéricos próprios JSON/CSV. Normas citadas: NBR 16936:2023
(wood frame), NBR 16970:2022 (light steel frame), NBR 7190:2022 —
citação + premissa RT fonte/data; nenhuma tabela paga transcrita,
verificação estrutural/ligação/ancoragem é do RT. Preço fora do
módulo: SINAPI sempre por estado no Saturno, BDI do perfil declarado,
auditoria RT. RT vazio, prefeitura NÃO APROVADO.
Interface congelada: cobertura atrás da tela.
"""
import csv, hashlib, io, json, math
from collections import Counter

SISTEMAS = {"wood_frame", "light_steel_frame"}
TIPOS = {"montante", "guia_inferior", "guia_superior", "verga",
         "contraverga", "montante_apoio", "montante_reforco",
         "barrote_piso", "caibro", "cumeeira", "travessa"}

def _premissa(p, nome):
    if not p or not p.get("fonte") or not p.get("data"):
        raise ValueError(f"PREMISSA_SEM_FONTE_DATA:{nome}")
    return p

def _guid(*partes):
    return hashlib.sha256("|".join(str(p) for p in partes).encode()).hexdigest()[:22]

def _posicoes(comprimento, espacamento):
    """Posições de montante: extremidades + grade, última fecha no fim."""
    n = max(1, math.ceil(comprimento / espacamento))
    return [round(comprimento * i / n, 6) for i in range(n + 1)]

def _parede(p, prem):
    if p.get("sistema") not in SISTEMAS:
        raise ValueError(f"PAREDE_SISTEMA_DESCONHECIDO:{p.get('id')}")
    comp, alt = p.get("comprimento_m", 0), p.get("altura_m", 0)
    if comp <= 0 or alt <= 0:
        raise ValueError(f"PAREDE_DIMENSAO_INVALIDA:{p.get('id')}")
    esp = prem["espacamento"]["montante_m"]
    sec = prem["secao"]["b_m"], prem["secao"]["h_m"]
    pecas = []
    def add(tipo, comprimento, pos=None):
        pecas.append({"id": f"{p['id']}-{len(pecas)+1:03d}", "parede": p["id"],
                      "sistema": p["sistema"], "tipo": tipo,
                      "secao_b_m": sec[0], "secao_h_m": sec[1],
                      "comprimento_m": round(comprimento, 6),
                      "posicao_m": pos,
                      "guid": _guid(p["id"], len(pecas), tipo, comprimento, pos)})
    add("guia_inferior", comp, 0.0)
    add("guia_superior", comp, alt)
    aberturas = sorted(p.get("aberturas", []), key=lambda a: a["inicio_m"])
    for a in aberturas:
        if a["inicio_m"] < 0 or a["inicio_m"] + a["largura_m"] > comp \
           or a["altura_m"] <= 0 or a.get("peitoril_m", 0) + a["altura_m"] > alt:
            raise ValueError(f"ABERTURA_FORA_DA_PAREDE:{p['id']}:{a.get('id')}")
        # montantes de apoio nas bordas + reforço, verga e contraverga
        for pos in (a["inicio_m"], a["inicio_m"] + a["largura_m"]):
            add("montante_apoio", alt, round(pos, 6))
            add("montante_reforco", a["altura_m"], round(pos, 6))
        add("verga", a["largura_m"] + 2 * sec[0],
            round(a["inicio_m"] - sec[0], 6))
        if a.get("peitoril_m", 0) > 0:
            add("contraverga", a["largura_m"] + 2 * sec[0],
                round(a["inicio_m"] - sec[0], 6))
            # montantes curtos sob a janela, na grade
            for pos in _posicoes(a["largura_m"], esp)[1:-1]:
                add("montante", a["peitoril_m"],
                    round(a["inicio_m"] + pos, 6))
    for pos in _posicoes(comp, esp):
        dentro = any(a["inicio_m"] + 1e-9 < pos < a["inicio_m"] + a["largura_m"] - 1e-9
                     for a in aberturas)
        if not dentro:
            add("montante", alt, pos)
    # vão livre entre montantes acima do espaçamento declarado: recusa
    posicoes = sorted({q["posicao_m"] for q in pecas
                       if q["tipo"] in ("montante", "montante_apoio")})
    for x, y in zip(posicoes, posicoes[1:]):
        if y - x > esp * prem["espacamento"].get("tolerancia_fator", 1.0) + 1e-9 \
           and not any(a["inicio_m"] >= x and a["inicio_m"] + a["largura_m"] <= y
                       for a in aberturas):
            raise ValueError(f"VAO_MONTANTE_ACIMA_ESPACAMENTO_RT:{p['id']}")
    return pecas

def _piso_telhado(projeto, prem):
    pecas = []
    piso = projeto.get("piso")
    if piso:
        esp = prem["espacamento"]["barrote_m"]
        sec = prem["secao"]["b_m"], prem["secao"]["h_m"]
        for i, pos in enumerate(_posicoes(piso["largura_m"], esp)):
            pecas.append({"id": f"PISO-{i+1:03d}", "parede": None,
                          "sistema": piso.get("sistema", "wood_frame"),
                          "tipo": "barrote_piso", "secao_b_m": sec[0],
                          "secao_h_m": sec[1],
                          "comprimento_m": piso["comprimento_m"],
                          "posicao_m": pos,
                          "guid": _guid("piso", i, pos)})
    tel = projeto.get("telhado")
    if tel:
        if not (0 < tel["inclinacao_graus"] < 60):
            raise ValueError("TELHADO_INCLINACAO_INVALIDA")
        esp = prem["espacamento"]["caibro_m"]
        sec = prem["secao"]["b_m"], prem["secao"]["h_m"]
        comp_caibro = (tel["vao_m"] / 2) / math.cos(
            math.radians(tel["inclinacao_graus"]))
        for i, pos in enumerate(_posicoes(tel["comprimento_m"], esp)):
            for lado in ("a", "b"):
                pecas.append({"id": f"TEL-{i+1:03d}{lado}", "parede": None,
                              "sistema": tel.get("sistema", "wood_frame"),
                              "tipo": "caibro", "secao_b_m": sec[0],
                              "secao_h_m": sec[1],
                              "comprimento_m": round(comp_caibro, 6),
                              "posicao_m": pos,
                              "guid": _guid("telhado", i, lado, pos)})
        pecas.append({"id": "TEL-CUM", "parede": None,
                      "sistema": tel.get("sistema", "wood_frame"),
                      "tipo": "cumeeira", "secao_b_m": sec[0],
                      "secao_h_m": sec[1],
                      "comprimento_m": tel["comprimento_m"],
                      "posicao_m": None, "guid": _guid("cumeeira")})
    return pecas

def processar(projeto, premissas):
    """premissas fonte/data: espacamento (montante_m, barrote_m,
    caibro_m, tolerancia_fator), secao (b_m, h_m), perda_corte
    (fracao), densidade (kg_m3, material)."""
    for k in ("espacamento", "secao", "perda_corte", "densidade"):
        _premissa(premissas.get(k), k)
    paredes = projeto.get("paredes") or []
    if not paredes:
        raise ValueError("PROJETO_SEM_PAREDES")
    ids = [p.get("id") for p in paredes]
    if len(set(ids)) != len(ids) or None in ids:
        raise ValueError("PAREDE_ID_AUSENTE_OU_DUPLICADO")
    perda = premissas["perda_corte"]["fracao"]
    dens = premissas["densidade"]["kg_m3"]
    if not (0 <= perda < 1) or dens <= 0:
        raise ValueError("PREMISSA_VALOR_FORA_FAIXA")
    pecas = []
    for p in paredes:
        pecas += _parede(p, premissas)
    pecas += _piso_telhado(projeto, premissas)
    for q in pecas:
        q["volume_m3"] = round(q["secao_b_m"] * q["secao_h_m"]
                               * q["comprimento_m"], 9)
    grupos = Counter((f"{q['secao_b_m']:.3f}x{q['secao_h_m']:.3f}",
                      q["comprimento_m"], q["tipo"]) for q in pecas)
    lista = [{"secao": s, "comprimento_m": c, "tipo": t, "qtd": n}
             for (s, c, t), n in sorted(grupos.items())]
    paineis = [{"parede": p["id"], "sistema": p["sistema"],
                "pecas": sum(1 for q in pecas if q["parede"] == p["id"]),
                "area_m2": round(p["comprimento_m"] * p["altura_m"], 6),
                "guid": _guid("painel", p["id"])} for p in paredes]
    vol = round(sum(q["volume_m3"] for q in pecas), 9)
    return {"pecas": pecas, "paineis": paineis, "lista_corte": lista,
            "totais": {"pecas": len(pecas), "paineis": len(paineis),
                       "por_tipo": dict(sorted(Counter(
                           q["tipo"] for q in pecas).items())),
                       "metros_lineares": round(sum(
                           q["comprimento_m"] for q in pecas), 6),
                       "volume_m3": vol,
                       "volume_com_perda_m3": round(vol * (1 + perda), 9),
                       "massa_kg": round(vol * dens, 6)},
            "rt": None, "prefeitura": "NÃO APROVADO",
            "normas_citadas": ["NBR 16936:2023", "NBR 16970:2022",
                               "NBR 7190:2022"]}

def saida_csv(resultado):
    buf = io.StringIO(); w = csv.writer(buf)
    w.writerow(["secao", "comprimento_m", "tipo", "qtd"])
    for l in resultado["lista_corte"]:
        w.writerow([l["secao"], l["comprimento_m"], l["tipo"], l["qtd"]])
    return buf.getvalue()

def exemplo():
    """Casa ensaio declarada 8x6 m, pé-direito 2,8 m — premissas de
    ensaio, não normativas; RT confirma."""
    prem = {
        "espacamento": {"montante_m": 0.60, "barrote_m": 0.60,
                        "caibro_m": 0.60, "tolerancia_fator": 1.05,
                        "fonte": "ensaio declarado", "data": "2026-12-27"},
        "secao": {"b_m": 0.045, "h_m": 0.09,
                  "fonte": "ensaio declarado", "data": "2026-12-27"},
        "perda_corte": {"fracao": 0.08,
                        "fonte": "ensaio declarado", "data": "2026-12-27"},
        "densidade": {"kg_m3": 500, "material": "madeira ensaio",
                      "fonte": "ensaio declarado", "data": "2026-12-27"},
    }
    projeto = {"paredes": [
        {"id": "P1", "sistema": "wood_frame", "comprimento_m": 8.0,
         "altura_m": 2.8, "aberturas": [
             {"id": "J1", "inicio_m": 1.2, "largura_m": 1.5,
              "altura_m": 1.2, "peitoril_m": 1.0},
             {"id": "D1", "inicio_m": 5.0, "largura_m": 0.9,
              "altura_m": 2.1, "peitoril_m": 0}]},
        {"id": "P2", "sistema": "wood_frame", "comprimento_m": 6.0,
         "altura_m": 2.8, "aberturas": [
             {"id": "J2", "inicio_m": 2.0, "largura_m": 1.2,
              "altura_m": 1.2, "peitoril_m": 1.0}]},
        {"id": "P3", "sistema": "light_steel_frame", "comprimento_m": 8.0,
         "altura_m": 2.8, "aberturas": []},
        {"id": "P4", "sistema": "wood_frame", "comprimento_m": 6.0,
         "altura_m": 2.8, "aberturas": []},
    ], "piso": {"comprimento_m": 8.0, "largura_m": 6.0,
                "sistema": "wood_frame"},
        "telhado": {"comprimento_m": 8.0, "vao_m": 6.0,
                    "inclinacao_graus": 30, "sistema": "wood_frame"}}
    return projeto, prem

if __name__ == "__main__":
    r = processar(*exemplo())
    print(json.dumps(r["totais"], ensure_ascii=False, indent=1))
