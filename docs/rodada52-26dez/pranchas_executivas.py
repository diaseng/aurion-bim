#!/usr/bin/env python3
"""Pranchas executivas-ready (rodada 41): fachadas + detalhes de
dobra + indice de compatibilizacao, no mesmo federado um GUID
(lote-base Lavras 10x20).

Fila do roadmap: pranchas executivas (detalhes de dobra/fachadas)
antes de IFC em viewer real e SINAPI mensal. "Executiva-ready" nao
e executivo: o pacote sai anteprojeto, com indice das 16 folhas,
hash de cada SVG, GUIDs do mesmo modelo e pendencia do RT nomeada
folha a folha; executivo so com RT habilitado + ART/RRT assinando.

Fachada deriva do modelo, sem espelho: largura e altura vem da
parede ancorada nos niveis (mover o nivel propaga, mesmo GUID);
abertura, revestimento, esquadria real e cota de soleira sao
ausencia declarada do projeto/RT. Dobra/gancho/raio/angulo nao sao
inventados nem vem de tabela: declaracao do RT com fonte, posicao
a posicao (P1 escada, P2 rampa, P3 fundacao); sem declaracao,
ausencia declarada; com declaracao, so a soma conferivel a mao do
declarado (desenvolvido = reto + dobra + gancho declarados), sem
formula normativa nem veredito. Recusa sem clamp. Exemplo ficticio
separado, nao aplicado ao modelo nem a folha. Norma citada por
numero e assunto, tabela licenciada nao embutida. Software e
ferramenta; veredito e do RT. Cleber e projetista.
"""
from __future__ import annotations

import copy
import hashlib
import math

from comum import SELO, guid, preco_com_fonte
import armadura as ar
import fundacao_solo as fs

AUS = "ausencia_declarada"
POSICOES = ar.POSICOES  # escada P1, rampa P2, fundacao P3
CAMPOS_DOBRA = {"tipo_dobra", "angulo_graus", "raio_interno_mm",
                "comprimento_reto_m", "comprimento_dobra_m",
                "comprimento_gancho_m", "fonte"}
OBRIGATORIOS_DOBRA = ("tipo_dobra", "angulo_graus",
                      "raio_interno_mm", "comprimento_reto_m",
                      "comprimento_dobra_m", "fonte")
NORMAS = [
    "ABNT NBR 6492 (representacao de projetos de arquitetura)",
    "ABNT NBR 6118 (projeto de estruturas de concreto)",
    "ABNT NBR 7480 (aco destinado a armaduras de concreto)",
    "ABNT NBR 6122 (projeto e execucao de fundacoes)",
    "ABNT NBR 15575 (edificacoes habitacionais, conforme aplicavel)",
]
AUSENCIAS = [
    "aberturas, esquadrias reais, revestimento e soleira das "
    "fachadas (projeto/RT com fonte)",
    "tipo de dobra, angulo, raio interno, gancho e ancoragem "
    "reais por posicao (declaracao do RT com fonte)",
    "bitola, quantidade e cobrimento reais (rodada 39, RT)",
    "tipo, dimensoes e tensao admissivel da fundacao com "
    "sondagem (rodada 40, RT/geotecnia)",
    "assinatura do RT e ART/RRT em cada folha (sem isso o pacote "
    "segue anteprojeto, nao executivo)",
    "edicao vigente e tabelas das normas citadas (copia "
    "licenciada do RT)",
    "preco e BDI com fonte e data (Saturno/RT)",
]
TRI_LEVE, TRI_RENDER = 200, 14000

