#!/usr/bin/env python3
"""Cozinha sala inteira (rodada 36) — resto da fila da cozinha apos a
torre quente da rodada 35 (analise clean-room de 26/12/2026,
implementacao propria): resumo da sala inteira por grupo (inferiores,
superiores, torre) com pecas/fita/ferragens/plano de corte por grupo,
vao ate a parede como cota viva com alerta declarado, rodape de
alvenaria como elemento do projeto e nicho como variante do armario
superior (sem portas, prateleiras, destaque de altura/profundidade),
tudo no MESMO federado um GUID (parede ancorada 3,60 m).

PREMISSAS DECLARADAS DO CASO FICTICIO: parede de 3600 mm; inferiores
balcao 800 + gaveteiro 500 + balcao 800 = 2100 mm ao lado da torre
800 mm (soma 2900, vao vivo 700 mm); superiores 2 basculantes
800x700x350 base a 1500 mm com nicho 500 entre eles (soma 2100, vao
1500 nomeado); nicho 500x730x368 (30 mm mais alto e 18 mm a frente
dos vizinhos, 2 prateleiras, acabamento individual Pau Ferro interno
confirmado declarado); rodape de alvenaria 150 mm de altura (o mesmo
rodape da torre), espessura declarada 100 mm, recuo declarado 50 mm;
alerta de vao acima de 300 mm declarado pelo dono do caso (resolver
aumentando modulo ou distancia e decisao do dono/marceneiro, nunca
autocorrecao nem clamp). Pecas dos modulos novos por regra declarada
propria (laterais/base/topo/fundo/frentes/prateleiras); pecas da torre
vem da memoria da rodada 35. Medida de campo, parede fora de esquadro,
clash com janela/tomada, impermeabilizacao do rodape, ferragem com
modelo/carga, circuito/coifa e preco: ausencia declarada. Recusa sem
clamp sem alterar o modelo: soma de modulos maior que a parede (vao
negativo), premissa nao positiva/desconhecida. Normas citadas por
numero e assunto (NBR 14033, 15316, 14810, 5410, 6492), tabela
licenciada nao embutida. Proxy leve na viewport, qualidade no render.
Selo anteprojeto: software e ferramenta, veredito e do RT/marceneiro.
"""
from __future__ import annotations

from comum import SELO, guid, preco_com_fonte
import contraventamento
import cozinha
import torre_quente

AUS = "ausencia_declarada"
PREMISSAS_CASO = {
    "parede_mm": 3600.0,
    "balcao_largura_mm": 800.0, "gaveteiro_largura_mm": 500.0,
    "inferior_altura_mm": 700.0, "inferior_profundidade_mm": 550.0,
    "superior_largura_mm": 800.0, "superior_altura_mm": 700.0,
    "superior_profundidade_mm": 350.0, "superior_base_mm": 1500.0,
    "nicho_largura_mm": 500.0, "nicho_destaque_altura_mm": 30.0,
    "nicho_destaque_profundidade_mm": 18.0, "nicho_prateleiras": 2,
    "nicho_individual_confirmado": True,
    "rodape_alvenaria_altura_mm": 150.0,
    "rodape_alvenaria_espessura_mm": 100.0,
    "rodape_alvenaria_recuo_mm": 50.0,
    "alerta_vao_mm": 300.0, "espessura_mm": 18.0,
}
NORMAS = [
    "ABNT NBR 14033 (moveis para cozinha)",
    "ABNT NBR 15316 (MDF) e NBR 14810 (MDP), conforme aplicavel",
    "ABNT NBR 5410 (instalacoes eletricas de baixa tensao, aparelho)",
    "ABNT NBR 6492 (representacao de projetos de arquitetura)",
]
AUSENCIAS = [
    "medida de campo, parede fora de esquadro e clash janela/tomada (RT)",
    "impermeabilizacao e execucao do rodape de alvenaria (RT/obra)",
    "ferragem com marca, modelo e carga (fabricante/marceneiro)",
    "circuito do forno/micro/coifa e ventilacao dimensionada (RT)",
    "textura de fabricante sem licenca; cor e declarada, nao amostrada",
    "edicao vigente e tabelas das normas citadas (copia licenciada do RT)",
    "preco, chapa e BDI com fonte e data (Saturno/RT)",
]
EXT = "Pau Ferro Natural (cor declarada de referencia, sem textura)"
INT = "Branco TX (cor declarada de referencia)"


