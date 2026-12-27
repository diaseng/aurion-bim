#!/usr/bin/env python3
"""Aurion BIM — lacunas Frente C: Apolo (FV), Topos (certidão/terreno), Stadium (esporte leve).

Kernel Python stdlib atrás da tela congelada (sem UI). Ferramenta de cálculo:
o veredito é do profissional habilitado (RT); selo RT vazio por construção.
Recusas explícitas, sem clamp: entrada fora do domínio levanta RecusaError.
Ids estáveis determinísticos (sha256 de JSON canônico).
Fontes e premissas: ver LACUNAS-C.md (consulta 27/12/2026).
"""
import hashlib, json, math
from xml.sax.saxutils import escape

SELO = {"ferramenta": "Aurion BIM — kernel Frente C (Apolo/Topos/Stadium)",
        "natureza": "ferramenta de cálculo; veredito é do profissional habilitado",
        "rt": "", "assinatura_rt": "", "veredito_profissional": ""}

class RecusaError(ValueError):
    def __init__(self, codigo, mensagem):
        super().__init__(f"[{codigo}] {mensagem}"); self.codigo = codigo

def _id(prefixo, obj):
    canon = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return f"{prefixo}-{hashlib.sha256(canon.encode()).hexdigest()[:12]}"

def _pos(nome, v):
    if not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v) or v <= 0:
        raise RecusaError("ENTRADA_INVALIDA", f"{nome} deve ser número finito > 0; recebido {v!r} (sem clamp)")
    return float(v)

def _req(d, chaves, ctx):
    if not isinstance(d, dict):
        raise RecusaError("ENTRADA_INVALIDA", f"{ctx} deve ser dict de premissas declaradas")
    faltam = [c for c in chaves if c not in d or d[c] is None]
    if faltam:
        raise RecusaError("PREMISSA_AUSENTE", f"{ctx}: premissas ausentes {faltam}; declare-as (sem valor presumido)")

# ============================== APOLO (FV) ==============================
# Método público de janela de string (4 limites), correção V(T)=V_STC[1+coef/100*(T-25)]:
# Voc frio <= Vdc_max; Vmp frio <= MPPT_max; Vmp quente >= MPPT_min; Voc quente >= V_partida.
# Referências por número: ABNT NBR 16690 (instalações FV), NBR 5410 (baixa tensão),
# NBR 16149/16150 (interface/conformidade de inversor). Texto normativo não reproduzido.

SECOES_MM2 = [1.5, 2.5, 4, 6, 10, 16, 25, 35, 50, 70, 95, 120]
# Ampacidade de referência DECLARADA como premissa simplificada (método/instalação reais
# dependem do projeto e da NBR 5410/16690; RT confirma). Não é tabela normativa copiada.
AMPACIDADE_REF_A = {1.5: 15, 2.5: 21, 4: 28, 6: 36, 10: 50, 16: 66, 25: 83,
                    35: 103, 50: 125, 70: 160, 95: 194, 120: 224}
FUSIVEIS_A = [10, 12, 15, 16, 20, 25, 30, 32, 40, 50, 63]
RHO_CU = 0.0178  # ohm·mm2/m, premissa declarada (cobre ~20°C; corrigir por temperatura no projeto)

def _corrige(v_stc, coef_pct_c, t_c):
    return v_stc * (1 + coef_pct_c / 100.0 * (t_c - 25.0))

def janela_strings(modulo, inversor, t_min_c, t_celula_max_c):
    _req(modulo, ["voc_v", "vmp_v", "beta_voc_pct_c"], "modulo")
    _req(inversor, ["vdc_max_v", "mppt_min_v", "mppt_max_v", "v_partida_v"], "inversor")
    voc, vmp = _pos("voc_v", modulo["voc_v"]), _pos("vmp_v", modulo["vmp_v"])
    if vmp >= voc:
        raise RecusaError("MODULO_INCOERENTE", f"Vmp ({vmp}) deve ser < Voc ({voc})")
    beta = modulo["beta_voc_pct_c"]
    gamma = modulo.get("beta_vmp_pct_c", modulo.get("gamma_pmax_pct_c"))
    if gamma is None:
        raise RecusaError("PREMISSA_AUSENTE", "declare beta_vmp_pct_c ou gamma_pmax_pct_c (aproximação declarada p/ Vmp)")
    for nome, c in (("beta_voc", beta), ("coef_vmp", gamma)):
        if not isinstance(c, (int, float)) or c >= 0:
            raise RecusaError("COEF_INVALIDO", f"{nome} deve ser negativo (%/°C); recebido {c!r}")
    if t_celula_max_c <= t_min_c:
        raise RecusaError("TEMP_INCOERENTE", "t_celula_max_c deve ser > t_min_c")
    voc_frio = _corrige(voc, beta, t_min_c); voc_quente = _corrige(voc, beta, t_celula_max_c)
    vmp_frio = _corrige(vmp, gamma, t_min_c); vmp_quente = _corrige(vmp, gamma, t_celula_max_c)
    n_max_dc = math.floor(_pos("vdc_max_v", inversor["vdc_max_v"]) / voc_frio)
    n_max_mppt = math.floor(_pos("mppt_max_v", inversor["mppt_max_v"]) / vmp_frio)
    n_min_mppt = math.ceil(_pos("mppt_min_v", inversor["mppt_min_v"]) / vmp_quente)
    n_min_partida = math.ceil(_pos("v_partida_v", inversor["v_partida_v"]) / voc_quente)
    n_min, n_max = max(n_min_mppt, n_min_partida), min(n_max_dc, n_max_mppt)
    if n_max < n_min or n_max < 1:
        raise RecusaError("JANELA_VAZIA",
            f"sem comprimento de string válido: mínimo {n_min} > máximo {n_max} "
            f"(Voc_frio={voc_frio:.2f}V, Vmp_quente={vmp_quente:.2f}V); troque módulo/inversor, sem clamp")
    return {"voc_frio_v": round(voc_frio, 4), "voc_quente_v": round(voc_quente, 4),
            "vmp_frio_v": round(vmp_frio, 4), "vmp_quente_v": round(vmp_quente, 4),
            "n_min": n_min, "n_max": n_max,
            "limites": {"n_max_dc_voc_frio": n_max_dc, "n_max_mppt_vmp_frio": n_max_mppt,
                        "n_min_mppt_vmp_quente": n_min_mppt, "n_min_partida_voc_quente": n_min_partida}}

