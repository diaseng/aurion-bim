#!/usr/bin/env python3
"""Familia torre quente parametrica (rodada 35) — primeiro item da
fila da cozinha (analise clean-room de 26/12/2026, implementacao
propria, nada copiado): torre hospedada na parede ancorada do MESMO
federado um GUID, modulo de baixo e de cima trocaveis, mascara do
meio calculada, folga de ventilacao do aparelho como campo
obrigatorio com fonte declarada (sem manual/folga: ausencia
declarada e nenhum encaixe afirmado), tamponamento editavel peca a
peca (faixa lateral economica, faixa superior, painel inferior
inteiro, lateral desligada onde encosta, ajuste fino declarado),
fundo travessa/6/15/sem fundo recalculando pecas e ferragens,
acabamento em camadas (geral externo, interno do grupo, individual
com confirmacao; par brasileiro Pau Ferro Natural fora / Branco TX
dentro como cor declarada de referencia, sem textura de fabricante
sem licenca) e plano de corte local por acabamento/espessura com
kerf/margem/veio do plano ja existente (cozinha.plano_corte).

PREMISSAS DECLARADAS DO CASO FICTICIO: torre 800x2100x600 mm (faixa
do catalogo proprio), rodape 150 mm, gaveteiro inferior 650 mm,
basculante superior 450 mm, mascara calculada 850 mm; aparelho
ficticio 595x595x570 mm com folgas declaradas lateral 20 mm,
superior 30 mm e traseira 40 mm, fonte "manual ficticio do caso —
conferir o manual real do fabricante com o RT"; espessura 18 mm,
faixa de tamponamento 70 mm, ajuste +-15 mm declarado. Medida de
campo, aparelho real, ventilacao dimensionada, circuito eletrico do
forno (conversa com Jupiter no mesmo GUID, carga e campo do RT),
ferragem com marca/modelo e preco sao ausencia declarada. Recusa
sem clamp sem alterar o modelo: mascara nao positiva, aparelho +
folgas nao cabe na largura interna/mascara/profundidade, ajuste fora
da faixa declarada, fundo desconhecido. Normas citadas por numero e
assunto (NBR 14033 moveis de cozinha, 15316 MDF, 14810 MDP, 5410
eletrica do aparelho, 6492 representacao), tabela licenciada nao
embutida. Proxy leve contado na viewport, qualidade so no render.
Selo anteprojeto: software e ferramenta, veredito e do RT/marceneiro.
"""
from __future__ import annotations

from comum import SELO, guid, preco_com_fonte
import cozinha
import vento

AUS = "ausencia_declarada"
PREMISSAS_CASO = {
    "largura_mm": 800.0, "altura_mm": 2100.0, "profundidade_mm": 600.0,
    "rodape_mm": 150.0, "modulo_inferior_mm": 650.0,
    "modulo_superior_mm": 450.0, "espessura_mm": 18.0,
    "aparelho_largura_mm": 595.0, "aparelho_altura_mm": 595.0,
    "aparelho_profundidade_mm": 550.0,
    "folga_lateral_mm": 20.0, "folga_superior_mm": 30.0,
    "folga_traseira_mm": 40.0,
    "folga_fonte": "manual ficticio do caso; conferir o manual real "
                   "do fabricante com o RT/marceneiro",
    "faixa_tamponamento_mm": 70.0, "ajuste_tamponamento_mm": 0.0,
    "fundo": "15mm",
    "acabamento_externo": "Pau Ferro Natural (cor declarada de "
                          "referencia, sem textura de fabricante)",
    "acabamento_interno": "Branco TX (cor declarada de referencia)",
    "acabamento_individual": None,
    "acabamento_individual_confirmado": False,
}
FUNDOS = ("travessa", "6mm", "15mm", "sem_fundo")
NORMAS = [
    "ABNT NBR 14033 (moveis para cozinha)",
    "ABNT NBR 15316 (MDF) e NBR 14810 (MDP), conforme aplicavel",
    "ABNT NBR 5410 (instalacoes eletricas de baixa tensao, aparelho)",
    "ABNT NBR 6492 (representacao de projetos de arquitetura)",
]
AUSENCIAS = [
    "aparelho real, manual do fabricante e folga de ventilacao real "
    "(RT/fabricante)",
    "ventilacao dimensionada do nicho e exaustao/coifa (RT)",
    "circuito eletrico, carga e protecao do forno/micro (RT/Jupiter)",
    "medida de campo, parede fora de esquadro e vao ate a parede (RT)",
    "ferragem com marca, modelo e carga (fabricante/marceneiro)",
    "textura de fabricante sem licenca; cor e declarada, nao amostrada",
    "rodape de alvenaria executado e impermeabilizacao (RT/obra)",
    "edicao vigente e tabelas das normas citadas (copia licenciada do RT)",
    "preco, chapa e BDI com fonte e data (Saturno/RT)",
]


