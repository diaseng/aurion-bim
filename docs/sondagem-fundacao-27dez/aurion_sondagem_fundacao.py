"""Aurion Vulcano — campo/circuito de sondagem e fundacoes (27/12/2026).
RT coloca laudo + dados; software calcula tudo por premissa declarada
fail-closed; pacote de projetos so apos concordancia RT registrada;
assinatura ART/RRT vazia, nunca preenchida pelo software.
Interface congelada: cobertura atras da tela. Selo ferramenta/RT 0/21."""
import hashlib, json, math, uuid
NS = uuid.UUID("6ba7b810-9dad-11d1-80b4-00c04fd430c8")

def selo():
    return {"ferramenta": "Aurion BIM — Vulcano/sondagem",
            "estado": "anteprojeto — RT 0/21", "rt": "", "art_rrt": "",
            "veredito": "profissional habilitado (RT), nao o software"}

def guid(p, *a):
    return str(uuid.uuid5(NS, p + "|" + "|".join(map(str, a))))

class Recusa(Exception):
    def __init__(s, c, m, d):
        s.codigo, s.motivo, s.destrave = c, m, d
        super().__init__(c + ": " + m)
    def como_dict(s):
        return {"recusa": s.codigo, "motivo": s.motivo,
                "destrave": s.destrave, "selo": selo()}

def _pos(v, n):
    if not isinstance(v, (int, float)) or isinstance(v, bool) or v <= 0:
        raise Recusa("ENTRADA_INVALIDA", n + " deve ser positivo", "corrigir entrada")
    return float(v)

def _exigir_fonte_data(p):
    if not p.get("fonte") or not p.get("data"):
        raise Recusa("PREMISSA_SEM_FONTE_DATA", "premissa sem fonte/data",
                     "RT declara fonte e data da premissa")

# ---------------- intake do laudo ----------------
def intake_sondagem(laudo_bytes, nome_arquivo, dados):
    """Campo do RT: arquivo do laudo + dados estruturados.
    Devolve intake com hash e quarentena nomeada; nao inventa valor."""
    if not laudo_bytes:
        raise Recusa("SONDAGEM_AUSENTE", "laudo de sondagem nao anexado",
                     "RT anexa laudo (PDF/arquivo) e dados dos furos")
    if not isinstance(dados, dict) or not dados.get("furos"):
        raise Recusa("SONDAGEM_SEM_FUROS", "dados estruturados sem furos",
                     "RT informa furos, cotas, Nspt por camada e nivel de agua")
    quarentena = []
    for campo in ("responsavel", "empresa", "data"):
        if not dados.get(campo):
            quarentena.append("campo ausente: " + campo)
    if dados.get("nivel_agua_m") is None:
        quarentena.append("nivel_agua_m ausente")
    furos = []
    for f in dados["furos"]:
        fid = f.get("id")
        if not fid:
            quarentena.append("furo sem id"); continue
        for campo in ("x_m", "y_m", "cota_m"):
            if not isinstance(f.get(campo), (int, float)):
                quarentena.append(f"furo {fid}: {campo} ausente/invalido")
        camadas = f.get("camadas") or []
        if not camadas:
            quarentena.append(f"furo {fid}: sem camadas")
        ant = 0.0
        for c in camadas:
            de, ate, nspt = c.get("de_m"), c.get("ate_m"), c.get("nspt")
            if not all(isinstance(v, (int, float)) for v in (de, ate, nspt)):
                quarentena.append(f"furo {fid}: camada sem de/ate/nspt numericos"); continue
            if ate <= de or nspt < 0:
                quarentena.append(f"furo {fid}: camada {de}-{ate} invalida (ate<=de ou nspt<0)")
            if abs(de - ant) > 1e-9:
                quarentena.append(f"furo {fid}: descontinuidade de camada em {de} m")
            if not c.get("solo"):
                quarentena.append(f"furo {fid}: camada {de}-{ate} sem descricao de solo")
            ant = ate
        furos.append({"id": fid, "x_m": f.get("x_m"), "y_m": f.get("y_m"),
                      "cota_m": f.get("cota_m"), "camadas": camadas,
                      "profundidade_m": ant})
    intake = {
        "guid": guid("sondagem", nome_arquivo,
                     hashlib.sha256(laudo_bytes).hexdigest()),
        "arquivo": nome_arquivo, "bytes": len(laudo_bytes),
        "sha256": hashlib.sha256(laudo_bytes).hexdigest(),
        "responsavel_laudo": dados.get("responsavel", ""),
        "empresa": dados.get("empresa", ""), "data_laudo": dados.get("data", ""),
        "nivel_agua_m": dados.get("nivel_agua_m"),
        "furos": furos, "quarentena": quarentena,
        "estado": "quarentena" if quarentena else "aceito_para_calculo",
        "selo": selo()}
    return intake

