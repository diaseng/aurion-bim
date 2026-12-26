#!/usr/bin/env python3
"""Fundacao e solo com RT declarado (rodada 40).

Fatia seguinte a armadura (rodada 39), no mesmo federado um GUID
(lote-base Lavras 10x20): a DEMANDA ja calculada (reacao total
nomeada na fundacao, rodadas 37-39) encontra a SAPATA, mas tipo,
dimensoes, profundidade de assentamento e tensao admissivel do
solo NAO sao inventados nem vem de tabela embutida: sao
declaracao do responsavel tecnico/geotecnia, com fonte nomeada
(sondagem/ensaio). Sem declaracao, a sapata sai
ausencia_declarada com a demanda pronta e o campo vazio; com
declaracao, o software faz so a aritmetica conferivel a mao do
declarado: area de contato A = B*L, pressao de contato
q = N/A, razao q/q_adm_declarada (sem veredito), volume de
concreto A*h e volume de escavacao A*profundidade declarada.
Recalque, puncao, armadura da sapata, nivel d'agua, distribuicao
real entre sapatas e capacidade de carga seguem ausencia
declarada: sao veredito do RT com sondagem e copia licenciada.

Declaracao parcial nao vale para o conjunto minimo: tipo,
largura, comprimento, altura, profundidade, tensao admissivel
e fonte sao obrigatorios juntos. Sem fonte, campo desconhecido
ou nao positivo e recusado sem clamp e sem alterar o modelo.
Exemplo ficticio separado confere a aritmetica; nao aplicado ao
modelo, nao e tabela de norma nem recomendacao de dimensao ou
de tensao admissivel. Normas citadas por numero e assunto,
tabela licenciada nao embutida. Selo anteprojeto: software e
ferramenta, veredito e do RT habilitado com ART/RRT; Cleber e
projetista.
"""
from __future__ import annotations

import copy

from comum import SELO, guid, preco_com_fonte
import armadura as arm

AUS = "ausencia_declarada"
CAMPOS = {"tipo", "largura_m", "comprimento_m", "altura_m",
          "profundidade_assentamento_m",
          "tensao_admissivel_kpa", "material", "fonte"}
OBRIGATORIOS = ("tipo", "largura_m", "comprimento_m", "altura_m",
                "profundidade_assentamento_m",
                "tensao_admissivel_kpa", "fonte")
NORMAS = [
    "ABNT NBR 6122 (projeto e execucao de fundacoes)",
    "ABNT NBR 6118 (projeto de estruturas de concreto)",
    "ABNT NBR 6120 (cargas para o calculo de estruturas)",
    "ABNT NBR 8681 (acoes e seguranca nas estruturas)",
    "ABNT NBR 6484 (sondagem de simples reconhecimento)",
    "ABNT NBR 6492 (representacao de projetos de arquitetura)",
]
AUSENCIAS = [
    "tipo, dimensoes, profundidade e tensao admissivel reais "
    "da fundacao (declaracao do RT/geotecnia com fonte)",
    "sondagem real, perfil do solo e nivel d'agua (RT/geotecnia)",
    "capacidade de carga, recalque total/diferencial e "
    "coeficientes (RT, copia licenciada)",
    "puncao, cisalhamento e armadura da sapata (RT; quadro P3 "
    "da rodada 39 segue campo do RT)",
    "distribuicao real da reacao entre sapatas e vigas "
    "baldrame (RT)",
    "impermeabilizacao, lastro e protecao da fundacao (RT)",
    "edicao vigente e tabelas das normas citadas (copia "
    "licenciada do RT)",
    "preco e BDI com fonte e data (Saturno/RT)",
]
TRI_LEVE, TRI_RENDER = 160, 10000


def declaracao_exemplo_ficticia():
    """Exemplo FICTICIO so para conferir a aritmetica.

    Nao aplicado ao modelo, nao e tabela de norma, nao e
    recomendacao de dimensao nem de tensao admissivel: o RT
    real declara com sondagem/ensaio dele."""
    return {
        "tipo": "sapata ficticia do exemplo",
        "largura_m": 1.20, "comprimento_m": 1.20,
        "altura_m": 0.40, "profundidade_assentamento_m": 1.00,
        "tensao_admissivel_kpa": 150.0,
        "material": "ficticio do exemplo",
        "fonte": ("declaracao ficticia do exemplo, so para "
                  "conferir a aritmetica; nao e sondagem nem "
                  "tabela de norma"),
    }


