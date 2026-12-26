#!/usr/bin/env python3
"""Calculo RT consolidado (rodada 42): ancoragem/estribos declarados
+ quadro demanda x declaracao, no mesmo federado um GUID (lote-base
Lavras 10x20).

Fatia seguinte as pranchas executivas-ready (rodada 41), na fila
pranchas executivas/calculo RT: a DEMANDA ja calculada no modelo
(momento da escada e da rampa, reacao total na fundacao, fachadas
derivadas dos niveis) e reunida num quadro unico, folha a folha,
com a pendencia do RT nomeada; ancoragem, emenda e estribos NAO sao
inventados nem vem de tabela: sao declaracao do RT com fonte
nomeada, posicao a posicao (P1 escada, P2 rampa, P3 fundacao). Sem
declaracao, ausencia declarada com demanda pronta e campo vazio;
com declaracao, so a aritmetica conferivel a mao do declarado:
comprimento de ancoragem total = n_barras * lb declarado,
quantidade de estribos = teto(comprimento do elemento declarado /
espacamento declarado) + 1, comprimento de estribos = quantidade *
perimetro declarado. Nenhuma formula normativa, nenhum veredito:
lb, espacamento, perimetro e bitola do estribo sao do RT com a
copia licenciada. Recusa sem clamp. Exemplo ficticio separado, nao
aplicado ao modelo nem a folha. Indice R42: 17 folhas (16 da R41 +
EST-10 quadro de calculo RT), hash SHA-256 por folha, executivo
bloqueado sem RT + ART/RRT assinando. Norma citada por numero e
assunto, tabela licenciada nao embutida. Software e ferramenta;
veredito e do RT. Cleber e projetista.
"""
from __future__ import annotations

import copy
import hashlib
import math

from comum import SELO, guid, preco_com_fonte
import armadura as ar
import fundacao_solo as fs
import pranchas_executivas as pe

AUS = "ausencia_declarada"
POSICOES = ar.POSICOES  # escada P1, rampa P2, fundacao P3
CAMPOS = {"comprimento_ancoragem_m", "quantidade_barras",
          "bitola_estribo_mm", "espacamento_estribo_m",
          "perimetro_estribo_m", "comprimento_elemento_m",
          "tipo_emenda", "fonte"}
OBRIGATORIOS = ("comprimento_ancoragem_m", "quantidade_barras",
                "bitola_estribo_mm", "espacamento_estribo_m",
                "perimetro_estribo_m", "comprimento_elemento_m",
                "fonte")
NORMAS = [
    "ABNT NBR 6118 (projeto de estruturas de concreto)",
    "ABNT NBR 7480 (aco destinado a armaduras de concreto)",
    "ABNT NBR 6122 (projeto e execucao de fundacoes)",
    "ABNT NBR 8681 (acoes e seguranca nas estruturas)",
    "ABNT NBR 6492 (representacao de projetos de arquitetura)",
]
AUSENCIAS = [
    "comprimento de ancoragem, emenda e gancho reais por posicao "
    "(declaracao do RT com fonte)",
    "bitola, espacamento e perimetro reais dos estribos e "
    "armadura de cisalhamento/puncao (RT)",
    "As requerido, coeficientes e combinacoes de acoes (RT, "
    "copia licenciada)",
    "bitola, quantidade e cobrimento reais (rodada 39, RT)",
    "dobra, angulo, raio e gancho reais (rodada 41, RT)",
    "tipo, dimensoes e tensao admissivel da fundacao com "
    "sondagem (rodada 40, RT/geotecnia)",
    "assinatura do RT e ART/RRT em cada folha (sem isso o "
    "pacote segue anteprojeto, nao executivo)",
    "edicao vigente e tabelas das normas citadas (copia "
    "licenciada do RT)",
    "preco e BDI com fonte e data (Saturno/RT)",
]
TRI_LEVE, TRI_RENDER = 220, 16000

# Indice R42: folhas da R41 + EST-10 (quadro de calculo RT).
FOLHAS_R42 = pe.FOLHAS + [
    ("EST-10", "Estrutural", "EST-10-calculo-rt.svg",
     "ancoragem, emenda e estribos declarados do RT"),
]


