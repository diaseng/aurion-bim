#!/usr/bin/env python3
"""Cobertura/telhado no federado um GUID (rodada 28).

Fecha o envelope do ambiente: parede ancorada (rodada 25),
piso/teto (26) e vaos (27) ganham o telhado de duas aguas sobre
o nivel cobertura, hospedado na mesma parede, sem espelho.
Mover o nivel cobertura propaga para parede, esquadrias, forro e
cotas do telhado com os mesmos GUIDs; editar inclinacao ou beiral
recalcula area inclinada, cumeeira, calha e rufo juntos; editar o
ambiente (piso) reflete na projecao do telhado na sincronizacao.

Conta a mao da medida declarada do caso ficticio, nao
especificacao: ambiente 3,60x2,40 m, beiral declarado de 0,50 m
em todo o perimetro, duas aguas, inclinacao declarada de 30%
(premissa do caso, nao norma nem minimo de fabricante). Material
e tipo definitivo da telha, rendimento em pecas/m2, inclinacao
minima, estrutura do telhado (tesoura/terca/caibro/ripa), carga
de vento, manta/impermeabilizacao, secao e vazao da calha,
diametro do condutor, material do rufo, fixacao e desempenho
termico/acustico sao ausencia declarada campo RT/fabricante.
Posicao do beiral no lote e recuos sao campo do RT (certidao);
a projecao so e recusada se passar das dimensoes do lote-base.
Norma citada por numero e assunto, sem tabela embutida. Preco so
com fonte e data; total/BDI ausentes, nunca zero. Proxy da
viewport x render separados. Selo anteprojeto: software e
ferramenta, veredito e do RT com ART/RRT.
"""
from __future__ import annotations
import math

from comum import SELO, guid, preco_com_fonte
import disciplinas
import esquadrias
import familias

AUS = "ausencia_declarada"
ESCOPO = {"telha-ceramica", "telha-metalica", "calha",
          "telha-fibrocimento", "telha-concreto", "cumeeira",
          "rufo", "condutor-pluvial", "manta-subcobertura",
          "forro-beiral", "claraboia"}
NOMES = ("telhado-cozinha", "cumeeira-cozinha", "calha-cozinha",
         "condutor-cozinha", "rufo-cozinha")
# lote-base da regua de Lavras (dimensoes, nao posicao no lote)
LOTE_FRENTE_M, LOTE_FUNDO_M = 10.0, 20.0


def _inst(modelo, nome):
    return modelo.instancias[guid(nome)]


def modelo_caso_cobertura():
    """Federado da rodada 27 + telhado de duas aguas na cozinha.

    Declarado do caso ficticio: projecao do ambiente 3,60x2,40 m
    (a mesma do piso/forro), beiral 0,50 m em todo o perimetro,
    inclinacao 30%, apoio no nivel cobertura (2,80 m), calha nos
    dois lados baixos, 2 condutores e rufo nas 4 testadas. A
    familia instanciada e telha-ceramica do catalogo, sem afirmar
    material definitivo, rendimento ou desempenho."""
    m = esquadrias.modelo_caso_esquadrias()
    parede = disciplinas._parede(m)
    m.inserir_familia(
        "telha-ceramica", "telhado-cozinha",
        parametros={"aguas": 2, "beiral_m": 0.50,
                    "inclinacao_pct": 30.0, "unidades": 1},
        nivel="cobertura", hospedeiro_guid=parede["guid"])
    for tipo, nome in (("cumeeira", "cumeeira-cozinha"),
                       ("calha", "calha-cozinha"),
                       ("condutor-pluvial", "condutor-cozinha"),
                       ("rufo", "rufo-cozinha")):
        m.inserir_familia(tipo, nome, parametros={},
                          nivel="cobertura",
                          hospedeiro_guid=parede["guid"])
    sincronizar_cobertura(m)
    return m


