#!/usr/bin/env python3
"""Armadura e detalhamento com RT declarado (rodada 39).

Fatia seguinte a resistencia/secoes (rodada 38), no mesmo federado
um GUID (lote-base Lavras 10x20): a DEMANDA ja calculada (momento
do lance da escada e da rampa, reacao total na fundacao) encontra
o QUADRO DE BARRAS, mas bitola, quantidade, comprimento,
cobrimento, espacamento, secao util e densidade NAO sao inventados
nem vem de tabela embutida: sao declaracao do responsavel tecnico,
com fonte nomeada, elemento a elemento. Sem declaracao, cada
posicao sai ausencia_declarada com a demanda pronta e o campo
vazio para o RT; com declaracao, o software faz so a aritmetica
conferivel a mao do declarado: area de aco As = n*pi*d^2/4,
comprimento total = n*L, massa = As*L_total*densidade declarada
(quando o RT declara densidade) e taxa geometrica As/(b*d_util)
(quando o RT declara b e altura util). As requerido, coeficientes,
ancoragem, emenda, gancho, estribo/cisalhamento, fissuracao e
classe de agressividade seguem ausencia declarada: sao veredito e
detalhamento do RT com a copia licenciada da norma.

Declaracao parcial vale. Sem fonte, campo desconhecido, nao
positivo, quantidade nao inteira ou b sem d_util (e vice-versa) e
recusada sem clamp e sem alterar o modelo. Exemplo ficticio
separado confere a aritmetica; nao aplicado ao modelo, nao e
tabela de norma nem recomendacao de bitola. Normas citadas por
numero e assunto, tabela licenciada nao embutida. Selo
anteprojeto: software e ferramenta, veredito e do RT habilitado
com ART/RRT; Cleber e projetista.
"""
from __future__ import annotations

import copy
import math

from comum import SELO, guid, preco_com_fonte
import resistencia_secoes as rs

AUS = "ausencia_declarada"
ELEMENTOS = ("escada", "rampa", "fundacao")
POSICOES = {"escada": "P1", "rampa": "P2", "fundacao": "P3"}
CAMPOS = {"quantidade_barras", "bitola_mm", "comprimento_barra_m",
          "cobrimento_mm", "espacamento_mm", "b_m", "d_util_m",
          "densidade_kg_m3", "material", "fonte"}
OBRIGATORIOS = ("quantidade_barras", "bitola_mm",
                "comprimento_barra_m", "cobrimento_mm", "fonte")
NORMAS = [
    "ABNT NBR 6118 (projeto de estruturas de concreto)",
    "ABNT NBR 7480 (aco destinado a armaduras de concreto)",
    "ABNT NBR 6122 (projeto e execucao de fundacoes)",
    "ABNT NBR 6120 (cargas para o calculo de estruturas)",
    "ABNT NBR 8681 (acoes e seguranca nas estruturas)",
    "ABNT NBR 9050 (acessibilidade a edificacoes)",
    "ABNT NBR 6492 (representacao de projetos de arquitetura)",
]
AUSENCIAS = [
    "bitola, quantidade, comprimento e cobrimento reais de "
    "escada, rampa e fundacao (declaracao do RT com fonte)",
    "As requerido, coeficientes de ponderacao e combinacoes de "
    "acoes (RT, copia licenciada)",
    "ancoragem, emenda, gancho, dobra e raio de dobramento (RT)",
    "estribos, armadura de cisalhamento/puncao e distribuicao (RT)",
    "fissuracao, flecha diferida e conforto/vibracao (RT)",
    "classe de agressividade e cobrimento nominal real (RT)",
    "distribuicao real da reacao entre sapatas e sondagem (RT)",
    "edicao vigente e tabelas das normas citadas (copia "
    "licenciada do RT)",
    "preco e BDI com fonte e data (Saturno/RT)",
]
TRI_LEVE, TRI_RENDER = 180, 12000


