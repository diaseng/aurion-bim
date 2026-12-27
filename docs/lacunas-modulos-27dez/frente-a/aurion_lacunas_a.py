"""
Aurion BIM — Frente A (Vulcano / Jupiter / Netuno), sprint 27/12/2026.

Kernel Python (somente stdlib) atrás da tela congelada. Nenhuma UI aqui.

Regras da casa aplicadas em todo o módulo:
- Software é ferramenta; veredito é do profissional habilitado (RT).
  Todo resultado carrega selo com RT vazio e estado de anteprojeto.
- Número normativo sem fonte não entra: tabelas (ampacidade, UHC,
  SPDA, IDF, sondagem, combinações, limites) são PREMISSA DECLARADA
  de entrada. Sem a premissa, recusa nomeada (fail-closed), nunca
  valor inventado e nunca clamp silencioso.
- IDs/GUIDs estáveis e determinísticos (uuid5 sobre o conteúdo).
- Sem relógio, sem aleatoriedade: mesma entrada -> mesma saída.

Métodos (fontes públicas pesquisadas em 27/12/2026, ver LACUNAS-A.md):
- Pórtico espacial: rigidez direta, barra 12x12 Euler-Bernoulli
  (axial + torção de St. Venant + flexão nos dois planos), K q = P.
- Grelha: analogia de grelha (laje = malha de barras ortogonais;
  razão J/I é premissa de entrada).
- ELU flexão simples: bloco retangular equivalente (0,8x; 0,85 fcd),
  coeficientes e limite x/d como premissas de entrada.
- Queda de tensão: dV = k*rho*L*I/S (k=2 mono/bifásico, sqrt(3)
  trifásico); rho, limite e tensão são premissas de entrada.
- Proteção: Ib <= In <= Iz, com Iz vindo de tabela de entrada.
- Hidráulica: Hazen-Williams (C de entrada), Q = k*sqrt(soma pesos)
  (k e pesos de entrada), pressão residual trecho a trecho.
- Pluvial: Q = I*A/60 (L/min), I pela equação IDF de entrada.
- SPDA: geometria da esfera rolante/malha/descidas a partir de
  parâmetros de entrada (nível/classe é decisão do RT).
"""
from __future__ import annotations

import hashlib
import math
import uuid
from xml.sax.saxutils import escape

__all__ = [
    "Recusa", "selo", "guid_estavel",
    # Vulcano
    "analisar_portico_3d", "modelo_kitnet_vulcano", "grelha_laje",
    "aplicar_combinacoes", "verificar_elu_flexao", "verificar_els_flecha_viga",
    "detalhar_armadura", "prancha_vulcano_svg",
    "solicitar_sistema_estrutural", "circuito_fundacao",
    # Jupiter
    "rede_unidade_jupiter", "secao_por_queda_tensao",
    "dimensionar_protecao_ampacidade", "demanda_predio_jupiter",
    "diagrama_unifilar", "diagrama_multifilar", "circuito_spda",
    "circuito_fotovoltaico", "quantitativo_cabeamento",
    # Netuno
    "vazao_por_pesos", "perda_carga_hazen_williams", "analisar_rede_netuno",
    "rede_kitnet_netuno", "reserva_agua", "area_contribuicao_pluvial",
    "vazao_pluvial", "dimensionar_esgoto_uhc", "energia_agua_quente",
    "quantitativo_netuno", "isometrico_netuno_svg",
]

SELO = {
    "ferramenta": "Aurion BIM — kernel Frente A (Vulcano/Jupiter/Netuno)",
    "estado": "anteprojeto — RT 0/21",
    "rt": "",
    "aviso": ("Ferramenta de cálculo rastreável. Veredito, assinatura e "
              "responsabilidade técnica são do profissional habilitado (RT)."),
}


def selo() -> dict:
    return dict(SELO)


def guid_estavel(prefixo: str, *partes) -> str:
    chave = prefixo + "|" + "|".join(str(p) for p in partes)
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "aurion-frente-a:" + chave))


class Recusa(Exception):
    """Recusa nomeada, sem clamp: código, motivo e o que destrava."""

    def __init__(self, codigo: str, motivo: str, destrave: str):
        super().__init__(f"{codigo}: {motivo} | destrave: {destrave}")
        self.codigo = codigo
        self.motivo = motivo
        self.destrave = destrave

    def como_dict(self) -> dict:
        return {"recusa": self.codigo, "motivo": self.motivo,
                "destrave": self.destrave, "selo": selo()}


def _exigir(premissas: dict, chaves, codigo: str, destrave: str) -> None:
    if not isinstance(premissas, dict):
        raise Recusa(codigo, "premissas ausentes (não é um mapa de entradas)", destrave)
    faltam = [c for c in chaves if premissas.get(c) is None]
    if faltam:
        raise Recusa(codigo, "premissa declarada ausente: " + ", ".join(faltam), destrave)


def _positivo(valor, nome: str, codigo: str = "ENTRADA_INVALIDA") -> float:
    v = float(valor)
    if not math.isfinite(v) or v <= 0:
        raise Recusa(codigo, f"{nome} deve ser > 0 (recebido: {valor!r}); sem clamp",
                     f"informar {nome} positivo e rastreável")
    return v


def _nao_negativo(valor, nome: str, codigo: str = "ENTRADA_INVALIDA") -> float:
    v = float(valor)
    if not math.isfinite(v) or v < 0:
        raise Recusa(codigo, f"{nome} deve ser >= 0 (recebido: {valor!r}); sem clamp",
                     f"informar {nome} >= 0 e rastreável")
    return v


# ----------------------------------------------------------------------------
# Álgebra linear densa (stdlib) — eliminação gaussiana com pivô parcial
# ----------------------------------------------------------------------------
def _resolver(A, b):
    n = len(b)
    M = [list(A[i]) + [b[i]] for i in range(n)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(M[r][col]))
        if abs(M[piv][col]) < 1e-12:
            raise Recusa("MECANISMO_OU_SINGULAR",
                         "matriz de rigidez singular nos graus livres "
                         f"(coluna {col}); estrutura é mecanismo ou apoio insuficiente",
                         "revisar apoios/vínculos do modelo; nada foi regularizado")
        M[col], M[piv] = M[piv], M[col]
        d = M[col][col]
        for r in range(n):
            if r != col and M[r][col] != 0.0:
                f = M[r][col] / d
                for c in range(col, n + 1):
                    M[r][c] -= f * M[col][c]
    return [M[i][n] / M[i][i] for i in range(n)]


def _matvec(A, x):
    return [sum(A[i][j] * x[j] for j in range(len(x))) for i in range(len(A))]


# ============================================================================
# VULCANO — pórtico espacial 3D linear elástico (rigidez direta)
# Unidades: m, kN, kN·m. E/G em kN/m², A em m², I/J em m⁴.
# ============================================================================
def _rigidez_local_barra(L, E, G, A, Iy, Iz, J):
    k = [[0.0] * 12 for _ in range(12)]
    ea, gj = E * A / L, G * J / L
    k[0][0] = k[6][6] = ea
    k[0][6] = k[6][0] = -ea
    k[3][3] = k[9][9] = gj
    k[3][9] = k[9][3] = -gj
    # flexão no plano local x-y (desloc. uy, rotação rz), inércia Iz
    c = E * Iz / L ** 3
    idx = [1, 5, 7, 11]
    m = [[12, 6 * L, -12, 6 * L], [6 * L, 4 * L * L, -6 * L, 2 * L * L],
         [-12, -6 * L, 12, -6 * L], [6 * L, 2 * L * L, -6 * L, 4 * L * L]]
    for a in range(4):
        for b in range(4):
            k[idx[a]][idx[b]] += c * m[a][b]
    # flexão no plano local x-z (desloc. uz, rotação ry), inércia Iy
    c = E * Iy / L ** 3
    idx = [2, 4, 8, 10]
    m = [[12, -6 * L, -12, -6 * L], [-6 * L, 4 * L * L, 6 * L, 2 * L * L],
         [-12, 6 * L, 12, 6 * L], [-6 * L, 2 * L * L, 6 * L, 4 * L * L]]
    for a in range(4):
        for b in range(4):
            k[idx[a]][idx[b]] += c * m[a][b]
    return k


def _eixos_locais(pi, pj):
    ex = [pj[i] - pi[i] for i in range(3)]
    L = math.sqrt(sum(v * v for v in ex))
    if L <= 0:
        raise Recusa("BARRA_SEM_COMPRIMENTO", "nós inicial e final coincidem",
                     "corrigir a geometria da barra")
    ex = [v / L for v in ex]
    ref = [0.0, 0.0, 1.0] if abs(ex[2]) < 0.9 else [0.0, 1.0, 0.0]
    ez = [ex[1] * ref[2] - ex[2] * ref[1],
          ex[2] * ref[0] - ex[0] * ref[2],
          ex[0] * ref[1] - ex[1] * ref[0]]
    n = math.sqrt(sum(v * v for v in ez))
    ez = [v / n for v in ez]
    ey = [ez[1] * ex[2] - ez[2] * ex[1],
          ez[2] * ex[0] - ez[0] * ex[2],
          ez[0] * ex[1] - ez[1] * ex[0]]
    return L, [ex, ey, ez]  # linhas: global -> local


