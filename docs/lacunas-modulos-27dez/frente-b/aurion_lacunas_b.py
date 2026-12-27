"""Aurion BIM — Frente B (MEP, Flora, Naiade), 27/12/2026.

Kernel Python stdlib atrás da tela (interface congelada; sem UI).
Regra pétrea: software é ferramenta, veredito é do profissional habilitado (RT).
Parâmetro normativo sem fonte citável = premissa declarada de entrada,
fail-closed: sem premissa, recusa nomeada. Recusas sem clamp (nada é
ajustado silenciosamente para caber). Dispensa de sistema de incêndio
nunca é presumida. Norma de piscina: edição = ausência declarada.

Métodos (fontes em LACUNAS-B.md, consultadas 27/12/2026):
- Hazen-Williams SI: hf = 10,67·L·Q^1,852/(C^1,852·D^4,87) [m, m³/s, m].
- CBMMG IT 17 (hidrantes/mangotinhos), IT 18 (chuveiros automáticos),
  IT 08 (saídas de emergência, ref. NBR 9077): existência/escopo citáveis;
  parâmetros de dimensionamento entram como premissa declarada, sem
  transcrever tabelas.
- HVAC: Qtotal = Qtransmissão + Qocupação + Qiluminação (+Qequip./solar
  se premissa declarada); 1 W = 3,412142 BTU/h; 1 TR = 3517 W (conversões).
- Irrigação: 1 mm de lâmina sobre 1 m² = 1 L; lâmina bruta = líquida/eficiência.
- Piscina/lago: V = A·profundidade média; Qfiltração = V/tempo de renovação
  (tempo = premissa declarada; tabela normativa NÃO adotada).
"""
from __future__ import annotations

import heapq
import math

SELO = {
    "ferramenta": "Aurion BIM — kernel Frente B (MEP/Flora/Naiade)",
    "natureza": "ferramenta de cálculo; veredito é do profissional habilitado",
    "rt_nome": None,          # vazio até o RT assinar — nunca preenchido pelo software
    "rt_registro": None,
    "rt_assinatura": None,
    "estado": "anteprojeto — RT 0/21",
}


class Recusa(ValueError):
    """Recusa fail-closed, com código estável. Nunca há clamp."""

    def __init__(self, codigo: str, detalhe: str):
        super().__init__(f"{codigo}: {detalhe}")
        self.codigo = codigo
        self.detalhe = detalhe


def _pos(nome, valor, *, permitir_zero=False):
    if valor is None:
        raise Recusa("PREMISSA_AUSENTE", f"{nome} é premissa declarada obrigatória")
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not math.isfinite(valor):
        raise Recusa("VALOR_INVALIDO", f"{nome}={valor!r} não é número finito")
    if valor < 0 or (valor == 0 and not permitir_zero):
        raise Recusa("VALOR_FORA_DE_FAIXA", f"{nome}={valor} (sem clamp)")
    return float(valor)


def _premissa(premissas, chave):
    if not isinstance(premissas, dict) or premissas.get(chave) is None:
        raise Recusa("PREMISSA_AUSENTE", f"premissa declarada '{chave}' ausente — fail-closed")
    return premissas[chave]


def _ids_estaveis(prefixo, itens):
    """Ids determinísticos por ordem de entrada declarada (sem relógio/aleatório)."""
    return [f"{prefixo}-{i:02d}" for i in range(1, len(itens) + 1)]


# ---------------------------------------------------------------- hidráulica
def hazen_williams_hf(comprimento_m, vazao_m3s, diametro_interno_m, coeficiente_c):
    """Perda de carga distribuída [m]. C é premissa declarada (material/idade)."""
    L = _pos("comprimento_m", comprimento_m)
    Q = _pos("vazao_m3s", vazao_m3s)
    D = _pos("diametro_interno_m", diametro_interno_m)
    C = _pos("coeficiente_c (premissa declarada)", coeficiente_c)
    return 10.67 * L * Q ** 1.852 / (C ** 1.852 * D ** 4.87)


def velocidade_ms(vazao_m3s, diametro_interno_m):
    Q = _pos("vazao_m3s", vazao_m3s)
    D = _pos("diametro_interno_m", diametro_interno_m)
    return Q / (math.pi * D * D / 4.0)


