#!/usr/bin/env python3
"""Calculo estrutural/dimensionamento do projeto-tipo (rodada 33).

Fila nomeada na rodada 32: calculos estruturais/dimensionamento
completos (premissas/normas citadas, ausencia declarada) e pranchas
por disciplina no mesmo GUID (pranchas.py). Aqui a cadeia completa
do subsistema declarado do caso ficticio federado (rodadas 20-32):
laje 3,60x2,40 m -> 2 vigas vao 3,60 m -> 4 pilares altura dos
niveis (2,80 m) -> 4 sapatas 0,80x0,80 m, parede ancorada
terreo->cobertura, lote-base Lavras 10x20. Um GUID por instancia,
sem espelho: editar premissa ou mover nivel recalcula a cadeia com
os mesmos GUIDs.

PREMISSAS DECLARADAS DO CASO (conferir a aritmetica, nao sao tabela
de norma nem recomendacao): carga permanente g=3,0 kN/m2, variavel
q=2,0 kN/m2, coeficientes de ponderacao 1,4/1,4, peso especifico
do concreto 25 kN/m3, fck=25 MPa, fyk=500 MPa, gama_c=1,4,
gama_s=1,15, bloco retangular simplificado alfa=0,85/lambda=0,8,
braco da laje 0,9d, trelica de cisalhamento 45 graus com braco
0,9d, E=25.000 MPa, altura util viga d=0,36 m e laje d=0,09 m,
viga biapoiada, faixa de laje de 1 m no menor vao, comprimento de
flambagem do pilar = altura entre niveis. Carga de uso real,
combinacoes, vento/sismo, parede/cobertura/escada/rampa neste
caminho de carga, armadura minima/bitola/espacamento, cobrimento,
fissuracao, flecha limite, excentricidade/2a ordem do pilar,
solo/tensao admissivel/recalque e preco sao AUSENCIA DECLARADA
campo RT/geotecnia/fabricante: sem o campo, nenhum veredito de
conformidade e emitido. Com limite RT fornecido, compara com o
limite e nomeia a fonte; nunca clamp: secao que nao fecha o
momento ou sapata requerida que se sobrepoe e recusada sem alterar
o modelo. Norma citada por numero e assunto, tabela licenciada nao
embutida. Selo anteprojeto: software e ferramenta, veredito e do
responsavel tecnico habilitado com ART/RRT.
"""
from __future__ import annotations

import math

from comum import SELO, guid, preco_com_fonte
import disciplinas
import rampa

AUS = "ausencia_declarada"
EPS = 1e-9

PREMISSAS_CASO = {
    "g_kn_m2": 3.0, "q_kn_m2": 2.0,
    "gama_g": 1.4, "gama_q": 1.4,
    "peso_concreto_kn_m3": 25.0,
    "fck_mpa": 25.0, "fyk_mpa": 500.0,
    "gama_c": 1.4, "gama_s": 1.15,
    "alfa_bloco": 0.85, "lambda_bloco": 0.8,
    "e_mpa": 25000.0,
    "d_viga_m": 0.36, "d_laje_m": 0.09,
}
NORMAS = [
    "ABNT NBR 6118 (projeto de estruturas de concreto)",
    "ABNT NBR 6120 (acoes para o calculo de estruturas)",
    "ABNT NBR 8681 (acoes e seguranca nas estruturas)",
    "ABNT NBR 6122 (projeto e execucao de fundacoes)",
    "ABNT NBR 6123 (forcas devidas ao vento)",
    "ABNT NBR 15575 (desempenho de edificacoes habitacionais)",
    "ABNT NBR 6492 (representacao de projetos de arquitetura)",
]
AUSENCIAS = [
    "carga de uso real e combinacoes de acoes (RT)",
    "vento, sismo e acoes horizontais (RT)",
    "parede, cobertura, escada e rampa neste caminho de carga (RT)",
    "armadura minima, bitola, espacamento e ancoragem (RT)",
    "cobrimento, fissuracao e limite de flecha (RT)",
    "excentricidade, 2a ordem e armadura do pilar (RT)",
    "sondagem, tensao admissivel do solo e recalque (RT/geotecnia)",
    "edicao vigente e tabelas das normas citadas (copia licenciada do RT)",
    "preco e BDI com fonte e data (Saturno/RT)",
]


def _inst(modelo, nome):
    return modelo.instancias[guid(nome)]


