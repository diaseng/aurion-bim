#!/usr/bin/env python3
"""Acabamentos de piso e teto/forro no federado um GUID (rodada 26).

Continuacao dos acabamentos de parede da rodada 25 (confirmados no
Aurion pelo dono): piso, soleira, forro e sanca do mesmo ambiente
ficticio (cozinha 3,60 x 2,40 m, paredes do layout em L do caso),
hospedados na parede ancorada a niveis do mesmo ModeloFederado,
sem espelho. Catalogo 92 -> 100 (8 familias de piso/teto; ceramico,
porcelanato, madeira e vinilico entram por adicionar_piso_teto).

Conta a mao da medida declarada, nao especificacao: material/marca,
classe/PEI e escorregamento do piso, rejunte/argamassa, perda/
recorte, estrutura e pendurais do forro, pe-direito minimo e
compatibilidade com luminaria/MEP sao ausencia declarada campo
RT/fabricante. Norma citada por numero e assunto, sem tabela
embutida: ABNT NBR 13818 (placas ceramicas para revestimento) e
ABNT NBR 15575 (desempenho de edificacoes habitacionais); edicao
vigente e limite sao do RT. Preco so com fonte e data; total/BDI
ausentes, nunca zero. Proxy da viewport x render separados.
Selo anteprojeto: software e ferramenta, veredito e do RT ART/RRT.
"""
from __future__ import annotations
import math

from comum import SELO, guid, preco_com_fonte
import acabamentos
import disciplinas
import familias

AUS = "ausencia_declarada"
ESCOPO = {"piso-ceramico", "piso-porcelanato", "piso-madeira",
          "piso-vinilico", "soleira-pedra", "forro-gesso",
          "forro-pvc", "sanca-gesso"}
NOMES = ("piso-cozinha", "soleira-cozinha", "forro-cozinha",
         "sanca-cozinha")
# ambiente ficticio declarado: paredes do layout em L do caso
AMB_L, AMB_C = 3.60, 2.40


def _inst(modelo, nome):
    return modelo.instancias[guid(nome)]


def _pos(nome, v):
    if v is None or v <= 0:
        raise ValueError(f"{nome} deve ser positivo, recebido {v!r}")


def _pecas(area, pl, pa):
    # razao arredondada antes do teto (achado rodada 25: ceil de
    # ponto flutuante inflava a peca)
    return math.ceil(round(area / (pl * pa), 9))


def modelo_caso_piso_teto():
    """Federado da rodada 25 + piso/teto do ambiente da cozinha.

    Declarado do caso ficticio: piso porcelanato peca 0,60x0,60 m;
    soleira vao 0,90 m x largura 0,15 m; forro de gesso placa
    0,60x1,20 m com rebaixo de 0,15 m sob a cobertura (2,80 m);
    sanca no perimetro bruto do ambiente. Nenhum material, classe,
    perda ou estrutura e afirmado."""
    m = acabamentos.modelo_caso_acabamentos()
    parede = disciplinas._parede(m)
    area = round(AMB_L * AMB_C, 3)
    m.inserir_familia(
        "piso-porcelanato", "piso-cozinha",
        parametros={"ambiente_largura_m": AMB_L,
                    "ambiente_comprimento_m": AMB_C, "area_m2": area,
                    "peca_largura_m": 0.60, "peca_comprimento_m": 0.60,
                    "pecas_sem_perda": _pecas(area, 0.60, 0.60)},
        nivel="terreo", hospedeiro_guid=parede["guid"])
    m.inserir_familia(
        "soleira-pedra", "soleira-cozinha",
        parametros={"vao_m": 0.90, "largura_m": 0.15,
                    "area_m2": round(0.90 * 0.15, 3), "unidades": 1},
        nivel="terreo", hospedeiro_guid=parede["guid"])
    altura = parede["altura_m"]
    m.inserir_familia(
        "forro-gesso", "forro-cozinha",
        parametros={"area_m2": area, "placa_largura_m": 0.60,
                    "placa_comprimento_m": 1.20,
                    "placas_sem_perda": _pecas(area, 0.60, 1.20),
                    "rebaixo_m": 0.15,
                    "pe_direito_livre_m": round(altura - 0.15, 3)},
        nivel="cobertura", hospedeiro_guid=parede["guid"])
    m.inserir_familia(
        "sanca-gesso", "sanca-cozinha",
        parametros={"perimetro_bruto_m": round(2 * (AMB_L + AMB_C), 3),
                    "desconto_cantos": AUS},
        nivel="cobertura", hospedeiro_guid=parede["guid"])
    return m