# Folhas anteriores (rodadas 33-40) + novas da rodada 41.
FOLHAS = [
    ("EST-01", "Estrutural", "EST-01-estrutural.svg",
     "limites e solo do RT"),
    ("EST-02", "Estrutural", "EST-02-corte-estrutural.svg",
     "limites e solo do RT"),
    ("HID-01", "Hidraulica", "HID-01-hidraulico.svg",
     "diametro real e pressao do RT"),
    ("HID-02", "Hidraulica", "HID-02-hidraulico-dimensionado.svg",
     "diametro real e pressao do RT"),
    ("ELE-01", "Eletrica", "ELE-01-eletrico.svg",
     "circuito, quadro e protecao do RT"),
    ("ELE-02", "Eletrica", "ELE-02-eletrico-dimensionado.svg",
     "circuito, quadro e protecao do RT"),
    ("EST-03", "Estrutural", "EST-03-vento-fachada.svg",
     "velocidade do local do RT"),
    ("MAR-01", "Marcenaria", "MAR-01-torre-quente.svg",
     "aparelho e manual reais"),
    ("EST-04", "Estrutural", "EST-04-contraventamento.svg",
     "ligacoes e flambagem do RT"),
    ("MAR-02", "Marcenaria", "MAR-02-cozinha-sala-inteira.svg",
     "vao de 700 mm e medida de campo"),
    ("EST-05", "Estrutural",
     "EST-05-carga-cobertura-escada-rampa.svg",
     "combinacoes e deslocamento admissivel do RT"),
    ("EST-06", "Estrutural", "EST-06-secoes-rt-declarado.svg",
     "secao, material e resistencia declarados do RT"),
    ("EST-07", "Estrutural", "EST-07-armadura-rt-declarado.svg",
     "bitola, quantidade e cobrimento declarados do RT"),
    ("EST-08", "Estrutural",
     "EST-08-fundacao-solo-rt-declarado.svg",
     "tipo, dimensoes e sondagem do RT/geotecnia"),
    ("ARQ-01", "Arquitetura", "ARQ-01-fachadas.svg",
     "aberturas, revestimento e soleira do projeto/RT"),
    ("EST-09", "Estrutural", "EST-09-detalhes-dobra-rt.svg",
     "dobra, raio, gancho e ancoragem declarados do RT"),
]


def modelo_caso_executivas():
    """Federado da rodada 40 intacto, SEM declaracao de dobra."""
    m = fs.modelo_caso_fundacao_solo()
    m.declaracao_dobra_rt = {}
    inst = {"nome": "pranchas-executivas-rt",
            "tipo": "pranchas-executivas-rt",
            "guid": guid("pranchas-executivas-rt"),
            "hospedeiro_guid": guid("fundacao-solo-rt"),
            "triangulos_modelo_leve": TRI_LEVE,
            "triangulos_render": TRI_RENDER, "selo": SELO}
    m.instancias[inst["guid"]] = inst
    return m


def fachadas(modelo):
    """Elevacoes derivadas da parede ancorada: largura, altura dos
    niveis e area; lateral usa a profundidade do ambiente do
    projeto-tipo (2,40 m). Abertura/revestimento: ausencia."""
    parede = next(iter(modelo.paredes.values()))
    altura = parede["altura_m"]
    frontal = {"largura_m": parede["comprimento_m"],
               "altura_m": altura,
               "area_m2": round(parede["comprimento_m"] * altura, 3)}
    lateral = {"largura_m": 2.4, "altura_m": altura,
               "area_m2": round(2.4 * altura, 3)}
    return {"guid_parede": parede["guid"],
            "nivel_base": parede["nivel_base"],
            "nivel_topo": parede["nivel_topo"],
            "cota_base_m": modelo.niveis[parede["nivel_base"]],
            "cota_topo_m": modelo.niveis[parede["nivel_topo"]],
            "frontal": frontal, "lateral": lateral,
            "area_total_m2": round(frontal["area_m2"]
                                   + lateral["area_m2"], 3),
            "aberturas": AUS, "revestimento": AUS,
            "soleira": AUS, "selo": SELO}