def _trechos_calculados(trechos, prefixo):
    if not trechos:
        raise Recusa("REDE_VAZIA", "nenhum trecho lançado")
    ids = _ids_estaveis(prefixo, trechos)
    saida, hf_total = [], 0.0
    for tid, t in zip(ids, trechos):
        hf = hazen_williams_hf(t.get("comprimento_m"), t.get("vazao_m3s"),
                               t.get("diametro_interno_m"), t.get("coeficiente_c"))
        hf_total += hf
        saida.append({
            "id": tid, "de": t.get("de"), "para": t.get("para"),
            "comprimento_m": float(t["comprimento_m"]),
            "diametro_interno_m": float(t["diametro_interno_m"]),
            "vazao_m3s": float(t["vazao_m3s"]),
            "coeficiente_c_premissa": float(t["coeficiente_c"]),
            "perda_carga_m": hf,
            "velocidade_ms": velocidade_ms(t["vazao_m3s"], t["diametro_interno_m"]),
        })
    return saida, hf_total


# --------------------------------------------------------------------- MEP
def mep_rede_hidrantes(pontos, trechos, premissas):
    """Rede de hidrantes lançada e dimensionada por premissa declarada.

    premissas obrigatórias: vazao_projeto_m3s, tempo_reserva_min,
    pressao_inicial_mca, desnivel_m. Dispensa nunca presumida: alegar
    dispensa exige documento-fonte; sem ele, recusa.
    """
    if premissas.get("dispensa_alegada") and not premissas.get("dispensa_documento_fonte"):
        raise Recusa("DISPENSA_SEM_FONTE",
                     "dispensa nunca presumida: exige documento-fonte (IT/CBMMG) nomeado")
    if not pontos:
        raise Recusa("REDE_VAZIA", "nenhum ponto de hidrante lançado")
    q = _pos("vazao_projeto_m3s", _premissa(premissas, "vazao_projeto_m3s"))
    t_min = _pos("tempo_reserva_min", _premissa(premissas, "tempo_reserva_min"))
    p_ini = _pos("pressao_inicial_mca", _premissa(premissas, "pressao_inicial_mca"))
    desnivel = _premissa(premissas, "desnivel_m")
    if not isinstance(desnivel, (int, float)) or not math.isfinite(desnivel):
        raise Recusa("VALOR_INVALIDO", "desnivel_m deve ser número finito (sinal declarado)")
    calc, hf = _trechos_calculados(trechos, "MEP-HID-TRECHO")
    reserva_m3 = q * t_min * 60.0                     # reserva = Q × t
    pressao_residual = p_ini - hf - float(desnivel)
    return {
        "selo": dict(SELO), "sistema": "hidrantes (CBMMG IT 17 — escopo citável)",
        "dispensa": "NAO_PRESUMIDA",
        "pontos": [{"id": pid, "rotulo": p.get("rotulo"), "pavimento": p.get("pavimento")}
                   for pid, p in zip(_ids_estaveis("MEP-HID-PONTO", pontos), pontos)],
        "trechos": calc, "perda_carga_total_m": hf,
        "vazao_projeto_m3s": q, "tempo_reserva_min_premissa": t_min,
        "reserva_incendio_m3": reserva_m3, "reserva_incendio_l": reserva_m3 * 1000.0,
        "pressao_inicial_mca_premissa": p_ini, "desnivel_m_premissa": float(desnivel),
        "pressao_residual_mca": pressao_residual,
        "veredito": "SEM_VEREDITO_RT",  # pressão mínima exigida é premissa do RT/IT, não do kernel
        "pendencias": ["pressão/vazão mínimas e isenções: conferir na IT 17 vigente e no PSCIP com RT"],
    }


