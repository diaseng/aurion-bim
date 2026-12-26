#!/usr/bin/env python3
"""Laje/forro estrutural posicionada no federado um GUID (rodada 30).

Proximo logico do roadmap apos a fundacao (rodada 29): o envelope
ganha a laje sobre o mesmo ambiente, hospedada na mesma parede
ancorada terreo->cobertura, sem espelho. Mover o nivel cobertura
propaga para parede, esquadrias, forro, telhado, pilar/viga e cota
da laje com os mesmos GUIDs; editar o ambiente reflete em area,
vigotas, perimetro de apoio e escoramento na sincronizacao.

Conta a mao da medida declarada do caso ficticio, nao
dimensionamento: ambiente 3,60x2,40 m, laje trelicada com
espessura declarada de 0,12 m e topo no nivel cobertura (2,80 m),
vigotas no sentido do menor vao (2,40 m) com espacamento declarado
de 0,40 m ao longo do maior lado, escoramento em malha declarada
de 1,20x1,20 m. Tudo premissa do caso para conferir a aritmetica,
nao recomendacao nem minimo de norma. Carga/uso, dimensionamento
e armadura, fck/concreto/aco, flecha/contraflecha, apoio/engaste,
capa e enchimento, seguranca e prazo de desforma do escoramento,
impermeabilizacao e posicao/recuos com certidao sao ausencia
declarada campo RT. Volume e geometrico bruto da medida declarada
(sem descontar vigotas/enchimento), nunca quantidade de concreto
especificada. Norma citada por numero e assunto, sem tabela
embutida. Preco so com fonte e data; total/BDI ausentes, nunca
zero. Proxy da viewport x render separados. Selo anteprojeto:
software e ferramenta, veredito e do RT com ART/RRT.
"""
from __future__ import annotations

import math

from comum import SELO, guid, preco_com_fonte
import disciplinas
import familias
import fundacao

AUS = "ausencia_declarada"
ESCOPO = {"laje-macica", "laje-trelicada", "vigota-pre-fabricada",
          "laje-alveolar", "laje-nervurada", "laje-steel-deck",
          "abertura-laje", "escoramento-laje"}
NOMES = ("laje-cozinha", "vigotas-cozinha", "escoramento-cozinha")
# lote-base da regua de Lavras (dimensoes, nao posicao no lote)
LOTE_FRENTE_M, LOTE_FUNDO_M = 10.0, 20.0
EPS = 1e-9


def _inst(modelo, nome):
    return modelo.instancias[guid(nome)]


def modelo_caso_laje():
    """Federado da rodada 29 + laje/forro estrutural posicionada.

    Declarado do caso ficticio: laje trelicada sobre o ambiente
    3,60x2,40 m, espessura 0,12 m, topo no nivel cobertura;
    vigotas no menor vao com espacamento declarado de 0,40 m;
    escoramento em malha declarada de 1,20x1,20 m. Posiciona e
    deriva; nao dimensiona, nao afirma carga nem material."""
    m = fundacao.modelo_caso_fundacao()
    parede = disciplinas._parede(m)
    m.inserir_familia(
        "laje-trelicada", "laje-cozinha",
        parametros={"espessura_m": 0.12},
        nivel="cobertura", hospedeiro_guid=parede["guid"])
    m.inserir_familia(
        "vigota-pre-fabricada", "vigotas-cozinha",
        parametros={"espacamento_declarado_m": 0.40},
        nivel="cobertura", hospedeiro_guid=parede["guid"])
    m.inserir_familia(
        "escoramento-laje", "escoramento-cozinha",
        parametros={"malha_declarada_m": 1.20},
        nivel="terreo", hospedeiro_guid=parede["guid"])
    sincronizar_laje(m)
    return m


