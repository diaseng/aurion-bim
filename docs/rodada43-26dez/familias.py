#!/usr/bin/env python3
"""Biblioteca de familias ampliada (rodada 20): das 56 da rodada 18
para 84, com as categorias novas de terreno, cozinha detalhada,
ferragens, eletros e drenagem. Toda familia carrega dados para
todos os modulos (peso, carga eletrica, agua, solar, sombra,
quantidade, manutencao...), modelo leve contado na viewport e
modelagem real so no render final.

Licenca propria procedural do Aurion; familia de terceiro so um
candidato por vez com licenca auditada e registrada (nenhuma nesta
rodada). 3D Warehouse/SketchUp segue integracao oficial futura, nao
fonte de modelo embutido. Dado sem fonte: ausencia_declarada.
Preco nao entra na familia: quantidade vai ao Saturno, preco so
com fonte e data.
"""
from __future__ import annotations
from comum import N, SELO, _aus, _r, guid, preco_com_fonte

MOD = "biblioteca_familias"
AUS = "ausencia_declarada"
LICENCA = "propria procedural Aurion; sem modelo/textura de terceiro"

CAMPOS_TODOS_MODULOS = [
    "vesta_geometria", "vulcano_peso_kg", "jupiter_carga_w",
    "netuno_pontos_agua", "apolo_ganho_solar_w", "saturno_quantidade",
    "flora_sombra_pct", "naiade_interface", "mep_vazao_m3h",
    "ergonomia_acessibilidade", "termico", "varanda", "madeira",
    "steel_frame", "incendio", "acustico", "manutencao",
    "topos_terreno", "cozinha_marcenaria",
]

