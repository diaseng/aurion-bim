#!/usr/bin/env python3
"""Calculo completo RT por disciplinas (rodada 43): quadro geral
EST/HID/ELE/ARQ no mesmo federado um GUID (lote-base Lavras 10x20).

Fatia seguinte ao quadro estrutural da rodada 42, na fila calculo
completo RT/pranchas ABNT disciplinas: a DEMANDA ja calculada no
modelo e reunida disciplina a disciplina, sem espelho e com GUID
por linha -- estrutural (calculo.py + quadro P1-P3 da rodada 42),
hidraulica e eletrica (sistemas.py), fachadas da arquitetura
(rodada 41). O dimensionamento COMERCIAL/real (diametro comercial
do ramal e do esgoto, volume comercial do reservatorio, secao
comercial e protecao do circuito) NAO e inventado nem vem de
tabela: e declaracao do RT com fonte nomeada, item a item. Sem
declaracao, ausencia declarada com demanda pronta e campo vazio;
com declaracao, so a aritmetica conferivel a mao do declarado:
diferenca aritmetica = declarado - requerido continuo do modelo,
nomeada diferenca, nunca suficiencia nem veredito. Recusa sem
clamp. Exemplo ficticio separado, nao aplicado ao modelo nem as
folhas. Indice R43: 20 folhas (17 da R42 + CAL-01 quadro geral,
HID-03 calculo hidraulico RT, ELE-03 calculo eletrico RT), hash
SHA-256 por folha, executivo bloqueado sem RT + ART/RRT assinando
cada folha, selo RT vazio. Norma citada por numero e assunto,
tabela licenciada nao embutida. Software e ferramenta; veredito e
do RT. Cleber e projetista.
"""
from __future__ import annotations

import copy
import hashlib
import math

from comum import SELO, guid, preco_com_fonte
import calculo
import calculo_rt as cr
import sistemas

AUS = "ausencia_declarada"
# item declarado -> (disciplina, rotulo, chave do requerido, unidade)
ITENS = {
    "diametro_comercial_ramal_mm": (
        "Hidraulica", "diametro comercial do ramal",
        "diametro_ramal_requerido_mm", "mm"),
    "diametro_comercial_esgoto_mm": (
        "Hidraulica", "diametro comercial do esgoto",
        "diametro_esgoto_requerido_mm", "mm"),
    "volume_comercial_reservatorio_l": (
        "Hidraulica", "volume comercial do reservatorio",
        "volume_reservatorio_requerido_l", "L"),
    "secao_comercial_circuito_mm2": (
        "Eletrica", "secao comercial do circuito",
        "secao_requerida_mm2", "mm2"),
    "protecao_circuito_a": (
        "Eletrica", "protecao do circuito (disjuntor)",
        "corrente_tomada_a", "A"),
}
CAMPOS = set(ITENS) | {"fonte"}
NORMAS = [
    "ABNT NBR 6118 (projeto de estruturas de concreto)",
    "ABNT NBR 6122 (projeto e execucao de fundacoes)",
    "ABNT NBR 5626 (sistemas prediais de agua fria e agua quente)",
    "ABNT NBR 8160 (sistemas prediais de esgoto sanitario)",
    "ABNT NBR 5410 (instalacoes eletricas de baixa tensao)",
    "ABNT NBR 6492 (representacao de projetos de arquitetura)",
]
AUSENCIAS = [
    "diametro comercial, material e fabricante do ramal e do "
    "esgoto (RT/fabricante)",
    "volume comercial e estrutura do reservatorio (RT/fabricante)",
    "secao comercial, protecao/disjuntor, quadro, aterramento e "
    "SPDA (RT/fabricante)",
    "vazao real, simultaneidade, pressao da rede, carga real e "
    "demanda medida (RT/concessionaria)",
    "ancoragem, emenda, estribos, bitola e cobrimento reais "
    "(rodadas 39-42, RT)",
    "combinacoes de acoes, coeficientes e limites de servico "
    "(RT, copia licenciada)",
    "assinatura do RT e ART/RRT em cada folha (sem isso o pacote "
    "segue anteprojeto, nao executivo)",
    "edicao vigente e tabelas das normas citadas (copia "
    "licenciada do RT)",
    "preco, tarifa e BDI com fonte e data (Saturno/RT)",
]
TRI_LEVE, TRI_RENDER = 220, 16000