def _escolhe_secao(corrente_a, comprimento_m, queda_max_v, fases):
    """Menor seção (lista declarada) que atende ampacidade-ref e queda. fases: 'dc'|'ac3'."""
    for s in SECOES_MM2:
        if AMPACIDADE_REF_A[s] < corrente_a:
            continue
        if fases == "dc":
            queda = 2 * comprimento_m * corrente_a * RHO_CU / s
        else:
            queda = math.sqrt(3) * comprimento_m * corrente_a * RHO_CU / s  # cosφ≈1 declarado
        if queda <= queda_max_v:
            return s, queda
    raise RecusaError("CABO_SEM_SECAO",
        f"nenhuma seção declarada atende {corrente_a:.1f} A em {comprimento_m} m com queda ≤ {queda_max_v:.2f} V; "
        "revise trajeto/corrente (sem clamp)")

def dimensionar_apolo(p):
    """Premissas declaradas obrigatórias; nada presumido em silêncio.
    p: modulo{pmax_wp,voc_v,vmp_v,isc_a,imp_a,beta_voc_pct_c,beta_vmp_pct_c|gamma_pmax_pct_c,area_m2}
       inversor{p_ac_kw,vdc_max_v,mppt_min_v,mppt_max_v,v_partida_v,n_mppt,
                i_mppt_max_a,isc_mppt_max_a,eficiencia,v_ac_v}
       t_min_c,t_celula_max_c,n_serie,strings_por_mppt[list],
       cabo_dc_m,cabo_ac_m,queda_dc_max_pct,queda_ac_max_pct,
       demanda_jupiter_kw (ex. 46.1), irradiacao|hipotese_geracao (opcional), pr (se geração)"""
    _req(p, ["modulo", "inversor", "t_min_c", "t_celula_max_c", "n_serie", "strings_por_mppt",
             "cabo_dc_m", "cabo_ac_m", "queda_dc_max_pct", "queda_ac_max_pct", "demanda_jupiter_kw"], "apolo")
    m, inv = p["modulo"], p["inversor"]
    _req(m, ["pmax_wp", "voc_v", "vmp_v", "isc_a", "imp_a", "area_m2"], "modulo")
    _req(inv, ["p_ac_kw", "n_mppt", "i_mppt_max_a", "isc_mppt_max_a", "eficiencia", "v_ac_v"], "inversor")
    janela = janela_strings(m, inv, p["t_min_c"], p["t_celula_max_c"])
    n = p["n_serie"]
    if not isinstance(n, int) or isinstance(n, bool):
        raise RecusaError("ENTRADA_INVALIDA", "n_serie deve ser inteiro")
    if not (janela["n_min"] <= n <= janela["n_max"]):
        raise RecusaError("STRING_FORA_DA_JANELA",
            f"n_serie={n} fora da janela válida {janela['n_min']}–{janela['n_max']} módulos; recusado sem clamp")
    spm = p["strings_por_mppt"]
    if (not isinstance(spm, list) or len(spm) != inv["n_mppt"]
            or any(not isinstance(x, int) or x < 1 for x in spm)):
        raise RecusaError("ENTRADA_INVALIDA",
            f"strings_por_mppt deve ser lista de {inv['n_mppt']} inteiros ≥1 (um por MPPT)")
    isc, imp = _pos("isc_a", m["isc_a"]), _pos("imp_a", m["imp_a"])
    if imp >= isc:
        raise RecusaError("MODULO_INCOERENTE", "Imp deve ser < Isc")
    for i, npar in enumerate(spm):
        if npar * isc > inv["isc_mppt_max_a"]:
            raise RecusaError("ISC_MPPT_EXCEDIDO",
                f"MPPT {i+1}: Isc do arranjo {npar*isc:.2f} A > Isc máx do MPPT {inv['isc_mppt_max_a']} A")
        if npar * imp > inv["i_mppt_max_a"]:
            raise RecusaError("IMP_MPPT_EXCEDIDO",
                f"MPPT {i+1}: Imp do arranjo {npar*imp:.2f} A > corrente máx do MPPT {inv['i_mppt_max_a']} A "
                "(clipping de corrente não é aceito em silêncio; declare outro arranjo/inversor)")
    n_strings = sum(spm); n_modulos = n_strings * n
    p_dc_kwp = n_modulos * _pos("pmax_wp", m["pmax_wp"]) / 1000.0
    p_ac_kw = _pos("p_ac_kw", inv["p_ac_kw"])
    eff = inv["eficiencia"]
    if not (0 < eff <= 1):
        raise RecusaError("ENTRADA_INVALIDA", "eficiencia deve estar em (0,1]")
    demanda = _pos("demanda_jupiter_kw", p["demanda_jupiter_kw"])
    v_string_vmp = n * m["vmp_v"]; v_string_voc_frio = n * janela["voc_frio_v"]
    # Cabos: DC por string (corrente Imp; queda sobre Vmp da string) e AC trifásico.
    queda_dc_max_v = _pos("queda_dc_max_pct", p["queda_dc_max_pct"]) / 100 * v_string_vmp
    sec_dc, queda_dc_v = _escolhe_secao(imp, _pos("cabo_dc_m", p["cabo_dc_m"]), queda_dc_max_v, "dc")
    v_ac = _pos("v_ac_v", inv["v_ac_v"])
    i_ac = p_ac_kw * 1000 / (math.sqrt(3) * v_ac)  # fp≈1 declarado
    queda_ac_max_v = _pos("queda_ac_max_pct", p["queda_ac_max_pct"]) / 100 * v_ac
    sec_ac, queda_ac_v = _escolhe_secao(i_ac, _pos("cabo_ac_m", p["cabo_ac_m"]), queda_ac_max_v, "ac3")
    # Proteções: fusível de string exigido/verificado com ≥3 strings em paralelo no mesmo MPPT
    # (corrente reversa; premissa de dimensionamento 1,5×Isc declarada, teto pela série máxima do
    # módulo se declarada). DPS e disjuntor AC como quantitativos por circuito.
    max_par = max(spm); fusivel = None
    if max_par >= 3:
        alvo = 1.5 * isc
        fusivel = next((f for f in FUSIVEIS_A if f >= alvo), None)
        if fusivel is None:
            raise RecusaError("FUSIVEL_SEM_FAIXA", f"sem fusível declarado ≥ {alvo:.1f} A")
        teto = m.get("fusivel_max_a")
        if teto is not None and fusivel > teto:
            raise RecusaError("FUSIVEL_ACIMA_DO_MODULO",
                f"fusível {fusivel} A > fusível máximo do módulo {teto} A")
    disj_ac = next((f for f in FUSIVEIS_A + [80, 100, 125] if f >= 1.25 * i_ac), None)
    if disj_ac is None:
        raise RecusaError("DISJUNTOR_SEM_FAIXA", f"sem disjuntor declarado ≥ {1.25*i_ac:.1f} A")
    # Geração: só com irradiação com fonte+data OU hipótese nomeada; senão ausência declarada.
    geracao = None; ausencia_geracao = None
    fonte_irr = p.get("irradiacao"); hipotese = p.get("hipotese_geracao")
    if fonte_irr is not None:
        _req(fonte_irr, ["valor_kwh_m2_dia", "fonte", "data"], "irradiacao")
        hsp, rotulo = _pos("valor_kwh_m2_dia", fonte_irr["valor_kwh_m2_dia"]), \
            f"irradiação com fonte: {fonte_irr['fonte']} ({fonte_irr['data']})"
    elif hipotese is not None:
        _req(hipotese, ["valor_kwh_m2_dia", "nome"], "hipotese_geracao")
        hsp, rotulo = _pos("valor_kwh_m2_dia", hipotese["valor_kwh_m2_dia"]), \
            f"HIPÓTESE NOMEADA (não é dado de fonte): {hipotese['nome']}"
    else:
        hsp = rotulo = None
        ausencia_geracao = ("geração não dimensionada: irradiação local sem fonte/data declarada "
                            "e sem hipótese nomeada (R60); área técnica de cobertura reservada")
    if hsp is not None:
        _req(p, ["pr"], "apolo.geracao")
        pr = p["pr"]
        if not (0 < pr <= 1):
            raise RecusaError("ENTRADA_INVALIDA", "pr (performance ratio) deve estar em (0,1]")
        e_dia = p_dc_kwp * hsp * pr
        geracao = {"hsp_kwh_m2_dia": hsp, "base": rotulo, "pr_declarado": pr,
                   "energia_kwh_dia": round(e_dia, 3), "energia_kwh_mes_30d": round(e_dia * 30, 2),
                   "energia_kwh_ano_365d": round(e_dia * 365, 2)}
    quant = [
        {"item": "módulo FV (premissas declaradas)", "qtd": n_modulos, "un": "un"},
        {"item": f"string FV {n} módulos em série", "qtd": n_strings, "un": "un"},
        {"item": "inversor (premissas declaradas)", "qtd": 1, "un": "un"},
        {"item": f"cabo DC {sec_dc} mm² (par por string, trajeto declarado)", "qtd": round(2 * p["cabo_dc_m"] * n_strings, 2), "un": "m"},
        {"item": f"cabo AC {sec_ac} mm² (3F+N+PE, trajeto declarado)", "qtd": round(5 * p["cabo_ac_m"], 2), "un": "m"},
        {"item": "DPS DC (por MPPT)", "qtd": inv["n_mppt"], "un": "un"},
        {"item": "DPS AC trifásico", "qtd": 1, "un": "un"},
        {"item": f"disjuntor AC {disj_ac} A", "qtd": 1, "un": "un"},
        {"item": "conector MC4 (par por string)", "qtd": n_strings, "un": "par"},
        {"item": "estrutura de fixação (área de módulos)", "qtd": round(n_modulos * _pos("area_m2", m["area_m2"]), 2), "un": "m²"},
    ]
    if fusivel:
        quant.append({"item": f"fusível de string gPV {fusivel} A", "qtd": n_strings, "un": "un"})
    diagrama = {"nos": [{"id": f"STR{i+1}", "tipo": "string", "modulos_serie": n,
                         "voc_frio_v": round(v_string_voc_frio, 2), "vmp_stc_v": round(v_string_vmp, 2)}
                        for i in range(n_strings)]
                       + [{"id": "INV1", "tipo": "inversor", "p_ac_kw": p_ac_kw, "n_mppt": inv["n_mppt"]},
                          {"id": "QGBT-JUPITER", "tipo": "quadro/demanda Jupiter", "demanda_kw": demanda}],
                "arestas": [{"de": f"STR{i+1}", "para": "INV1", "cabo_mm2": sec_dc} for i in range(n_strings)]
                           + [{"de": "INV1", "para": "QGBT-JUPITER", "cabo_mm2": sec_ac, "i_ac_a": round(i_ac, 2)}]}
    res = {"id": _id("APOLO", p), "modulo": "Apolo", "selo": dict(SELO),
           "janela_strings": janela, "n_serie": n, "strings_por_mppt": spm,
           "n_strings": n_strings, "n_modulos": n_modulos,
           "p_dc_kwp": round(p_dc_kwp, 4), "p_ac_kw": p_ac_kw,
           "razao_dc_ac": round(p_dc_kwp / p_ac_kw, 4),
           "v_string_voc_frio_v": round(v_string_voc_frio, 2),
           "v_string_vmp_stc_v": round(v_string_vmp, 2),
           "cabos": {"dc": {"secao_mm2": sec_dc, "queda_v": round(queda_dc_v, 4),
                            "queda_pct": round(100 * queda_dc_v / v_string_vmp, 4)},
                     "ac": {"secao_mm2": sec_ac, "i_ac_a": round(i_ac, 3), "queda_v": round(queda_ac_v, 4),
                            "queda_pct": round(100 * queda_ac_v / v_ac, 4), "fp_declarado": 1.0}},
           "protecoes": {"fusivel_string_a": fusivel,
                         "fusivel_motivo": ("≥3 strings em paralelo no MPPT: proteção contra corrente reversa"
                                            if fusivel else "≤2 strings em paralelo por MPPT: fusível de string não exigido nesta premissa"),
                         "disjuntor_ac_a": disj_ac, "dps_dc_qtd": inv["n_mppt"], "dps_ac_qtd": 1},
           "ligacao_jupiter": {"demanda_kw": demanda,
                               "cobertura_potencia_ac_pct": round(100 * p_ac_kw / demanda, 2),
                               "cobertura_potencia_dc_pct": round(100 * p_dc_kwp / demanda, 2),
                               "nota": "cobertura de potência instalada vs demanda Jupiter; energia depende da geração (abaixo)"},
           "geracao": geracao, "ausencia_geracao": ausencia_geracao,
           "quantitativos": quant, "diagrama_unifilar_dados": diagrama,
           "normas_por_numero": ["ABNT NBR 16690", "ABNT NBR 5410", "ABNT NBR 16149", "ABNT NBR 16150"]}
    res["diagrama_unifilar_svg"] = svg_unifilar(res)
    return res