def sincronizar_cobertura(modelo):
    """Nivel/ambiente/inclinacao mudou: geometria deriva da medida
    declarada, mesmo GUID. Sem clamp: projecao maior que o
    lote-base acusa no estado em vez de encolher."""
    parede = disciplinas._parede(modelo)
    telhado = _inst(modelo, "telhado-cozinha")["parametros"]
    piso = _inst(modelo, "piso-cozinha")["parametros"]
    amb_l = piso["ambiente_largura_m"]
    amb_c = piso["ambiente_comprimento_m"]
    beiral = telhado["beiral_m"]
    proj_l = round(amb_l + 2 * beiral, 3)   # ao longo da cumeeira
    proj_c = round(amb_c + 2 * beiral, 3)   # direcao do caimento
    corrida = proj_c / 2                     # projecao de cada agua
    inc = telhado["inclinacao_pct"] / 100
    desnivel = inc * corrida
    pano = math.hypot(corrida, desnivel)     # comprimento inclinado
    cota_base = modelo.niveis["cobertura"]
    telhado.update({
        "ambiente_largura_m": amb_l, "ambiente_comprimento_m": amb_c,
        "projecao_largura_m": proj_l, "projecao_comprimento_m": proj_c,
        "area_projecao_m2": round(proj_l * proj_c, 3),
        "corrida_m": round(corrida, 3),
        "desnivel_m": round(desnivel, 3),
        "pano_inclinado_m": round(pano, 3),
        "area_inclinada_m2": round(2 * proj_l * pano, 3),
        "angulo_graus": round(math.degrees(math.atan(inc)), 2),
        "cota_base_m": round(cota_base, 3),
        "cota_cumeeira_m": round(cota_base + desnivel, 3),
        "pecas_telha": AUS,
    })
    _inst(modelo, "cumeeira-cozinha")["parametros"].update(
        {"comprimento_m": proj_l, "unidades": 1})
    _inst(modelo, "calha-cozinha")["parametros"].update(
        {"comprimento_m": round(2 * proj_l, 3), "lados": 2})
    _inst(modelo, "condutor-cozinha")["parametros"].update(
        {"unidades": 2,
         "comprimento_unitario_m": round(
             cota_base - modelo.niveis["terreo"], 3)})
    _inst(modelo, "rufo-cozinha")["parametros"].update(
        {"comprimento_m": round(4 * pano, 3), "testadas": 4})
    return {"parede_guid": parede["guid"],
            "altura_parede_m": parede["altura_m"],
            "projecao_m": [proj_l, proj_c],
            "area_projecao_m2": telhado["area_projecao_m2"],
            "area_inclinada_m2": telhado["area_inclinada_m2"],
            "desnivel_m": telhado["desnivel_m"],
            "pano_inclinado_m": telhado["pano_inclinado_m"],
            "angulo_graus": telhado["angulo_graus"],
            "cota_base_m": telhado["cota_base_m"],
            "cota_cumeeira_m": telhado["cota_cumeeira_m"],
            "cabe_no_lote_base": (proj_l <= LOTE_FRENTE_M
                                  and proj_c <= LOTE_FUNDO_M),
            "selo": SELO}


def mover_nivel_cobertura(modelo, nome, nova_cota_m):
    """Arquitetura escreve de volta: nivel -> parede -> acabamentos,
    piso/teto, esquadrias e cotas do telhado, GUIDs estaveis."""
    r = esquadrias.mover_nivel_esquadrias(modelo, nome, nova_cota_m)
    r["cobertura"] = sincronizar_cobertura(modelo)
    return r