def analisar_portico_3d(nos, barras, cargas_nodais, apoios, cargas_distribuidas=None):
    """Análise global linear elástica de 1ª ordem.

    nos: [{id,x,y,z}]; barras: [{id,no_i,no_j,E,G,A,Iy,Iz,J}];
    cargas_nodais: {no_id:[Fx,Fy,Fz,Mx,My,Mz]};
    apoios: {no_id:[bool x6]} (True = grau restringido);
    cargas_distribuidas: {barra_id:[qx,qy,qz]} uniformes nos eixos
    LOCAIS da barra (força/comprimento), via cargas nodais equivalentes
    integrais das funções de forma de Hermite.
    Não-linearidade física/geométrica NÃO é simulada aqui (ver
    solicitar_sistema_estrutural / LACUNAS-A.md — pendência nomeada).
    """
    ids = [n["id"] for n in nos]
    if len(set(ids)) != len(ids):
        raise Recusa("NO_DUPLICADO", "ids de nós repetidos", "ids únicos por nó")
    pos = {n["id"]: i for i, n in enumerate(nos)}
    xyz = {n["id"]: [float(n["x"]), float(n["y"]), float(n["z"])] for n in nos}
    ndof = 6 * len(nos)
    K = [[0.0] * ndof for _ in range(ndof)]
    P = [0.0] * ndof
    for nid, carga in (cargas_nodais or {}).items():
        if nid not in pos:
            raise Recusa("CARGA_SEM_NO", f"carga no nó inexistente {nid!r}",
                         "referenciar nó existente")
        if len(carga) != 6:
            raise Recusa("CARGA_INVALIDA", "carga nodal exige 6 componentes",
                         "[Fx,Fy,Fz,Mx,My,Mz]")
        for i in range(6):
            P[6 * pos[nid] + i] += float(carga[i])
    elementos = []
    for barra in barras:
        _exigir(barra, ["id", "no_i", "no_j", "E", "G", "A", "Iy", "Iz", "J"],
                "BARRA_SEM_PREMISSA",
                "E,G,A,Iy,Iz,J declarados por barra (sem seção inventada)")
        if barra["no_i"] not in pos or barra["no_j"] not in pos:
            raise Recusa("BARRA_SEM_NO", f"barra {barra['id']!r} referencia nó inexistente",
                         "referenciar nós existentes")
        L, R = _eixos_locais(xyz[barra["no_i"]], xyz[barra["no_j"]])
        k = _rigidez_local_barra(
            L, _positivo(barra["E"], "E"), _positivo(barra["G"], "G"),
            _positivo(barra["A"], "A"), _positivo(barra["Iy"], "Iy"),
            _positivo(barra["Iz"], "Iz"), _positivo(barra["J"], "J"))
        # T (12x12 bloco-diagonal de R); K_global = T^T k T
        T = [[0.0] * 12 for _ in range(12)]
        for bloco in range(4):
            for a in range(3):
                for b in range(3):
                    T[3 * bloco + a][3 * bloco + b] = R[a][b]
        kT = [[sum(k[i][m] * T[m][j] for m in range(12)) for j in range(12)]
              for i in range(12)]
        kg = [[sum(T[m][i] * kT[m][j] for m in range(12)) for j in range(12)]
              for i in range(12)]
        dofs = ([6 * pos[barra["no_i"]] + i for i in range(6)] +
                [6 * pos[barra["no_j"]] + i for i in range(6)])
        for a in range(12):
            for b in range(12):
                K[dofs[a]][dofs[b]] += kg[a][b]
        peq_local = [0.0] * 12
        q_dist = (cargas_distribuidas or {}).get(barra["id"])
        if q_dist is not None:
            if len(q_dist) != 3:
                raise Recusa("CARGA_DISTRIBUIDA_INVALIDA",
                             "carga distribuída exige [qx,qy,qz] locais",
                             "componentes nos eixos locais da barra")
            qx, qy, qz = (float(q_dist[0]), float(q_dist[1]), float(q_dist[2]))
            peq_local[0] = peq_local[6] = qx * L / 2
            # plano x-y (uy, rz): integral N^T qy dx
            peq_local[1] = qy * L / 2; peq_local[5] = qy * L * L / 12
            peq_local[7] = qy * L / 2; peq_local[11] = -qy * L * L / 12
            # plano x-z (uz, ry): ry = -d(uz)/dx nas funções de forma
            peq_local[2] = qz * L / 2; peq_local[4] = -qz * L * L / 12
            peq_local[8] = qz * L / 2; peq_local[10] = qz * L * L / 12
            # P_global += T^T peq_local
            for bloco in range(4):
                local = peq_local[3 * bloco:3 * bloco + 3]
                glob = [sum(R[a][b] * local[a] for a in range(3)) for b in range(3)]
                for i in range(3):
                    P[dofs[3 * bloco + i]] += glob[i]
        elementos.append({"barra": barra, "L_m": L, "R": R, "k_local": k,
                          "dofs": dofs, "peq_local": peq_local})
    restringido = [False] * ndof
    for nid, mascara in (apoios or {}).items():
        if nid not in pos or len(mascara) != 6:
            raise Recusa("APOIO_INVALIDO", f"apoio inválido no nó {nid!r}",
                         "máscara de 6 booleanos em nó existente")
        for i in range(6):
            restringido[6 * pos[nid] + i] = bool(mascara[i])
    livres = [i for i in range(ndof) if not restringido[i]]
    if not livres:
        raise Recusa("SEM_GRAU_LIVRE", "todos os graus restringidos",
                     "revisar apoios")
    Kff = [[K[i][j] for j in livres] for i in livres]
    uf = _resolver(Kff, [P[i] for i in livres])
    u = [0.0] * ndof
    for i, valor in zip(livres, uf):
        u[i] = valor
    Ku = _matvec(K, u)
    reacoes, deslocamentos = {}, {}
    for nid in ids:
        base = 6 * pos[nid]
        deslocamentos[nid] = u[base:base + 6]
        if any(restringido[base:base + 6]):
            reacoes[nid] = [Ku[base + i] - P[base + i] if restringido[base + i] else 0.0
                            for i in range(6)]
    esforcos = {}
    for el in elementos:
        ue = [u[d] for d in el["dofs"]]
        # u_local = T u_global (blocos de R)
        ul = []
        for bloco in range(4):
            g = ue[3 * bloco:3 * bloco + 3]
            ul += [sum(el["R"][a][b] * g[b] for b in range(3)) for a in range(3)]
        f = [a - b for a, b in zip(_matvec(el["k_local"], ul), el["peq_local"])]
        esforcos[el["barra"]["id"]] = {
            "guid": guid_estavel("vulcano-barra", el["barra"]["id"]),
            "comprimento_m": el["L_m"],
            "extremidade_i": {"N_kN": f[0], "Vy_kN": f[1], "Vz_kN": f[2],
                              "T_kNm": f[3], "My_kNm": f[4], "Mz_kNm": f[5]},
            "extremidade_j": {"N_kN": f[6], "Vy_kN": f[7], "Vz_kN": f[8],
                              "T_kNm": f[9], "My_kNm": f[10], "Mz_kNm": f[11]},
        }
    # resíduo de equilíbrio global (forças e momentos sobre a origem)
    res_f = [0.0, 0.0, 0.0]
    res_m = [0.0, 0.0, 0.0]
    for nid in ids:
        base = 6 * pos[nid]
        forca = [P[base + i] + reacoes.get(nid, [0] * 6)[i] for i in range(3)]
        momento = [P[base + 3 + i] + reacoes.get(nid, [0] * 6)[3 + i] for i in range(3)]
        r = xyz[nid]
        cruz = [r[1] * forca[2] - r[2] * forca[1],
                r[2] * forca[0] - r[0] * forca[2],
                r[0] * forca[1] - r[1] * forca[0]]
        for i in range(3):
            res_f[i] += forca[i]
            res_m[i] += momento[i] + cruz[i]
    return {
        "selo": selo(), "metodo": "rigidez direta 3D linear elástica (1ª ordem)",
        "deslocamentos": deslocamentos, "reacoes": reacoes,
        "esforcos_barras": esforcos,
        "residuo_equilibrio": {"forcas_kN": res_f, "momentos_kNm": res_m},
    }


def aplicar_combinacoes(acoes: dict, combinacoes: list) -> dict:
    """Combinações são ENTRADA declarada (coeficientes do RT/norma citada
    por ele). Ação sem coeficiente na combinação = recusa, não zero."""
    if not combinacoes:
        raise Recusa("SEM_COMBINACOES",
                     "nenhuma combinação de ações declarada",
                     "RT declara combinações e coeficientes (ELU/ELS)")
    saida = {}
    for comb in combinacoes:
        _exigir(comb, ["nome", "coeficientes"], "COMBINACAO_INVALIDA",
                "combinação com nome e coeficientes por ação")
        coef = comb["coeficientes"]
        faltam = [a for a in acoes if a not in coef]
        if faltam:
            raise Recusa("COMBINACAO_INCOMPLETA",
                         f"combinação {comb['nome']!r} sem coeficiente para: "
                         + ", ".join(faltam),
                         "declarar coeficiente de cada ação (inclusive 0, se for o caso)")
        saida[comb["nome"]] = sum(float(coef[a]) * float(v) for a, v in acoes.items())
    return saida


