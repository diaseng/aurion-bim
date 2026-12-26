#!/usr/bin/env python3
"""Abas de disciplina no mesmo modelo federado (rodada 23, P1).

Proximo passo nomeado na rodada 22: ligar as demais abas de
disciplina ao mesmo modelo e familias instanciadas par a par entre
modulos. Aqui Arquitetura (Vesta), Estrutura (Vulcano),
Instalacoes (Jupiter/Netuno), Terreno (Topos/Flora) e Orcamento
(Saturno) leem e escrevem no MESMO ModeloFederado: um GUID por
parede/instancia, parede ancorada a niveis, sem espelho por aba.
Editar num modulo reflete nos demais sem reeditar e sem trocar
identidade — provado em tests/test_rodada23.py par a par.

Limites honestos: estrutura nao dimensiona (secao, material, carga
e fundacao sao campo do RT); instalacoes nao inventam carga/vazao
(campo do RT/fabricante); orcamento entrega quantidade e preco so
com fonte e data, total sem fonte fica ausente declarado (nunca
zero disfarcado), BDI e campo do RT/usuario. Norma citada por
numero/assunto, tabela licenciada nao embutida. Lavras na regua:
10x20 so unifamiliar/popular; multifamiliar pede 300 m2/12 m.
Modelo leve (proxy) contado na viewport, modelagem real so no
render. Selo de anteprojeto: software e ferramenta, veredito e do
responsavel tecnico habilitado com ART/RRT.
"""
from __future__ import annotations

from comum import N, SELO, guid, preco_com_fonte
from federado import ModeloFederado, lavras_regua
import familias
import geo_familias

AUS = "ausencia_declarada"
ABAS = ("arquitetura", "estrutura", "instalacoes", "terreno",
        "orcamento")


def modelo_caso():
    """Um modelo so para todas as abas, caso ficticio rotulado.

    Parede da cozinha ancorada terreo->cobertura, modulos de
    cozinha hospedados nela, pilar/viga da estrutura hospedados na
    mesma parede, tomada e ponto de agua das instalacoes hospedados
    nela, geo/biblioteca no lote — tudo no mesmo federado."""
    m = ModeloFederado("casa ficticia lote 10x20 declive")
    m.precos_saturno = {}  # item -> preco com fonte/data (Saturno)
    m.definir_nivel("terreo", 0.0)
    m.definir_nivel("cobertura", 2.8)
    parede = m.parede_ancorada("parede-cozinha", 3.6,
                               "terreo", "cobertura")
    m.inserir_modulo_cozinha("balcao_pia", "pia-cozinha", 1200,
                             parede["guid"])
    m.inserir_modulo_cozinha("balcao_gaveteiro", "gaveteiro-cozinha",
                             600, parede["guid"])
    m.inserir_modulo_cozinha("aereo_portas", "aereo-cozinha", 800,
                             parede["guid"])
    # estrutura: familias proprias hospedadas na parede/levels;
    # secao/material/carga nao sao afirmados (campo do RT)
    m.inserir_familia("pilar-madeira", "pilar-cozinha",
                      parametros={"altura_derivada_m": parede["altura_m"]},
                      nivel="terreo", hospedeiro_guid=parede["guid"])
    m.inserir_familia("viga-madeira", "viga-cobertura-cozinha",
                      parametros={"vao_m": parede["comprimento_m"]},
                      nivel="cobertura", hospedeiro_guid=parede["guid"])
    # instalacoes: pontos hospedados na mesma parede; carga/vazao
    # so com RT/fabricante, aqui ausentes declaradas
    m.inserir_familia("tomada", "tomada-cozinha", nivel="terreo",
                      hospedeiro_guid=parede["guid"])
    m.inserir_familia("ponto-agua", "ponto-agua-pia", nivel="terreo",
                      hospedeiro_guid=parede["guid"])
    geo_familias.caso_geo(m)
    return m


def _parede(modelo):
    return modelo.paredes[guid("parede-cozinha")]


def _hospedados(modelo, hospedeiro_guid):
    return sorted((i for i in modelo.instancias.values()
                   if i.get("hospedeiro_guid") == hospedeiro_guid),
                  key=lambda i: i["nome"])


def sincronizar_estrutura(modelo):
    """Estrutura le os niveis/parede do federado: altura do pilar
    deriva dos niveis e vao da viga do comprimento da parede.
    Chamada apos mover nivel; GUIDs nao mudam."""
    parede = _parede(modelo)
    pilar = modelo.instancias[guid("pilar-cozinha")]
    viga = modelo.instancias[guid("viga-cobertura-cozinha")]
    pilar["parametros"]["altura_derivada_m"] = parede["altura_m"]
    viga["parametros"]["vao_m"] = parede["comprimento_m"]
    return {"pilar_guid": pilar["guid"], "viga_guid": viga["guid"],
            "altura_pilar_m": parede["altura_m"],
            "vao_viga_m": parede["comprimento_m"], "selo": SELO}