# nome, categoria, parametros declarados, triangulos leve, render
_BASE_56 = [
    ("balcao-cozinha", "cozinha", 240, 18000), ("aereo-cozinha", "cozinha", 200, 14000),
    ("torre-forno", "cozinha", 260, 22000), ("gaveteiro", "cozinha", 220, 16000),
    ("bancada-pedra", "cozinha", 60, 4000), ("ilha-cozinha", "cozinha", 300, 24000),
    ("guarda-roupa", "marcenaria", 320, 26000), ("closet-modular", "marcenaria", 420, 34000),
    ("estante", "marcenaria", 260, 15000), ("painel-ripado", "marcenaria", 180, 30000),
    ("porta-abrir", "esquadria", 90, 6000), ("porta-correr", "esquadria", 110, 8000),
    ("janela-abrir", "esquadria", 130, 9000), ("janela-maximar", "esquadria", 120, 8000),
    ("brise", "esquadria", 200, 20000), ("box-vidro", "banheiro", 80, 5000),
    ("bancada-banheiro", "banheiro", 140, 10000), ("vaso-sanitario", "banheiro", 160, 14000),
    ("chuveiro", "banheiro", 70, 6000), ("escada-reta", "circulacao", 240, 12000),
    ("guarda-corpo-vidro", "varanda", 90, 7000), ("pergolado-madeira", "varanda", 300, 28000),
    ("deck-madeira", "varanda", 120, 16000), ("viga-madeira", "madeira", 24, 2000),
    ("pilar-madeira", "madeira", 24, 2000), ("trelica-madeira", "madeira", 220, 14000),
    ("montante-steel-frame", "steel-frame", 36, 3000),
    ("guia-steel-frame", "steel-frame", 24, 2000),
    ("painel-steel-frame", "steel-frame", 160, 12000),
    ("telha-ceramica", "cobertura", 100, 40000), ("telha-metalica", "cobertura", 60, 8000),
    ("calha", "cobertura", 40, 3000), ("luminaria-pendente", "eletrica", 60, 5000),
    ("spot-embutido", "eletrica", 40, 3000), ("tomada", "eletrica", 20, 1200),
    ("quadro-distribuicao", "eletrica", 80, 6000), ("ponto-agua", "hidraulica", 20, 1200),
    ("caixa-dagua", "hidraulica", 90, 6000), ("painel-solar", "solar", 50, 4000),
    ("aquecedor-solar", "solar", 110, 8000), ("piscina-retangular", "piscina", 200, 20000),
    ("deck-piscina", "piscina", 120, 16000), ("arvore-generica", "flora", 320, 48000),
    ("arbusto", "flora", 140, 18000), ("gramado", "flora", 40, 30000),
    ("canteiro", "flora", 80, 12000), ("banco-urbano", "urbano", 90, 7000),
    ("poste-iluminacao", "urbano", 70, 5000), ("quadra-poliesportiva", "clube", 100, 9000),
    ("sofa", "mobiliario", 280, 30000), ("mesa-jantar", "mobiliario", 160, 14000),
    ("cama-casal", "mobiliario", 200, 18000), ("elevador", "edificio", 180, 12000),
    ("escada-edificio", "edificio", 240, 12000),
    ("vaga-estacionamento", "edificio", 30, 1500),
    ("nucleo-circulacao", "edificio", 320, 20000),
]
# novas da rodada 20: terreno, cozinha detalhada, ferragens, eletros,
# drenagem e acessibilidade
_NOVAS_28 = [
    ("muro-arrimo", "terreno", 120, 9000), ("talude-bancada", "terreno", 160, 12000),
    ("estrada-interna", "terreno", 80, 6000), ("escada-terreno", "terreno", 240, 14000),
    ("valeta-drenagem", "terreno", 60, 4000), ("plato-terreno", "terreno", 100, 8000),
    ("cerca-viva", "terreno", 200, 24000), ("portao-entrada", "terreno", 140, 10000),
    ("balcao-canto-l", "cozinha", 380, 26000), ("aereo-canto-l", "cozinha", 300, 20000),
    ("gaveteiro-talheres", "cozinha", 360, 24000), ("porta-temperos", "cozinha", 180, 9000),
    ("lixeira-embutida", "cozinha", 200, 10000), ("despensa", "cozinha", 400, 28000),
    ("adega", "cozinha", 300, 20000), ("banco-americano", "cozinha", 260, 18000),
    ("dobradica", "ferragem", 30, 2000), ("par-corredica", "ferragem", 40, 2500),
    ("puxador", "ferragem", 24, 1500), ("amortecedor-porta", "ferragem", 20, 1200),
    ("cooktop-nicho", "eletro", 220, 12000), ("coifa-nicho", "eletro", 200, 11000),
    ("geladeira-nicho", "eletro", 260, 16000), ("forno-nicho", "eletro", 240, 14000),
    ("microondas-nicho", "eletro", 160, 10000), ("lava-loucas-nicho", "eletro", 220, 13000),
    ("rampa-acessivel", "acessibilidade", 160, 9000),
    ("piso-tatil-trecho", "acessibilidade", 60, 5000),
]
# novas da rodada 25: acabamentos de parede (adendo do dono)
_NOVAS_25 = [
    ("revestimento-ceramico-parede", "acabamento", 120, 24000),
    ("nicho-embutido-parede", "acabamento", 90, 9000),
    ("rodape-parede", "acabamento", 60, 6000),
    ("pintura-parede", "acabamento", 40, 4000),
    ("textura-parede", "acabamento", 80, 16000),
    ("papel-parede", "acabamento", 50, 8000),
    ("boiserie-parede", "acabamento", 140, 18000),
    ("revestimento-pedra-parede", "acabamento", 160, 32000),
]
# novas da rodada 26: acabamentos de piso e teto/forro
_NOVAS_26 = [
    ("piso-ceramico", "acabamento", 100, 20000),
    ("piso-porcelanato", "acabamento", 110, 22000),
    ("piso-madeira", "acabamento", 130, 26000),
    ("piso-vinilico", "acabamento", 70, 12000),
    ("soleira-pedra", "acabamento", 40, 6000),
    ("forro-gesso", "acabamento", 90, 14000),
    ("forro-pvc", "acabamento", 60, 9000),
    ("sanca-gesso", "acabamento", 80, 16000),
]
# novas da rodada 27: esquadrias (porta/janela e complementos)
_NOVAS_27 = [
    ("porta-pivotante", "esquadria", 100, 7000),
    ("porta-veneziana", "esquadria", 120, 9000),
    ("janela-correr", "esquadria", 140, 10000),
    ("janela-veneziana", "esquadria", 150, 11000),
    ("tela-mosquiteiro", "esquadria", 60, 7000),
    ("peitoril-pedra", "esquadria", 40, 5000),
    ("batente-porta", "esquadria", 50, 4000),
    ("guarnicao-esquadria", "esquadria", 45, 3500),
]
# novas da rodada 28: cobertura/telhado e complementos
_NOVAS_R28 = [
    ("telha-fibrocimento", "cobertura", 70, 9000),
    ("telha-concreto", "cobertura", 110, 36000),
    ("cumeeira", "cobertura", 50, 6000),
    ("rufo", "cobertura", 40, 4000),
    ("condutor-pluvial", "cobertura", 36, 4500),
    ("manta-subcobertura", "cobertura", 30, 3000),
    ("forro-beiral", "cobertura", 60, 8000),
    ("claraboia", "cobertura", 90, 12000),
]
# novas da rodada 29: fundacao e estrutura posicionada
_NOVAS_R29 = [
    ("sapata-isolada", "estrutura", 48, 6000),
    ("bloco-fundacao", "estrutura", 44, 5500),
    ("viga-baldrame", "estrutura", 60, 8000),
    ("estaca", "estrutura", 36, 5000),
    ("tubulao", "estrutura", 52, 7000),
    ("radier", "estrutura", 70, 10000),
    ("pilar-concreto", "estrutura", 36, 5000),
    ("viga-concreto", "estrutura", 44, 6500),
]
# novas da rodada 30: laje/forro estrutural posicionada
_NOVAS_R30 = [
    ("laje-macica", "estrutura", 40, 5000),
    ("laje-trelicada", "estrutura", 90, 14000),
    ("vigota-pre-fabricada", "estrutura", 36, 4500),
    ("laje-alveolar", "estrutura", 70, 9000),
    ("laje-nervurada", "estrutura", 110, 16000),
    ("laje-steel-deck", "estrutura", 60, 8000),
    ("abertura-laje", "estrutura", 30, 3500),
    ("escoramento-laje", "estrutura", 80, 10000),
]
# novas da rodada 31: escada interna posicionada
_NOVAS_R31 = [
    ("escada-interna-reta", "circulacao", 240, 12000),
    ("escada-interna-l", "circulacao", 280, 14000),
    ("escada-interna-u", "circulacao", 320, 16000),
    ("escada-caracol", "circulacao", 300, 15000),
    ("degrau-escada", "circulacao", 36, 3000),
    ("patamar-escada", "circulacao", 60, 5000),
    ("corrimao-escada", "circulacao", 90, 7000),
    ("guarda-corpo-escada", "circulacao", 110, 8000),
]
# novas da rodada 32: rampa de acesso/acessibilidade posicionada
_NOVAS_R32 = [
    ("rampa-acesso-reta", "circulacao", 220, 11000),
    ("rampa-acesso-l", "circulacao", 260, 13000),
    ("rampa-acesso-u", "circulacao", 300, 15000),
    ("patamar-rampa", "circulacao", 60, 5000),
    ("corrimao-rampa", "circulacao", 90, 7000),
    ("guarda-corpo-rampa", "circulacao", 110, 8000),
    ("piso-tatil-alerta", "circulacao", 30, 2000),
    ("piso-tatil-direcional", "circulacao", 30, 2000),
]
CATALOGO = (_BASE_56 + _NOVAS_28 + _NOVAS_25 + _NOVAS_26
            + _NOVAS_27 + _NOVAS_R28 + _NOVAS_R29 + _NOVAS_R30
            + _NOVAS_R31 + _NOVAS_R32)

