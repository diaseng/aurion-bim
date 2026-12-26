#!/usr/bin/env python3
"""Resistencia e secoes com RT declarado (rodada 38).

Fecha a fatia seguinte ao caminho de carga vertical (rodada 37):
a DEMANDA ja calculada no mesmo federado um GUID (lote-base
Lavras 10x20) — momento do caibro, do lance da escada e do lance
da rampa, axial da diagonal do contraventamento (rodada 36) e
reacao total nomeada na fundacao — encontra a VERIFICACAO de
secao, mas secao, material, resistencia admissivel, modulo de
elasticidade, area de apoio e tensao admissivel do solo NAO sao
inventados pelo software nem vem de tabela embutida: sao
declaracao do responsavel tecnico, com fonte nomeada, elemento a
elemento. Sem declaracao, cada elemento sai ausencia_declarada
com a demanda pronta e o campo vazio para o RT; com declaracao,
o software faz so a aritmetica conferivel a mao de secao
retangular declarada (A=b*h, I=b*h^3/12, W=b*h^2/6,
sigma=M/W ou N/A, utilizacao=sigma/sigma_adm, W requerido,
flecha elastica 5*w*L^4/(384*E*I) quando o RT declara E) e
compara com o limite que o proprio RT declarou, nomeando a
fonte. Utilizacao acima de 1 nao e "reprovado pelo software":
e fora do limite declarado pelo RT, e o veredito segue dele.

Declaracao parcial vale: elemento nao declarado fica ausencia.
Declaracao sem fonte, com campo desconhecido, nao positivo ou
nao numerico e recusada sem clamp e sem alterar o modelo.
Exemplo ficticio separado (declaracao_exemplo_ficticia) serve so
para conferir a aritmetica nos testes/memoria; nao e aplicado ao
modelo, nao e tabela de norma e nao e recomendacao de secao.
Armadura, cisalhamento/puncao/torcao, flambagem da diagonal,
ligacoes, combinacoes/ponderacao, fissuracao, distribuicao real
entre sapatas, sondagem/recalque e preco seguem ausencia
declarada. Normas citadas por numero e assunto, tabela
licenciada nao embutida. Selo anteprojeto: software e ferramenta,
veredito e do RT habilitado com ART/RRT; Cleber e projetista.
"""
from __future__ import annotations

import copy

from comum import SELO, guid, preco_com_fonte
import carga_vertical
import contraventamento
import cobertura

AUS = "ausencia_declarada"
ELEMENTOS_FLEXAO = ("caibro", "escada", "rampa")
ELEMENTOS = ELEMENTOS_FLEXAO + ("diagonal", "fundacao")
CAMPOS = {
    "caibro": {"b_m", "h_m", "sigma_adm_mpa", "e_mpa",
               "flecha_limite_mm", "material", "fonte"},
    "escada": {"b_m", "h_m", "sigma_adm_mpa", "e_mpa",
               "flecha_limite_mm", "material", "fonte"},
    "rampa": {"b_m", "h_m", "sigma_adm_mpa", "e_mpa",
              "flecha_limite_mm", "material", "fonte"},
    "diagonal": {"b_m", "h_m", "sigma_adm_mpa", "material", "fonte"},
    "fundacao": {"area_apoio_total_m2", "sigma_adm_solo_kpa",
                 "material", "fonte"},
}
OBRIGATORIOS = {
    "caibro": ("b_m", "h_m", "sigma_adm_mpa", "fonte"),
    "escada": ("b_m", "h_m", "sigma_adm_mpa", "fonte"),
    "rampa": ("b_m", "h_m", "sigma_adm_mpa", "fonte"),
    "diagonal": ("b_m", "h_m", "sigma_adm_mpa", "fonte"),
    "fundacao": ("area_apoio_total_m2", "sigma_adm_solo_kpa", "fonte"),
}
NORMAS = [
    "ABNT NBR 6118 (projeto de estruturas de concreto)",
    "ABNT NBR 7190 (estruturas de madeira, conforme aplicavel)",
    "ABNT NBR 8800 (estruturas de aco, conforme aplicavel)",
    "ABNT NBR 6122 (projeto e execucao de fundacoes)",
    "ABNT NBR 6120 (cargas para o calculo de estruturas)",
    "ABNT NBR 8681 (acoes e seguranca nas estruturas)",
    "ABNT NBR 9050 (acessibilidade a edificacoes)",
    "ABNT NBR 6492 (representacao de projetos de arquitetura)",
]
AUSENCIAS = [
    "secao, material e resistencia admissivel reais de caibro, "
    "escada, rampa e diagonal (declaracao do RT com fonte)",
    "armadura, bitola, espacamento, cobrimento e ancoragem (RT)",
    "cisalhamento, puncao e torcao (RT)",
    "flambagem/esbeltez da diagonal e ligacoes/apoios reais (RT)",
    "combinacoes de acoes e coeficientes de ponderacao (RT)",
    "fissuracao e conforto/vibracao (RT, copia licenciada)",
    "distribuicao real da reacao entre sapatas, sondagem, "
    "tensao admissivel real do solo e recalque (RT/geotecnia)",
    "edicao vigente e tabelas das normas citadas (copia "
    "licenciada do RT)",
    "preco e BDI com fonte e data (Saturno/RT)",
]
TRI_LEVE, TRI_RENDER = 240, 15000