def declaracao_exemplo_ficticia():
    """Exemplo FICTICIO so para conferir a aritmetica.

    Nao aplicado ao modelo, nao e tabela de norma, nao e
    recomendacao de bitola: o RT real declara a armadura com a
    fonte dele (norma licenciada, fabricante, ensaio)."""
    fonte = ("declaracao ficticia do exemplo, so para conferir "
             "a aritmetica; nao e tabela de norma")
    base = {"bitola_mm": 10.0, "cobrimento_mm": 25.0,
            "densidade_kg_m3": 7850.0,
            "material": "ficticio do exemplo", "fonte": fonte}
    return {
        "escada": {**base, "quantidade_barras": 10,
                   "comprimento_barra_m": 4.50,
                   "espacamento_mm": 100.0,
                   "b_m": 0.90, "d_util_m": 0.09},
        "rampa": {**base, "quantidade_barras": 12,
                  "comprimento_barra_m": 4.00,
                  "espacamento_mm": 100.0,
                  "b_m": 1.20, "d_util_m": 0.09},
        "fundacao": {**base, "quantidade_barras": 8,
                     "comprimento_barra_m": 1.60},
    }


def modelo_caso_armadura():
    """Federado da rodada 38 intacto, SEM declaracao de armadura."""
    m = rs.modelo_caso_resistencia()
    m.declaracao_armadura_rt = {}
    inst = {"nome": "armadura-detalhamento-rt",
            "tipo": "armadura-detalhamento-rt",
            "guid": guid("armadura-detalhamento-rt"),
            "hospedeiro_guid": guid("verificacao-secoes-rt"),
            "triangulos_modelo_leve": TRI_LEVE,
            "triangulos_render": TRI_RENDER, "selo": SELO}
    m.instancias[inst["guid"]] = inst
    return m


def _validar(declaracao):
    if not isinstance(declaracao, dict):
        raise ValueError("declaracao de armadura do RT deve ser "
                         "objeto por elemento: recusado sem clamp")
    for elemento, campos in declaracao.items():
        if elemento not in ELEMENTOS:
            raise ValueError(
                f"elemento fora do escopo: {elemento!r} "
                f"(validos: {list(ELEMENTOS)}): recusado sem clamp")
        if not isinstance(campos, dict):
            raise ValueError(f"declaracao de {elemento} deve ser "
                             "objeto de campos: recusado sem clamp")
        desconhecido = set(campos) - CAMPOS
        if desconhecido:
            raise ValueError(
                f"campo fora do escopo em {elemento}: "
                f"{sorted(desconhecido)}: recusado sem clamp")
        faltando = [c for c in OBRIGATORIOS if c not in campos]
        if faltando:
            raise ValueError(
                f"declaracao de {elemento} incompleta, falta "
                f"{faltando}: recusado sem clamp, sem presumir")
        if ("b_m" in campos) != ("d_util_m" in campos):
            raise ValueError(
                f"declaracao de {elemento}: b_m e d_util_m so "
                "juntos (taxa geometrica): recusado sem clamp")
        fonte = campos["fonte"]
        if not isinstance(fonte, str) or not fonte.strip():
            raise ValueError(
                f"declaracao de {elemento} sem fonte nomeada: "
                "recusado sem clamp, bitola sem fonte nao entra")
        for k, v in campos.items():
            if k in ("fonte", "material"):
                if not isinstance(v, str) or not v.strip():
                    raise ValueError(
                        f"campo {k} de {elemento} deve ser texto "
                        "nao vazio: recusado sem clamp")
            elif k == "quantidade_barras":
                if isinstance(v, bool) or not isinstance(v, int) \
                        or v <= 0:
                    raise ValueError(
                        f"quantidade_barras de {elemento} deve ser "
                        f"inteiro positivo, recebido {v!r}: "
                        "recusado sem clamp, sem arredondar barra")
            elif isinstance(v, bool) \
                    or not isinstance(v, (int, float)) or v <= 0:
                raise ValueError(
                    f"campo {k} de {elemento} deve ser numero "
                    f"positivo, recebido {v!r}: recusado sem "
                    "clamp, armadura e decisao do RT")


