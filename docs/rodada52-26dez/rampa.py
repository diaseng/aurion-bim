#!/usr/bin/env python3
"""Rampa de acesso/acessibilidade no federado um GUID (rodada 32).

Proximo logico apos a escada (rodada 31): a rampa reta de acesso
ao terreo, hospedada na mesma parede ancorada terreo->cobertura,
sem espelho. Partida em cota declarada do caso ficticio abaixo do
terreo e chegada no nivel terreo: mover o terreo propaga desnivel,
lances, patamares e desenvolvimento com os mesmos GUIDs; mover a
cobertura propaga parede/laje/escada e nao altera o desnivel da
rampa (chegada no terreo), tambem sem trocar GUID.

Conta a mao da medida declarada do caso ficticio, nao projeto de
rampa: partida -0,60 m, chegada terreo 0,00 m, desnivel 0,60 m;
inclinacao declarada 0,08 (8%, premissa do caso para conferir a
aritmetica, nao limite nem recomendacao de norma), largura
declarada 1,20 m, subida alvo por lance declarada 0,30 m e
comprimento de patamar declarado 1,20 m. Deriva: projecao dos
lances 0,60 / 0,08 = 7,50 m; lances teto(0,60 / 0,30) = 2, cada
um com projecao 3,75 m; patamar intermediario 1 x 1,20 m;
desenvolvimento horizontal 7,50 + 1,20 = 8,70 m; area de
projecao 8,70 x 1,20 = 10,44 m2; comprimento inclinado dos
lances raiz(7,50^2 + 0,60^2) = 7,524 m; corrimao/guarda em
2 lados declarados: 2 x (7,524 + 1,20) = 17,448 m cada.
Conformidade de inclinacao/largura/patamar, corrimao e guarda
(altura, continuidade, resistencia), piso tatil (posicao e
padrao), carga e dimensionamento, material/estrutura, rota
acessivel completa, posicao/recuos com certidao sao ausencia
declarada campo RT. Norma citada por numero e assunto, sem
tabela embutida. Preco so com fonte e data; total/BDI ausentes,
nunca zero. Proxy da viewport x render separados. Selo
anteprojeto: software e ferramenta, veredito e do RT com ART/RRT.
"""
from __future__ import annotations

import math

from comum import SELO, guid, preco_com_fonte
import disciplinas
import escada
import familias

AUS = "ausencia_declarada"
ESCOPO = {"rampa-acesso-reta", "rampa-acesso-l", "rampa-acesso-u",
          "patamar-rampa", "corrimao-rampa", "guarda-corpo-rampa",
          "piso-tatil-alerta", "piso-tatil-direcional"}
NOMES = ("rampa-acesso-casa", "patamar-rampa-casa",
         "corrimao-rampa-casa", "guarda-corpo-rampa-casa",
         "piso-tatil-rampa-casa")
# lote-base da regua de Lavras (dimensoes, nao posicao no lote)
LOTE_FRENTE_M, LOTE_FUNDO_M = 10.0, 20.0
EPS = 1e-9


def _inst(modelo, nome):
    return modelo.instancias[guid(nome)]


def _derivar(desnivel, inclinacao, largura, subida_lance, patamar):
    """Aritmetica declarada; recusa sem clamp fora do lote-base."""
    if desnivel <= 0:
        raise ValueError(
            f"desnivel de {desnivel:.2f} m nao forma rampa de "
            "acesso: recusado sem clamp, cotas sao decisao do RT")
    if inclinacao >= 1:
        raise ValueError(
            f"inclinacao declarada de {inclinacao:.3f} nao forma "
            "lance de rampa: recusado sem clamp, geometria e "
            "decisao do RT")
    projecao_lances = desnivel / inclinacao
    lances = math.ceil(desnivel / subida_lance - EPS)
    patamares = lances - 1
    desenvolvimento = projecao_lances + patamares * patamar
    if desenvolvimento > LOTE_FUNDO_M + EPS:
        raise ValueError(
            f"desenvolvimento de {desenvolvimento:.2f} m maior "
            f"que o fundo do lote-base ({LOTE_FUNDO_M:.2f} m): "
            "recusado sem clamp, posicao e traçado sao decisao "
            "do RT")
    if largura > LOTE_FRENTE_M + EPS:
        raise ValueError(
            f"largura de {largura:.2f} m maior que a frente do "
            f"lote-base ({LOTE_FRENTE_M:.2f} m): recusado sem "
            "clamp, posicao e traçado sao decisao do RT")
    inclinado = math.hypot(projecao_lances, desnivel)
    return {"projecao_lances_m": round(projecao_lances, 3),
            "lances": lances,
            "projecao_por_lance_m": round(projecao_lances / lances, 3),
            "subida_por_lance_m": round(desnivel / lances, 4),
            "patamares_intermediarios": patamares,
            "desenvolvimento_horizontal_m": round(desenvolvimento, 3),
            "area_projecao_m2": round(desenvolvimento * largura, 3),
            "comprimento_inclinado_m": round(inclinado, 3),
            "corrimao_guarda_total_m": round(
                2 * (inclinado + patamares * patamar), 3)}


