#!/usr/bin/env python3
"""Dimensionamento completo hidraulico + eletrico (rodada 34).

Outro sistema do projeto-tipo, sobre o MESMO federado um GUID das
rodadas 20-33 (parede ancorada terreo->cobertura, ponto de agua da
pia e tomada da cozinha hospedados): Netuno agua fria/esgoto/
reservatorio e Jupiter circuito da tomada, com memoria conferivel
a mao. Fecha a ausencia que as pranchas HID-01/ELE-01 da rodada 33
declaravam (vazao/diametro, carga/condutor) sem inventar tabela:
diametro e secao saem CONTINUOS requeridos; bitola comercial,
protecao/disjuntor, quadro, aterramento/SPDA, fabricante e preco
seguem ausencia declarada campo RT/fabricante.

PREMISSAS DECLARADAS DO CASO FICTICIO (conferir a aritmetica, nao
sao tabela de norma nem recomendacao): vazao da pia Q=0,25 L/s,
velocidade alvo 1,0 m/s, Hazen-Williams C=140, comprimento do
ramal 5,10 m derivado do tracado da planta HID-01 (2,10+3,00),
cota do ponto 1,10 m, carga por gravidade da cota de cobertura
(2,80 m, nivel do modelo), retorno de esgoto 0,8, Manning
n=0,013 e declividade 2% (secao plena declarada), consumo
150 L/pessoa.dia, 4 moradores, autonomia 2 dias; carga da tomada
2.000 W, tensao 127 V, fator de potencia 0,95, comprimento do
circuito 2,25 m em planta + altura da parede ancorada (2,80 m),
resistividade declarada 0,0175 ohm.mm2/m, queda alvo 3% e
densidade de corrente declarada 6 A/mm2 (criterio continuo do
caso, nao ampacidade de tabela), uso 2 h/dia em 30 dias.
Comparacao so com limite RT fornecido, nomeando a fonte; sem
limite, ausencia declarada e nenhum veredito. Recusa sem clamp
sem alterar o modelo: premissa nao positiva/desconhecida, fator
de retorno ou de potencia acima de 1, pressao residual negativa
(a gravidade declarada nao fecha), secao requerida acima do teto
declarado do circuito do caso (25 mm2, premissa). Norma citada
por numero e assunto (NBR 5626 agua fria, 8160 esgoto, 5410
instalacoes eletricas de baixa tensao, 6492 representacao),
tabela licenciada nao embutida. Selo anteprojeto: software e
ferramenta, veredito e do RT habilitado com ART/RRT.
"""
from __future__ import annotations

import math

from comum import SELO, guid, preco_com_fonte
import calculo
import disciplinas
import rampa

AUS = "ausencia_declarada"

PREMISSAS_CASO = {
    # Netuno
    "vazao_pia_l_s": 0.25, "velocidade_alvo_m_s": 1.0,
    "hazen_williams_c": 140.0, "comprimento_ramal_m": 5.10,
    "cota_ponto_agua_m": 1.10, "fator_retorno_esgoto": 0.8,
    "manning_n": 0.013, "declividade_esgoto": 0.02,
    "consumo_l_pessoa_dia": 150.0, "moradores": 4.0,
    "autonomia_dias": 2.0,
    # Jupiter
    "carga_tomada_w": 2000.0, "tensao_v": 127.0,
    "fator_potencia": 0.95, "comprimento_planta_circuito_m": 2.25,
    "resistividade_ohm_mm2_m": 0.0175, "queda_alvo_frac": 0.03,
    "densidade_corrente_a_mm2": 6.0, "teto_secao_circuito_mm2": 25.0,
    "uso_h_dia": 2.0, "dias_mes": 30.0,
}
NORMAS = [
    "ABNT NBR 5626 (sistemas prediais de agua fria e agua quente)",
    "ABNT NBR 8160 (sistemas prediais de esgoto sanitario)",
    "ABNT NBR 5410 (instalacoes eletricas de baixa tensao)",
    "ABNT NBR 6492 (representacao de projetos de arquitetura)",
]
AUSENCIAS = [
    "vazao real, simultaneidade e pressao da rede (RT/concessionaria)",
    "diametro comercial, material e fabricante do ramal (RT/fabricante)",
    "agua quente, ventilacao do esgoto e caixa de inspecao (RT)",
    "volume comercial e estrutura do reservatorio (RT/fabricante)",
    "carga real, demanda e fator de potencia medidos (RT)",
    "secao comercial, protecao/disjuntor e quadro (RT/fabricante)",
    "aterramento, SPDA e equipotencializacao (RT)",
    "edicao vigente e tabelas das normas citadas (copia licenciada do RT)",
    "preco, tarifa e BDI com fonte e data (Saturno/RT)",
]


