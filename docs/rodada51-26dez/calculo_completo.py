#!/usr/bin/env python3
"""Calculo completo RT consolidado (rodada 45): limites de servico
declarados + consolidado por disciplinas no mesmo federado um GUID
(lote-base Lavras 10x20).

Fatia seguinte as combinacoes/vaos da rodada 44, na fila calculo
completo RT/pranchas ABNT disciplinas: o quadro geral das
disciplinas (16 linhas, rodada 43), o comercial HID/ELE declarado
(5 itens, rodada 43) e as combinacoes/vaos (7 acoes, rodada 44)
ficam reunidos num consolidado unico por disciplina, sem espelho e
com GUID por linha. O LIMITE de servico de cada item (9 itens:
7 acoes estruturais + pressao residual HID + queda de tensao ELE)
NAO e inventado nem vem de tabela de norma: e declaracao do RT com
fonte nomeada, item a item. Sem declaracao, ausencia declarada com
demanda pronta e campo vazio; com declaracao, so a aritmetica
conferivel a mao do declarado: margem aritmetica = limite declarado
- demanda do modelo, nomeada margem aritmetica, nunca suficiencia,
conformidade nem veredito. A completude do pacote e contagem
aritmetica de campos do RT preenchidos sobre o total de campos
nomeados (comercial + coeficientes + limites), nunca percentual de
conformidade. Recusa sem clamp. Exemplo ficticio separado, nao
aplicado ao modelo nem as folhas. Indice R45: 27 folhas (22 da R44
+ EST-12 limites, HID-04/ELE-04/ARQ-02 calculo completo por
disciplina e CAL-03 consolidado), hash SHA-256 por folha, executivo
bloqueado sem RT + ART/RRT assinando cada folha, selo RT vazio.
Norma citada por numero e assunto, tabela licenciada nao embutida,
nenhuma norma inventada. Software e ferramenta; veredito e do RT.
Cleber e projetista, nunca engenheiro ou arquiteto.
"""
from __future__ import annotations

import copy
import hashlib
import math

from comum import SELO, guid, preco_com_fonte
import calculo_combinacoes as cc
import calculo_disciplinas as cd

AUS = cd.AUS
# limite declarado -> (disciplina, item no quadro geral R43, unidade)
ITENS_LIMITE = {
    "limite_momento_viga_knm": (
        "Estrutural", "momento da viga", "kN.m"),
    "limite_momento_laje_knm_m": (
        "Estrutural", "momento da faixa de laje", "kN.m/m"),
    "limite_normal_pilar_kn": (
        "Estrutural", "normal de calculo do pilar", "kN"),
    "limite_pressao_sapata_kpa": (
        "Estrutural", "pressao de contato da sapata", "kPa"),
    "limite_momento_escada_p1_knm": (
        "Estrutural", "P1 escada, momento", "kN.m"),
    "limite_momento_rampa_p2_knm": (
        "Estrutural", "P2 rampa, momento", "kN.m"),
    "limite_reacao_fundacao_p3_kn": (
        "Estrutural", "P3 fundacao, reacao total", "kN"),
    "limite_pressao_residual_mca": (
        "Hidraulica", "pressao residual no ponto", "mca"),
    "limite_queda_tensao_v": (
        "Eletrica", "queda de tensao na secao requerida", "V"),
}
CAMPOS = {"fonte", "limites"}
NORMAS = [
    "ABNT NBR 8681 (acoes e seguranca nas estruturas)",
    "ABNT NBR 6118 (projeto de estruturas de concreto)",
    "ABNT NBR 6122 (projeto e execucao de fundacoes)",
    "ABNT NBR 5626 (sistemas prediais de agua fria e agua quente)",
    "ABNT NBR 8160 (sistemas prediais de esgoto sanitario)",
    "ABNT NBR 5410 (instalacoes eletricas de baixa tensao)",
    "ABNT NBR 6492 (representacao de projetos de arquitetura)",
]
AUSENCIAS = [
    "limites de servico reais por item, com criterio e edicao da "
    "norma (RT, copia licenciada)",
    "coeficientes de combinacao, vaos e premissas reais "
    "(rodada 44, RT)",
    "comercial/real das disciplinas HID/ELE, ancoragem, emenda e "
    "estribos reais (rodadas 39-43, RT)",
    "aberturas, revestimento e soleira reais da arquitetura "
    "(projeto/RT)",
    "assinatura do RT e ART/RRT em cada folha (sem isso o pacote "
    "segue anteprojeto, nao executivo)",
    "edicao vigente e tabelas das normas citadas (copia "
    "licenciada do RT)",
    "preco, tarifa e BDI com fonte e data (Saturno/RT)",
]
TRI_LEVE, TRI_RENDER = 220, 16000