def modelo_caso_torre():
    """Federado vento/sistemas intacto + torre instanciada na parede."""
    m = vento.modelo_caso_vento()
    m.torre_premissas = dict(PREMISSAS_CASO)
    inst = {"nome": "torre-quente-cozinha", "tipo": "torre_quente",
            "guid": guid("torre-quente-cozinha"),
            "hospedeiro_guid": guid("parede-cozinha"),
            "largura_mm": PREMISSAS_CASO["largura_mm"],
            "altura_mm": PREMISSAS_CASO["altura_mm"],
            "profundidade_mm": PREMISSAS_CASO["profundidade_mm"],
            "triangulos_modelo_leve":
                cozinha.CATALOGO["torre_quente"][4],
            "triangulos_render": cozinha.CATALOGO["torre_quente"][5],
            "selo": SELO}
    m.instancias[inst["guid"]] = inst
    return m


def _validar(p):
    for k, v in p.items():
        if k in ("folga_lateral_mm", "folga_superior_mm",
                 "folga_traseira_mm", "folga_fonte",
                 "acabamento_individual",
                 "acabamento_individual_confirmado", "fundo",
                 "acabamento_externo", "acabamento_interno",
                 "ajuste_tamponamento_mm"):
            continue
        if v is None or v <= 0:
            raise ValueError(
                f"premissa {k} deve ser positiva, recebido {v!r}: "
                "recusado sem clamp, premissa e do RT/marceneiro")
    if p["fundo"] not in FUNDOS:
        raise ValueError(f"fundo fora das opcoes {FUNDOS}: {p['fundo']!r}")
    if abs(p["ajuste_tamponamento_mm"]) > 15:
        raise ValueError(
            "ajuste de tamponamento fora da faixa declarada +-15 mm: "
            "recusado sem clamp, ajuste e do marceneiro")


def _pecas(p, mascara_mm):
    esp = p["espessura_mm"]
    larg, alt, prof = p["largura_mm"], p["altura_mm"], p["profundidade_mm"]
    interna = larg - 2 * esp
    ext, inte = p["acabamento_externo"], p["acabamento_interno"]
    pecas = []

    def add(nome, qtd, l, a, material, espessura=None):
        if qtd <= 0:
            return
        pecas.append({"nome": nome, "quantidade": qtd,
                      "largura_mm": round(l, 1), "altura_mm": round(a, 1),
                      "material": material,
                      "espessura_mm": espessura or esp,
                      "area_m2": round(qtd * l * a / 1e6, 6)})

    # caixaria: laterais inteiras da torre, base/topo internos
    add("lateral_torre", 2, prof, alt - p["rodape_mm"], inte)
    add("base_topo_torre", 2, interna, prof, inte)
    # prateleira sob o aparelho e sobre o modulo inferior
    add("prateleira_aparelho", 1, interna, prof - 20, inte)
    # frentes: gaveteiro 3 gavetas, basculante superior, mascara
    frente_gaveta = p["modulo_inferior_mm"] / 3
    add("frente_gaveta", 3, larg, frente_gaveta, ext)
    add("frente_basculante", 1, larg, p["modulo_superior_mm"], ext)
    add("mascara_aparelho", 1, larg, mascara_mm, ext)
    # tamponamentos editaveis: faixa lateral economica (nao lateral
    # inteira), faixa superior, painel inferior inteiro; a lateral
    # que encosta na torre vizinha sai desligada (nomeada, sem peca)
    faixa = p["faixa_tamponamento_mm"] + p["ajuste_tamponamento_mm"]
    add("tamponamento_faixa_lateral", 1, faixa,
        alt - p["rodape_mm"], ext)
    add("tamponamento_faixa_superior", 1, larg, faixa, ext)
    add("tamponamento_painel_inferior", 1, larg,
        p["rodape_mm"] + p["modulo_inferior_mm"], ext)
    # fundo recalcula pecas: travessa, chapa 6/15 ou sem fundo
    if p["fundo"] == "travessa":
        add("fundo_travessa", 2, interna, 100, inte)
    elif p["fundo"] in ("6mm", "15mm"):
        add("fundo_chapa", 1, interna, alt - p["rodape_mm"] - 2 * esp,
            inte, espessura=int(p["fundo"][:-2]))
    return pecas