def _validar_dobra(declaracao):
    if not isinstance(declaracao, dict):
        raise ValueError("declaracao de dobra do RT deve ser objeto "
                         "por elemento: recusado sem clamp")
    for elemento, campos in declaracao.items():
        if elemento not in POSICOES:
            raise ValueError(
                f"elemento fora do escopo: {elemento!r} "
                f"(validos: {list(POSICOES)}): recusado sem clamp")
        if not isinstance(campos, dict):
            raise ValueError(f"{elemento}: campos devem ser objeto: "
                             "recusado sem clamp")
        desconhecidos = set(campos) - CAMPOS_DOBRA
        if desconhecidos:
            raise ValueError(
                f"{elemento}: campo fora do escopo "
                f"{sorted(desconhecidos)}: recusado sem clamp")
        faltam = [c for c in OBRIGATORIOS_DOBRA
                  if campos.get(c) in (None, "")]
        if faltam:
            raise ValueError(
                f"{elemento}: declaracao incompleta, falta "
                f"{faltam}: recusado sem clamp")
        if not str(campos["tipo_dobra"]).strip():
            raise ValueError(f"{elemento}: tipo_dobra vazio: "
                             "recusado sem clamp")
        if not str(campos["fonte"]).strip():
            raise ValueError(f"{elemento}: fonte vazia: "
                             "recusado sem clamp")
        for campo in ("angulo_graus", "raio_interno_mm",
                      "comprimento_reto_m", "comprimento_dobra_m",
                      "comprimento_gancho_m"):
            valor = campos.get(campo)
            if valor is None:
                continue
            if isinstance(valor, bool) or not isinstance(
                    valor, (int, float)) or not math.isfinite(valor):
                raise ValueError(
                    f"{elemento}.{campo} nao numerico: "
                    "recusado sem clamp")
            if valor <= 0:
                raise ValueError(
                    f"{elemento}.{campo} nao positivo: "
                    "recusado sem clamp")
        if campos["angulo_graus"] > 180:
            raise ValueError(
                f"{elemento}.angulo_graus acima de 180: "
                "recusado sem clamp")


def declarar_dobra_rt(modelo, declaracao):
    """Registra a declaracao do RT sem clamp: invalida nao altera
    a declaracao anterior nem o modelo."""
    _validar_dobra(declaracao)
    modelo.declaracao_dobra_rt = copy.deepcopy(declaracao)
    return memoria(modelo)


def detalhes_dobra(modelo):
    """Por posicao: sem declaracao, ausencia com demanda pronta;
    com declaracao, desenvolvido = reto + dobra + gancho
    declarados (soma a mao, sem formula normativa/veredito)."""
    decl = getattr(modelo, "declaracao_dobra_rt", {}) or {}
    saida = {}
    for elemento, posicao in POSICOES.items():
        campos = decl.get(elemento)
        if not campos:
            saida[elemento] = {"posicao": posicao, "estado": AUS,
                               "falta": "dobra, angulo, raio e "
                                        "gancho declarados do RT "
                                        "com fonte"}
            continue
        gancho = campos.get("comprimento_gancho_m", 0.0)
        desenvolvido = (campos["comprimento_reto_m"]
                        + campos["comprimento_dobra_m"] + gancho)
        saida[elemento] = {
            "posicao": posicao, "estado": "declarado_rt",
            "tipo_dobra": campos["tipo_dobra"],
            "angulo_graus": campos["angulo_graus"],
            "raio_interno_mm": campos["raio_interno_mm"],
            "comprimento_reto_m": campos["comprimento_reto_m"],
            "comprimento_dobra_m": campos["comprimento_dobra_m"],
            "comprimento_gancho_m": gancho,
            "comprimento_desenvolvido_m": round(desenvolvido, 6),
            "fonte": campos["fonte"], "veredito": AUS}
    return saida


def declaracao_exemplo_ficticia():
    """Exemplo FICTICIO so para conferir a soma; nao aplicado ao
    modelo, nao e tabela de norma nem recomendacao de dobra."""
    fonte = ("declaracao ficticia do exemplo, so para conferir "
             "a aritmetica; nao e tabela de norma")
    return {"escada": {"tipo_dobra": "ficticia do exemplo",
                       "angulo_graus": 90.0,
                       "raio_interno_mm": 40.0,
                       "comprimento_reto_m": 4.20,
                       "comprimento_dobra_m": 0.30,
                       "comprimento_gancho_m": 0.20,
                       "fonte": fonte}}