def modelo_kitnet_vulcano(premissas: dict) -> dict:
    """Pórtico do kitnet 12x25: 15 pilares em malha 4,50 x 3,75 m
    (3 x 5 pilares; projeção 9,00 x 15,00 m dentro do lote 12 x 25).
    Cargas de laje viram cargas nodais por área de influência declarada.
    Todas as grandezas físicas são premissas de entrada."""
    _exigir(premissas,
            ["pavimentos", "pe_direito_m", "E_kN_m2", "G_kN_m2",
             "pilar_b_m", "pilar_h_m", "pilar_J_m4",
             "viga_b_m", "viga_h_m", "viga_J_m4",
             "q_G_kN_m2", "q_Q_kN_m2", "fracao_laje_para_vigas_x",
             "vento_total_x_kN_por_pavimento",
             "combinacoes"],
            "VULCANO_SEM_PREMISSAS",
            "declarar geometria/material/cargas/combinações do anteprojeto")
    pav = int(premissas["pavimentos"])
    if pav < 1:
        raise Recusa("ENTRADA_INVALIDA", "pavimentos deve ser >= 1", "informar pavimentos")
    pd = _positivo(premissas["pe_direito_m"], "pe_direito_m")
    xs = [0.0, 4.50, 9.00]                 # malha 4,50 m (2 vãos)
    ys = [0.0, 3.75, 7.50, 11.25, 15.00]   # malha 3,75 m (4 vãos) -> 15 pilares
    nos, barras = [], []
    def nid(nivel, ix, iy):
        return f"N{nivel}-{ix}-{iy}"
    for nivel in range(pav + 1):
        for ix, x in enumerate(xs):
            for iy, y in enumerate(ys):
                nos.append({"id": nid(nivel, ix, iy), "x": x, "y": y, "z": nivel * pd})
    E, G = premissas["E_kN_m2"], premissas["G_kN_m2"]
    pb, ph = premissas["pilar_b_m"], premissas["pilar_h_m"]
    vb, vh = premissas["viga_b_m"], premissas["viga_h_m"]
    sec_pilar = {"E": E, "G": G, "A": pb * ph,
                 "Iy": ph * pb ** 3 / 12, "Iz": pb * ph ** 3 / 12,
                 "J": premissas["pilar_J_m4"]}
    sec_viga = {"E": E, "G": G, "A": vb * vh,
                "Iy": vh * vb ** 3 / 12, "Iz": vb * vh ** 3 / 12,
                "J": premissas["viga_J_m4"]}
    for nivel in range(pav):
        for ix in range(len(xs)):
            for iy in range(len(ys)):
                barras.append({"id": f"P{nivel}-{ix}-{iy}", "no_i": nid(nivel, ix, iy),
                               "no_j": nid(nivel + 1, ix, iy), **sec_pilar})
    for nivel in range(1, pav + 1):
        for iy in range(len(ys)):
            for ix in range(len(xs) - 1):
                barras.append({"id": f"VX{nivel}-{ix}-{iy}", "no_i": nid(nivel, ix, iy),
                               "no_j": nid(nivel, ix + 1, iy), **sec_viga})
        for ix in range(len(xs)):
            for iy in range(len(ys) - 1):
                barras.append({"id": f"VY{nivel}-{ix}-{iy}", "no_i": nid(nivel, ix, iy),
                               "no_j": nid(nivel, ix, iy + 1), **sec_viga})
    # áreas de influência (tributárias) da malha
    def largura_trib(coord, i):
        esq = (coord[i] - coord[i - 1]) / 2 if i > 0 else 0.0
        dir_ = (coord[i + 1] - coord[i]) / 2 if i < len(coord) - 1 else 0.0
        return esq + dir_
    fracao_x = float(premissas["fracao_laje_para_vigas_x"])
    if not (0 <= fracao_x <= 1):
        raise Recusa("ENTRADA_INVALIDA",
                     f"fracao_laje_para_vigas_x fora de [0,1]: {fracao_x}; sem clamp",
                     "fração declarada da laje para as vigas em x (resto em y)")
    # Laje -> vigas como carga distribuída (eixo local ey é vertical nas
    # vigas horizontais): vigas x recebem fracao_x, vigas y o restante,
    # cada uma pela largura tributária. Vento segue nodal declarado.
    acoes_nodais = {"G": {}, "Q": {}, "V": {}}
    acoes_distribuidas = {"G": {}, "Q": {}, "V": {}}
    for nivel in range(1, pav + 1):
        for iy in range(len(ys)):
            for ix in range(len(xs) - 1):
                bid = f"VX{nivel}-{ix}-{iy}"
                largura = largura_trib(ys, iy)
                acoes_distribuidas["G"][bid] = [0, -premissas["q_G_kN_m2"] * largura * fracao_x, 0]
                acoes_distribuidas["Q"][bid] = [0, -premissas["q_Q_kN_m2"] * largura * fracao_x, 0]
        for ix in range(len(xs)):
            for iy in range(len(ys) - 1):
                bid = f"VY{nivel}-{ix}-{iy}"
                largura = largura_trib(xs, ix)
                acoes_distribuidas["G"][bid] = [0, -premissas["q_G_kN_m2"] * largura * (1 - fracao_x), 0]
                acoes_distribuidas["Q"][bid] = [0, -premissas["q_Q_kN_m2"] * largura * (1 - fracao_x), 0]
        for ix in range(len(xs)):
            for iy in range(len(ys)):
                fx = premissas["vento_total_x_kN_por_pavimento"] / (len(xs) * len(ys))
                acoes_nodais["V"][nid(nivel, ix, iy)] = [fx, 0, 0, 0, 0, 0]
    apoios = {nid(0, ix, iy): [True] * 6
              for ix in range(len(xs)) for iy in range(len(ys))}
    resultados = {}
    for comb in premissas["combinacoes"]:
        _exigir(comb, ["nome", "coeficientes"], "COMBINACAO_INVALIDA",
                "combinação com nome e coeficientes G/Q/V")
        faltam = [a for a in acoes_nodais if a not in comb["coeficientes"]]
        if faltam:
            raise Recusa("COMBINACAO_INCOMPLETA",
                         f"combinação {comb['nome']!r} sem coeficiente para: "
                         + ", ".join(faltam),
                         "declarar coeficientes G, Q e V (inclusive 0)")
        cargas = {}
        for acao, por_no in acoes_nodais.items():
            c = float(comb["coeficientes"][acao])
            for no_id, vetor in por_no.items():
                atual = cargas.setdefault(no_id, [0.0] * 6)
                for i in range(6):
                    atual[i] += c * vetor[i]
        distribuidas = {}
        for acao, por_barra in acoes_distribuidas.items():
            c = float(comb["coeficientes"][acao])
            for bid, vetor in por_barra.items():
                atual = distribuidas.setdefault(bid, [0.0] * 3)
                for i in range(3):
                    atual[i] += c * vetor[i]
        analise = analisar_portico_3d(nos, barras, cargas, apoios, distribuidas)
        pilares = {bid: e for bid, e in analise["esforcos_barras"].items()
                   if bid.startswith("P")}
        vigas = {bid: e for bid, e in analise["esforcos_barras"].items()
                 if bid.startswith("V")}
        resultados[comb["nome"]] = {
            "analise": analise,
            "soma_reacoes_z_kN": sum(r[2] for r in analise["reacoes"].values()),
            "N_pilar_max_kN": max(abs(e["extremidade_i"]["N_kN"]) for e in pilares.values()),
            "M_viga_max_kNm": max(max(abs(e["extremidade_i"]["Mz_kNm"]),
                                      abs(e["extremidade_j"]["Mz_kNm"]))
                                  for e in vigas.values()),
            "deslocamento_max_m": max(
                math.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2)
                for d in analise["deslocamentos"].values()),
        }
    return {
        "selo": selo(),
        "guid": guid_estavel("vulcano-kitnet", pav, pd, premissas["q_G_kN_m2"],
                             premissas["q_Q_kN_m2"]),
        "geometria": {"lote_m": [12.0, 25.0], "malha_m": [4.50, 3.75],
                      "pilares": 15, "projecao_m": [9.00, 15.00],
                      "pavimentos": pav, "pe_direito_m": pd,
                      "nos": len(nos), "barras": len(barras)},
        "nos": nos, "barras": barras, "premissas": premissas,
        "resultados_por_combinacao": resultados,
        "ausencias_declaradas": [
            "não-linearidade física/geométrica (MEF não-linear): pendente nomeada",
            "fundação: tipo não escolhido sem sondagem (circuito pronto)",
            "protendido/pré-moldado/metálico/alvenaria estrutural: recusa sem premissa/RT",
        ],
    }


