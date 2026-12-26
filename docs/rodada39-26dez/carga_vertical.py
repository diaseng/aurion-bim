#!/usr/bin/env python3
"""Cobertura, escada e rampa no caminho de carga vertical (rodada 37).

Fecha a fatia seguinte ao contraventamento (rodada 36): as cargas
verticais declaradas da cobertura (duas aguas), do lance da escada
interna e dos lances/patamar da rampa de acesso descem, no MESMO
federado um GUID (lote-base Lavras 10x20, parede ancorada 3,60 m,
ambiente 3,60x2,40 m), ate a reacao total nomeada na fundacao, com
solicitacoes conferiveis a mao (carga total, carga linear, reacao de
apoio, momento de vao biapoiado declarado, conferencia da soma das
reacoes). Geometria vem das instancias ja posicionadas (cobertura
rodada 28, escada 31, rampa 32): mover nivel ou editar
inclinacao/pisada/inclinacao da rampa propaga para a solicitacao com
os mesmos GUIDs, sem espelho por disciplina.

PREMISSAS DECLARADAS DO CASO FICTICIO (conferir a aritmetica, nao sao
tabela de norma nem valor de fabricante): cobertura g=0,80 e
q=0,50 kN/m2 sobre a projecao horizontal, 2 linhas de apoio (beirais)
repartindo igualmente, caibros a cada 0,50 m declarados (regra de
contagem declarada: teto(comprimento/espacamento)+1 por agua);
escada g=3,00 e q=2,50 kN/m2 sobre a projecao, lance biapoiado no
vao horizontal; rampa g=2,00 e q=3,00 kN/m2 sobre a projecao, cada
lance e o patamar biapoiados declarados. Sem combinacoes nem
coeficientes de ponderacao (campo do RT). Dimensionamento completo
da solicitacao aqui; resistencia, secao, armadura, material,
ligacoes, flecha/vibracao, puncao, carga horizontal de guarda-corpo,
succao de vento na cobertura, solo e dimensao da sapata sao
responsabilidade do RT na copia licenciada: ausencia declarada, sem
veredito. Comparacao so com limite RT fornecido nomeando a fonte.
Recusa sem clamp sem alterar o modelo: premissa nao positiva, nao
numerica ou desconhecida. Normas citadas por numero e assunto
(NBR 6120 cargas, 8681 acoes, 6118 concreto, 7190 madeira e 8800
aco conforme aplicavel, 9050 acessibilidade, 9077 saidas de
emergencia conforme aplicavel, 6492 representacao), tabela
licenciada nao embutida. Proxy leve na viewport, qualidade so no
render. Selo anteprojeto: software e ferramenta, veredito e do RT
habilitado com ART/RRT.
"""
from __future__ import annotations

import math

from comum import SELO, guid, preco_com_fonte
import cobertura
import cozinha_sala
import escada
import rampa

AUS = "ausencia_declarada"
PREMISSAS_CASO = {
    "g_cobertura_kn_m2": 0.80,
    "q_cobertura_kn_m2": 0.50,
    "espacamento_caibro_m": 0.50,
    "g_escada_kn_m2": 3.00,
    "q_escada_kn_m2": 2.50,
    "g_rampa_kn_m2": 2.00,
    "q_rampa_kn_m2": 3.00,
}
NORMAS = [
    "ABNT NBR 6120 (cargas para o calculo de estruturas)",
    "ABNT NBR 8681 (acoes e seguranca nas estruturas)",
    "ABNT NBR 6118 (projeto de estruturas de concreto)",
    "ABNT NBR 7190 (estruturas de madeira, conforme aplicavel)",
    "ABNT NBR 8800 (estruturas de aco, conforme aplicavel)",
    "ABNT NBR 9050 (acessibilidade a edificacoes)",
    "ABNT NBR 9077 (saidas de emergencia, conforme aplicavel)",
    "ABNT NBR 6492 (representacao de projetos de arquitetura)",
]
AUSENCIAS = [
    "resistencia, secao e armadura de caibro/terca, lance da escada "
    "e laje da rampa (RT)",
    "material e classe de resistencia (RT/fabricante com fonte)",
    "ligacoes, apoios reais e ancoragem (RT)",
    "combinacoes de acoes e coeficientes de ponderacao (RT)",
    "flecha, vibracao e conforto (RT, copia licenciada)",
    "puncao, cisalhamento e torcao (RT)",
    "carga horizontal de corrimao/guarda-corpo (RT)",
    "succao/levantamento de vento na cobertura (RT)",
    "peso proprio de parede, laje e fundacao fora desta soma (RT)",
    "solo, tensao admissivel e dimensao da sapata (RT/geotecnia)",
    "edicao vigente e tabelas das normas citadas (copia licenciada do RT)",
    "preco e BDI com fonte e data (Saturno/RT)",
]
TRI_LEVE, TRI_RENDER = 240, 15000