# Indice R43: folhas da R42 + quadro geral e calculo HID/ELE RT.
FOLHAS_R43 = cr.FOLHAS_R42 + [
    ("CAL-01", "Calculo", "CAL-01-quadro-disciplinas-rt.svg",
     "declaracao comercial/real de cada disciplina do RT"),
    ("HID-03", "Hidraulica", "HID-03-calculo-hidraulico-rt.svg",
     "diametros e volume comerciais declarados do RT"),
    ("ELE-03", "Eletrica", "ELE-03-calculo-eletrico-rt.svg",
     "secao comercial e protecao declaradas do RT"),
]


def modelo_caso_disciplinas():
    """Federado da rodada 42 intacto, SEM declaracao comercial."""
    m = cr.modelo_caso_calculo_rt()
    m.declaracao_comercial_disciplinas_rt = {}
    inst = {"nome": "calculo-disciplinas-rt",
            "tipo": "calculo-disciplinas-rt",
            "guid": guid("calculo-disciplinas-rt"),
            "hospedeiro_guid": guid("calculo-rt-consolidado"),
            "triangulos_modelo_leve": TRI_LEVE,
            "triangulos_render": TRI_RENDER, "selo": SELO}
    m.instancias[inst["guid"]] = inst
    return m


def quadro_disciplinas(modelo):
    """Demanda do modelo por disciplina, sem espelho: cada linha
    com valor ja calculado nas rodadas anteriores, unidade, GUID
    do elemento no mesmo federado e folha de destino."""
    est = calculo.memoria(modelo)
    sis = sistemas.memoria(modelo)
    q42 = cr.quadro_demanda(modelo)
    re, rs = est["resultados"], sis["resultados"]
    ge, gs = est["guids"], sis["guids"]
    linhas = [
        ("Estrutural", "momento da viga", re["momento_viga_knm"],
         "kN.m", ge["viga-estrutura-cozinha"], "EST-01"),
        ("Estrutural", "momento da faixa de laje",
         re["momento_laje_knm_m"], "kN.m/m", ge["laje-cozinha"],
         "EST-01"),
        ("Estrutural", "normal de calculo do pilar",
         re["nd_pilar_kn"], "kN", ge["pilar-estrutura-cozinha"],
         "EST-01"),
        ("Estrutural", "pressao de contato da sapata",
         re["qk_sapata_kpa"], "kPa", ge["sapata-cozinha"],
         "EST-08"),
        ("Estrutural", "P1 escada, momento",
         q42["escada"]["momento_knm"], "kN.m",
         q42["escada"]["guid"], "EST-10"),
        ("Estrutural", "P2 rampa, momento",
         q42["rampa"]["momento_knm"], "kN.m",
         q42["rampa"]["guid"], "EST-10"),
        ("Estrutural", "P3 fundacao, reacao total",
         q42["fundacao"]["reacao_total_kn"], "kN",
         q42["fundacao"]["guid"], "EST-10"),
        ("Hidraulica", "diametro requerido do ramal",
         rs["diametro_ramal_requerido_mm"], "mm",
         gs["ponto-agua-pia"], "HID-03"),
        ("Hidraulica", "pressao residual no ponto",
         rs["pressao_residual_mca"], "mca", gs["ponto-agua-pia"],
         "HID-03"),
        ("Hidraulica", "diametro requerido do esgoto",
         rs["diametro_esgoto_requerido_mm"], "mm",
         gs["ponto-agua-pia"], "HID-03"),
        ("Hidraulica", "volume requerido do reservatorio",
         rs["volume_reservatorio_requerido_l"], "L",
         gs["ponto-agua-pia"], "HID-03"),
        ("Eletrica", "corrente de projeto da tomada",
         rs["corrente_tomada_a"], "A", gs["tomada-cozinha"],
         "ELE-03"),
        ("Eletrica", "secao requerida do circuito",
         rs["secao_requerida_mm2"], "mm2", gs["tomada-cozinha"],
         "ELE-03"),
        ("Eletrica", "queda de tensao na secao requerida",
         rs["queda_tensao_v"], "V", gs["tomada-cozinha"],
         "ELE-03"),
        ("Arquitetura", "fachada frontal, area",
         q42["fachada_frontal_m2"], "m2", q42["guid_parede"],
         "ARQ-01"),
        ("Arquitetura", "fachadas, area total",
         q42["fachada_total_m2"], "m2", q42["guid_parede"],
         "ARQ-01"),
    ]
    return {"linhas": [
                {"disciplina": d, "item": i, "valor": v,
                 "unidade": u, "guid": g, "folha": f}
                for d, i, v, u, g, f in linhas],
            "total_linhas": len(linhas),
            "disciplinas": sorted({d for d, *_ in linhas}),
            "selo": SELO}


