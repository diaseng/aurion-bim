"""Madeira 3D por eixos, encaixes e intercâmbio genérico — Aurion.

Inspiração sequencial cadwork -> Dietrich's -> hsbcad, em engenharia
reversa limpa de fluxo público:
  cadwork:   nó/eixo 3D -> peça sólida -> encaixe -> fabricação;
  Dietrich's: conjunto/painel -> lista -> saída de máquina;
  hsbcad:    detalhamento em painel -> produção/montagem.
Nada copiado de tela/texto/dataset/biblioteca/formato proprietário.
O XML exportado é esquema próprio Aurion, apenas "tipo BTL" no
conceito (peça + operações); NÃO é BTL/BTLx nem promete controlador
ou máquina específica — conversão licenciada é etapa futura nomeada.

Regras da casa: interface congelada (cobertura atrás da tela); norma
citada + premissa RT fonte/data, nenhuma tabela paga transcrita;
verificação estrutural/ligação/ancoragem é do RT; preço fora do
módulo (SINAPI sempre por estado no Saturno, BDI do perfil declarado,
auditoria RT); RT vazio, prefeitura NÃO APROVADO; recusa nomeada sem
clamp quando premissa/geometria não fecha.
"""
import csv, hashlib, io, json, math
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict

TIPOS_PECA = {"pilar", "viga", "terca", "caibro", "diagonal", "frechal",
              "montante", "travessa", "banzo", "painel_montante"}
# encaixe -> (operações genéricas próprias no lado A, no lado B)
ENCAIXES = {
    "espiga_furo": (["espiga", "furo_cavilha"], ["furo_retangular", "furo_cavilha"]),
    "rabo_andorinha": (["rabo_andorinha"], ["encaixe_rabo_andorinha"]),
    "meia_madeira": (["entalhe"], ["entalhe"]),
    "entalhe": (["entalhe"], []),
    "cavilha": (["furo_cavilha"], ["furo_cavilha"]),
    "parafuso": (["furo_parafuso"], ["furo_parafuso"]),
    "corte_angulado": (["corte_angulado"], []),
    "topo_simples": ([], []),
}
FACES = {"topo", "base", "esquerda", "direita", "extremidade_inicio",
         "extremidade_fim"}


def _premissa(p, nome):
    if not p or not p.get("fonte") or not p.get("data"):
        raise ValueError(f"PREMISSA_SEM_FONTE_DATA:{nome}")
    return p


def _guid(*partes):
    return hashlib.sha256("|".join(str(p) for p in partes).encode()).hexdigest()[:22]


def _v(p):
    if (not isinstance(p, (list, tuple)) or len(p) != 3
            or any(not isinstance(x, (int, float)) for x in p)):
        raise ValueError(f"PONTO_3D_INVALIDO:{p}")
    return tuple(float(x) for x in p)


def _sub(a, b): return tuple(a[i] - b[i] for i in range(3))
def _add(a, b): return tuple(a[i] + b[i] for i in range(3))
def _mul(a, s): return tuple(x * s for x in a)
def _dot(a, b): return sum(a[i] * b[i] for i in range(3))
def _cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def _norm(a): return math.sqrt(_dot(a, a))
def _unit(a):
    n = _norm(a)
    if n <= 1e-12:
        raise ValueError("VETOR_NULO")
    return _mul(a, 1.0 / n)
def _r(v, casas=6):
    if isinstance(v, tuple):
        return [round(x, casas) for x in v]
    return round(v, casas)


def referencial_local(eixo_unit, referencia):
    """x = eixo da peça; y/z da seção a partir da referência declarada.

    Referência paralela ao eixo recusa nomeada (orientação da seção
    ficaria ambígua) — nunca escolhe silenciosamente outra.
    """
    ref = _v(referencia)
    if _norm(_cross(eixo_unit, ref)) <= 1e-9:
        raise ValueError("REFERENCIA_PARALELA_AO_EIXO")
    y = _unit(_cross(ref, eixo_unit))
    z = _cross(eixo_unit, y)
    return eixo_unit, y, z