def modelo_caso_sistemas():
    """Federado da rodada 33 intacto + premissas declaradas."""
    m = calculo.modelo_caso_calculo()
    m.sistemas_premissas = dict(PREMISSAS_CASO)
    return m


def _validar(p):
    for k, v in p.items():
        if v is None or v <= 0:
            raise ValueError(
                f"premissa {k} deve ser positiva, recebido {v!r}: "
                "recusado sem clamp, premissa e decisao do RT")
    if p["fator_retorno_esgoto"] > 1 or p["fator_potencia"] > 1:
        raise ValueError("fator de retorno/potencia acima de 1: "
                         "recusado sem clamp, premissa e do RT")
    if p["queda_alvo_frac"] >= 1:
        raise ValueError("queda alvo como fracao deve ser menor que 1: "
                         "recusado sem clamp")


def memoria(modelo, limites_rt=None):
    """Memoria hidraulica+eletrica conferivel a mao. Nao altera o
    modelo. limites_rt opcional: {pressao_residual_min_mca,
    queda_max_frac, velocidade_max_m_s} do RT."""
    p = dict(getattr(modelo, "sistemas_premissas", PREMISSAS_CASO))
    _validar(p)
    limites_rt = limites_rt or {}
    parede = disciplinas._parede(modelo)
    altura = parede["altura_m"]  # nivel cobertura - terreo (2,80)
    passos = []

    def passo(nome, formula, substituicao, valor, unidade):
        passos.append({"passo": nome, "formula": formula,
                       "substituicao": substituicao,
                       "valor": round(valor, 4), "unidade": unidade})
        return valor

    # --- Netuno: agua fria ---
    q = passo("vazao de projeto da pia", "Q = vazao declarada",
              f"{p['vazao_pia_l_s']} L/s", p["vazao_pia_l_s"] / 1000,
              "m3/s")
    area_req = passo("area requerida do ramal (velocidade alvo)",
                     "A = Q/v", f"{q}/{p['velocidade_alvo_m_s']}",
                     q / p["velocidade_alvo_m_s"], "m2")
    d_req = passo("diametro interno requerido continuo",
                  "D = raiz(4*A/pi)", f"raiz(4*{area_req}/pi)",
                  math.sqrt(4 * area_req / math.pi), "m")
    hf = passo("perda de carga do ramal (Hazen-Williams declarado)",
               "hf = 10,67*L*Q^1,852/(C^1,852*D^4,87)",
               f"10,67*{p['comprimento_ramal_m']}*{q}^1,852/"
               f"({p['hazen_williams_c']}^1,852*{d_req:.5f}^4,87)",
               10.67 * p["comprimento_ramal_m"] * q ** 1.852
               / (p["hazen_williams_c"] ** 1.852 * d_req ** 4.87), "mca")
    carga_grav = passo("carga por gravidade (cobertura - ponto)",
                       "H = cota_cobertura - cota_ponto",
                       f"{altura} - {p['cota_ponto_agua_m']}",
                       altura - p["cota_ponto_agua_m"], "mca")
    residual = passo("pressao residual no ponto",
                     "p_res = H - hf", f"{carga_grav} - {hf:.4f}",
                     carga_grav - hf, "mca")
    if residual < 0:
        raise ValueError(
            f"pressao residual {residual:.2f} mca negativa: a "
            "gravidade declarada nao fecha o ramal; recusado sem "
            "clamp, reservatorio/pressurizacao e decisao do RT")
    # --- Netuno: esgoto (Manning, secao plena declarada) ---
    q_esg = passo("vazao de retorno do esgoto", "Qe = retorno*Q",
                  f"{p['fator_retorno_esgoto']}*{q}",
                  p["fator_retorno_esgoto"] * q, "m3/s")
    d_esg = passo("diametro requerido do esgoto (Manning, secao plena)",
                  "D = [Qe*n/((pi/4)*(1/4)^(2/3)*raiz(S))]^(3/8)",
                  f"n={p['manning_n']}, S={p['declividade_esgoto']}",
                  (q_esg * p["manning_n"]
                   / ((math.pi / 4) * (1 / 4) ** (2 / 3)
                      * math.sqrt(p["declividade_esgoto"]))) ** (3 / 8),
                  "m")
    vol = passo("volume requerido do reservatorio",
                "V = moradores*consumo*autonomia",
                f"{p['moradores']}*{p['consumo_l_pessoa_dia']}*"
                f"{p['autonomia_dias']}",
                p["moradores"] * p["consumo_l_pessoa_dia"]
                * p["autonomia_dias"], "L")

    # --- Jupiter: circuito da tomada ---
    corrente = passo("corrente de projeto da tomada",
                     "I = P/(V*fp)",
                     f"{p['carga_tomada_w']}/({p['tensao_v']}*"
                     f"{p['fator_potencia']})",
                     p["carga_tomada_w"]
                     / (p["tensao_v"] * p["fator_potencia"]), "A")
    comp = passo("comprimento do circuito (planta + parede ancorada)",
                 "L = L_planta + altura_parede",
                 f"{p['comprimento_planta_circuito_m']} + {altura}",
                 p["comprimento_planta_circuito_m"] + altura, "m")
    s_queda = passo("secao requerida pela queda alvo",
                    "S = 2*rho*L*I/(queda_alvo*V)",
                    f"2*{p['resistividade_ohm_mm2_m']}*{comp}*"
                    f"{corrente:.3f}/({p['queda_alvo_frac']}*"
                    f"{p['tensao_v']})",
                    2 * p["resistividade_ohm_mm2_m"] * comp * corrente
                    / (p["queda_alvo_frac"] * p["tensao_v"]), "mm2")
    s_dens = passo("secao requerida pela densidade declarada",
                   "S = I/J", f"{corrente:.3f}/"
                   f"{p['densidade_corrente_a_mm2']}",
                   corrente / p["densidade_corrente_a_mm2"], "mm2")
    s_req = max(s_queda, s_dens)
    if s_req > p["teto_secao_circuito_mm2"]:
        raise ValueError(
            f"secao requerida {s_req:.2f} mm2 acima do teto "
            f"declarado do circuito ({p['teto_secao_circuito_mm2']} "
            "mm2): recusado sem clamp, circuito/quadro e decisao "
            "do RT")
    passo("secao requerida continua (maior criterio declarado)",
          "S_req = max(S_queda, S_densidade)",
          f"max({s_queda:.3f}, {s_dens:.3f})", s_req, "mm2")
    queda_v = passo("queda de tensao com a secao requerida",
                    "dV = 2*rho*L*I/S_req",
                    f"2*{p['resistividade_ohm_mm2_m']}*{comp}*"
                    f"{corrente:.3f}/{s_req:.3f}",
                    2 * p["resistividade_ohm_mm2_m"] * comp * corrente
                    / s_req, "V")
    energia = passo("energia mensal do uso declarado",
                    "E = P*uso*dias/1000",
                    f"{p['carga_tomada_w']}*{p['uso_h_dia']}*"
                    f"{p['dias_mes']}/1000",
                    p["carga_tomada_w"] * p["uso_h_dia"]
                    * p["dias_mes"] / 1000, "kWh/mes")

    def comparacao(valor, limite, nome, minimo=False):
        if limite is None:
            return {"valor": round(valor, 4), "limite": AUS,
                    "estado": AUS,
                    "aviso": f"{nome}: limite e campo do RT, sem "
                             "veredito do software"}
        dentro = valor >= limite if minimo else valor <= limite
        return {"valor": round(valor, 4), "limite": limite,
                "estado": "dentro_do_limite_rt" if dentro
                else "fora_do_limite_rt",
                "fonte": "campo do RT (ficticio no caso)"}

    return {
        "projeto_tipo": "casa unifamiliar ficticia, lote-base 10x20 m, "
                        "ambiente 3,60x2,40 m, parede ancorada "
                        "terreo->cobertura",
        "guids": {n: guid(n) for n in (
            "parede-cozinha", "ponto-agua-pia", "tomada-cozinha",
            "laje-cozinha", "viga-estrutura-cozinha")},
        "premissas_declaradas": p,
        "premissas_fonte": "declaradas do caso ficticio para conferir "
                           "a aritmetica; nao sao tabela de norma",
        "normas_citadas": NORMAS,
        "passos": passos,
        "resultados": {
            "vazao_pia_l_s": p["vazao_pia_l_s"],
            "diametro_ramal_requerido_mm": round(d_req * 1000, 2),
            "diametro_comercial_ramal": AUS,
            "perda_carga_ramal_mca": round(hf, 3),
            "carga_gravidade_mca": round(carga_grav, 3),
            "pressao_residual_mca": round(residual, 3),
            "vazao_esgoto_l_s": round(q_esg * 1000, 3),
            "diametro_esgoto_requerido_mm": round(d_esg * 1000, 2),
            "diametro_comercial_esgoto": AUS,
            "volume_reservatorio_requerido_l": round(vol, 1),
            "volume_comercial_reservatorio": AUS,
            "corrente_tomada_a": round(corrente, 3),
            "comprimento_circuito_m": round(comp, 2),
            "secao_por_queda_mm2": round(s_queda, 3),
            "secao_por_densidade_mm2": round(s_dens, 3),
            "secao_requerida_mm2": round(s_req, 3),
            "secao_comercial": AUS,
            "protecao_quadro": AUS,
            "queda_tensao_v": round(queda_v, 3),
            "queda_tensao_frac": round(queda_v / p["tensao_v"], 4),
            "energia_mensal_kwh": round(energia, 2),
        },
        "comparacoes_rt": {
            "pressao_residual": comparacao(
                residual, limites_rt.get("pressao_residual_min_mca"),
                "pressao residual", minimo=True),
            "velocidade": comparacao(
                p["velocidade_alvo_m_s"],
                limites_rt.get("velocidade_max_m_s"), "velocidade"),
            "queda": comparacao(
                queda_v / p["tensao_v"],
                limites_rt.get("queda_max_frac"), "queda de tensao"),
        },
        "ausencias_declaradas": AUSENCIAS,
        "veredito": AUS + ": veredito e do responsavel tecnico "
                    "habilitado com ART/RRT; software e ferramenta",
        "selo": SELO,
    }