def declaracao_exemplo_ficticia():
    """Exemplo FICTICIO so para conferir a aritmetica.

    Nao aplicado ao modelo, nao e tabela de norma, nao e
    recomendacao: o RT real declara secao/resistencia com a
    fonte dele (norma licenciada, fabricante, ensaio)."""
    fonte = ("declaracao ficticia do exemplo, so para conferir "
             "a aritmetica; nao e tabela de norma")
    return {
        "caibro": {"b_m": 0.05, "h_m": 0.10, "sigma_adm_mpa": 10.0,
                   "e_mpa": 10000.0, "flecha_limite_mm": 10.0,
                   "material": "ficticio do exemplo", "fonte": fonte},
        "escada": {"b_m": 0.90, "h_m": 0.12, "sigma_adm_mpa": 12.0,
                   "e_mpa": 25000.0, "flecha_limite_mm": 20.0,
                   "material": "ficticio do exemplo", "fonte": fonte},
        "rampa": {"b_m": 1.20, "h_m": 0.12, "sigma_adm_mpa": 12.0,
                  "e_mpa": 25000.0, "flecha_limite_mm": 20.0,
                  "material": "ficticio do exemplo", "fonte": fonte},
        "diagonal": {"b_m": 0.05, "h_m": 0.10, "sigma_adm_mpa": 10.0,
                     "material": "ficticio do exemplo",
                     "fonte": fonte},
        "fundacao": {"area_apoio_total_m2": 2.56,
                     "sigma_adm_solo_kpa": 100.0,
                     "material": "ficticio do exemplo",
                     "fonte": fonte},
    }


def modelo_caso_resistencia():
    """Federado da rodada 37 intacto, SEM declaracao do RT."""
    m = carga_vertical.modelo_caso_carga()
    m.declaracao_rt = {}
    inst = {"nome": "verificacao-secoes-rt",
            "tipo": "verificacao-secoes-rt",
            "guid": guid("verificacao-secoes-rt"),
            "hospedeiro_guid": guid("caminho-carga-vertical"),
            "triangulos_modelo_leve": TRI_LEVE,
            "triangulos_render": TRI_RENDER, "selo": SELO}
    m.instancias[inst["guid"]] = inst
    return m


def _validar(declaracao):
    if not isinstance(declaracao, dict):
        raise ValueError("declaracao do RT deve ser objeto por "
                         "elemento: recusado sem clamp")
    for elemento, campos in declaracao.items():
        if elemento not in CAMPOS:
            raise ValueError(
                f"elemento fora do escopo: {elemento!r} "
                f"(validos: {list(ELEMENTOS)}): recusado sem clamp")
        if not isinstance(campos, dict):
            raise ValueError(f"declaracao de {elemento} deve ser "
                             "objeto de campos: recusado sem clamp")
        desconhecido = set(campos) - CAMPOS[elemento]
        if desconhecido:
            raise ValueError(
                f"campo fora do escopo em {elemento}: "
                f"{sorted(desconhecido)}: recusado sem clamp")
        faltando = [c for c in OBRIGATORIOS[elemento]
                    if c not in campos]
        if faltando:
            raise ValueError(
                f"declaracao de {elemento} incompleta, falta "
                f"{faltando}: recusado sem clamp, sem presumir")
        fonte = campos["fonte"]
        if not isinstance(fonte, str) or not fonte.strip():
            raise ValueError(
                f"declaracao de {elemento} sem fonte nomeada: "
                "recusado sem clamp, resistencia sem fonte nao entra")
        for k, v in campos.items():
            if k in ("fonte", "material"):
                if not isinstance(v, str) or not v.strip():
                    raise ValueError(
                        f"campo {k} de {elemento} deve ser texto "
                        "nao vazio: recusado sem clamp")
            elif isinstance(v, bool) or not isinstance(v, (int, float)) \
                    or v <= 0:
                raise ValueError(
                    f"campo {k} de {elemento} deve ser numero "
                    f"positivo, recebido {v!r}: recusado sem clamp, "
                    "secao/resistencia e decisao do RT")


