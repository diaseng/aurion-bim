#!/usr/bin/env python3
"""Escada interna posicionada no federado um GUID (rodada 31).

Proximo logico do roadmap apos a laje (rodada 30): a circulacao
vertical interna entre os mesmos niveis terreo->cobertura,
hospedada na mesma parede ancorada, sem espelho. Mover nivel
propaga desnivel, numero de espelhos, degraus e projecao com os
mesmos GUIDs; a chegada conversa com a laje posicionada (abertura
e pe-direito sobre o lance sao campo do RT, nao afirmados).

Conta a mao da medida declarada do caso ficticio, nao projeto de
escada: desnivel 2,80 m (cobertura - terreo), espelho alvo
declarado de 0,175 m, pisada declarada de 0,28 m e largura de
lance declarada de 0,90 m. Deriva: 16 espelhos de 0,175 m,
15 degraus, projecao horizontal 15 x 0,28 = 4,20 m, area de
projecao 4,20 x 0,90 = 3,78 m2, relacao 2e + p = 0,63 m e
inclinacao atan(0,175/0,28) = 32,0 graus. Tudo premissa do caso
para conferir a aritmetica, nao recomendacao nem minimo/maximo de
norma: conformidade de espelho/pisada/largura, corrimao e
guarda-corpo (altura, continuidade, resistencia), carga e
dimensionamento, material/estrutura do lance, abertura na laje e
pe-direito sobre os degraus, rota de fuga/incendio, acessibilidade
e posicao/recuos com certidao sao ausencia declarada campo RT.
Norma citada por numero e assunto, sem tabela embutida. Preco so
com fonte e data; total/BDI ausentes, nunca zero. Proxy da
viewport x render separados. Selo anteprojeto: software e
ferramenta, veredito e do RT com ART/RRT.
"""
from __future__ import annotations

import math

from comum import SELO, guid, preco_com_fonte
import disciplinas
import familias
import laje

AUS = "ausencia_declarada"
ESCOPO = {"escada-interna-reta", "escada-interna-l",
          "escada-interna-u", "escada-caracol", "degrau-escada",
          "patamar-escada", "corrimao-escada",
          "guarda-corpo-escada"}
NOMES = ("escada-interna-casa", "degraus-escada",
         "corrimao-escada-casa", "guarda-corpo-escada-casa")
# lote-base da regua de Lavras (dimensoes, nao posicao no lote)
LOTE_FRENTE_M, LOTE_FUNDO_M = 10.0, 20.0
EPS = 1e-9


def _inst(modelo, nome):
    return modelo.instancias[guid(nome)]


def _derivar(desnivel, espelho_alvo, pisada, largura):
    """Aritmetica declarada; recusa sem clamp fora do lote-base."""
    n_espelhos = math.ceil(desnivel / espelho_alvo - EPS)
    if n_espelhos < 2:
        raise ValueError(
            f"espelho alvo de {espelho_alvo:.3f} m para desnivel de "
            f"{desnivel:.2f} m nao forma lance: recusado sem clamp, "
            "geometria da escada e decisao do RT")
    degraus = n_espelhos - 1
    projecao = degraus * pisada
    if projecao > LOTE_FUNDO_M + EPS:
        raise ValueError(
            f"projecao de {projecao:.2f} m maior que o fundo do "
            f"lote-base ({LOTE_FUNDO_M:.2f} m): recusado sem clamp, "
            "posicao e traçado sao decisao do RT")
    if largura > LOTE_FRENTE_M + EPS:
        raise ValueError(
            f"largura de {largura:.2f} m maior que a frente do "
            f"lote-base ({LOTE_FRENTE_M:.2f} m): recusado sem "
            "clamp, posicao e traçado sao decisao do RT")
    espelho = desnivel / n_espelhos
    return {"n_espelhos": n_espelhos, "degraus": degraus,
            "espelho_derivado_m": round(espelho, 4),
            "projecao_horizontal_m": round(projecao, 3),
            "area_projecao_m2": round(projecao * largura, 3),
            "relacao_2e_mais_p_m": round(2 * espelho + pisada, 4),
            "inclinacao_graus": round(
                math.degrees(math.atan2(espelho, pisada)), 1),
            "comprimento_inclinado_m": round(
                math.hypot(projecao, desnivel), 3)}


def modelo_caso_escada():
    """Federado da rodada 30 + escada interna posicionada.

    Declarado do caso ficticio: lance reto entre terreo e
    cobertura, espelho alvo 0,175 m, pisada 0,28 m, largura
    0,90 m. Posiciona e deriva; nao afirma conformidade, carga
    nem material."""
    m = laje.modelo_caso_laje()
    parede = disciplinas._parede(m)
    m.inserir_familia(
        "escada-interna-reta", "escada-interna-casa",
        parametros={"espelho_alvo_declarado_m": 0.175,
                    "pisada_declarada_m": 0.28,
                    "largura_lance_declarada_m": 0.90},
        nivel="terreo", hospedeiro_guid=parede["guid"])
    m.inserir_familia(
        "degrau-escada", "degraus-escada", parametros={},
        nivel="terreo", hospedeiro_guid=parede["guid"])
    m.inserir_familia(
        "corrimao-escada", "corrimao-escada-casa", parametros={},
        nivel="terreo", hospedeiro_guid=parede["guid"])
    m.inserir_familia(
        "guarda-corpo-escada", "guarda-corpo-escada-casa",
        parametros={}, nivel="cobertura",
        hospedeiro_guid=parede["guid"])
    sincronizar_escada(m)
    return m