# Indice R45: folhas da R44 + calculo completo por disciplina.
FOLHAS_R45 = cc.FOLHAS_R44 + [
    ("EST-12", "Estrutural",
     "EST-12-limites-servico-rt.svg",
     "limites de servico declarados do RT com fonte"),
    ("HID-04", "Hidraulica",
     "HID-04-calculo-completo-rt.svg",
     "limite de pressao e comercial declarados do RT"),
    ("ELE-04", "Eletrica",
     "ELE-04-calculo-completo-rt.svg",
     "limite de queda e comercial declarados do RT"),
    ("ARQ-02", "Arquitetura",
     "ARQ-02-calculo-completo-rt.svg",
     "aberturas e revestimento declarados do projeto/RT"),
    ("CAL-03", "Calculo",
     "CAL-03-consolidado-completo-rt.svg",
     "declaracao completa de cada disciplina do RT"),
]


def modelo_caso_completo():
    """Federado da rodada 44 intacto, SEM declaracao de limites."""
    m = cc.modelo_caso_combinacoes()
    m.declaracao_limites_rt = {}
    inst = {"nome": "calculo-completo-rt",
            "tipo": "calculo-completo-rt",
            "guid": guid("calculo-completo-rt"),
            "hospedeiro_guid": guid("combinacoes-vaos-rt"),
            "triangulos_modelo_leve": TRI_LEVE,
            "triangulos_render": TRI_RENDER, "selo": SELO}
    m.instancias[inst["guid"]] = inst
    return m


def demandas_limite(modelo):
    """Demanda do modelo dos 9 itens com limite possivel, sem
    espelho: valor do quadro geral R43, unidade, GUID e folha."""
    quadro = cd.quadro_disciplinas(modelo)["linhas"]
    por_item = {l["item"]: l for l in quadro}
    saida = {}
    for item, (disc, rotulo, unidade) in ITENS_LIMITE.items():
        linha = por_item[rotulo]
        saida[item] = {"disciplina": disc, "item": rotulo,
                       "demanda": linha["valor"],
                       "unidade": unidade, "guid": linha["guid"],
                       "folha": linha["folha"]}
    return saida


def _numero(valor):
    return not isinstance(valor, bool) and isinstance(
        valor, (int, float)) and math.isfinite(valor)


def _validar(declaracao):
    if not isinstance(declaracao, dict) or not declaracao:
        raise ValueError("declaracao de limites do RT deve ser "
                         "objeto nao vazio: recusado sem clamp")
    desconhecidos = set(declaracao) - CAMPOS
    if desconhecidos:
        raise ValueError(
            f"campo fora do escopo {sorted(desconhecidos)}: "
            "recusado sem clamp")
    if not str(declaracao.get("fonte") or "").strip():
        raise ValueError("fonte vazia ou ausente: recusado "
                         "sem clamp")
    limites = declaracao.get("limites")
    if not isinstance(limites, dict) or not limites:
        raise ValueError("declaracao sem limite: recusado "
                         "sem clamp")
    fora = set(limites) - set(ITENS_LIMITE)
    if fora:
        raise ValueError(f"item fora do escopo {sorted(fora)}: "
                         "recusado sem clamp")
    for item, valor in limites.items():
        if not _numero(valor):
            raise ValueError(f"limite {item} nao numerico: "
                             "recusado sem clamp")
        if valor <= 0:
            raise ValueError(f"limite {item} nao positivo: "
                             "recusado sem clamp")