def modelo_caso_calculo():
    """Federado da rodada 32 intacto + premissas declaradas do caso."""
    m = rampa.modelo_caso_rampa()
    m.calculo_premissas = dict(PREMISSAS_CASO)
    return m


def _validar_premissas(p):
    for k, v in p.items():
        if v is None or v <= 0:
            raise ValueError(
                f"premissa {k} deve ser positiva, recebido {v!r}: "
                "recusado sem clamp, premissa e decisao do RT")
    if p["lambda_bloco"] >= 2 or p["alfa_bloco"] > 1:
        raise ValueError("bloco simplificado fora do modelo declarado: "
                         "recusado sem clamp, modelo e decisao do RT")


def memoria(modelo, limites_rt=None):
    """Memoria de calculo conferivel a mao da cadeia declarada.

    limites_rt opcional: {flecha_limite_mm, sigma_adm_solo_kpa,
    xd_limite} fornecidos pelo RT; sem eles, ausencia declarada e
    nenhum veredito. Nao altera o modelo."""
    p = dict(getattr(modelo, "calculo_premissas", PREMISSAS_CASO))
    _validar_premissas(p)
    limites_rt = limites_rt or {}
    parede = disciplinas._parede(modelo)
    laje = _inst(modelo, "laje-cozinha")["parametros"]
    vig = _inst(modelo, "viga-estrutura-cozinha")["parametros"]
    pil = _inst(modelo, "pilar-estrutura-cozinha")["parametros"]
    sap = _inst(modelo, "sapata-cozinha")["parametros"]
    amb_l, amb_c = laje["ambiente_largura_m"], laje["ambiente_comprimento_m"]
    area = amb_l * amb_c
    altura = parede["altura_m"]
    if p["d_viga_m"] >= vig["secao_altura_m"] or \
            p["d_laje_m"] >= laje["espessura_m"]:
        raise ValueError("altura util declarada maior que a secao: "
                         "recusado sem clamp, cobrimento e campo do RT")

    passos = []

    def passo(nome, formula, substituicao, valor, unidade):
        import re as _re
        substituicao = _re.sub(
            r"\d+\.\d{7,}",
            lambda mm: f"{float(mm.group()):.4f}".rstrip("0").rstrip("."),
            substituicao)
        passos.append({"passo": nome, "formula": formula,
                       "substituicao": substituicao,
                       "valor": round(valor, 4), "unidade": unidade})
        return valor

    # 1) acoes na laje
    pk = passo("carga caracteristica na laje", "pk = g + q",
               f"{p['g_kn_m2']} + {p['q_kn_m2']}",
               p["g_kn_m2"] + p["q_kn_m2"], "kN/m2")
    pd = passo("carga de calculo na laje", "pd = gama_g*g + gama_q*q",
               f"{p['gama_g']}*{p['g_kn_m2']} + {p['gama_q']}*{p['q_kn_m2']}",
               p["gama_g"] * p["g_kn_m2"] + p["gama_q"] * p["q_kn_m2"],
               "kN/m2")
    total_k = passo("carga total caracteristica da laje", "Pk = pk*A",
                    f"{pk}*{area}", pk * area, "kN")
    total_d = passo("carga total de calculo da laje", "Pd = pd*A",
                    f"{pd}*{area}", pd * area, "kN")

    # 2) faixa de laje de 1 m no menor vao
    w_laje_d = pd * 1.0
    m_laje = passo("momento da faixa de laje (1 m, menor vao)",
                   "Md = w*L^2/8", f"{w_laje_d}*{amb_c}^2/8",
                   w_laje_d * amb_c ** 2 / 8, "kN.m/m")
    fyd = p["fyk_mpa"] / p["gama_s"] * 1000  # kN/m2
    as_laje = passo("aco requerido da laje (braco declarado 0,9d)",
                    "As = Md/(fyd*0,9*d)",
                    f"{m_laje:.3f}/({fyd:.0f}*0,9*{p['d_laje_m']})",
                    m_laje / (fyd * 0.9 * p["d_laje_m"]) * 1e4, "cm2/m")

    # 3) viga: area tributaria metade do menor lado + peso proprio
    trib = amb_c / 2
    pp_viga_k = vig["secao_largura_m"] * vig["secao_altura_m"] \
        * p["peso_concreto_kn_m3"]
    w_viga_k = pk * trib + pp_viga_k
    w_viga_d = pd * trib + p["gama_g"] * pp_viga_k
    passo("carga linear caracteristica da viga",
          "wk = pk*(menor/2) + b*h*peso_concreto",
          f"{pk}*{trib} + {pp_viga_k}", w_viga_k, "kN/m")
    passo("carga linear de calculo da viga",
          "wd = pd*(menor/2) + gama_g*b*h*peso_concreto",
          f"{pd}*{trib} + {p['gama_g']}*{pp_viga_k}", w_viga_d, "kN/m")
    vao = vig["vao_m"]
    r_viga = passo("reacao de apoio da viga biapoiada", "R = wd*L/2",
                   f"{w_viga_d}*{vao}/2", w_viga_d * vao / 2, "kN")
    m_viga = passo("momento maximo da viga", "Md = wd*L^2/8",
                   f"{w_viga_d}*{vao}^2/8", w_viga_d * vao ** 2 / 8, "kN.m")
    # bloco retangular simplificado declarado: Md = alfa*fcd*b*lam*x*(d-lam*x/2)
    fcd = p["fck_mpa"] / p["gama_c"] * 1000  # kN/m2
    b, d = vig["secao_largura_m"], p["d_viga_m"]
    lam, alfa = p["lambda_bloco"], p["alfa_bloco"]
    # a2 x^2 + a1 x - Md = 0  com a1=alfa*fcd*b*lam*d, a2=-alfa*fcd*b*lam^2/2
    a1 = alfa * fcd * b * lam * d
    a2 = -alfa * fcd * b * lam ** 2 / 2
    disc = a1 ** 2 + 4 * a2 * m_viga
    if disc < 0:
        raise ValueError(
            f"momento de {m_viga:.2f} kN.m nao fecha na secao "
            f"{b:.2f}x{vig['secao_altura_m']:.2f} m com as premissas "
            "declaradas: recusado sem clamp, secao/material sao "
            "decisao do RT")
    x = (-a1 + math.sqrt(disc)) / (2 * a2)
    if x <= 0 or x > d:
        raise ValueError(
            f"linha neutra x={x:.3f} m fora da altura util d={d:.2f} m: "
            "recusado sem clamp, secao/material sao decisao do RT")
    passo("linha neutra da viga (bloco simplificado declarado)",
          "Md = alfa*fcd*b*lambda*x*(d-lambda*x/2)",
          f"fcd={fcd:.0f} kN/m2, b={b}, d={d}", x, "m")
    xd = passo("relacao x/d da viga", "x/d", f"{x:.4f}/{d}", x / d, "-")
    as_viga = passo("aco longitudinal requerido da viga",
                    "As = Md/(fyd*(d-lambda*x/2))",
                    f"{m_viga:.3f}/({fyd:.0f}*({d}-{lam}*{x:.4f}/2))",
                    m_viga / (fyd * (d - lam * x / 2)) * 1e4, "cm2")
    asw = passo("estribo requerido (trelica 45 graus, braco 0,9d)",
                "Asw/s = Vd/(0,9*d*fyd)",
                f"{r_viga}/(0,9*{d}*{fyd:.0f})",
                r_viga / (0.9 * d * fyd) * 1e4, "cm2/m")
    inercia = b * vig["secao_altura_m"] ** 3 / 12
    flecha = passo("flecha elastica da viga (secao bruta declarada)",
                   "delta = 5*wk*L^4/(384*E*I)",
                   f"5*{w_viga_k}*{vao}^4/(384*{p['e_mpa']*1000:.0f}*"
                   f"{inercia:.6f})",
                   5 * w_viga_k * vao ** 4
                   / (384 * p["e_mpa"] * 1000 * inercia) * 1000, "mm")

    # 4) pilar: reacao da viga + peso proprio
    pp_pilar_k = pil["secao_largura_m"] * pil["secao_profundidade_m"] \
        * altura * p["peso_concreto_kn_m3"]
    nd_pilar = passo("normal de calculo do pilar",
                     "Nd = R_viga + gama_g*b*h*altura*peso_concreto",
                     f"{r_viga} + {p['gama_g']}*{pp_pilar_k:.2f}",
                     r_viga + p["gama_g"] * pp_pilar_k, "kN")
    nk_pilar = r_viga / ((pd * trib + p["gama_g"] * pp_viga_k)
                         / w_viga_k) + pp_pilar_k
    area_pilar = pil["secao_largura_m"] * pil["secao_profundidade_m"]
    sigma_pilar = passo("tensao media de calculo no pilar",
                        "sigma = Nd/Ac", f"{nd_pilar:.2f}/{area_pilar}",
                        nd_pilar / area_pilar / 1000, "MPa")
    raio_gir = pil["secao_largura_m"] / math.sqrt(12)
    esbeltez = passo("esbeltez do pilar (le = altura, declarado)",
                     "lambda = le/i, i = h/raiz(12)",
                     f"{altura}/{raio_gir:.4f}", altura / raio_gir, "-")
    concreto_pilar = alfa * fcd * area_pilar
    passo("parcela de concreto alfa*fcd*Ac (sem aco, nao e veredito)",
          "Nc = alfa*fcd*Ac", f"{alfa}*{fcd:.0f}*{area_pilar}",
          concreto_pilar, "kN")

    # 5) sapata: pressao de contato; area requerida so com solo do RT
    pp_sap_k = sap["lado_m"] ** 2 * sap["altura_m"] \
        * p["peso_concreto_kn_m3"]
    nk_sap = nk_pilar + pp_sap_k
    area_sap = sap["lado_m"] ** 2
    qk_sap = passo("pressao de contato caracteristica da sapata",
                   "qk = (Nk_pilar + peso_sapata)/A_sapata",
                   f"({nk_pilar:.2f} + {pp_sap_k:.2f})/{area_sap}",
                   nk_sap / area_sap, "kPa")
    sapata_req = AUS
    sigma_adm = limites_rt.get("sigma_adm_solo_kpa")
    if sigma_adm is not None:
        if sigma_adm <= 0:
            raise ValueError("sigma_adm_solo_kpa do RT deve ser positiva: "
                             "recusado sem clamp")
        lado_req = math.sqrt(nk_sap / sigma_adm)
        if lado_req > min(amb_l, amb_c) / 2 + EPS:
            raise ValueError(
                f"sapata requerida de lado {lado_req:.2f} m se sobrepoe "
                f"no menor lado do ambiente ({min(amb_l, amb_c):.2f} m): "
                "recusado sem clamp, fundacao e decisao do RT/geotecnia")
        sapata_req = {"lado_requerido_m": round(lado_req, 3),
                      "area_requerida_m2": round(nk_sap / sigma_adm, 3),
                      "sigma_adm_solo_kpa": sigma_adm,
                      "fonte": "campo do RT/geotecnia (ficticio no caso)"}

    def comparacao(valor, limite, nome):
        if limite is None:
            return {"valor": round(valor, 4), "limite": AUS,
                    "estado": AUS,
                    "aviso": f"{nome}: limite e campo do RT, sem "
                             "veredito do software"}
        return {"valor": round(valor, 4), "limite": limite,
                "estado": "dentro_do_limite_rt" if valor <= limite
                else "acima_do_limite_rt",
                "fonte": "campo do RT (ficticio no caso)"}

    return {
        "projeto_tipo": "casa unifamiliar ficticia, lote-base 10x20 m, "
                        "ambiente 3,60x2,40 m, parede ancorada "
                        "terreo->cobertura",
        "guids": {n: guid(n) for n in (
            "parede-cozinha", "laje-cozinha", "viga-estrutura-cozinha",
            "pilar-estrutura-cozinha", "sapata-cozinha",
            "ponto-agua-pia", "tomada-cozinha")},
        "premissas_declaradas": p,
        "premissas_fonte": "declaradas do caso ficticio para conferir "
                           "a aritmetica; nao sao tabela de norma",
        "normas_citadas": NORMAS,
        "passos": passos,
        "resultados": {
            "pk_kn_m2": round(pk, 3), "pd_kn_m2": round(pd, 3),
            "carga_total_k_kn": round(total_k, 3),
            "carga_total_d_kn": round(total_d, 3),
            "momento_laje_knm_m": round(m_laje, 3),
            "as_laje_cm2_m": round(as_laje, 3),
            "w_viga_k_kn_m": round(w_viga_k, 3),
            "w_viga_d_kn_m": round(w_viga_d, 3),
            "reacao_viga_kn": round(r_viga, 3),
            "momento_viga_knm": round(m_viga, 3),
            "x_viga_m": round(x, 4), "xd_viga": round(xd, 4),
            "as_viga_cm2": round(as_viga, 3),
            "asw_viga_cm2_m": round(asw, 3),
            "flecha_viga_mm": round(flecha, 3),
            "nd_pilar_kn": round(nd_pilar, 3),
            "nk_pilar_kn": round(nk_pilar, 3),
            "sigma_pilar_mpa": round(sigma_pilar, 3),
            "esbeltez_pilar": round(esbeltez, 2),
            "qk_sapata_kpa": round(qk_sap, 2),
            "sapata_requerida": sapata_req,
        },
        "comparacoes_rt": {
            "flecha": comparacao(flecha,
                                 limites_rt.get("flecha_limite_mm"),
                                 "flecha"),
            "xd": comparacao(xd, limites_rt.get("xd_limite"), "x/d"),
            "solo": comparacao(qk_sap, sigma_adm, "pressao no solo"),
        },
        "ausencias_declaradas": AUSENCIAS,
        "veredito": AUS + ": veredito e do responsavel tecnico "
                    "habilitado com ART/RRT; software e ferramenta",
        "selo": SELO,
    }