def sincronizar_laje(modelo):
    """Nivel/ambiente/medida mudou: geometria deriva da medida
    declarada, mesmo GUID. Sem clamp: folga negativa para o forro
    acusa no estado em vez de encolher a espessura."""
    parede = disciplinas._parede(modelo)
    piso = _inst(modelo, "piso-cozinha")["parametros"]
    forro = _inst(modelo, "forro-cozinha")["parametros"]
    amb_l = piso["ambiente_largura_m"]
    amb_c = piso["ambiente_comprimento_m"]
    laje = _inst(modelo, "laje-cozinha")["parametros"]
    vig = _inst(modelo, "vigotas-cozinha")["parametros"]
    esc = _inst(modelo, "escoramento-cozinha")["parametros"]
    area = amb_l * amb_c
    cota_topo = modelo.niveis["cobertura"]
    cota_fundo = cota_topo - laje["espessura_m"]
    # face do forro: cobertura menos o rebaixo declarado (r26)
    cota_forro = cota_topo - forro["rebaixo_m"]
    n_vigotas = math.ceil(amb_l / vig["espacamento_declarado_m"]
                          - EPS)
    malha = esc["malha_declarada_m"]
    n_escoras = ((math.ceil(amb_l / malha - EPS) + 1)
                 * (math.ceil(amb_c / malha - EPS) + 1))
    laje.update({
        "ambiente_largura_m": amb_l, "ambiente_comprimento_m": amb_c,
        "area_m2": round(area, 3),
        "vao_maior_m": amb_l, "vao_menor_m": amb_c,
        "perimetro_apoio_m": round(2 * (amb_l + amb_c), 3),
        "volume_geometrico_bruto_m3": round(
            area * laje["espessura_m"], 3),
        "cota_topo_m": round(cota_topo, 3),
        "cota_fundo_m": round(cota_fundo, 3),
        "cota_face_forro_m": round(cota_forro, 3),
        "folga_laje_forro_m": round(cota_fundo - cota_forro, 3),
        "conflita_com_forro": cota_fundo < cota_forro - EPS,
    })
    vig.update({
        "unidades": n_vigotas,
        "comprimento_unitario_m": amb_c,
        "comprimento_total_m": round(n_vigotas * amb_c, 3),
        "espacamento_derivado_m": round(amb_l / n_vigotas, 3),
        "sentido": "menor vao do ambiente",
    })
    esc.update({
        "unidades": n_escoras,
        "altura_derivada_m": parede["altura_m"],
    })
    return {"parede_guid": parede["guid"],
            "altura_parede_m": parede["altura_m"],
            "ambiente_m": [amb_l, amb_c],
            "area_laje_m2": laje["area_m2"],
            "cota_topo_laje_m": laje["cota_topo_m"],
            "cota_fundo_laje_m": laje["cota_fundo_m"],
            "folga_laje_forro_m": laje["folga_laje_forro_m"],
            "vigotas_unidades": n_vigotas,
            "vigotas_comprimento_total_m":
                vig["comprimento_total_m"],
            "escoras_unidades": n_escoras,
            "cabe_no_lote_base": (amb_l <= LOTE_FRENTE_M
                                  and amb_c <= LOTE_FUNDO_M),
            "selo": SELO}


def mover_nivel_laje(modelo, nome, nova_cota_m):
    """Arquitetura escreve de volta: nivel -> parede -> acabamentos,
    piso/teto, esquadrias, cobertura, fundacao e laje, GUIDs
    estaveis."""
    r = fundacao.mover_nivel_fundacao(modelo, nome, nova_cota_m)
    r["laje"] = sincronizar_laje(modelo)
    return r


def _validar(modelo, espessura_m, espacamento_m):
    if espessura_m is None or espessura_m <= 0:
        raise ValueError(
            "espessura_m da laje deve ser positiva, "
            f"recebido {espessura_m!r}")
    if espacamento_m is None or espacamento_m <= 0:
        raise ValueError(
            "espacamento_m das vigotas deve ser positivo, "
            f"recebido {espacamento_m!r}")
    piso = _inst(modelo, "piso-cozinha")["parametros"]
    if espacamento_m > piso["ambiente_largura_m"]:
        raise ValueError(
            f"espacamento de {espacamento_m:.2f} m maior que o "
            "maior lado do ambiente "
            f"({piso['ambiente_largura_m']:.2f} m): recusado sem "
            "clamp, sentido e apoio sao decisao do RT")
    forro = _inst(modelo, "forro-cozinha")["parametros"]
    if espessura_m > forro["rebaixo_m"] + EPS:
        raise ValueError(
            f"laje de {espessura_m:.2f} m conflita com o forro "
            f"(rebaixo declarado de {forro['rebaixo_m']:.2f} m): "
            "recusado sem clamp, ajustar forro ou espessura e "
            "decisao do RT")