def svg_unifilar(res):
    nos = res["diagrama_unifilar_dados"]["nos"]
    strings = [n for n in nos if n["tipo"] == "string"]
    h = max(160, 40 + 34 * len(strings))
    partes = [f'<svg xmlns="http://www.w3.org/2000/svg" width="720" height="{h}" role="img">',
              f'<text x="10" y="20" font-family="monospace" font-size="13">Apolo FV {escape(res["id"])} — {res["p_dc_kwp"]} kWp / {res["p_ac_kw"]} kWac</text>']
    for i, s in enumerate(strings):
        y = 48 + 34 * i
        partes.append(f'<rect x="10" y="{y}" width="230" height="26" fill="none" stroke="black"/>'
                      f'<text x="16" y="{y+17}" font-family="monospace" font-size="11">{escape(s["id"])} {s["modulos_serie"]}s Voc_frio={s["voc_frio_v"]}V</text>'
                      f'<line x1="240" y1="{y+13}" x2="430" y2="{h//2}" stroke="black"/>')
    partes.append(f'<rect x="430" y="{h//2-26}" width="120" height="52" fill="none" stroke="black"/>'
                  f'<text x="438" y="{h//2+4}" font-family="monospace" font-size="11">INV1 {res["p_ac_kw"]}kW</text>'
                  f'<line x1="550" y1="{h//2}" x2="600" y2="{h//2}" stroke="black"/>'
                  f'<rect x="600" y="{h//2-26}" width="110" height="52" fill="none" stroke="black"/>'
                  f'<text x="606" y="{h//2+4}" font-family="monospace" font-size="10">JUPITER {res["ligacao_jupiter"]["demanda_kw"]}kW</text></svg>')
    return "".join(partes)