def modelo_caso_calculo_rt():
    """Federado da rodada 41 intacto, SEM declaracao de
    ancoragem/estribos."""
    m = pe.modelo_caso_executivas()
    m.declaracao_ancoragem_estribos_rt = {}
    inst = {"nome": "calculo-rt-consolidado",
            "tipo": "calculo-rt-consolidado",
            "guid": guid("calculo-rt-consolidado"),
            "hospedeiro_guid": guid("pranchas-executivas-rt"),
            "triangulos_modelo_leve": TRI_LEVE,
            "triangulos_render": TRI_RENDER, "selo": SELO}
    m.instancias[inst["guid"]] = inst
    return m


def quadro_demanda(modelo):
    """Demanda do modelo, sem espelho: momentos e reacao ja
    calculados nas rodadas 37-40 e fachadas da rodada 41, cada
    linha com o GUID do elemento no mesmo federado."""
    dem = ar.demandas(modelo)
    fach = pe.fachadas(modelo)
    return {
        "escada": {"posicao": "P1",
                   "momento_knm": dem["escada"]["momento_knm"],
                   "vao_m": dem["escada"]["vao_m"],
                   "guid": dem["escada"]["guid"]},
        "rampa": {"posicao": "P2",
                  "momento_knm": dem["rampa"]["momento_knm"],
                  "vao_m": dem["rampa"]["vao_m"],
                  "guid": dem["rampa"]["guid"]},
        "fundacao": {"posicao": "P3",
                     "reacao_total_kn":
                         dem["fundacao"]["reacao_total_kn"],
                     "guid": dem["fundacao"]["guid"]},
        "fachada_frontal_m2": fach["frontal"]["area_m2"],
        "fachada_total_m2": fach["area_total_m2"],
        "guid_parede": fach["guid_parede"],
        "selo": SELO}


def _validar(declaracao):
    if not isinstance(declaracao, dict):
        raise ValueError("declaracao de ancoragem/estribos do RT "
                         "deve ser objeto por elemento: recusado "
                         "sem clamp")
    for elemento, campos in declaracao.items():
        if elemento not in POSICOES:
            raise ValueError(
                f"elemento fora do escopo: {elemento!r} "
                f"(validos: {list(POSICOES)}): recusado sem clamp")
        if not isinstance(campos, dict):
            raise ValueError(f"{elemento}: campos devem ser "
                             "objeto: recusado sem clamp")
        desconhecidos = set(campos) - CAMPOS
        if desconhecidos:
            raise ValueError(
                f"{elemento}: campo fora do escopo "
                f"{sorted(desconhecidos)}: recusado sem clamp")
        faltam = [c for c in OBRIGATORIOS
                  if campos.get(c) in (None, "")]
        if faltam:
            raise ValueError(
                f"{elemento}: declaracao incompleta, falta "
                f"{faltam}: recusado sem clamp")
        if not str(campos["fonte"]).strip():
            raise ValueError(f"{elemento}: fonte vazia: "
                             "recusado sem clamp")
        if campos.get("tipo_emenda") is not None and not str(
                campos["tipo_emenda"]).strip():
            raise ValueError(f"{elemento}: tipo_emenda vazio: "
                             "recusado sem clamp")
        qtd = campos["quantidade_barras"]
        if isinstance(qtd, bool) or not isinstance(qtd, int) \
                or qtd <= 0:
            raise ValueError(
                f"{elemento}.quantidade_barras nao inteira "
                "positiva: recusado sem clamp")
        for campo in ("comprimento_ancoragem_m",
                      "bitola_estribo_mm",
                      "espacamento_estribo_m",
                      "perimetro_estribo_m",
                      "comprimento_elemento_m"):
            valor = campos[campo]
            if isinstance(valor, bool) or not isinstance(
                    valor, (int, float)) \
                    or not math.isfinite(valor):
                raise ValueError(
                    f"{elemento}.{campo} nao numerico: "
                    "recusado sem clamp")
            if valor <= 0:
                raise ValueError(
                    f"{elemento}.{campo} nao positivo: "
                    "recusado sem clamp")
        if campos["espacamento_estribo_m"] > \
                campos["comprimento_elemento_m"]:
            raise ValueError(
                f"{elemento}: espacamento maior que o elemento "
                "declarado: recusado sem clamp")


