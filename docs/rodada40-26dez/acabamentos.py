#!/usr/bin/env python3
"""Acabamentos de parede no federado um GUID (rodada 25).

Adendo do dono: ceramica, nichos, madeira ripada, rodape etc.
Familias parametricas proprias (catalogo 84 -> 92: 8 de
acabamento; ripado reusa painel-ripado da marcenaria), hospedadas
na parede ancorada a niveis do mesmo ModeloFederado das rodadas
23/24, sem espelho: mover o nivel de cobertura propaga altura e
area do ripado e da pintura com o mesmo GUID.

Geometria derivada de parametro declarado do caso ficticio
(faixa, peca, passo da ripa) e conta a mao, nao especificacao:
material/marca, especie da madeira, argamassa/impermeabilizacao,
perda/recorte, vao descontado do rodape e compatibilidade do
nicho com instalacoes/estrutura sao ausencia declarada campo
RT/fabricante. Preco so com fonte e data; total/BDI ausentes,
nunca zero. Proxy da viewport x render contados separados.
Selo anteprojeto: software e ferramenta, veredito e do RT ART/RRT.
"""
from __future__ import annotations
import math

from comum import SELO, guid, preco_com_fonte
import disciplinas
import familias
import modulos_par_a_par

AUS = "ausencia_declarada"
ESCOPO = {"revestimento-ceramico-parede", "nicho-embutido-parede",
          "painel-ripado", "rodape-parede", "pintura-parede",
          "textura-parede", "papel-parede", "boiserie-parede",
          "revestimento-pedra-parede"}
NOMES = ("ceramica-cozinha", "nicho-cozinha", "ripado-cozinha",
         "rodape-cozinha", "pintura-cozinha")


def _inst(modelo, nome):
    return modelo.instancias[guid(nome)]


def _parede(modelo):
    return disciplinas._parede(modelo)


def _pos(nome, v):
    if v is None or v <= 0:
        raise ValueError(f"{nome} deve ser positivo, recebido {v!r}")


def modelo_caso_acabamentos():
    """Mesmo federado ampliado da rodada 24 + acabamentos na parede.

    Parametros declarados do caso ficticio: faixa ceramica de
    1,50 m com peca 0,30x0,60 m; nicho 0,40x0,60x0,10 m; ripado de
    1,20 m de largura com passo declarado de 0,08 m; rodape de
    0,10 m. Nenhum material, especie ou perda e afirmado."""
    m = modulos_par_a_par.modelo_caso_ampliado()
    parede = _parede(m)
    comp, alt = parede["comprimento_m"], parede["altura_m"]
    faixa, peca_l, peca_a = 1.5, 0.30, 0.60
    area_cer = round(comp * faixa, 3)
    m.inserir_familia(
        "revestimento-ceramico-parede", "ceramica-cozinha",
        parametros={"largura_m": comp, "altura_faixa_m": faixa,
                    "peca_largura_m": peca_l, "peca_altura_m": peca_a,
                    "area_m2": area_cer,
                    "pecas_sem_perda": math.ceil(round(
                        area_cer / (peca_l * peca_a), 9))},
        nivel="terreo", hospedeiro_guid=parede["guid"])
    m.inserir_familia(
        "nicho-embutido-parede", "nicho-cozinha",
        parametros={"largura_m": 0.40, "altura_m": 0.60,
                    "profundidade_m": 0.10, "area_abertura_m2": 0.24,
                    "volume_m3": 0.024},
        nivel="terreo", hospedeiro_guid=parede["guid"])
    m.inserir_familia(
        "painel-ripado", "ripado-cozinha",
        parametros={"largura_m": 1.20, "altura_m": alt,
                    "passo_ripa_m": 0.08, "ripas": 15,
                    "area_m2": round(1.20 * alt, 3)},
        nivel="terreo", hospedeiro_guid=parede["guid"])
    m.inserir_familia(
        "rodape-parede", "rodape-cozinha",
        parametros={"comprimento_bruto_m": comp, "altura_m": 0.10,
                    "area_m2": round(comp * 0.10, 3)},
        nivel="terreo", hospedeiro_guid=parede["guid"])
    area_pint = round(parede["area_m2"] - area_cer
                      - 1.20 * alt, 3)
    m.inserir_familia(
        "pintura-parede", "pintura-cozinha",
        parametros={"area_m2": area_pint,
                    "desconto_nicho": AUS},
        nivel="terreo", hospedeiro_guid=parede["guid"])
    return m


