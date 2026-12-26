#!/usr/bin/env python3
"""Apolo/Naiade/Flora/MEP no mesmo federado (rodada 24, P1).

Proximo passo nomeado na rodada 23: aprofundar par a par os demais
modulos lendo o mesmo modelo. Sobre disciplinas.modelo_caso() (um
GUID por instancia, parede ancorada a niveis), Apolo (solar),
Naiade (piscina), Flora (sombra/plantio) e MEP (iluminacao, agua,
drenagem) instanciam familias do catalogo proprio no MESMO
ModeloFederado, sem espelho: editar parametro num modulo propaga
para Arquitetura/Terreno e para a quantidade do Saturno com o
mesmo GUID.

Geometria derivada de parametro declarado do caso ficticio (area
do painel, volume da piscina, area de copa) e conta a mao, nao
dimensionamento: potencia/geracao solar, vazao/bomba/filtro,
especie/porte, carga/protecao e tabela licenciada sao ausencia
declarada campo RT/fabricante. Preco so com fonte e data (Saturno
da rodada 23, intacto); total/BDI ausentes, nunca zero. Modelo
leve na viewport, modelagem real so no render, contados separados.
Selo anteprojeto: software e ferramenta, veredito e do RT ART/RRT.
"""
from __future__ import annotations
import math

from comum import SELO, guid
import disciplinas

AUS = "ausencia_declarada"
MODULOS = ("apolo", "naiade", "flora", "mep")


def modelo_caso_ampliado():
    """Mesmo federado da rodada 23 + instancias dos 4 modulos.

    Parametros sao do caso ficticio rotulado (dimensao declarada
    para derivar area/volume); nenhum dado de fabricante, especie
    ou carga e afirmado."""
    m = disciplinas.modelo_caso()
    parede = disciplinas._parede(m)
    # Apolo: painel hospedado na cobertura sobre a parede da cozinha
    m.inserir_familia(
        "painel-solar", "painel-cobertura",
        parametros={"largura_m": 1.0, "comprimento_m": 2.0,
                    "area_m2": 2.0},
        nivel="cobertura", hospedeiro_guid=parede["guid"])
    # Naiade: piscina no lote (nivel terreo, sem hospedeiro)
    m.inserir_familia(
        "piscina-retangular", "piscina-quintal",
        parametros={"largura_m": 2.0, "comprimento_m": 3.0,
                    "profundidade_m": 1.4, "volume_m3": 8.4,
                    "area_espelho_m2": 6.0},
        nivel="terreo")
    # Flora: canteiro no lote; copa da arvore geo ja existe no caso
    m.inserir_familia(
        "canteiro", "canteiro-fundo",
        parametros={"area_m2": 4.0, "raio_copa_m": 1.5},
        nivel="terreo")
    # MEP: luminaria hospedada na parede, caixa-dagua e drenagem
    m.inserir_familia("luminaria-pendente", "luminaria-cozinha",
                      nivel="cobertura",
                      hospedeiro_guid=parede["guid"])
    m.inserir_familia("caixa-dagua", "caixa-dagua-cobertura",
                      nivel="cobertura")
    m.inserir_familia("valeta-drenagem", "valeta-fundo",
                      nivel="terreo")
    return m


def _inst(modelo, nome):
    return modelo.instancias[guid(nome)]


def vista_apolo(modelo):
    p = _inst(modelo, "painel-cobertura")
    par = p["parametros"]
    return {"aba": "apolo", "modulo": "Apolo",
            "painel": {"nome": p["nome"], "guid": p["guid"],
                       "hospedeiro_guid": p["hospedeiro_guid"],
                       "nivel": p["nivel"], "area_m2": par["area_m2"]},
            "potencia_wp": AUS, "geracao_kwh": AUS,
            "inversor_protecao": AUS,
            "aviso": ("Area derivada da dimensao declarada do caso; "
                      "potencia, geracao e protecao sao campo do "
                      "RT/fabricante, sem tabela embutida."),
            "selo": SELO}


def apolo_editar_painel(modelo, largura_m, comprimento_m):
    """Apolo escreve de volta: nova dimensao mantem o GUID e a
    area derivada propaga para o Orcamento ampliado."""
    if largura_m <= 0 or comprimento_m <= 0:
        raise ValueError("dimensao do painel deve ser positiva")
    p = _inst(modelo, "painel-cobertura")
    p["parametros"].update(
        largura_m=largura_m, comprimento_m=comprimento_m,
        area_m2=round(largura_m * comprimento_m, 3))
    return vista_apolo(modelo)


def vista_naiade(modelo):
    p = _inst(modelo, "piscina-quintal")
    par = p["parametros"]
    return {"aba": "naiade", "modulo": "Naiade",
            "piscina": {"nome": p["nome"], "guid": p["guid"],
                        "nivel": p["nivel"],
                        "area_espelho_m2": par["area_espelho_m2"],
                        "volume_m3": par["volume_m3"]},
            "vazao_bomba_filtro": AUS, "estrutura_impermeabilizacao": AUS,
            "aviso": ("Volume derivado da geometria declarada; "
                      "bomba, filtro, estrutura e seguranca sao "
                      "campo do RT/fabricante."),
            "selo": SELO}


