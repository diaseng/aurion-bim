#!/usr/bin/env python3
"""Cozinha planejada brasileira aprofundada (rodada 20): biblioteca
3D propria procedural clean-room, modulos ajustaveis com faixa
declarada acusando fora da faixa, layouts em L e U, acabamentos e
madeira com especie so com fonte, ferragens e eletros como familias,
frentes, fita de borda, plano de corte por espessura/acabamento com
veio declarado e sobras nomeadas.

Nenhum modelo, biblioteca ou regra de concorrente copiado; larguras
e faixas sao premissa declarada do catalogo proprio, medida de campo
e do marceneiro/RT. Preco so com fonte e data para o Saturno.
Modelo leve contado na viewport, modelagem real so no render final
(Colab, regra da casa; nenhum render afirmado aqui).
"""
from __future__ import annotations
import math
from comum import N, SELO, _aus, _max, _pos, _r, preco_com_fonte

MOD = "cozinha_biblioteca_3d"

# tipo: (larguras premissa mm, faixa ajustavel mm, altura, profundidade,
#        triangulos modelo leve, triangulos render)
CATALOGO = {
    "balcao_portas":      ([400, 600, 800, 1000], (300, 1200), 720, 560, 240, 18000),
    "balcao_gaveteiro":   ([400, 600, 800], (300, 1000), 720, 560, 320, 22000),
    "gaveteiro_talheres": ([400, 600], (300, 800), 720, 560, 360, 24000),
    "balcao_pia":         ([800, 1000, 1200], (700, 1500), 720, 560, 280, 20000),
    "balcao_canto_l":     ([900, 1000], (800, 1100), 720, 560, 380, 26000),
    "porta_temperos":     ([150, 200, 300], (120, 400), 720, 560, 180, 9000),
    "lixeira_embutida":   ([300, 400], (250, 500), 720, 560, 200, 10000),
    "aereo_portas":       ([400, 600, 800, 1000], (300, 1200), 700, 350, 200, 14000),
    "aereo_basculante":   ([600, 800, 900], (500, 1000), 450, 350, 180, 12000),
    "aereo_canto_l":      ([700, 800], (600, 900), 700, 350, 300, 20000),
    "torre_quente":       ([600, 700], (550, 800), 2100, 600, 420, 30000),
    "paneleiro":          ([400, 600], (300, 800), 2100, 560, 380, 26000),
    "despensa":           ([600, 800], (500, 1000), 2100, 560, 400, 28000),
    "nicho_microondas":   ([600], (500, 700), 450, 400, 160, 10000),
    "nicho_cooktop":      ([600, 800], (550, 900), 720, 560, 220, 12000),
    "nicho_geladeira":    ([700, 800, 900], (650, 1000), 2100, 700, 260, 16000),
    "adega":              ([400, 600], (300, 800), 720, 560, 300, 20000),
    "prateleira_aberta":  ([600, 800, 1000], (400, 1400), 300, 300, 120, 8000),
    "banco_americano":    ([1200, 1600], (900, 2400), 900, 400, 260, 18000),
    "ilha_central":       ([1200, 1600, 2000], (1000, 2800), 900, 900, 420, 32000),
}
ACABAMENTOS = {
    "melamina_branca": "chapa revestida, cor generica declarada",
    "melamina_amadeirada": "padrao amadeirado generico, especie nao afirmada",
    "laminado_fosco": "laminado generico declarado",
    "madeira_macica": "especie e origem so com fonte; sem fonte, generica rotulada",
    "folha_madeira": "folha natural generica; especie so com fonte",
    "laca": "pintura generica declarada",
    "vidro_reflecta_generico": "vidro generico declarado, sem marca",
}