def mep_sprinklers(bicos, premissas):
    """Chuveiros automáticos lançados: Q por bico = densidade × área de cobertura.

    premissas: densidade_mm_min, area_cobertura_m2_por_bico, bicos_simultaneos,
    tempo_reserva_min. (CBMMG IT 18 — escopo citável; parâmetros = premissa.)
    """
    if premissas.get("dispensa_alegada") and not premissas.get("dispensa_documento_fonte"):
        raise Recusa("DISPENSA_SEM_FONTE", "dispensa de sprinklers nunca presumida")
    if not bicos:
        raise Recusa("REDE_VAZIA", "nenhum bico lançado")
    dens = _pos("densidade_mm_min", _premissa(premissas, "densidade_mm_min"))
    area = _pos("area_cobertura_m2_por_bico", _premissa(premissas, "area_cobertura_m2_por_bico"))
    simult = _premissa(premissas, "bicos_simultaneos")
    if not isinstance(simult, int) or isinstance(simult, bool) or simult < 1 or simult > len(bicos):
        raise Recusa("VALOR_FORA_DE_FAIXA", f"bicos_simultaneos={simult!r} fora de 1..{len(bicos)} (sem clamp)")
    t_min = _pos("tempo_reserva_min", _premissa(premissas, "tempo_reserva_min"))
    q_bico_l_min = dens * area                        # mm/min × m² = L/min
    q_total_m3s = q_bico_l_min * simult / 60000.0
    return {
        "selo": dict(SELO), "sistema": "chuveiros automáticos (CBMMG IT 18 — escopo citável)",
        "dispensa": "NAO_PRESUMIDA",
        "bicos": [{"id": bid, "rotulo": b.get("rotulo")}
                  for bid, b in zip(_ids_estaveis("MEP-SPR-BICO", bicos), bicos)],
        "densidade_mm_min_premissa": dens, "area_cobertura_m2_premissa": area,
        "vazao_por_bico_l_min": q_bico_l_min, "bicos_simultaneos_premissa": simult,
        "vazao_total_m3s": q_total_m3s,
        "reserva_m3": q_total_m3s * t_min * 60.0,
        "veredito": "SEM_VEREDITO_RT",
        "pendencias": ["classe de risco/densidade/área de operação: premissa do RT conforme IT 18 vigente"],
    }


def mep_rota_fuga(nos, arestas, origem, destinos_seguros, premissas=None):
    """Rota de fuga como grafo: menor percurso (Dijkstra) até local seguro.

    Limite de percurso é parâmetro normativo (NBR 9077 / CBMMG IT 08):
    sem premissa declarada com fonte, devolve o percurso e bloqueia o
    veredito — nunca presume limite nem dispensa.
    """
    premissas = premissas or {}
    grafo = {n: [] for n in nos}
    for a in arestas:
        d = _pos("distancia_m da aresta", a.get("distancia_m"))
        for u, v in ((a.get("de"), a.get("para")), (a.get("para"), a.get("de"))):
            if u not in grafo:
                raise Recusa("NO_DESCONHECIDO", f"nó {u!r} fora do grafo lançado")
            grafo[u].append((v, d))
    if origem not in grafo:
        raise Recusa("NO_DESCONHECIDO", f"origem {origem!r} fora do grafo")
    dist = {origem: 0.0}
    anterior = {}
    fila = [(0.0, origem)]
    while fila:
        d, u = heapq.heappop(fila)
        if d > dist.get(u, math.inf):
            continue
        for v, w in sorted(grafo[u]):               # ordenado = determinístico
            nd = d + w
            if nd < dist.get(v, math.inf):
                dist[v] = nd
                anterior[v] = u
                heapq.heappush(fila, (nd, v))
    alcancaveis = [s for s in destinos_seguros if s in dist]
    if not alcancaveis:
        raise Recusa("ROTA_INEXISTENTE", "nenhum local seguro alcançável a partir da origem")
    destino = min(alcancaveis, key=lambda s: (dist[s], s))
    caminho, atual = [], destino
    while atual != origem:
        caminho.append(atual)
        atual = anterior[atual]
    caminho.append(origem)
    caminho.reverse()
    limite = premissas.get("limite_percurso_m")
    if limite is None:
        veredito = "BLOQUEADO_LIMITE_SEM_PREMISSA_FONTE"
    else:
        if not premissas.get("limite_fonte"):
            raise Recusa("PREMISSA_SEM_FONTE", "limite_percurso_m exige fonte declarada (NBR 9077/IT 08)")
        veredito = "DENTRO_DO_LIMITE_PREMISSA" if dist[destino] <= _pos("limite_percurso_m", limite) \
            else "ACIMA_DO_LIMITE_PREMISSA"
    return {"selo": dict(SELO), "origem": origem, "destino_seguro": destino,
            "percurso": caminho, "distancia_percurso_m": dist[destino],
            "limite_percurso_m_premissa": limite, "veredito": veredito,
            "dispensa": "NAO_PRESUMIDA"}