def memoria(modelo):
    """Memoria da torre conferivel a mao. Nao altera o modelo.
    Sem folga/fonte do aparelho: ausencia declarada, encaixe nao
    afirmado (mascara e pecas seguem calculadas)."""
    p = dict(getattr(modelo, "torre_premissas", PREMISSAS_CASO))
    _validar(p)
    mascara = (p["altura_mm"] - p["rodape_mm"]
               - p["modulo_inferior_mm"] - p["modulo_superior_mm"])
    if mascara <= 0:
        raise ValueError(
            f"mascara calculada {mascara:.0f} mm nao positiva: os "
            "modulos declarados nao cabem na torre; recusado sem "
            "clamp, alturas sao do RT/marceneiro")
    interna = p["largura_mm"] - 2 * p["espessura_mm"]
    tem_folga = (p["folga_lateral_mm"] is not None
                 and p["folga_superior_mm"] is not None
                 and p["folga_traseira_mm"] is not None
                 and bool(p["folga_fonte"]))
    passos = [
        {"passo": "mascara do meio calculada",
         "formula": "M = altura - rodape - inferior - superior",
         "substituicao": f"{p['altura_mm']:.0f} - {p['rodape_mm']:.0f}"
                         f" - {p['modulo_inferior_mm']:.0f} - "
                         f"{p['modulo_superior_mm']:.0f}",
         "valor": mascara, "unidade": "mm"},
        {"passo": "largura interna da caixaria",
         "formula": "Li = largura - 2*espessura",
         "substituicao": f"{p['largura_mm']:.0f} - "
                         f"2*{p['espessura_mm']:.0f}",
         "valor": interna, "unidade": "mm"},
    ]
    encaixe = AUS
    vao = {}
    if tem_folga:
        precisa_l = p["aparelho_largura_mm"] + 2 * p["folga_lateral_mm"]
        precisa_a = p["aparelho_altura_mm"] + p["folga_superior_mm"]
        precisa_p = (p["aparelho_profundidade_mm"]
                     + p["folga_traseira_mm"])
        passos += [
            {"passo": "vao necessario em largura (aparelho + folgas)",
             "formula": "Vl = aparelho + 2*folga_lateral",
             "substituicao": f"{p['aparelho_largura_mm']:.0f} + "
                             f"2*{p['folga_lateral_mm']:.0f}",
             "valor": precisa_l, "unidade": "mm"},
            {"passo": "vao necessario em altura (aparelho + folga)",
             "formula": "Va = aparelho + folga_superior",
             "substituicao": f"{p['aparelho_altura_mm']:.0f} + "
                             f"{p['folga_superior_mm']:.0f}",
             "valor": precisa_a, "unidade": "mm"},
            {"passo": "vao necessario em profundidade",
             "formula": "Vp = aparelho + folga_traseira",
             "substituicao": f"{p['aparelho_profundidade_mm']:.0f} + "
                             f"{p['folga_traseira_mm']:.0f}",
             "valor": precisa_p, "unidade": "mm"},
        ]
        if (precisa_l > interna or precisa_a > mascara
                or precisa_p > p["profundidade_mm"]):
            raise ValueError(
                f"aparelho + folgas declaradas ({precisa_l:.0f}x"
                f"{precisa_a:.0f}x{precisa_p:.0f} mm) nao cabe no vao "
                f"({interna:.0f}x{mascara:.0f}x"
                f"{p['profundidade_mm']:.0f} mm): recusado sem clamp, "
                "aparelho/folga sao do fabricante/RT")
        encaixe = "cabe_com_folga_declarada"
        vao = {"precisa_largura_mm": precisa_l,
               "precisa_altura_mm": precisa_a,
               "precisa_profundidade_mm": precisa_p,
               "sobra_largura_mm": interna - precisa_l,
               "sobra_altura_mm": mascara - precisa_a,
               "sobra_profundidade_mm":
                   p["profundidade_mm"] - precisa_p}
    pecas = _pecas(p, mascara)
    # chapa declarada em pe (1830x2750): veio ao longo da altura da torre
    corte = cozinha.plano_corte(pecas, chapa_largura_mm=1830,
                                chapa_altura_mm=2750,
                                veio_respeitado=True)
    fita = cozinha.fita_borda_m(pecas)
    # ferragens pela regra declarada: 3 pares corredica, 2 dobradicas
    # basculante, 4 puxadores perfil gola (gavetas + basculante);
    # fundo em chapa soma parafusos declarados, travessa soma cantoneiras
    ferragens = {"pares_corredica": 3, "dobradicas": 2,
                 "puxadores_perfil_gola": 4,
                 "fixacao_fundo": {"travessa": "4 cantoneiras declaradas",
                                   "6mm": "24 parafusos declarados",
                                   "15mm": "24 parafusos declarados",
                                   "sem_fundo": "nenhuma (sem fundo)"}
                 [p["fundo"]],
                 "modelo_carga": AUS, "preco": preco_com_fonte()}
    individual = p["acabamento_individual"]
    if individual and not p["acabamento_individual_confirmado"]:
        individual = AUS + ": individual pede confirmacao do dono/RT"
    return {
        "projeto_tipo": "torre quente na cozinha do projeto-tipo "
                        "ficticio, parede ancorada terreo->cobertura",
        "guids": {n: guid(n) for n in (
            "parede-cozinha", "torre-quente-cozinha",
            "tomada-cozinha")},
        "premissas_declaradas": p,
        "premissas_fonte": "declaradas do caso ficticio; aparelho e "
                           "folga reais sao do manual do fabricante",
        "normas_citadas": NORMAS,
        "passos": passos,
        "resultados": {
            "largura_mm": p["largura_mm"], "altura_mm": p["altura_mm"],
            "profundidade_mm": p["profundidade_mm"],
            "rodape_mm": p["rodape_mm"],
            "modulo_inferior_mm": p["modulo_inferior_mm"],
            "modulo_superior_mm": p["modulo_superior_mm"],
            "mascara_calculada_mm": mascara,
            "largura_interna_mm": interna,
            "folga_aparelho": ({"lateral_mm": p["folga_lateral_mm"],
                                "superior_mm": p["folga_superior_mm"],
                                "traseira_mm": p["folga_traseira_mm"],
                                "fonte": p["folga_fonte"]}
                               if tem_folga else AUS),
            "encaixe_aparelho": encaixe,
            "vao": vao,
            "tamponamento": {
                "faixa_lateral_mm": p["faixa_tamponamento_mm"]
                + p["ajuste_tamponamento_mm"],
                "faixa_superior_mm": p["faixa_tamponamento_mm"]
                + p["ajuste_tamponamento_mm"],
                "painel_inferior": "inteiro",
                "lateral_encostada_na_torre": "desligada (sem peca)",
                "ajuste_mm": p["ajuste_tamponamento_mm"]},
            "fundo": p["fundo"],
            "acabamento": {"geral_externo": p["acabamento_externo"],
                           "interno_grupo": p["acabamento_interno"],
                           "individual": individual or AUS,
                           "textura_fabricante": AUS},
            "pecas": pecas,
            "total_pecas": sum(x["quantidade"] for x in pecas),
            "area_chapa_m2": round(
                sum(x["area_m2"] for x in pecas), 3),
            "plano_corte": corte["detalhes"],
            "chapas_total": corte["valor"],
            "fita_borda_m": fita["valor"],
            "ferragens": ferragens,
            "circuito_eletrico_aparelho": AUS,
            "triangulos_modelo_leve":
                cozinha.CATALOGO["torre_quente"][4],
            "triangulos_render": cozinha.CATALOGO["torre_quente"][5],
        },
        "ausencias_declaradas": AUSENCIAS,
        "veredito": AUS + ": veredito e do responsavel tecnico/"
                    "marceneiro; software e ferramenta",
        "selo": SELO,
    }