def declarar_rt(modelo, declaracao):
    """Registra a declaracao do RT (validada antes).

    Recusa nao altera a declaracao anterior."""
    _validar(declaracao)
    modelo.declaracao_armadura_rt = copy.deepcopy(declaracao)
    return memoria(modelo)


def demandas(modelo):
    """Demanda do mesmo federado (rodadas 37-38), sem espelho."""
    dem = rs.demandas(modelo)
    return {e: dem[e] for e in ELEMENTOS}


def memoria(modelo, declaracao_rt=None):
    """Memoria do quadro de barras conferivel a mao. Nao altera
    o modelo. declaracao_rt opcional sobrepoe a registrada so
    nesta leitura (ex.: exemplo ficticio rotulado)."""
    decl = copy.deepcopy(
        declaracao_rt if declaracao_rt is not None
        else getattr(modelo, "declaracao_armadura_rt", {}))
    _validar(decl)
    dem = demandas(modelo)
    passos = []

    def passo(nome, formula, sub, valor, unidade):
        passos.append({"passo": nome, "formula": formula,
                       "substituicao": sub,
                       "valor": round(valor, 6)
                       if abs(valor) < 0.01 else round(valor, 4),
                       "unidade": unidade})
        return valor

    resultados, quadro = {}, []
    massa_total, massa_completa = 0.0, bool(decl)
    for elemento in ELEMENTOS:
        d, c = dem[elemento], decl.get(elemento)
        base = {"posicao": POSICOES[elemento], "demanda": d,
                "guid": d["guid"]}
        if c is None:
            resultados[elemento] = {
                **base, "bitola": AUS, "quantidade": AUS,
                "comprimento": AUS, "cobrimento": AUS,
                "as_mm2": AUS, "massa_kg": AUS, "estado": AUS,
                "aviso": "armadura e declaracao do RT com fonte; "
                         "demanda pronta, campo vazio"}
            quadro.append({"posicao": POSICOES[elemento],
                           "elemento": elemento, "estado": AUS})
            massa_completa = False
            continue
        n, dia = c["quantidade_barras"], c["bitola_mm"]
        comp = c["comprimento_barra_m"]
        area_barra = passo(
            f"area de uma barra declarada ({elemento})",
            "A_barra = pi*d^2/4", f"pi*{dia:.1f}^2/4",
            math.pi * dia ** 2 / 4, "mm2")
        as_mm2 = passo(f"area de aco declarada ({elemento})",
                       "As = n*A_barra",
                       f"{n}*{area_barra:.3f}", n * area_barra,
                       "mm2")
        comp_total = passo(
            f"comprimento total declarado ({elemento})",
            "L_total = n*L", f"{n}*{comp:.2f}", n * comp, "m")
        massa = AUS
        if "densidade_kg_m3" in c:
            massa = passo(
                f"massa declarada ({elemento})",
                "m = As*L*densidade_declarada",
                f"{as_mm2:.1f}e-6*{comp:.2f}*"
                f"{c['densidade_kg_m3']:.0f}",
                as_mm2 * 1e-6 * comp * c["densidade_kg_m3"],
                "kg")
            massa_total += massa
        else:
            massa_completa = False
        taxa = AUS
        if "b_m" in c:
            taxa = passo(
                f"taxa geometrica declarada ({elemento})",
                "rho = As/(b*d_util)",
                f"{as_mm2:.1f}/({c['b_m'] * 1000:.0f}*"
                f"{c['d_util_m'] * 1000:.0f})",
                as_mm2 / (c["b_m"] * 1000
                          * c["d_util_m"] * 1000), "-")
        resultados[elemento] = {
            **base,
            "quantidade_barras_declarada": n,
            "bitola_declarada_mm": dia,
            "comprimento_barra_declarado_m": comp,
            "cobrimento_declarado_mm": c["cobrimento_mm"],
            "espacamento_declarado_mm":
                c.get("espacamento_mm", AUS),
            "material_declarado": c.get("material", AUS),
            "fonte": c["fonte"],
            "area_barra_mm2": round(area_barra, 3),
            "as_mm2": round(as_mm2, 3),
            "as_cm2": round(as_mm2 / 100, 3),
            "comprimento_total_m": round(comp_total, 3),
            "massa_kg": round(massa, 3) if massa != AUS else AUS,
            "taxa_geometrica": round(taxa, 6)
            if taxa != AUS else AUS,
            "as_requerido": AUS, "ancoragem_emenda": AUS,
            "estado": "declarado_rt_sem_veredito",
            "aviso": "aritmetica do declarado apenas; As "
                     "requerido, ancoragem e veredito sao do "
                     "RT com ART/RRT"}
        quadro.append({
            "posicao": POSICOES[elemento], "elemento": elemento,
            "quantidade": n, "bitola_mm": dia,
            "comprimento_m": comp,
            "comprimento_total_m": round(comp_total, 3),
            "as_mm2": round(as_mm2, 3),
            "massa_kg": round(massa, 3) if massa != AUS else AUS,
            "cobrimento_mm": c["cobrimento_mm"],
            "guid": d["guid"], "estado": "declarado_rt"})

    return {
        "projeto_tipo": "casa unifamiliar ficticia, lote-base "
                        "10x20 m, armadura/detalhamento com RT "
                        "declarado",
        "guids": {n: guid(n) for n in (
            "escada-interna-casa", "rampa-acesso-casa",
            "sapata-cozinha", "verificacao-secoes-rt",
            "armadura-detalhamento-rt")},
        "declaracao_rt": decl,
        "elementos_declarados": sorted(decl),
        "elementos_ausencia_declarada":
            [e for e in ELEMENTOS if e not in decl],
        "demandas_fonte": "rodada 37 (carga vertical) via rodada "
                          "38 (secoes), mesmo federado; demanda "
                          "arredondada a 3 casas da memoria",
        "normas_citadas": NORMAS,
        "passos": passos,
        "resultados": resultados,
        "quadro_barras": quadro,
        "massa_total_kg": round(massa_total, 3)
        if massa_completa else AUS,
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
                      "norma nem recomendacao de bitola")
    return mem