# ============================== TOPOS ==============================
# Perfil jurisdicional plugável. Lavras/MG: LC 156/2008 Anexo III (LC 377/2018) —
# regra declarada na tarefa/telas: 200 m²/10 m só residencial popular/unifamiliar;
# multifamiliar/misto/econômico local 300 m²/12 m; hotelaria 1.000 m²/20 m.
PERFIL_LAVRAS = {"jurisdicao": "Lavras/MG", "lei": "LC 156/2008 Anexo III (LC 377/2018)",
                 "regras": {"unifamiliar": {"area_min_m2": 200, "frente_min_m": 10},
                            "residencial_popular": {"area_min_m2": 200, "frente_min_m": 10},
                            "multifamiliar": {"area_min_m2": 300, "frente_min_m": 12},
                            "misto": {"area_min_m2": 300, "frente_min_m": 12},
                            "economico_local": {"area_min_m2": 300, "frente_min_m": 12},
                            "hotelaria": {"area_min_m2": 1000, "frente_min_m": 20}}}

def validar_lote(uso, frente_m, profundidade_m, perfil=PERFIL_LAVRAS):
    if uso not in perfil["regras"]:
        raise RecusaError("USO_SEM_REGRA",
            f"uso {uso!r} sem regra no perfil {perfil['jurisdicao']} ({perfil['lei']}); usos: {sorted(perfil['regras'])}")
    frente, prof = _pos("frente_m", frente_m), _pos("profundidade_m", profundidade_m)
    area = frente * prof; regra = perfil["regras"][uso]
    problemas = []
    if area < regra["area_min_m2"]:
        problemas.append(f"área {area:g} m² < mínimo {regra['area_min_m2']} m² p/ {uso}")
    if frente < regra["frente_min_m"]:
        problemas.append(f"frente {frente:g} m < mínima {regra['frente_min_m']} m p/ {uso}")
    if problemas:
        raise RecusaError("LOTE_FORA_DA_LEI",
            f"{perfil['jurisdicao']} {perfil['lei']}: lote {frente:g}×{prof:g} recusado p/ {uso} — "
            + "; ".join(problemas)
            + ". Lote 10×20 (200 m²/10 m) só atende residencial popular/unifamiliar; "
              "multifamiliar/misto/econômico local exige 300 m²/12 m (ex. kitnets 12×25). Sem clamp.")
    return {"uso": uso, "frente_m": frente, "profundidade_m": prof, "area_m2": area,
            "regra": regra, "lei": perfil["lei"], "jurisdicao": perfil["jurisdicao"], "conforme": True}

