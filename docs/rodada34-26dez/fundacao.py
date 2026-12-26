#!/usr/bin/env python3
"""Fundacao/estrutura posicionada no federado um GUID (rodada 29).

Fecha o envelope por baixo: parede ancorada (rodada 25), piso/teto
(26), vaos (27) e cobertura (28) ganham sapatas, viga baldrame,
pilares e vigas posicionados sob/sobre o mesmo ambiente, hospedados
na mesma parede, sem espelho. Mover o nivel cobertura propaga para
parede, esquadrias, forro, telhado e altura do pilar/cota da viga
com os mesmos GUIDs; mover o terreo propaga para a cota de fundo da
sapata; editar o ambiente reflete no perimetro do baldrame e no vao
da viga na sincronizacao.

Conta a mao da medida declarada do caso ficticio, nao
dimensionamento: ambiente 3,60x2,40 m, 4 sapatas nos cantos com
lado declarado de 0,80 m e altura declarada de 0,40 m, profundidade
declarada de 1,00 m abaixo do terreo, baldrame no perimetro com
secao declarada de 0,20x0,40 m, 4 pilares com secao declarada de
0,20x0,20 m e 2 vigas no sentido do maior lado. Tudo premissa do
caso para conferir a aritmetica, nao recomendacao nem minimo de
norma. Sondagem/solo, tensao admissivel, carga, dimensionamento e
armadura, fck/concreto/aco, cobrimento, profundidade definitiva e
lencol freatico, talude/escoramento da escavacao,
impermeabilizacao do baldrame, recalque e posicao/recuos com
certidao sao ausencia declarada campo RT/geotecnia. Volume e
geometrico bruto da medida declarada (sem descontar intersecoes),
nunca quantidade de concreto especificada. Norma citada por numero
e assunto, sem tabela embutida. Preco so com fonte e data;
total/BDI ausentes, nunca zero. Proxy da viewport x render
separados. Selo anteprojeto: software e ferramenta, veredito e do
RT com ART/RRT.
"""
from __future__ import annotations

from comum import SELO, guid, preco_com_fonte
import cobertura
import disciplinas
import familias

AUS = "ausencia_declarada"
ESCOPO = {"sapata-isolada", "bloco-fundacao", "viga-baldrame",
          "estaca", "tubulao", "radier", "pilar-concreto",
          "viga-concreto"}
NOMES = ("sapata-cozinha", "baldrame-cozinha", "pilar-estrutura-cozinha",
         "viga-estrutura-cozinha")
# lote-base da regua de Lavras (dimensoes, nao posicao no lote)
LOTE_FRENTE_M, LOTE_FUNDO_M = 10.0, 20.0


def _inst(modelo, nome):
    return modelo.instancias[guid(nome)]


def modelo_caso_fundacao():
    """Federado da rodada 28 + fundacao/estrutura posicionada.

    Declarado do caso ficticio: 4 sapatas nos cantos do ambiente
    3,60x2,40 m (lado 0,80 m, altura 0,40 m, fundo 1,00 m abaixo
    do terreo), baldrame no perimetro (secao 0,20x0,40 m), 4
    pilares (secao 0,20x0,20 m, altura derivada dos niveis) e 2
    vigas no maior lado, cota no nivel cobertura. Posiciona e
    deriva; nao dimensiona, nao afirma solo, carga nem material."""
    m = cobertura.modelo_caso_cobertura()
    parede = disciplinas._parede(m)
    m.inserir_familia(
        "sapata-isolada", "sapata-cozinha",
        parametros={"unidades": 4, "lado_m": 0.80, "altura_m": 0.40,
                    "profundidade_m": 1.00},
        nivel="terreo", hospedeiro_guid=parede["guid"])
    m.inserir_familia(
        "viga-baldrame", "baldrame-cozinha",
        parametros={"secao_largura_m": 0.20, "secao_altura_m": 0.40},
        nivel="terreo", hospedeiro_guid=parede["guid"])
    m.inserir_familia(
        "pilar-concreto", "pilar-estrutura-cozinha",
        parametros={"unidades": 4, "secao_largura_m": 0.20,
                    "secao_profundidade_m": 0.20},
        nivel="terreo", hospedeiro_guid=parede["guid"])
    m.inserir_familia(
        "viga-concreto", "viga-estrutura-cozinha",
        parametros={"unidades": 2, "secao_largura_m": 0.20,
                    "secao_altura_m": 0.40},
        nivel="cobertura", hospedeiro_guid=parede["guid"])
    sincronizar_fundacao(m)
    return m