def naiade_editar_profundidade(modelo, profundidade_m):
    if profundidade_m <= 0:
        raise ValueError("profundidade deve ser positiva")
    p = _inst(modelo, "piscina-quintal")
    par = p["parametros"]
    par["profundidade_m"] = profundidade_m
    par["volume_m3"] = round(
        par["largura_m"] * par["comprimento_m"] * profundidade_m, 3)
    return vista_naiade(modelo)


def vista_flora(modelo):
    c = _inst(modelo, "canteiro-fundo")
    raio = c["parametros"]["raio_copa_m"]
    geo = [i["nome"] for i in modelo.instancias.values() if "geo" in i]
    return {"aba": "flora", "modulo": "Flora",
            "canteiro": {"nome": c["nome"], "guid": c["guid"],
                         "area_m2": c["parametros"]["area_m2"],
                         "area_copa_m2": round(math.pi * raio ** 2, 3)},
            "instancias_geo_no_lote": sorted(geo),
            "especie_porte": AUS, "irrigacao": AUS,
            "aviso": ("Sombra e area de copa derivada do raio "
                      "declarado; especie, porte adulto e irrigacao "
                      "sao campo do RT/paisagista."),
            "selo": SELO}


def flora_editar_copa(modelo, raio_copa_m):
    if raio_copa_m <= 0:
        raise ValueError("raio de copa deve ser positivo")
    _inst(modelo, "canteiro-fundo")["parametros"]["raio_copa_m"] = raio_copa_m
    return vista_flora(modelo)


def vista_mep(modelo):
    nomes = ("luminaria-cozinha", "caixa-dagua-cobertura",
             "valeta-fundo")
    itens = [_inst(modelo, n) for n in nomes]
    return {"aba": "mep", "modulo": "MEP",
            "itens": [{"nome": i["nome"], "tipo": i["tipo"],
                       "categoria": i["categoria"], "guid": i["guid"],
                       "hospedeiro_guid": i.get("hospedeiro_guid")}
                      for i in itens],
            "total_itens": len(itens),
            "carga_eletrica": AUS, "vazao_drenagem": AUS,
            "protecao_incendio": AUS,
            "aviso": ("Item posicionado nao e sistema dimensionado: "
                      "carga, vazao, protecao e incendio sao campo "
                      "do RT, sem tabela licenciada embutida."),
            "selo": SELO}


def mep_adicionar_item(modelo, tipo, nome_instancia):
    """MEP escreve de volta; tipo fora do escopo MEP e recusado."""
    escopo = {"luminaria-pendente", "spot-embutido", "caixa-dagua",
              "valeta-drenagem", "quadro-distribuicao"}
    if tipo not in escopo:
        raise ValueError(f"item fora do escopo MEP desta fatia: {tipo}")
    parede = disciplinas._parede(modelo)
    return modelo.inserir_familia(tipo, nome_instancia, nivel="terreo",
                                  hospedeiro_guid=parede["guid"])


def vista_orcamento_ampliada(modelo):
    """Saturno da rodada 23 intacto + areas/volume derivados dos
    modulos novos; preco/total/BDI seguem ausentes declarados."""
    base = disciplinas.vista_orcamento(modelo)
    base = dict(base)
    base["area_painel_solar_m2"] = vista_apolo(modelo)["painel"]["area_m2"]
    base["volume_piscina_m3"] = vista_naiade(modelo)["piscina"]["volume_m3"]
    base["area_copa_flora_m2"] = vista_flora(modelo)["canteiro"]["area_copa_m2"]
    return base


def matriz_par_a_par_ampliada(modelo):
    parede = disciplinas._parede(modelo)
    pares = [
        ("apolo", "arquitetura", guid("painel-cobertura"),
         "painel hospedado na parede/cobertura, mesmo GUID"),
        ("apolo", "orcamento", guid("painel-cobertura"),
         "area do painel entra no Saturno ampliado"),
        ("naiade", "terreno", guid("piscina-quintal"),
         "piscina no lote 10x20, nivel terreo"),
        ("naiade", "orcamento", guid("piscina-quintal"),
         "volume derivado entra no Saturno ampliado"),
        ("flora", "terreno", guid("canteiro-fundo"),
         "canteiro e geo no mesmo lote, especie ausente"),
        ("flora", "orcamento", guid("canteiro-fundo"),
         "area de copa entra no Saturno ampliado"),
        ("mep", "arquitetura", guid("luminaria-cozinha"),
         "luminaria hospedada na parede da cozinha"),
        ("mep", "orcamento", guid("caixa-dagua-cobertura"),
         "item MEP entra na quantidade por tipo"),
        ("arquitetura", "apolo", parede["guid"],
         "parede hospedeira do painel, mesmo GUID"),
    ]
    conhecidos = set(modelo.paredes) | set(modelo.instancias)
    return [{"origem": o, "destino": d, "guid": g, "propaga": p,
             "guid_no_modelo": g in conhecidos, "selo": SELO}
            for o, d, g, p in pares]


def vistas_ampliadas(modelo):
    v = disciplinas.vistas(modelo)
    v.update(apolo=vista_apolo(modelo), naiade=vista_naiade(modelo),
             flora=vista_flora(modelo), mep=vista_mep(modelo),
             orcamento=vista_orcamento_ampliada(modelo))
    return v
