"""Naiade - fluxo Pool Studio/Vip3D adaptado em engenharia reversa limpa.
Inspiracao: contorno de profundidade, perfil, borda infinita, cascata,
plano cotado e quantitativo (fontes publicas Structure Studios, 27/12/2026).
Nada copiado de tela/texto/dataset/biblioteca. Premissa sem fonte/data = recusa.
Preco fora do modulo: SINAPI sempre por estado no Saturno. RT vazio."""
import hashlib, json, math, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "edificius-e5-naiade-27dez"))
from aurion_naiade_e5 import Recusa, _area_perim, _dentro, batimetria, recirculacao

def _premissa(p, nome):
    if not p or not p.get("fonte") or not p.get("data"):
        raise Recusa(f"{nome}_SEM_PREMISSA_FONTE_DATA")
    return p

def _prof_idw(pt, amostras):
    num = den = 0
    for sx, sy, d in amostras:
        dist2 = (pt[0]-sx)**2 + (pt[1]-sy)**2
        if dist2 < 1e-12:
            return d
        w = 1/dist2; num += w*d; den += w
    return num/den

def faixas_profundidade(contorno, amostras, faixas, passo=0.25):
    """Area por faixa de profundidade (contorno de profundidade). faixas=[(min,max),...]"""
    if not amostras: raise Recusa("FAIXAS_SEM_AMOSTRAS")
    if not faixas or any(a >= b or a < 0 for a, b in faixas): raise Recusa("FAIXA_INVALIDA")
    if passo <= 0: raise Recusa("PASSO_INVALIDO")
    area, per = _area_perim(contorno)
    xs = [p[0] for p in contorno]; ys = [p[1] for p in contorno]
    cont = [0]*len(faixas); fora = 0; cel = 0; vol = 0
    x = min(xs) + passo/2
    while x < max(xs):
        y = min(ys) + passo/2
        while y < max(ys):
            if _dentro((x, y), contorno):
                prof = _prof_idw((x, y), amostras); cel += 1; vol += prof*passo*passo
                for i, (a, b) in enumerate(faixas):
                    if a <= prof < b or (i == len(faixas)-1 and prof == b):
                        cont[i] += 1; break
                else:
                    fora += 1
            y += passo
        x += passo
    cel_area = passo*passo
    return {"area_m2": round(area, 4), "perimetro_m": round(per, 4),
            "volume_m3": round(vol, 4), "celulas": cel,
            "faixas": [{"min_m": a, "max_m": b, "area_m2": round(c*cel_area, 4),
                        "pct": round(100*c/cel, 2) if cel else 0}
                       for (a, b), c in zip(faixas, cont)],
            "area_fora_faixas_m2": round(fora*cel_area, 4)}

def perfil_profundidade(contorno, amostras, eixo, n=21):
    """Perfil de profundidade ao longo de eixo (p0,p1) dentro do contorno."""
    if n < 2: raise Recusa("PERFIL_N_INVALIDO")
    (x0, y0), (x1, y1) = eixo
    comp = math.hypot(x1-x0, y1-y0)
    if comp <= 0: raise Recusa("PERFIL_EIXO_ZERO")
    pontos = []
    for i in range(n):
        t = i/(n-1); pt = (x0 + t*(x1-x0), y0 + t*(y1-y0))
        dentro = _dentro(pt, contorno)
        pontos.append({"dist_m": round(t*comp, 4),
                       "prof_m": round(_prof_idw(pt, amostras), 4) if dentro else None,
                       "dentro": dentro})
    profs = [p["prof_m"] for p in pontos if p["prof_m"] is not None]
    return {"comprimento_m": round(comp, 4), "pontos": pontos,
            "prof_max_m": max(profs) if profs else None,
            "prof_min_m": min(profs) if profs else None}

def borda_infinita(comprimento_m, lamina_m, tanque_compensacao_m3, premissa):
    """Borda infinita: vazao de transbordo por vertedouro premissa + tanque."""
    _premissa(premissa, "BORDA_INFINITA")
    if comprimento_m <= 0 or lamina_m <= 0 or tanque_compensacao_m3 < 0:
        raise Recusa("BORDA_INFINITA_DIMENSAO_INVALIDA")
    coef = premissa.get("coef_vertedouro")
    if not coef or coef <= 0: raise Recusa("BORDA_INFINITA_SEM_COEF_PREMISSA")
    q_m3s = coef * comprimento_m * lamina_m**1.5
    return {"comprimento_m": comprimento_m, "lamina_m": lamina_m,
            "vazao_transbordo_l_s": round(q_m3s*1000, 4),
            "vazao_transbordo_m3h": round(q_m3s*3600, 4),
            "tanque_compensacao_m3": tanque_compensacao_m3, "premissa": premissa}

def cascata(largura_vertedouro_m, lamina_m, altura_queda_m, premissa):
    _premissa(premissa, "CASCATA")
    if min(largura_vertedouro_m, lamina_m, altura_queda_m) <= 0:
        raise Recusa("CASCATA_DIMENSAO_INVALIDA")
    coef = premissa.get("coef_vertedouro")
    if not coef or coef <= 0: raise Recusa("CASCATA_SEM_COEF_PREMISSA")
    q = coef * largura_vertedouro_m * lamina_m**1.5
    return {"largura_m": largura_vertedouro_m, "altura_queda_m": altura_queda_m,
            "vazao_l_s": round(q*1000, 4), "vazao_m3h": round(q*3600, 4),
            "premissa": premissa}