def sincronizar_piso_teto(modelo):
    """Nivel/ambiente mudou: pe-direito livre deriva da altura da
    parede ancorada menos o rebaixo declarado, mesmo GUID; area de
    piso/forro e perimetro da sanca derivam do ambiente declarado.
    Sem clamp: rebaixo que nao cabe acusa em vez de encolher."""
    parede = disciplinas._parede(modelo)
    piso = _inst(modelo, "piso-cozinha")["parametros"]
    area = round(piso["ambiente_largura_m"]
                 * piso["ambiente_comprimento_m"], 3)
    piso["area_m2"] = area
    piso["pecas_sem_perda"] = _pecas(area, piso["peca_largura_m"],
                                     piso["peca_comprimento_m"])
    forro = _inst(modelo, "forro-cozinha")["parametros"]
    forro["area_m2"] = area
    forro["placas_sem_perda"] = _pecas(area, forro["placa_largura_m"],
                                       forro["placa_comprimento_m"])
    forro["pe_direito_livre_m"] = round(
        parede["altura_m"] - forro["rebaixo_m"], 3)
    sanca = _inst(modelo, "sanca-cozinha")["parametros"]
    sanca["perimetro_bruto_m"] = round(
        2 * (piso["ambiente_largura_m"]
             + piso["ambiente_comprimento_m"]), 3)
    return {"parede_guid": parede["guid"],
            "altura_parede_m": parede["altura_m"],
            "area_ambiente_m2": area,
            "pecas_piso_sem_perda": piso["pecas_sem_perda"],
            "placas_forro_sem_perda": forro["placas_sem_perda"],
            "pe_direito_livre_m": forro["pe_direito_livre_m"],
            "rebaixo_cabe_na_altura":
                forro["rebaixo_m"] < parede["altura_m"],
            "perimetro_sanca_bruto_m": sanca["perimetro_bruto_m"],
            "selo": SELO}


def mover_nivel_piso_teto(modelo, nome, nova_cota_m):
    """Arquitetura escreve de volta: nivel -> parede -> acabamentos
    de parede (rodada 25) e piso/teto, GUIDs estaveis."""
    r = acabamentos.mover_nivel_acabamentos(modelo, nome, nova_cota_m)
    r["piso_teto"] = sincronizar_piso_teto(modelo)
    return r


def editar_ambiente(modelo, largura_m=None, comprimento_m=None,
                    peca_largura_m=None, peca_comprimento_m=None):
    """Nova medida do ambiente/peca mantem GUIDs e recalcula piso,
    forro e sanca juntos. Medida nao positiva e recusada."""
    piso = _inst(modelo, "piso-cozinha")["parametros"]
    for nome, v in (("largura_m", largura_m),
                    ("comprimento_m", comprimento_m),
                    ("peca_largura_m", peca_largura_m),
                    ("peca_comprimento_m", peca_comprimento_m)):
        if v is not None:
            _pos(nome, v)
    if largura_m is not None:
        piso["ambiente_largura_m"] = largura_m
    if comprimento_m is not None:
        piso["ambiente_comprimento_m"] = comprimento_m
    if peca_largura_m is not None:
        piso["peca_largura_m"] = peca_largura_m
    if peca_comprimento_m is not None:
        piso["peca_comprimento_m"] = peca_comprimento_m
    sincronizar_piso_teto(modelo)
    return vista_piso_teto(modelo)


def editar_rebaixo_forro(modelo, rebaixo_m):
    """Rebaixo maior ou igual a altura da parede e recusado, nunca
    clampado; pe-direito minimo de norma e campo do RT."""
    parede = disciplinas._parede(modelo)
    _pos("rebaixo_m", rebaixo_m)
    if rebaixo_m >= parede["altura_m"]:
        raise ValueError(
            f"rebaixo {rebaixo_m} m nao cabe na altura de "
            f"{parede['altura_m']} m: recusado sem clamp, "
            "decisao do RT/projetista")
    _inst(modelo, "forro-cozinha")["parametros"]["rebaixo_m"] = rebaixo_m
    sincronizar_piso_teto(modelo)
    return vista_piso_teto(modelo)


