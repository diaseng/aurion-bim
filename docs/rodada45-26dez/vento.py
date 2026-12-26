#!/usr/bin/env python3
"""Acoes horizontais de vento (rodada 35) — proxima fatia do roadmap
apos o dimensionamento hidraulico/eletrico: pressao dinamica, forca
na fachada do projeto-tipo, cortante e momento de tombamento na base,
succao declarada na cobertura e excentricidade contra a normal do
pilar da rodada 33, tudo no MESMO federado um GUID (parede ancorada
terreo->cobertura 2,80 m, ambiente 3,60x2,40 m, lote-base 10x20).

PREMISSAS DECLARADAS DO CASO FICTICIO (conferir a aritmetica, nao sao
tabela de norma nem dado de Lavras): velocidade caracteristica
Vk=30 m/s declarada, q=0,613*Vk^2 (relacao fisica declarada),
coeficiente de arrasto da fachada Ca=1,2 declarado, coeficiente de
succao da cobertura -0,8 declarado, peso da cobertura 0,50 kN/m2
declarado. Velocidade basica do local, fatores S1/S2/S3, coeficientes
de pressao/forma, combinacoes e verificacao de estabilidade sao campo
do RT na copia licenciada: ausencia declarada, sem veredito. Comparacao
so com limite RT fornecido nomeando a fonte. Recusa sem clamp sem
alterar o modelo: premissa nao positiva/desconhecida, succao positiva
(sinal errado), levantamento liquido acima do peso declarado (a
ancoragem declarada nao fecha). Normas citadas por numero e assunto
(NBR 6123 vento, 8681 acoes e seguranca, 6118 concreto, 6492
representacao), tabela licenciada nao embutida. Selo anteprojeto:
software e ferramenta, veredito e do RT habilitado com ART/RRT.
"""
from __future__ import annotations

from comum import SELO, guid, preco_com_fonte
import calculo
import disciplinas
import rampa
import sistemas

AUS = "ausencia_declarada"
PREMISSAS_CASO = {
    "velocidade_caracteristica_m_s": 30.0,
    "coeficiente_pressao_dinamica": 0.613,
    "coeficiente_arrasto_fachada": 1.2,
    "coeficiente_succao_cobertura": -0.8,
    "peso_cobertura_kn_m2": 0.50,
}
NORMAS = [
    "ABNT NBR 6123 (forcas devidas ao vento em edificacoes)",
    "ABNT NBR 8681 (acoes e seguranca nas estruturas)",
    "ABNT NBR 6118 (projeto de estruturas de concreto)",
    "ABNT NBR 6492 (representacao de projetos de arquitetura)",
]
AUSENCIAS = [
    "velocidade basica do local e fatores topografico/rugosidade/"
    "estatistico (RT, copia licenciada)",
    "coeficientes de pressao e de forma reais da geometria (RT)",
    "combinacoes de acoes e coeficientes de ponderacao (RT)",
    "contraventamento, diafragma e caminho de carga horizontal (RT)",
    "ancoragem da cobertura e ligacoes (RT/fabricante)",
    "estabilidade global e deslocamento horizontal admissivel (RT)",
    "edicao vigente e tabelas das normas citadas (copia licenciada do RT)",
    "preco e BDI com fonte e data (Saturno/RT)",
]


def modelo_caso_vento():
    """Federado das rodadas 33/34 intacto + premissas declaradas."""
    m = sistemas.modelo_caso_sistemas()
    m.vento_premissas = dict(PREMISSAS_CASO)
    return m


def _validar(p):
    for k, v in p.items():
        if k == "coeficiente_succao_cobertura":
            if v is None or v >= 0:
                raise ValueError(
                    "coeficiente de succao deve ser negativo "
                    f"(succao), recebido {v!r}: recusado sem clamp, "
                    "sinal e decisao do RT")
            continue
        if v is None or v <= 0:
            raise ValueError(
                f"premissa {k} deve ser positiva, recebido {v!r}: "
                "recusado sem clamp, premissa e decisao do RT")


