"""Kernel rodada 18 (continuação 19, 31/12/2026) — clean-room original.

Conceitos públicos da pesquisa de 31/12/2026 sobre IA em engenharia
civil/aeronáutica, reimplementados do zero só com stdlib, sem copiar
código/texto/UI de nenhum fabricante: triagem por modelo substituto
(surrogate) com confiança e conferência no solver, agente de validação
de configuração, plano de agente com allowlist tipo MCP, implantação
generativa sob restrições, cronograma com risco (CPM + Monte Carlo),
quantitativo a partir de elementos, manutenção preditiva por anomalia
e avanço de obra × plano (valor agregado). Saída é minuta/triagem:
veredito é do profissional habilitado (ART no Brasil; sem promessa de
certificação — EASA NPA 2025-07 ainda proposta na pesquisa). Parcial
declarado nunca é paridade: cada função nomeia o limite.
"""
import hashlib, json, math, random


def _f(x, nome):
    try:
        v = float(x)
    except (TypeError, ValueError):
        raise ValueError(f"{nome}: número esperado")
    if not math.isfinite(v):
        raise ValueError(f"{nome}: finito esperado")
    return v


def _vec(x, nome):
    if not isinstance(x, (list, tuple)) or not x:
        raise ValueError(f"{nome}: vetor não vazio esperado")
    return [_f(v, nome) for v in x]


def _dist(a, b):
    return math.sqrt(sum((a[i] - b[i]) ** 2 for i in range(len(a))))


# ---------------- surrogate: triagem com confiança + conferência solver
def surrogate_triage(samples, candidates, solver_values=None,
                     top_k=3, power=2.0):
    """Modelo substituto IDW sobre simulações já feitas (conceito público
    SimAI/PhysicsAI): prevê candidatos, mede erro leave-one-out, distância
    ao envelope de treino e confiança; melhores e extrapolados são
    marcados p/ conferência no solver completo. Se solver_values vier,
    compara resíduo real. Não substitui solver nem certifica nada."""
    if not isinstance(samples, list) or len(samples) < 3:
        raise ValueError("samples: ao menos 3 simulações de treino")
    xs, ys = [], []
    for s in samples:
        xs.append(_vec(s["x"], "samples.x"))
        ys.append(_f(s["y"], "samples.y"))
    dim = len(xs[0])
    if any(len(x) != dim for x in xs):
        raise ValueError("samples.x: dimensões inconsistentes")
    if not isinstance(candidates, list) or not candidates:
        raise ValueError("candidates: lista não vazia esperada")
    cands = [_vec(c, "candidates") for c in candidates]
    if any(len(c) != dim for c in cands):
        raise ValueError("candidates: dimensão difere do treino")
    p = _f(power, "power")
    if p <= 0:
        raise ValueError("power: positivo esperado")
    scale = []
    for j in range(dim):
        col = [x[j] for x in xs]
        scale.append(max(col) - min(col) or 1.0)

    def norm(v):
        return [v[j] / scale[j] for j in range(dim)]

    nxs = [norm(x) for x in xs]

    def predict(q, skip=None):
        nq = norm(q)
        num = den = 0.0
        for i, nx in enumerate(nxs):
            if i == skip:
                continue
            d = _dist(nq, nx)
            if d < 1e-12:
                return ys[i]
            w = 1.0 / d ** p
            num += w * ys[i]
            den += w
        return num / den

    loo = [abs(predict(xs[i], skip=i) - ys[i]) for i in range(len(xs))]
    loo_mae = sum(loo) / len(loo)
    y_span = (max(ys) - min(ys)) or 1.0
    # raio típico do treino: distância média ao vizinho mais próximo
    nn = []
    for i, nx in enumerate(nxs):
        nn.append(min(_dist(nx, nxs[j]) for j in range(len(nxs))
                      if j != i))
    typical = sum(nn) / len(nn) or 1e-9
    rows = []
    for idx, c in enumerate(cands):
        nc = norm(c)
        dmin = min(_dist(nc, nx) for nx in nxs)
        extrap = dmin / typical
        conf = 1.0 / (1.0 + extrap) * max(
            0.0, 1.0 - loo_mae / y_span)
        rows.append({"index": idx, "x": c,
                     "predicted_y": predict(c),
                     "nearest_train_distance_norm": dmin,
                     "extrapolation_ratio": extrap,
                     "confidence_0_1": conf,
                     "outside_training_envelope_named": extrap > 2.0})
    ranked = sorted(rows, key=lambda r: -r["predicted_y"])
    for rank, r in enumerate(ranked):
        r["rank"] = rank + 1
        r["needs_solver_check_named"] = bool(
            rank < int(top_k) or r["outside_training_envelope_named"]
            or r["confidence_0_1"] < 0.5)
    result = {"train_count": len(xs), "dimension": dim,
              "leave_one_out_mae": loo_mae,
              "leave_one_out_mae_over_y_span": loo_mae / y_span,
              "typical_neighbor_distance_norm": typical,
              "candidates_ranked": ranked,
              "solver_check_count_named": sum(
                  1 for r in ranked if r["needs_solver_check_named"]),
              "limits": "triagem IDW original; Ansys SimAI/Simcenter "
                        "PhysicsAI/Neural Concept à frente (treino em "
                        "geometria/CFD real); conferir no solver; "
                        "veredito do profissional, sem certificação"}
    if solver_values is not None:
        if len(solver_values) != len(cands):
            raise ValueError("solver_values: um por candidato esperado")
        res = []
        for r in rows:
            sv = _f(solver_values[r["index"]], "solver_values")
            res.append(abs(sv - r["predicted_y"]))
            r["solver_y"] = sv
            r["residual_abs"] = abs(sv - r["predicted_y"])
        result["solver_residual_mae"] = sum(res) / len(res)
        result["solver_residual_max"] = max(res)
    return result


