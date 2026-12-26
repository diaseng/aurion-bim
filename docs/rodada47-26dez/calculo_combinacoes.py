#!/usr/bin/env python3
"""Combinacoes e vaos RT declarados (rodada 44): fatia seguinte
ao calculo completo RT por disciplinas da rodada 43, no mesmo
federado um GUID (lote-base Lavras 10x20).

A DEMANDA estrutural ja calculada no modelo (7 linhas EST do
quadro geral da rodada 43) fica pronta; COEFICIENTE de combinacao
e VAO adicional nao sao inventados nem vem de tabela: sao
declaracao do RT com fonte nomeada. Sem declaracao, ausencia
declarada com demanda pronta e campo vazio; com declaracao, so a
aritmetica conferivel a mao do declarado: demanda combinada =
coeficiente declarado x demanda do modelo, soma aritmetica por
unidade, e no vao declarado (premissa nomeada do RT: viga
biapoiada com carga uniforme declarada) momento = w.L^2/8 e
reacao = w.L/2 -- sem coeficiente normativo, sem limite de
servico e sem veredito. Recusa sem clamp. Exemplo ficticio
separado, nao aplicado ao modelo nem as folhas. Indice R44: 22
folhas (20 da R43 + EST-11 combinacoes/vaos RT e CAL-02 quadro
de combinacoes por disciplina), hash SHA-256 por folha,
executivo bloqueado sem RT + ART/RRT assinando cada folha, selo
RT vazio. Norma citada por numero e assunto, tabela licenciada
nao embutida. Software e ferramenta; veredito e do RT. Cleber e
projetista.
"""
from __future__ import annotations

import copy
import hashlib
import math

from comum import SELO, guid, preco_com_fonte
import calculo_disciplinas as cd

AUS = cd.AUS
# acao estrutural -> (item no quadro geral R43, unidade)
ACOES = {
    "momento_viga": ("momento da viga", "kN.m"),
    "momento_laje": ("momento da faixa de laje", "kN.m/m"),
    "normal_pilar": ("normal de calculo do pilar", "kN"),
    "pressao_sapata": ("pressao de contato da sapata", "kPa"),
    "momento_escada_p1": ("P1 escada, momento", "kN.m"),
    "momento_rampa_p2": ("P2 rampa, momento", "kN.m"),
    "reacao_fundacao_p3": ("P3 fundacao, reacao total", "kN"),
}
CAMPOS = {"fonte", "coeficientes", "vaos"}
CAMPOS_VAO = {"nome", "vao_m", "carga_linear_kn_m"}
MAX_VAOS = 8
NORMAS = [
    "ABNT NBR 8681 (acoes e seguranca nas estruturas)",
    "ABNT NBR 6118 (projeto de estruturas de concreto)",
    "ABNT NBR 6122 (projeto e execucao de fundacoes)",
    "ABNT NBR 6492 (representacao de projetos de arquitetura)",
]
AUSENCIAS = [
    "coeficientes de combinacao e de ponderacao reais, por acao "
    "(RT, copia licenciada)",
    "vaos adicionais reais, apoios, cargas e premissas de "
    "calculo (RT)",
    "limites de servico, flecha, fissuracao e vibracao (RT)",
    "combinacoes de servico e de fadiga, acoes de vento "
    "combinadas (RT)",
    "comercial/real das disciplinas HID/ELE e ancoragem/"
    "estribos reais (rodadas 39-43, RT)",
    "assinatura do RT e ART/RRT em cada folha (sem isso o pacote "
    "segue anteprojeto, nao executivo)",
    "edicao vigente e tabelas das normas citadas (copia "
    "licenciada do RT)",
    "preco, tarifa e BDI com fonte e data (Saturno/RT)",
]
TRI_LEVE, TRI_RENDER = 220, 16000