def mep_gas_rede(pontos_consumo, trechos, premissas):
    """Rede de gás lançada, dimensionada só por premissa declarada.

    premissas obrigatórias: pci_mj_m3 (poder calorífico), coeficiente_perda_k
    do modelo declarado Δp = k·L·Q²/D⁵ [Pa, m, m³/h, mm], perda_admissivel_pa.
    Sem qualquer premissa: recusa (não inventa norma de gás).
    """
    pci = _pos("pci_mj_m3", _premissa(premissas, "pci_mj_m3"))
    k = _pos("coeficiente_perda_k", _premissa(premissas, "coeficiente_perda_k"))
    adm = _pos("perda_admissivel_pa", _premissa(premissas, "perda_admissivel_pa"))
    if not pontos_consumo:
        raise Recusa("REDE_VAZIA", "nenhum ponto de consumo de gás lançado")
    pontos = []
    for pid, p in zip(_ids_estaveis("MEP-GAS-PONTO", pontos_consumo), pontos_consumo):
        pot = _pos("potencia_kw do ponto", p.get("potencia_kw"))
        pontos.append({"id": pid, "rotulo": p.get("rotulo"), "potencia_kw": pot,
                       "vazao_m3_h": 3.6 * pot / pci})   # kW→MJ/h ÷ PCI
    if not trechos:
        raise Recusa("REDE_VAZIA", "nenhum trecho de gás lançado")
    calc, perda_total = [], 0.0
    for tid, t in zip(_ids_estaveis("MEP-GAS-TRECHO", trechos), trechos):
        L = _pos("comprimento_m", t.get("comprimento_m"))
        Q = _pos("vazao_m3_h do trecho", t.get("vazao_m3_h"))
        Dmm = _pos("diametro_interno_mm", t.get("diametro_interno_mm"))
        dp = k * L * Q * Q / Dmm ** 5
        perda_total += dp
        calc.append({"id": tid, "de": t.get("de"), "para": t.get("para"),
                     "comprimento_m": L, "vazao_m3_h": Q, "diametro_interno_mm": Dmm,
                     "perda_pressao_pa": dp})
    return {"selo": dict(SELO), "sistema": "gás — modelagem por premissa declarada",
            "pci_mj_m3_premissa": pci, "modelo_perda": "Δp = k·L·Q²/D⁵ (k premissa declarada)",
            "pontos": pontos, "trechos": calc, "perda_pressao_total_pa": perda_total,
            "perda_admissivel_pa_premissa": adm,
            "veredito": "DENTRO_DA_PREMISSA" if perda_total <= adm else "ACIMA_DA_PREMISSA",
            "pendencias": ["norma de gás aplicável/edição e pressões: premissa do RT — ausência declarada no kernel"]}