def catalogo():
    familias = []
    for nome, categoria, leve, render in CATALOGO:
        dados = {c: AUS for c in CAMPOS_TODOS_MODULOS}
        dados["vesta_geometria"] = "parametrizada, faixa declarada"
        dados["saturno_quantidade"] = "quantidade sem preco"
        familias.append({
            "nome": nome, "categoria": categoria, "guid_tipo": guid(nome),
            "dados_todos_modulos": dados,
            "triangulos_modelo_leve": leve, "triangulos_render": render,
            "reducao_pct": round(100 * (1 - leve / render), 2),
            "licenca": LICENCA, "preco": preco_com_fonte(), "selo": SELO})
    return {"familias": familias, "total": len(familias),
            "novas_rodada20": len(_NOVAS_28), "novas_rodada25": len(_NOVAS_25), "novas_rodada26": len(_NOVAS_26), "novas_rodada27": len(_NOVAS_27), "novas_rodada28": len(_NOVAS_R28), "novas_rodada29": len(_NOVAS_R29), "novas_rodada30": len(_NOVAS_R30), "novas_rodada31": len(_NOVAS_R31), "novas_rodada32": len(_NOVAS_R32),
            "categorias": sorted({f["categoria"] for f in familias}),
            "regra": ("modelo leve contado na viewport, modelagem real "
                      "so no render; licenca propria procedural, "
                      "terceiro so auditado um por vez; preco so "
                      "Saturno com fonte e data"),
            "selo": SELO}