def modelo_caso_carga():
    """Federado da sala inteira (rodada 36) + caminho vertical."""
    m = cozinha_sala.modelo_caso_sala()
    m.carga_premissas = dict(PREMISSAS_CASO)
    inst = {"nome": "caminho-carga-vertical",
            "tipo": "caminho-carga-vertical",
            "guid": guid("caminho-carga-vertical"),
            "hospedeiro_guid": guid("parede-cozinha"),
            "triangulos_modelo_leve": TRI_LEVE,
            "triangulos_render": TRI_RENDER, "selo": SELO}
    m.instancias[inst["guid"]] = inst
    return m


def _validar(p):
    for k, v in p.items():
        if isinstance(v, bool) or not isinstance(v, (int, float)) \
                or v <= 0:
            raise ValueError(
                f"premissa {k} deve ser numero positivo, recebido "
                f"{v!r}: recusado sem clamp, premissa e decisao do RT")


def memoria(modelo, limites_rt=None):
    """Memoria do caminho vertical conferivel a mao. Nao altera o
    modelo (so sincroniza a geometria ja posicionada). limites_rt
    opcional: {reacao_cobertura_max_kn_m, momento_escada_max_knm,
    momento_rampa_max_knm, total_fundacao_max_kn} do RT."""
    p = dict(getattr(modelo, "carga_premissas", PREMISSAS_CASO))
    _validar(p)
    limites_rt = limites_rt or {}
    cob = cobertura.sincronizar_cobertura(modelo)
    esc = escada.sincronizar_escada(modelo)
    ram = rampa.sincronizar_rampa(modelo)
    par_ram = modelo.instancias[guid("rampa-acesso-casa")]["parametros"]
    passos = []

    def passo(nome, formula, sub, valor, unidade):
        passos.append({"passo": nome, "formula": formula,
                       "substituicao": sub, "valor": round(valor, 4),
                       "unidade": unidade})
        return valor

    # cobertura: projecao 4,60x3,40 do caso, 2 aguas, 2 apoios
    area_proj = cob["area_projecao_m2"]
    comp_apoio = cob["projecao_m"][0]
    corrida = cob["projecao_m"][1] / 2
    carga_cob = passo(
        "carga vertical total da cobertura",
        "(g+q)*area_projecao",
        f"({p['g_cobertura_kn_m2']:.2f}+{p['q_cobertura_kn_m2']:.2f})"
        f"*{area_proj:.2f}",
        (p["g_cobertura_kn_m2"] + p["q_cobertura_kn_m2"]) * area_proj,
        "kN")
    reacao_linha = passo(
        "reacao por linha de apoio da cobertura (2 beirais)",
        "R = carga_cobertura/2", f"{carga_cob:.3f}/2",
        carga_cob / 2, "kN")
    linear_cob = passo(
        "carga linear no apoio da cobertura",
        "w = R/comprimento_apoio",
        f"{reacao_linha:.3f}/{comp_apoio:.2f}",
        reacao_linha / comp_apoio, "kN/m")
    n_caibros = math.ceil(comp_apoio / p["espacamento_caibro_m"]) + 1
    carga_caibro = passo(
        "carga por caibro de uma agua (contagem declarada)",
        "carga_agua/n_caibros",
        f"{reacao_linha:.3f}/{n_caibros}", reacao_linha / n_caibros,
        "kN")
    w_caibro = carga_caibro / corrida
    momento_caibro = passo(
        "momento do caibro biapoiado (vao horizontal da agua)",
        "M = w*L^2/8, w=carga_caibro/corrida",
        f"{w_caibro:.3f}*{corrida:.2f}^2/8",
        w_caibro * corrida ** 2 / 8, "kN.m")

    # escada: projecao do lance, biapoiado no vao horizontal
    area_esc = esc["area_projecao_m2"]
    vao_esc = esc["projecao_horizontal_m"]
    carga_esc = passo(
        "carga vertical total do lance da escada",
        "(g+q)*area_projecao",
        f"({p['g_escada_kn_m2']:.2f}+{p['q_escada_kn_m2']:.2f})"
        f"*{area_esc:.2f}",
        (p["g_escada_kn_m2"] + p["q_escada_kn_m2"]) * area_esc, "kN")
    w_esc = passo("carga linear do lance da escada",
                  "w = carga/projecao_horizontal",
                  f"{carga_esc:.3f}/{vao_esc:.2f}",
                  carga_esc / vao_esc, "kN/m")
    reacao_esc = passo("reacao de cada apoio da escada",
                       "R = w*L/2", f"{w_esc:.3f}*{vao_esc:.2f}/2",
                       w_esc * vao_esc / 2, "kN")
    momento_esc = passo("momento maximo do lance da escada",
                        "M = w*L^2/8",
                        f"{w_esc:.3f}*{vao_esc:.2f}^2/8",
                        w_esc * vao_esc ** 2 / 8, "kN.m")
    por_degrau = passo("carga media por degrau",
                       "carga_escada/degraus",
                       f"{carga_esc:.3f}/{esc['degraus']}",
                       carga_esc / esc["degraus"], "kN")

    # rampa: lances + patamar, biapoiados declarados
    larg_ram = par_ram["largura_declarada_m"]
    area_lances = ram["projecao_lances_m"] * larg_ram
    area_patamar = (par_ram["comprimento_patamar_declarado_m"]
                    * larg_ram * ram["patamares_intermediarios"])
    pressao_ram = p["g_rampa_kn_m2"] + p["q_rampa_kn_m2"]
    carga_ram = passo(
        "carga vertical total da rampa (lances+patamar)",
        "(g+q)*(area_lances+area_patamar)",
        f"{pressao_ram:.2f}*({area_lances:.2f}+{area_patamar:.2f})",
        pressao_ram * (area_lances + area_patamar), "kN")
    vao_lance = ram["projecao_lances_m"] / ram["lances"]
    w_lance = passo("carga linear de cada lance da rampa",
                    "w = (g+q)*largura",
                    f"{pressao_ram:.2f}*{larg_ram:.2f}",
                    pressao_ram * larg_ram, "kN/m")
    reacao_lance = passo("reacao de cada apoio do lance da rampa",
                         "R = w*L/2",
                         f"{w_lance:.3f}*{vao_lance:.2f}/2",
                         w_lance * vao_lance / 2, "kN")
    momento_lance = passo("momento maximo do lance da rampa",
                          "M = w*L^2/8",
                          f"{w_lance:.3f}*{vao_lance:.2f}^2/8",
                          w_lance * vao_lance ** 2 / 8, "kN.m")
    carga_patamar = pressao_ram * area_patamar
    momento_patamar = passo(
        "momento do patamar biapoiado declarado",
        "M = w*L^2/8, w=(g+q)*largura",
        f"{w_lance:.3f}*"
        f"{par_ram['comprimento_patamar_declarado_m']:.2f}^2/8",
        w_lance
        * par_ram["comprimento_patamar_declarado_m"] ** 2 / 8, "kN.m")

    total = passo(
        "reacao total nomeada na fundacao (cobertura+escada+rampa)",
        "carga_cobertura+carga_escada+carga_rampa",
        f"{carga_cob:.3f}+{carga_esc:.3f}+{carga_ram:.3f}",
        carga_cob + carga_esc + carga_ram, "kN")
    soma_reacoes = (2 * reacao_linha + 2 * reacao_esc
                    + ram["lances"] * 2 * reacao_lance + carga_patamar)
    conferencia = passo(
        "conferencia: soma das reacoes de apoio",
        "2R_cob+2R_esc+lances*2R_rampa+carga_patamar",
        f"2*{reacao_linha:.3f}+2*{reacao_esc:.3f}+"
        f"{ram['lances']}*2*{reacao_lance:.3f}+{carga_patamar:.3f}",
        soma_reacoes, "kN")

    def comparacao(valor, limite, nome):
        if limite is None:
            return {"valor": round(valor, 4), "limite": AUS,
                    "estado": AUS,
                    "aviso": f"{nome}: limite e campo do RT, sem "
                             "veredito do software"}
        return {"valor": round(valor, 4), "limite": limite,
                "estado": "dentro_do_limite_rt" if valor <= limite
                else "fora_do_limite_rt",
                "fonte": "campo do RT (ficticio no caso)"}

    return {
        "projeto_tipo": "casa unifamiliar ficticia, lote-base 10x20 m, "
                        "caminho de carga vertical declarado",
        "guids": {n: guid(n) for n in (
            "parede-cozinha", "telhado-cozinha",
            "escada-interna-casa", "rampa-acesso-casa",
            "patamar-rampa-casa", "caminho-carga-vertical",
            "sapata-cozinha")},
        "premissas_declaradas": p,
        "premissas_fonte": "declaradas do caso ficticio para conferir "
                           "a aritmetica; nao sao tabela de norma",
        "normas_citadas": NORMAS,
        "passos": passos,
        "resultados": {
            "cobertura": {
                "area_projecao_m2": area_proj,
                "area_inclinada_m2": cob["area_inclinada_m2"],
                "carga_total_kn": round(carga_cob, 3),
                "reacao_por_linha_kn": round(reacao_linha, 3),
                "carga_linear_apoio_kn_m": round(linear_cob, 3),
                "caibros_por_agua": n_caibros,
                "carga_por_caibro_kn": round(carga_caibro, 3),
                "momento_caibro_knm": round(momento_caibro, 3),
                "resistencia_secao": AUS},
            "escada": {
                "area_projecao_m2": area_esc,
                "vao_horizontal_m": vao_esc,
                "degraus": esc["degraus"],
                "carga_total_kn": round(carga_esc, 3),
                "carga_linear_kn_m": round(w_esc, 3),
                "reacao_apoio_kn": round(reacao_esc, 3),
                "momento_maximo_knm": round(momento_esc, 3),
                "carga_por_degrau_kn": round(por_degrau, 3),
                "resistencia_secao": AUS},
            "rampa": {
                "area_lances_m2": round(area_lances, 3),
                "area_patamar_m2": round(area_patamar, 3),
                "lances": ram["lances"],
                "vao_lance_m": round(vao_lance, 3),
                "carga_total_kn": round(carga_ram, 3),
                "carga_linear_lance_kn_m": round(w_lance, 3),
                "reacao_apoio_lance_kn": round(reacao_lance, 3),
                "momento_lance_knm": round(momento_lance, 3),
                "carga_patamar_kn": round(carga_patamar, 3),
                "momento_patamar_knm": round(momento_patamar, 3),
                "resistencia_secao": AUS},
            "total_fundacao_kn": round(total, 3),
            "conferencia_soma_reacoes_kn": round(conferencia, 3),
            "solo_sapata": AUS,
            "triangulos_modelo_leve": TRI_LEVE,
            "triangulos_render": TRI_RENDER,
        },
        "comparacoes_rt": {
            "reacao_cobertura": comparacao(
                linear_cob, limites_rt.get("reacao_cobertura_max_kn_m"),
                "carga linear no apoio da cobertura"),
            "momento_escada": comparacao(
                momento_esc, limites_rt.get("momento_escada_max_knm"),
                "momento do lance da escada"),
            "momento_rampa": comparacao(
                momento_lance, limites_rt.get("momento_rampa_max_knm"),
                "momento do lance da rampa"),
            "total_fundacao": comparacao(
                total, limites_rt.get("total_fundacao_max_kn"),
                "reacao total na fundacao"),
        },
        "ausencias_declaradas": AUSENCIAS,
        "veredito": AUS + ": veredito e do responsavel tecnico "
                    "habilitado com ART/RRT; software e ferramenta",
        "selo": SELO,
    }


