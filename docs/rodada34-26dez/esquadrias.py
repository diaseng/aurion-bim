#!/usr/bin/env python3
"""Esquadrias no federado um GUID (rodada 27).

Continuacao logica dos acabamentos: parede (rodada 25) e piso/teto
(rodada 26) ganham os vaos que os atravessam. Porta e janela
hospedadas na mesma parede ancorada a niveis (terreo->cobertura),
sem espelho: mover o nivel recalcula area liquida da parede e a
margem sobre a janela com os mesmos GUIDs; editar a janela
recalcula vao, tela, peitoril e a razao janela/piso do ambiente;
editar a largura da porta propaga para a soleira da rodada 26.

Conta a mao da medida declarada do caso ficticio, nao
especificacao: material/perfil, vidro, ferragens, vedacao,
desempenho termico/acustico, verga/contraverga, espessura da
parede, folgas, giro da folha e limites de luz/ventilacao e
acessibilidade sao ausencia declarada campo RT/fabricante. A
sobreposicao dos vaos com ceramica/ripado/pintura nao e conhecida
(posicao dos acabamentos nao declarada), entao a pintura nao e
descontada automaticamente. Norma citada por numero e assunto,
sem tabela embutida. Preco so com fonte e data; total/BDI
ausentes, nunca zero. Proxy da viewport x render separados.
Selo anteprojeto: software e ferramenta, veredito e do RT ART/RRT.
"""
from __future__ import annotations

from comum import SELO, guid, preco_com_fonte
import disciplinas
import familias
import piso_teto

AUS = "ausencia_declarada"
ESCOPO = {"porta-abrir", "porta-correr", "janela-abrir",
          "janela-maximar", "brise", "porta-pivotante",
          "porta-veneziana", "janela-correr", "janela-veneziana",
          "tela-mosquiteiro", "peitoril-pedra", "batente-porta",
          "guarnicao-esquadria"}
NOMES = ("porta-cozinha", "janela-cozinha", "peitoril-cozinha",
         "tela-cozinha")


def _inst(modelo, nome):
    return modelo.instancias[guid(nome)]


def _pos(nome, v):
    if v is None or v <= 0:
        raise ValueError(f"{nome} deve ser positivo, recebido {v!r}")


def modelo_caso_esquadrias():
    """Federado da rodada 26 + esquadrias na parede da cozinha.

    Declarado do caso ficticio (parede 3,60 m, altura 2,80 m):
    porta de abrir com vao 0,90x2,10 m a partir de 0,30 m (o mesmo
    vao da soleira da rodada 26); janela de correr 1,50x1,20 m a
    partir de 1,80 m, peitoril de 1,10 m; peitoril de pedra no
    comprimento do vao; tela mosquiteiro na area da janela.
    Nenhum material, vidro, ferragem ou desempenho e afirmado."""
    m = piso_teto.modelo_caso_piso_teto()
    parede = disciplinas._parede(m)
    m.inserir_familia(
        "porta-abrir", "porta-cozinha",
        parametros={"vao_largura_m": 0.90, "vao_altura_m": 2.10,
                    "inicio_m": 0.30, "fim_m": 1.20,
                    "area_vao_m2": round(0.90 * 2.10, 3),
                    "unidades": 1},
        nivel="terreo", hospedeiro_guid=parede["guid"])
    m.inserir_familia(
        "janela-correr", "janela-cozinha",
        parametros={"vao_largura_m": 1.50, "vao_altura_m": 1.20,
                    "inicio_m": 1.80, "fim_m": 3.30,
                    "peitoril_m": 1.10, "topo_m": 2.30,
                    "area_vao_m2": round(1.50 * 1.20, 3),
                    "unidades": 1},
        nivel="terreo", hospedeiro_guid=parede["guid"])
    m.inserir_familia(
        "peitoril-pedra", "peitoril-cozinha",
        parametros={"comprimento_m": 1.50, "largura_m": AUS,
                    "unidades": 1},
        nivel="terreo", hospedeiro_guid=parede["guid"])
    m.inserir_familia(
        "tela-mosquiteiro", "tela-cozinha",
        parametros={"area_m2": round(1.50 * 1.20, 3), "unidades": 1},
        nivel="terreo", hospedeiro_guid=parede["guid"])
    sincronizar_esquadrias(m)
    return m