# Indice R44: folhas da R43 + combinacoes/vaos e quadro CAL-02.
FOLHAS_R44 = cd.FOLHAS_R43 + [
    ("EST-11", "Estrutural",
     "EST-11-combinacoes-vaos-rt.svg",
     "coeficientes e vaos declarados do RT com fonte"),
    ("CAL-02", "Calculo", "CAL-02-quadro-combinacoes-rt.svg",
     "combinacao declarada por disciplina do RT"),
]


def modelo_caso_combinacoes():
    """Federado da rodada 43 intacto, SEM declaracao de
    combinacoes/vaos do RT."""
    m = cd.modelo_caso_disciplinas()
    m.declaracao_combinacoes_rt = {}
    inst = {"nome": "combinacoes-vaos-rt",
            "tipo": "combinacoes-vaos-rt",
            "guid": guid("combinacoes-vaos-rt"),
            "hospedeiro_guid": guid("calculo-disciplinas-rt"),
            "triangulos_modelo_leve": TRI_LEVE,
            "triangulos_render": TRI_RENDER, "selo": SELO}
    m.instancias[inst["guid"]] = inst
    return m


def acoes_do_modelo(modelo):
    """Demanda estrutural do quadro geral R43, sem espelho: cada
    acao com valor do modelo, unidade, GUID e folha."""
    quadro = cd.quadro_disciplinas(modelo)["linhas"]
    por_item = {l["item"]: l for l in quadro
                if l["disciplina"] == "Estrutural"}
    saida = {}
    for acao, (item, unidade) in ACOES.items():
        linha = por_item[item]
        saida[acao] = {"item": item, "demanda": linha["valor"],
                       "unidade": unidade, "guid": linha["guid"],
                       "folha": linha["folha"]}
    return saida


def _numero(valor):
    return not isinstance(valor, bool) and isinstance(
        valor, (int, float)) and math.isfinite(valor)


def _validar(declaracao):
    if not isinstance(declaracao, dict) or not declaracao:
        raise ValueError("declaracao de combinacoes do RT deve "
                         "ser objeto nao vazio: recusado sem clamp")
    desconhecidos = set(declaracao) - CAMPOS
    if desconhecidos:
        raise ValueError(
            f"campo fora do escopo {sorted(desconhecidos)}: "
            "recusado sem clamp")
    if not str(declaracao.get("fonte") or "").strip():
        raise ValueError("fonte vazia ou ausente: recusado "
                         "sem clamp")
    coefs = declaracao.get("coeficientes") or {}
    vaos = declaracao.get("vaos") or []
    if not coefs and not vaos:
        raise ValueError("declaracao sem coeficiente nem vao: "
                         "recusado sem clamp")
    if not isinstance(coefs, dict):
        raise ValueError("coeficientes nao objeto: recusado "
                         "sem clamp")
    fora = set(coefs) - set(ACOES)
    if fora:
        raise ValueError(f"acao fora do escopo {sorted(fora)}: "
                         "recusado sem clamp")
    for acao, coef in coefs.items():
        if not _numero(coef):
            raise ValueError(f"coeficiente {acao} nao numerico: "
                             "recusado sem clamp")
        if coef <= 0:
            raise ValueError(f"coeficiente {acao} nao positivo: "
                             "recusado sem clamp")
    if not isinstance(vaos, list) or len(vaos) > MAX_VAOS:
        raise ValueError("vaos fora do limite declarado: "
                         "recusado sem clamp")
    nomes = set()
    for vao in vaos:
        if not isinstance(vao, dict) or set(vao) != CAMPOS_VAO:
            raise ValueError("vao com campo fora do escopo ou "
                             "incompleto: recusado sem clamp")
        nome = str(vao["nome"] or "").strip()
        if not nome or nome in nomes:
            raise ValueError("vao sem nome ou repetido: recusado "
                             "sem clamp")
        nomes.add(nome)
        for campo in ("vao_m", "carga_linear_kn_m"):
            if not _numero(vao[campo]) or vao[campo] <= 0:
                raise ValueError(f"{campo} nao positivo: "
                                 "recusado sem clamp")