def _validar(modelo, beiral_m, inclinacao_pct):
    if beiral_m is None or beiral_m < 0:
        raise ValueError(
            f"beiral_m nao pode ser negativo, recebido {beiral_m!r}")
    if inclinacao_pct is None or inclinacao_pct <= 0:
        raise ValueError(
            "inclinacao_pct deve ser positiva (telhado plano e "
            f"outro sistema, decisao do RT), recebido {inclinacao_pct!r}")
    piso = _inst(modelo, "piso-cozinha")["parametros"]
    proj_l = piso["ambiente_largura_m"] + 2 * beiral_m
    proj_c = piso["ambiente_comprimento_m"] + 2 * beiral_m
    if proj_l > LOTE_FRENTE_M or proj_c > LOTE_FUNDO_M:
        raise ValueError(
            f"projecao {proj_l:.2f}x{proj_c:.2f} m passa do "
            "lote-base 10x20 m: recusado sem clamp, posicao e "
            "recuos sao decisao do projetista/RT com certidao")


def editar_telhado(modelo, beiral_m=None, inclinacao_pct=None):
    """Nova medida mantem GUID e recalcula area inclinada,
    cumeeira, calha, rufo e cotas juntos. Fora do lote-base ou
    inclinacao nao positiva e recusado, nunca clampado; o modelo
    nao muda na recusa. Minimo de inclinacao e campo do
    fabricante/RT, nao afirmado aqui."""
    par = _inst(modelo, "telhado-cozinha")["parametros"]
    cand_beiral = beiral_m if beiral_m is not None else par["beiral_m"]
    cand_inc = (inclinacao_pct if inclinacao_pct is not None
                else par["inclinacao_pct"])
    _validar(modelo, cand_beiral, cand_inc)
    par["beiral_m"] = cand_beiral
    par["inclinacao_pct"] = cand_inc
    sincronizar_cobertura(modelo)
    return vista_cobertura(modelo)


def adicionar_cobertura(modelo, tipo, nome_instancia, parametros=None):
    """Cobertura escreve de volta no mesmo nivel; tipo fora do
    escopo e recusado (fibrocimento/concreto/manta/forro de
    beiral/claraboia do catalogo entram por aqui, sem preco
    inventado)."""
    if tipo not in ESCOPO:
        raise ValueError(f"cobertura fora do escopo: {tipo}")
    parede = disciplinas._parede(modelo)
    return modelo.inserir_familia(
        tipo, nome_instancia, parametros=parametros or {},
        nivel="cobertura", hospedeiro_guid=parede["guid"])


def vista_cobertura(modelo):
    parede = disciplinas._parede(modelo)
    sinc = sincronizar_cobertura(modelo)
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
    return {"aba": "cobertura", "modulo": "Vesta — cobertura",
            "parede_guid": parede["guid"],
            "altura_parede_m": parede["altura_m"],
            "projecao_m": sinc["projecao_m"],
            "area_projecao_m2": sinc["area_projecao_m2"],
            "area_inclinada_m2": sinc["area_inclinada_m2"],
            "desnivel_m": sinc["desnivel_m"],
            "pano_inclinado_m": sinc["pano_inclinado_m"],
            "angulo_graus": sinc["angulo_graus"],
            "cota_base_m": sinc["cota_base_m"],
            "cota_cumeeira_m": sinc["cota_cumeeira_m"],
            "cabe_no_lote_base": sinc["cabe_no_lote_base"],
            "itens": itens,
            "material_tipo_definitivo_telha": AUS,
            "rendimento_pecas_m2_fabricante": AUS,
            "inclinacao_minima_fabricante_rt": AUS,
            "estrutura_telhado_dimensionamento": AUS,
            "carga_vento": AUS,
            "manta_impermeabilizacao": AUS,
            "secao_vazao_calha": AUS,
            "diametro_condutor": AUS,
            "material_rufo_fixacao": AUS,
            "desempenho_termico_acustico": AUS,
            "posicao_beiral_recuos_certidao": AUS,
            "normas_citadas": [
                "ABNT NBR 15575 — desempenho de edificacoes "
                "habitacionais (numero e assunto; limite do RT)",
                "ABNT NBR 10844 — instalacoes prediais de aguas "
                "pluviais (numero e assunto; vazao do RT)",
                "ABNT NBR 6123 — forcas devidas ao vento em "
                "edificacoes (numero e assunto; carga do RT)",
                "ABNT NBR 7190 — projeto de estruturas de madeira, "
                "conforme aplicavel (numero e assunto; "
                "dimensionamento do RT)"],
            "triangulos_modelo_leve": cena["valor"],
            "triangulos_render": cena["detalhes"]["triangulos_render"],
            "aviso": ("Projecao, area inclinada e cotas derivadas "
                      "da medida declarada; material, rendimento, "
                      "estrutura, vento, vazao e limites sao campo "
                      "do RT/fabricante."),
            "selo": SELO}