def sincronizar_esquadrias(modelo):
    """Nivel/vao mudou: areas derivam da medida declarada, mesmo
    GUID. Sem clamp: vao que nao cabe na parede acusa no estado
    (cabe_na_parede) em vez de encolher."""
    parede = disciplinas._parede(modelo)
    porta = _inst(modelo, "porta-cozinha")["parametros"]
    janela = _inst(modelo, "janela-cozinha")["parametros"]
    for par in (porta, janela):
        par["fim_m"] = round(par["inicio_m"] + par["vao_largura_m"], 3)
        par["area_vao_m2"] = round(
            par["vao_largura_m"] * par["vao_altura_m"], 3)
    janela["topo_m"] = round(janela["peitoril_m"]
                             + janela["vao_altura_m"], 3)
    _inst(modelo, "peitoril-cozinha")["parametros"][
        "comprimento_m"] = janela["vao_largura_m"]
    _inst(modelo, "tela-cozinha")["parametros"]["area_m2"] = \
        janela["area_vao_m2"]
    # soleira da rodada 26 acompanha o vao da porta, mesmo GUID
    soleira = _inst(modelo, "soleira-cozinha")["parametros"]
    soleira["vao_m"] = porta["vao_largura_m"]
    soleira["area_m2"] = round(porta["vao_largura_m"]
                               * soleira["largura_m"], 3)
    vaos = round(porta["area_vao_m2"] + janela["area_vao_m2"], 3)
    piso = _inst(modelo, "piso-cozinha")["parametros"]
    rodape = _inst(modelo, "rodape-cozinha")["parametros"]
    return {"parede_guid": parede["guid"],
            "altura_parede_m": parede["altura_m"],
            "area_parede_m2": parede["area_m2"],
            "area_vaos_m2": vaos,
            "area_parede_liquida_m2": round(parede["area_m2"] - vaos, 3),
            "margem_sobre_janela_m": round(
                parede["altura_m"] - janela["topo_m"], 3),
            "janela_sobre_piso_pct": round(
                100 * janela["area_vao_m2"] / piso["area_m2"], 2),
            "rodape_liquido_derivado_m": round(
                rodape["comprimento_bruto_m"]
                - porta["vao_largura_m"], 3),
            "cabe_na_parede": (
                porta["fim_m"] <= parede["comprimento_m"]
                and janela["fim_m"] <= parede["comprimento_m"]
                and porta["vao_altura_m"] <= parede["altura_m"]
                and janela["topo_m"] <= parede["altura_m"]
                and porta["fim_m"] <= janela["inicio_m"]),
            "selo": SELO}


def mover_nivel_esquadrias(modelo, nome, nova_cota_m):
    """Arquitetura escreve de volta: nivel -> parede -> acabamentos
    de parede, piso/teto e esquadrias, GUIDs estaveis."""
    r = piso_teto.mover_nivel_piso_teto(modelo, nome, nova_cota_m)
    r["esquadrias"] = sincronizar_esquadrias(modelo)
    return r


def _validar_vao(modelo, nome, largura_m, altura_m, inicio_m,
                 peitoril_m=0.0):
    parede = disciplinas._parede(modelo)
    _pos("largura_m", largura_m)
    _pos("altura_m", altura_m)
    if inicio_m < 0 or peitoril_m < 0:
        raise ValueError("inicio/peitoril nao pode ser negativo")
    if inicio_m + largura_m > parede["comprimento_m"]:
        raise ValueError(
            f"vao termina em {inicio_m + largura_m} m, alem da "
            f"parede de {parede['comprimento_m']} m: recusado sem "
            "clamp, decisao do RT/projetista")
    if peitoril_m + altura_m > parede["altura_m"]:
        raise ValueError(
            f"topo do vao em {peitoril_m + altura_m} m, alem da "
            f"altura de {parede['altura_m']} m: recusado sem clamp, "
            "decisao do RT/projetista")
    outro = "janela-cozinha" if nome == "porta-cozinha" \
        else "porta-cozinha"
    o = _inst(modelo, outro)["parametros"]
    if inicio_m < o["fim_m"] and o["inicio_m"] < inicio_m + largura_m:
        raise ValueError(
            f"vao sobrepoe {outro} ({o['inicio_m']}-{o['fim_m']} m): "
            "recusado, posicao e decisao do projetista/RT")