def grelha_laje(premissas: dict) -> dict:
    """Analogia de grelha simplificada: laje retangular apoiada nos bordos
    (uz restringido no contorno), malha de barras ortogonais."""
    _exigir(premissas, ["lx_m", "ly_m", "espessura_m", "E_kN_m2", "nu",
                        "q_kN_m2", "divisoes_x", "divisoes_y", "J_sobre_I"],
            "GRELHA_SEM_PREMISSAS",
            "declarar geometria, E, nu, carga, malha e razão J/I adotada")
    lx = _positivo(premissas["lx_m"], "lx_m")
    ly = _positivo(premissas["ly_m"], "ly_m")
    h = _positivo(premissas["espessura_m"], "espessura_m")
    E = _positivo(premissas["E_kN_m2"], "E_kN_m2")
    nu = float(premissas["nu"])
    if not (-1 < nu < 0.5):
        raise Recusa("ENTRADA_INVALIDA", f"nu fora de (-1, 0,5): {nu}", "nu do material")
    G = E / (2 * (1 + nu))
    nx, ny = int(premissas["divisoes_x"]), int(premissas["divisoes_y"])
    if nx < 2 or ny < 2:
        raise Recusa("ENTRADA_INVALIDA", "divisões da grelha devem ser >= 2",
                     "refinar a malha declarada")
    dx, dy = lx / nx, ly / ny
    razao = _positivo(premissas["J_sobre_I"], "J_sobre_I")
    nos, barras, cargas, apoios = [], [], {}, {}
    for ix in range(nx + 1):
        for iy in range(ny + 1):
            nid = f"G{ix}-{iy}"
            nos.append({"id": nid, "x": ix * dx, "y": iy * dy, "z": 0.0})
            area = dx * dy * (0.5 if ix in (0, nx) else 1) * (0.5 if iy in (0, ny) else 1)
            cargas[nid] = [0, 0, -premissas["q_kN_m2"] * area, 0, 0, 0]
            borda = ix in (0, nx) or iy in (0, ny)
            apoios[nid] = [True, True, borda, False, False, True]
    def secao(largura_faixa):
        Iz = largura_faixa * h ** 3 / 12
        return {"E": E, "G": G, "A": largura_faixa * h,
                "Iy": h * largura_faixa ** 3 / 12, "Iz": Iz, "J": razao * Iz}
    for iy in range(ny + 1):
        for ix in range(nx):
            barras.append({"id": f"GX{ix}-{iy}", "no_i": f"G{ix}-{iy}",
                           "no_j": f"G{ix + 1}-{iy}", **secao(dy)})
    for ix in range(nx + 1):
        for iy in range(ny):
            barras.append({"id": f"GY{ix}-{iy}", "no_i": f"G{ix}-{iy}",
                           "no_j": f"G{ix}-{iy + 1}", **secao(dx)})
    analise = analisar_portico_3d(nos, barras, cargas, apoios)
    flechas = {nid: -d[2] for nid, d in analise["deslocamentos"].items()}
    no_max = max(flechas, key=flechas.get)
    momentos = [max(abs(e["extremidade_i"]["Mz_kNm"]), abs(e["extremidade_j"]["Mz_kNm"]))
                for e in analise["esforcos_barras"].values()]
    return {
        "selo": selo(), "metodo": "analogia de grelha (simplificada, bordos apoiados)",
        "guid": guid_estavel("vulcano-grelha", lx, ly, h, nx, ny, razao),
        "premissas": premissas, "analise": analise,
        "flecha_max_m": flechas[no_max], "no_flecha_max": no_max,
        "momento_barra_max_kNm": max(momentos),
        "soma_reacoes_z_kN": sum(r[2] for r in analise["reacoes"].values()),
        "carga_total_kN": premissas["q_kN_m2"] * lx * ly,
    }


def verificar_elu_flexao(premissas: dict) -> dict:
    """Flexão simples, bloco retangular equivalente. Md já majorado pela
    combinação declarada; gammas/limite x/d são premissas de entrada."""
    _exigir(premissas, ["Md_kNm", "b_m", "d_m", "fck_MPa", "fyk_MPa",
                        "gamma_c", "gamma_s", "eta_c", "x_sobre_d_limite"],
            "ELU_SEM_PREMISSAS",
            "declarar Md, seção, materiais, gammas, eta_c e limite x/d")
    Md = _positivo(premissas["Md_kNm"], "Md_kNm") * 1e6      # N·mm
    b = _positivo(premissas["b_m"], "b_m") * 1000            # mm
    d = _positivo(premissas["d_m"], "d_m") * 1000            # mm
    fcd = _positivo(premissas["fck_MPa"], "fck_MPa") / _positivo(premissas["gamma_c"], "gamma_c")
    fyd = _positivo(premissas["fyk_MPa"], "fyk_MPa") / _positivo(premissas["gamma_s"], "gamma_s")
    eta = _positivo(premissas["eta_c"], "eta_c")
    disc = 1 - Md / (0.425 * eta * b * d * d * fcd)
    if disc < 0:
        raise Recusa("ELU_SECAO_INSUFICIENTE",
                     "Md excede a capacidade do bloco retangular da seção "
                     "(discriminante negativo); sem clamp",
                     "aumentar seção/fck ou armadura dupla decidida pelo RT")
    x = 1.25 * d * (1 - math.sqrt(disc))
    if x / d > float(premissas["x_sobre_d_limite"]):
        raise Recusa("ELU_DUCTILIDADE",
                     f"x/d = {x / d:.3f} acima do limite declarado "
                     f"{premissas['x_sobre_d_limite']}; sem clamp",
                     "armadura de compressão ou nova seção, decisão do RT")
    As = Md / (fyd * (d - 0.4 * x))
    return {"selo": selo(), "premissas": premissas, "fcd_MPa": fcd, "fyd_MPa": fyd,
            "x_mm": x, "x_sobre_d": x / d, "As_req_mm2": As,
            "guid": guid_estavel("vulcano-elu", premissas["Md_kNm"], b, d)}


def verificar_els_flecha_viga(premissas: dict) -> dict:
    """Flecha elástica de viga biapoiada, carga uniforme:
    delta = 5 w L^4 / (384 E I). Limite é premissa (ex.: L/250 declarado)."""
    _exigir(premissas, ["w_kN_m", "L_m", "E_kN_m2", "I_m4", "flecha_limite_m"],
            "ELS_SEM_PREMISSAS", "declarar w, L, E, I e limite de flecha adotado")
    w = _nao_negativo(premissas["w_kN_m"], "w_kN_m")
    L = _positivo(premissas["L_m"], "L_m")
    E = _positivo(premissas["E_kN_m2"], "E_kN_m2")
    I = _positivo(premissas["I_m4"], "I_m4")
    limite = _positivo(premissas["flecha_limite_m"], "flecha_limite_m")
    flecha = 5 * w * L ** 4 / (384 * E * I)
    return {"selo": selo(), "premissas": premissas, "flecha_m": flecha,
            "flecha_mm": flecha * 1000, "limite_m": limite,
            "atende": flecha <= limite,
            "utilizacao": flecha / limite}


def detalhar_armadura(premissas: dict) -> dict:
    """Detalhamento conceitual -> lista de barras + quantitativo.
    Bitolas disponíveis, ancoragem, estribo e densidade são entradas."""
    _exigir(premissas, ["As_req_mm2", "bitolas_mm", "vao_m", "ancoragem_m",
                        "max_barras", "estribo_bitola_mm", "estribo_espacamento_m",
                        "estribo_perimetro_m", "densidade_aco_kg_m3"],
            "DETALHE_SEM_PREMISSAS",
            "declarar bitolas, ancoragem, estribo e densidade adotados")
    As_req = _positivo(premissas["As_req_mm2"], "As_req_mm2")
    melhor = None
    for bitola in premissas["bitolas_mm"]:
        area = math.pi * float(bitola) ** 2 / 4
        for n in range(1, int(premissas["max_barras"]) + 1):
            if n * area >= As_req:
                candidato = (n * area - As_req, n, float(bitola), n * area)
                if melhor is None or candidato < melhor:
                    melhor = candidato
                break
    if melhor is None:
        raise Recusa("DETALHE_SEM_SOLUCAO",
                     "nenhuma combinação das bitolas declaradas atinge As_req",
                     "declarar bitolas maiores/mais barras ou rever a seção (RT)")
    _, n, bitola, As_prov = melhor
    comprimento = _positivo(premissas["vao_m"], "vao_m") + 2 * _nao_negativo(
        premissas["ancoragem_m"], "ancoragem_m")
    dens = _positivo(premissas["densidade_aco_kg_m3"], "densidade_aco_kg_m3")
    massa_long = n * (math.pi * (bitola / 1000) ** 2 / 4) * comprimento * dens
    n_estribos = math.ceil(premissas["vao_m"] / _positivo(
        premissas["estribo_espacamento_m"], "estribo_espacamento_m")) + 1
    massa_est = (n_estribos * math.pi * (premissas["estribo_bitola_mm"] / 1000) ** 2 / 4
                 * premissas["estribo_perimetro_m"] * dens)
    barras = [{"posicao": f"N{i + 1}", "guid": guid_estavel("vulcano-aco", i, bitola, comprimento),
               "bitola_mm": bitola, "quantidade": 1,
               "comprimento_corte_m": comprimento} for i in range(n)]
    return {"selo": selo(), "premissas": premissas, "As_req_mm2": As_req,
            "As_prov_mm2": As_prov, "barras_longitudinais": barras,
            "estribos": {"bitola_mm": premissas["estribo_bitola_mm"],
                         "quantidade": n_estribos,
                         "espacamento_m": premissas["estribo_espacamento_m"]},
            "quantitativo_aco_kg": {"longitudinal": massa_long, "estribos": massa_est,
                                    "total": massa_long + massa_est},
            "nota": "detalhamento conceitual de anteprojeto; executivo é do RT"}


def prancha_vulcano_svg(modelo: dict, titulo: str = "Vulcano — planta de forma (anteprojeto)") -> str:
    """Prancha automática em dados: SVG determinístico da malha 15 pilares
    + tabela de barras em texto dentro do próprio SVG."""
    nos = {(n["x"], n["y"]) for n in modelo["nos"]}
    escala, margem = 34.0, 46.0
    largura = 9.0 * escala + 2 * margem + 260
    altura = 15.0 * escala + 2 * margem
    partes = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{largura:.0f}" '
              f'height="{altura:.0f}" viewBox="0 0 {largura:.0f} {altura:.0f}">',
              '<rect width="100%" height="100%" fill="white"/>',
              f'<text x="{margem}" y="26" font-family="monospace" font-size="14">'
              f'{escape(titulo)}</text>']
    for x in (0.0, 4.5, 9.0):
        partes.append(f'<line x1="{margem + x * escala}" y1="{margem}" '
                      f'x2="{margem + x * escala}" y2="{margem + 15 * escala}" stroke="#888"/>')
    for y in (0.0, 3.75, 7.5, 11.25, 15.0):
        partes.append(f'<line x1="{margem}" y1="{margem + y * escala}" '
                      f'x2="{margem + 9 * escala}" y2="{margem + y * escala}" stroke="#888"/>')
    for (x, y) in sorted(nos):
        partes.append(f'<rect x="{margem + x * escala - 6}" y="{margem + y * escala - 6}" '
                      f'width="12" height="12" fill="#222"/>')
    tx = margem + 9 * escala + 24
    linhas = ["Malha 4,50 x 3,75 m — 15 pilares",
              f"Barras do modelo: {len(modelo['barras'])}",
              f"Nós do modelo: {len(modelo['nos'])}", "",
              "SELO: ferramenta Aurion; RT: (vazio)",
              "Estado: anteprojeto RT 0/21",
              "Fundação: sem sondagem, tipo não escolhido"]
    for i, linha in enumerate(linhas):
        partes.append(f'<text x="{tx}" y="{margem + 18 * i}" font-family="monospace" '
                      f'font-size="12">{escape(linha)}</text>')
    partes.append("</svg>")
    return "\n".join(partes)