# ---------------- validação de configuração (agente de conferência)
def config_validation(config):
    """Procura erros de configuração de análise (conceito público de
    agente de validação): unidades, tolerâncias, condições de contorno,
    fonte de material, critério de convergência. Achados nomeados com
    severidade; não roda solver nem aprova projeto."""
    if not isinstance(config, dict):
        raise ValueError("config: objeto esperado")
    findings = []

    def add(sev, code, msg):
        findings.append({"severity": sev, "code_named": code,
                         "message": msg})

    units = config.get("units")
    if units not in ("SI", "mm-N-s", "in-lbf-s"):
        add("erro", "unidades_nao_declaradas",
            "declare units (SI|mm-N-s|in-lbf-s) antes de analisar")
    mesh = config.get("mesh") or {}
    size = mesh.get("element_size_m")
    if size is None:
        add("erro", "malha_sem_tamanho", "mesh.element_size_m ausente")
    elif _f(size, "mesh.element_size_m") <= 0:
        add("erro", "malha_tamanho_invalido", "tamanho de elemento <= 0")
    if not mesh.get("refinement_study"):
        add("aviso", "sem_estudo_refinamento",
            "sem estudo de refinamento/convergência de malha declarado")
    solver = config.get("solver") or {}
    tol = solver.get("tolerance")
    if tol is None:
        add("erro", "solver_sem_tolerancia", "solver.tolerance ausente")
    elif not 0 < _f(tol, "solver.tolerance") < 1e-2:
        add("aviso", "tolerancia_fora_faixa",
            "tolerância fora da faixa usual (0, 1e-2); justifique")
    if not solver.get("convergence_criterion"):
        add("aviso", "sem_criterio_convergencia",
            "critério de convergência não declarado")
    bcs = config.get("boundary_conditions")
    if not isinstance(bcs, list) or not bcs:
        add("erro", "sem_condicoes_contorno",
            "nenhuma condição de contorno declarada")
    else:
        kinds = {str(b.get("type", "")) for b in bcs
                 if isinstance(b, dict)}
        if not kinds & {"fixed", "pinned", "support", "engaste",
                        "apoio"}:
            add("aviso", "sem_apoio_declarado",
                "nenhum apoio/restrição reconhecido nas condições")
        if not kinds & {"load", "pressure", "force", "carga",
                        "pressao"}:
            add("aviso", "sem_carga_declarada",
                "nenhuma carga reconhecida nas condições")
    mats = config.get("materials")
    if not isinstance(mats, list) or not mats:
        add("erro", "sem_materiais", "nenhum material declarado")
    else:
        for m in mats:
            if isinstance(m, dict) and not m.get("source"):
                add("erro", "material_sem_fonte",
                    f"material {m.get('name', '?')} sem fonte declarada")
    if config.get("ai_output_used_as_verdict"):
        add("erro", "ia_como_veredito",
            "saída de IA é minuta; veredito é do profissional (ART)")
    errors = sum(1 for f in findings if f["severity"] == "erro")
    return {"findings": findings, "error_count": errors,
            "warning_count": len(findings) - errors,
            "ready_for_solver_named": errors == 0,
            "limits": "conferência de configuração original; agentes "
                      "comerciais à frente em integração; não aprova "
                      "projeto nem certifica"}