def modelo_caso_fundacao_solo():
    """Federado da rodada 39 intacto, SEM declaracao de solo."""
    m = arm.modelo_caso_armadura()
    m.declaracao_fundacao_solo_rt = {}
    inst = {"nome": "fundacao-solo-rt",
            "tipo": "fundacao-solo-rt",
            "guid": guid("fundacao-solo-rt"),
            "hospedeiro_guid": guid("sapata-cozinha"),
            "triangulos_modelo_leve": TRI_LEVE,
            "triangulos_render": TRI_RENDER, "selo": SELO}
    m.instancias[inst["guid"]] = inst
    return m


def _validar(declaracao):
    if not isinstance(declaracao, dict):
        raise ValueError("declaracao de fundacao/solo do RT deve "
                         "ser objeto de campos: recusado sem clamp")
    if not declaracao:
        return
    desconhecido = set(declaracao) - CAMPOS
    if desconhecido:
        raise ValueError(
            f"campo fora do escopo: {sorted(desconhecido)}: "
            "recusado sem clamp")
    faltando = [c for c in OBRIGATORIOS if c not in declaracao]
    if faltando:
        raise ValueError(
            f"declaracao incompleta, falta {faltando}: recusado "
            "sem clamp, sem presumir solo nem dimensao")
    for k, v in declaracao.items():
        if k in ("tipo", "material", "fonte"):
            if not isinstance(v, str) or not v.strip():
                raise ValueError(
                    f"campo {k} deve ser texto nao vazio: "
                    "recusado sem clamp")
        elif isinstance(v, bool) \
                or not isinstance(v, (int, float)) or v <= 0:
            raise ValueError(
                f"campo {k} deve ser numero positivo, recebido "
                f"{v!r}: recusado sem clamp, fundacao e decisao "
                "do RT")


def declarar_rt(modelo, declaracao):
    """Registra a declaracao do RT (validada antes).

    Recusa nao altera a declaracao anterior."""
    _validar(declaracao)
    modelo.declaracao_fundacao_solo_rt = copy.deepcopy(declaracao)
    return memoria(modelo)


def demanda(modelo):
    """Demanda do mesmo federado (rodadas 37-39), sem espelho."""
    return arm.demandas(modelo)["fundacao"]