def editar_premissa(modelo, **kw):
    """Editar altura do modulo de baixo recalcula a mascara sem mudar
    a torre, mesmo GUID; invalida: recusa sem clamp, modelo nao muda."""
    atual = dict(getattr(modelo, "torre_premissas", PREMISSAS_CASO))
    desconhecida = set(kw) - set(PREMISSAS_CASO)
    if desconhecida:
        raise ValueError(f"premissa fora do escopo: {sorted(desconhecida)}")
    nova = {**atual, **kw}
    _validar(nova)
    modelo.torre_premissas = nova
    try:
        r = memoria(modelo)
    except ValueError:
        modelo.torre_premissas = atual
        raise
    inst = modelo.instancias.get(guid("torre-quente-cozinha"))
    if inst is not None:
        inst["largura_mm"] = nova["largura_mm"]
        inst["altura_mm"] = nova["altura_mm"]
        inst["profundidade_mm"] = nova["profundidade_mm"]
    return r


def vista_orcamento_torre(modelo):
    r = memoria(modelo)["resultados"]
    itens = [
        {"item": "pecas da torre quente (lista do modelo)",
         "quantidade": r["total_pecas"], "unidade": "pecas",
         "preco": preco_com_fonte()},
        {"item": "chapas do plano de corte local (veio respeitado)",
         "quantidade": r["chapas_total"], "unidade": "chapas",
         "preco": preco_com_fonte()},
        {"item": "fita de borda (regra declarada)",
         "quantidade": r["fita_borda_m"], "unidade": "m",
         "preco": preco_com_fonte()},
        {"item": "aparelho, ferragem com modelo e circuito do forno",
         "quantidade": AUS, "unidade": "-",
         "preco": preco_com_fonte(),
         "aviso": "aparelho/ferragem/circuito sao campo do RT/"
                  "fabricante"},
    ]
    return {"itens": itens, "total": AUS, "bdi": AUS, "selo": SELO}


def matriz_par_a_par_torre(modelo):
    m = memoria(modelo)
    guids = set(m["guids"].values())
    pares = [
        ("torre_quente", "arquitetura", "hospedada na parede ancorada"),
        ("torre_quente", "eletrica", "tomada do mesmo modelo, circuito "
                                     "do aparelho ausente declarado"),
        ("torre_quente", "cozinha", "catalogo e plano de corte proprios"),
        ("torre_quente", "orcamento", "pecas/chapas/fita sem preco"),
        ("torre_quente", "pranchas", "MAR-01 do mesmo modelo"),
        ("torre_quente", "vento", "mesmo federado, parede comum"),
    ]
    return {"pares": [{"de": a, "para": b, "via": v,
                       "guids_no_modelo": guids <=
                       ({i["guid"] for i in modelo.instancias.values()}
                        | set(modelo.paredes))}
                      for a, b, v in pares],
            "selo": SELO}