def _exigir_aceito(intake):
    if not intake:
        raise Recusa("SONDAGEM_AUSENTE", "sem intake de sondagem",
                     "RT anexa laudo e dados dos furos")
    if intake.get("quarentena"):
        raise Recusa("SONDAGEM_EM_QUARENTENA",
                     "quarentena: " + "; ".join(intake["quarentena"]),
                     "RT corrige/completa o laudo e reenvia")

# ---------------- modelo geotecnico ----------------
def modelo_geotecnico(intake, prem):
    """Perfil conservador: Nspt minimo entre furos por faixa de profundidade.
    Tensao admissivel por coeficiente declarado (premissa, nao norma)."""
    _exigir_aceito(intake); _exigir_fonte_data(prem)
    for k in ("coef_sigma_kPa_por_nspt", "sigma_adm_max_kPa",
              "profundidade_apoio_m", "coef_recalque_mm_por_kPa_nspt"):
        if k not in prem:
            raise Recusa("PREMISSA_AUSENTE", "premissa ausente: " + k,
                         "RT declara premissa com fonte/data")
    prof = _pos(prem["profundidade_apoio_m"], "profundidade_apoio")
    for f in intake["furos"]:
        if f["profundidade_m"] < prof:
            raise Recusa("SONDAGEM_RASA",
                         f"furo {f['id']} vai a {f['profundidade_m']} m < apoio {prof} m",
                         "aprofundar sondagem ou reduzir apoio com RT")
    def nspt_em(f, z):
        for c in f["camadas"]:
            if c["de_m"] <= z < c["ate_m"]:
                return float(c["nspt"])
        return float(f["camadas"][-1]["nspt"])
    perfil = []
    z = 0.0
    while z < prof:
        z2 = min(prof, z + 1.0)
        vals = [nspt_em(f, (z + z2) / 2) for f in intake["furos"]]
        perfil.append({"de_m": z, "ate_m": z2, "nspt_min": min(vals),
                       "nspt_med": round(sum(vals) / len(vals), 3)})
        z = z2
    nspt_apoio = min(p["nspt_min"] for p in perfil)
    sigma = min(_pos(prem["coef_sigma_kPa_por_nspt"], "coef_sigma") * nspt_apoio,
                _pos(prem["sigma_adm_max_kPa"], "sigma_max"))
    if sigma <= 0:
        raise Recusa("SOLO_SEM_CAPACIDADE", "Nspt minimo zero na faixa de apoio",
                     "fundacao profunda/estaca com premissa RT ou novo laudo")
    return {"perfil": perfil, "nspt_min_apoio": nspt_apoio,
            "sigma_adm_kPa": round(sigma, 3),
            "nivel_agua_m": intake["nivel_agua_m"],
            "metodo": "Nspt minimo entre furos x coeficiente declarado "
                      "(premissa RT, nao tabela normativa transcrita)",
            "premissa_fonte": prem["fonte"], "premissa_data": prem["data"],
            "selo": selo()}