def modelo_caso_sala():
    """Federado contraventamento/torre intacto + sala instanciada."""
    m = contraventamento.modelo_caso_contraventamento()
    m.sala_premissas = dict(PREMISSAS_CASO)
    for nome, tipo, leve, render in (
            ("nicho-cozinha", "nicho", 160, 10000),
            ("rodape-alvenaria-cozinha", "rodape_alvenaria", 60, 4000),
            ("balcao-cozinha-1", "balcao_portas", 240, 18000),
            ("gaveteiro-cozinha", "balcao_gaveteiro", 320, 22000)):
        inst = {"nome": nome, "tipo": tipo, "guid": guid(nome),
                "hospedeiro_guid": guid("parede-cozinha"),
                "triangulos_modelo_leve": leve,
                "triangulos_render": render, "selo": SELO}
        m.instancias[inst["guid"]] = inst
    return m


def _validar(p):
    for k, v in p.items():
        if k in ("nicho_individual_confirmado",):
            continue
        if k == "nicho_prateleiras":
            if not isinstance(v, int) or isinstance(v, bool) or v < 0:
                raise ValueError(f"premissa {k} invalida: {v!r}, "
                                 "recusado sem clamp")
            continue
        if v is None or v <= 0:
            raise ValueError(f"premissa {k} deve ser positiva, "
                             f"recebido {v!r}: recusado sem clamp")


def _pecas_modulo(nome, larg, alt, prof, esp, frentes, prateleiras,
                  material_frente=EXT):
    interna = larg - 2 * esp
    pecas = []

    def add(n, q, l, a, mat):
        if q > 0:
            pecas.append({"nome": f"{nome}_{n}", "quantidade": q,
                          "largura_mm": round(l, 1),
                          "altura_mm": round(a, 1), "material": mat,
                          "espessura_mm": esp,
                          "area_m2": round(q * l * a / 1e6, 6)})
    add("lateral", 2, prof, alt, INT)
    add("base_topo", 2, interna, prof, INT)
    add("fundo", 1, interna, alt - 2 * esp, INT)
    add("prateleira", prateleiras, interna, prof - 20, INT)
    for i, (q, l, a) in enumerate(frentes):
        add(f"frente{i + 1}", q, l, a, material_frente)
    return pecas