def declarar_combinacoes_rt(modelo, declaracao):
    """Registra a declaracao do RT sem clamp: invalida nao altera
    a declaracao anterior nem o modelo. Parcial vale."""
    _validar(declaracao)
    modelo.declaracao_combinacoes_rt = copy.deepcopy(declaracao)
    return memoria(modelo)


def combinacoes_declaradas(modelo):
    """Por acao: sem coeficiente, ausencia com demanda pronta;
    com coeficiente declarado, so coeficiente x demanda do
    modelo, soma aritmetica por unidade, sem veredito."""
    decl = getattr(modelo, "declaracao_combinacoes_rt", {}) or {}
    coefs = decl.get("coeficientes") or {}
    saida, somas = {}, {}
    for acao, base in acoes_do_modelo(modelo).items():
        if acao not in coefs:
            saida[acao] = {**base, "estado": AUS,
                           "falta": "coeficiente declarado do RT "
                                    "com fonte"}
            continue
        combinada = round(coefs[acao] * base["demanda"], 6)
        saida[acao] = {**base, "estado": "declarado_rt",
                       "coeficiente": coefs[acao],
                       "demanda_combinada": combinada,
                       "fonte": decl["fonte"], "veredito": AUS}
        somas[base["unidade"]] = round(
            somas.get(base["unidade"], 0.0) + combinada, 6)
    return {"acoes": saida,
            "soma_aritmetica_por_unidade": somas,
            "declarado": bool(decl), "selo": SELO}


def vaos_declarados(modelo):
    """Vaos declarados do RT: momento w.L^2/8 e reacao w.L/2 na
    premissa nomeada (biapoiada, carga uniforme declarada)."""
    decl = getattr(modelo, "declaracao_combinacoes_rt", {}) or {}
    saida = []
    for vao in decl.get("vaos") or []:
        w, l = vao["carga_linear_kn_m"], vao["vao_m"]
        saida.append({
            "nome": vao["nome"], "vao_m": l,
            "carga_linear_kn_m": w,
            "momento_knm": round(w * l * l / 8.0, 6),
            "reacao_kn": round(w * l / 2.0, 6),
            "premissa": "viga biapoiada, carga uniforme "
                        "declarada do RT",
            "fonte": decl["fonte"], "veredito": AUS})
    return saida


def declaracao_exemplo_ficticia():
    """Exemplo FICTICIO so para conferir a aritmetica; nao
    aplicado ao modelo, nao e coeficiente de norma."""
    return {"coeficientes": {"momento_viga": 1.25,
                             "normal_pilar": 1.25},
            "vaos": [{"nome": "vao ficticio de 700 mm",
                      "vao_m": 0.7, "carga_linear_kn_m": 2.0}],
            "fonte": "declaracao ficticia do exemplo, so para "
                     "conferir a aritmetica; nao e tabela de norma"}


def memoria_exemplo_ficticio(modelo):
    clone = copy.deepcopy(modelo)
    declarar_combinacoes_rt(clone, declaracao_exemplo_ficticia())
    comb = combinacoes_declaradas(clone)["acoes"]
    vao = vaos_declarados(clone)[0]
    return {"exemplo": "ficticio: viga 1,25 x 18,144 = 22,680 "
                       "kN.m; pilar 1,25 x 24,08 = 30,100 kN; "
                       "vao 0,70 m com w 2,00 kN/m: momento "
                       "2,00 x 0,70^2 / 8 = 0,1225 kN.m, reacao "
                       "0,700 kN (aritmetica, sem veredito)",
            "passos": [
                {"passo": "combinada da viga",
                 "formula": "coeficiente declarado x demanda",
                 "substituicao": "1,25 x 18,144",
                 "valor": comb["momento_viga"]
                 ["demanda_combinada"], "unidade": "kN.m"},
                {"passo": "combinada do pilar",
                 "formula": "coeficiente declarado x demanda",
                 "substituicao": "1,25 x 24,08",
                 "valor": comb["normal_pilar"]
                 ["demanda_combinada"], "unidade": "kN"},
                {"passo": "momento do vao ficticio",
                 "formula": "w.L^2/8 (premissa declarada)",
                 "substituicao": "2,00 x 0,70^2 / 8",
                 "valor": vao["momento_knm"],
                 "unidade": "kN.m"},
                {"passo": "reacao do vao ficticio",
                 "formula": "w.L/2 (premissa declarada)",
                 "substituicao": "2,00 x 0,70 / 2",
                 "valor": vao["reacao_kn"], "unidade": "kN"}],
            "aplicado_ao_modelo": False, "selo": SELO}


