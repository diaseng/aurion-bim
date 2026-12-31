"""RB-1/CF-1/SW-6 — benchmarks públicos analíticos + convergência.
Viga biapoiada (solução fechada x elementos finitos 1D próprios) e placa
plana laminar (Blasius, correlação clássica de livro-texto). Resultado sai
com malha/hipótese; solver validado/certificado NÃO é isto — lacuna nomeada."""
import math


def beam_analytic(load_n, length_m, e_pa, i_m4):
    """Viga biapoiada, carga concentrada central: flecha PL^3/(48EI)."""
    return {"deflection_m": load_n * length_m ** 3 / (48 * e_pa * i_m4),
            "max_moment_nm": load_n * length_m / 4,
            "method": "solução fechada clássica"}


def beam_fe(load_n, length_m, e_pa, i_m4, n_elements):
    """FE 1D Euler-Bernoulli próprio (matriz de rigidez clássica), carga central.
    Resolve por eliminação gaussiana densa — protótipo de convergência."""
    if n_elements % 2:
        raise ValueError("n_elements par p/ carga no nó central")
    n_nodes = n_elements + 1
    ndof = 2 * n_nodes
    le = length_m / n_elements
    k = [[0.0] * ndof for _ in range(ndof)]
    c = e_pa * i_m4 / le ** 3
    ke = [[12, 6 * le, -12, 6 * le], [6 * le, 4 * le ** 2, -6 * le, 2 * le ** 2],
          [-12, -6 * le, 12, -6 * le], [6 * le, 2 * le ** 2, -6 * le, 4 * le ** 2]]
    for e in range(n_elements):
        dofs = [2 * e, 2 * e + 1, 2 * e + 2, 2 * e + 3]
        for a in range(4):
            for b in range(4):
                k[dofs[a]][dofs[b]] += c * ke[a][b]
    f = [0.0] * ndof
    f[2 * (n_elements // 2)] = -load_n
    fixed = {0, 2 * n_elements}
    free = [i for i in range(ndof) if i not in fixed]
    # eliminação gaussiana no sistema reduzido
    m = len(free)
    a_mat = [[k[free[i]][free[j]] for j in range(m)] + [f[free[i]]] for i in range(m)]
    for col in range(m):
        piv = max(range(col, m), key=lambda r: abs(a_mat[r][col]))
        a_mat[col], a_mat[piv] = a_mat[piv], a_mat[col]
        for r in range(m):
            if r != col and a_mat[col][col] != 0:
                factor = a_mat[r][col] / a_mat[col][col]
                for cc in range(col, m + 1):
                    a_mat[r][cc] -= factor * a_mat[col][cc]
    u = [0.0] * ndof
    for i, dof in enumerate(free):
        u[dof] = a_mat[i][m] / a_mat[i][i]
    return {"deflection_m": abs(u[2 * (n_elements // 2)]),
            "n_elements": n_elements, "method": "FE 1D Euler-Bernoulli próprio"}


def beam_convergence(load_n, length_m, e_pa, i_m4, meshes=(2, 4, 8, 16)):
    exact = beam_analytic(load_n, length_m, e_pa, i_m4)["deflection_m"]
    rows = []
    for n in meshes:
        got = beam_fe(load_n, length_m, e_pa, i_m4, n)["deflection_m"]
        rows.append({"n_elements": n, "deflection_m": got,
                     "rel_error": abs(got - exact) / exact})
    return {"exact_m": exact, "rows": rows,
            "note": "benchmark de convergência; não é solver de projeto"}


def flat_plate_blasius(reynolds):
    """CF-1: Cf laminar placa plana = 1.328/sqrt(Re) (válido Re<5e5)."""
    if reynolds <= 0:
        raise ValueError("Re positivo")
    return {"cf": 1.328 / math.sqrt(reynolds), "reynolds": reynolds,
            "valid": reynolds < 5e5,
            "note": "correlação clássica; fora da faixa, marcar inválido"}


def simulation_ladder():
    """SW-6: escada honesta de simulação rotulada."""
    return [
        {"level": 1, "name": "analítico/indicativo", "claim": "ordem de grandeza"},
        {"level": 2, "name": "numérico com benchmark público", "claim": "erro medido no caso"},
        {"level": 3, "name": "numérico convergido no projeto", "claim": "malha/hipótese reportadas"},
        {"level": 4, "name": "validado por ensaio/RT", "claim": "veredito é do profissional/autoridade"},
    ]


def column_buckling(e_pa, i_m4, length_m, k_factor=1.0):
    """Euler clássico Pcr = pi^2 EI/(KL)^2 — benchmark, não dimensionamento."""
    return {"p_cr_n": math.pi**2 * e_pa * i_m4 / (k_factor*length_m)**2,
            "method": "Euler (livro-texto)", "note": "imperfeição/norma = RT"}

def shaft_torsion(torque_nm, length_m, g_pa, j_m4):
    return {"angle_rad": torque_nm*length_m/(g_pa*j_m4), "method": "torção clássica"}

def convergence_order(rows):
    """Ordem observada a partir de erros em malhas dobradas."""
    errs = [r["rel_error"] for r in rows if r["rel_error"] > 0]
    if len(errs) < 2:
        return {"order": None, "note": "erro nulo/insuficiente (FE exato no caso)"}
    orders = [math.log(errs[i]/errs[i+1], 2) for i in range(len(errs)-1)]
    return {"order": round(sum(orders)/len(orders), 3), "orders": [round(o,3) for o in orders]}