_SISTEMAS_RECUSADOS = {
    "protendido": ("PROTENDIDO_SEM_PREMISSA_RT",
                   "traçado/força de protensão, perdas e ancoragens declarados pelo RT"),
    "pre_moldado": ("PRE_MOLDADO_SEM_PREMISSA_RT",
                    "ligações, tolerâncias e içamento declarados pelo RT/fabricante"),
    "metalico": ("METALICO_SEM_PREMISSA_RT",
                 "perfis, ligações e verificações declarados pelo RT"),
    "alvenaria_estrutural": ("ALVENARIA_SEM_PREMISSA_RT",
                             "bloco, prisma, graute e modulação declarados pelo RT"),
    "nao_linear": ("MEF_NAO_LINEAR_PENDENTE",
                   "modelo constitutivo e critério de convergência validados pelo RT; "
                   "hoje o kernel entrega análise linear + grelha"),
}


def solicitar_sistema_estrutural(tipo: str, premissas: dict | None = None) -> dict:
    if tipo in _SISTEMAS_RECUSADOS:
        codigo, destrave = _SISTEMAS_RECUSADOS[tipo]
        if not premissas or not premissas.get("rt_responsavel"):
            raise Recusa(codigo,
                         f"sistema {tipo!r} sem premissas específicas e RT nomeado; "
                         "o kernel não dimensiona por analogia",
                         destrave)
        return {"selo": selo(), "sistema": tipo, "estado": "circuito de entrada pronto",
                "premissas_recebidas": premissas,
                "nota": "dimensionamento segue com o RT; ferramenta registra e confere"}
    if tipo == "concreto_armado":
        return {"selo": selo(), "sistema": tipo, "estado": "suportado pelo kernel",
                "premissas_recebidas": premissas or {}}
    raise Recusa("SISTEMA_DESCONHECIDO", f"sistema {tipo!r} não catalogado",
                 "usar concreto_armado ou um sistema com circuito nomeado")


def circuito_fundacao(sondagem: dict | None, cargas_pilares_kN: list) -> dict:
    """Fundação: sem sondagem, recusa nomeada. Com sondagem declarada,
    o circuito valida a entrada e entrega cargas — tipo continua
    decisão do RT (a ferramenta não escolhe)."""
    if not sondagem:
        raise Recusa("FUNDACAO_SEM_SONDAGEM",
                     "tipo de fundação não escolhido: sondagem ausente",
                     "relatório de sondagem (furos, perfil, nível d'água) + RT")
    _exigir(sondagem, ["furos", "profundidade_m", "nivel_agua_m", "perfil"],
            "SONDAGEM_INCOMPLETA",
            "sondagem com furos, profundidade, nível d'água e perfil do solo")
    if not cargas_pilares_kN:
        raise Recusa("FUNDACAO_SEM_CARGAS", "cargas dos pilares ausentes",
                     "rodar o pórtico e passar as reações por pilar")
    return {"selo": selo(), "estado": "circuito de entrada pronto — tipo aguardando RT",
            "sondagem": sondagem,
            "cargas_pilares_kN": list(cargas_pilares_kN),
            "carga_total_kN": sum(cargas_pilares_kN),
            "tipo_escolhido": None}


# ============================================================================
# JUPITER — rede completa por unidade, queda trecho a trecho, proteção
# por tabela de entrada, diagramas, SPDA e cabeamento.
# ============================================================================
def _fator_fases(fases: int) -> float:
    if fases in (1, 2):
        return 2.0
    if fases == 3:
        return math.sqrt(3)
    raise Recusa("FASES_INVALIDAS", f"fases={fases!r} (esperado 1, 2 ou 3)",
                 "declarar o sistema do circuito")


def secao_por_queda_tensao(premissas: dict) -> dict:
    _exigir(premissas, ["corrente_A", "comprimento_m", "tensao_V",
                        "queda_max_pct", "rho_ohm_mm2_m", "fases"],
            "QUEDA_SEM_PREMISSAS", "declarar I, L, V, limite %, rho e fases")
    I = _positivo(premissas["corrente_A"], "corrente_A")
    L = _positivo(premissas["comprimento_m"], "comprimento_m")
    V = _positivo(premissas["tensao_V"], "tensao_V")
    pct = _positivo(premissas["queda_max_pct"], "queda_max_pct")
    rho = _positivo(premissas["rho_ohm_mm2_m"], "rho_ohm_mm2_m")
    k = _fator_fases(int(premissas["fases"]))
    S = k * rho * L * I / (pct / 100 * V)
    return {"selo": selo(), "premissas": premissas, "secao_minima_queda_mm2": S}


def rede_unidade_jupiter(premissas: dict) -> dict:
    """Lançamento da rede completa de uma unidade: circuitos com pontos
    (coordenadas declaradas), trechos sequenciais quadro->pontos,
    comprimento Manhattan (caminho do eletroduto declarado), corrente
    a jusante e queda de tensão trecho a trecho e acumulada."""
    _exigir(premissas, ["quadro_xyz_m", "circuitos"], "JUPITER_SEM_PREMISSAS",
            "declarar quadro e circuitos C1..Cn com pontos e potências")
    quadro = premissas["quadro_xyz_m"]
    circuitos_saida = []
    for circ in premissas["circuitos"]:
        _exigir(circ, ["id", "nome", "tensao_V", "fases", "fp",
                       "rho_ohm_mm2_m", "secao_mm2", "pontos"],
                "CIRCUITO_SEM_PREMISSAS",
                "circuito com tensão/fases/fp/rho/seção/pontos declarados")
        V = _positivo(circ["tensao_V"], "tensao_V")
        fp = _positivo(circ["fp"], "fp")
        if fp > 1:
            raise Recusa("ENTRADA_INVALIDA", f"fp > 1: {fp}; sem clamp", "fp em (0,1]")
        k = _fator_fases(int(circ["fases"]))
        rho = _positivo(circ["rho_ohm_mm2_m"], "rho_ohm_mm2_m")
        S = _positivo(circ["secao_mm2"], "secao_mm2")
        pontos = circ["pontos"]
        if not pontos:
            raise Recusa("CIRCUITO_SEM_PONTOS", f"circuito {circ['id']} sem pontos",
                         "lançar ao menos um ponto")
        potencia_total = sum(_nao_negativo(p["potencia_W"], "potencia_W") for p in pontos)
        def corrente(potencia):
            if int(circ["fases"]) == 3:
                return potencia / (math.sqrt(3) * V * fp)
            return potencia / (V * fp)
        trechos, anterior, restante, queda_acum = [], list(quadro), potencia_total, 0.0
        for p in pontos:
            _exigir(p, ["id", "potencia_W", "xyz_m"], "PONTO_SEM_PREMISSAS",
                    "ponto com id, potência e coordenadas")
            destino = p["xyz_m"]
            comprimento = sum(abs(float(destino[i]) - float(anterior[i])) for i in range(3))
            if comprimento <= 0:
                raise Recusa("TRECHO_SEM_COMPRIMENTO",
                             f"trecho até {p['id']} com comprimento zero",
                             "coordenadas distintas ao longo do eletroduto")
            I = corrente(restante)
            queda_V = k * rho * comprimento * I / S
            queda_acum += queda_V
            trechos.append({
                "id": f"{circ['id']}-T{len(trechos) + 1}",
                "guid": guid_estavel("jupiter-trecho", circ["id"], p["id"]),
                "ate_ponto": p["id"], "comprimento_m": comprimento,
                "potencia_jusante_W": restante, "corrente_A": I,
                "queda_V": queda_V, "queda_acumulada_V": queda_acum,
                "queda_acumulada_pct": queda_acum / V * 100,
            })
            restante -= float(p["potencia_W"])
            anterior = list(destino)
        circuitos_saida.append({
            "id": circ["id"], "guid": guid_estavel("jupiter-circuito", circ["id"]),
            "nome": circ["nome"], "tensao_V": V, "fases": circ["fases"],
            "secao_mm2": S, "potencia_instalada_W": potencia_total,
            "corrente_projeto_A": corrente(potencia_total),
            "comprimento_total_m": sum(t["comprimento_m"] for t in trechos),
            "queda_max_pct": trechos[-1]["queda_acumulada_pct"],
            "trechos": trechos,
            "protecao": circ.get("protecao"),  # None = ausência declarada
        })
    return {"selo": selo(), "premissas": premissas, "circuitos": circuitos_saida,
            "potencia_instalada_unidade_W": sum(c["potencia_instalada_W"]
                                                for c in circuitos_saida)}