def memoria_exemplo_ficticio(modelo):
    clone = copy.deepcopy(modelo)
    declarar_dobra_rt(clone, declaracao_exemplo_ficticia())
    det = detalhes_dobra(clone)["escada"]
    return {"exemplo": "P1 ficticia: reto 4,20 + dobra 0,30 + "
                       "gancho 0,20 = desenvolvido 4,70 m; "
                       "angulo 90 graus e raio 40 mm ficticios",
            "passos": [{"passo": "comprimento desenvolvido",
                        "formula": "reto + dobra + gancho "
                                   "(declarados)",
                        "substituicao": "4,20 + 0,30 + 0,20",
                        "valor": det["comprimento_desenvolvido_m"],
                        "unidade": "m"}],
            "aplicado_ao_modelo": False, "selo": SELO}


def indice(modelo, conteudos=None):
    """Indice executivo-ready: 16 folhas, hash SHA-256 de cada SVG
    quando o conteudo e passado, pendencia do RT por folha e
    bloqueio executivo sem assinatura/ART-RRT nomeado."""
    conteudos = conteudos or {}
    folhas = []
    for codigo, disciplina, arquivo, pendencia in FOLHAS:
        svg = conteudos.get(arquivo)
        folhas.append({
            "folha": codigo, "disciplina": disciplina,
            "arquivo": f"pranchas/{arquivo}",
            "escala_declarada": "1:20",
            "revisao_pacote": "R41",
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
    parede = next(iter(modelo.paredes.values()))
    pares = [
        ("fachada-parede", parede["guid"], parede["guid"]),
        ("dobra-armadura", nomes["pranchas-executivas-rt"],
         nomes["armadura-detalhamento-rt"]),
        ("indice-fundacao-solo", nomes["pranchas-executivas-rt"],
         nomes["fundacao-solo-rt"]),
        ("fachada-janela", parede["guid"], nomes["janela-cozinha"]),
        ("fachada-porta", parede["guid"], nomes["porta-cozinha"]),
        ("dobra-escada", nomes["pranchas-executivas-rt"],
         nomes["escada-interna-casa"]),
    ]
    guids_modelo = set(nomes.values()) | set(modelo.paredes)
    return [{"par": nome, "guid_a": a, "guid_b": b,
             "no_modelo": a in guids_modelo and b in guids_modelo}
            for nome, a, b in pares]


def vista_orcamento(modelo):
    det = detalhes_dobra(modelo)
    declarados = [d for d in det.values()
                  if d["estado"] == "declarado_rt"]
    total = (round(sum(d["comprimento_desenvolvido_m"]
                       for d in declarados), 6)
             if declarados else None)
    return {"comprimento_desenvolvido_total_m": total,
            "posicoes_declaradas": len(declarados),
            "preco": preco_com_fonte(), "selo": SELO}


def memoria(modelo):
    nomes = {i["nome"]: i["guid"]
             for i in modelo.instancias.values()}
    parede = next(iter(modelo.paredes.values()))
    decl = getattr(modelo, "declaracao_dobra_rt", {}) or {}
    return {
        "projeto_tipo": "casa unifamiliar ficticia, lote-base "
                        "10x20 m em Lavras, mesmo federado um GUID",
        "guids": {"parede-cozinha": parede["guid"],
                  "janela-cozinha": nomes["janela-cozinha"],
                  "porta-cozinha": nomes["porta-cozinha"],
                  "armadura-detalhamento-rt":
                      nomes["armadura-detalhamento-rt"],
                  "fundacao-solo-rt": nomes["fundacao-solo-rt"],
                  "pranchas-executivas-rt":
                      nomes["pranchas-executivas-rt"]},
        "fachadas": fachadas(modelo),
        "detalhes_dobra": detalhes_dobra(modelo),
        "declarado": bool(decl),
        "indice": indice(modelo),
        "normas_citadas": NORMAS,
        "triangulos_modelo_leve": TRI_LEVE,
        "triangulos_render": TRI_RENDER,
        "ausencias_declaradas": AUSENCIAS,
        "veredito": AUS + ": executivo so com RT "
                    "habilitado + ART/RRT assinando cada folha",
        "selo": SELO}