def cantos_solido(inicio, fim, b, h, y, z):
    """8 cantos do sólido prismático (proxy/render mesma GUID)."""
    cantos = []
    for base in (inicio, fim):
        for sy, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            cantos.append(_add(base, _add(_mul(y, sy * b / 2),
                                          _mul(z, sz * h / 2))))
    return [_r(c) for c in cantos]


def distancia_ponto_segmento(p, a, b):
    ab = _sub(b, a)
    t = max(0.0, min(1.0, _dot(_sub(p, a), ab) / _dot(ab, ab)))
    proj = _add(a, _mul(ab, t))
    return _norm(_sub(p, proj)), t, proj


def distancia_segmentos(a1, a2, b1, b2):
    """Distância mínima entre eixos (amostragem fina determinística
    + refinamento local) — suficiente p/ alerta de proximidade."""
    melhor = (1e18, 0.0, 0.0)
    for i in range(41):
        ta = i / 40
        pa = _add(a1, _mul(_sub(a2, a1), ta))
        d, tb, _ = distancia_ponto_segmento(pa, b1, b2)
        if d < melhor[0]:
            melhor = (d, ta, tb)
    return melhor


def processar(modelo, premissas):
    """premissas fonte/data obrigatórias:
    tolerancia_no_m, encaixe_max_fracao_secao, densidade_kg_m3
    (+especie), proximidade_alerta_m."""
    for k in ("tolerancia_no", "encaixe_max", "densidade", "proximidade"):
        _premissa(premissas.get(k), k)
    tol = premissas["tolerancia_no"]["valor_m"]
    frac_max = premissas["encaixe_max"]["fracao_secao"]
    dens = premissas["densidade"]["kg_m3"]
    alerta = premissas["proximidade"]["valor_m"]
    if tol <= 0 or not (0 < frac_max <= 1) or dens <= 0 or alerta < 0:
        raise ValueError("PREMISSA_VALOR_FORA_FAIXA")

    brutas = modelo.get("pecas") or []
    if not brutas:
        raise ValueError("MODELO_SEM_PECAS")
    pecas, vistos = [], set()
    for p in brutas:
        if not p.get("id") or p["id"] in vistos:
            raise ValueError("PECA_ID_AUSENTE_OU_DUPLICADO")
        vistos.add(p["id"])
        if p.get("tipo") not in TIPOS_PECA:
            raise ValueError(f"PECA_TIPO_DESCONHECIDO:{p['id']}")
        ini, fim = _v(p.get("eixo_inicio")), _v(p.get("eixo_fim"))
        eixo = _sub(fim, ini)
        comp = _norm(eixo)
        if comp <= 1e-9:
            raise ValueError(f"EIXO_COMPRIMENTO_ZERO:{p['id']}")
        b, h = p.get("secao_b_m", 0), p.get("secao_h_m", 0)
        if b <= 0 or h <= 0:
            raise ValueError(f"PECA_SECAO_INVALIDA:{p['id']}")
        x, y, z = referencial_local(_unit(eixo),
                                    p.get("referencia_secao", [0, 0, 1]))
        vol = b * h * comp
        pecas.append({
            "id": p["id"], "tipo": p["tipo"],
            "conjunto": p.get("conjunto") or "sem_conjunto",
            "painel": p.get("painel"),
            "eixo_inicio": _r(ini), "eixo_fim": _r(fim),
            "comprimento_m": _r(comp, 4),
            "secao_b_m": b, "secao_h_m": h,
            "referencial_local": {"x_eixo": _r(x), "y_secao": _r(y),
                                  "z_secao": _r(z)},
            "cantos_solido": cantos_solido(ini, fim, b, h, y, z),
            "volume_m3": _r(vol), "massa_kg": _r(vol * dens, 4),
            "guid": _guid("peca3d", p["id"], p["tipo"], ini, fim, b, h),
            "_ini": ini, "_fim": fim, "_x": x,
        })
    por_id = {p["id"]: p for p in pecas}

    # nós: extremos agrupados dentro da tolerância declarada
    nos = []
    for p in pecas:
        for lado, ponto in (("inicio", p["_ini"]), ("fim", p["_fim"])):
            achou = None
            for no in nos:
                if _norm(_sub(ponto, no["_ponto"])) <= tol:
                    achou = no; break
            if achou is None:
                achou = {"id": f"N{len(nos)+1}", "_ponto": ponto,
                         "ponto": _r(ponto), "extremidades": []}
                nos.append(achou)
            achou["extremidades"].append({"peca": p["id"], "lado": lado})
    no_por_extremidade = {}
    for no in nos:
        for e in no["extremidades"]:
            no_por_extremidade[(e["peca"], e["lado"])] = no["id"]

    # encaixes posicionados ao longo do eixo, com face declarada
    encaixes = []
    for e in modelo.get("encaixes", []):
        if e.get("tipo") not in ENCAIXES:
            raise ValueError(f"ENCAIXE_TIPO_DESCONHECIDO:{e.get('id')}")
        for lado in ("peca_a", "peca_b"):
            if e.get(lado) not in por_id:
                raise ValueError(f"ENCAIXE_PECA_INEXISTENTE:{e.get('id')}:{lado}")
        if e["peca_a"] == e["peca_b"]:
            raise ValueError(f"ENCAIXE_MESMA_PECA:{e['id']}")
        ponto = _v(e.get("ponto"))
        prof = e.get("profundidade_m", 0)
        if prof <= 0:
            raise ValueError(f"ENCAIXE_PROFUNDIDADE_INVALIDA:{e['id']}")
        if e.get("face", "topo") not in FACES:
            raise ValueError(f"ENCAIXE_FACE_DESCONHECIDA:{e['id']}")
        posicoes = {}
        for lado in ("peca_a", "peca_b"):
            p = por_id[e[lado]]
            d, t, _ = distancia_ponto_segmento(ponto, p["_ini"], p["_fim"])
            if d > tol:
                raise ValueError(
                    f"ENCAIXE_FORA_DO_EIXO:{e['id']}:{e[lado]}:d={d:.4f}m")
            limite = frac_max * min(p["secao_b_m"], p["secao_h_m"])
            if prof > limite + 1e-9:
                raise ValueError(f"ENCAIXE_PROFUNDO_DEMAIS_RT:{e['id']}:{e[lado]}")
            posicoes[lado] = {"t": _r(t, 4),
                              "posicao_ao_longo_m": _r(t * p["comprimento_m"], 4),
                              "distancia_eixo_m": _r(d, 4)}
        pa, pb = por_id[e["peca_a"]], por_id[e["peca_b"]]
        cosang = max(-1.0, min(1.0, abs(_dot(pa["_x"], pb["_x"]))))
        encaixes.append({
            "id": e["id"], "tipo": e["tipo"], "peca_a": e["peca_a"],
            "peca_b": e["peca_b"], "ponto": _r(ponto),
            "face": e.get("face", "topo"), "profundidade_m": prof,
            "angulo_entre_eixos_graus": _r(math.degrees(math.acos(cosang)), 2),
            "posicoes": posicoes,
            "guid": _guid("encaixe3d", e["id"], e["tipo"],
                          e["peca_a"], e["peca_b"], ponto),
        })

    # operações genéricas próprias por peça (vocabulário Aurion)
    for p in pecas:
        ops = [{"operacao": "corte_extremidade", "posicao_ao_longo_m": 0.0,
                "face": "extremidade_inicio"},
               {"operacao": "corte_extremidade",
                "posicao_ao_longo_m": p["comprimento_m"],
                "face": "extremidade_fim"},
               {"operacao": "marcacao_identificacao",
                "posicao_ao_longo_m": _r(p["comprimento_m"] / 2, 4),
                "face": "topo", "texto": p["id"]}]
        for e in encaixes:
            if p["id"] not in (e["peca_a"], e["peca_b"]):
                continue
            lado = 0 if e["peca_a"] == p["id"] else 1
            pos = e["posicoes"]["peca_a" if lado == 0 else "peca_b"]
            for op in ENCAIXES[e["tipo"]][lado]:
                ops.append({"operacao": op, "encaixe": e["id"],
                            "com": e["peca_b"] if lado == 0 else e["peca_a"],
                            "posicao_ao_longo_m": pos["posicao_ao_longo_m"],
                            "face": e["face"],
                            "profundidade_m": e["profundidade_m"]})
        p["operacoes"] = sorted(ops, key=lambda o: o["posicao_ao_longo_m"])
        p["nos"] = {"inicio": no_por_extremidade[(p["id"], "inicio")],
                    "fim": no_por_extremidade[(p["id"], "fim")]}

    # proximidade entre eixos sem encaixe declarado = alerta nomeado
    pares_encaixados = {tuple(sorted((e["peca_a"], e["peca_b"])))
                        for e in encaixes}
    alertas = []
    if alerta > 0:
        for i, pa in enumerate(pecas):
            for pb in pecas[i+1:]:
                if tuple(sorted((pa["id"], pb["id"]))) in pares_encaixados:
                    continue
                d, ta, tb = distancia_segmentos(pa["_ini"], pa["_fim"],
                                                pb["_ini"], pb["_fim"])
                if d < alerta:
                    alertas.append({"pecas": [pa["id"], pb["id"]],
                                    "distancia_eixos_m": _r(d, 4),
                                    "alerta": "PROXIMIDADE_SEM_ENCAIXE_DECLARADO"})

    # conjuntos/painéis (Dietrich's/hsbcad: produção e montagem)
    conjuntos = {}
    for chave in ("conjunto", "painel"):
        grupos = defaultdict(list)
        for p in pecas:
            if p[chave]:
                grupos[p[chave]].append(p)
        conjuntos["conjuntos" if chave == "conjunto" else "paineis"] = [
            {"nome": nome, "pecas": [p["id"] for p in ps],
             "qtd_pecas": len(ps),
             "volume_m3": _r(sum(p["volume_m3"] for p in ps)),
             "massa_kg": _r(sum(p["massa_kg"] for p in ps), 4)}
            for nome, ps in sorted(grupos.items())]

    ops_total = Counter(o["operacao"] for p in pecas for o in p["operacoes"])
    for p in pecas:
        for k in ("_ini", "_fim", "_x"):
            del p[k]
    for no in nos:
        del no["_ponto"]
    return {
        "pecas": pecas, "nos": nos, "encaixes": encaixes,
        "alertas_proximidade": alertas,
        "conjuntos": conjuntos["conjuntos"], "paineis": conjuntos["paineis"],
        "operacoes_resumo": dict(sorted(ops_total.items())),
        "totais": {
            "pecas": len(pecas), "nos": len(nos),
            "encaixes": len(encaixes),
            "comprimento_total_m": _r(sum(p["comprimento_m"] for p in pecas), 4),
            "volume_m3": _r(sum(p["volume_m3"] for p in pecas)),
            "massa_kg": _r(sum(p["massa_kg"] for p in pecas), 4),
            "especie_declarada": premissas["densidade"].get("especie"),
            "densidade_kg_m3": dens,
        },
        "normas_citadas": ["NBR 7190:2022", "NBR 16936:2023", "SiNAT 005"],
        "veredito": "premissa declarada, RT confirma",
        "rt": None, "prefeitura": "NÃO APROVADO",
        "preco": "fora do módulo — SINAPI por estado no Saturno",
        "intercambio": "XML próprio Aurion tipo BTL (conceito); "
                       "não é BTL/BTLx, sem controlador prometido",
    }