def mep_hvac_carga(ambiente, premissas):
    """Carga térmica simplificada por ambiente + seleção conceitual.

    Parcelas: transmissão ΣU·A·ΔT; ocupação n·q_pessoa; iluminação P·fator;
    equipamentos/solar só se declarados (senão, ausência nomeada da parcela).
    premissas: q_pessoa_w, fator_iluminacao, capacidades_nominais_w (lista
    genérica sem fabricante). Sem capacidade ≥ carga: recusa, sem clamp.
    """
    q_pessoa = _pos("q_pessoa_w", _premissa(premissas, "q_pessoa_w"))
    fator_ilum = _pos("fator_iluminacao", _premissa(premissas, "fator_iluminacao"))
    if fator_ilum > 1:
        raise Recusa("VALOR_FORA_DE_FAIXA", "fator_iluminacao > 1 (sem clamp)")
    superficies = ambiente.get("superficies") or []
    if not superficies:
        raise Recusa("AMBIENTE_SEM_SUPERFICIES", "transmissão exige superfícies lançadas (U, A, ΔT)")
    q_trans = 0.0
    for s in superficies:
        q_trans += (_pos("u_w_m2k", s.get("u_w_m2k")) * _pos("area_m2", s.get("area_m2"))
                    * _pos("delta_t_k", s.get("delta_t_k")))
    n = ambiente.get("ocupantes")
    if not isinstance(n, int) or isinstance(n, bool) or n < 0:
        raise Recusa("VALOR_INVALIDO", "ocupantes deve ser inteiro ≥ 0 declarado")
    q_ocup = n * q_pessoa
    q_ilum = _pos("iluminacao_w", ambiente.get("iluminacao_w"), permitir_zero=True) * fator_ilum
    parcelas_ausentes = []
    q_equip = ambiente.get("equipamentos_w")
    if q_equip is None:
        parcelas_ausentes.append("equipamentos: ausência declarada (não presumido zero normativo)")
        q_equip = 0.0
    q_solar = ambiente.get("solar_w")
    if q_solar is None:
        parcelas_ausentes.append("solar/vidros: ausência declarada — carga é piso, não teto")
        q_solar = 0.0
    total_w = q_trans + q_ocup + q_ilum + _pos("equipamentos_w", q_equip, permitir_zero=True) \
        + _pos("solar_w", q_solar, permitir_zero=True)
    capacidades = _premissa(premissas, "capacidades_nominais_w")
    if not capacidades:
        raise Recusa("PREMISSA_AUSENTE", "capacidades_nominais_w vazia")
    candidatas = sorted(_pos("capacidade nominal", c) for c in capacidades)
    escolhida = next((c for c in candidatas if c >= total_w), None)
    if escolhida is None:
        raise Recusa("SEM_CAPACIDADE_CONCEITUAL",
                     f"carga {total_w:.1f} W acima da maior capacidade premissa {candidatas[-1]:.0f} W (sem clamp)")
    return {"selo": dict(SELO), "ambiente": ambiente.get("rotulo"),
            "q_transmissao_w": q_trans, "q_ocupacao_w": q_ocup, "q_iluminacao_w": q_ilum,
            "q_equipamentos_w": float(q_equip), "q_solar_w": float(q_solar),
            "parcelas_ausentes": parcelas_ausentes,
            "carga_total_w": total_w, "carga_btu_h": total_w * 3.412142,
            "carga_tr": total_w / 3517.0,
            "selecao_conceitual": {"capacidade_nominal_w": escolhida,
                                   "fabricante": None, "natureza": "conceitual, sem fabricante/modelo"},
            "veredito": "SEM_VEREDITO_RT"}


