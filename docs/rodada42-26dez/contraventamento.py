#!/usr/bin/env python3
"""Contraventamento e caminho de carga horizontal (rodada 36) —
proxima fatia do roadmap apos o vento da rodada 35: a forca/cortante
declarada (6,673 kN) desce pelo diafragma da cobertura, distribui-se
pelas linhas de contraventamento declaradas, vira axial na diagonal
do painel, binario de tombamento na fundacao e deslocamento estimado
pela rigidez declarada, tudo no MESMO federado um GUID (parede
ancorada 3,60x2,80 m, ambiente 3,60x2,40 m, lote-base 10x20).

PREMISSAS DECLARADAS DO CASO FICTICIO (conferir a aritmetica, nao sao
tabela de norma): 2 linhas de contraventamento repartindo o cortante
igualmente (rigidez igual declarada), painel de 3,60 m de largura
(o comprimento da parede ancorada) x altura da parede, 1 diagonal
ativa por linha (a outra do X fica nomeada, sem contar duas vezes),
profundidade do diafragma 2,40 m (ambiente do caso), rigidez lateral
declarada 5000 kN/m por linha so para estimar deslocamento.
Dimensionamento completo da solicitacao aqui; resistencia da secao,
material, ligacoes/ancoragem, combinacoes, estabilidade global e
deslocamento admissivel sao responsabilidade do RT na copia
licenciada: ausencia declarada, sem veredito. Comparacao so com
limite RT fornecido nomeando a fonte. Recusa sem clamp sem alterar o
modelo: premissa nao positiva/desconhecida, numero de linhas nao
inteiro. Normas citadas por numero e assunto (NBR 6123 vento, 8681
acoes, 6118 concreto, 8800 aco conforme aplicavel, 6492
representacao), tabela licenciada nao embutida. Proxy leve na
viewport, qualidade so no render. Selo anteprojeto: software e
ferramenta, veredito e do RT habilitado com ART/RRT.
"""
from __future__ import annotations

import math

from comum import SELO, guid, preco_com_fonte
import torre_quente
import vento

AUS = "ausencia_declarada"
PREMISSAS_CASO = {
    "linhas_contraventamento": 2,
    "largura_painel_m": 3.60,
    "profundidade_diafragma_m": 2.40,
    "rigidez_linha_kn_m": 5000.0,
    "diagonais_ativas_por_linha": 1,
}
NORMAS = [
    "ABNT NBR 6123 (forcas devidas ao vento em edificacoes)",
    "ABNT NBR 8681 (acoes e seguranca nas estruturas)",
    "ABNT NBR 6118 (projeto de estruturas de concreto)",
    "ABNT NBR 8800 (estruturas de aco, conforme aplicavel)",
    "ABNT NBR 6492 (representacao de projetos de arquitetura)",
]
AUSENCIAS = [
    "material, secao e resistencia da diagonal e dos montantes (RT)",
    "ligacoes, chapas, parafusos/solda e ancoragem na fundacao (RT)",
    "combinacoes de acoes e coeficientes de ponderacao (RT)",
    "rigidez real do diafragma, coletores e cordas (RT)",
    "estabilidade global, efeitos de segunda ordem e torcao (RT)",
    "deslocamento horizontal admissivel (RT, copia licenciada)",
    "edicao vigente e tabelas das normas citadas (copia licenciada do RT)",
    "preco e BDI com fonte e data (Saturno/RT)",
]
TRI_LEVE, TRI_RENDER = 180, 12000


def modelo_caso_contraventamento():
    """Federado torre/vento intacto + contraventamento instanciado."""
    m = torre_quente.modelo_caso_torre()
    m.contraventamento_premissas = dict(PREMISSAS_CASO)
    inst = {"nome": "contraventamento-cozinha",
            "tipo": "contraventamento",
            "guid": guid("contraventamento-cozinha"),
            "hospedeiro_guid": guid("parede-cozinha"),
            "triangulos_modelo_leve": TRI_LEVE,
            "triangulos_render": TRI_RENDER, "selo": SELO}
    m.instancias[inst["guid"]] = inst
    return m