def declarar_limites_rt(modelo, declaracao):
    """Registra a declaracao do RT sem clamp: invalida nao altera
    a declaracao anterior nem o modelo. Parcial vale."""
    _validar(declaracao)
    modelo.declaracao_limites_rt = copy.deepcopy(declaracao)
    return memoria(modelo)


def limites_declarados(modelo):
    """Por item: sem limite, ausencia com demanda pronta; com
    limite declarado, so margem aritmetica = limite - demanda do
    modelo, sem suficiencia nem veredito."""
    decl = getattr(modelo, "declaracao_limites_rt", {}) or {}
    limites = decl.get("limites") or {}
    saida = {}
    for item, base in demandas_limite(modelo).items():
        if item not in limites:
            saida[item] = {**base, "estado": AUS,
                           "falta": "limite de servico declarado "
                                    "do RT com fonte"}
            continue
        saida[item] = {
            **base, "estado": "declarado_rt",
            "limite": limites[item],
            "margem_aritmetica": round(
                limites[item] - base["demanda"], 6),
            "fonte": decl["fonte"], "veredito": AUS}
    return {"itens": saida, "declarado": bool(decl),
            "selo": SELO}


def consolidado_disciplinas(modelo):
    """Consolidado completo por disciplina: linhas de demanda do
    quadro geral + campos do RT nomeados (comercial, coeficientes,
    limites) contados preenchidos/ausentes. Contagem aritmetica,
    nunca conformidade nem veredito."""
    quadro = cd.quadro_disciplinas(modelo)["linhas"]
    comercial = cd.comercial_declarado(modelo)
    comb = cc.combinacoes_declaradas(modelo)["acoes"]
    limites = limites_declarados(modelo)["itens"]
    disciplinas = {}
    for disc in ("Estrutural", "Hidraulica", "Eletrica",
                 "Arquitetura"):
        linhas = [l for l in quadro if l["disciplina"] == disc]
        campos = []
        campos += [d for d in comercial.values()
                   if d["disciplina"] == disc]
        if disc == "Estrutural":
            campos += list(comb.values())
        campos += [d for d in limites.values()
                   if d["disciplina"] == disc]
        declarados = sum(1 for c in campos
                         if c["estado"] == "declarado_rt")
        disciplinas[disc] = {
            "linhas_demanda": len(linhas),
            "guids": sorted({l["guid"] for l in linhas}),
            "folhas": sorted({l["folha"] for l in linhas}),
            "campos_rt_total": len(campos),
            "campos_rt_declarados": declarados,
            "campos_rt_ausentes": len(campos) - declarados,
            "estado": ("declarado_rt" if campos and
                       declarados == len(campos) else AUS),
            "veredito": AUS}
    total = sum(d["campos_rt_total"] for d in disciplinas.values())
    preenchidos = sum(d["campos_rt_declarados"]
                      for d in disciplinas.values())
    return {"disciplinas": disciplinas,
            "campos_rt_total": total,
            "campos_rt_declarados": preenchidos,
            "campos_rt_ausentes": total - preenchidos,
            "completude_contagem": (
                f"{preenchidos}/{total} campos do RT declarados "
                "(contagem, nao conformidade)"),
            "vaos_declarados": len(cc.vaos_declarados(modelo)),
            "selo": SELO}


def declaracao_exemplo_ficticia():
    """Exemplo FICTICIO so para conferir a aritmetica; nao
    aplicado ao modelo, nao e limite de norma."""
    return {"limites": {"limite_momento_viga_knm": 25.0,
                        "limite_normal_pilar_kn": 30.0,
                        "limite_queda_tensao_v": 6.0},
            "fonte": "declaracao ficticia do exemplo, so para "
                     "conferir a aritmetica; nao e tabela de norma"}