def editar_premissa(modelo, **kw):
    """Editar premissa declarada recalcula a cadeia, mesmos GUIDs.
    Premissa invalida ou secao que nao fecha: recusa sem clamp e o
    modelo nao muda."""
    atual = dict(getattr(modelo, "calculo_premissas", PREMISSAS_CASO))
    nova = {**atual, **kw}
    desconhecida = set(kw) - set(PREMISSAS_CASO)
    if desconhecida:
        raise ValueError(f"premissa fora do escopo: {sorted(desconhecida)}")
    _validar_premissas(nova)
    modelo.calculo_premissas = nova
    try:
        return memoria(modelo)
    except ValueError:
        modelo.calculo_premissas = atual
        raise


def mover_nivel_calculo(modelo, nome, nova_cota_m):
    """Nivel muda: parede/pilar/laje propagam (rodadas 25-32) e a
    cadeia recalcula com os mesmos GUIDs."""
    r = rampa.mover_nivel_rampa(modelo, nome, nova_cota_m)
    r["calculo"] = memoria(modelo)["resultados"]
    return r


def vista_calculo(modelo):
    m = memoria(modelo)
    return {"aba": "pranchas", "modulo": "Vulcano + pranchas",
            "resultados": m["resultados"],
            "comparacoes_rt": m["comparacoes_rt"],
            "ausencias_declaradas": m["ausencias_declaradas"],
            "veredito": m["veredito"], "selo": SELO}