def sincronizar_acabamentos(modelo):
    """Parede ancorada mudou (nivel): ripado e pintura derivam da
    nova altura/area, mesmo GUID; faixa ceramica e rodape (medidas
    declaradas) nao mudam sozinhos. Sem clamp: se a faixa passar
    da altura, o estado acusa em vez de encolher."""
    parede = _parede(modelo)
    rip = _inst(modelo, "ripado-cozinha")["parametros"]
    rip["altura_m"] = parede["altura_m"]
    rip["area_m2"] = round(rip["largura_m"] * parede["altura_m"], 3)
    cer = _inst(modelo, "ceramica-cozinha")["parametros"]
    pin = _inst(modelo, "pintura-cozinha")["parametros"]
    pin["area_m2"] = round(parede["area_m2"] - cer["area_m2"]
                           - rip["area_m2"], 3)
    return {"parede_guid": parede["guid"],
            "altura_parede_m": parede["altura_m"],
            "area_ripado_m2": rip["area_m2"],
            "area_pintura_m2": pin["area_m2"],
            "faixa_cabe_na_parede":
                cer["altura_faixa_m"] <= parede["altura_m"],
            "selo": SELO}


def mover_nivel_acabamentos(modelo, nome, nova_cota_m):
    """Arquitetura escreve de volta: nivel -> parede -> acabamentos
    (e estrutura da rodada 23), GUIDs estaveis."""
    r = disciplinas.mover_nivel_arquitetura(modelo, nome, nova_cota_m)
    r["acabamentos"] = sincronizar_acabamentos(modelo)
    return r


def editar_faixa_ceramica(modelo, altura_faixa_m, peca_largura_m=None,
                          peca_altura_m=None):
    """Nova faixa/peca mantem GUID e recalcula area e pecas sem
    perda. Faixa maior que a parede e recusada, nunca clampada."""
    parede = _parede(modelo)
    _pos("altura_faixa_m", altura_faixa_m)
    if altura_faixa_m > parede["altura_m"]:
        raise ValueError(
            f"faixa {altura_faixa_m} m maior que a parede de "
            f"{parede['altura_m']} m: recusado sem clamp, "
            "decisao do RT/projetista")
    par = _inst(modelo, "ceramica-cozinha")["parametros"]
    if peca_largura_m is not None:
        _pos("peca_largura_m", peca_largura_m)
        par["peca_largura_m"] = peca_largura_m
    if peca_altura_m is not None:
        _pos("peca_altura_m", peca_altura_m)
        par["peca_altura_m"] = peca_altura_m
    par["altura_faixa_m"] = altura_faixa_m
    par["area_m2"] = round(par["largura_m"] * altura_faixa_m, 3)
    par["pecas_sem_perda"] = math.ceil(round(
        par["area_m2"] / (par["peca_largura_m"]
                          * par["peca_altura_m"]), 9))
    sincronizar_acabamentos(modelo)
    return vista_acabamentos(modelo)


def adicionar_acabamento(modelo, tipo, nome_instancia, parametros=None):
    """Acabamento escreve de volta na mesma parede; tipo fora do
    escopo de parede e recusado (textura/papel/boiserie/pedra do
    catalogo entram por aqui, sem preco inventado)."""
    if tipo not in ESCOPO:
        raise ValueError(f"acabamento fora do escopo: {tipo}")
    parede = _parede(modelo)
    return modelo.inserir_familia(
        tipo, nome_instancia, parametros=parametros or {},
        nivel="terreo", hospedeiro_guid=parede["guid"])