# ---------------- agente com allowlist (plano dry-run tipo MCP)
_DESTRUCTIVE = {"delete", "drop", "publish", "send", "charge",
                "deploy", "merge"}


def agent_allowlist_plan(steps, allowlist):
    """Valida um plano de agente contra allowlist de ferramentas
    (conceito público de servidor MCP p/ agentes): ferramenta fora da
    lista é recusada nomeada, ação destrutiva exige aprovação humana,
    plano sai em dry-run com hash encadeado. Nada é executado aqui."""
    if not isinstance(allowlist, list) or not allowlist:
        raise ValueError("allowlist: lista não vazia esperada")
    allowed = {}
    for a in allowlist:
        if not isinstance(a, dict) or not a.get("tool"):
            raise ValueError("allowlist: cada item precisa de tool")
        allowed[str(a["tool"])] = a
    if not isinstance(steps, list) or not steps:
        raise ValueError("steps: lista não vazia esperada")
    plan, refused, prev = [], [], "genesis"
    for i, s in enumerate(steps):
        tool = str(s.get("tool", "")) if isinstance(s, dict) else ""
        if tool not in allowed:
            refused.append({"step": i, "tool": tool,
                            "reason_named": "fora_da_allowlist"})
            continue
        spec = allowed[tool]
        args = s.get("args") or {}
        missing = [k for k in spec.get("required_args", [])
                   if k not in args]
        if missing:
            refused.append({"step": i, "tool": tool,
                            "reason_named": "args_ausentes: "
                                            + ",".join(missing)})
            continue
        action = str(s.get("action", "read")).lower()
        needs_approval = bool(spec.get("requires_approval")
                              or action in _DESTRUCTIVE)
        digest = hashlib.sha256(json.dumps(
            {"prev": prev, "tool": tool, "args": args,
             "action": action}, sort_keys=True,
            ensure_ascii=False).encode()).hexdigest()
        plan.append({"step": i, "tool": tool, "action": action,
                     "args": args,
                     "requires_human_approval_named": needs_approval,
                     "plan_hash": digest})
        prev = digest
    return {"dry_run_only_named": True, "executed": False,
            "approved_steps": plan, "refused_named": refused,
            "approval_required_count": sum(
                1 for p in plan
                if p["requires_human_approval_named"]),
            "plan_tip_hash": prev,
            "limits": "plano validado, nada executado; execução real "
                      "exige aprovação exata e consentimento; sem "
                      "spam/promessa/isca"}