def _validar(p):
    for k in ("linhas_contraventamento", "diagonais_ativas_por_linha"):
        if not isinstance(p[k], int) or isinstance(p[k], bool) \
                or p[k] <= 0:
            raise ValueError(
                f"premissa {k} deve ser inteiro positivo, recebido "
                f"{p[k]!r}: recusado sem clamp, decisao do RT")
    for k in ("largura_painel_m", "profundidade_diafragma_m",
              "rigidez_linha_kn_m"):
        if p[k] is None or p[k] <= 0:
            raise ValueError(
                f"premissa {k} deve ser positiva, recebido {p[k]!r}: "
                "recusado sem clamp, premissa e decisao do RT")


def memoria(modelo, limites_rt=None):
    """Memoria do caminho horizontal conferivel a mao. Nao altera o
    modelo. limites_rt opcional: {axial_diagonal_max_kn,
    deslocamento_max_mm, fluxo_diafragma_max_kn_m} do RT."""
    p = dict(getattr(modelo, "contraventamento_premissas",
                     PREMISSAS_CASO))
    _validar(p)
    limites_rt = limites_rt or {}
    rv = vento.memoria(modelo)["resultados"]
    forca, momento = rv["cortante_base_kn"], rv["momento_tombamento_knm"]
    altura = 2.80
    import disciplinas
    altura = disciplinas._parede(modelo)["altura_m"]
    passos = []

    def passo(nome, formula, sub, valor, unidade):
        passos.append({"passo": nome, "formula": formula,
                       "substituicao": sub, "valor": round(valor, 4),
                       "unidade": unidade})
        return valor

    fluxo = passo("fluxo de cisalhamento no diafragma da cobertura",
                  "qd = F / profundidade_diafragma",
                  f"{forca:.3f}/{p['profundidade_diafragma_m']:.2f}",
                  forca / p["profundidade_diafragma_m"], "kN/m")
    cort_linha = passo("cortante por linha de contraventamento",
                       "Vl = F / n_linhas (rigidez igual declarada)",
                       f"{forca:.3f}/{p['linhas_contraventamento']}",
                       forca / p["linhas_contraventamento"], "kN")
    diag = passo("comprimento da diagonal do painel",
                 "Ld = sqrt(largura^2 + altura^2)",
                 f"sqrt({p['largura_painel_m']:.2f}^2+{altura:.2f}^2)",
                 math.hypot(p["largura_painel_m"], altura), "m")
    cos_t = p["largura_painel_m"] / diag
    angulo = passo("angulo da diagonal com a horizontal",
                   "theta = atan(altura/largura)",
                   f"atan({altura:.2f}/{p['largura_painel_m']:.2f})",
                   math.degrees(math.atan2(altura,
                                           p["largura_painel_m"])),
                   "graus")
    axial = passo("axial de tracao na diagonal ativa",
                  "N = Vl / (cos(theta)*diagonais_ativas)",
                  f"{cort_linha:.3f}/({cos_t:.3f}*"
                  f"{p['diagonais_ativas_por_linha']})",
                  cort_linha / (cos_t
                                * p["diagonais_ativas_por_linha"]),
                  "kN")
    vertical = passo("componente vertical da diagonal no montante",
                     "Nv = N*sin(theta)",
                     f"{axial:.3f}*{altura / diag:.3f}",
                     axial * altura / diag, "kN")
    binario = passo("binario de tombamento na fundacao (tracao/compressao)",
                    "T = C = M / largura_painel",
                    f"{momento:.3f}/{p['largura_painel_m']:.2f}",
                    momento / p["largura_painel_m"], "kN")
    desl = passo("deslocamento estimado no topo (rigidez declarada)",
                 "delta = Vl / rigidez_linha * 1000",
                 f"{cort_linha:.3f}/{p['rigidez_linha_kn_m']:.0f}*1000",
                 cort_linha / p["rigidez_linha_kn_m"] * 1000, "mm")
    soma = passo("conferencia: soma dos cortantes das linhas",
                 "n*Vl = F",
                 f"{p['linhas_contraventamento']}*{cort_linha:.3f}",
                 p["linhas_contraventamento"] * cort_linha, "kN")

    def comparacao(valor, limite, nome):
        if limite is None:
            return {"valor": round(valor, 4), "limite": AUS,
                    "estado": AUS,
                    "aviso": f"{nome}: limite e campo do RT, sem "
                             "veredito do software"}
        return {"valor": round(valor, 4), "limite": limite,
                "estado": "dentro_do_limite_rt" if valor <= limite
                else "fora_do_limite_rt",
                "fonte": "campo do RT (ficticio no caso)"}

    return {
        "projeto_tipo": "casa unifamiliar ficticia, lote-base 10x20 m, "
                        "caminho de carga horizontal do vento declarado",
        "guids": {n: guid(n) for n in (
            "parede-cozinha", "contraventamento-cozinha",
            "pilar-estrutura-cozinha", "laje-cozinha",
            "sapata-cozinha", "torre-quente-cozinha")},
        "premissas_declaradas": p,
        "premissas_fonte": "declaradas do caso ficticio para conferir "
                           "a aritmetica; nao sao tabela de norma",
        "normas_citadas": NORMAS,
        "passos": passos,
        "resultados": {
            "cortante_base_kn": forca,
            "momento_tombamento_knm": momento,
            "fluxo_diafragma_kn_m": round(fluxo, 3),
            "linhas": p["linhas_contraventamento"],
            "cortante_por_linha_kn": round(cort_linha, 3),
            "painel_m": [p["largura_painel_m"], altura],
            "diagonal_m": round(diag, 3),
            "angulo_diagonal_graus": round(angulo, 2),
            "axial_diagonal_kn": round(axial, 3),
            "componente_vertical_kn": round(vertical, 3),
            "binario_fundacao_kn": round(binario, 3),
            "deslocamento_estimado_mm": round(desl, 3),
            "conferencia_soma_cortantes_kn": round(soma, 3),
            "resistencia_secao": AUS,
            "ligacoes_ancoragem": AUS,
            "triangulos_modelo_leve": TRI_LEVE,
            "triangulos_render": TRI_RENDER,
        },
        "comparacoes_rt": {
            "axial_diagonal": comparacao(
                axial, limites_rt.get("axial_diagonal_max_kn"),
                "axial da diagonal"),
            "deslocamento": comparacao(
                desl, limites_rt.get("deslocamento_max_mm"),
                "deslocamento no topo"),
            "fluxo_diafragma": comparacao(
                fluxo, limites_rt.get("fluxo_diafragma_max_kn_m"),
                "fluxo no diafragma"),
        },
        "ausencias_declaradas": AUSENCIAS,
        "veredito": AUS + ": veredito e do responsavel tecnico "
                    "habilitado com ART/RRT; software e ferramenta",
        "selo": SELO,
    }