def vista_acabamentos(modelo):
    parede = _parede(modelo)
    itens = []
    for nome in NOMES:
        i = _inst(modelo, nome)
        itens.append({"nome": i["nome"], "tipo": i["tipo"],
                      "guid": i["guid"],
                      "hospedeiro_guid": i["hospedeiro_guid"],
                      "parametros": dict(i["parametros"]),
                      "triangulos_modelo_leve":
                          i["triangulos_modelo_leve"],
                      "triangulos_render": i["triangulos_render"]})
    cena = familias.orcamento_cena(
        [_inst(modelo, n) for n in NOMES])
    return {"aba": "acabamentos", "modulo": "Vesta — acabamentos",
            "parede_guid": parede["guid"],
            "altura_parede_m": parede["altura_m"],
            "area_parede_m2": parede["area_m2"],
            "itens": itens,
            "material_marca": AUS, "especie_madeira_ripado": AUS,
            "argamassa_impermeabilizacao": AUS,
            "perda_recorte_pct": AUS,
            "vaos_descontados_rodape": AUS,
            "compatibilidade_nicho_instalacoes_estrutura": AUS,
            "triangulos_modelo_leve": cena["valor"],
            "triangulos_render": cena["detalhes"]["triangulos_render"],
            "aviso": ("Area e pecas derivadas da medida declarada; "
                      "material, especie, perda e compatibilidade "
                      "sao campo do RT/fabricante."),
            "selo": SELO}


def vista_orcamento_acabamentos(modelo):
    """Saturno: quantitativo dos acabamentos (m2, m, pecas, un);
    preco so com fonte e data, total/BDI ausentes declarados."""
    v = vista_acabamentos(modelo)
    por_nome = {i["nome"]: i["parametros"] for i in v["itens"]}
    quantitativo = [
        {"item": "revestimento-ceramico-parede",
         "quantidade": por_nome["ceramica-cozinha"]["area_m2"],
         "unidade": "m2",
         "pecas_sem_perda":
             por_nome["ceramica-cozinha"]["pecas_sem_perda"],
         "preco": preco_com_fonte()},
        {"item": "nicho-embutido-parede", "quantidade": 1,
         "unidade": "un", "preco": preco_com_fonte()},
        {"item": "painel-ripado",
         "quantidade": por_nome["ripado-cozinha"]["area_m2"],
         "unidade": "m2", "ripas": por_nome["ripado-cozinha"]["ripas"],
         "preco": preco_com_fonte()},
        {"item": "rodape-parede",
         "quantidade": por_nome["rodape-cozinha"]
         ["comprimento_bruto_m"],
         "unidade": "m (bruto, vaos ausentes)",
         "preco": preco_com_fonte()},
        {"item": "pintura-parede",
         "quantidade": por_nome["pintura-cozinha"]["area_m2"],
         "unidade": "m2", "preco": preco_com_fonte()},
    ]
    return {"aba": "orcamento-acabamentos", "modulo": "Saturno",
            "quantitativo": quantitativo,
            "total_parcial": AUS, "total_geral": AUS, "bdi": AUS,
            "aviso": ("Quantidade do modelo; preco so com fonte e "
                      "data (base importada pelo usuario, nao "
                      "embutida). Total ausente, nunca zero."),
            "selo": SELO}


def matriz_par_a_par_acabamentos(modelo):
    parede = _parede(modelo)
    pares = [
        ("acabamentos", "arquitetura", guid("ceramica-cozinha"),
         "ceramica hospedada na parede ancorada, mesmo GUID"),
        ("arquitetura", "acabamentos", parede["guid"],
         "mover nivel propaga altura/area do ripado e da pintura"),
        ("acabamentos", "orcamento", guid("ripado-cozinha"),
         "area e ripas entram no quantitativo Saturno"),
        ("acabamentos", "instalacoes", guid("nicho-cozinha"),
         "nicho na mesma parede da tomada/ponto de agua: "
         "compatibilidade campo do RT, sem clash afirmado"),
        ("acabamentos", "marcenaria", guid("ripado-cozinha"),
         "ripado e familia da marcenaria, dados todos os modulos"),
    ]
    conhecidos = set(modelo.paredes) | set(modelo.instancias)
    return [{"origem": o, "destino": d, "guid": g, "propaga": p,
             "guid_no_modelo": g in conhecidos, "selo": SELO}
            for o, d, g, p in pares]