def ingerir_certidao(certidao):
    """Certidão/levantamento como dado com fonte: fonte+data+conteúdo são obrigatórios;
    hash sha256 calculado do conteúdo canônico (ou conferido se declarado)."""
    _req(certidao, ["fonte", "data", "conteudo"], "certidao")
    _req(certidao["conteudo"], ["area_lote_m2", "frente_m", "to_max", "ca_max", "vagas_min", "recuos_min_m"],
         "certidao.conteudo")
    canon = json.dumps(certidao["conteudo"], sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    h = hashlib.sha256(canon.encode()).hexdigest()
    declarado = certidao.get("hash_sha256")
    if declarado is not None and declarado != h:
        raise RecusaError("HASH_CERTIDAO_DIVERGE",
            "hash declarado da certidão não confere com o conteúdo ingerido; ingestão recusada")
    return {"fonte": certidao["fonte"], "data": certidao["data"], "hash_sha256": h,
            "conteudo": certidao["conteudo"]}

def avaliar_topos(projeto, certidao=None, perfil=PERFIL_LAVRAS):
    """projeto: uso,frente_m,profundidade_m,projecao_m2,area_construida_m2,vagas,recuos_m{...}
    Sem certidão: calcula índices, mas veredito BLOQUEADO (ausência declarada)."""
    _req(projeto, ["uso", "frente_m", "profundidade_m", "projecao_m2", "area_construida_m2", "vagas", "recuos_m"],
         "projeto_topos")
    lote = validar_lote(projeto["uso"], projeto["frente_m"], projeto["profundidade_m"], perfil)
    area_lote = lote["area_m2"]
    proj = _pos("projecao_m2", projeto["projecao_m2"])
    ac = _pos("area_construida_m2", projeto["area_construida_m2"])
    if proj > area_lote:
        raise RecusaError("PROJECAO_MAIOR_QUE_LOTE", f"projeção {proj} m² > lote {area_lote} m²; sem clamp")
    if not isinstance(projeto["vagas"], int) or projeto["vagas"] < 0:
        raise RecusaError("ENTRADA_INVALIDA", "vagas deve ser inteiro ≥ 0")
    calculados = {"to": round(proj / area_lote, 6), "ca": round(ac / area_lote, 6),
                  "vagas": projeto["vagas"], "recuos_m": dict(projeto["recuos_m"]),
                  "area_lote_m2": area_lote}
    base = {"id": _id("TOPOS", {"p": projeto, "c": certidao}), "modulo": "Topos",
            "selo": dict(SELO), "lote": lote, "calculados": calculados}
    if certidao is None:
        base.update({"status": "BLOQUEADO_SEM_CERTIDAO", "veredito": None,
                     "ausencia": ("certidão/levantamento ausente: TO/CA/vagas/recuos calculados são "
                                  "hipótese de anteprojeto; veredito de conformidade bloqueado até "
                                  "ingerir certidão com fonte/data/hash (destrave: certidão de "
                                  "zoneamento/uso do solo do lote real)")})
        return base
    cert = ingerir_certidao(certidao); exig = cert["conteudo"]
    if abs(exig["area_lote_m2"] - area_lote) > 0.01 or abs(exig["frente_m"] - projeto["frente_m"]) > 0.01:
        raise RecusaError("CERTIDAO_DIVERGE_DO_LOTE",
            f"certidão (área {exig['area_lote_m2']} m², frente {exig['frente_m']} m) diverge do lote do "
            f"projeto ({area_lote} m², {projeto['frente_m']} m); confira se é o lote certo")
    checagens = [
        {"indice": "TO", "calculado": calculados["to"], "exigido_max": exig["to_max"],
         "ok": calculados["to"] <= exig["to_max"]},
        {"indice": "CA", "calculado": calculados["ca"], "exigido_max": exig["ca_max"],
         "ok": calculados["ca"] <= exig["ca_max"]},
        {"indice": "vagas", "calculado": projeto["vagas"], "exigido_min": exig["vagas_min"],
         "ok": projeto["vagas"] >= exig["vagas_min"]}]
    for lado, minimo in exig["recuos_min_m"].items():
        if lado not in projeto["recuos_m"]:
            raise RecusaError("RECUAO_AUSENTE", f"recuo {lado!r} exigido na certidão não declarado no projeto")
        checagens.append({"indice": f"recuo_{lado}", "calculado_m": projeto["recuos_m"][lado],
                          "exigido_min_m": minimo, "ok": projeto["recuos_m"][lado] >= minimo})
    base.update({"status": "AVALIADO_COM_CERTIDAO",
                 "certidao": {"fonte": cert["fonte"], "data": cert["data"], "hash_sha256": cert["hash_sha256"]},
                 "checagens": checagens,
                 "veredito": "CONFORME_NOS_INDICES_CHECADOS" if all(c["ok"] for c in checagens)
                             else "NAO_CONFORME_NOS_INDICES_CHECADOS",
                 "nota": "veredito de índices da ferramenta; aprovação é do órgão/RT"})
    return base

def _solve3(a, b):
    n = 3; m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(m[r][col]))
        if abs(m[piv][col]) < 1e-12:
            raise RecusaError("GRADE_DEGENERADA", "grade de pontos degenerada (colinear/duplicada); plano indeterminado")
        m[col], m[piv] = m[piv], m[col]
        for r in range(n):
            if r != col:
                f = m[r][col] / m[col][col]
                m[r] = [v - f * w for v, w in zip(m[r], m[col])]
    return [m[i][n] / m[i][i] for i in range(n)]