def sincronizar_fundacao(modelo):
    """Nivel/ambiente/medida mudou: geometria deriva da medida
    declarada, mesmo GUID. Sem clamp: sapata que se sobrepoe acusa
    no estado em vez de encolher."""
    parede = disciplinas._parede(modelo)
    piso = _inst(modelo, "piso-cozinha")["parametros"]
    amb_l = piso["ambiente_largura_m"]
    amb_c = piso["ambiente_comprimento_m"]
    sap = _inst(modelo, "sapata-cozinha")["parametros"]
    bal = _inst(modelo, "baldrame-cozinha")["parametros"]
    pil = _inst(modelo, "pilar-estrutura-cozinha")["parametros"]
    vig = _inst(modelo, "viga-estrutura-cozinha")["parametros"]
    area_base_unit = sap["lado_m"] ** 2
    perimetro = 2 * (amb_l + amb_c)
    sap.update({
        "ambiente_largura_m": amb_l, "ambiente_comprimento_m": amb_c,
        "area_base_unitaria_m2": round(area_base_unit, 3),
        "area_base_total_m2": round(sap["unidades"] * area_base_unit, 3),
        "volume_geometrico_bruto_m3": round(
            sap["unidades"] * area_base_unit * sap["altura_m"], 3),
        "escavacao_geometrica_bruta_m3": round(
            sap["unidades"] * area_base_unit
            * sap["profundidade_m"], 3),
        "cota_fundo_m": round(
            modelo.niveis["terreo"] - sap["profundidade_m"], 3),
        "sobrepoe_no_menor_lado": sap["lado_m"] > min(amb_l, amb_c) / 2,
    })
    bal.update({
        "comprimento_m": round(perimetro, 3),
        "volume_geometrico_bruto_m3": round(
            perimetro * bal["secao_largura_m"]
            * bal["secao_altura_m"], 3),
        "cota_topo_m": round(modelo.niveis["terreo"], 3),
    })
    pil.update({
        "altura_derivada_m": parede["altura_m"],
        "vao_maior_m": amb_l, "vao_menor_m": amb_c,
        "volume_geometrico_bruto_m3": round(
            pil["unidades"] * pil["secao_largura_m"]
            * pil["secao_profundidade_m"] * parede["altura_m"], 3),
    })
    vig.update({
        "vao_m": amb_l,
        "comprimento_total_m": round(vig["unidades"] * amb_l, 3),
        "cota_m": round(modelo.niveis["cobertura"], 3),
        "volume_geometrico_bruto_m3": round(
            vig["unidades"] * amb_l * vig["secao_largura_m"]
            * vig["secao_altura_m"], 3),
    })
    return {"parede_guid": parede["guid"],
            "altura_parede_m": parede["altura_m"],
            "ambiente_m": [amb_l, amb_c],
            "area_base_total_m2": sap["area_base_total_m2"],
            "cota_fundo_sapata_m": sap["cota_fundo_m"],
            "perimetro_baldrame_m": bal["comprimento_m"],
            "altura_pilar_m": pil["altura_derivada_m"],
            "vao_viga_m": vig["vao_m"],
            "cota_viga_m": vig["cota_m"],
            "cabe_no_lote_base": (amb_l <= LOTE_FRENTE_M
                                  and amb_c <= LOTE_FUNDO_M),
            "selo": SELO}


def mover_nivel_fundacao(modelo, nome, nova_cota_m):
    """Arquitetura escreve de volta: nivel -> parede -> acabamentos,
    piso/teto, esquadrias, cobertura e fundacao/estrutura, GUIDs
    estaveis."""
    r = cobertura.mover_nivel_cobertura(modelo, nome, nova_cota_m)
    r["fundacao"] = sincronizar_fundacao(modelo)
    return r