# ------------------------------------------------------------------- Flora
def flora_permeavel(area_lote_m2, superficies, certidao=None):
    """Permeável calculado do lote; exigido vem da certidão (circuito certidão).

    Sem certidão: percentual calculado é hipótese e o veredito fica
    BLOQUEADO_CERTIDAO_AUSENTE (nomeado). Fator de permeabilidade por
    superfície é premissa declarada (0..1), sem clamp.
    """
    lote = _pos("area_lote_m2", area_lote_m2)
    if not superficies:
        raise Recusa("SEM_SUPERFICIES", "nenhuma superfície do lote lançada")
    area_perm, area_lancada, detalhe = 0.0, 0.0, []
    for sid, s in zip(_ids_estaveis("FLORA-SUP", superficies), superficies):
        a = _pos("area_m2 da superfície", s.get("area_m2"))
        f = s.get("fator_permeavel")
        if f is None:
            raise Recusa("PREMISSA_AUSENTE", f"fator_permeavel de {s.get('rotulo')!r} é premissa declarada")
        f = _pos("fator_permeavel", f, permitir_zero=True)
        if f > 1:
            raise Recusa("VALOR_FORA_DE_FAIXA", "fator_permeavel > 1 (sem clamp)")
        area_lancada += a
        area_perm += a * f
        detalhe.append({"id": sid, "rotulo": s.get("rotulo"), "area_m2": a, "fator_permeavel": f})
    if area_lancada > lote:
        raise Recusa("AREA_EXCEDE_LOTE", f"superfícies somam {area_lancada} m² > lote {lote} m² (sem clamp)")
    pct = 100.0 * area_perm / lote
    if certidao is None or certidao.get("permeavel_exigido_pct") is None:
        return {"selo": dict(SELO), "area_lote_m2": lote, "area_permeavel_m2": area_perm,
                "permeavel_pct": pct, "natureza": "hipótese até certidão",
                "exigido_pct": None, "veredito": "BLOQUEADO_CERTIDAO_AUSENTE",
                "superficies": detalhe,
                "destrave": "certidão de zoneamento de Lavras/MG com permeável exigido do lote"}
    exigido = _pos("permeavel_exigido_pct (certidão)", certidao["permeavel_exigido_pct"], permitir_zero=True)
    if exigido > 100:
        raise Recusa("VALOR_FORA_DE_FAIXA", "permeável exigido > 100% (sem clamp)")
    if not certidao.get("fonte"):
        raise Recusa("PREMISSA_SEM_FONTE", "certidão exige fonte/documento nomeado")
    return {"selo": dict(SELO), "area_lote_m2": lote, "area_permeavel_m2": area_perm,
            "permeavel_pct": pct, "natureza": "conferido contra certidão declarada",
            "exigido_pct": exigido, "certidao_fonte": certidao["fonte"],
            "veredito": "ATENDE_CERTIDAO_DECLARADA" if pct >= exigido else "ABAIXO_DA_CERTIDAO_DECLARADA",
            "superficies": detalhe}


def flora_irrigacao(zonas, premissas):
    """Irrigação ligada ao Netuno: demanda, trecho/pressão e reservatório.

    zonas: área + lâmina líquida mm/dia (premissa por espécie/zona).
    premissas: eficiencia (0,1], janela_h_dia, autonomia_dias,
    trecho{comprimento_m, diametro_interno_m, coeficiente_c},
    pressao_emissor_mca, desnivel_m, pressao_disponivel_mca (Netuno).
    """
    efic = _pos("eficiencia", _premissa(premissas, "eficiencia"))
    if efic > 1:
        raise Recusa("VALOR_FORA_DE_FAIXA", "eficiencia > 1 (sem clamp)")
    janela = _pos("janela_h_dia", _premissa(premissas, "janela_h_dia"))
    autonomia = _pos("autonomia_dias", _premissa(premissas, "autonomia_dias"))
    if not zonas:
        raise Recusa("SEM_ZONAS", "nenhuma zona de irrigação lançada")
    detalhe, demanda_l_dia = [], 0.0
    for zid, z in zip(_ids_estaveis("FLORA-ZONA", zonas), zonas):
        a = _pos("area_m2 da zona", z.get("area_m2"))
        lamina = _pos("lamina_liquida_mm_dia (premissa espécie/zona)",
                      z.get("lamina_liquida_mm_dia"), permitir_zero=True)
        bruto_l = a * lamina / efic          # 1 mm × 1 m² = 1 L; bruta = líquida/eficiência
        demanda_l_dia += bruto_l
        detalhe.append({"id": zid, "rotulo": z.get("rotulo"), "especie": z.get("especie"),
                        "area_m2": a, "lamina_liquida_mm_dia_premissa": lamina,
                        "demanda_bruta_l_dia": bruto_l})
    vazao_m3s = demanda_l_dia / 1000.0 / (janela * 3600.0)
    trecho = _premissa(premissas, "trecho")
    hf = hazen_williams_hf(trecho.get("comprimento_m"), vazao_m3s,
                           trecho.get("diametro_interno_m"), trecho.get("coeficiente_c"))
    p_emissor = _pos("pressao_emissor_mca", _premissa(premissas, "pressao_emissor_mca"), permitir_zero=True)
    desnivel = _premissa(premissas, "desnivel_m")
    if not isinstance(desnivel, (int, float)) or not math.isfinite(desnivel):
        raise Recusa("VALOR_INVALIDO", "desnivel_m deve ser número finito")
    p_disp = _pos("pressao_disponivel_mca (Netuno)", _premissa(premissas, "pressao_disponivel_mca"))
    p_requerida = hf + float(desnivel) + p_emissor
    return {"selo": dict(SELO), "ligacao": "NETUNO-IRRIGACAO-01",
            "zonas": detalhe, "demanda_total_l_dia": demanda_l_dia,
            "janela_h_dia_premissa": janela, "vazao_projeto_m3s": vazao_m3s,
            "vazao_projeto_l_h": vazao_m3s * 3600000.0,
            "perda_carga_trecho_m": hf, "pressao_requerida_mca": p_requerida,
            "pressao_disponivel_mca_premissa": p_disp,
            "veredito_pressao": "DENTRO_DA_PREMISSA" if p_requerida <= p_disp else "ACIMA_DA_PREMISSA",
            "reservatorio_netuno_l": demanda_l_dia * autonomia,
            "autonomia_dias_premissa": autonomia, "veredito": "SEM_VEREDITO_RT"}