# ---------------- implantação generativa sob restrições
def generative_layout(site_w_m, site_d_m, unit_w_m, unit_d_m,
                      setback_m=0.0, keepouts=None, max_units=None):
    """Testa arranjos de unidades contra restrições geométricas
    (conceito público Forma/OpenSite+): grade nas duas orientações e
    espaçamentos, fora de keepouts (retângulos proibidos), pontua por
    unidades e eficiência de área. Minuta de estudo; zoneamento/ART do
    profissional — não aprova implantação."""
    W, D = _f(site_w_m, "site_w_m"), _f(site_d_m, "site_d_m")
    uw, ud = _f(unit_w_m, "unit_w_m"), _f(unit_d_m, "unit_d_m")
    sb = _f(setback_m, "setback_m")
    if min(W, D, uw, ud) <= 0 or sb < 0 or 2 * sb >= min(W, D):
        raise ValueError("dimensões/recuo inválidos")
    kos = []
    for k in keepouts or []:
        if len(k) != 4:
            raise ValueError("keepouts: [x0,y0,x1,y1] esperado")
        kos.append([_f(v, "keepouts") for v in k])

    def overlaps(x, y, w, d):
        return any(x < k[2] and x + w > k[0] and y < k[3]
                   and y + d > k[1] for k in kos)

    options = []
    for rotated in (False, True):
        w, d = (ud, uw) if rotated else (uw, ud)
        for gap in (0.0, 0.5, 1.0, 2.0):
            placed, y = [], sb
            while y + d <= D - sb + 1e-9:
                x = sb
                while x + w <= W - sb + 1e-9:
                    if not overlaps(x, y, w, d):
                        placed.append([round(x, 3), round(y, 3),
                                       round(w, 3), round(d, 3)])
                    x += w + gap
                y += d + gap
            if max_units is not None:
                placed = placed[:int(max_units)]
            area_used = len(placed) * w * d
            options.append({
                "rotated": rotated, "gap_m": gap,
                "unit_count": len(placed), "placements": placed,
                "area_efficiency": area_used / (W * D),
                "keepout_violations_named": sum(
                    1 for p in placed if overlaps(*p))})
    options.sort(key=lambda o: (-o["unit_count"],
                                -o["area_efficiency"], o["gap_m"]))
    return {"site_area_m2": W * D, "options_ranked": options,
            "best_unit_count": options[0]["unit_count"] if options else 0,
            "limits": "grade retangular original; Forma/OpenSite+ à "
                      "frente (terreno, vias, ambiente); conferir "
                      "zoneamento e ART com o profissional"}


# ---------------- cronograma: CPM + risco Monte Carlo
def schedule_risk(tasks, trials=2000, seed=30):
    """Caminho crítico determinístico + Monte Carlo triangular
    (otimista/provável/pessimista) com P50/P80 e índice de criticidade
    (conceito público ALICE/nPlan). Estimativa de planejamento, não
    promessa de prazo."""
    if not isinstance(tasks, list) or not tasks:
        raise ValueError("tasks: lista não vazia esperada")
    by_id = {}
    for t in tasks:
        tid = str(t["id"])
        o = _f(t.get("optimistic_days", t.get("days")), "optimistic")
        m = _f(t.get("most_likely_days", t.get("days")), "most_likely")
        p = _f(t.get("pessimistic_days", t.get("days")), "pessimistic")
        if not 0 <= o <= m <= p:
            raise ValueError(f"task {tid}: exige 0<=otimista<=provável"
                             "<=pessimista")
        by_id[tid] = {"deps": [str(d) for d in t.get("depends_on", [])],
                      "o": o, "m": m, "p": p}
    for tid, t in by_id.items():
        for d in t["deps"]:
            if d not in by_id:
                raise ValueError(f"task {tid}: dependência {d} ausente")
    order, state = [], {}

    def visit(tid, stack):
        if state.get(tid) == 2:
            return
        if state.get(tid) == 1:
            raise ValueError("ciclo de dependências: "
                             + "->".join(stack + [tid]))
        state[tid] = 1
        for d in by_id[tid]["deps"]:
            visit(d, stack + [tid])
        state[tid] = 2
        order.append(tid)

    for tid in by_id:
        visit(tid, [])

    def finish(durations):
        ef, crit = {}, {}
        for tid in order:
            start = max([ef[d] for d in by_id[tid]["deps"]], default=0.0)
            ef[tid] = start + durations[tid]
            crit[tid] = start
        total = max(ef.values())
        # caminho crítico: volta do fim pela dependência que manda
        path, cur = [], max(ef, key=ef.get)
        while True:
            path.append(cur)
            deps = by_id[cur]["deps"]
            if not deps:
                break
            cur = max(deps, key=lambda d: ef[d])
            if ef[cur] <= 0:
                break
        return total, list(reversed(path)), ef

    det_total, det_path, _ = finish(
        {tid: t["m"] for tid, t in by_id.items()})
    rng = random.Random(int(seed))
    totals, crit_count = [], {tid: 0 for tid in by_id}
    n = max(10, min(int(trials), 20000))
    for _ in range(n):
        dur = {tid: rng.triangular(t["o"], t["p"], t["m"])
               for tid, t in by_id.items()}
        total, path, _ = finish(dur)
        totals.append(total)
        for tid in path:
            crit_count[tid] += 1
    totals.sort()

    def pct(q):
        return totals[min(n - 1, int(q * n))]

    return {"deterministic_days": det_total,
            "critical_path_named": det_path,
            "monte_carlo_trials": n, "seed": int(seed),
            "p50_days": pct(0.50), "p80_days": pct(0.80),
            "p95_days": pct(0.95),
            "mean_days": sum(totals) / n,
            "criticality_index": {tid: crit_count[tid] / n
                                  for tid in order},
            "limits": "triangular declarado pelo usuário; ALICE/nPlan "
                      "à frente (histórico real); não é promessa de "
                      "prazo"}