def modulo_ajustavel(tipo, largura_mm=None, altura_mm=None,
                     profundidade_mm=None, acabamento=None,
                     acabamento_fonte=None):
    """Modulo ajustavel: fora da faixa declarada sai acusado no
    estado, nunca ajustado em silencio."""
    if tipo not in CATALOGO:
        raise ValueError(f"tipo fora do catalogo proprio: {tipo}")
    larguras, faixa, alt, prof, tri_leve, tri_render = CATALOGO[tipo]
    largura = largura_mm or larguras[len(larguras) // 2]
    dentro = faixa[0] <= largura <= faixa[1]
    det = {"tipo": tipo, "largura_mm": largura,
           "altura_mm": altura_mm or alt,
           "profundidade_mm": profundidade_mm or prof,
           "larguras_premissa_mm": larguras,
           "faixa_ajustavel_mm": list(faixa),
           "fora_da_faixa": not dentro,
           "triangulos_modelo_leve": tri_leve,
           "triangulos_render": tri_render,
           "acabamento": acabamento if acabamento_fonte else None,
           "acabamento_sem_fonte": (None if acabamento_fonte
                                    else "ausencia_declarada"),
           "licenca": "propria procedural do Aurion, sem modelo de terceiro"}
    return _r(MOD, "modulo_ajustavel", N["cozinha"],
              ["dimensoes ajustaveis por parametro na faixa declarada; "
               "medida de campo e do marceneiro/RT"],
              round(largura * (altura_mm or alt) / 1e6, 4), "m2 de frente",
              limite=faixa[1],
              estado="calculado" if dentro else "fora_da_faixa_declarada",
              limite_fonte="faixa do catalogo proprio declarado",
              detalhes=det)

def layout_paredes(paredes_mm, layout="L"):
    """Layout em L (2 paredes) ou U (3): paredes_mm e lista de
    (comprimento_mm, [(tipo, largura_mm)]). O canto e contado uma
    vez: o modulo de canto ocupa as duas paredes e a sobra de cada
    parede sai nomeada; nao cabe nao encolhe."""
    esperado = {"L": 2, "U": 3, "reta": 1}.get(layout)
    if esperado is None or len(paredes_mm) != esperado:
        raise ValueError(f"layout {layout} pede {esperado} paredes")
    paredes, faltas = [], []
    for i, (comprimento, modulos) in enumerate(paredes_mm):
        ocupado = sum(l for _, l in modulos)
        sobra = comprimento - ocupado
        paredes.append({"parede": i + 1, "comprimento_mm": comprimento,
                        "ocupado_mm": ocupado, "sobra_mm": sobra,
                        "modulos": [t for t, _ in modulos]})
        if sobra < 0:
            faltas.append(i + 1)
    return _r(MOD, "layout_paredes", N["cozinha"],
              ["soma das larguras declaradas por parede; folga de "
               "instalacao e campo do marceneiro; canto contado uma vez"],
              sum(p["ocupado_mm"] for p in paredes), "mm ocupados no total",
              estado="acima_do_limite_rt" if faltas else "dentro_do_limite_rt",
              detalhes={"layout": layout, "paredes": paredes,
                        "paredes_que_nao_cabem": faltas})

def triangulo_trabalho(pia_xy_m, fogao_xy_m, geladeira_xy_m,
                       soma_maxima_rt=None):
    """Distancias entre pia, fogao e geladeira declarados; faixa de
    conforto e campo do RT/projetista, nao tabela embutida."""
    def d(a, b):
        return math.hypot(a[0] - b[0], a[1] - b[1])
    lados = [round(d(pia_xy_m, fogao_xy_m), 3),
             round(d(fogao_xy_m, geladeira_xy_m), 3),
             round(d(geladeira_xy_m, pia_xy_m), 3)]
    return _max(MOD, "triangulo_trabalho", N["cozinha"],
                round(sum(lados), 3), "m de soma dos lados",
                soma_maxima_rt,
                ["geometria declarada dos tres pontos; faixa de "
                 "conforto e campo do RT"],
                {"lados_m": lados})

def acabamento_ficha(acabamento, especie=None, especie_fonte=None,
                     preco=None, preco_fonte=None, preco_data=None):
    if acabamento not in ACABAMENTOS:
        raise ValueError(f"acabamento fora da lista generica: {acabamento}")
    ausencias = []
    if especie and not especie_fonte:
        ausencias.append("fonte da especie de madeira")
        especie = None
    if not especie and acabamento in ("madeira_macica", "folha_madeira"):
        ausencias.append("especie de madeira com fonte")
    p = preco_com_fonte(preco, preco_fonte, preco_data)
    if p["estado"] == "ausencia_declarada":
        ausencias.append("preco com fonte e data")
    return {"acabamento": acabamento, "descricao": ACABAMENTOS[acabamento],
            "especie": especie, "especie_fonte": especie_fonte,
            "preco": p, "ausencia_declarada": ausencias, "selo": SELO}

def pecas_modulo_mm(largura_mm, altura_mm, profundidade_mm,
                    espessura_mm=18, n_prateleiras=1, recuo_mm=20,
                    frentes=2, folga_frente_mm_rt=None, material="caixaria"):
    """Caixaria propria declarada (laterais por fora) mais frentes.
    Folga das frentes e campo do marceneiro: sem ela, frente sai
    sem folga declarada, nao com folga chutada."""
    interna = largura_mm - 2 * espessura_mm
    pecas = [("lateral", 2, profundidade_mm, altura_mm),
             ("base_topo", 2, interna, profundidade_mm),
             ("prateleira", n_prateleiras, interna,
              profundidade_mm - recuo_mm),
             ("fundo", 1, interna, altura_mm - 2 * espessura_mm)]
    saida = [{"nome": n, "quantidade": q, "largura_mm": l, "altura_mm": a,
              "material": material, "espessura_mm": espessura_mm,
              "area_m2": round(q * l * a / 1e6, 6)}
             for n, q, l, a in pecas if q > 0]
    if frentes:
        folga = folga_frente_mm_rt or 0
        largura_frente = (largura_mm - folga * (frentes + 1)) / frentes
        saida.append({"nome": "frente", "quantidade": frentes,
                      "largura_mm": round(largura_frente, 1),
                      "altura_mm": altura_mm - 2 * folga,
                      "material": material, "espessura_mm": espessura_mm,
                      "area_m2": round(frentes * largura_frente
                                       * (altura_mm - 2 * folga) / 1e6, 6),
                      "folga_declarada": folga_frente_mm_rt is not None})
    return _r(MOD, "pecas_modulo_mm", N["cozinha"],
              ["montagem propria declarada; outra montagem e decisao "
               "do marceneiro/RT"],
              round(sum(p["area_m2"] for p in saida), 6), "m2 de chapa",
              detalhes={"pecas": saida})

def ferragens(modulos):
    """Quantidades de ferragens dos modulos declarados [(tipo, qtd)]:
    dobradicas por frente, corredicas por gaveta, puxadores.
    Modelo/carga da ferragem e campo do fabricante/marceneiro."""
    por_tipo = {"balcao_portas": (2, 0, 2), "aereo_portas": (2, 0, 2),
                "aereo_basculante": (2, 0, 1), "balcao_gaveteiro": (0, 3, 3),
                "gaveteiro_talheres": (0, 4, 4), "paneleiro": (4, 0, 2),
                "despensa": (4, 0, 2), "torre_quente": (2, 0, 1),
                "balcao_pia": (2, 0, 2), "balcao_canto_l": (2, 0, 2),
                "aereo_canto_l": (2, 0, 2), "porta_temperos": (0, 1, 1),
                "lixeira_embutida": (0, 1, 1), "adega": (0, 0, 0)}
    dob = cor = pux = 0
    sem_regra = []
    for tipo, qtd in modulos:
        if tipo not in por_tipo:
            sem_regra.append(tipo); continue
        d, c, p = por_tipo[tipo]
        dob += d * qtd; cor += c * qtd; pux += p * qtd
    return _r(MOD, "ferragens", N["cozinha"],
              ["quantidade pela regra declarada do catalogo proprio; "
               "modelo e carga sao do fabricante/marceneiro; preco so "
               "com fonte e data"],
              dob + cor + pux, "pecas de ferragem",
              detalhes={"dobradicas": dob, "pares_corredica": cor,
                        "puxadores": pux, "sem_regra_declarada": sem_regra,
                        "preco": preco_com_fonte()})

def eletro_nicho(eletro, largura_nicho_mm, dimensoes_fabricante_mm=None,
                folga_rt_mm=None):
    """Nicho de eletro: sem dimensao do fabricante e folga do RT,
    ausencia declarada; nunca dimensao de catalogo de terceiro."""
    if not dimensoes_fabricante_mm or folga_rt_mm is None:
        return _aus(MOD, "eletro_nicho", N["cozinha"],
                    f"dimensoes do fabricante e folga de instalacao ({eletro})",
                    "mm", valor=largura_nicho_mm)
    precisa = dimensoes_fabricante_mm[0] + 2 * folga_rt_mm
    return _r(MOD, "eletro_nicho", N["cozinha"],
              ["nicho conferido contra dimensao declarada do fabricante"],
              precisa, "mm necessarios", limite=largura_nicho_mm,
              estado=("dentro_do_limite_rt" if precisa <= largura_nicho_mm
                      else "acima_do_limite_rt"),
              limite_fonte="nicho declarado do caso",
              detalhes={"eletro": eletro,
                        "sobra_mm": largura_nicho_mm - precisa})

def plano_corte(pecas, chapa_largura_mm=2750, chapa_altura_mm=1830,
                kerf_mm=4, veio_respeitado=False):
    """Plano de corte proprio por material/espessura: prateleiras
    first-fit com kerf, rotacao so quando o veio nao manda, peca
    maior que a chapa nomeada, aproveitamento e sobras por chapa.
    Nao e CNC nem otimo global."""
    grupos = {}
    for p in pecas:
        chave = (p.get("material", "caixaria"), p.get("espessura_mm", 18))
        grupos.setdefault(chave, []).extend(
            [(p["nome"], p["largura_mm"], p["altura_mm"])] * p["quantidade"])
    resultado, total_chapas, fora = {}, 0, []
    area_chapa = chapa_largura_mm * chapa_altura_mm / 1e6
    for (material, esp), itens in sorted(grupos.items()):
        chapas = []
        for nome, l, a in sorted(itens, key=lambda x: -x[2]):
            opcoes = [(l, a)] if veio_respeitado else [(l, a), (a, l)]
            if all(x > chapa_largura_mm or y > chapa_altura_mm
                   for x, y in opcoes):
                fora.append(f"{nome} ({material} {esp}mm)"); continue
            colocado = False
            for pl, pa in opcoes:
                if pl > chapa_largura_mm or pa > chapa_altura_mm:
                    continue
                for chapa in chapas:
                    for prat in chapa:
                        if pa <= prat["altura"] and \
                           prat["usado"] + kerf_mm + pl <= chapa_largura_mm:
                            prat["usado"] += kerf_mm + pl
                            prat["pecas"] += 1; colocado = True; break
                    if colocado:
                        break
                    usada = sum(q["altura"] + kerf_mm for q in chapa)
                    if usada + pa <= chapa_altura_mm:
                        chapa.append({"altura": pa, "usado": pl, "pecas": 1})
                        colocado = True
                if colocado:
                    break
            if not colocado:
                l0, a0 = next((x, y) for x, y in opcoes
                              if x <= chapa_largura_mm and y <= chapa_altura_mm)
                chapas.append([{"altura": a0, "usado": l0, "pecas": 1}])
        area_pecas = sum(l * a for _, l, a in itens) / 1e6
        resultado[f"{material} {esp}mm"] = {
            "chapas": len(chapas), "pecas": len(itens),
            "area_pecas_m2": round(area_pecas, 3),
            "aproveitamento_pct": round(
                100 * area_pecas / (len(chapas) * area_chapa), 2)
            if chapas else 0,
            "sobra_m2": round(len(chapas) * area_chapa - area_pecas, 3)}
        total_chapas += len(chapas)
    return _r(MOD, "plano_corte", N["cozinha"],
              ["first-fit proprio com kerf declarado; rotacao so sem "
               "veio; aproveitamento real e do marceneiro/CNC"],
              total_chapas, "chapas",
              detalhes={"por_material": resultado,
                        "pecas_fora_da_chapa": fora,
                        "chapa_mm": [chapa_largura_mm, chapa_altura_mm],
                        "kerf_mm": kerf_mm,
                        "veio_respeitado": veio_respeitado})

def fita_borda_m(pecas, lados_por_peca=2):
    """Metros de fita de borda pela regra declarada (lados longos)."""
    total_mm = sum(p["quantidade"] * lados_por_peca
                   * max(p["largura_mm"], p["altura_mm"]) for p in pecas)
    return _r(MOD, "fita_borda_m", N["cozinha"],
              ["regra declarada de lados por peca; aplicacao e do marceneiro"],
              round(total_mm / 1000, 2), "m de fita",
              detalhes={"preco": preco_com_fonte()})

def modelo_leve_render(tipos, orcamento_triangulos_rt=None):
    leve = sum(CATALOGO[t][4] for t in tipos)
    render = sum(CATALOGO[t][5] for t in tipos)
    estado = "calculado"
    if orcamento_triangulos_rt is not None:
        estado = ("dentro_do_limite_rt" if leve <= orcamento_triangulos_rt
                  else "acima_do_limite_rt")
    return _r(MOD, "modelo_leve_render", N["cozinha"],
              ["modelo leve contado na viewport; modelagem real so no "
               "render final"],
              leve, "triangulos na viewport",
              limite=orcamento_triangulos_rt, estado=estado,
              detalhes={"triangulos_render": render,
                        "reducao_pct": round(100 * (1 - leve / render), 2)})

FUNCOES_COZINHA = [modulo_ajustavel, layout_paredes, triangulo_trabalho,
                   pecas_modulo_mm, ferragens, eletro_nicho, plano_corte,
                   fita_borda_m, modelo_leve_render]