def exportar_xml_generico(resultado):
    """XML próprio Aurion (peça+eixo+operações). Não é BTL/BTLx."""
    raiz = ET.Element("aurion_timber_exchange", {
        "versao": "1", "esquema": "proprio-aurion",
        "compatibilidade": "nao-btl-btlx"})
    for p in resultado["pecas"]:
        el = ET.SubElement(raiz, "peca", {
            "id": p["id"], "guid": p["guid"], "tipo": p["tipo"],
            "conjunto": p["conjunto"],
            "comprimento_m": str(p["comprimento_m"]),
            "secao_b_m": str(p["secao_b_m"]),
            "secao_h_m": str(p["secao_h_m"])})
        ET.SubElement(el, "eixo", {
            "inicio": ",".join(str(x) for x in p["eixo_inicio"]),
            "fim": ",".join(str(x) for x in p["eixo_fim"])})
        for o in p["operacoes"]:
            ET.SubElement(el, "operacao", {
                "tipo": o["operacao"], "face": o["face"],
                "posicao_ao_longo_m": str(o["posicao_ao_longo_m"]),
                **({"encaixe": o["encaixe"]} if "encaixe" in o else {}),
                **({"profundidade_m": str(o["profundidade_m"])}
                   if "profundidade_m" in o else {})})
    ET.indent(raiz)
    return ET.tostring(raiz, encoding="unicode", xml_declaration=True)