def _validar(modelo, lado_m, profundidade_m):
    if lado_m is None or lado_m <= 0:
        raise ValueError(
            f"lado_m da sapata deve ser positivo, recebido {lado_m!r}")
    if profundidade_m is None or profundidade_m <= 0:
        raise ValueError(
            "profundidade_m deve ser positiva (fundacao na "
            f"superficie e outro sistema, decisao do RT), "
            f"recebido {profundidade_m!r}")
    piso = _inst(modelo, "piso-cozinha")["parametros"]
    menor = min(piso["ambiente_largura_m"],
                piso["ambiente_comprimento_m"])
    if lado_m > menor / 2:
        raise ValueError(
            f"sapata de lado {lado_m:.2f} m se sobrepoe a vizinha "
            f"no menor lado do ambiente ({menor:.2f} m): recusado "
            "sem clamp, posicao e dimensionamento sao decisao "
            "do RT/geotecnia")


def editar_fundacao(modelo, sapata_lado_m=None, profundidade_m=None):
    """Nova medida declarada mantem GUID e recalcula area de base,
    volumes geometricos, escavacao e cota de fundo juntos. Sapata
    sobreposta ou profundidade nao positiva e recusada, nunca
    clampada; o modelo nao muda na recusa. Dimensionamento, solo
    e profundidade definitiva sao campo do RT/geotecnia."""
    par = _inst(modelo, "sapata-cozinha")["parametros"]
    cand_lado = (sapata_lado_m if sapata_lado_m is not None
                 else par["lado_m"])
    cand_prof = (profundidade_m if profundidade_m is not None
                 else par["profundidade_m"])
    _validar(modelo, cand_lado, cand_prof)
    par["lado_m"] = cand_lado
    par["profundidade_m"] = cand_prof
    sincronizar_fundacao(modelo)
    return vista_fundacao(modelo)


def adicionar_fundacao(modelo, tipo, nome_instancia, parametros=None):
    """Fundacao/estrutura escreve de volta no mesmo modelo; tipo
    fora do escopo e recusado (bloco/estaca/tubulao/radier do
    catalogo entram por aqui, sem dimensionamento afirmado)."""
    if tipo not in ESCOPO:
        raise ValueError(f"fundacao/estrutura fora do escopo: {tipo}")
    parede = disciplinas._parede(modelo)
    nivel = "cobertura" if tipo == "viga-concreto" else "terreo"
    return modelo.inserir_familia(
        tipo, nome_instancia, parametros=parametros or {},
        nivel=nivel, hospedeiro_guid=parede["guid"])


def vista_fundacao(modelo):
    parede = disciplinas._parede(modelo)
    sinc = sincronizar_fundacao(modelo)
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
    return {"aba": "fundacao", "modulo": "Vulcano — fundacao",
            "parede_guid": parede["guid"],
            "altura_parede_m": parede["altura_m"],
            "ambiente_m": sinc["ambiente_m"],
            "area_base_total_m2": sinc["area_base_total_m2"],
            "cota_fundo_sapata_m": sinc["cota_fundo_sapata_m"],
            "perimetro_baldrame_m": sinc["perimetro_baldrame_m"],
            "altura_pilar_m": sinc["altura_pilar_m"],
            "vao_viga_m": sinc["vao_viga_m"],
            "cota_viga_m": sinc["cota_viga_m"],
            "cabe_no_lote_base": sinc["cabe_no_lote_base"],
            "itens": itens,
            "sondagem_solo": AUS,
            "tensao_admissivel": AUS,
            "carga_estrutura": AUS,
            "dimensionamento_armadura": AUS,
            "fck_concreto_aco": AUS,
            "cobrimento": AUS,
            "profundidade_definitiva_lencol": AUS,
            "talude_escoramento_escavacao": AUS,
            "impermeabilizacao_baldrame": AUS,
            "recalque": AUS,
            "posicao_recuos_certidao": AUS,
            "normas_citadas": [
                "ABNT NBR 6122 — projeto e execucao de fundacoes "
                "(numero e assunto; solo e limite do RT/geotecnia)",
                "ABNT NBR 6118 — projeto de estruturas de concreto "
                "(numero e assunto; dimensionamento do RT)",
                "ABNT NBR 6120 — acoes para o calculo de estruturas "
                "de edificacoes (numero e assunto; carga do RT)",
                "ABNT NBR 8681 — acoes e seguranca nas estruturas "
                "(numero e assunto; verificacao do RT)",
                "ABNT NBR 15575 — desempenho de edificacoes "
                "habitacionais (numero e assunto; limite do RT)"],
            "triangulos_modelo_leve": cena["valor"],
            "triangulos_render": cena["detalhes"]["triangulos_render"],
            "aviso": ("Posicao, perimetro, vaos e cotas derivados da "
                      "medida declarada; solo, carga, "
                      "dimensionamento, armadura e limites sao "
                      "campo do RT/geotecnia."),
            "selo": SELO}