def sincronizar_escada(modelo):
    """Nivel/medida mudou: geometria deriva da medida declarada,
    mesmo GUID. Sem clamp: lance que nao cabe no lote-base acusa
    na recusa, nao encolhe pisada nem largura."""
    parede = disciplinas._parede(modelo)
    esc = _inst(modelo, "escada-interna-casa")["parametros"]
    desnivel = modelo.niveis["cobertura"] - modelo.niveis["terreo"]
    d = _derivar(desnivel, esc["espelho_alvo_declarado_m"],
                 esc["pisada_declarada_m"],
                 esc["largura_lance_declarada_m"])
    esc.update({"desnivel_m": round(desnivel, 3),
                "cota_partida_m": modelo.niveis["terreo"],
                "cota_chegada_m": modelo.niveis["cobertura"], **d})
    _inst(modelo, "degraus-escada")["parametros"].update({
        "unidades": d["degraus"],
        "espelho_derivado_m": d["espelho_derivado_m"],
        "pisada_declarada_m": esc["pisada_declarada_m"]})
    _inst(modelo, "corrimao-escada-casa")["parametros"].update({
        "comprimento_derivado_m": d["comprimento_inclinado_m"],
        "lados_declarados": 1})
    _inst(modelo, "guarda-corpo-escada-casa")["parametros"].update({
        "comprimento_derivado_m": d["comprimento_inclinado_m"],
        "lados_declarados": 1})
    return {"parede_guid": parede["guid"],
            "altura_parede_m": parede["altura_m"],
            "desnivel_m": esc["desnivel_m"],
            "n_espelhos": d["n_espelhos"], "degraus": d["degraus"],
            "espelho_derivado_m": d["espelho_derivado_m"],
            "projecao_horizontal_m": d["projecao_horizontal_m"],
            "area_projecao_m2": d["area_projecao_m2"],
            "relacao_2e_mais_p_m": d["relacao_2e_mais_p_m"],
            "inclinacao_graus": d["inclinacao_graus"],
            "cabe_no_lote_base": (
                esc["largura_lance_declarada_m"] <= LOTE_FRENTE_M
                and d["projecao_horizontal_m"] <= LOTE_FUNDO_M),
            "selo": SELO}


def mover_nivel_escada(modelo, nome, nova_cota_m):
    """Arquitetura escreve de volta: nivel -> parede -> laje e
    escada, GUIDs estaveis. Desnivel novo recalcula espelhos,
    degraus e projecao na sincronizacao."""
    r = laje.mover_nivel_laje(modelo, nome, nova_cota_m)
    r["escada"] = sincronizar_escada(modelo)
    return r


def _validar(modelo, espelho_alvo, pisada, largura):
    for campo, valor in (("espelho_alvo_m", espelho_alvo),
                         ("pisada_m", pisada),
                         ("largura_m", largura)):
        if valor is None or valor <= 0:
            raise ValueError(
                f"{campo} da escada deve ser positivo, "
                f"recebido {valor!r}")
    desnivel = modelo.niveis["cobertura"] - modelo.niveis["terreo"]
    _derivar(desnivel, espelho_alvo, pisada, largura)


def editar_escada(modelo, espelho_alvo_m=None, pisada_m=None,
                  largura_m=None):
    """Nova medida declarada mantem GUID e recalcula espelhos,
    degraus, projecao, area e inclinacao juntos. Medida nao
    positiva, lance fora do lote-base ou espelho que nao forma
    lance e recusado, nunca clampado; o modelo nao muda na
    recusa. Conformidade e campo do RT."""
    par = _inst(modelo, "escada-interna-casa")["parametros"]
    cand = {
        "espelho_alvo_declarado_m": (
            espelho_alvo_m if espelho_alvo_m is not None
            else par["espelho_alvo_declarado_m"]),
        "pisada_declarada_m": (
            pisada_m if pisada_m is not None
            else par["pisada_declarada_m"]),
        "largura_lance_declarada_m": (
            largura_m if largura_m is not None
            else par["largura_lance_declarada_m"])}
    _validar(modelo, cand["espelho_alvo_declarado_m"],
             cand["pisada_declarada_m"],
             cand["largura_lance_declarada_m"])
    par.update(cand)
    sincronizar_escada(modelo)
    return vista_escada(modelo)


def adicionar_escada(modelo, tipo, nome_instancia, parametros=None):
    """Escada escreve de volta no mesmo modelo; tipo fora do
    escopo e recusado (L/U/caracol/patamar do catalogo entram por
    aqui, sem conformidade afirmada)."""
    if tipo not in ESCOPO:
        raise ValueError(f"escada fora do escopo: {tipo}")
    parede = disciplinas._parede(modelo)
    return modelo.inserir_familia(
        tipo, nome_instancia, parametros=parametros or {},
        nivel="terreo", hospedeiro_guid=parede["guid"])