def adicionar_piso_teto(modelo, tipo, nome_instancia, parametros=None):
    """Piso/teto escreve de volta no mesmo ambiente; tipo fora do
    escopo e recusado (ceramico/madeira/vinilico/PVC do catalogo
    entram por aqui, sem preco inventado)."""
    if tipo not in ESCOPO:
        raise ValueError(f"piso/teto fora do escopo: {tipo}")
    parede = disciplinas._parede(modelo)
    nivel = "cobertura" if tipo.startswith(("forro", "sanca")) \
        else "terreo"
    return modelo.inserir_familia(
        tipo, nome_instancia, parametros=parametros or {},
        nivel=nivel, hospedeiro_guid=parede["guid"])


def vista_piso_teto(modelo):
    parede = disciplinas._parede(modelo)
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
    return {"aba": "piso-teto", "modulo": "Vesta — piso e teto",
            "parede_guid": parede["guid"],
            "altura_parede_m": parede["altura_m"],
            "itens": itens,
            "material_marca": AUS, "classe_pei_escorregamento": AUS,
            "rejunte_argamassa": AUS, "perda_recorte_pct": AUS,
            "estrutura_pendurais_forro": AUS,
            "pe_direito_minimo_norma": AUS,
            "compatibilidade_forro_luminaria_mep": AUS,
            "normas_citadas": [
                "ABNT NBR 13818 — placas ceramicas para revestimento "
                "(numero e assunto; tabela/edicao vigente do RT)",
                "ABNT NBR 15575 — desempenho de edificacoes "
                "habitacionais (numero e assunto; limite do RT)"],
            "triangulos_modelo_leve": cena["valor"],
            "triangulos_render": cena["detalhes"]["triangulos_render"],
            "aviso": ("Area, pecas e placas derivadas da medida "
                      "declarada; material, classe, perda, estrutura "
                      "do forro e pe-direito minimo sao campo do "
                      "RT/fabricante."),
            "selo": SELO}


def vista_orcamento_piso_teto(modelo):
    """Saturno: quantitativo de piso/teto (m2, un, m bruto); preco
    so com fonte e data, total/BDI ausentes declarados."""
    v = vista_piso_teto(modelo)
    por = {i["nome"]: i["parametros"] for i in v["itens"]}
    quantitativo = [
        {"item": "piso-porcelanato",
         "quantidade": por["piso-cozinha"]["area_m2"], "unidade": "m2",
         "pecas_sem_perda": por["piso-cozinha"]["pecas_sem_perda"],
         "preco": preco_com_fonte()},
        {"item": "soleira-pedra", "quantidade": 1, "unidade": "un",
         "area_m2": por["soleira-cozinha"]["area_m2"],
         "preco": preco_com_fonte()},
        {"item": "forro-gesso",
         "quantidade": por["forro-cozinha"]["area_m2"],
         "unidade": "m2",
         "placas_sem_perda": por["forro-cozinha"]["placas_sem_perda"],
         "preco": preco_com_fonte()},
        {"item": "sanca-gesso",
         "quantidade": por["sanca-cozinha"]["perimetro_bruto_m"],
         "unidade": "m (bruto, cantos ausentes)",
         "preco": preco_com_fonte()},
    ]
    return {"aba": "orcamento-piso-teto", "modulo": "Saturno",
            "quantitativo": quantitativo,
            "total_parcial": AUS, "total_geral": AUS, "bdi": AUS,
            "aviso": ("Quantidade do modelo; preco so com fonte e "
                      "data (base importada pelo usuario, nao "
                      "embutida). Total ausente, nunca zero."),
            "selo": SELO}


def matriz_par_a_par_piso_teto(modelo):
    parede = disciplinas._parede(modelo)
    pares = [
        ("piso-teto", "arquitetura", guid("piso-cozinha"),
         "piso e forro hospedados na parede ancorada, mesmo GUID"),
        ("arquitetura", "piso-teto", parede["guid"],
         "mover nivel propaga pe-direito livre do forro"),
        ("piso-teto", "orcamento", guid("forro-cozinha"),
         "area e placas entram no quantitativo Saturno"),
        ("piso-teto", "luminotecnico", guid("forro-cozinha"),
         "forro no nivel cobertura da luminaria: compatibilidade "
         "campo do RT, sem clash afirmado"),
        ("piso-teto", "acessibilidade", guid("soleira-cozinha"),
         "soleira no vao declarado; desnivel/acessibilidade campo "
         "do RT, sem limite afirmado"),
    ]
    conhecidos = set(modelo.paredes) | set(modelo.instancias)
    return [{"origem": o, "destino": d, "guid": g, "propaga": p,
             "guid_no_modelo": g in conhecidos, "selo": SELO}
            for o, d, g, p in pares]