def declividade_e_curvas(pontos, niveis=None):
    """pontos: [{x,y,z}...] levantamento declarado. Plano de mínimos quadrados +
    curvas de nível por marching squares sobre grade regular inferida dos pontos."""
    if not isinstance(pontos, list) or len(pontos) < 4:
        raise RecusaError("GRADE_INSUFICIENTE", "declare ≥4 pontos {x,y,z} do levantamento")
    pts = []
    for p in pontos:
        _req(p, ["x", "y", "z"], "ponto")
        pts.append((float(p["x"]), float(p["y"]), float(p["z"])))
    # mínimos quadrados z = a x + b y + c
    s = lambda f: sum(f(x, y, z) for x, y, z in pts)
    a_mat = [[s(lambda x,y,z: x*x), s(lambda x,y,z: x*y), s(lambda x,y,z: x)],
             [s(lambda x,y,z: x*y), s(lambda x,y,z: y*y), s(lambda x,y,z: y)],
             [s(lambda x,y,z: x),   s(lambda x,y,z: y),   float(len(pts))]]
    a, b, c = _solve3(a_mat, [s(lambda x,y,z: x*z), s(lambda x,y,z: y*z), s(lambda x,y,z: z)])
    decliv_pct = math.hypot(a, b) * 100
    residuos = [z - (a*x + b*y + c) for x, y, z in pts]
    # curvas: grade regular a partir de xs/ys únicos
    xs = sorted({x for x, _, _ in pts}); ys = sorted({y for _, y, _ in pts})
    grade = {(x, y): z for x, y, z in pts}
    curvas = {}
    if niveis:
        if len(xs) < 2 or len(ys) < 2 or len(grade) != len(xs) * len(ys):
            raise RecusaError("GRADE_IRREGULAR",
                "curvas de nível exigem grade regular completa (x,y) do levantamento; "
                f"recebido {len(pts)} pontos, xs={len(xs)}, ys={len(ys)}")
        for nivel in niveis:
            segs = []
            for j in range(len(ys) - 1):
                for i in range(len(xs) - 1):
                    cantos = [(xs[i], ys[j]), (xs[i+1], ys[j]), (xs[i+1], ys[j+1]), (xs[i], ys[j+1])]
                    zs = [grade[k] for k in cantos]; cruz = []
                    for k in range(4):
                        (x1, y1), (x2, y2) = cantos[k], cantos[(k+1) % 4]
                        z1, z2 = zs[k], zs[(k+1) % 4]
                        if (z1 >= nivel) != (z2 >= nivel):  # nível exato no canto também cruza
                            t = (nivel - z1) / (z2 - z1)
                            cruz.append([round(x1 + t*(x2-x1), 4), round(y1 + t*(y2-y1), 4)])
                    if len(cruz) == 2:
                        segs.append(cruz)
                    elif len(cruz) == 4:  # sela: dois segmentos determinísticos
                        segs += [[cruz[0], cruz[1]], [cruz[2], cruz[3]]]
            curvas[str(nivel)] = segs
    return {"id": _id("TOPOS-GRADE", {"p": pts, "n": niveis}), "selo": dict(SELO),
            "plano": {"a_dzdx": round(a, 6), "b_dzdy": round(b, 6), "c": round(c, 4)},
            "declividade_pct": round(decliv_pct, 4),
            "declividade_graus": round(math.degrees(math.atan(math.hypot(a, b))), 4),
            "direcao_maior_declive_graus": round(math.degrees(math.atan2(-b, -a)) % 360, 2) if decliv_pct else None,
            "residuo_max_m": round(max(abs(r) for r in residuos), 4),
            "z_min_m": min(z for _, _, z in pts), "z_max_m": max(z for _, _, z in pts),
            "curvas_de_nivel_segmentos": curvas}