def editar_premissa(modelo, **kw):
    atual = dict(getattr(modelo, "contraventamento_premissas",
                         PREMISSAS_CASO))
    desconhecida = set(kw) - set(PREMISSAS_CASO)
    if desconhecida:
        raise ValueError(f"premissa fora do escopo: {sorted(desconhecida)}")
    nova = {**atual, **kw}
    _validar(nova)
    modelo.contraventamento_premissas = nova
    try:
        return memoria(modelo)
    except ValueError:
        modelo.contraventamento_premissas = atual
        raise


def vista_orcamento_contraventamento(modelo):
    r = memoria(modelo)["resultados"]
    itens = [
        {"item": "diagonais de contraventamento (comprimento total)",
         "quantidade": round(r["diagonal_m"] * r["linhas"], 3),
         "unidade": "m", "preco": preco_com_fonte()},
        {"item": "secao, ligacoes e ancoragem do contraventamento",
         "quantidade": AUS, "unidade": "-", "preco": preco_com_fonte(),
         "aviso": "secao/ligacao/ancoragem sao campo do RT"},
    ]
    return {"itens": itens, "total": AUS, "bdi": AUS, "selo": SELO}


def matriz_par_a_par_contraventamento(modelo):
    m = memoria(modelo)
    guids = set(m["guids"].values())
    pares = [
        ("contraventamento", "vento", "cortante declarado distribui"),
        ("contraventamento", "cobertura", "diafragma e fluxo qd"),
        ("contraventamento", "estrutura", "axial e componente vertical"),
        ("contraventamento", "fundacao", "binario de tombamento"),
        ("contraventamento", "orcamento", "comprimento sem preco"),
        ("contraventamento", "pranchas", "EST-04 do mesmo modelo"),
    ]
    return {"pares": [{"de": a, "para": b, "via": v,
                       "guids_no_modelo": guids <=
                       ({i["guid"] for i in modelo.instancias.values()}
                        | set(modelo.paredes))}
                      for a, b, v in pares],
            "selo": SELO}