def flora_catalogo(especies):
    """Catálogo: fonte+data por espécie ou ausência nomeada; sombra/manutenção como dados."""
    if not especies:
        raise Recusa("CATALOGO_VAZIO", "nenhuma espécie lançada")
    saida = []
    for eid, e in zip(_ids_estaveis("FLORA-ESP", especies), especies):
        fonte, data = e.get("fonte"), e.get("data_fonte")
        saida.append({
            "id": eid, "nome": e.get("nome"),
            "fonte": fonte, "data_fonte": data,
            "estado_fonte": "CITADA" if (fonte and data) else "AUSENCIA_NOMEADA_FONTE_OU_DATA",
            "sombra_copa_m2": e.get("sombra_copa_m2"),
            "manutencao": e.get("manutencao"),
            "lamina_liquida_mm_dia_premissa": e.get("lamina_liquida_mm_dia"),
        })
    return {"selo": dict(SELO), "especies": saida,
            "pendencias": [s["id"] for s in saida if s["estado_fonte"] != "CITADA"]}


# ------------------------------------------------------------------ Naiade
def naiade_dimensionamento(area_espelho_m2, premissas, trechos=None):
    """Dimensionamento hidráulico completo lago/piscina por premissa declarada.

    premissas: profundidade_media_m, tempo_renovacao_h, velocidade_filtracao_m_h,
    altura_manometrica_m, eficiencia_bomba (0,1], perimetro_borda_m,
    largura_deck_m. Norma de piscina: edição = ausência declarada mantida
    (tempo de renovação é premissa, não tabela normativa transcrita).
    """
    area = _pos("area_espelho_m2", area_espelho_m2)
    prof = _pos("profundidade_media_m", _premissa(premissas, "profundidade_media_m"))
    t_ren = _pos("tempo_renovacao_h", _premissa(premissas, "tempo_renovacao_h"))
    vel_filt = _pos("velocidade_filtracao_m_h", _premissa(premissas, "velocidade_filtracao_m_h"))
    hmt = _pos("altura_manometrica_m", _premissa(premissas, "altura_manometrica_m"))
    efic = _pos("eficiencia_bomba", _premissa(premissas, "eficiencia_bomba"))
    if efic > 1:
        raise Recusa("VALOR_FORA_DE_FAIXA", "eficiencia_bomba > 1 (sem clamp)")
    perimetro = _pos("perimetro_borda_m", _premissa(premissas, "perimetro_borda_m"))
    largura_deck = _pos("largura_deck_m", _premissa(premissas, "largura_deck_m"), permitir_zero=True)
    volume_m3 = area * prof
    q_m3h = volume_m3 / t_ren
    q_m3s = q_m3h / 3600.0
    area_filtro = q_m3h / vel_filt
    potencia_w = 1000.0 * 9.80665 * q_m3s * hmt / efic   # ρ·g·Q·H/η
    calc_trechos, hf = ([], 0.0)
    if trechos:
        calc_trechos, hf = _trechos_calculados(trechos, "NAIADE-TRECHO")
    deck_m2 = perimetro * largura_deck
    return {
        "selo": dict(SELO),
        "norma_piscina_edicao": "AUSENCIA_DECLARADA — edição não confirmada; nenhum parâmetro normativo presumido",
        "area_espelho_m2": area, "profundidade_media_m_premissa": prof,
        "volume_m3": volume_m3, "volume_l": volume_m3 * 1000.0,
        "tempo_renovacao_h_premissa": t_ren,
        "vazao_filtro_bomba_m3_h": q_m3h, "vazao_filtro_bomba_l_s": q_m3s * 1000.0,
        "area_filtrante_m2": area_filtro,
        "diametro_filtro_equivalente_m": math.sqrt(4.0 * area_filtro / math.pi),
        "altura_manometrica_m_premissa": hmt, "potencia_bomba_w": potencia_w,
        "trechos": calc_trechos, "perda_carga_trechos_m": hf,
        "casa_de_maquinas_lista": [
            {"id": "NAIADE-CM-01", "item": "bomba de recirculação (conceitual, sem fabricante)",
             "vazao_m3_h": q_m3h, "potencia_w": potencia_w},
            {"id": "NAIADE-CM-02", "item": "filtro (conceitual)", "area_filtrante_m2": area_filtro},
            {"id": "NAIADE-CM-03", "item": "quadro elétrico e proteção — dimensionamento elétrico fora desta frente",
             "vazao_m3_h": None},
            {"id": "NAIADE-CM-04", "item": "registro de aspiração/retorno e dreno — quantidades por premissa do RT",
             "vazao_m3_h": None},
        ],
        "bordas_deck": {"perimetro_borda_m_premissa": perimetro,
                        "largura_deck_m_premissa": largura_deck, "area_deck_m2": deck_m2},
        "seguranca_checklist_sem_veredito": [
            "barreira/fechamento de acesso — conferir com RT e norma vigente",
            "ralo de fundo antiaprisionamento — conferir",
            "sinalização de profundidade — conferir",
            "acesso para manutenção da casa de máquinas — conferir",
        ],
        "veredito": "SEM_VEREDITO_RT",
    }