def memoria(modelo):
    """Resumo da sala conferivel a mao. Nao altera o modelo."""
    p = dict(getattr(modelo, "sala_premissas", PREMISSAS_CASO))
    _validar(p)
    rt = torre_quente.memoria(modelo)["resultados"]
    torre_larg = rt["largura_mm"]
    esp = p["espessura_mm"]
    soma_inf = (2 * p["balcao_largura_mm"] + p["gaveteiro_largura_mm"]
                + torre_larg)
    vao_inf = p["parede_mm"] - soma_inf
    soma_sup = 2 * p["superior_largura_mm"] + p["nicho_largura_mm"]
    vao_sup = p["parede_mm"] - soma_sup
    for nome, vao, soma in (("inferiores+torre", vao_inf, soma_inf),
                            ("superiores+nicho", vao_sup, soma_sup)):
        if vao < 0:
            raise ValueError(
                f"soma dos modulos {nome} {soma:.0f} mm maior que a "
                f"parede {p['parede_mm']:.0f} mm (vao {vao:.0f} mm): "
                "recusado sem clamp, layout e do dono/marceneiro")
    nicho_alt = p["superior_altura_mm"] + p["nicho_destaque_altura_mm"]
    nicho_prof = (p["superior_profundidade_mm"]
                  + p["nicho_destaque_profundidade_mm"])
    grupos = {}
    inf = []
    for i in (1, 2):
        inf += _pecas_modulo(
            f"balcao{i}", p["balcao_largura_mm"],
            p["inferior_altura_mm"], p["inferior_profundidade_mm"],
            esp, [(2, p["balcao_largura_mm"] / 2,
                   p["inferior_altura_mm"])], 1)
    inf += _pecas_modulo(
        "gaveteiro", p["gaveteiro_largura_mm"],
        p["inferior_altura_mm"], p["inferior_profundidade_mm"], esp,
        [(3, p["gaveteiro_largura_mm"],
          p["inferior_altura_mm"] / 3)], 0)
    sup = []
    for i in (1, 2):
        sup += _pecas_modulo(
            f"superior{i}", p["superior_largura_mm"],
            p["superior_altura_mm"], p["superior_profundidade_mm"],
            esp, [(1, p["superior_largura_mm"],
                   p["superior_altura_mm"])], 1)
    nicho_mat = EXT if p["nicho_individual_confirmado"] else AUS
    nicho = _pecas_modulo("nicho", p["nicho_largura_mm"], nicho_alt,
                          nicho_prof, esp, [],
                          p["nicho_prateleiras"],
                          material_frente=nicho_mat)
    if p["nicho_individual_confirmado"]:
        for x in nicho:  # individual confirmado: dentro tambem EXT
            x["material"] = EXT
    grupos["inferiores"] = inf
    grupos["superiores_com_nicho"] = sup + nicho
    grupos["torre_quente"] = rt["pecas"]
    resumo_grupos = {}
    for nome, pecas in grupos.items():
        corte = cozinha.plano_corte(pecas, chapa_largura_mm=1830,
                                    chapa_altura_mm=2750,
                                    veio_respeitado=True)
        resumo_grupos[nome] = {
            "pecas": sum(x["quantidade"] for x in pecas),
            "chapas": corte["valor"],
            "fita_borda_m": cozinha.fita_borda_m(pecas)["valor"],
            "area_chapa_m2": round(sum(x["area_m2"] for x in pecas), 3),
            "plano_corte": corte["detalhes"]}
    total_pecas = sum(g["pecas"] for g in resumo_grupos.values())
    total_chapas = sum(g["chapas"] for g in resumo_grupos.values())
    total_fita = round(sum(g["fita_borda_m"]
                           for g in resumo_grupos.values()), 1)
    # ferragens por regra declarada propria (contagem, sem modelo)
    ferragens = {"dobradicas": 2 * 2 + 2 * 2 + 2,
                 "pares_corredica": 3 + 3,
                 "puxadores_perfil_gola": 4 + 3 + 4,
                 "modelo_carga": AUS, "preco": preco_com_fonte()}
    ferragens["total_itens_contados"] = (
        ferragens["dobradicas"] + ferragens["pares_corredica"]
        + ferragens["puxadores_perfil_gola"])
    # rodape de alvenaria: elemento do projeto sob inferiores+torre
    rod_comp_m = soma_inf / 1000
    rod_vol = (rod_comp_m * p["rodape_alvenaria_altura_mm"] / 1000
               * p["rodape_alvenaria_espessura_mm"] / 1000)
    rod_area = rod_comp_m * p["rodape_alvenaria_altura_mm"] / 1000
    passos = [
        {"passo": "soma inferiores + torre na parede",
         "formula": "2*balcao + gaveteiro + torre",
         "substituicao": f"2*{p['balcao_largura_mm']:.0f} + "
                         f"{p['gaveteiro_largura_mm']:.0f} + "
                         f"{torre_larg:.0f}",
         "valor": soma_inf, "unidade": "mm"},
        {"passo": "vao ate a parede (cota viva, inferiores)",
         "formula": "vao = parede - soma",
         "substituicao": f"{p['parede_mm']:.0f} - {soma_inf:.0f}",
         "valor": vao_inf, "unidade": "mm"},
        {"passo": "vao ate a parede (superiores + nicho)",
         "formula": "vao = parede - (2*superior + nicho)",
         "substituicao": f"{p['parede_mm']:.0f} - {soma_sup:.0f}",
         "valor": vao_sup, "unidade": "mm"},
        {"passo": "altura do nicho (destaque sobre vizinhos)",
         "formula": "superior_altura + destaque",
         "substituicao": f"{p['superior_altura_mm']:.0f} + "
                         f"{p['nicho_destaque_altura_mm']:.0f}",
         "valor": nicho_alt, "unidade": "mm"},
        {"passo": "profundidade do nicho (destaque a frente)",
         "formula": "superior_profundidade + destaque",
         "substituicao": f"{p['superior_profundidade_mm']:.0f} + "
                         f"{p['nicho_destaque_profundidade_mm']:.0f}",
         "valor": nicho_prof, "unidade": "mm"},
        {"passo": "volume do rodape de alvenaria",
         "formula": "comprimento*altura*espessura",
         "substituicao": f"{rod_comp_m:.2f}*"
                         f"{p['rodape_alvenaria_altura_mm'] / 1000:.2f}*"
                         f"{p['rodape_alvenaria_espessura_mm'] / 1000:.2f}",
         "valor": round(rod_vol, 4), "unidade": "m3"},
        {"passo": "total de pecas da sala (3 grupos)",
         "formula": "inferiores + superiores/nicho + torre",
         "substituicao": " + ".join(str(g["pecas"]) for g in
                                    resumo_grupos.values()),
         "valor": total_pecas, "unidade": "pecas"},
    ]
    alerta = ("alerta_vao_acima_do_declarado: resolver aumentando "
              "modulo ou distancia e decisao do dono/marceneiro"
              if vao_inf > p["alerta_vao_mm"] else "vao_dentro_do_alerta")
    return {
        "projeto_tipo": "cozinha inteira do projeto-tipo ficticio, "
                        "parede ancorada de 3,60 m",
        "guids": {n: guid(n) for n in (
            "parede-cozinha", "torre-quente-cozinha", "nicho-cozinha",
            "rodape-alvenaria-cozinha", "balcao-cozinha-1",
            "gaveteiro-cozinha", "tomada-cozinha")},
        "premissas_declaradas": p,
        "premissas_fonte": "declaradas do caso ficticio; medida de "
                           "campo e do RT/marceneiro",
        "normas_citadas": NORMAS,
        "passos": passos,
        "resultados": {
            "parede_mm": p["parede_mm"],
            "modulos": {"inferiores": 3, "superiores": 2, "nicho": 1,
                        "torre_quente": 1, "total": 7},
            "soma_inferiores_torre_mm": soma_inf,
            "vao_inferiores_mm": vao_inf,
            "vao_superiores_mm": vao_sup,
            "alerta_vao_mm": p["alerta_vao_mm"],
            "estado_vao": alerta,
            "nicho": {"largura_mm": p["nicho_largura_mm"],
                      "altura_mm": nicho_alt,
                      "profundidade_mm": nicho_prof,
                      "prateleiras": p["nicho_prateleiras"],
                      "portas": 0,
                      "acabamento_individual": (
                          EXT if p["nicho_individual_confirmado"]
                          else AUS + ": individual pede confirmacao")},
            "rodape_alvenaria": {
                "comprimento_m": round(rod_comp_m, 2),
                "altura_mm": p["rodape_alvenaria_altura_mm"],
                "espessura_mm": p["rodape_alvenaria_espessura_mm"],
                "recuo_mm": p["rodape_alvenaria_recuo_mm"],
                "volume_m3": round(rod_vol, 4),
                "area_revestimento_m2": round(rod_area, 3),
                "impermeabilizacao": AUS},
            "grupos": resumo_grupos,
            "total_pecas": total_pecas,
            "total_chapas": total_chapas,
            "total_fita_borda_m": total_fita,
            "ferragens": ferragens,
            "triangulos_modelo_leve": 160 + 60 + 240 + 320 + 420,
            "triangulos_render": 10000 + 4000 + 18000 + 22000 + 30000,
        },
        "ausencias_declaradas": AUSENCIAS,
        "veredito": AUS + ": veredito e do responsavel tecnico/"
                    "marceneiro; software e ferramenta",
        "selo": SELO,
    }