def modelo_caso_rampa():
    """Federado da rodada 31 + rampa de acesso posicionada.

    Declarado do caso ficticio: partida -0,60 m, chegada no
    terreo, inclinacao 0,08, largura 1,20 m, subida alvo por
    lance 0,30 m, patamar 1,20 m. Posiciona e deriva; nao afirma
    conformidade, carga nem material."""
    m = escada.modelo_caso_escada()
    parede = disciplinas._parede(m)
    m.inserir_familia(
        "rampa-acesso-reta", "rampa-acesso-casa",
        parametros={"cota_partida_declarada_m": -0.60,
                    "inclinacao_declarada": 0.08,
                    "largura_declarada_m": 1.20,
                    "subida_alvo_lance_declarada_m": 0.30,
                    "comprimento_patamar_declarado_m": 1.20},
        nivel="terreo", hospedeiro_guid=parede["guid"])
    for tipo, nome in (("patamar-rampa", "patamar-rampa-casa"),
                       ("corrimao-rampa", "corrimao-rampa-casa"),
                       ("guarda-corpo-rampa",
                        "guarda-corpo-rampa-casa"),
                       ("piso-tatil-direcional",
                        "piso-tatil-rampa-casa")):
        m.inserir_familia(tipo, nome, parametros={}, nivel="terreo",
                          hospedeiro_guid=parede["guid"])
    sincronizar_rampa(m)
    return m


def sincronizar_rampa(modelo):
    """Nivel/medida mudou: geometria deriva da medida declarada,
    mesmo GUID. Sem clamp: rampa que nao cabe no lote-base acusa
    na recusa, nao encolhe inclinacao, largura nem patamar."""
    parede = disciplinas._parede(modelo)
    r = _inst(modelo, "rampa-acesso-casa")["parametros"]
    chegada = modelo.niveis["terreo"]
    desnivel = chegada - r["cota_partida_declarada_m"]
    d = _derivar(desnivel, r["inclinacao_declarada"],
                 r["largura_declarada_m"],
                 r["subida_alvo_lance_declarada_m"],
                 r["comprimento_patamar_declarado_m"])
    r.update({"desnivel_m": round(desnivel, 3),
              "cota_chegada_m": chegada, **d})
    _inst(modelo, "patamar-rampa-casa")["parametros"].update({
        "unidades": d["patamares_intermediarios"],
        "comprimento_declarado_m":
            r["comprimento_patamar_declarado_m"]})
    for nome in ("corrimao-rampa-casa", "guarda-corpo-rampa-casa"):
        _inst(modelo, nome)["parametros"].update({
            "comprimento_total_derivado_m":
                d["corrimao_guarda_total_m"],
            "lados_declarados": 2})
    _inst(modelo, "piso-tatil-rampa-casa")["parametros"].update({
        "comprimento_derivado_m":
            d["desenvolvimento_horizontal_m"]})
    return {"parede_guid": parede["guid"],
            "altura_parede_m": parede["altura_m"],
            "desnivel_m": r["desnivel_m"],
            "lances": d["lances"],
            "patamares_intermediarios":
                d["patamares_intermediarios"],
            "projecao_lances_m": d["projecao_lances_m"],
            "desenvolvimento_horizontal_m":
                d["desenvolvimento_horizontal_m"],
            "area_projecao_m2": d["area_projecao_m2"],
            "cabe_no_lote_base": (
                r["largura_declarada_m"] <= LOTE_FRENTE_M
                and d["desenvolvimento_horizontal_m"]
                <= LOTE_FUNDO_M),
            "selo": SELO}


def mover_nivel_rampa(modelo, nome, nova_cota_m):
    """Arquitetura escreve de volta: nivel -> parede -> laje,
    escada e rampa, GUIDs estaveis. Mover o terreo recalcula o
    desnivel da rampa; mover a cobertura nao o altera."""
    r = escada.mover_nivel_escada(modelo, nome, nova_cota_m)
    r["rampa"] = sincronizar_rampa(modelo)
    return r