# ---------------- quantitativo a partir de elementos
def quantity_takeoff(elements, waste_factor=0.0, unit_prices=None,
                     price_source=None):
    """Levanta quantitativos de elementos (bbox ou footprint×z) por tipo
    (conceito público Togal): contagem, área de projeção, volume.
    Preço só com fonte declarada (UF/data-base no chamador, ex. SINAPI
    por UF); sem fonte, preço é recusado nomeado, nunca inventado."""
    if not isinstance(elements, list) or not elements:
        raise ValueError("elements: lista não vazia esperada")
    waste = _f(waste_factor, "waste_factor")
    if not 0 <= waste <= 1:
        raise ValueError("waste_factor entre 0 e 1")
    by_type = {}
    for e in elements:
        if not isinstance(e, dict):
            raise ValueError("elements: objetos esperados")
        etype = str(e.get("type", "sem_tipo"))
        if e.get("bbox"):
            b = [_f(v, "bbox") for v in e["bbox"]]
            if len(b) != 6:
                raise ValueError("bbox: [x0,y0,z0,x1,y1,z1] esperado")
            dx, dy, dz = b[3] - b[0], b[4] - b[1], b[5] - b[2]
            if min(dx, dy, dz) < 0:
                raise ValueError("bbox invertida nomeada")
            area, vol = dx * dy, dx * dy * dz
        elif e.get("footprint") and e.get("z"):
            fp = [[_f(p[0], "footprint"), _f(p[1], "footprint")]
                  for p in e["footprint"]]
            area = abs(sum(fp[i][0] * fp[(i + 1) % len(fp)][1]
                           - fp[(i + 1) % len(fp)][0] * fp[i][1]
                           for i in range(len(fp)))) / 2.0
            vol = area * abs(_f(e["z"][1], "z") - _f(e["z"][0], "z"))
        else:
            raise ValueError(f"elemento {e.get('id', '?')}: bbox ou "
                             "footprint+z esperado")
        row = by_type.setdefault(etype, {"count": 0, "area_m2": 0.0,
                                         "volume_m3": 0.0})
        row["count"] += 1
        row["area_m2"] += area
        row["volume_m3"] += vol
    for row in by_type.values():
        row["volume_with_waste_m3"] = row["volume_m3"] * (1 + waste)
    result = {"by_type": by_type, "waste_factor": waste,
              "total_count": sum(r["count"] for r in by_type.values()),
              "total_volume_m3": sum(r["volume_m3"]
                                     for r in by_type.values()),
              "total_volume_with_waste_m3": sum(
                  r["volume_with_waste_m3"] for r in by_type.values()),
              "limits": "caixa/projeção declarada; Togal à frente "
                        "(leitura de prancha); conferir no projeto, "
                        "ART do profissional"}
    if unit_prices is not None:
        if not price_source:
            result["price_refused_named"] = (
                "preço sem fonte declarada recusado (declare fonte, "
                "UF e data-base; SINAPI sempre por UF)")
        else:
            total = 0.0
            for etype, row in by_type.items():
                price = unit_prices.get(etype)
                if price is None:
                    row["price_missing_named"] = True
                    continue
                row["unit_price_brl_per_m3"] = _f(price, "unit_prices")
                row["subtotal_brl"] = (row["volume_with_waste_m3"]
                                       * row["unit_price_brl_per_m3"])
                total += row["subtotal_brl"]
            result["price_source_declared"] = str(price_source)
            result["total_brl"] = total
    return result