# ---------------- calculo de fundacoes ----------------
def calcular_fundacoes(cargas, intake, prem):
    """Sapata por tensao admissivel; estaca quando premissa mandar
    (sigma baixo ou carga alta). Quantitativo reconciliado."""
    modelo = modelo_geotecnico(intake, prem)
    for k in ("gama_carga", "altura_sapata_min_m", "taxa_aco_kg_m3",
              "sigma_limite_sapata_kPa", "capacidade_estaca_kN",
              "profundidade_estaca_m", "secao_estaca_m2",
              "altura_bloco_m"):
        if k not in prem:
            raise Recusa("PREMISSA_AUSENTE", "premissa ausente: " + k,
                         "RT declara premissa com fonte/data")
    if not cargas:
        raise Recusa("SEM_CARGAS", "nenhuma carga de pilar informada",
                     "Vulcano fornece cargas da base")
    gama = _pos(prem["gama_carga"], "gama")
    sigma = modelo["sigma_adm_kPa"]
    elementos = []
    for c in cargas:
        p = _pos(c.get("carga_kN"), "carga_kN") * gama
        usar_estaca = sigma < _pos(prem["sigma_limite_sapata_kPa"], "sigma_limite")
        if usar_estaca:
            cap = _pos(prem["capacidade_estaca_kN"], "capacidade_estaca")
            n = max(1, math.ceil(p / cap))
            vol_bloco = round((math.sqrt(n) * 0.9 + 0.6) ** 2 *
                              _pos(prem["altura_bloco_m"], "altura_bloco"), 4)
            vol_est = round(n * _pos(prem["secao_estaca_m2"], "secao_estaca") *
                            _pos(prem["profundidade_estaca_m"], "prof_estaca"), 4)
            elementos.append({
                "guid": guid("fundacao", c["id"]), "pilar": c["id"],
                "x_m": c.get("x_m"), "y_m": c.get("y_m"), "tipo": "estaca+bloco",
                "carga_majorada_kN": round(p, 3), "n_estacas": n,
                "capacidade_total_kN": round(n * cap, 3),
                "concreto_m3": round(vol_bloco + vol_est, 4),
                "aco_kg": round((vol_bloco + vol_est) *
                                _pos(prem["taxa_aco_kg_m3"], "taxa_aco"), 3),
                "forma_m2": round(4 * (math.sqrt(n) * 0.9 + 0.6) *
                                  prem["altura_bloco_m"], 4)})
        else:
            area = p / sigma
            lado = math.ceil(math.sqrt(area) / 0.05) * 0.05
            altura = max(_pos(prem["altura_sapata_min_m"], "altura_sapata"),
                         round(lado / 3, 3))
            vol = round(lado * lado * altura, 4)
            elementos.append({
                "guid": guid("fundacao", c["id"]), "pilar": c["id"],
                "x_m": c.get("x_m"), "y_m": c.get("y_m"), "tipo": "sapata",
                "carga_majorada_kN": round(p, 3),
                "lado_m": round(lado, 3), "altura_m": altura,
                "sigma_aplicada_kPa": round(p / (lado * lado), 3),
                "concreto_m3": vol,
                "aco_kg": round(vol * _pos(prem["taxa_aco_kg_m3"], "taxa_aco"), 3),
                "forma_m2": round(4 * lado * altura, 4)})
    recalque = round(_pos(prem["coef_recalque_mm_por_kPa_nspt"], "coef_recalque")
                     * sigma / modelo["nspt_min_apoio"], 3)
    quant = {"concreto_m3": round(sum(e["concreto_m3"] for e in elementos), 4),
             "aco_kg": round(sum(e["aco_kg"] for e in elementos), 3),
             "forma_m2": round(sum(e["forma_m2"] for e in elementos), 4),
             "n_elementos": len(elementos)}
    return {"modelo_geotecnico": modelo, "elementos": elementos,
            "quantitativo": quant, "recalque_premissa_mm": recalque,
            "carga_total_majorada_kN": round(sum(e["carga_majorada_kN"]
                                                 for e in elementos), 3),
            "selo": selo()}