def vista_orcamento_calculo(modelo):
    """Saturno: aco requerido (area) e concreto geometrico do modelo;
    kg de aco sem bitola do RT e preco sem fonte ficam ausentes."""
    m = memoria(modelo)["resultados"]
    itens = [
        {"item": "aco longitudinal viga (area requerida)",
         "quantidade": m["as_viga_cm2"], "unidade": "cm2",
         "preco": preco_com_fonte()},
        {"item": "aco laje (area requerida por metro)",
         "quantidade": m["as_laje_cm2_m"], "unidade": "cm2/m",
         "preco": preco_com_fonte()},
        {"item": "estribo viga (area requerida por metro)",
         "quantidade": m["asw_viga_cm2_m"], "unidade": "cm2/m",
         "preco": preco_com_fonte()},
        {"item": "massa de aco (kg)", "quantidade": AUS,
         "unidade": "kg", "preco": preco_com_fonte(),
         "aviso": "bitola/comprimento de corte sao campo do RT"},
    ]
    return {"itens": itens, "total": AUS, "bdi": AUS, "selo": SELO}


def matriz_par_a_par_calculo(modelo):
    m = memoria(modelo)
    guids = set(m["guids"].values())
    pares = [
        ("calculo", "arquitetura", "parede ancorada e niveis"),
        ("calculo", "laje", "faixa no menor vao do ambiente"),
        ("calculo", "fundacao", "pilar e sapata do mesmo ambiente"),
        ("calculo", "orcamento", "area de aco requerida sem preco"),
        ("pranchas", "hidraulica", "ponto de agua no mesmo modelo"),
        ("pranchas", "eletrica", "tomada no mesmo modelo"),
    ]
    return {"pares": [{"de": a, "para": b, "via": v,
                       "guids_no_modelo": guids <=
                       ({i["guid"] for i in modelo.instancias.values()}
                        | set(modelo.paredes))}
                      for a, b, v in pares],
            "selo": SELO}
