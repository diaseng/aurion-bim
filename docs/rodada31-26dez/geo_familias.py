#!/usr/bin/env python3
"""Geo, arvores/OSM e biblioteca instanciada no federado (rodada 22).

Fatia seguinte nomeada na rodada 21 ("aprofundar geo/arvores/OSM e
biblioteca sobre a viewport"), na parte executavel sem dado real:
familias da biblioteca propria (84) instanciadas com posicao no
lote do caso ficticio 10 x 20 m, no mesmo modelo federado e com o
mesmo GUID em todos os modulos. Mover a instancia nao troca a
identidade; posicao fora do lote e recusada, nunca grampeada ou
encolhida no desenho.

Coordenadas do caso: x de 0 a 10 m (frente), y de 0 (rua) a 20 m
(fundo). Casa no plato como retangulo declarado do caso ficticio.
Especie, porte e copa reais so entram com fonte: sem fonte, campo
ausente declarado e a sobreposicao da copa nao conclui. O raio de
copa do caso e parametro ficticio rotulado, so para a aritmetica.

Mapa de fundo, quando houver, e OpenStreetMap (ODbL) com atribuicao
visivel; data de extracao e recorte sem fonte ficam ausentes
declarados, nunca presumidos. Google Earth/Maps e so referencia,
nunca textura nem base embutida. Quantidade vai ao Saturno sem
preco; preco so com fonte e data. Selo de anteprojeto em tudo:
software e ferramenta, veredito e do RT com ART/RRT.
"""
from __future__ import annotations

import math

from comum import SELO, guid
import familias

AUS = "ausencia_declarada"
LOTE = {"frente_m": 10.0, "fundo_m": 20.0, "area_m2": 200.0,
        "uso": "unifamiliar (regua Lavras 10x20; multifamiliar "
               "pede 300 m2/12 m, fora deste lote)"}
# retangulo da casa no plato, declarado do caso ficticio (m)
CASA = {"x0": 2.0, "y0": 14.0, "x1": 8.0, "y1": 19.0}
ATRIBUICAO_OSM = "© OpenStreetMap contributors (ODbL)"


def _dentro(x, y):
    return 0.0 <= x <= LOTE["frente_m"] and 0.0 <= y <= LOTE["fundo_m"]


def distancia_a_casa(x, y):
    """Distancia do ponto ao retangulo da casa (0 se dentro)."""
    dx = max(CASA["x0"] - x, 0.0, x - CASA["x1"])
    dy = max(CASA["y0"] - y, 0.0, y - CASA["y1"])
    return round(math.hypot(dx, dy), 3)


def inserir_no_lote(modelo, nome_tipo, nome_instancia, x_m, y_m,
                    raio_copa_m=None, raio_fonte=None, nivel="terreo"):
    """Instancia familia da biblioteca com posicao no lote.

    Fora do lote: recusa explicita. Raio de copa sem fonte: a copa
    fica ausente declarada e nao conclui sobreposicao."""
    if not _dentro(x_m, y_m):
        raise ValueError(
            f"posicao fora do lote 10x20: ({x_m}, {y_m}) — recusada, "
            "nada foi grampeado para dentro")
    inst = modelo.inserir_familia(
        nome_tipo, nome_instancia,
        parametros={"posicao_m": [x_m, y_m]},
        nivel=nivel)
    copa = raio_copa_m if (raio_copa_m and raio_fonte) else None
    inst["geo"] = {
        "x_m": x_m, "y_m": y_m,
        "distancia_casa_m": distancia_a_casa(x_m, y_m),
        "raio_copa_m": copa if copa is not None else AUS,
        "raio_copa_fonte": raio_fonte or AUS,
        "copa_sobre_casa": (
            distancia_a_casa(x_m, y_m) < copa if copa is not None
            else AUS),
        "especie": AUS,
        "selo": SELO,
    }
    return inst


def mover_instancia(modelo, instancia_guid, x_m, y_m):
    """Move no lote mantendo o GUID; fora do lote recusa e a
    instancia fica onde estava."""
    inst = modelo.instancias[instancia_guid]
    if not _dentro(x_m, y_m):
        raise ValueError(
            f"posicao fora do lote 10x20: ({x_m}, {y_m}) — "
            "instancia nao movida")
    inst["parametros"]["posicao_m"] = [x_m, y_m]
    geo = inst.setdefault("geo", {"raio_copa_m": AUS,
                                  "raio_copa_fonte": AUS,
                                  "especie": AUS})
    geo["x_m"], geo["y_m"] = x_m, y_m
    geo["distancia_casa_m"] = distancia_a_casa(x_m, y_m)
    copa = geo["raio_copa_m"]
    geo["copa_sobre_casa"] = (
        geo["distancia_casa_m"] < copa
        if isinstance(copa, (int, float)) else AUS)
    geo["selo"] = SELO
    assert inst["guid"] == instancia_guid == guid(inst["nome"])
    return inst


def registro_osm(data_extracao=None, recorte=None):
    """Registro da base de mapa: atribuicao sempre; data/recorte
    sem fonte ficam ausentes declarados. Nenhum dado real de mapa
    entra nesta rodada."""
    return {
        "fonte": "OpenStreetMap",
        "licenca": "ODbL",
        "atribuicao": ATRIBUICAO_OSM,
        "data_extracao": data_extracao or AUS,
        "recorte": recorte or AUS,
        "uso": "referencia de entorno com atribuicao visivel; "
               "levantamento e do RT (trena/fotogrametria)",
        "selo": SELO,
    }


def quantidades_geo(modelo):
    """Contagem por tipo para o Saturno: quantidade sem preco."""
    contagem = {}
    for inst in modelo.instancias.values():
        if "geo" in inst:
            contagem[inst["tipo"]] = contagem.get(inst["tipo"], 0) + 1
    return {"quantidades": contagem,
            "total_instancias_geo": sum(contagem.values()),
            "preco": AUS + " (preco so Saturno com fonte e data)",
            "selo": SELO}


def cena_geo(modelo):
    """Orcamento da cena geo: modelo leve na viewport, modelagem
    real so no render — contados separados, nunca misturados."""
    insts = [i for i in modelo.instancias.values() if "geo" in i]
    return familias.orcamento_cena(insts)


def caso_geo(modelo):
    """Instancias geo do caso ficticio sobre o modelo recebido:
    arvore no fundo fora do plato, arbusto e banco no quintal."""
    arvore = inserir_no_lote(
        modelo, "arvore-generica", "arvore-fundo", 8.9, 18.3,
        raio_copa_m=1.8,
        raio_fonte="parametro ficticio do caso, nao e especie real")
    arbusto = inserir_no_lote(
        modelo, "arbusto", "arbusto-quintal", 3.4, 10.0)
    banco = inserir_no_lote(
        modelo, "banco-urbano", "banco-quintal", 5.0, 9.0)
    return {"arvore": arvore, "arbusto": arbusto, "banco": banco,
            "osm": registro_osm(),
            "quantidades": quantidades_geo(modelo),
            "cena": cena_geo(modelo), "lote": LOTE, "selo": SELO}