# ---------------- circuito RT + pacote ----------------
def registrar_decisao_rt(calculo, decisao, observacao=""):
    """Concordancia/recusa do RT com trilha hash. Nao assina por ele."""
    if decisao not in ("concordo", "recuso"):
        raise Recusa("DECISAO_INVALIDA", "decisao deve ser concordo/recuso",
                     "RT registra concordancia ou recusa")
    base = json.dumps(calculo, sort_keys=True, ensure_ascii=False)
    return {"decisao": decisao, "observacao": observacao,
            "calculo_sha256": hashlib.sha256(base.encode()).hexdigest(),
            "assinatura_rt": "", "art_rrt": "",
            "nota": "concordancia registrada; assinatura e ART/RRT sao atos do RT",
            "selo": selo()}

def prancha_svg(calculo):
    els = calculo["elementos"]
    xs = [e["x_m"] or 0 for e in els]; ys = [e["y_m"] or 0 for e in els]
    w = (max(xs) - min(xs) + 4) * 40; h = (max(ys) - min(ys) + 4) * 40 + 70
    partes = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="{h:.0f}">',
              '<rect width="100%" height="100%" fill="#161a1e"/>',
              '<text x="16" y="26" fill="#e8e4da" font-family="sans-serif" '
              'font-size="15">Aurion Vulcano — fundacoes (anteprojeto)</text>']
    for e in els:
        cx = ((e["x_m"] or 0) - min(xs) + 2) * 40
        cy = ((e["y_m"] or 0) - min(ys) + 2) * 40 + 30
        lado = (e.get("lado_m") or 1.2) * 40
        partes.append(f'<rect x="{cx-lado/2:.1f}" y="{cy-lado/2:.1f}" '
                      f'width="{lado:.1f}" height="{lado:.1f}" fill="none" '
                      f'stroke="#d9a441" stroke-width="2"/>'
                      f'<text x="{cx:.1f}" y="{cy+4:.1f}" fill="#e8e4da" '
                      f'font-family="sans-serif" font-size="10" '
                      f'text-anchor="middle">{e["pilar"]}</text>')
    q = calculo["quantitativo"]
    partes.append(f'<text x="16" y="{h-38:.0f}" fill="#9aa3ab" '
                  f'font-family="sans-serif" font-size="11">concreto '
                  f'{q["concreto_m3"]} m3 · aco {q["aco_kg"]} kg · forma '
                  f'{q["forma_m2"]} m2 · recalque premissa '
                  f'{calculo["recalque_premissa_mm"]} mm</text>')
    partes.append(f'<text x="16" y="{h-16:.0f}" fill="#9aa3ab" '
                  f'font-family="sans-serif" font-size="11">RT: ______ '
                  f'ART/RRT: ______ — anteprojeto, veredito do RT</text></svg>')
    return "\n".join(partes)

def gerar_pacote_projetos(calculo, decisao_rt, intake):
    """Pacote so apos concordancia registrada do RT."""
    if not decisao_rt or decisao_rt.get("decisao") != "concordo":
        raise Recusa("PACOTE_SEM_CONCORDANCIA_RT",
                     "pacote de projetos exige concordancia RT registrada",
                     "RT concorda no circuito ou recusa com observacao")
    base = json.dumps(calculo, sort_keys=True, ensure_ascii=False)
    if decisao_rt.get("calculo_sha256") != hashlib.sha256(base.encode()).hexdigest():
        raise Recusa("CALCULO_ALTERADO_APOS_CONCORDANCIA",
                     "calculo difere do concordado pelo RT",
                     "recalcular e pedir nova concordancia")
    return {"pacote": "fundacoes-vulcano", "intake_sha256": intake["sha256"],
            "calculo": calculo, "decisao_rt": decisao_rt,
            "prancha_svg": prancha_svg(calculo),
            "assinatura_rt": "", "art_rrt": "",
            "estado": "pronto_para_RT_assinar", "selo": selo()}