def _requeridos(modelo):
    rs = sistemas.memoria(modelo)["resultados"]
    return {item: rs[chave]
            for item, (_d, _r, chave, _u) in ITENS.items()}


def _validar(declaracao):
    if not isinstance(declaracao, dict) or not declaracao:
        raise ValueError("declaracao comercial do RT deve ser "
                         "objeto nao vazio: recusado sem clamp")
    desconhecidos = set(declaracao) - CAMPOS
    if desconhecidos:
        raise ValueError(
            f"campo fora do escopo {sorted(desconhecidos)}: "
            "recusado sem clamp")
    if not str(declaracao.get("fonte") or "").strip():
        raise ValueError("fonte vazia ou ausente: recusado "
                         "sem clamp")
    itens = [k for k in declaracao if k != "fonte"]
    if not itens:
        raise ValueError("declaracao sem item comercial: "
                         "recusado sem clamp")
    for item in itens:
        valor = declaracao[item]
        if isinstance(valor, bool) or not isinstance(
                valor, (int, float)) \
                or not math.isfinite(valor):
            raise ValueError(f"{item} nao numerico: recusado "
                             "sem clamp")
        if valor <= 0:
            raise ValueError(f"{item} nao positivo: recusado "
                             "sem clamp")


def declarar_comercial_rt(modelo, declaracao):
    """Registra a declaracao do RT sem clamp: invalida nao altera
    a declaracao anterior nem o modelo. Declaracao parcial vale."""
    _validar(declaracao)
    modelo.declaracao_comercial_disciplinas_rt = \
        copy.deepcopy(declaracao)
    return memoria(modelo)


def comercial_declarado(modelo):
    """Por item: sem declaracao, ausencia com requerido pronto;
    com declaracao, so a diferenca aritmetica declarado menos
    requerido continuo, sem suficiencia nem veredito."""
    decl = getattr(modelo,
                   "declaracao_comercial_disciplinas_rt",
                   {}) or {}
    req = _requeridos(modelo)
    saida = {}
    for item, (disc, rotulo, _chave, unidade) in ITENS.items():
        if item not in decl:
            saida[item] = {
                "disciplina": disc, "rotulo": rotulo,
                "requerido": req[item], "unidade": unidade,
                "estado": AUS,
                "falta": rotulo + " declarado do RT com fonte"}
            continue
        saida[item] = {
            "disciplina": disc, "rotulo": rotulo,
            "requerido": req[item], "declarado": decl[item],
            "unidade": unidade, "estado": "declarado_rt",
            "diferenca_aritmetica": round(
                decl[item] - req[item], 6),
            "fonte": decl["fonte"], "veredito": AUS}
    return saida


def declaracao_exemplo_ficticia():
    """Exemplo FICTICIO so para conferir a aritmetica; nao aplicado
    ao modelo, nao e tabela de norma nem recomendacao comercial."""
    return {"diametro_comercial_ramal_mm": 25.0,
            "volume_comercial_reservatorio_l": 1500.0,
            "secao_comercial_circuito_mm2": 4.0,
            "fonte": "declaracao ficticia do exemplo, so para "
                     "conferir a aritmetica; nao e tabela de norma"}