def vista_orcamento_cobertura(modelo):
    """Saturno: quantitativo da cobertura (m2 inclinado, m, un);
    pecas de telha sem rendimento do fabricante ficam ausentes,
    preco so com fonte e data, total/BDI ausentes declarados."""
    v = vista_cobertura(modelo)
    por = {i["nome"]: i["parametros"] for i in v["itens"]}
    quantitativo = [
        {"item": "telha-ceramica",
         "quantidade": por["telhado-cozinha"]["area_inclinada_m2"],
         "unidade": "m2 inclinado (pecas ausentes: rendimento "
                    "do fabricante)",
         "preco": preco_com_fonte()},
        {"item": "cumeeira",
         "quantidade": por["cumeeira-cozinha"]["comprimento_m"],
         "unidade": "m", "preco": preco_com_fonte()},
        {"item": "calha",
         "quantidade": por["calha-cozinha"]["comprimento_m"],
         "unidade": "m (2 lados; secao ausente)",
         "preco": preco_com_fonte()},
        {"item": "condutor-pluvial",
         "quantidade": por["condutor-cozinha"]["unidades"],
         "unidade": "un (diametro ausente)",
         "comprimento_unitario_m":
             por["condutor-cozinha"]["comprimento_unitario_m"],
         "preco": preco_com_fonte()},
        {"item": "rufo",
         "quantidade": por["rufo-cozinha"]["comprimento_m"],
         "unidade": "m (4 testadas; material ausente)",
         "preco": preco_com_fonte()},
    ]
    return {"aba": "orcamento-cobertura", "modulo": "Saturno",
            "quantitativo": quantitativo,
            "total_parcial": AUS, "total_geral": AUS, "bdi": AUS,
            "aviso": ("Quantidade do modelo; preco so com fonte e "
                      "data (base importada pelo usuario, nao "
                      "embutida). Total ausente, nunca zero."),
            "selo": SELO}


def matriz_par_a_par_cobertura(modelo):
    parede = disciplinas._parede(modelo)
    pares = [
        ("cobertura", "arquitetura", guid("telhado-cozinha"),
         "telhado hospedado na parede ancorada, apoio no nivel "
         "cobertura, mesmo GUID"),
        ("arquitetura", "cobertura", parede["guid"],
         "mover nivel propaga cota base/cumeeira e condutor"),
        ("cobertura", "orcamento", guid("telhado-cozinha"),
         "area inclinada, cumeeira, calha, condutor e rufo no "
         "quantitativo Saturno (m2, m, un)"),
        ("cobertura", "piso-teto", guid("forro-cozinha"),
         "forro sob a cobertura: pe-direito livre e cota base "
         "derivam do mesmo nivel"),
        ("cobertura", "aguas-pluviais", guid("calha-cozinha"),
         "calha e condutor posicionados; secao, diametro e "
         "vazao campo do RT (Netuno)"),
        ("cobertura", "estrutura", guid("telhado-cozinha"),
         "geometria posicionada; estrutura, carga e vento "
         "campo do RT (Vulcano), sem dimensionamento afirmado"),
    ]
    conhecidos = set(modelo.paredes) | set(modelo.instancias)
    return [{"origem": o, "destino": d, "guid": g, "propaga": p,
             "guid_no_modelo": g in conhecidos, "selo": SELO}
            for o, d, g, p in pares]