def editar_laje(modelo, espessura_m=None, espacamento_m=None):
    """Nova medida declarada mantem GUID e recalcula area, volume
    geometrico, cotas, folga para o forro e vigotas juntos.
    Espessura que conflita com o forro ou espacamento fora do
    ambiente e recusado, nunca clampado; o modelo nao muda na
    recusa. Dimensionamento e carga sao campo do RT."""
    par_l = _inst(modelo, "laje-cozinha")["parametros"]
    par_v = _inst(modelo, "vigotas-cozinha")["parametros"]
    cand_esp = (espessura_m if espessura_m is not None
                else par_l["espessura_m"])
    cand_espac = (espacamento_m if espacamento_m is not None
                  else par_v["espacamento_declarado_m"])
    _validar(modelo, cand_esp, cand_espac)
    par_l["espessura_m"] = cand_esp
    par_v["espacamento_declarado_m"] = cand_espac
    sincronizar_laje(modelo)
    return vista_laje(modelo)


def adicionar_laje(modelo, tipo, nome_instancia, parametros=None):
    """Laje escreve de volta no mesmo modelo; tipo fora do escopo
    e recusado (macica/alveolar/nervurada/steel-deck/abertura do
    catalogo entram por aqui, sem dimensionamento afirmado)."""
    if tipo not in ESCOPO:
        raise ValueError(f"laje fora do escopo: {tipo}")
    parede = disciplinas._parede(modelo)
    nivel = "terreo" if tipo == "escoramento-laje" else "cobertura"
    return modelo.inserir_familia(
        tipo, nome_instancia, parametros=parametros or {},
        nivel=nivel, hospedeiro_guid=parede["guid"])


def vista_laje(modelo):
    parede = disciplinas._parede(modelo)
    sinc = sincronizar_laje(modelo)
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
    return {"aba": "laje", "modulo": "Vulcano — laje",
            "parede_guid": parede["guid"],
            "altura_parede_m": parede["altura_m"],
            "ambiente_m": sinc["ambiente_m"],
            "area_laje_m2": sinc["area_laje_m2"],
            "cota_topo_laje_m": sinc["cota_topo_laje_m"],
            "cota_fundo_laje_m": sinc["cota_fundo_laje_m"],
            "folga_laje_forro_m": sinc["folga_laje_forro_m"],
            "vigotas_unidades": sinc["vigotas_unidades"],
            "vigotas_comprimento_total_m":
                sinc["vigotas_comprimento_total_m"],
            "escoras_unidades": sinc["escoras_unidades"],
            "cabe_no_lote_base": sinc["cabe_no_lote_base"],
            "itens": itens,
            "carga_uso": AUS,
            "dimensionamento_armadura": AUS,
            "fck_concreto_aco": AUS,
            "flecha_contraflecha": AUS,
            "apoio_engaste": AUS,
            "capa_enchimento_material": AUS,
            "escoramento_seguranca_desforma": AUS,
            "impermeabilizacao": AUS,
            "posicao_recuos_certidao": AUS,
            "normas_citadas": [
                "ABNT NBR 6118 — projeto de estruturas de concreto "
                "(numero e assunto; dimensionamento do RT)",
                "ABNT NBR 14859 — lajes pre-fabricadas de concreto "
                "(numero e assunto; sistema e limite do RT)",
                "ABNT NBR 15696 — formas e escoramentos para "
                "estruturas de concreto (numero e assunto; "
                "seguranca do RT)",
                "ABNT NBR 6120 — acoes para o calculo de estruturas "
                "de edificacoes (numero e assunto; carga do RT)",
                "ABNT NBR 8681 — acoes e seguranca nas estruturas "
                "(numero e assunto; verificacao do RT)",
                "ABNT NBR 15575 — desempenho de edificacoes "
                "habitacionais (numero e assunto; limite do RT)"],
            "triangulos_modelo_leve": cena["valor"],
            "triangulos_render": cena["detalhes"]["triangulos_render"],
            "aviso": ("Area, vaos, cotas e folga derivados da "
                      "medida declarada; carga, dimensionamento, "
                      "armadura, flecha e limites sao campo do RT."),
            "selo": SELO}