def declarar_rt(modelo, declaracao):
    """Registra a declaracao do RT no modelo (validada antes).

    Recusa nao altera a declaracao anterior. Devolve a memoria
    ja verificada com a declaracao registrada."""
    _validar(declaracao)
    modelo.declaracao_rt = copy.deepcopy(declaracao)
    return memoria(modelo)


def demandas(modelo):
    """Demanda do mesmo federado (rodadas 36-37), sem espelho."""
    cg = carga_vertical.memoria(modelo)["resultados"]
    cv = contraventamento.memoria(modelo)["resultados"]
    corrida = cobertura.sincronizar_cobertura(modelo)["projecao_m"][1] / 2
    cob, esc, ram = cg["cobertura"], cg["escada"], cg["rampa"]
    return {
        "caibro": {"momento_knm": cob["momento_caibro_knm"],
                   "w_kn_m": round(cob["carga_por_caibro_kn"] / corrida, 4),
                   "vao_m": corrida,
                   "guid": guid("telhado-cozinha")},
        "escada": {"momento_knm": esc["momento_maximo_knm"],
                   "w_kn_m": esc["carga_linear_kn_m"],
                   "vao_m": esc["vao_horizontal_m"],
                   "guid": guid("escada-interna-casa")},
        "rampa": {"momento_knm": ram["momento_lance_knm"],
                  "w_kn_m": ram["carga_linear_lance_kn_m"],
                  "vao_m": ram["vao_lance_m"],
                  "guid": guid("rampa-acesso-casa")},
        "diagonal": {"axial_kn": cv["axial_diagonal_kn"],
                     "guid": guid("parede-cozinha")},
        "fundacao": {"reacao_total_kn": cg["total_fundacao_kn"],
                     "guid": guid("sapata-cozinha")},
    }