def instanciar(nome_tipo, nome_instancia, parametros=None, dados=None,
               nivel=None, hospedeiro_guid=None):
    """Instancia no modelo federado: GUID estavel pelo nome da
    instancia, o mesmo em todos os modulos; dado nao declarado sai
    ausencia_declarada campo a campo."""
    tipos = {n: (c, leve, render) for n, c, leve, render in CATALOGO}
    if nome_tipo not in tipos:
        raise ValueError(f"familia fora do catalogo proprio: {nome_tipo}")
    categoria, leve, render = tipos[nome_tipo]
    dados = dados or {}
    completos = {c: dados.get(c, AUS) for c in CAMPOS_TODOS_MODULOS}
    completos.setdefault("vesta_geometria", "parametrizada, faixa declarada")
    if completos["vesta_geometria"] == AUS:
        completos["vesta_geometria"] = "parametrizada, faixa declarada"
    if completos["saturno_quantidade"] == AUS:
        completos["saturno_quantidade"] = "quantidade sem preco"
    return {"nome": nome_instancia, "tipo": nome_tipo,
            "categoria": categoria, "guid": guid(nome_instancia),
            "parametros": parametros or {}, "dados": completos,
            "nivel": nivel, "hospedeiro_guid": hospedeiro_guid,
            "triangulos_modelo_leve": leve, "triangulos_render": render,
            "campos_ausentes": [c for c, v in completos.items() if v == AUS],
            "licenca": LICENCA, "selo": SELO}

def orcamento_cena(instancias, orcamento_triangulos_rt=None):
    """Soma do modelo leve da cena contra orcamento declarado;
    render contado a parte, nunca misturado na viewport."""
    leve = sum(i["triangulos_modelo_leve"] for i in instancias)
    render = sum(i["triangulos_render"] for i in instancias)
    estado = "calculado"
    if orcamento_triangulos_rt is not None:
        estado = ("dentro_do_limite_rt" if leve <= orcamento_triangulos_rt
                  else "acima_do_limite_rt")
    return _r(MOD, "orcamento_cena", N["familia"],
              ["modelo leve contado na viewport; modelagem real so no "
               "render final"],
              leve, "triangulos na viewport",
              limite=orcamento_triangulos_rt, estado=estado,
              detalhes={"instancias": len(instancias),
                        "triangulos_render": render,
                        "reducao_pct": round(100 * (1 - leve / render), 2)
                        if render else 0})

def ficha_terceiro(nome, licenca=None, fonte=None):
    """Familia de terceiro so entra auditada; sem licenca e fonte,
    ausencia declarada e nada e embutido."""
    if not licenca or not fonte:
        return _aus(MOD, "ficha_terceiro", N["familia"],
                    f"licenca auditada e fonte da familia de terceiro ({nome})",
                    "ficha")
    return _r(MOD, "ficha_terceiro", N["familia"],
              ["candidato unico auditado; uso conforme a licenca declarada"],
              nome, "familia de terceiro auditada",
              detalhes={"licenca": licenca, "fonte": fonte})

FUNCOES_FAMILIAS = [orcamento_cena, ficha_terceiro]