# ------------------------------------------------------- prova kitnets 12×25
def prova_kitnets_12x25():
    """Prova com os números das telas (kitnets 12×25, 8 un., Lavras/MG).

    Premissas de prova declaradas inline e nomeadas como premissa — não são
    parâmetros normativos. Permeável ~34% = hipótese até certidão.
    Lago natural 31,86 m² no fundo do lote, fora do programa kitnets R60.
    """
    rota = mep_rota_fuga(
        nos=["porta-unidade", "circulacao", "escada", "saida-terreo"],
        arestas=[{"de": "porta-unidade", "para": "circulacao", "distancia_m": 3.0},
                 {"de": "circulacao", "para": "escada", "distancia_m": 4.0},
                 {"de": "escada", "para": "saida-terreo", "distancia_m": 6.65}],
        origem="porta-unidade", destinos_seguros=["escada", "saida-terreo"])
    permeavel = flora_permeavel(300.0, [   # lote 12×25 = 300 m²
        {"rotulo": "edificação+circulações impermeáveis (hipótese)", "area_m2": 198.0, "fator_permeavel": 0.0},
        {"rotulo": "área permeável/jardim incl. lago (hipótese)", "area_m2": 102.0, "fator_permeavel": 1.0},
    ])  # sem certidão → veredito bloqueado nomeado
    return {
        "selo": dict(SELO),
        "programa": {"lote_m": "12×25", "area_lote_m2": 300.0, "unidades": 8,
                     "area_pavimento_m2": 135.0, "altura_m": 6.65, "cidade": "Lavras/MG"},
        "rota_fuga_porta_escada": rota,       # ~7 m porta→escada, veredito bloqueado sem premissa-fonte
        "permeavel_hipotese": permeavel,      # 102/300 = 34% hipótese até certidão
        "lago_natural": {"area_m2": 31.86, "posicao": "fundo do lote",
                         "programa": "fora do programa kitnets R60"},
        "ausencias_declaradas": [
            "dispensa de hidrantes/sprinklers: nunca presumida (IT 17/IT 18 CBMMG, PSCIP com RT)",
            "permeável exigido: certidão de zoneamento ausente",
            "norma de piscina (edição): ausência declarada",
            "gás/HVAC: só por premissa declarada de entrada",
        ],
    }