def editar_premissa(modelo, **kw):
    """Editar premissa recalcula os dois sistemas, mesmos GUIDs;
    invalida ou que nao fecha: recusa sem clamp, modelo nao muda."""
    atual = dict(getattr(modelo, "sistemas_premissas", PREMISSAS_CASO))
    desconhecida = set(kw) - set(PREMISSAS_CASO)
    if desconhecida:
        raise ValueError(f"premissa fora do escopo: {sorted(desconhecida)}")
    nova = {**atual, **kw}
    _validar(nova)
    modelo.sistemas_premissas = nova
    try:
        return memoria(modelo)
    except ValueError:
        modelo.sistemas_premissas = atual
        raise


def mover_nivel_sistemas(modelo, nome, nova_cota_m):
    """Nivel muda: parede propaga e gravidade/comprimento do
    circuito recalculam com os mesmos GUIDs."""
    r = rampa.mover_nivel_rampa(modelo, nome, nova_cota_m)
    r["sistemas"] = memoria(modelo)["resultados"]
    return r


def vista_orcamento_sistemas(modelo):
    """Saturno: comprimentos/volumes do modelo; bitola, protecao e
    preco sem fonte ficam ausentes, total nunca zero."""
    r = memoria(modelo)["resultados"]
    p = modelo.sistemas_premissas
    itens = [
        {"item": "ramal de agua fria (comprimento do tracado)",
         "quantidade": p["comprimento_ramal_m"], "unidade": "m",
         "preco": preco_com_fonte()},
        {"item": "reservatorio (volume requerido continuo)",
         "quantidade": r["volume_reservatorio_requerido_l"],
         "unidade": "L", "preco": preco_com_fonte()},
        {"item": "condutor do circuito (comprimento ida)",
         "quantidade": r["comprimento_circuito_m"], "unidade": "m",
         "preco": preco_com_fonte()},
        {"item": "bitola comercial e protecao",
         "quantidade": AUS, "unidade": "-",
         "preco": preco_com_fonte(),
         "aviso": "secao comercial/disjuntor sao campo do RT"},
    ]
    return {"itens": itens, "total": AUS, "bdi": AUS, "selo": SELO}


def matriz_par_a_par_sistemas(modelo):
    m = memoria(modelo)
    guids = set(m["guids"].values())
    pares = [
        ("hidraulica", "arquitetura", "ponto na parede ancorada"),
        ("hidraulica", "estrutura", "reservatorio sobre a laje do caso"),
        ("eletrica", "arquitetura", "tomada na parede ancorada"),
        ("eletrica", "hidraulica", "mesmo ambiente, mesmo modelo"),
        ("sistemas", "orcamento", "comprimento/volume sem preco"),
        ("sistemas", "pranchas", "HID-02/ELE-02 do mesmo modelo"),
    ]
    return {"pares": [{"de": a, "para": b, "via": v,
                       "guids_no_modelo": guids <=
                       ({i["guid"] for i in modelo.instancias.values()}
                        | set(modelo.paredes))}
                      for a, b, v in pares],
            "selo": SELO}
