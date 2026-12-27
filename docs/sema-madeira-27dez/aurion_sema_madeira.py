"""Estrutura de madeira pesada, encaixes e lista de corte — Aurion.

Inspiração SEMA (CAD/CAM de madeira: modelagem de peças, encaixes,
operações de usinagem e lista de corte), em engenharia reversa limpa:
fluxo público peça -> encaixe -> operação genérica -> lista de corte
estudado, nada copiado de tela/texto/dataset/biblioteca/formato
proprietário. Saída genérica própria JSON/CSV de peças, encaixes e
operações (corte reto/angulado, furo, entalhe, rebaixo, espiga) —
sem gerar arquivo de máquina de terceiro. Normas citadas:
NBR 7190:2022 (madeira), NBR 16936:2023 (wood frame), SiNAT 005 —
citação + premissa RT fonte/data; nenhuma tabela paga transcrita,
verificação estrutural/ligação é do RT. Preço fora do módulo:
SINAPI sempre por estado no Saturno, BDI do perfil declarado,
auditoria RT. RT vazio, prefeitura NÃO APROVADO.
Interface congelada: cobertura atrás da tela.
"""
import csv, hashlib, io, json, math
from collections import Counter

TIPOS_PECA = {"pilar", "viga", "terca", "caibro", "diagonal",
              "frechal", "montante", "travessa"}
# encaixe -> operações genéricas geradas (vocabulário próprio)
# encaixe -> (operações na peça A, operações na peça B)
ENCAIXES = {
    "espiga_furo": (["espiga", "furo_cavilha"],
                    ["furo_retangular", "furo_cavilha"]),
    "rabo_andorinha": (["corte_angulado"], ["rebaixo"]),
    "meia_madeira": (["entalhe"], ["entalhe"]),
    "entalhe": (["entalhe"], []),
    "cavilha": (["furo_cavilha"], ["furo_cavilha"]),
    "corte_angulado": (["corte_angulado"], []),
    "topo_simples": ([], []),
}

def _premissa(p, nome):
    if not p or not p.get("fonte") or not p.get("data"):
        raise ValueError(f"PREMISSA_SEM_FONTE_DATA:{nome}")
    return p

def _guid(*partes):
    return hashlib.sha256("|".join(str(p) for p in partes).encode()).hexdigest()[:22]

def validar_pecas(pecas):
    if not pecas:
        raise ValueError("ESTRUTURA_SEM_PECAS")
    vistos = set()
    for p in pecas:
        if not p.get("id") or p["id"] in vistos:
            raise ValueError("PECA_ID_AUSENTE_OU_DUPLICADO")
        vistos.add(p["id"])
        if p.get("tipo") not in TIPOS_PECA:
            raise ValueError(f"PECA_TIPO_DESCONHECIDO:{p['id']}")
        for campo in ("secao_b_m", "secao_h_m", "comprimento_m"):
            if p.get(campo, 0) <= 0:
                raise ValueError(f"PECA_DIMENSAO_INVALIDA:{p['id']}:{campo}")
        if p.get("angulo_corte_graus", 90) <= 0 or p.get("angulo_corte_graus", 90) > 90:
            raise ValueError(f"PECA_ANGULO_INVALIDO:{p['id']}")
    return pecas

def _operacoes(peca, encaixes_da_peca):
    """Operações genéricas próprias por peça, reconciliadas com encaixes."""
    ops = [{"operacao": "corte_reto" if peca.get("angulo_corte_graus", 90) == 90
            else "corte_angulado", "extremidades": 2}]
    for e in encaixes_da_peca:
        lado = 0 if e["peca_a"] == peca["id"] else 1
        for op in ENCAIXES[e["tipo"]][lado]:
            ops.append({"operacao": op, "encaixe": e["id"],
                        "com": e["peca_b"] if e["peca_a"] == peca["id"] else e["peca_a"]})
    return ops