def memoria(modelo, limites_rt=None):
    """Memoria de vento conferivel a mao. Nao altera o modelo.
    limites_rt opcional: {cortante_max_kn, momento_tombamento_max_knm,
    excentricidade_max_m} do RT."""
    p = dict(getattr(modelo, "vento_premissas", PREMISSAS_CASO))
    _validar(p)
    limites_rt = limites_rt or {}
    parede = disciplinas._parede(modelo)
    altura, comp = parede["altura_m"], parede["comprimento_m"]
    nd = calculo.memoria(modelo)["resultados"]["nd_pilar_kn"]
    passos = []

    def passo(nome, formula, substituicao, valor, unidade):
        passos.append({"passo": nome, "formula": formula,
                       "substituicao": substituicao,
                       "valor": round(valor, 4), "unidade": unidade})
        return valor

    vk = p["velocidade_caracteristica_m_s"]
    q = passo("pressao dinamica declarada", "q = 0,613*Vk^2",
              f"{p['coeficiente_pressao_dinamica']}*{vk}^2",
              p["coeficiente_pressao_dinamica"] * vk ** 2, "N/m2")
    area_fachada = passo("area da fachada (parede ancorada)",
                         "A = comprimento*altura",
                         f"{comp}*{altura}", comp * altura, "m2")
    forca = passo("forca de vento na fachada",
                  "F = q*Ca*A/1000",
                  f"{q:.1f}*{p['coeficiente_arrasto_fachada']}*"
                  f"{area_fachada:.2f}/1000",
                  q * p["coeficiente_arrasto_fachada"]
                  * area_fachada / 1000, "kN")
    momento = passo("momento de tombamento na base (resultante a h/2)",
                    "M = F*h/2", f"{forca:.3f}*{altura}/2",
                    forca * altura / 2, "kN.m")
    excentricidade = passo(
        "excentricidade contra a normal do pilar (rodada 33)",
        "e = M/Nd", f"{momento:.3f}/{nd}", momento / nd, "m")
    area_cob = passo("area da cobertura (ambiente do caso)",
                     "A_cob = 3,60*2,40", "3,60*2,40", 3.60 * 2.40, "m2")
    succao = passo("forca de succao na cobertura",
                   "Fs = q*|Cs|*A_cob/1000",
                   f"{q:.1f}*{abs(p['coeficiente_succao_cobertura'])}*"
                   f"{area_cob:.2f}/1000",
                   q * abs(p["coeficiente_succao_cobertura"])
                   * area_cob / 1000, "kN")
    peso = passo("peso declarado da cobertura",
                 "W = peso*A_cob",
                 f"{p['peso_cobertura_kn_m2']}*{area_cob:.2f}",
                 p["peso_cobertura_kn_m2"] * area_cob, "kN")
    liquido = passo("levantamento liquido (succao - peso)",
                    "Fl = Fs - W", f"{succao:.3f} - {peso:.3f}",
                    succao - peso, "kN")
    if liquido > 0:
        raise ValueError(
            f"levantamento liquido {liquido:.2f} kN positivo: a "
            "succao declarada vence o peso declarado; recusado sem "
            "clamp, ancoragem e decisao do RT")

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
                        "ambiente 3,60x2,40 m, parede ancorada "
                        "terreo->cobertura",
        "guids": {n: guid(n) for n in (
            "parede-cozinha", "pilar-estrutura-cozinha",
            "viga-estrutura-cozinha", "laje-cozinha",
            "sapata-cozinha")},
        "premissas_declaradas": p,
        "premissas_fonte": "declaradas do caso ficticio para conferir "
                           "a aritmetica; nao sao tabela de norma nem "
                           "dado do local",
        "normas_citadas": NORMAS,
        "passos": passos,
        "resultados": {
            "pressao_dinamica_n_m2": round(q, 1),
            "area_fachada_m2": round(area_fachada, 2),
            "forca_fachada_kn": round(forca, 3),
            "cortante_base_kn": round(forca, 3),
            "momento_tombamento_knm": round(momento, 3),
            "nd_pilar_kn": nd,
            "excentricidade_m": round(excentricidade, 3),
            "area_cobertura_m2": round(area_cob, 2),
            "succao_cobertura_kn": round(succao, 3),
            "peso_cobertura_kn": round(peso, 3),
            "levantamento_liquido_kn": round(liquido, 3),
            "ancoragem_cobertura": AUS,
            "contraventamento": AUS,
        },
        "comparacoes_rt": {
            "cortante": comparacao(
                forca, limites_rt.get("cortante_max_kn"), "cortante"),
            "tombamento": comparacao(
                momento, limites_rt.get("momento_tombamento_max_knm"),
                "momento de tombamento"),
            "excentricidade": comparacao(
                excentricidade,
                limites_rt.get("excentricidade_max_m"),
                "excentricidade"),
        },
        "ausencias_declaradas": AUSENCIAS,
        "veredito": AUS + ": veredito e do responsavel tecnico "
                    "habilitado com ART/RRT; software e ferramenta",
        "selo": SELO,
    }


def editar_premissa(modelo, **kw):
    atual = dict(getattr(modelo, "vento_premissas", PREMISSAS_CASO))
    desconhecida = set(kw) - set(PREMISSAS_CASO)
    if desconhecida:
        raise ValueError(f"premissa fora do escopo: {sorted(desconhecida)}")
    nova = {**atual, **kw}
    _validar(nova)
    modelo.vento_premissas = nova
    try:
        return memoria(modelo)
    except ValueError:
        modelo.vento_premissas = atual
        raise


def mover_nivel_vento(modelo, nome, nova_cota_m):
    """Nivel muda: parede propaga e fachada/forca/momento recalculam
    com os mesmos GUIDs."""
    r = rampa.mover_nivel_rampa(modelo, nome, nova_cota_m)
    r["vento"] = memoria(modelo)["resultados"]
    return r


def vista_orcamento_vento(modelo):
    r = memoria(modelo)["resultados"]
    itens = [
        {"item": "area de fachada exposta ao vento declarado",
         "quantidade": r["area_fachada_m2"], "unidade": "m2",
         "preco": preco_com_fonte()},
        {"item": "ancoragem da cobertura e contraventamento",
         "quantidade": AUS, "unidade": "-",
         "preco": preco_com_fonte(),
         "aviso": "ancoragem/contraventamento sao campo do RT"},
    ]
    return {"itens": itens, "total": AUS, "bdi": AUS, "selo": SELO}


def matriz_par_a_par_vento(modelo):
    m = memoria(modelo)
    guids = set(m["guids"].values())
    pares = [
        ("vento", "arquitetura", "fachada e a parede ancorada"),
        ("vento", "estrutura", "excentricidade contra o Nd do pilar"),
        ("vento", "cobertura", "succao contra o peso declarado"),
        ("vento", "fundacao", "tombamento chega a sapata do caso"),
        ("vento", "orcamento", "area sem preco, ancoragem ausente"),
        ("vento", "pranchas", "EST-03 do mesmo modelo"),
    ]
    return {"pares": [{"de": a, "para": b, "via": v,
                       "guids_no_modelo": guids <=
                       ({i["guid"] for i in modelo.instancias.values()}
                        | set(modelo.paredes))}
                      for a, b, v in pares],
            "selo": SELO}