def editar_premissa(modelo, **kw):
    """Editar modulo recalcula o vao vivo, mesmo GUID; soma maior que
    a parede recusa sem clamp e o modelo nao muda."""
    atual = dict(getattr(modelo, "sala_premissas", PREMISSAS_CASO))
    desconhecida = set(kw) - set(PREMISSAS_CASO)
    if desconhecida:
        raise ValueError(f"premissa fora do escopo: {sorted(desconhecida)}")
    nova = {**atual, **kw}
    _validar(nova)
    modelo.sala_premissas = nova
    try:
        return memoria(modelo)
    except ValueError:
        modelo.sala_premissas = atual
        raise


def vista_orcamento_sala(modelo):
    r = memoria(modelo)["resultados"]
    itens = [
        {"item": "pecas da cozinha inteira (3 grupos)",
         "quantidade": r["total_pecas"], "unidade": "pecas",
         "preco": preco_com_fonte()},
        {"item": "chapas do plano de corte por grupo (veio respeitado)",
         "quantidade": r["total_chapas"], "unidade": "chapas",
         "preco": preco_com_fonte()},
        {"item": "fita de borda (regra declarada)",
         "quantidade": r["total_fita_borda_m"], "unidade": "m",
         "preco": preco_com_fonte()},
        {"item": "rodape de alvenaria (volume do elemento)",
         "quantidade": r["rodape_alvenaria"]["volume_m3"],
         "unidade": "m3", "preco": preco_com_fonte()},
        {"item": "aparelho, ferragem com modelo, circuito e coifa",
         "quantidade": AUS, "unidade": "-", "preco": preco_com_fonte(),
         "aviso": "aparelho/ferragem/circuito sao campo do RT"},
    ]
    return {"itens": itens, "total": AUS, "bdi": AUS, "selo": SELO}


def matriz_par_a_par_sala(modelo):
    m = memoria(modelo)
    guids = set(m["guids"].values())
    pares = [
        ("sala", "arquitetura", "vao vivo contra a parede ancorada"),
        ("sala", "torre_quente", "pecas da torre no resumo da sala"),
        ("sala", "eletrica", "tomada do mesmo modelo, circuito ausente"),
        ("sala", "orcamento", "pecas/chapas/fita/rodape sem preco"),
        ("sala", "pranchas", "MAR-02 do mesmo modelo"),
        ("sala", "contraventamento", "mesmo federado, parede comum"),
    ]
    return {"pares": [{"de": a, "para": b, "via": v,
                       "guids_no_modelo": guids <=
                       ({i["guid"] for i in modelo.instancias.values()}
                        | set(modelo.paredes))}
                      for a, b, v in pares],
            "selo": SELO}