def dimensionar_protecao_ampacidade(premissas: dict) -> dict:
    """Ib <= In <= Iz. Tabela de ampacidade, série de disjuntores,
    fatores de correção e seção mínima são ENTRADA do RT — sem tabela,
    recusa nomeada (nunca inventar Iz)."""
    _exigir(premissas, ["corrente_projeto_A", "tabela_ampacidade",
                        "disjuntores_A", "fator_temperatura",
                        "fator_agrupamento", "secao_minima_mm2"],
            "AMPACIDADE_SEM_TABELA_RT",
            "RT declara tabela de ampacidade (método/isolação), disjuntores, "
            "fatores de correção e seção mínima")
    Ib = _positivo(premissas["corrente_projeto_A"], "corrente_projeto_A")
    candidatos_in = sorted(float(d) for d in premissas["disjuntores_A"] if float(d) >= Ib)
    if not candidatos_in:
        raise Recusa("PROTECAO_SEM_DISJUNTOR",
                     f"nenhum disjuntor declarado >= Ib={Ib:.2f} A",
                     "declarar série de disjuntores que cubra Ib")
    In = candidatos_in[0]
    ft = _positivo(premissas["fator_temperatura"], "fator_temperatura")
    fa = _positivo(premissas["fator_agrupamento"], "fator_agrupamento")
    smin = _positivo(premissas["secao_minima_mm2"], "secao_minima_mm2")
    opcoes = []
    for linha in premissas["tabela_ampacidade"]:
        _exigir(linha, ["secao_mm2", "Iz_A"], "TABELA_AMPACIDADE_INVALIDA",
                "linhas com secao_mm2 e Iz_A declarados")
        Iz = float(linha["Iz_A"]) * ft * fa
        if Iz >= In and float(linha["secao_mm2"]) >= smin:
            opcoes.append((float(linha["secao_mm2"]), Iz))
    if not opcoes:
        raise Recusa("AMPACIDADE_INSUFICIENTE",
                     f"nenhuma seção da tabela declarada atende In={In} A "
                     "com os fatores declarados; sem clamp",
                     "tabela/seções maiores declaradas pelo RT")
    secao, Iz = min(opcoes)
    return {"selo": selo(), "premissas": premissas, "Ib_A": Ib, "In_A": In,
            "secao_mm2": secao, "Iz_corrigido_A": Iz,
            "verificacao": "Ib <= In <= Iz atendida com a tabela declarada"}


def demanda_predio_jupiter(premissas: dict) -> dict:
    _exigir(premissas, ["unidades", "demanda_unidade_W",
                        "fator_simultaneidade", "cargas_comuns_W"],
            "DEMANDA_SEM_PREMISSAS",
            "declarar unidades, demanda/unidade, simultaneidade e cargas comuns "
            "(critério da concessionária é entrada do RT)")
    fator = float(premissas["fator_simultaneidade"])
    if not (0 < fator <= 1):
        raise Recusa("ENTRADA_INVALIDA", f"fator de simultaneidade fora de (0,1]: {fator}",
                     "fator declarado pelo RT/concessionária")
    total = (int(premissas["unidades"]) * float(premissas["demanda_unidade_W"]) * fator
             + float(premissas["cargas_comuns_W"]))
    return {"selo": selo(), "premissas": premissas, "demanda_predio_W": total,
            "demanda_predio_kW": total / 1000}


def _svg_caixas(titulo, linhas):
    altura = 70 + 34 * len(linhas)
    partes = [f'<svg xmlns="http://www.w3.org/2000/svg" width="760" height="{altura}" '
              f'viewBox="0 0 760 {altura}">', '<rect width="100%" height="100%" fill="white"/>',
              f'<text x="24" y="30" font-family="monospace" font-size="15">{escape(titulo)}</text>']
    for i, linha in enumerate(linhas):
        y = 58 + 34 * i
        partes.append(f'<rect x="24" y="{y - 16}" width="712" height="26" '
                      f'fill="none" stroke="#333"/>')
        partes.append(f'<text x="34" y="{y + 2}" font-family="monospace" '
                      f'font-size="12">{escape(linha)}</text>')
    partes.append(f'<text x="24" y="{altura - 8}" font-family="monospace" font-size="11">'
                  'SELO: ferramenta Aurion; RT: (vazio); anteprojeto RT 0/21</text>')
    partes.append("</svg>")
    return "\n".join(partes)


def diagrama_unifilar(rede: dict) -> dict:
    linhas, dados = [], []
    for c in rede["circuitos"]:
        prot = c.get("protecao")
        texto_prot = (f"disjuntor {prot['In_A']} A" if prot and prot.get("In_A")
                      else "proteção: ausência declarada (tabela do RT pendente)")
        linhas.append(f"{c['id']} {c['nome']} — {c['potencia_instalada_W']:.0f} W, "
                      f"Ib {c['corrente_projeto_A']:.1f} A, {c['secao_mm2']} mm², {texto_prot}")
        dados.append({"circuito": c["id"], "guid": c["guid"], "protecao": prot,
                      "secao_mm2": c["secao_mm2"], "Ib_A": c["corrente_projeto_A"]})
    return {"selo": selo(), "dados": dados,
            "svg": _svg_caixas("Jupiter — diagrama unifilar (anteprojeto)", linhas)}


def diagrama_multifilar(rede: dict) -> dict:
    linhas, dados = [], []
    for c in rede["circuitos"]:
        condutores = (["F1", "F2", "F3", "N", "PE"] if int(c["fases"]) == 3
                      else ["F", "N", "PE"])
        linhas.append(f"{c['id']} {c['nome']}: " + " + ".join(
            f"{cond} {c['secao_mm2']} mm²" for cond in condutores)
            + f" — {c['comprimento_total_m']:.1f} m de eletroduto")
        dados.append({"circuito": c["id"], "condutores": condutores,
                      "secao_mm2": c["secao_mm2"],
                      "comprimento_m": c["comprimento_total_m"]})
    return {"selo": selo(), "dados": dados,
            "svg": _svg_caixas("Jupiter — diagrama multifilar (anteprojeto)", linhas)}


def quantitativo_cabeamento(rede: dict) -> dict:
    por_secao = {}
    eletroduto = 0.0
    for c in rede["circuitos"]:
        n_cond = 5 if int(c["fases"]) == 3 else 3
        metros = c["comprimento_total_m"] * n_cond
        por_secao[c["secao_mm2"]] = por_secao.get(c["secao_mm2"], 0.0) + metros
        eletroduto += c["comprimento_total_m"]
    return {"selo": selo(),
            "cabo_m_por_secao_mm2": {str(k): por_secao[k] for k in sorted(por_secao)},
            "eletroduto_m": eletroduto,
            "nota": "comprimentos do lançamento declarado; folgas são premissa do RT"}


def circuito_spda(premissas: dict) -> dict:
    """SPDA como circuito de entrada: nível/classe, raio da esfera,
    malha e espaçamento de descidas são decisão/premissa do RT.
    A ferramenta faz a geometria e o quantitativo, não escolhe o nível."""
    _exigir(premissas, ["nivel_protecao", "raio_esfera_m", "malha_m",
                        "espacamento_descidas_m", "min_descidas",
                        "largura_m", "comprimento_m", "altura_m",
                        "espacamento_captores_m"],
            "SPDA_SEM_NIVEL_RT",
            "RT declara nível de proteção (análise de risco) e parâmetros "
            "geométricos adotados")
    R = _positivo(premissas["raio_esfera_m"], "raio_esfera_m")
    d = _positivo(premissas["espacamento_captores_m"], "espacamento_captores_m")
    if d > 2 * R:
        raise Recusa("SPDA_ESFERA_NAO_FECHA",
                     f"espaçamento entre captores {d} m > 2R={2 * R} m; sem clamp",
                     "captores mais próximos ou nível revisto pelo RT")
    penetracao = R - math.sqrt(R * R - (d / 2) ** 2)
    largura = _positivo(premissas["largura_m"], "largura_m")
    comprimento = _positivo(premissas["comprimento_m"], "comprimento_m")
    altura = _positivo(premissas["altura_m"], "altura_m")
    malha_a, malha_b = (float(premissas["malha_m"][0]), float(premissas["malha_m"][1]))
    _positivo(malha_a, "malha_m[0]"); _positivo(malha_b, "malha_m[1]")
    perimetro = 2 * (largura + comprimento)
    n_descidas = max(int(premissas["min_descidas"]),
                     math.ceil(perimetro / _positivo(
                         premissas["espacamento_descidas_m"], "espacamento_descidas_m")))
    # condutores de malha: linhas nos dois sentidos sobre a cobertura
    linhas_x = math.floor(comprimento / malha_a) + 1
    linhas_y = math.floor(largura / malha_b) + 1
    captacao_m = linhas_x * largura + linhas_y * comprimento
    return {"selo": selo(), "premissas": premissas,
            "nivel_protecao_declarado": premissas["nivel_protecao"],
            "penetracao_esfera_entre_captores_m": penetracao,
            "perimetro_m": perimetro, "descidas": n_descidas,
            "quantitativo_m": {"captacao_malha": captacao_m,
                               "descidas": n_descidas * altura,
                               "anel_perimetral": perimetro},
            "nota": "análise de risco e nível são do RT; geometria conferível aqui"}