def vista_orcamento_armadura(modelo):
    mem = memoria(modelo)
    itens = []
    for elemento in ELEMENTOS:
        r = mem["resultados"][elemento]
        itens.append({
            "item": f"armadura declarada ({elemento})",
            "quantidade": r.get("massa_kg", AUS),
            "unidade": "kg (so com declaracao e densidade do RT)",
            "preco": preco_com_fonte(),
            "aviso": "massa so com declaracao do RT; preco com "
                     "fonte e data (Saturno), nunca zero"})
    return {"itens": itens, "total": AUS, "bdi": AUS, "selo": SELO}


def matriz_par_a_par_armadura(modelo):
    mem = memoria(modelo)
    guids = set(mem["guids"].values())
    pares = [
        ("armadura-rt", "secoes-rt", "demanda M/N da rodada 38"),
        ("armadura-rt", "carga-vertical", "momento escada/rampa R37"),
        ("armadura-rt", "fundacao", "quadro P3 na sapata do modelo"),
        ("armadura-rt", "orcamento", "kg declarado sem preco"),
        ("armadura-rt", "pranchas", "EST-07 do mesmo modelo"),
        ("armadura-rt", "declaracao-rt", "fonte nomeada ou ausencia"),
    ]
    return {"pares": [{"de": a, "para": b, "via": v,
                       "guids_no_modelo": guids <=
                       ({i["guid"] for i in modelo.instancias.values()}
                        | set(modelo.paredes))}
                      for a, b, v in pares],
            "selo": SELO}