def editar_janela(modelo, largura_m=None, altura_m=None,
                  inicio_m=None, peitoril_m=None):
    """Nova medida da janela mantem GUID e recalcula vao, tela,
    peitoril, parede liquida e razao janela/piso juntos. Vao fora
    da parede ou sobre a porta e recusado, nunca clampado."""
    par = _inst(modelo, "janela-cozinha")["parametros"]
    novo = {"vao_largura_m": largura_m, "vao_altura_m": altura_m,
            "inicio_m": inicio_m, "peitoril_m": peitoril_m}
    cand = {k: (v if v is not None else par[k])
            for k, v in novo.items()}
    _validar_vao(modelo, "janela-cozinha", cand["vao_largura_m"],
                 cand["vao_altura_m"], cand["inicio_m"],
                 cand["peitoril_m"])
    par.update(cand)
    sincronizar_esquadrias(modelo)
    return vista_esquadrias(modelo)


def editar_porta(modelo, largura_m=None, altura_m=None, inicio_m=None):
    """Nova medida da porta mantem GUID, propaga para a soleira da
    rodada 26 e para o rodape liquido derivado. Recusa sem clamp."""
    par = _inst(modelo, "porta-cozinha")["parametros"]
    cand = {"vao_largura_m": largura_m if largura_m is not None
            else par["vao_largura_m"],
            "vao_altura_m": altura_m if altura_m is not None
            else par["vao_altura_m"],
            "inicio_m": inicio_m if inicio_m is not None
            else par["inicio_m"]}
    _validar_vao(modelo, "porta-cozinha", cand["vao_largura_m"],
                 cand["vao_altura_m"], cand["inicio_m"])
    par.update(cand)
    sincronizar_esquadrias(modelo)
    return vista_esquadrias(modelo)


def adicionar_esquadria(modelo, tipo, nome_instancia, parametros=None):
    """Esquadria escreve de volta na mesma parede; tipo fora do
    escopo e recusado (pivotante/veneziana/batente/guarnicao do
    catalogo entram por aqui, sem preco inventado)."""
    if tipo not in ESCOPO:
        raise ValueError(f"esquadria fora do escopo: {tipo}")
    parede = disciplinas._parede(modelo)
    return modelo.inserir_familia(
        tipo, nome_instancia, parametros=parametros or {},
        nivel="terreo", hospedeiro_guid=parede["guid"])