def mover_nivel_arquitetura(modelo, nome, nova_cota_m):
    """Arquitetura escreve de volta: mover o nivel propaga para
    parede ancorada e estrutura, mesmo GUID em todas as abas."""
    r = modelo.mover_nivel(nome, nova_cota_m)
    r["estrutura"] = sincronizar_estrutura(modelo)
    return r


def vista_arquitetura(modelo):
    parede = _parede(modelo)
    hospedados = _hospedados(modelo, parede["guid"])
    return {"aba": "arquitetura", "modulo": "Vesta",
            "parede_guid": parede["guid"],
            "niveis": dict(modelo.niveis),
            "altura_parede_m": parede["altura_m"],
            "area_parede_m2": parede["area_m2"],
            "comprimento_parede_m": parede["comprimento_m"],
            "espessura_m": parede["espessura_m"] or AUS,
            "hospedados": [{"nome": i["nome"], "tipo": i["tipo"],
                            "guid": i["guid"]} for i in hospedados],
            "selo": SELO}


def vista_estrutura(modelo):
    parede = _parede(modelo)
    pilar = modelo.instancias[guid("pilar-cozinha")]
    viga = modelo.instancias[guid("viga-cobertura-cozinha")]
    return {"aba": "estrutura", "modulo": "Vulcano",
            "parede_guid": parede["guid"],
            "altura_parede_m": parede["altura_m"],
            "area_parede_m2": parede["area_m2"],
            "pilar": {"nome": pilar["nome"], "guid": pilar["guid"],
                      "hospedeiro_guid": pilar["hospedeiro_guid"],
                      "altura_derivada_m":
                          pilar["parametros"]["altura_derivada_m"]},
            "viga": {"nome": viga["nome"], "guid": viga["guid"],
                     "hospedeiro_guid": viga["hospedeiro_guid"],
                     "vao_m": viga["parametros"]["vao_m"]},
            "secao": AUS, "material": AUS, "carga": AUS,
            "fundacao": AUS,
            "norma": N["madeira"],
            "aviso": ("Estrutura aqui posiciona e deriva dos niveis; "
                      "dimensionamento e veredito do RT com ART/RRT."),
            "selo": SELO}


def estrutura_adicionar_apoio(modelo, nome_instancia):
    """Estrutura escreve de volta: novo apoio hospedado na parede
    aparece em Arquitetura (hospedados) e no Orcamento
    (quantidade), com GUID proprio estavel."""
    parede = _parede(modelo)
    return modelo.inserir_familia(
        "pilar-madeira", nome_instancia,
        parametros={"altura_derivada_m": parede["altura_m"]},
        nivel="terreo", hospedeiro_guid=parede["guid"])


def vista_instalacoes(modelo):
    parede = _parede(modelo)
    pontos = [i for i in _hospedados(modelo, parede["guid"])
              if i.get("categoria") in ("eletrica", "hidraulica")]
    return {"aba": "instalacoes", "modulos": ["Jupiter", "Netuno"],
            "parede_guid": parede["guid"],
            "pontos": [{"nome": i["nome"], "tipo": i["tipo"],
                        "categoria": i["categoria"],
                        "guid": i["guid"],
                        "hospedeiro_guid": i["hospedeiro_guid"]}
                       for i in pontos],
            "total_pontos": len(pontos),
            "carga_eletrica": AUS, "vazao_agua": AUS,
            "quadro_distribuicao": AUS,
            "aviso": ("Ponto posicionado nao e circuito nem ramal "
                      "dimensionado: carga, vazao e protecao sao "
                      "campo do RT/fabricante."),
            "selo": SELO}


def instalacoes_adicionar_ponto(modelo, tipo, nome_instancia):
    """Instalacoes escrevem de volta: ponto novo hospedado na
    parede entra em Arquitetura e na quantidade do Orcamento.
    Tipo fora de eletrica/hidraulica e recusado, sem encolher."""
    tipos = {n: c for n, c, _l, _r in familias.CATALOGO}
    if tipos.get(tipo) not in ("eletrica", "hidraulica"):
        raise ValueError(f"ponto de instalacao invalido: {tipo}")
    parede = _parede(modelo)
    return modelo.inserir_familia(tipo, nome_instancia, nivel="terreo",
                                  hospedeiro_guid=parede["guid"])