def memoria_exemplo_ficticio(modelo):
    clone = copy.deepcopy(modelo)
    declarar_comercial_rt(clone, declaracao_exemplo_ficticia())
    det = comercial_declarado(clone)
    return {"exemplo": "ficticio: ramal 25,00 - 17,84 = 7,16 mm; "
                       "reservatorio 1500 - 1200 = 300 L; secao "
                       "4,00 - 2,763 = 1,237 mm2 (diferenca "
                       "aritmetica, sem veredito)",
            "passos": [
                {"passo": "diferenca do ramal",
                 "formula": "declarado - requerido continuo",
                 "substituicao": "25,00 - 17,84",
                 "valor": det["diametro_comercial_ramal_mm"]
                 ["diferenca_aritmetica"], "unidade": "mm"},
                {"passo": "diferenca do reservatorio",
                 "formula": "declarado - requerido continuo",
                 "substituicao": "1500 - 1200",
                 "valor": det["volume_comercial_reservatorio_l"]
                 ["diferenca_aritmetica"], "unidade": "L"},
                {"passo": "diferenca da secao",
                 "formula": "declarado - requerido continuo",
                 "substituicao": "4,00 - 2,763",
                 "valor": det["secao_comercial_circuito_mm2"]
                 ["diferenca_aritmetica"], "unidade": "mm2"}],
            "aplicado_ao_modelo": False, "selo": SELO}


def indice_r43(modelo, conteudos=None):
    """Indice R43: 20 folhas, hash SHA-256 de cada SVG quando o
    conteudo e passado, pendencia do RT por folha e bloqueio
    executivo sem assinatura/ART-RRT nomeado."""
    conteudos = conteudos or {}
    folhas = []
    for codigo, disciplina, arquivo, pendencia in FOLHAS_R43:
        svg = conteudos.get(arquivo)
        folhas.append({
            "folha": codigo, "disciplina": disciplina,
            "arquivo": f"pranchas/{arquivo}",
            "escala_declarada": "1:20",
            "revisao_pacote": "R43",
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
    quadro = quadro_disciplinas(modelo)
    pares = [
        ("disciplinas-calculo-rt", nomes["calculo-disciplinas-rt"],
         nomes["calculo-rt-consolidado"]),
        ("disciplinas-executivas", nomes["calculo-disciplinas-rt"],
         nomes["pranchas-executivas-rt"]),
    ]
    for linha in quadro["linhas"]:
        pares.append((f"linha-{linha['folha']}-{linha['item']}",
                      nomes["calculo-disciplinas-rt"],
                      linha["guid"]))
    guids_modelo = set(nomes.values()) | set(modelo.paredes)
    return [{"par": nome, "guid_a": a, "guid_b": b,
             "no_modelo": a in guids_modelo and b in guids_modelo}
            for nome, a, b in pares]


def vista_orcamento(modelo):
    det = comercial_declarado(modelo)
    declarados = [d for d in det.values()
                  if d["estado"] == "declarado_rt"]
    return {"itens_declarados": len(declarados),
            "itens_total": len(det),
            "preco": preco_com_fonte(), "selo": SELO}


def memoria(modelo):
    nomes = {i["nome"]: i["guid"]
             for i in modelo.instancias.values()}
    decl = getattr(modelo,
                   "declaracao_comercial_disciplinas_rt",
                   {}) or {}
    return {
        "projeto_tipo": "casa unifamiliar ficticia, lote-base "
                        "10x20 m em Lavras, mesmo federado um GUID",
        "guids": {
            "calculo-rt-consolidado":
                nomes["calculo-rt-consolidado"],
            "pranchas-executivas-rt":
                nomes["pranchas-executivas-rt"],
            "calculo-disciplinas-rt":
                nomes["calculo-disciplinas-rt"]},
        "quadro_disciplinas": quadro_disciplinas(modelo),
        "comercial_declarado": comercial_declarado(modelo),
        "declarado": bool(decl),
        "indice_r43": indice_r43(modelo),
        "normas_citadas": NORMAS,
        "triangulos_modelo_leve": TRI_LEVE,
        "triangulos_render": TRI_RENDER,
        "ausencias_declaradas": AUSENCIAS,
        "veredito": AUS + ": executivo so com RT habilitado + "
                    "ART/RRT assinando cada folha",
        "selo": SELO}