# ============================== STADIUM (leve) ==============================
# Dimensões oficiais com fonte pública citada por modalidade (consulta 27/12/2026;
# URLs em LACUNAS-C.md). Modalidade fora do catálogo = ausência mantida, sem inventar.
CATALOGO_STADIUM = {
    "futsal": {"comp_m": 40.0, "larg_m": 20.0, "escape_m": 1.5,
               "faixa_oficial": "25–42 × 16–25 m; internacional 38–42 × 20–25 m; referência 40×20",
               "fonte": "FIFA Futsal Laws of the Game 2025/26, Law 1; CBFS Livro Nacional de Regras (escape 1,5 m)",
               "linhas_internas_m_premissa": 120.0},
    "handebol": {"comp_m": 40.0, "larg_m": 20.0, "escape_m": 1.0,
                 "faixa_oficial": "40 × 20 m",
                 "fonte": "IHF Rules of the Game (quadra 40×20 m, gol 3×2 m); escape 1 m = premissa declarada",
                 "linhas_internas_m_premissa": 110.0},
    "basquete": {"comp_m": 28.0, "larg_m": 15.0, "escape_m": 2.0,
                 "faixa_oficial": "28 × 15 m (borda interna das linhas)",
                 "fonte": "FIBA Official Basketball Rules, Art. 2.1 (28×15 m); zona livre 2 m",
                 "linhas_internas_m_premissa": 95.0},
    "volei": {"comp_m": 18.0, "larg_m": 9.0, "escape_m": 3.0,
              "faixa_oficial": "18 × 9 m, zona livre mínima 3 m",
              "fonte": "FIVB Official Volleyball Rules, Rule 1.1 (18×9 m, zona livre ≥3 m)",
              "linhas_internas_m_premissa": 36.0},
    "tenis_duplas": {"comp_m": 23.77, "larg_m": 10.97, "escape_m": None,
                     "recuo_fundo_m": 6.40, "recuo_lateral_m": 3.66,
                     "faixa_oficial": "23,77 × 10,97 m (duplas); simples 8,23 m de largura",
                     "fonte": "ITF Rules of Tennis, Rule 1 (23,77×10,97 m); recuos recomendados ITF internacional 6,40/3,66 m",
                     "linhas_internas_m_premissa": 60.0},
    "volei_praia": {"comp_m": 16.0, "larg_m": 8.0, "escape_m": 3.0,
                    "faixa_oficial": "16 × 8 m, zona livre ≥3 m",
                    "fonte": "FIVB Beach Volleyball Rules (16×8 m, zona livre ≥3 m)",
                    "linhas_internas_m_premissa": 0.0},
}