def vista_escada(modelo):
    parede = disciplinas._parede(modelo)
    sinc = sincronizar_escada(modelo)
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
    return {"aba": "escada", "modulo": "Vesta — escada interna",
            "parede_guid": parede["guid"],
            "altura_parede_m": parede["altura_m"],
            "desnivel_m": sinc["desnivel_m"],
            "n_espelhos": sinc["n_espelhos"],
            "degraus": sinc["degraus"],
            "espelho_derivado_m": sinc["espelho_derivado_m"],
            "projecao_horizontal_m": sinc["projecao_horizontal_m"],
            "area_projecao_m2": sinc["area_projecao_m2"],
            "relacao_2e_mais_p_m": sinc["relacao_2e_mais_p_m"],
            "inclinacao_graus": sinc["inclinacao_graus"],
            "cabe_no_lote_base": sinc["cabe_no_lote_base"],
            "itens": itens,
            "conformidade_espelho_pisada_largura": AUS,
            "corrimao_guarda_altura_resistencia": AUS,
            "carga_dimensionamento_estrutura": AUS,
            "material_lance": AUS,
            "abertura_laje_pe_direito": AUS,
            "rota_fuga_incendio": AUS,
            "acessibilidade": AUS,
            "posicao_recuos_certidao": AUS,
            "normas_citadas": [
                "ABNT NBR 9050 — acessibilidade a edificacoes, "
                "mobiliario, espacos e equipamentos urbanos "
                "(numero e assunto; limite do RT)",
                "ABNT NBR 9077 — saidas de emergencia em "
                "edificios (numero e assunto; rota do RT)",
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
            "aviso": ("Desnivel, espelhos, degraus, projecao e "
                      "inclinacao derivados da medida declarada; "
                      "conformidade, corrimao/guarda, carga, "
                      "abertura na laje e limites sao campo do RT."),
            "selo": SELO}


def vista_orcamento_escada(modelo):
    """Saturno: quantitativo da escada (un, m2, m); preco so com
    fonte e data, total/BDI ausentes declarados."""
    v = vista_escada(modelo)
    por = {i["nome"]: i["parametros"] for i in v["itens"]}
    quantitativo = [
        {"item": "degrau-escada",
         "quantidade": por["degraus-escada"]["unidades"],
         "unidade": "un (espelho e pisada declarados do caso; "
                    "conformidade ausente)",
         "preco": preco_com_fonte()},
        {"item": "escada-interna-reta",
         "quantidade": v["area_projecao_m2"],
         "unidade": "m2 de projecao horizontal do lance "
                    "(posicao no lote ausente)",
         "preco": preco_com_fonte()},
        {"item": "corrimao-escada",
         "quantidade": por["corrimao-escada-casa"]
                            ["comprimento_derivado_m"],
         "unidade": "m inclinado, 1 lado declarado (altura e "
                    "resistencia ausentes)",
         "preco": preco_com_fonte()},
        {"item": "guarda-corpo-escada",
         "quantidade": por["guarda-corpo-escada-casa"]
                            ["comprimento_derivado_m"],
         "unidade": "m inclinado, 1 lado declarado (altura e "
                    "resistencia ausentes)",
         "preco": preco_com_fonte()},
    ]
    return {"aba": "orcamento-escada", "modulo": "Saturno",
            "quantitativo": quantitativo,
            "total_parcial": AUS, "total_geral": AUS, "bdi": AUS,
            "aviso": ("Quantidade do modelo; preco so com fonte e "
                      "data (base importada pelo usuario, nao "
                      "embutida). Total ausente, nunca zero."),
            "selo": SELO}


def matriz_par_a_par_escada(modelo):
    parede = disciplinas._parede(modelo)
    pares = [
        ("escada", "arquitetura", guid("escada-interna-casa"),
         "lance entre terreo e cobertura, hospedado na parede "
         "ancorada, mesmo GUID"),
        ("arquitetura", "escada", parede["guid"],
         "mover nivel propaga desnivel, espelhos, degraus e "
         "projecao da escada"),
        ("escada", "orcamento", guid("degraus-escada"),
         "degraus, projecao e corrimao/guarda no quantitativo "
         "Saturno (un, m2, m)"),
        ("escada", "laje", guid("laje-cozinha"),
         "chegada no nivel cobertura junto a laje posicionada; "
         "abertura e pe-direito campo do RT"),
        ("escada", "fundacao", guid("viga-estrutura-cozinha"),
         "partida no terreo sobre a fundacao posicionada; apoio "
         "e carga campo do RT"),
        ("escada", "cobertura", guid("escada-interna-casa"),
         "cota de chegada no nivel cobertura, sob o telhado "
         "posicionado; rota de fuga campo do RT"),
    ]
    conhecidos = set(modelo.paredes) | set(modelo.instancias)
    return [{"origem": o, "destino": d, "guid": g, "propaga": p,
             "guid_no_modelo": g in conhecidos, "selo": SELO}
            for o, d, g, p in pares]