def _validar(modelo, partida, inclinacao, largura, subida, patamar):
    for campo, valor in (("inclinacao", inclinacao),
                         ("largura_m", largura),
                         ("subida_alvo_lance_m", subida),
                         ("comprimento_patamar_m", patamar)):
        if valor is None or valor <= 0:
            raise ValueError(
                f"{campo} da rampa deve ser positivo, "
                f"recebido {valor!r}")
    desnivel = modelo.niveis["terreo"] - partida
    _derivar(desnivel, inclinacao, largura, subida, patamar)


def editar_rampa(modelo, cota_partida_m=None, inclinacao=None,
                 largura_m=None, subida_alvo_lance_m=None,
                 comprimento_patamar_m=None):
    """Nova medida declarada mantem GUID e recalcula lances,
    patamares, desenvolvimento e area juntos. Medida nao
    positiva, desnivel que nao forma rampa ou desenvolvimento
    fora do lote-base e recusado, nunca clampado; o modelo nao
    muda na recusa. Conformidade e campo do RT."""
    par = _inst(modelo, "rampa-acesso-casa")["parametros"]
    cand = {
        "cota_partida_declarada_m": (
            cota_partida_m if cota_partida_m is not None
            else par["cota_partida_declarada_m"]),
        "inclinacao_declarada": (
            inclinacao if inclinacao is not None
            else par["inclinacao_declarada"]),
        "largura_declarada_m": (
            largura_m if largura_m is not None
            else par["largura_declarada_m"]),
        "subida_alvo_lance_declarada_m": (
            subida_alvo_lance_m if subida_alvo_lance_m is not None
            else par["subida_alvo_lance_declarada_m"]),
        "comprimento_patamar_declarado_m": (
            comprimento_patamar_m
            if comprimento_patamar_m is not None
            else par["comprimento_patamar_declarado_m"])}
    _validar(modelo, cand["cota_partida_declarada_m"],
             cand["inclinacao_declarada"],
             cand["largura_declarada_m"],
             cand["subida_alvo_lance_declarada_m"],
             cand["comprimento_patamar_declarado_m"])
    par.update(cand)
    sincronizar_rampa(modelo)
    return vista_rampa(modelo)


def adicionar_rampa(modelo, tipo, nome_instancia, parametros=None):
    """Rampa escreve de volta no mesmo modelo; tipo fora do
    escopo e recusado (L/U/alerta do catalogo entram por aqui,
    sem conformidade afirmada)."""
    if tipo not in ESCOPO:
        raise ValueError(f"rampa fora do escopo: {tipo}")
    parede = disciplinas._parede(modelo)
    return modelo.inserir_familia(
        tipo, nome_instancia, parametros=parametros or {},
        nivel="terreo", hospedeiro_guid=parede["guid"])


def vista_rampa(modelo):
    parede = disciplinas._parede(modelo)
    sinc = sincronizar_rampa(modelo)
    itens = []
    for nome in NOMES:
        i = _inst(modelo, nome)
        itens.append({"nome": i["nome"], "tipo": i["tipo"],
                      "guid": i["guid"],
                      "hospedeiro_guid": i["hospedeiro_guid"],
                      "nivel": i["nivel"],
                      "parametros": dict(i["parametros"]),
                      "triangulos_modelo_leve":
                          i["triangulos_modelo_leve"],
                      "triangulos_render": i["triangulos_render"]})
    cena = familias.orcamento_cena([_inst(modelo, n) for n in NOMES])
    return {"aba": "rampa", "modulo": "Vesta — rampa de acesso",
            "parede_guid": parede["guid"],
            "altura_parede_m": parede["altura_m"],
            "desnivel_m": sinc["desnivel_m"],
            "lances": sinc["lances"],
            "patamares_intermediarios":
                sinc["patamares_intermediarios"],
            "projecao_lances_m": sinc["projecao_lances_m"],
            "desenvolvimento_horizontal_m":
                sinc["desenvolvimento_horizontal_m"],
            "area_projecao_m2": sinc["area_projecao_m2"],
            "cabe_no_lote_base": sinc["cabe_no_lote_base"],
            "itens": itens,
            "conformidade_inclinacao_largura_patamar": AUS,
            "corrimao_guarda_altura_resistencia": AUS,
            "piso_tatil_posicao_padrao": AUS,
            "carga_dimensionamento_estrutura": AUS,
            "material_rampa": AUS,
            "rota_acessivel_completa": AUS,
            "posicao_recuos_certidao": AUS,
            "normas_citadas": [
                "ABNT NBR 9050 — acessibilidade a edificacoes, "
                "mobiliario, espacos e equipamentos urbanos "
                "(numero e assunto; limite do RT)",
                "ABNT NBR 16537 — acessibilidade, sinalizacao "
                "tátil no piso (numero e assunto; padrao do RT)",
                "ABNT NBR 15575 — desempenho de edificacoes "
                "habitacionais (numero e assunto; limite do RT)",
                "ABNT NBR 6120 — acoes para o calculo de "
                "estruturas de edificacoes (numero e assunto; "
                "carga do RT)",
                "ABNT NBR 6118 — projeto de estruturas de "
                "concreto (numero e assunto; se o material for "
                "concreto, dimensionamento do RT)"],
            "triangulos_modelo_leve": cena["valor"],
            "triangulos_render": cena["detalhes"]["triangulos_render"],
            "aviso": ("Desnivel, lances, patamares, desenvolvimento "
                      "e area derivados da medida declarada; "
                      "conformidade, corrimao/guarda, piso tatil, "
                      "carga e limites sao campo do RT."),
            "selo": SELO}