# ---------------- manutenção preditiva por anomalia
def predictive_maintenance(series, threshold=None, window=10,
                           z_limit=3.0):
    """Sinaliza comportamento anormal antes da falha (conceito público
    Skywise/AVIATAR): z-score rolante, tendência linear e estimativa
    de dias até o limiar declarado. Alerta de triagem; decisão de
    manutenção é do responsável técnico, sem certificação."""
    vals = _vec(series, "series")
    if len(vals) < 5:
        raise ValueError("series: ao menos 5 pontos")
    w = max(3, min(int(window), len(vals)))
    base = vals[:w]
    mean = sum(base) / w
    var = sum((v - mean) ** 2 for v in base) / w
    sd = math.sqrt(var) or 1e-12
    anomalies = [{"index": i, "value": v, "z": (v - mean) / sd}
                 for i, v in enumerate(vals)
                 if abs((v - mean) / sd) >= _f(z_limit, "z_limit")]
    n = len(vals)
    sx, sy = sum(range(n)), sum(vals)
    sxx = sum(i * i for i in range(n))
    sxy = sum(i * v for i, v in enumerate(vals))
    slope = (n * sxy - sx * sy) / (n * sxx - sx * sx)
    intercept = (sy - slope * sx) / n
    result = {"points": n, "baseline_mean": mean, "baseline_sd": sd,
              "anomalies_named": anomalies,
              "anomaly_count": len(anomalies),
              "trend_per_step": slope, "intercept": intercept,
              "last_value": vals[-1],
              "limits": "estatística original sobre série declarada; "
                        "Skywise/Boeing/AVIATAR à frente (frota real); "
                        "alerta não certifica aeronavegabilidade"}
    if threshold is not None:
        thr = _f(threshold, "threshold")
        result["threshold_declared"] = thr
        if slope > 1e-12 and vals[-1] < thr:
            result["steps_to_threshold_estimate"] = (
                (thr - intercept) / slope - (n - 1))
        elif vals[-1] >= thr:
            result["steps_to_threshold_estimate"] = 0.0
            result["threshold_already_crossed_named"] = True
        else:
            result["steps_to_threshold_estimate"] = None
            result["no_crossing_on_current_trend_named"] = True
    return result


# ---------------- avanço de obra × plano (valor agregado)
def progress_vs_plan(planned_pct, observed_pct, budget_brl=None,
                     actual_cost_brl=None, planned_days=None,
                     elapsed_days=None):
    """Compara avanço observado com o plano (conceito público
    Buildots/OpenSpace): variação, SPI/CPI de valor agregado quando
    custo/orçamento declarados e previsão de término pelo SPI.
    Observação declarada pelo usuário; não lê imagem de obra aqui."""
    planned = _f(planned_pct, "planned_pct")
    observed = _f(observed_pct, "observed_pct")
    if not (0 <= planned <= 100 and 0 <= observed <= 100):
        raise ValueError("percentuais entre 0 e 100")
    result = {"planned_pct": planned, "observed_pct": observed,
              "variance_pp": observed - planned,
              "behind_plan_named": observed < planned,
              "limits": "percentuais declarados; Buildots/OpenSpace à "
                        "frente (captura 360°/visão); conferir em "
                        "campo, ART do profissional"}
    if budget_brl is not None:
        budget = _f(budget_brl, "budget_brl")
        pv, ev = budget * planned / 100.0, budget * observed / 100.0
        result.update({"planned_value_brl": pv,
                       "earned_value_brl": ev,
                       "schedule_variance_brl": ev - pv,
                       "spi": (ev / pv) if pv else None})
        if actual_cost_brl is not None:
            ac = _f(actual_cost_brl, "actual_cost_brl")
            result.update({"actual_cost_brl": ac,
                           "cost_variance_brl": ev - ac,
                           "cpi": (ev / ac) if ac else None})
    if planned_days is not None and result.get("spi"):
        result["forecast_total_days_by_spi"] = (
            _f(planned_days, "planned_days") / result["spi"])
    if planned_days is not None and elapsed_days is not None:
        result["elapsed_days"] = _f(elapsed_days, "elapsed_days")
    return result