def declarar_ancoragem_estribos_rt(modelo, declaracao):
    """Registra a declaracao do RT sem clamp: invalida nao altera
    a declaracao anterior nem o modelo."""
    _validar(declaracao)
    modelo.declaracao_ancoragem_estribos_rt = \
        copy.deepcopy(declaracao)
    return memoria(modelo)


def ancoragem_estribos(modelo):
    """Por posicao: sem declaracao, ausencia com demanda pronta;
    com declaracao, so a aritmetica do declarado (ancoragem total
    = n*lb; estribos = teto(L/s)+1; comprimento = qtd*perimetro),
    sem formula normativa nem veredito."""
    decl = getattr(modelo,
                   "declaracao_ancoragem_estribos_rt", {}) or {}
    saida = {}
    for elemento, posicao in POSICOES.items():
        campos = decl.get(elemento)
        if not campos:
            saida[elemento] = {
                "posicao": posicao, "estado": AUS,
                "falta": "ancoragem, emenda e estribos "
                         "declarados do RT com fonte"}
            continue
        # epsilon: 4,20/0,15 = 28 exato a mao, nao 28,000...004
        qtd_estribos = math.ceil(
            campos["comprimento_elemento_m"]
            / campos["espacamento_estribo_m"] - 1e-9) + 1
        saida[elemento] = {
            "posicao": posicao, "estado": "declarado_rt",
            "comprimento_ancoragem_m":
                campos["comprimento_ancoragem_m"],
            "quantidade_barras": campos["quantidade_barras"],
            "ancoragem_total_m": round(
                campos["quantidade_barras"]
                * campos["comprimento_ancoragem_m"], 6),
            "bitola_estribo_mm": campos["bitola_estribo_mm"],
            "espacamento_estribo_m":
                campos["espacamento_estribo_m"],
            "perimetro_estribo_m":
                campos["perimetro_estribo_m"],
            "comprimento_elemento_m":
                campos["comprimento_elemento_m"],
            "quantidade_estribos": qtd_estribos,
            "comprimento_estribos_m": round(
                qtd_estribos * campos["perimetro_estribo_m"], 6),
            "tipo_emenda": campos.get("tipo_emenda", AUS),
            "fonte": campos["fonte"], "veredito": AUS}
    return saida


def declaracao_exemplo_ficticia():
    """Exemplo FICTICIO so para conferir a aritmetica; nao aplicado
    ao modelo, nao e tabela de norma nem recomendacao."""
    fonte = ("declaracao ficticia do exemplo, so para conferir "
             "a aritmetica; nao e tabela de norma")
    return {"escada": {"comprimento_ancoragem_m": 0.40,
                       "quantidade_barras": 10,
                       "bitola_estribo_mm": 5.0,
                       "espacamento_estribo_m": 0.15,
                       "perimetro_estribo_m": 0.80,
                       "comprimento_elemento_m": 4.20,
                       "tipo_emenda": "ficticia do exemplo",
                       "fonte": fonte}}


def memoria_exemplo_ficticio(modelo):
    clone = copy.deepcopy(modelo)
    declarar_ancoragem_estribos_rt(
        clone, declaracao_exemplo_ficticia())
    det = ancoragem_estribos(clone)["escada"]
    return {"exemplo": "P1 ficticia: ancoragem 10 x 0,40 = 4,00 m; "
                       "estribos teto(4,20/0,15)+1 = 29; "
                       "comprimento 29 x 0,80 = 23,20 m; bitola "
                       "5 mm ficticia",
            "passos": [
                {"passo": "ancoragem total",
                 "formula": "n_barras x lb (declarados)",
                 "substituicao": "10 x 0,40",
                 "valor": det["ancoragem_total_m"],
                 "unidade": "m"},
                {"passo": "quantidade de estribos",
                 "formula": "teto(L/s) + 1 (declarados)",
                 "substituicao": "teto(4,20/0,15) + 1",
                 "valor": det["quantidade_estribos"],
                 "unidade": "un"},
                {"passo": "comprimento de estribos",
                 "formula": "quantidade x perimetro (declarado)",
                 "substituicao": "29 x 0,80",
                 "valor": det["comprimento_estribos_m"],
                 "unidade": "m"}],
            "aplicado_ao_modelo": False, "selo": SELO}