def indice_r44(modelo, conteudos=None):
    """Indice R44: 22 folhas, hash SHA-256 de cada SVG quando o
    conteudo e passado, pendencia do RT por folha e bloqueio
    executivo sem assinatura/ART-RRT nomeado."""
    conteudos = conteudos or {}
    folhas = []
    for codigo, disciplina, arquivo, pendencia in FOLHAS_R44:
        svg = conteudos.get(arquivo)
        folhas.append({
            "folha": codigo, "disciplina": disciplina,
            "arquivo": f"pranchas/{arquivo}",
            "escala_declarada": "1:20",
            "revisao_pacote": "R44",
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
    pares = [
        ("combinacoes-disciplinas",
         nomes["combinacoes-vaos-rt"],
         nomes["calculo-disciplinas-rt"]),
        ("combinacoes-calculo-rt", nomes["combinacoes-vaos-rt"],
         nomes["calculo-rt-consolidado"]),
    ]
    for acao, base in acoes_do_modelo(modelo).items():
        pares.append((f"acao-{acao}",
                      nomes["combinacoes-vaos-rt"], base["guid"]))
    guids_modelo = set(nomes.values()) | set(modelo.paredes)
    return [{"par": nome, "guid_a": a, "guid_b": b,
             "no_modelo": a in guids_modelo and b in guids_modelo}
            for nome, a, b in pares]


def vista_orcamento(modelo):
    comb = combinacoes_declaradas(modelo)
    declaradas = [a for a in comb["acoes"].values()
                  if a["estado"] == "declarado_rt"]
    return {"acoes_declaradas": len(declaradas),
            "acoes_total": len(comb["acoes"]),
            "vaos_declarados": len(vaos_declarados(modelo)),
            "preco": preco_com_fonte(), "selo": SELO}


def memoria(modelo):
    nomes = {i["nome"]: i["guid"]
             for i in modelo.instancias.values()}
    decl = getattr(modelo, "declaracao_combinacoes_rt", {}) or {}
    return {
        "projeto_tipo": "casa unifamiliar ficticia, lote-base "
                        "10x20 m em Lavras, mesmo federado um GUID",
        "guids": {
            "calculo-disciplinas-rt":
                nomes["calculo-disciplinas-rt"],
            "calculo-rt-consolidado":
                nomes["calculo-rt-consolidado"],
            "combinacoes-vaos-rt": nomes["combinacoes-vaos-rt"]},
        "quadro_disciplinas": cd.quadro_disciplinas(modelo),
        "combinacoes": combinacoes_declaradas(modelo),
        "vaos_declarados": vaos_declarados(modelo),
        "declarado": bool(decl),
        "indice_r44": indice_r44(modelo),
        "normas_citadas": NORMAS,
        "triangulos_modelo_leve": TRI_LEVE,
        "triangulos_render": TRI_RENDER,
        "ausencias_declaradas": AUSENCIAS,
        "veredito": AUS + ": executivo so com RT habilitado + "
                    "ART/RRT assinando cada folha",
        "selo": SELO}