def dimensionar_stadium(modalidade, premissas=None):
    """Leve de propósito: quadra/recuo/alambrado/drenagem/marcação/acessibilidade.
    premissas declaradas: altura_alambrado_m, chuva_mm_h, coef_escoamento,
    largura_rota_acessivel_m, vagas_total, pct_vagas_pcd (opcionais c/ ausência se faltarem)."""
    if modalidade not in CATALOGO_STADIUM:
        raise RecusaError("MODALIDADE_SEM_FONTE",
            f"modalidade {modalidade!r} sem dimensão oficial com fonte pública citada neste catálogo "
            f"({sorted(CATALOGO_STADIUM)}); ausência mantida — traga a regra da federação p/ cadastrar, sem inventar medida")
    p = premissas or {}
    cat = CATALOGO_STADIUM[modalidade]
    comp, larg = cat["comp_m"], cat["larg_m"]
    rf = cat.get("recuo_fundo_m", cat["escape_m"]); rl = cat.get("recuo_lateral_m", cat["escape_m"])
    comp_tot, larg_tot = comp + 2 * rf, larg + 2 * rl
    area_jogo, area_tot = comp * larg, comp_tot * larg_tot
    perim_tot = 2 * (comp_tot + larg_tot)
    res = {"id": _id("STADIUM", {"m": modalidade, "p": p}), "modulo": "Stadium", "selo": dict(SELO),
           "modalidade": modalidade, "fonte_dimensao": cat["fonte"], "faixa_oficial": cat["faixa_oficial"],
           "quadra_m": [comp, larg], "recuos_m": {"fundo": rf, "lateral": rl},
           "implantacao_m": [round(comp_tot, 2), round(larg_tot, 2)],
           "area_jogo_m2": round(area_jogo, 2), "area_total_com_recuo_m2": round(area_tot, 2),
           "perimetro_alambrado_m": round(perim_tot, 2),
           "marcacao_linhas_m": round(2 * (comp + larg) + cat["linhas_internas_m_premissa"], 2),
           "marcacao_nota": "perímetro + linhas internas como premissa declarada do catálogo; desenho oficial é da federação/RT",
           "fora_de_escopo_leve": ["arquibancada", "iluminação esportiva dimensionada", "vestiários",
                                    "famílias de catálogo fora dos programas R58/R60"]}
    if "altura_alambrado_m" in p:
        h = _pos("altura_alambrado_m", p["altura_alambrado_m"])
        res["alambrado"] = {"altura_m_premissa": h, "area_tela_m2": round(perim_tot * h, 2),
                            "postes_premissa_3m": math.ceil(perim_tot / 3)}
    else:
        res["alambrado"] = {"ausencia": "altura do alambrado não declarada; só perímetro calculado"}
    if "chuva_mm_h" in p and "coef_escoamento" in p:
        i = _pos("chuva_mm_h", p["chuva_mm_h"]); c = p["coef_escoamento"]
        if not (0 < c <= 1):
            raise RecusaError("ENTRADA_INVALIDA", "coef_escoamento deve estar em (0,1]")
        # Q = C·i·A: i[mm/h]·A[m²] = L/h → /3600 = L/s
        res["drenagem"] = {"metodo": "racional Q=C·i·A sobre área total com recuo",
                           "chuva_mm_h_premissa": i, "coef_escoamento_premissa": c,
                           "vazao_l_s": round(c * i * area_tot / 3600, 3),
                           "nota": "i de projeto (IDF local/tempo de retorno) é premissa do RT; sem IDF com fonte, não é dimensionamento final"}
    else:
        res["drenagem"] = {"ausencia": "chuva de projeto/coef. não declarados; drenagem não dimensionada"}
    acess = {"norma_por_numero": "ABNT NBR 9050"}
    if "largura_rota_acessivel_m" in p:
        w = _pos("largura_rota_acessivel_m", p["largura_rota_acessivel_m"])
        acess["rota"] = {"largura_m_premissa": w, "area_rota_perimetro_m2": round(perim_tot * w, 2)}
    if "vagas_total" in p and "pct_vagas_pcd" in p:
        vt = p["vagas_total"]
        if not isinstance(vt, int) or vt < 0:
            raise RecusaError("ENTRADA_INVALIDA", "vagas_total deve ser inteiro ≥ 0")
        acess["vagas_pcd"] = math.ceil(vt * _pos("pct_vagas_pcd", p["pct_vagas_pcd"]) / 100)
        acess["vagas_pcd_nota"] = "percentual como premissa declarada; conferir legislação local/NBR 9050 com RT"
    if len(acess) == 1:
        acess["ausencia"] = "premissas de acessibilidade não declaradas; só norma citada por número"
    res["acessibilidade"] = acess
    return res

if __name__ == "__main__":
    demo = dimensionar_apolo({
        "modulo": {"pmax_wp": 550, "voc_v": 49.6, "vmp_v": 41.6, "isc_a": 13.9, "imp_a": 13.2,
                   "beta_voc_pct_c": -0.27, "beta_vmp_pct_c": -0.34, "area_m2": 2.58},
        "inversor": {"p_ac_kw": 20, "vdc_max_v": 1000, "mppt_min_v": 200, "mppt_max_v": 850,
                     "v_partida_v": 250, "n_mppt": 2, "i_mppt_max_a": 30, "isc_mppt_max_a": 40,
                     "eficiencia": 0.98, "v_ac_v": 380},
        "t_min_c": 5, "t_celula_max_c": 70, "n_serie": 14, "strings_por_mppt": [2, 2],
        "cabo_dc_m": 25, "cabo_ac_m": 20, "queda_dc_max_pct": 1.5, "queda_ac_max_pct": 2,
        "demanda_jupiter_kw": 46.1})
    print(json.dumps({k: demo[k] for k in ("id", "p_dc_kwp", "janela_strings", "geracao", "ausencia_geracao")},
                     ensure_ascii=False, indent=2))