def circuito_fotovoltaico(premissas: dict) -> dict:
    _exigir(premissas, ["area_modulos_m2", "irradiancia_W_m2",
                        "eficiencia_modulo", "fator_perdas"],
            "FV_SEM_PREMISSAS",
            "declarar área, irradiância local, eficiência e perdas (RT/fornecedor)")
    area = _positivo(premissas["area_modulos_m2"], "area_modulos_m2")
    irr = _positivo(premissas["irradiancia_W_m2"], "irradiancia_W_m2")
    ef = float(premissas["eficiencia_modulo"])
    perdas = float(premissas["fator_perdas"])
    if not (0 < ef <= 1) or not (0 < perdas <= 1):
        raise Recusa("ENTRADA_INVALIDA", "eficiência/perdas fora de (0,1]; sem clamp",
                     "valores declarados do módulo/inversor")
    potencia = area * irr * ef * perdas
    return {"selo": selo(), "premissas": premissas, "potencia_pico_W": potencia,
            "nota": "estimativa por premissas; homologação/concessionária é do RT"}


# ============================================================================
# NETUNO — AF/AQ/esgoto/pluvial lançados, peças contadas, isométrico,
# pressão residual trecho a trecho, IDF como entrada declarada.
# ============================================================================
def vazao_por_pesos(soma_pesos: float, coeficiente: float) -> float:
    """Q = k * sqrt(soma dos pesos). k e pesos são premissas do RT."""
    return _positivo(coeficiente, "coeficiente_pesos") * math.sqrt(
        _nao_negativo(soma_pesos, "soma_pesos"))


def perda_carga_hazen_williams(vazao_L_s: float, diametro_interno_mm: float,
                               comprimento_m: float, coeficiente_C: float) -> dict:
    """hf = 10,643 * L * Q^1,85 / (C^1,85 * D^4,87), SI (Q m³/s, D m)."""
    Q = _nao_negativo(vazao_L_s, "vazao_L_s") / 1000
    D = _positivo(diametro_interno_mm, "diametro_interno_mm") / 1000
    L = _nao_negativo(comprimento_m, "comprimento_m")
    C = _positivo(coeficiente_C, "coeficiente_C")
    hf = 10.643 * L * Q ** 1.85 / (C ** 1.85 * D ** 4.87) if Q > 0 else 0.0
    velocidade = Q / (math.pi * D ** 2 / 4) if Q > 0 else 0.0
    return {"hf_mca": hf, "J_mca_m": hf / L if L > 0 else 0.0,
            "velocidade_m_s": velocidade}


def analisar_rede_netuno(trechos: list, premissas: dict) -> dict:
    """Trechos lançados (AF/AQ/esgoto/pluvial) com predecessor opcional.
    Pressão residual: entrada + desnível - hf (comprimento real +
    equivalente das peças declaradas)."""
    _exigir(premissas, ["coeficiente_C", "coeficiente_pesos"],
            "NETUNO_SEM_PREMISSAS",
            "declarar C de Hazen-Williams e coeficiente do método dos pesos")
    por_id = {}
    for t in trechos:
        _exigir(t, ["id", "sistema", "de", "para", "comprimento_m",
                    "diametro_interno_mm"],
                "TRECHO_SEM_PREMISSAS",
                "trecho com sistema, nós, comprimento e diâmetro interno")
        if t["id"] in por_id:
            raise Recusa("TRECHO_DUPLICADO", f"id repetido {t['id']!r}", "ids únicos")
        por_id[t["id"]] = t
    resultados = {}

    def resolver(tid, pilha):
        if tid in resultados:
            return resultados[tid]
        if tid in pilha:
            raise Recusa("REDE_COM_CICLO", f"ciclo de trechos em {tid!r}",
                         "rede em árvore a partir da origem declarada")
        t = por_id[tid]
        if t.get("vazao_L_s") is not None:
            vazao = _nao_negativo(t["vazao_L_s"], "vazao_L_s")
            origem_vazao = "declarada"
        elif t.get("soma_pesos") is not None:
            vazao = vazao_por_pesos(t["soma_pesos"], premissas["coeficiente_pesos"])
            origem_vazao = "método dos pesos (k e pesos declarados)"
        else:
            raise Recusa("TRECHO_SEM_VAZAO",
                         f"trecho {tid!r} sem vazao_L_s nem soma_pesos",
                         "declarar vazão ou pesos do trecho")
        pecas = t.get("pecas") or []
        comp_eq = 0.0
        for peca in pecas:
            _exigir(peca, ["tipo", "quantidade", "comprimento_equivalente_unit_m"],
                    "PECA_SEM_PREMISSA",
                    "peça com tipo, quantidade e comprimento equivalente declarado")
            comp_eq += int(peca["quantidade"]) * float(
                peca["comprimento_equivalente_unit_m"])
        perda = perda_carga_hazen_williams(
            vazao, t["diametro_interno_mm"],
            float(t["comprimento_m"]) + comp_eq, premissas["coeficiente_C"])
        if t.get("predecessor"):
            if t["predecessor"] not in por_id:
                raise Recusa("PREDECESSOR_INEXISTENTE",
                             f"trecho {tid!r} aponta para {t['predecessor']!r}",
                             "predecessor lançado na rede")
            pressao_entrada = resolver(t["predecessor"], pilha + [tid])["pressao_residual_mca"]
        elif t.get("pressao_entrada_mca") is not None:
            pressao_entrada = float(t["pressao_entrada_mca"])
        elif t["sistema"] in ("esgoto", "pluvial"):
            pressao_entrada = None  # conduto livre: sem pressão residual
        else:
            raise Recusa("TRECHO_SEM_PRESSAO_ENTRADA",
                         f"trecho {tid!r} ({t['sistema']}) sem pressão de entrada "
                         "nem predecessor",
                         "declarar pressão na origem (reservatório/rede)")
        desnivel = float(t.get("cota_inicio_m", 0.0)) - float(t.get("cota_fim_m", 0.0))
        residual = (None if pressao_entrada is None
                    else pressao_entrada + desnivel - perda["hf_mca"])
        resultado = {
            "id": tid, "guid": guid_estavel("netuno-trecho", tid),
            "sistema": t["sistema"], "de": t["de"], "para": t["para"],
            "comprimento_m": float(t["comprimento_m"]),
            "comprimento_equivalente_pecas_m": comp_eq,
            "diametro_interno_mm": float(t["diametro_interno_mm"]),
            "vazao_L_s": vazao, "origem_vazao": origem_vazao,
            "velocidade_m_s": perda["velocidade_m_s"],
            "hf_mca": perda["hf_mca"], "desnivel_m": desnivel,
            "pressao_entrada_mca": pressao_entrada,
            "pressao_residual_mca": residual,
            "pecas": pecas,
        }
        resultados[tid] = resultado
        return resultado

    for tid in por_id:
        resolver(tid, [])
    return {"selo": selo(), "premissas": premissas,
            "trechos": [resultados[tid] for tid in por_id]}


def reserva_agua(premissas: dict) -> dict:
    _exigir(premissas, ["unidades", "pessoas_por_unidade",
                        "consumo_L_pessoa_dia", "dias_reserva"],
            "RESERVA_SEM_PREMISSAS",
            "declarar ocupação, consumo per capita e dias de reserva")
    diario = (int(premissas["unidades"]) * float(premissas["pessoas_por_unidade"])
              * _positivo(premissas["consumo_L_pessoa_dia"], "consumo_L_pessoa_dia"))
    return {"selo": selo(), "premissas": premissas, "consumo_diario_L": diario,
            "reserva_L": diario * _positivo(premissas["dias_reserva"], "dias_reserva")}


def area_contribuicao_pluvial(premissas: dict) -> dict:
    """Casos geométricos públicos: horizontal a·b; inclinada (a+h/2)·b;
    parede vertical única a·b/2."""
    _exigir(premissas, ["tipo", "a_m", "b_m"], "PLUVIAL_SEM_GEOMETRIA",
            "declarar tipo de superfície e dimensões")
    a = _positivo(premissas["a_m"], "a_m")
    b = _positivo(premissas["b_m"], "b_m")
    tipo = premissas["tipo"]
    if tipo == "horizontal":
        area = a * b
    elif tipo == "inclinada":
        _exigir(premissas, ["h_m"], "PLUVIAL_SEM_GEOMETRIA",
                "altura h da água do telhado")
        area = (a + float(premissas["h_m"]) / 2) * b
    elif tipo == "parede":
        area = a * b / 2
    else:
        raise Recusa("PLUVIAL_TIPO_DESCONHECIDO", f"tipo {tipo!r}",
                     "horizontal, inclinada ou parede")
    return {"selo": selo(), "premissas": premissas, "area_contribuicao_m2": area}


def vazao_pluvial(premissas: dict) -> dict:
    """Sem IDF local declarada, recusa o pluvial normativo — a tela já
    declarava 'IDF ausente'; aqui a ausência vira circuito, não número."""
    _exigir(premissas, ["idf", "area_contribuicao_m2"], "PLUVIAL_SEM_IDF_LOCAL",
            "equação IDF local (K,a,b,c, período de retorno, duração e fonte) "
            "declarada pelo RT")
    idf = premissas["idf"]
    _exigir(idf, ["K", "a", "b", "c", "periodo_retorno_anos", "duracao_min", "fonte"],
            "PLUVIAL_SEM_IDF_LOCAL",
            "IDF completa com fonte local citada")
    I = (float(idf["K"]) * float(idf["periodo_retorno_anos"]) ** float(idf["a"])
         / (float(idf["duracao_min"]) + float(idf["b"])) ** float(idf["c"]))
    area = _positivo(premissas["area_contribuicao_m2"], "area_contribuicao_m2")
    q_L_min = I * area / 60
    return {"selo": selo(), "premissas": premissas, "intensidade_mm_h": I,
            "vazao_L_min": q_L_min, "vazao_L_s": q_L_min / 60}