def processar(estrutura, premissas):
    """premissas fonte/data: densidade (kg_m3, especie), perda_corte
    (fracao), encaixe_max (fracao_secao: profundidade máx. do encaixe
    como fração da menor dimensão da seção, premissa RT)."""
    for k in ("densidade", "perda_corte", "encaixe_max"):
        _premissa(premissas.get(k), k)
    pecas = validar_pecas(estrutura.get("pecas") or [])
    por_id = {p["id"]: p for p in pecas}
    dens = premissas["densidade"]["kg_m3"]
    perda = premissas["perda_corte"]["fracao"]
    frac_max = premissas["encaixe_max"]["fracao_secao"]
    if dens <= 0 or not (0 <= perda < 1) or not (0 < frac_max <= 1):
        raise ValueError("PREMISSA_VALOR_FORA_FAIXA")

    encaixes = []
    for e in estrutura.get("encaixes", []):
        if e.get("tipo") not in ENCAIXES:
            raise ValueError(f"ENCAIXE_TIPO_DESCONHECIDO:{e.get('id')}")
        for lado in ("peca_a", "peca_b"):
            if e.get(lado) not in por_id:
                raise ValueError(f"ENCAIXE_PECA_INEXISTENTE:{e.get('id')}:{lado}")
        if e["peca_a"] == e["peca_b"]:
            raise ValueError(f"ENCAIXE_MESMA_PECA:{e['id']}")
        prof = e.get("profundidade_m", 0)
        if prof <= 0:
            raise ValueError(f"ENCAIXE_PROFUNDIDADE_INVALIDA:{e['id']}")
        # encaixe mais profundo que a fração declarada da seção: recusa
        # nomeada, nunca clamp — dimensionamento é do RT
        for lado in ("peca_a", "peca_b"):
            p = por_id[e[lado]]
            limite = frac_max * min(p["secao_b_m"], p["secao_h_m"])
            if prof > limite + 1e-9:
                raise ValueError(
                    f"ENCAIXE_PROFUNDO_DEMAIS_RT:{e['id']}:{e[lado]}")
        encaixes.append({**e, "guid": _guid("encaixe", e["id"], e["tipo"],
                                             e["peca_a"], e["peca_b"])})

    lista, total_m, total_vol, total_kg = [], 0.0, 0.0, 0.0
    for p in pecas:
        vol = p["secao_b_m"] * p["secao_h_m"] * p["comprimento_m"]
        kg = vol * dens
        meus = [e for e in encaixes if p["id"] in (e["peca_a"], e["peca_b"])]
        lista.append({
            "id": p["id"], "tipo": p["tipo"],
            "secao": f"{p['secao_b_m']:.3f}x{p['secao_h_m']:.3f}",
            "comprimento_m": p["comprimento_m"],
            "angulo_corte_graus": p.get("angulo_corte_graus", 90),
            "volume_m3": round(vol, 6), "massa_kg": round(kg, 4),
            "encaixes": [e["id"] for e in meus],
            "operacoes": _operacoes(p, meus),
            "guid": _guid("peca", p["id"], p["tipo"], p["secao_b_m"],
                          p["secao_h_m"], p["comprimento_m"]),
        })
        total_m += p["comprimento_m"]; total_vol += vol; total_kg += kg

    # lista de corte agrupada: seção+comprimento+ângulo idênticos
    grupos = Counter((l["secao"], l["comprimento_m"], l["angulo_corte_graus"])
                     for l in lista)
    corte = [{"secao": s, "comprimento_m": c, "angulo_graus": a, "qtd": q,
              "comprimento_total_m": round(c * q, 4)}
             for (s, c, a), q in sorted(grupos.items())]
    ops_total = Counter(op["operacao"] for l in lista for op in l["operacoes"])

    return {
        "pecas": lista, "encaixes": encaixes, "lista_corte": corte,
        "operacoes_resumo": dict(sorted(ops_total.items())),
        "totais": {
            "pecas": len(lista), "encaixes": len(encaixes),
            "comprimento_total_m": round(total_m, 4),
            "volume_m3": round(total_vol, 6),
            "volume_com_perda_m3": round(total_vol * (1 + perda), 6),
            "massa_kg": round(total_kg, 4),
            "especie_declarada": premissas["densidade"].get("especie"),
            "densidade_kg_m3": dens, "perda_corte_fracao": perda,
        },
        "normas_citadas": ["NBR 7190:2022", "NBR 16936:2023", "SiNAT 005"],
        "veredito": "premissa declarada, RT confirma",
        "rt": None, "prefeitura": "NÃO APROVADO",
        "preco": "fora do módulo — SINAPI por estado no Saturno",
    }

def saida_csv(resultado):
    buf = io.StringIO(); w = csv.writer(buf)
    w.writerow(["id", "tipo", "secao_m", "comprimento_m", "angulo_graus",
                "volume_m3", "massa_kg", "encaixes", "operacoes", "guid"])
    for l in resultado["pecas"]:
        w.writerow([l["id"], l["tipo"], l["secao"], l["comprimento_m"],
                    l["angulo_corte_graus"], l["volume_m3"], l["massa_kg"],
                    ";".join(l["encaixes"]),
                    ";".join(o["operacao"] for o in l["operacoes"]), l["guid"]])
    return buf.getvalue()

def exemplo():
    """Pórtico/pergolado de ensaio declarado — premissas fictícias rotuladas."""
    pecas = (
        [{"id": f"PIL{i}", "tipo": "pilar", "secao_b_m": 0.15,
          "secao_h_m": 0.15, "comprimento_m": 3.0} for i in range(1, 5)]
        + [{"id": f"VIG{i}", "tipo": "viga", "secao_b_m": 0.15,
            "secao_h_m": 0.25, "comprimento_m": 6.0} for i in range(1, 3)]
        + [{"id": f"TER{i}", "tipo": "terca", "secao_b_m": 0.08,
            "secao_h_m": 0.15, "comprimento_m": 4.0} for i in range(1, 8)]
        + [{"id": f"DIA{i}", "tipo": "diagonal", "secao_b_m": 0.08,
            "secao_h_m": 0.12, "comprimento_m": 1.4142,
            "angulo_corte_graus": 45} for i in range(1, 5)])
    encaixes = (
        [{"id": f"E{i}", "tipo": "espiga_furo", "peca_a": f"PIL{i}",
          "peca_b": "VIG1" if i <= 2 else "VIG2", "profundidade_m": 0.06}
         for i in range(1, 5)]
        + [{"id": f"E{4+i}", "tipo": "entalhe", "peca_a": f"TER{i}",
            "peca_b": "VIG1", "profundidade_m": 0.03} for i in range(1, 8)]
        + [{"id": f"E{11+i}", "tipo": "meia_madeira", "peca_a": f"DIA{i}",
            "peca_b": f"PIL{i}", "profundidade_m": 0.04} for i in range(1, 5)])
    premissas = {
        "densidade": {"kg_m3": 600, "especie": "ensaio declarado",
                      "fonte": "premissa ensaio", "data": "2026-12-27"},
        "perda_corte": {"fracao": 0.10, "fonte": "premissa ensaio",
                        "data": "2026-12-27"},
        "encaixe_max": {"fracao_secao": 0.5, "fonte": "premissa RT ensaio",
                        "data": "2026-12-27"},
    }
    return {"pecas": pecas, "encaixes": encaixes}, premissas

if __name__ == "__main__":
    est, prem = exemplo()
    r = processar(est, prem)
    print(json.dumps(r["totais"], ensure_ascii=False, indent=1))
    print(r["operacoes_resumo"])