def vista_orcamento_laje(modelo):
    """Saturno: quantitativo da laje (m2, un, m, m3 geometrico
    bruto); preco so com fonte e data, total/BDI ausentes
    declarados."""
    v = vista_laje(modelo)
    por = {i["nome"]: i["parametros"] for i in v["itens"]}
    quantitativo = [
        {"item": "laje-trelicada",
         "quantidade": por["laje-cozinha"]["area_m2"],
         "unidade": "m2 (espessura declarada do caso; "
                    "dimensionamento ausente)",
         "preco": preco_com_fonte()},
        {"item": "vigota-pre-fabricada",
         "quantidade": por["vigotas-cozinha"]["unidades"],
         "unidade": "un (comprimento total "
                    f"{por['vigotas-cozinha']['comprimento_total_m']}"
                    " m no menor vao)",
         "preco": preco_com_fonte()},
        {"item": "escoramento-laje",
         "quantidade": por["escoramento-cozinha"]["unidades"],
         "unidade": "un (malha declarada do caso; seguranca e "
                    "desforma ausentes)",
         "preco": preco_com_fonte()},
        {"item": "volume-geometrico-laje",
         "quantidade": por["laje-cozinha"]
                            ["volume_geometrico_bruto_m3"],
         "unidade": "m3 geometrico bruto (sem descontar vigotas "
                    "e enchimento; nao e concreto especificado)",
         "preco": preco_com_fonte()},
    ]
    return {"aba": "orcamento-laje", "modulo": "Saturno",
            "quantitativo": quantitativo,
            "total_parcial": AUS, "total_geral": AUS, "bdi": AUS,
            "aviso": ("Quantidade do modelo; preco so com fonte e "
                      "data (base importada pelo usuario, nao "
                      "embutida). Total ausente, nunca zero."),
            "selo": SELO}


def matriz_par_a_par_laje(modelo):
    parede = disciplinas._parede(modelo)
    pares = [
        ("laje", "arquitetura", guid("laje-cozinha"),
         "laje sobre o ambiente, hospedada na parede ancorada, "
         "mesmo GUID"),
        ("arquitetura", "laje", parede["guid"],
         "mover nivel propaga cota de topo/fundo da laje e altura "
         "do escoramento"),
        ("laje", "orcamento", guid("laje-cozinha"),
         "area, vigotas, escoras e volume geometrico no "
         "quantitativo Saturno (m2, un, m3)"),
        ("laje", "piso-teto", guid("forro-cozinha"),
         "folga entre fundo da laje e face do forro derivada do "
         "rebaixo declarado; conflito acusado, sem clamp"),
        ("laje", "fundacao", guid("viga-estrutura-cozinha"),
         "laje no perimetro de apoio sobre vigas/pilares "
         "posicionados; apoio e carga campo do RT"),
        ("laje", "cobertura", guid("laje-cozinha"),
         "topo da laje no nivel cobertura, sob o telhado "
         "posicionado; impermeabilizacao campo do RT"),
    ]
    conhecidos = set(modelo.paredes) | set(modelo.instancias)
    return [{"origem": o, "destino": d, "guid": g, "propaga": p,
             "guid_no_modelo": g in conhecidos, "selo": SELO}
            for o, d, g, p in pares]