def memoria_exemplo_ficticio(modelo):
    clone = copy.deepcopy(modelo)
    declarar_limites_rt(clone, declaracao_exemplo_ficticia())
    itens = limites_declarados(clone)["itens"]
    return {"exemplo": "ficticio: limite da viga 25,000 - demanda "
                       "18,144 = 6,856 kN.m; limite do pilar "
                       "30,000 - 24,080 = 5,920 kN; limite de "
                       "queda 6,000 - 1,060 = 4,940 V (margem "
                       "aritmetica, sem veredito)",
            "passos": [
                {"passo": "margem da viga",
                 "formula": "limite declarado - demanda",
                 "substituicao": "25,000 - 18,144",
                 "valor": itens["limite_momento_viga_knm"]
                 ["margem_aritmetica"], "unidade": "kN.m"},
                {"passo": "margem do pilar",
                 "formula": "limite declarado - demanda",
                 "substituicao": "30,000 - 24,080",
                 "valor": itens["limite_normal_pilar_kn"]
                 ["margem_aritmetica"], "unidade": "kN"},
                {"passo": "margem da queda de tensao",
                 "formula": "limite declarado - demanda",
                 "substituicao": "6,000 - 1,060",
                 "valor": itens["limite_queda_tensao_v"]
                 ["margem_aritmetica"], "unidade": "V"}],
            "aplicado_ao_modelo": False, "selo": SELO}


def indice_r45(modelo, conteudos=None):
    """Indice R45: 27 folhas, hash SHA-256 de cada SVG quando o
    conteudo e passado, pendencia do RT por folha e bloqueio
    executivo sem assinatura/ART-RRT nomeado."""
    conteudos = conteudos or {}
    folhas = []
    for codigo, disciplina, arquivo, pendencia in FOLHAS_R45:
        svg = conteudos.get(arquivo)
        folhas.append({
            "folha": codigo, "disciplina": disciplina,
            "arquivo": f"pranchas/{arquivo}",
            "escala_declarada": "1:20",
            "revisao_pacote": "R45",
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
        ("completo-combinacoes", nomes["calculo-completo-rt"],
         nomes["combinacoes-vaos-rt"]),
        ("completo-disciplinas", nomes["calculo-completo-rt"],
         nomes["calculo-disciplinas-rt"]),
        ("completo-calculo-rt", nomes["calculo-completo-rt"],
         nomes["calculo-rt-consolidado"]),
    ]
    for item, base in demandas_limite(modelo).items():
        pares.append((f"limite-{item}",
                      nomes["calculo-completo-rt"], base["guid"]))
    guids_modelo = set(nomes.values()) | set(modelo.paredes)
    return [{"par": nome, "guid_a": a, "guid_b": b,
             "no_modelo": a in guids_modelo and b in guids_modelo}
            for nome, a, b in pares]


def vista_orcamento(modelo):
    cons = consolidado_disciplinas(modelo)
    return {"campos_rt_declarados": cons["campos_rt_declarados"],
            "campos_rt_total": cons["campos_rt_total"],
            "preco": preco_com_fonte(), "selo": SELO}


def memoria(modelo):
    nomes = {i["nome"]: i["guid"]
             for i in modelo.instancias.values()}
    decl = getattr(modelo, "declaracao_limites_rt", {}) or {}
    return {
        "projeto_tipo": "casa unifamiliar ficticia, lote-base "
                        "10x20 m em Lavras, mesmo federado um GUID",
        "guids": {
            "calculo-disciplinas-rt":
                nomes["calculo-disciplinas-rt"],
            "combinacoes-vaos-rt": nomes["combinacoes-vaos-rt"],
            "calculo-completo-rt": nomes["calculo-completo-rt"]},
        "quadro_disciplinas": cd.quadro_disciplinas(modelo),
        "comercial_declarado": cd.comercial_declarado(modelo),
        "combinacoes": cc.combinacoes_declaradas(modelo),
        "vaos_declarados": cc.vaos_declarados(modelo),
        "limites": limites_declarados(modelo),
        "consolidado": consolidado_disciplinas(modelo),
        "declarado": bool(decl),
        "indice_r45": indice_r45(modelo),
        "normas_citadas": NORMAS,
        "triangulos_modelo_leve": TRI_LEVE,
        "triangulos_render": TRI_RENDER,
        "ausencias_declaradas": AUSENCIAS,
        "veredito": AUS + ": executivo so com RT habilitado + "
                    "ART/RRT assinando cada folha",
        "selo": SELO}