def memoria(modelo, declaracao_rt=None):
    """Memoria da verificacao conferivel a mao. Nao altera o
    modelo. declaracao_rt opcional sobrepoe a registrada so
    nesta leitura (ex.: exemplo ficticio rotulado)."""
    decl = copy.deepcopy(
        declaracao_rt if declaracao_rt is not None
        else getattr(modelo, "declaracao_rt", {}))
    _validar(decl)
    dem = demandas(modelo)
    passos = []

    def passo(nome, formula, sub, valor, unidade):
        passos.append({"passo": nome, "formula": formula,
                       "substituicao": sub,
                       "valor": round(valor, 8) if abs(valor) < 0.01
                       else round(valor, 4),
                       "unidade": unidade})
        return valor

    resultados = {}
    for elemento in ELEMENTOS_FLEXAO:
        d, c = dem[elemento], decl.get(elemento)
        base = {"demanda": d, "guid": d["guid"]}
        if c is None:
            resultados[elemento] = {
                **base, "secao": AUS, "resistencia": AUS,
                "tensao_mpa": AUS, "utilizacao": AUS, "flecha_mm": AUS,
                "estado": AUS,
                "aviso": "secao/resistencia sao declaracao do RT "
                         "com fonte; demanda pronta, campo vazio"}
            continue
        b, h = c["b_m"], c["h_m"]
        area = passo(f"area da secao declarada ({elemento})",
                     "A = b*h", f"{b:.2f}*{h:.2f}", b * h, "m2")
        inercia = passo(f"inercia da secao declarada ({elemento})",
                        "I = b*h^3/12", f"{b:.2f}*{h:.2f}^3/12",
                        b * h ** 3 / 12, "m4")
        modulo = passo(f"modulo resistente declarado ({elemento})",
                       "W = b*h^2/6", f"{b:.2f}*{h:.2f}^2/6",
                       b * h ** 2 / 6, "m3")
        sigma = passo(f"tensao de flexao ({elemento})",
                      "sigma = M/W",
                      f"{d['momento_knm']:.3f}/{modulo:.6f}/1000",
                      d["momento_knm"] / modulo / 1000, "MPa")
        util = passo(f"utilizacao ({elemento})",
                     "sigma/sigma_adm_declarado",
                     f"{sigma:.3f}/{c['sigma_adm_mpa']:.2f}",
                     sigma / c["sigma_adm_mpa"], "-")
        w_req = passo(f"W requerido ({elemento})",
                      "W_req = M/sigma_adm_declarado",
                      f"{d['momento_knm']:.3f}/"
                      f"{c['sigma_adm_mpa'] * 1000:.0f}",
                      d["momento_knm"] / (c["sigma_adm_mpa"] * 1000),
                      "m3")
        flecha = AUS
        if "e_mpa" in c:
            flecha = passo(
                f"flecha elastica biapoiada ({elemento})",
                "delta = 5*w*L^4/(384*E*I)",
                f"5*{d['w_kn_m']:.3f}*{d['vao_m']:.2f}^4/"
                f"(384*{c['e_mpa'] * 1000:.0f}*{inercia:.6f})*1000",
                5 * d["w_kn_m"] * d["vao_m"] ** 4
                / (384 * c["e_mpa"] * 1000 * inercia) * 1000, "mm")
        resultados[elemento] = {
            **base,
            "secao_declarada_m": [b, h],
            "material_declarado": c.get("material", AUS),
            "sigma_adm_declarado_mpa": c["sigma_adm_mpa"],
            "fonte": c["fonte"],
            "area_m2": round(area, 6), "inercia_m4": round(inercia, 8),
            "modulo_resistente_m3": round(modulo, 8),
            "tensao_mpa": round(sigma, 3),
            "utilizacao": round(util, 3),
            "w_requerido_m3": round(w_req, 8),
            "flecha_mm": round(flecha, 3) if flecha != AUS else AUS,
            "flecha_limite_declarado_mm":
                c.get("flecha_limite_mm", AUS),
            "estado": "dentro_do_limite_rt" if util <= 1
                      else "fora_do_limite_rt",
            "aviso": "comparacao com o limite declarado pelo RT; "
                     "veredito e do RT com ART/RRT"}

    d, c = dem["diagonal"], decl.get("diagonal")
    if c is None:
        resultados["diagonal"] = {
            "demanda": d, "guid": d["guid"], "secao": AUS,
            "resistencia": AUS, "tensao_mpa": AUS, "utilizacao": AUS,
            "estado": AUS,
            "aviso": "secao/resistencia da diagonal sao declaracao "
                     "do RT com fonte; flambagem ausencia (RT)"}
    else:
        area = passo("area da secao declarada (diagonal)", "A = b*h",
                     f"{c['b_m']:.2f}*{c['h_m']:.2f}",
                     c["b_m"] * c["h_m"], "m2")
        sigma = passo("tensao axial media (diagonal)", "sigma = N/A",
                      f"{d['axial_kn']:.3f}/{area:.4f}/1000",
                      d["axial_kn"] / area / 1000, "MPa")
        util = passo("utilizacao (diagonal)",
                     "sigma/sigma_adm_declarado",
                     f"{sigma:.3f}/{c['sigma_adm_mpa']:.2f}",
                     sigma / c["sigma_adm_mpa"], "-")
        resultados["diagonal"] = {
            "demanda": d, "guid": d["guid"],
            "secao_declarada_m": [c["b_m"], c["h_m"]],
            "material_declarado": c.get("material", AUS),
            "sigma_adm_declarado_mpa": c["sigma_adm_mpa"],
            "fonte": c["fonte"], "area_m2": round(area, 6),
            "tensao_mpa": round(sigma, 3),
            "utilizacao": round(util, 3),
            "a_requerida_m2": round(
                d["axial_kn"] / (c["sigma_adm_mpa"] * 1000), 8),
            "flambagem": AUS,
            "estado": "dentro_do_limite_rt" if util <= 1
                      else "fora_do_limite_rt",
            "aviso": "tensao media apenas; flambagem/ligacoes "
                     "ausencia (RT); veredito e do RT"}

    d, c = dem["fundacao"], decl.get("fundacao")
    if c is None:
        resultados["fundacao"] = {
            "demanda": d, "guid": d["guid"], "area_apoio": AUS,
            "solo": AUS, "pressao_media_kpa": AUS, "utilizacao": AUS,
            "estado": AUS,
            "aviso": "area de apoio e tensao admissivel do solo "
                     "sao declaracao do RT/geotecnia com fonte"}
    else:
        pressao = passo("pressao media na area declarada (fundacao)",
                        "p = N/A_apoio_total",
                        f"{d['reacao_total_kn']:.3f}/"
                        f"{c['area_apoio_total_m2']:.2f}",
                        d["reacao_total_kn"]
                        / c["area_apoio_total_m2"], "kPa")
        util = passo("utilizacao (fundacao)",
                     "p/sigma_adm_solo_declarado",
                     f"{pressao:.3f}/{c['sigma_adm_solo_kpa']:.2f}",
                     pressao / c["sigma_adm_solo_kpa"], "-")
        resultados["fundacao"] = {
            "demanda": d, "guid": d["guid"],
            "area_apoio_total_declarada_m2":
                c["area_apoio_total_m2"],
            "sigma_adm_solo_declarado_kpa":
                c["sigma_adm_solo_kpa"],
            "fonte": c["fonte"],
            "pressao_media_kpa": round(pressao, 3),
            "utilizacao": round(util, 3),
            "a_requerida_m2": round(
                d["reacao_total_kn"] / c["sigma_adm_solo_kpa"], 4),
            "distribuicao_entre_sapatas": AUS,
            "estado": "dentro_do_limite_rt" if util <= 1
                      else "fora_do_limite_rt",
            "aviso": "pressao media na area total declarada; "
                     "distribuicao real/sondagem ausencia (RT)"}

    declarados = sorted(decl)
    return {
        "projeto_tipo": "casa unifamiliar ficticia, lote-base "
                        "10x20 m, verificacao de secoes com RT "
                        "declarado",
        "guids": {n: guid(n) for n in (
            "parede-cozinha", "telhado-cozinha",
            "escada-interna-casa", "rampa-acesso-casa",
            "caminho-carga-vertical", "verificacao-secoes-rt",
            "sapata-cozinha")},
        "declaracao_rt": decl,
        "elementos_declarados": declarados,
        "elementos_ausencia_declarada":
            [e for e in ELEMENTOS if e not in decl],
        "demandas_fonte": "rodada 37 (carga vertical) e rodada 36 "
                          "(axial da diagonal), mesmo federado; "
                          "demanda arredondada a 3 casas da memoria",
        "normas_citadas": NORMAS,
        "passos": passos,
        "resultados": resultados,
        "triangulos_modelo_leve": TRI_LEVE,
        "triangulos_render": TRI_RENDER,
        "ausencias_declaradas": AUSENCIAS,
        "veredito": AUS + ": veredito e do responsavel tecnico "
                    "habilitado com ART/RRT; software e ferramenta",
        "selo": SELO,
    }