def vista_esquadrias(modelo):
    parede = disciplinas._parede(modelo)
    sinc = sincronizar_esquadrias(modelo)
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
    return {"aba": "esquadrias", "modulo": "Vesta — esquadrias",
            "parede_guid": parede["guid"],
            "altura_parede_m": parede["altura_m"],
            "area_parede_m2": parede["area_m2"],
            "area_vaos_m2": sinc["area_vaos_m2"],
            "area_parede_liquida_m2": sinc["area_parede_liquida_m2"],
            "margem_sobre_janela_m": sinc["margem_sobre_janela_m"],
            "janela_sobre_piso_pct": sinc["janela_sobre_piso_pct"],
            "rodape_liquido_derivado_m":
                sinc["rodape_liquido_derivado_m"],
            "cabe_na_parede": sinc["cabe_na_parede"],
            "itens": itens,
            "material_perfil": AUS, "vidro_tipo_espessura": AUS,
            "ferragens_fechadura": AUS, "vedacao_estanqueidade": AUS,
            "desempenho_termico_acustico": AUS,
            "verga_contraverga_estrutura": AUS,
            "espessura_parede_folgas": AUS, "giro_folha_conflito": AUS,
            "limite_luz_ventilacao": AUS,
            "limite_acessibilidade_vao": AUS,
            "sobreposicao_vaos_acabamentos": AUS,
            "normas_citadas": [
                "ABNT NBR 10821 — esquadrias para edificacoes "
                "(numero e assunto; tabela/edicao vigente do RT)",
                "ABNT NBR 7199 — vidros na construcao civil "
                "(numero e assunto; espessura/limite do RT)",
                "ABNT NBR 15575 — desempenho de edificacoes "
                "habitacionais (numero e assunto; limite do RT)",
                "ABNT NBR 9050 — acessibilidade a edificacoes "
                "(numero e assunto; vao livre do RT)"],
            "triangulos_modelo_leve": cena["valor"],
            "triangulos_render": cena["detalhes"]["triangulos_render"],
            "aviso": ("Vao, area liquida e razao janela/piso "
                      "derivados da medida declarada; material, "
                      "vidro, ferragens, desempenho e limites sao "
                      "campo do RT/fabricante."),
            "selo": SELO}


def vista_orcamento_esquadrias(modelo):
    """Saturno: quantitativo das esquadrias (un, m, m2); preco so
    com fonte e data, total/BDI ausentes declarados."""
    v = vista_esquadrias(modelo)
    por = {i["nome"]: i["parametros"] for i in v["itens"]}
    quantitativo = [
        {"item": "porta-abrir", "quantidade": 1, "unidade": "un",
         "area_vao_m2": por["porta-cozinha"]["area_vao_m2"],
         "preco": preco_com_fonte()},
        {"item": "janela-correr", "quantidade": 1, "unidade": "un",
         "area_vao_m2": por["janela-cozinha"]["area_vao_m2"],
         "preco": preco_com_fonte()},
        {"item": "peitoril-pedra",
         "quantidade": por["peitoril-cozinha"]["comprimento_m"],
         "unidade": "m (largura ausente)",
         "preco": preco_com_fonte()},
        {"item": "tela-mosquiteiro",
         "quantidade": por["tela-cozinha"]["area_m2"],
         "unidade": "m2", "preco": preco_com_fonte()},
    ]
    return {"aba": "orcamento-esquadrias", "modulo": "Saturno",
            "quantitativo": quantitativo,
            "total_parcial": AUS, "total_geral": AUS, "bdi": AUS,
            "aviso": ("Quantidade do modelo; preco so com fonte e "
                      "data (base importada pelo usuario, nao "
                      "embutida). Total ausente, nunca zero."),
            "selo": SELO}


def matriz_par_a_par_esquadrias(modelo):
    parede = disciplinas._parede(modelo)
    pares = [
        ("esquadrias", "arquitetura", guid("janela-cozinha"),
         "porta e janela hospedadas na parede ancorada, mesmo GUID"),
        ("arquitetura", "esquadrias", parede["guid"],
         "mover nivel propaga area liquida e margem sobre a janela"),
        ("esquadrias", "orcamento", guid("porta-cozinha"),
         "vaos entram no quantitativo Saturno (un, m, m2)"),
        ("esquadrias", "piso-teto", guid("soleira-cozinha"),
         "largura da porta propaga para a soleira da rodada 26"),
        ("esquadrias", "acabamentos", guid("rodape-cozinha"),
         "rodape liquido derivado do vao da porta; sobreposicao "
         "com ceramica/ripado/pintura campo do RT"),
        ("esquadrias", "conforto-acessibilidade",
         guid("janela-cozinha"),
         "razao janela/piso derivada; limite de luz/ventilacao e "
         "vao acessivel campo do RT, sem atendimento afirmado"),
    ]
    conhecidos = set(modelo.paredes) | set(modelo.instancias)
    return [{"origem": o, "destino": d, "guid": g, "propaga": p,
             "guid_no_modelo": g in conhecidos, "selo": SELO}
            for o, d, g, p in pares]