def vista_terreno(modelo):
    geo = [i for i in modelo.instancias.values() if "geo" in i]
    return {"aba": "terreno", "modulos": ["Topos", "Flora"],
            "lote": geo_familias.LOTE,
            "instancias": [{"nome": i["nome"], "tipo": i["tipo"],
                            "guid": i["guid"],
                            "x_m": i["geo"]["x_m"],
                            "y_m": i["geo"]["y_m"],
                            "distancia_casa_m":
                                i["geo"]["distancia_casa_m"]}
                           for i in sorted(geo, key=lambda i: i["nome"])],
            "lavras_unifamiliar": lavras_regua("unifamiliar", 10, 20),
            "lavras_multifamiliar": lavras_regua(
                "multifamiliar", 10, 20,
                certidao_rt="ficticia do caso"),
            "osm": geo_familias.registro_osm(),
            "certidao_zoneamento": AUS,
            "selo": SELO}


def vista_orcamento(modelo):
    """Saturno le o federado inteiro: quantidade por tipo, area da
    parede ancorada e chapa da cozinha derivadas do modelo. Preco
    so com fonte e data; sem fonte o total fica ausente declarado,
    nunca zero. BDI ausente (campo do RT/usuario)."""
    parede = _parede(modelo)
    quantidades = {}
    for i in modelo.instancias.values():
        quantidades[i["tipo"]] = quantidades.get(i["tipo"], 0) + 1
    chapa = round(sum(i.get("area_chapa_m2", 0)
                      for i in modelo.instancias.values()), 3)
    precos = getattr(modelo, "precos_saturno", {})
    itens_com_preco = {k: v for k, v in precos.items()
                       if v["estado"] == "com_fonte_e_data"}
    total_parcial = None
    if itens_com_preco:
        total_parcial = round(sum(
            v["preco"] * quantidades.get(k, 0)
            for k, v in itens_com_preco.items()), 2)
    cena = familias.orcamento_cena(list(modelo.instancias.values()))
    return {"aba": "orcamento", "modulo": "Saturno",
            "parede_guid": parede["guid"],
            "area_parede_m2": parede["area_m2"],
            "area_chapa_cozinha_m2": chapa,
            "quantidades": dict(sorted(quantidades.items())),
            "total_instancias": len(modelo.instancias),
            "precos": precos,
            "itens_com_preco": sorted(itens_com_preco),
            "total_parcial": total_parcial if total_parcial is not None
                             else AUS,
            "total_geral": AUS,
            "bdi": AUS,
            "preco_sem_fonte": preco_com_fonte(),
            "triangulos_modelo_leve": cena["valor"],
            "triangulos_render": cena["detalhes"]["triangulos_render"],
            "aviso": ("Quantidade do modelo; preco so com fonte e "
                      "data (base importada pelo usuario, nao "
                      "embutida). Total parcial nao e preco da obra."),
            "selo": SELO}


def orcamento_registrar_preco(modelo, tipo, preco=None, fonte=None,
                              data=None):
    """Saturno escreve de volta so com fonte e data: sem elas,
    recusa e nada muda no modelo."""
    registro = preco_com_fonte(preco, fonte, data)
    if registro["estado"] != "com_fonte_e_data":
        raise ValueError("preco sem fonte e data recusado: "
                         "quantidade fica, preco ausente declarado")
    if not hasattr(modelo, "precos_saturno"):
        modelo.precos_saturno = {}
    modelo.precos_saturno[tipo] = registro
    return registro


def matriz_par_a_par(modelo):
    """Pares origem->destino com o GUID compartilhado que prova
    que as abas falam do mesmo elemento, nao de copias."""
    parede = _parede(modelo)
    pares = [
        ("arquitetura", "estrutura", parede["guid"],
         "nivel/parede ancorada -> altura do pilar e vao da viga"),
        ("arquitetura", "orcamento", parede["guid"],
         "area da parede -> quantidade do Saturno"),
        ("estrutura", "arquitetura", guid("pilar-cozinha"),
         "apoio hospedado aparece nos hospedados da parede"),
        ("estrutura", "orcamento", guid("pilar-cozinha"),
         "apoio entra na quantidade por tipo"),
        ("instalacoes", "arquitetura", guid("tomada-cozinha"),
         "ponto hospedado aparece nos hospedados da parede"),
        ("instalacoes", "orcamento", guid("ponto-agua-pia"),
         "ponto entra na quantidade por tipo"),
        ("terreno", "orcamento", guid("arvore-fundo"),
         "instancia geo entra na quantidade, especie ausente"),
        ("arquitetura", "instalacoes", parede["guid"],
         "parede hospedeira dos pontos, mesmo GUID"),
    ]
    conhecidos = set(modelo.paredes) | set(modelo.instancias)
    return [{"origem": o, "destino": d, "guid": g, "propaga": p,
             "guid_no_modelo": g in conhecidos, "selo": SELO}
            for o, d, g, p in pares]


def vistas(modelo):
    return {"arquitetura": vista_arquitetura(modelo),
            "estrutura": vista_estrutura(modelo),
            "instalacoes": vista_instalacoes(modelo),
            "terreno": vista_terreno(modelo),
            "orcamento": vista_orcamento(modelo)}