def memoria_exemplo_ficticio(modelo):
    """Aritmetica do exemplo ficticio, rotulada e separada."""
    mem = memoria(modelo, declaracao_exemplo_ficticia())
    mem["exemplo"] = ("FICTICIO, so para conferir a aritmetica; "
                      "nao aplicado ao modelo, nao e tabela de "
                      "norma nem recomendacao de secao")
    return mem


def vista_orcamento_secoes(modelo):
    mem = memoria(modelo)
    itens = []
    for elemento in ELEMENTOS:
        r = mem["resultados"][elemento]
        itens.append({
            "item": f"secao/resistencia declarada ({elemento})",
            "quantidade": (r.get("secao_declarada_m")
                           or r.get("area_apoio_total_declarada_m2")
                           or AUS),
            "unidade": "m (b x h) / m2 apoio" if elemento == "fundacao"
                       else "m (b x h)",
            "preco": preco_com_fonte(),
            "aviso": "quantidade so com declaracao do RT; "
                     "preco com fonte e data (Saturno)"})
    return {"itens": itens, "total": AUS, "bdi": AUS, "selo": SELO}


def matriz_par_a_par_secoes(modelo):
    mem = memoria(modelo)
    guids = set(mem["guids"].values())
    pares = [
        ("secoes-rt", "carga-vertical", "demanda M/N da rodada 37"),
        ("secoes-rt", "contraventamento", "axial da diagonal R36"),
        ("secoes-rt", "fundacao", "pressao media area declarada"),
        ("secoes-rt", "orcamento", "secao declarada sem preco"),
        ("secoes-rt", "pranchas", "EST-06 do mesmo modelo"),
        ("secoes-rt", "declaracao-rt", "fonte nomeada ou ausencia"),
    ]
    return {"pares": [{"de": a, "para": b, "via": v,
                       "guids_no_modelo": guids <=
                       ({i["guid"] for i in modelo.instancias.values()}
                        | set(modelo.paredes))}
                      for a, b, v in pares],
            "selo": SELO}