def quantitativo(contorno, amostras, premissa, passo=0.25):
    """Takeoff: revestimento fundo+parede aprox, borda, escavacao premissa."""
    _premissa(premissa, "QUANTITATIVO")
    folga = premissa.get("folga_escavacao_m")
    if folga is None or folga < 0: raise Recusa("QUANTITATIVO_SEM_FOLGA_ESCAVACAO_PREMISSA")
    b = batimetria(contorno, amostras, passo)
    parede = b["perimetro_m"] * b["prof_max_m"]
    revest = b["area_m2"] + parede
    escav = b["volume_m3"] + b["perimetro_m"] * folga * b["prof_max_m"]
    return {"area_agua_m2": b["area_m2"], "perimetro_borda_m": b["perimetro_m"],
            "volume_agua_m3": b["volume_m3"], "prof_max_m": b["prof_max_m"],
            "revestimento_m2": round(revest, 4),
            "parede_aprox_m2": round(parede, 4),
            "escavacao_m3": round(escav, 4),
            "preco": "fora do modulo - SINAPI por estado no Saturno",
            "premissa": premissa}

def plano_cotado_svg(contorno, faixas_res, titulo="NAIADE - PLANO COTADO"):
    xs = [p[0] for p in contorno]; ys = [p[1] for p in contorno]
    esc = 40; w = (max(xs)-min(xs))*esc + 80; h = (max(ys)-min(ys))*esc + 110
    pts = " ".join(f"{40+(x-min(xs))*esc:.1f},{40+(max(ys)-y)*esc:.1f}" for x, y in contorno)
    cotas = []
    for i, (x, y) in enumerate(contorno):
        x2, y2 = contorno[(i+1) % len(contorno)]
        d = math.hypot(x2-x, y2-y)
        mx, my = 40+((x+x2)/2-min(xs))*esc, 40+(max(ys)-(y+y2)/2)*esc
        cotas.append(f'<text x="{mx:.0f}" y="{my:.0f}" font-size="10" fill="#b8860b">{d:.2f} m</text>')
    faixas_txt = " | ".join(f"{f['min_m']}-{f['max_m']} m: {f['area_m2']} m2"
                            for f in faixas_res["faixas"])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="{h:.0f}">'
            f'<rect width="100%" height="100%" fill="#20242a"/>'
            f'<polygon points="{pts}" fill="#2e6f8e" stroke="#e8e3d5" stroke-width="2"/>'
            + "".join(cotas) +
            f'<text x="40" y="{h-45:.0f}" font-size="12" fill="#e8e3d5">{titulo}</text>'
            f'<text x="40" y="{h-28:.0f}" font-size="10" fill="#e8e3d5">{faixas_txt}</text>'
            f'<text x="40" y="{h-12:.0f}" font-size="10" fill="#e8e3d5">'
            f'RT vazio | prefeitura NAO APROVADO | ensaio declarado</text></svg>')

def plano_cotado_dxf(contorno):
    linhas = ["0", "SECTION", "2", "ENTITIES", "0", "LWPOLYLINE", "8", "NAIADE_CONTORNO",
              "90", str(len(contorno)), "70", "1"]
    for x, y in contorno:
        linhas += ["10", f"{x:.4f}", "20", f"{y:.4f}"]
    linhas += ["0", "ENDSEC", "0", "EOF"]
    return "\n".join(linhas) + "\n"

def prova():
    cont = [(0, 0), (8, 1), (11, 4), (9, 8), (4, 10), (1, 6)]
    am = [(2, 3, 0.0), (5, 5, 1.2), (8, 4, 1.8), (6, 8, 0.8), (3, 7, 0.4)]
    prem = {"fonte": "ensaio declarado", "data": "2026-12-27",
            "coef_vertedouro": 1.84, "folga_escavacao_m": 0.5}
    f = faixas_profundidade(cont, am, [(0, 0.5), (0.5, 1.0), (1.0, 1.5), (1.5, 2.5)])
    pf = perfil_profundidade(cont, am, ((1, 3), (10, 5)))
    bi = borda_infinita(6.0, 0.01, 1.2, prem)
    ca = cascata(1.2, 0.02, 0.8, prem)
    q = quantitativo(cont, am, prem)
    rc = recirculacao(q["volume_agua_m3"], 2, 12, ca["vazao_l_s"], prem)
    r = {"ensaio_declarado": True, "faixas": f, "perfil": pf, "borda_infinita": bi,
         "cascata": ca, "quantitativo": q, "recirculacao": rc,
         "rt": "vazio", "prefeitura": "NAO APROVADO",
         "sinapi": "por estado, preco fora do modulo"}
    r["hash"] = hashlib.sha256(json.dumps(r, sort_keys=True).encode()).hexdigest()[:16]
    return r

if __name__ == "__main__":
    print(json.dumps(prova(), indent=1, ensure_ascii=False))