def dimensionar_esgoto_uhc(premissas: dict) -> dict:
    """UHC por aparelho e capacidade por DN são tabela de entrada do RT;
    sem tabela, recusa nomeada."""
    _exigir(premissas, ["aparelhos", "tabela_capacidade", "declividade_pct"],
            "ESGOTO_SEM_TABELA_UHC_RT",
            "RT declara UHC por aparelho e tabela DN x UHC máxima/declividade")
    total_uhc = 0.0
    for aparelho in premissas["aparelhos"]:
        _exigir(aparelho, ["nome", "uhc", "quantidade"], "ESGOTO_SEM_TABELA_UHC_RT",
                "aparelho com UHC declarada")
        total_uhc += float(aparelho["uhc"]) * int(aparelho["quantidade"])
    declividade = _positivo(premissas["declividade_pct"], "declividade_pct")
    opcoes = []
    for linha in premissas["tabela_capacidade"]:
        _exigir(linha, ["dn_mm", "uhc_max", "declividade_min_pct"],
                "ESGOTO_TABELA_INVALIDA", "linhas DN/UHC máxima/declividade mínima")
        if float(linha["uhc_max"]) >= total_uhc and declividade >= float(
                linha["declividade_min_pct"]):
            opcoes.append(float(linha["dn_mm"]))
    if not opcoes:
        raise Recusa("ESGOTO_SEM_DN_NA_TABELA",
                     f"soma {total_uhc} UHC / declividade {declividade}% sem DN "
                     "na tabela declarada; sem clamp",
                     "tabela maior ou declividade revista pelo RT")
    return {"selo": selo(), "premissas": premissas, "uhc_total": total_uhc,
            "dn_mm": min(opcoes)}


def energia_agua_quente(premissas: dict) -> dict:
    _exigir(premissas, ["volume_diario_L", "temperatura_entrada_C",
                        "temperatura_saida_C", "cp_kJ_kg_C",
                        "densidade_kg_L", "rendimento"],
            "AQ_SEM_PREMISSA_TERMICA",
            "declarar volume, temperaturas, cp, densidade e rendimento")
    delta = float(premissas["temperatura_saida_C"]) - float(
        premissas["temperatura_entrada_C"])
    if delta <= 0:
        raise Recusa("AQ_SEM_SALTO_TERMICO", f"delta T = {delta} °C; sem clamp",
                     "temperatura de saída acima da de entrada")
    rendimento = float(premissas["rendimento"])
    if not (0 < rendimento <= 1):
        raise Recusa("ENTRADA_INVALIDA", "rendimento fora de (0,1]", "rendimento declarado")
    energia_kJ = (_positivo(premissas["volume_diario_L"], "volume_diario_L")
                  * _positivo(premissas["densidade_kg_L"], "densidade_kg_L")
                  * _positivo(premissas["cp_kJ_kg_C"], "cp_kJ_kg_C")
                  * delta / rendimento)
    return {"selo": selo(), "premissas": premissas, "delta_T_C": delta,
            "energia_diaria_kWh": energia_kJ / 3600}


_PONTOS_KITNET = [  # lançamento declarado da unidade (geometria de anteprojeto)
    # nome, sistemas, x, y, z (m na unidade)
    ("chuveiro", ("AF", "AQ", "esgoto"), 1.0, 1.0, 2.1),
    ("lavatorio", ("AF", "esgoto"), 1.8, 1.0, 0.6),
    ("bacia", ("AF", "esgoto"), 2.6, 1.0, 0.4),
    ("pia_cozinha", ("AF", "AQ", "esgoto"), 4.5, 3.0, 0.9),
    ("tanque", ("AF", "esgoto"), 5.5, 3.0, 0.9),
]


def rede_kitnet_netuno(premissas: dict) -> dict:
    """Rede completa lançada das 8 unidades: AF/AQ/esgoto por ponto +
    pluvial da cobertura. Diâmetros, pesos, UHC, comprimentos
    equivalentes e pressão de origem são premissas declaradas."""
    _exigir(premissas, ["unidades", "pressao_origem_mca", "coeficiente_C",
                        "coeficiente_pesos", "pesos_por_ponto",
                        "diametros_mm", "comprimento_equivalente_peca_m",
                        "area_cobertura_m2"],
            "NETUNO_KITNET_SEM_PREMISSAS",
            "declarar pressão, C, k, pesos, diâmetros e área de cobertura")
    trechos, nos_iso = [], {}
    for u in range(1, int(premissas["unidades"]) + 1):
        base_x = (u - 1) * 6.0
        origem = f"U{u}-origem"
        nos_iso[origem] = [base_x, 0.0, 3.0]
        for nome, sistemas, x, y, z in _PONTOS_KITNET:
            for sistema in sistemas:
                if sistema == "AQ" and nome not in ("chuveiro", "pia_cozinha"):
                    continue
                no = f"U{u}-{nome}-{sistema}"
                nos_iso[no] = [base_x + x, y, z]
                comprimento = abs(x) + abs(y) + abs(3.0 - z)
                trecho = {
                    "id": f"U{u}-{sistema}-{nome}", "sistema": sistema,
                    "de": origem, "para": no, "comprimento_m": comprimento,
                    "diametro_interno_mm": premissas["diametros_mm"][sistema],
                    "cota_inicio_m": 3.0, "cota_fim_m": z,
                    "pecas": [
                        {"tipo": "joelho_90", "quantidade": 2,
                         "comprimento_equivalente_unit_m":
                             premissas["comprimento_equivalente_peca_m"]},
                        {"tipo": "te", "quantidade": 1,
                         "comprimento_equivalente_unit_m":
                             premissas["comprimento_equivalente_peca_m"]},
                        {"tipo": "registro", "quantidade": 1 if sistema in ("AF", "AQ") else 0,
                         "comprimento_equivalente_unit_m":
                             premissas["comprimento_equivalente_peca_m"]},
                    ],
                }
                if sistema in ("AF", "AQ"):
                    trecho["soma_pesos"] = premissas["pesos_por_ponto"][nome]
                    trecho["pressao_entrada_mca"] = premissas["pressao_origem_mca"]
                else:
                    trecho["vazao_L_s"] = premissas["pesos_por_ponto"][nome]  # declarado
                trechos.append(trecho)
    # pluvial: trecho lançado; vazão só com IDF declarada (senão ausência)
    pluvial = {"estado": "ausência declarada — IDF local pendente"}
    if premissas.get("idf"):
        vazao = vazao_pluvial({"idf": premissas["idf"],
                               "area_contribuicao_m2": premissas["area_cobertura_m2"]})
        pluvial = {"estado": "dimensionado com IDF declarada", **vazao}
        nos_iso["cobertura"] = [0.0, 4.0, 6.0]
        nos_iso["descida_pluvial"] = [0.0, 4.0, 0.0]
        trechos.append({"id": "PLUVIAL-descida", "sistema": "pluvial",
                        "de": "cobertura", "para": "descida_pluvial",
                        "comprimento_m": 6.0,
                        "diametro_interno_mm": premissas["diametros_mm"]["pluvial"],
                        "vazao_L_s": vazao["vazao_L_s"], "pecas": []})
    rede = analisar_rede_netuno(trechos, premissas)
    return {"selo": selo(), "premissas": premissas, "rede": rede,
            "nos_isometrico": nos_iso, "pluvial": pluvial,
            "quantitativo": quantitativo_netuno(rede)}


def quantitativo_netuno(rede: dict) -> dict:
    tubos, pecas = {}, {}
    for t in rede["trechos"]:
        chave = f"{t['sistema']}/DN{t['diametro_interno_mm']:.0f}"
        tubos[chave] = tubos.get(chave, 0.0) + t["comprimento_m"]
        for peca in t["pecas"]:
            if int(peca["quantidade"]):
                chave_p = f"{t['sistema']}/{peca['tipo']}"
                pecas[chave_p] = pecas.get(chave_p, 0) + int(peca["quantidade"])
    return {"tubos_m_por_sistema_dn": {k: tubos[k] for k in sorted(tubos)},
            "pecas_unidades": {k: pecas[k] for k in sorted(pecas)}}


def isometrico_netuno_svg(rede_kitnet: dict) -> str:
    """Isométrico em dados/SVG: projeção isométrica dos nós lançados."""
    nos = rede_kitnet["nos_isometrico"]
    cos30, sin30, escala = math.cos(math.radians(30)), 0.5, 16.0

    def projetar(p):
        x, y, z = p
        return ((x - y) * cos30 * escala + 420, (x + y) * sin30 * escala - z * escala + 90)

    cores = {"AF": "#1f6fb2", "AQ": "#c0392b", "esgoto": "#555", "pluvial": "#2e8b57"}
    partes = ['<svg xmlns="http://www.w3.org/2000/svg" width="980" height="560" '
              'viewBox="0 0 980 560">', '<rect width="100%" height="100%" fill="white"/>',
              '<text x="24" y="30" font-family="monospace" font-size="15">'
              'Netuno — isométrico AF/AQ/esgoto/pluvial (anteprojeto)</text>']
    for t in rede_kitnet["rede"]["trechos"]:
        if t["de"] not in nos or t["para"] not in nos:
            continue
        x1, y1 = projetar(nos[t["de"]])
        x2, y2 = projetar(nos[t["para"]])
        partes.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                      f'stroke="{cores.get(t["sistema"], "#000")}" stroke-width="1.6"/>')
    partes.append('<text x="24" y="540" font-family="monospace" font-size="11">'
                  'SELO: ferramenta Aurion; RT: (vazio); anteprojeto RT 0/21 — '
                  'AF azul, AQ vermelho, esgoto cinza, pluvial verde</text>')
    partes.append("</svg>")
    return "\n".join(partes)