def memoria(modelo, declaracao_rt=None):
    """Memoria da sapata conferivel a mao. Nao altera o modelo.
    declaracao_rt opcional sobrepoe a registrada so nesta
    leitura (ex.: exemplo ficticio rotulado)."""
    decl = copy.deepcopy(
        declaracao_rt if declaracao_rt is not None
        else getattr(modelo, "declaracao_fundacao_solo_rt", {}))
    _validar(decl)
    dem = demanda(modelo)
    n_kn = dem["reacao_total_kn"]
    passos = []

    def passo(nome, formula, sub, valor, unidade):
        passos.append({"passo": nome, "formula": formula,
                       "substituicao": sub,
                       "valor": round(valor, 6)
                       if abs(valor) < 0.01 else round(valor, 4),
                       "unidade": unidade})
        return valor

    if not decl:
        resultado = {
            "demanda": dem, "guid": dem["guid"],
            "tipo": AUS, "dimensoes": AUS,
            "tensao_admissivel": AUS, "pressao_contato": AUS,
            "razao_q_qadm": AUS, "volume_concreto": AUS,
            "volume_escavacao": AUS, "estado": AUS,
            "aviso": "fundacao/solo e declaracao do RT com "
                     "sondagem e fonte; demanda pronta, campo "
                     "vazio"}
    else:
        area = passo("area de contato declarada", "A = B*L",
                     f"{decl['largura_m']:.2f}*"
                     f"{decl['comprimento_m']:.2f}",
                     decl["largura_m"] * decl["comprimento_m"],
                     "m2")
        q = passo("pressao de contato", "q = N/A",
                  f"{n_kn:.3f}/{area:.2f}", n_kn / area, "kPa")
        razao = passo(
            "razao q/q_adm declarada (sem veredito)",
            "r = q/q_adm_declarada",
            f"{q:.3f}/{decl['tensao_admissivel_kpa']:.1f}",
            q / decl["tensao_admissivel_kpa"], "-")
        vol = passo("volume de concreto declarado",
                    "V = A*h",
                    f"{area:.2f}*{decl['altura_m']:.2f}",
                    area * decl["altura_m"], "m3")
        esc = passo("volume de escavacao declarado",
                    "V_esc = A*profundidade_declarada",
                    f"{area:.2f}*"
                    f"{decl['profundidade_assentamento_m']:.2f}",
                    area * decl["profundidade_assentamento_m"],
                    "m3")
        resultado = {
            "demanda": dem, "guid": dem["guid"],
            "tipo_declarado": decl["tipo"],
            "largura_declarada_m": decl["largura_m"],
            "comprimento_declarado_m": decl["comprimento_m"],
            "altura_declarada_m": decl["altura_m"],
            "profundidade_declarada_m":
                decl["profundidade_assentamento_m"],
            "tensao_admissivel_declarada_kpa":
                decl["tensao_admissivel_kpa"],
            "material_declarado": decl.get("material", AUS),
            "fonte": decl["fonte"],
            "area_contato_m2": round(area, 4),
            "pressao_contato_kpa": round(q, 3),
            "razao_q_qadm": round(razao, 6),
            "volume_concreto_m3": round(vol, 4),
            "volume_escavacao_m3": round(esc, 4),
            "recalque": AUS, "puncao": AUS,
            "capacidade_carga": AUS,
            "estado": "declarado_rt_sem_veredito",
            "aviso": "aritmetica do declarado apenas; razao "
                     "q/q_adm nao e veredito; capacidade, "
                     "recalque e puncao sao do RT com ART/RRT"}

    return {
        "projeto_tipo": "casa unifamiliar ficticia, lote-base "
                        "10x20 m, fundacao/solo com RT declarado",
        "guids": {n: guid(n) for n in (
            "sapata-cozinha", "armadura-detalhamento-rt",
            "fundacao-solo-rt")},
        "declaracao_rt": decl,
        "declarado": bool(decl),
        "demanda_fonte": "rodada 37 (carga vertical) via "
                         "rodadas 38-39, mesmo federado; demanda "
                         "arredondada a 3 casas da memoria",
        "normas_citadas": NORMAS,
        "passos": passos,
        "resultado": resultado,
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
                      "nao aplicado ao modelo, nao e sondagem, "
                      "tabela de norma nem recomendacao de "
                      "dimensao/tensao admissivel")
    return mem


def vista_orcamento_fundacao_solo(modelo):
    mem = memoria(modelo)
    r = mem["resultado"]
    itens = [
        {"item": "concreto da sapata declarada",
         "quantidade": r.get("volume_concreto_m3", AUS),
         "unidade": "m3 (so com declaracao do RT)",
         "preco": preco_com_fonte(),
         "aviso": "volume so com declaracao do RT; preco com "
                  "fonte e data (Saturno), nunca zero"},
        {"item": "escavacao declarada",
         "quantidade": r.get("volume_escavacao_m3", AUS),
         "unidade": "m3 (so com declaracao do RT)",
         "preco": preco_com_fonte(),
         "aviso": "volume so com declaracao do RT; preco com "
                  "fonte e data (Saturno), nunca zero"},
    ]
    return {"itens": itens, "total": AUS, "bdi": AUS, "selo": SELO}


def matriz_par_a_par_fundacao_solo(modelo):
    mem = memoria(modelo)
    guids = set(mem["guids"].values())
    pares = [
        ("fundacao-solo-rt", "carga-vertical", "reacao total R37"),
        ("fundacao-solo-rt", "armadura-rt", "quadro P3 na sapata"),
        ("fundacao-solo-rt", "orcamento", "m3 declarado sem preco"),
        ("fundacao-solo-rt", "pranchas", "EST-08 do mesmo modelo"),
        ("fundacao-solo-rt", "declaracao-rt",
         "sondagem/fonte nomeada ou ausencia"),
        ("fundacao-solo-rt", "solo", "tensao admissivel do RT"),
    ]
    return {"pares": [{"de": a, "para": b, "via": v,
                       "guids_no_modelo": guids <=
                       ({i["guid"] for i in modelo.instancias.values()}
                        | set(modelo.paredes))}
                      for a, b, v in pares],
            "selo": SELO}