def editar_premissa(modelo, **kw):
    atual = dict(getattr(modelo, "carga_premissas", PREMISSAS_CASO))
    desconhecida = set(kw) - set(PREMISSAS_CASO)
    if desconhecida:
        raise ValueError(f"premissa fora do escopo: {sorted(desconhecida)}")
    nova = {**atual, **kw}
    _validar(nova)
    modelo.carga_premissas = nova
    try:
        return memoria(modelo)
    except ValueError:
        modelo.carga_premissas = atual
        raise


def mover_nivel_carga(modelo, nome, nova_cota_m):
    """Nivel propaga: parede/laje/escada/rampa pela cadeia existente
    e cotas da cobertura sincronizadas; a solicitacao recalcula com
    os mesmos GUIDs. Recusa da geometria (lance fora do lote-base)
    sobe sem clamp."""
    r = rampa.mover_nivel_rampa(modelo, nome, nova_cota_m)
    r["cobertura"] = cobertura.sincronizar_cobertura(modelo)
    r["carga"] = memoria(modelo)["resultados"]
    return r


def vista_orcamento_carga(modelo):
    r = memoria(modelo)["resultados"]
    itens = [
        {"item": "cobertura (area inclinada do modelo)",
         "quantidade": r["cobertura"]["area_inclinada_m2"],
         "unidade": "m2", "preco": preco_com_fonte()},
        {"item": "caibros declarados (2 aguas)",
         "quantidade": 2 * r["cobertura"]["caibros_por_agua"],
         "unidade": "un (secao ausencia RT)",
         "preco": preco_com_fonte()},
        {"item": "degraus da escada",
         "quantidade": r["escada"]["degraus"], "unidade": "un",
         "preco": preco_com_fonte()},
        {"item": "rampa (area de projecao lances+patamar)",
         "quantidade": round(r["rampa"]["area_lances_m2"]
                             + r["rampa"]["area_patamar_m2"], 3),
         "unidade": "m2", "preco": preco_com_fonte()},
        {"item": "secao, armadura, ligacoes e sapata",
         "quantidade": AUS, "unidade": "-",
         "preco": preco_com_fonte(),
         "aviso": "secao/armadura/sapata sao campo do RT"},
    ]
    return {"itens": itens, "total": AUS, "bdi": AUS, "selo": SELO}


def matriz_par_a_par_carga(modelo):
    m = memoria(modelo)
    guids = set(m["guids"].values())
    pares = [
        ("carga-vertical", "cobertura", "reacao nos beirais e caibro"),
        ("carga-vertical", "escada", "lance biapoiado e degrau"),
        ("carga-vertical", "rampa", "lances e patamar biapoiados"),
        ("carga-vertical", "fundacao", "reacao total nomeada"),
        ("carga-vertical", "orcamento", "quantidades sem preco"),
        ("carga-vertical", "pranchas", "EST-05 do mesmo modelo"),
    ]
    return {"pares": [{"de": a, "para": b, "via": v,
                       "guids_no_modelo": guids <=
                       ({i["guid"] for i in modelo.instancias.values()}
                        | set(modelo.paredes))}
                      for a, b, v in pares],
            "selo": SELO}