def vista_orcamento_fundacao(modelo):
    """Saturno: quantitativo da fundacao/estrutura (un, m, m2, m3
    geometrico bruto); preco so com fonte e data, total/BDI
    ausentes declarados."""
    v = vista_fundacao(modelo)
    por = {i["nome"]: i["parametros"] for i in v["itens"]}
    quantitativo = [
        {"item": "sapata-isolada",
         "quantidade": por["sapata-cozinha"]["unidades"],
         "unidade": "un (area de base total "
                    f"{por['sapata-cozinha']['area_base_total_m2']} m2; "
                    "dimensionamento ausente)",
         "preco": preco_com_fonte()},
        {"item": "viga-baldrame",
         "quantidade": por["baldrame-cozinha"]["comprimento_m"],
         "unidade": "m (secao declarada do caso; armadura ausente)",
         "preco": preco_com_fonte()},
        {"item": "pilar-concreto",
         "quantidade": por["pilar-estrutura-cozinha"]["unidades"],
         "unidade": "un (altura derivada dos niveis; secao "
                    "declarada do caso)",
         "preco": preco_com_fonte()},
        {"item": "viga-concreto",
         "quantidade": por["viga-estrutura-cozinha"]
                            ["comprimento_total_m"],
         "unidade": "m (2 vigas; vao do ambiente)",
         "preco": preco_com_fonte()},
        {"item": "escavacao-geometrica",
         "quantidade": por["sapata-cozinha"]
                            ["escavacao_geometrica_bruta_m3"],
         "unidade": "m3 geometrico bruto (talude/escoramento "
                    "ausentes)",
         "preco": preco_com_fonte()},
    ]
    return {"aba": "orcamento-fundacao", "modulo": "Saturno",
            "quantitativo": quantitativo,
            "total_parcial": AUS, "total_geral": AUS, "bdi": AUS,
            "aviso": ("Quantidade do modelo; preco so com fonte e "
                      "data (base importada pelo usuario, nao "
                      "embutida). Total ausente, nunca zero."),
            "selo": SELO}


def matriz_par_a_par_fundacao(modelo):
    parede = disciplinas._parede(modelo)
    pares = [
        ("fundacao", "arquitetura", guid("sapata-cozinha"),
         "sapatas e baldrame sob o ambiente, hospedados na parede "
         "ancorada, mesmo GUID"),
        ("arquitetura", "fundacao", parede["guid"],
         "mover nivel propaga altura do pilar, cota da viga e "
         "cota de fundo da sapata"),
        ("fundacao", "orcamento", guid("sapata-cozinha"),
         "sapatas, baldrame, pilares, vigas e escavacao no "
         "quantitativo Saturno (un, m, m3)"),
        ("fundacao", "piso-teto", guid("piso-cozinha"),
         "baldrame no perimetro do ambiente: editar o piso "
         "reflete no comprimento e no vao"),
        ("fundacao", "cobertura", guid("viga-estrutura-cozinha"),
         "viga na cota do nivel cobertura, sob o telhado "
         "posicionado; carga campo do RT"),
        ("fundacao", "terreno", guid("sapata-cozinha"),
         "cota de fundo derivada do terreo; solo, sondagem e "
         "recalque campo do RT/geotecnia (Topos)"),
    ]
    conhecidos = set(modelo.paredes) | set(modelo.instancias)
    return [{"origem": o, "destino": d, "guid": g, "propaga": p,
             "guid_no_modelo": g in conhecidos, "selo": SELO}
            for o, d, g, p in pares]