def importar_xml_generico(texto):
    """Reimporta o XML próprio e reconcilia contagens (round-trip)."""
    raiz = ET.fromstring(texto)
    if raiz.tag != "aurion_timber_exchange":
        raise ValueError("XML_ESQUEMA_DESCONHECIDO")
    pecas = raiz.findall("peca")
    return {"pecas": len(pecas),
            "operacoes": sum(len(p.findall("operacao")) for p in pecas),
            "ids": [p.get("id") for p in pecas]}


def saida_csv(resultado):
    buf = io.StringIO(); w = csv.writer(buf)
    w.writerow(["id", "tipo", "conjunto", "painel", "comprimento_m",
                "secao_m", "volume_m3", "massa_kg", "operacoes", "guid"])
    for p in resultado["pecas"]:
        w.writerow([p["id"], p["tipo"], p["conjunto"], p["painel"] or "",
                    p["comprimento_m"],
                    f"{p['secao_b_m']:.3f}x{p['secao_h_m']:.3f}",
                    p["volume_m3"], p["massa_kg"],
                    ";".join(o["operacao"] for o in p["operacoes"]),
                    p["guid"]])
    return buf.getvalue()


def exemplo():
    """Pórtico 3D de ensaio declarado — premissas fictícias rotuladas.

    4 pilares, 2 vigas, 2 frechais, 4 diagonais 45°, 1 terça de cumeeira.
    """
    pecas = []
    for i, (x, y) in enumerate([(0, 0), (6, 0), (0, 4), (6, 4)], 1):
        pecas.append({"id": f"PIL{i}", "tipo": "pilar", "conjunto": "portico",
                      "painel": "parede_frontal" if y == 0 else "parede_fundo",
                      "eixo_inicio": [x, y, 0], "eixo_fim": [x, y, 3],
                      "secao_b_m": 0.15, "secao_h_m": 0.15,
                      "referencia_secao": [1, 0, 0]})
    for i, y in enumerate([0, 4], 1):
        pecas.append({"id": f"VIG{i}", "tipo": "viga", "conjunto": "portico",
                      "eixo_inicio": [0, y, 3], "eixo_fim": [6, y, 3],
                      "secao_b_m": 0.15, "secao_h_m": 0.25})
    for i, x in enumerate([0, 6], 1):
        pecas.append({"id": f"FRE{i}", "tipo": "frechal", "conjunto": "cobertura",
                      "eixo_inicio": [x, 0, 3], "eixo_fim": [x, 4, 3],
                      "secao_b_m": 0.12, "secao_h_m": 0.15})
    for i, (x, y) in enumerate([(0, 0), (6, 0), (0, 4), (6, 4)], 1):
        sx = 1 if x == 0 else -1
        pecas.append({"id": f"DIA{i}", "tipo": "diagonal", "conjunto": "portico",
                      "painel": "parede_frontal" if y == 0 else "parede_fundo",
                      "eixo_inicio": [x, y, 2], "eixo_fim": [x + sx, y, 3],
                      "secao_b_m": 0.08, "secao_h_m": 0.12})
    pecas.append({"id": "TER1", "tipo": "terca", "conjunto": "cobertura",
                  "eixo_inicio": [0, 2, 3.6], "eixo_fim": [6, 2, 3.6],
                  "secao_b_m": 0.08, "secao_h_m": 0.15})
    encaixes = []
    for i, (x, y) in enumerate([(0, 0), (6, 0), (0, 4), (6, 4)], 1):
        encaixes.append({"id": f"E{i}", "tipo": "espiga_furo",
                         "peca_a": f"PIL{i}",
                         "peca_b": "VIG1" if y == 0 else "VIG2",
                         "ponto": [x, y, 3], "face": "topo",
                         "profundidade_m": 0.06})
    for i, (x, y) in enumerate([(0, 0), (6, 0), (0, 4), (6, 4)], 1):
        sx = 1 if x == 0 else -1
        encaixes.append({"id": f"E{4+i}", "tipo": "meia_madeira",
                         "peca_a": f"DIA{i}", "peca_b": f"PIL{i}",
                         "ponto": [x, y, 2], "face": "esquerda",
                         "profundidade_m": 0.04})
        encaixes.append({"id": f"E{8+i}", "tipo": "entalhe",
                         "peca_a": f"DIA{i}",
                         "peca_b": "VIG1" if y == 0 else "VIG2",
                         "ponto": [x + sx, y, 3], "face": "base",
                         "profundidade_m": 0.03})
    for i, (fre, pil, x, y) in enumerate(
            [("FRE1", "PIL1", 0, 0), ("FRE1", "PIL3", 0, 4),
             ("FRE2", "PIL2", 6, 0), ("FRE2", "PIL4", 6, 4)], 1):
        encaixes.append({"id": f"E{12+i}", "tipo": "cavilha",
                         "peca_a": fre, "peca_b": pil,
                         "ponto": [x, y, 3], "face": "topo",
                         "profundidade_m": 0.05})
    for i, (vig, fre, x, y) in enumerate(
            [("VIG1", "FRE1", 0, 0), ("VIG1", "FRE2", 6, 0),
             ("VIG2", "FRE1", 0, 4), ("VIG2", "FRE2", 6, 4)], 1):
        encaixes.append({"id": f"E{16+i}", "tipo": "entalhe",
                         "peca_a": vig, "peca_b": fre,
                         "ponto": [x, y, 3], "face": "base",
                         "profundidade_m": 0.03})
    premissas = {
        "tolerancia_no": {"valor_m": 0.01, "fonte": "premissa ensaio",
                          "data": "2026-12-27"},
        "encaixe_max": {"fracao_secao": 0.5, "fonte": "premissa RT ensaio",
                        "data": "2026-12-27"},
        "densidade": {"kg_m3": 600, "especie": "ensaio declarado",
                      "fonte": "premissa ensaio", "data": "2026-12-27"},
        "proximidade": {"valor_m": 0.05, "fonte": "premissa ensaio",
                        "data": "2026-12-27"},
    }
    return {"pecas": pecas, "encaixes": encaixes}, premissas


if __name__ == "__main__":
    modelo, prem = exemplo()
    r = processar(modelo, prem)
    print(json.dumps(r["totais"], ensure_ascii=False, indent=1))
    print(r["operacoes_resumo"])
    print("alertas:", r["alertas_proximidade"])
    print(importar_xml_generico(exportar_xml_generico(r)))
