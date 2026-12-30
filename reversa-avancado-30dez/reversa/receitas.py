"""DY-1/FU-3/TD-1/ED-1/ED-2/ME-2/CT-5 — receitas visuais como DAG próprio,
variantes com restrição, dossiê vivo, trilho maker/estudante, multidão
leve e regras do projeto versionadas (auditáveis, não caixa-preta)."""


def run_recipe(nodes, inputs):
    """DY-1: nós {id, op, args:[ids ou literais]}; ops próprias da casa."""
    ops = {"soma": lambda a, b: a + b, "produto": lambda a, b: a * b,
           "area_retangulo": lambda a, b: a * b,
           "custo": lambda qtd, preco: qtd * preco,
           "maximo": lambda a, b: max(a, b)}
    values = dict(inputs)
    pending = list(nodes)
    while pending:
        progressed = False
        for node in list(pending):
            deps = [a for a in node["args"] if isinstance(a, str)]
            if all(d in values for d in deps):
                if node["op"] not in ops:
                    raise ValueError(f"operação desconhecida: {node['op']}")
                args = [values[a] if isinstance(a, str) else a for a in node["args"]]
                values[node["id"]] = ops[node["op"]](*args)
                pending.remove(node); progressed = True
        if not progressed:
            raise ValueError("receita com ciclo ou entrada faltante")
    return values


def generate_variants(options, constraints):
    """FU-3: variantes = produto cartesiano filtrado por restrições nomeadas.
    options: {param:[valores]}; constraints: [(nome, fn(dict)->bool)]."""
    keys = list(options)
    combos = [{}]
    for k in keys:
        combos = [{**c, k: v} for c in combos for v in options[k]]
    kept, rejected = [], []
    for c in combos:
        failed = [name for name, fn in constraints if not fn(c)]
        (rejected if failed else kept).append({**c, "failed": failed} if failed else c)
    return {"kept": kept, "rejected": rejected,
            "note": "exploração com restrição declarada; ótimo não é prometido"}


def living_dossier(asset_id, manuals, maintenance):
    """TD-1: ativo + manuais + manutenção (gêmeo documental, sem IoT)."""
    return {"asset_id": asset_id, "manuals": list(manuals),
            "maintenance": sorted(maintenance, key=lambda m: m["due"]),
            "next_due": min((m["due"] for m in maintenance), default=None),
            "note": "dossiê vivo documental; sensores/IoT fora do protótipo"}


def maker_track():
    """ED-1/ED-2: trilho sketch -> modelo -> impressão + licença estudante."""
    return {"track": ["esboço 2D", "modelo paramétrico", "planificação/impressão",
                      "conferência com trena"],
            "student_license": {"price_brl": 0, "scope": "aprendizado, sem uso comercial",
                                "note": "modelo comercial a decidir; nada lançado"}}


def crowd_step(agents, goal, speed=1.0, separation=0.6):
    """ME-2: passo de multidão leve (seek + separação) p/ jogos/cidade."""
    out = []
    for i, a in enumerate(agents):
        dx, dy = goal[0] - a[0], goal[1] - a[1]
        dist = (dx * dx + dy * dy) ** 0.5 or 1.0
        vx, vy = dx / dist * speed, dy / dist * speed
        for j, b in enumerate(agents):
            if i == j:
                continue
            d = ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5
            if 0 < d < separation:
                vx += (a[0] - b[0]) / d * (separation - d)
                vy += (a[1] - b[1]) / d * (separation - d)
        out.append((round(a[0] + vx, 4), round(a[1] + vy, 4)))
    return out


def project_rules(rules, version):
    """CT-5: regras paramétricas do projeto, versionadas e legíveis."""
    for r in rules:
        if not r.get("name") or not r.get("expression"):
            raise ValueError("regra exige nome e expressão legível")
    return {"version": version, "rules": list(rules),
            "note": "regra auditável do projeto; IA especialista só após gate"}