def indice_r42(modelo, conteudos=None):
    """Indice R42: 17 folhas, hash SHA-256 de cada SVG quando o
    conteudo e passado, pendencia do RT por folha e bloqueio
    executivo sem assinatura/ART-RRT nomeado."""
    conteudos = conteudos or {}
    folhas = []
    for codigo, disciplina, arquivo, pendencia in FOLHAS_R42:
        svg = conteudos.get(arquivo)
        folhas.append({
            "folha": codigo, "disciplina": disciplina,
            "arquivo": f"pranchas/{arquivo}",
            "escala_declarada": "1:20",
            "revisao_pacote": "R42",
            "estado": "anteprojeto",
            "executivo": "bloqueado_sem_assinatura_rt_art_rrt",
            "pendencia_rt": pendencia,
            "sha256": (hashlib.sha256(
                svg.encode("utf-8")).hexdigest()
                if svg is not None else AUS)})
    return {"total_folhas": len(folhas), "folhas": folhas,
            "manifesto_modelo": modelo.manifesto(),
            "selo": SELO}


def matriz_par_a_par(modelo):
    nomes = {i["nome"]: i["guid"]
             for i in modelo.instancias.values()}
    quadro = quadro_demanda(modelo)
    pares = [
        ("calculo-executivas", nomes["calculo-rt-consolidado"],
         nomes["pranchas-executivas-rt"]),
        ("calculo-armadura", nomes["calculo-rt-consolidado"],
         nomes["armadura-detalhamento-rt"]),
        ("calculo-fundacao-solo", nomes["calculo-rt-consolidado"],
         nomes["fundacao-solo-rt"]),
        ("demanda-escada", nomes["calculo-rt-consolidado"],
         quadro["escada"]["guid"]),
        ("demanda-rampa", nomes["calculo-rt-consolidado"],
         quadro["rampa"]["guid"]),
        ("demanda-fundacao", nomes["calculo-rt-consolidado"],
         quadro["fundacao"]["guid"]),
    ]
    guids_modelo = set(nomes.values()) | set(modelo.paredes)
    return [{"par": nome, "guid_a": a, "guid_b": b,
             "no_modelo": a in guids_modelo and b in guids_modelo}
            for nome, a, b in pares]


def vista_orcamento(modelo):
    det = ancoragem_estribos(modelo)
    declarados = [d for d in det.values()
                  if d["estado"] == "declarado_rt"]
    return {
        "ancoragem_total_m": (
            round(sum(d["ancoragem_total_m"]
                      for d in declarados), 6)
            if declarados else None),
        "comprimento_estribos_total_m": (
            round(sum(d["comprimento_estribos_m"]
                      for d in declarados), 6)
            if declarados else None),
        "posicoes_declaradas": len(declarados),
        "preco": preco_com_fonte(), "selo": SELO}


def memoria(modelo):
    nomes = {i["nome"]: i["guid"]
             for i in modelo.instancias.values()}
    decl = getattr(modelo,
                   "declaracao_ancoragem_estribos_rt", {}) or {}
    return {
        "projeto_tipo": "casa unifamiliar ficticia, lote-base "
                        "10x20 m em Lavras, mesmo federado um GUID",
        "guids": {
            "armadura-detalhamento-rt":
                nomes["armadura-detalhamento-rt"],
            "fundacao-solo-rt": nomes["fundacao-solo-rt"],
            "pranchas-executivas-rt":
                nomes["pranchas-executivas-rt"],
            "calculo-rt-consolidado":
                nomes["calculo-rt-consolidado"]},
        "quadro_demanda": quadro_demanda(modelo),
        "ancoragem_estribos": ancoragem_estribos(modelo),
        "declarado": bool(decl),
        "indice_r42": indice_r42(modelo),
        "normas_citadas": NORMAS,
        "triangulos_modelo_leve": TRI_LEVE,
        "triangulos_render": TRI_RENDER,
        "ausencias_declaradas": AUSENCIAS,
        "veredito": AUS + ": executivo so com RT "
                    "habilitado + ART/RRT assinando cada folha",
        "selo": SELO}