def vista_orcamento_rampa(modelo):
    """Saturno: quantitativo da rampa (m2, un, m); preco so com
    fonte e data, total/BDI ausentes declarados."""
    v = vista_rampa(modelo)
    por = {i["nome"]: i["parametros"] for i in v["itens"]}
    quantitativo = [
        {"item": "rampa-acesso-reta",
         "quantidade": v["area_projecao_m2"],
         "unidade": "m2 de projecao horizontal (lances e "
                    "patamar; posicao no lote ausente)",
         "preco": preco_com_fonte()},
        {"item": "patamar-rampa",
         "quantidade": por["patamar-rampa-casa"]["unidades"],
         "unidade": "un intermediario (comprimento declarado "
                    "do caso; conformidade ausente)",
         "preco": preco_com_fonte()},
        {"item": "corrimao-rampa",
         "quantidade": por["corrimao-rampa-casa"]
                            ["comprimento_total_derivado_m"],
         "unidade": "m, 2 lados declarados (altura e "
                    "resistencia ausentes)",
         "preco": preco_com_fonte()},
        {"item": "guarda-corpo-rampa",
         "quantidade": por["guarda-corpo-rampa-casa"]
                            ["comprimento_total_derivado_m"],
         "unidade": "m, 2 lados declarados (altura e "
                    "resistencia ausentes)",
         "preco": preco_com_fonte()},
        {"item": "piso-tatil-direcional",
         "quantidade": por["piso-tatil-rampa-casa"]
                            ["comprimento_derivado_m"],
         "unidade": "m no desenvolvimento (posicao e padrao "
                    "ausentes)",
         "preco": preco_com_fonte()},
    ]
    return {"aba": "orcamento-rampa", "modulo": "Saturno",
            "quantitativo": quantitativo,
            "total_parcial": AUS, "total_geral": AUS, "bdi": AUS,
            "aviso": ("Quantidade do modelo; preco so com fonte e "
                      "data (base importada pelo usuario, nao "
                      "embutida). Total ausente, nunca zero."),
            "selo": SELO}


def matriz_par_a_par_rampa(modelo):
    parede = disciplinas._parede(modelo)
    pares = [
        ("rampa", "arquitetura", guid("rampa-acesso-casa"),
         "acesso ao terreo hospedado na parede ancorada, "
         "mesmo GUID"),
        ("arquitetura", "rampa", parede["guid"],
         "mover o terreo propaga desnivel, lances, patamares e "
         "desenvolvimento da rampa"),
        ("rampa", "orcamento", guid("patamar-rampa-casa"),
         "area, patamar, corrimao/guarda e piso tatil no "
         "quantitativo Saturno (m2, un, m)"),
        ("rampa", "escada", guid("escada-interna-casa"),
         "chegada no terreo junto a partida da escada interna; "
         "rota acessivel completa campo do RT"),
        ("rampa", "fundacao", guid("viga-estrutura-cozinha"),
         "apoio sobre o terreno junto a fundacao posicionada; "
         "apoio e carga campo do RT"),
        ("rampa", "terreno", guid("rampa-acesso-casa"),
         "partida em cota declarada abaixo do terreo; posicao, "
         "recuos e certidao campo do RT"),
    ]
    conhecidos = set(modelo.paredes) | set(modelo.instancias)
    return [{"origem": o, "destino": d, "guid": g, "propaga": p,
             "guid_no_modelo": g in conhecidos, "selo": SELO}
            for o, d, g, p in pares]
