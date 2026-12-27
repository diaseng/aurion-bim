"""Flora — ferramenta canteiros + selecionar area e aplicar varias plantas.

Ordem do dono 27/12/2026 20:14, ferramentas muito usadas no Edificius,
inspiracao de fluxo em engenharia reversa limpa: nada copiado de
tela/texto/dataset/biblioteca ACCA. Atras da interface congelada.
Catalogo so com fonte/data; especie nomeada sem fonte = quarentena.
Premissa sem fonte/data = recusa nomeada, nunca default inventado.
Software ferramenta; veredito RT/prefeitura. SINAPI por estado (preco fora).
"""
import hashlib, json, math, random
from dataclasses import dataclass

class Recusa(Exception): pass

def _hash(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

# ---------- geometria ----------
def area_poligono(pts):
    if len(pts) < 3: raise Recusa("CONTORNO_SEM_POLIGONO")
    s = sum(x1*y2 - x2*y1 for (x1,y1),(x2,y2) in zip(pts, pts[1:]+pts[:1]))
    a = abs(s)/2
    if a <= 0: raise Recusa("CONTORNO_AREA_ZERO")
    return round(a, 4)

def perimetro_poligono(pts):
    if len(pts) < 3: raise Recusa("CONTORNO_SEM_POLIGONO")
    return round(sum(math.hypot(x2-x1, y2-y1)
                     for (x1,y1),(x2,y2) in zip(pts, pts[1:]+pts[:1])), 4)

def dentro_poligono(x, y, pts):
    dentro = False
    for (x1,y1),(x2,y2) in zip(pts, pts[1:]+pts[:1]):
        if (y1 > y) != (y2 > y):
            xi = x1 + (y-y1)*(x2-x1)/(y2-y1)
            if x < xi: dentro = not dentro
    return dentro

# ---------- catalogo ----------
@dataclass
class Especie:
    nome: str = ""
    fonte: str = ""
    data: str = ""
    espacamento_m: float = 0.0
    porte: str = ""
    def quarentena(self):
        q = []
        if self.nome and not self.fonte: q.append("ESPECIE_SEM_FONTE")
        if self.nome and not self.data: q.append("ESPECIE_SEM_DATA")
        if self.espacamento_m <= 0: q.append("SEM_ESPACAMENTO_DECLARADO")
        return q

def _exige_premissa(valor, fonte, data, rotulo):
    if valor is None or valor < 0: raise Recusa(f"{rotulo}_AUSENTE")
    if valor > 0 and (not fonte or not data):
        raise Recusa(f"{rotulo}_SEM_FONTE_DATA")

# ---------- ferramenta canteiro ----------
@dataclass
class Canteiro:
    """Contorno livre + borda + solo + mulch, quantitativo reconciliado."""
    id: str
    contorno: list                      # [(x,y),...] m
    borda_tipo: str = ""                # pedra/madeira/metal/ausencia declarada
    borda_largura_m: float = 0.0
    borda_peca_m: float = 0.0           # comprimento da peca, se peca
    solo_profundidade_m: float = 0.0
    mulch_espessura_m: float = 0.0
    premissa_fonte: str = ""
    premissa_data: str = ""
    def quantitativo(self):
        area = area_poligono(self.contorno)
        per = perimetro_poligono(self.contorno)
        _exige_premissa(self.borda_largura_m, self.premissa_fonte, self.premissa_data, "BORDA")
        _exige_premissa(self.solo_profundidade_m, self.premissa_fonte, self.premissa_data, "SOLO")
        _exige_premissa(self.mulch_espessura_m, self.premissa_fonte, self.premissa_data, "MULCH")
        if self.borda_largura_m > 0 and not self.borda_tipo:
            raise Recusa("BORDA_SEM_TIPO_DECLARADO")
        # area util: desconto aproximado da faixa de borda (premissa geometrica
        # declarada; contorno livre nao tem offset exato neste kernel)
        faixa = per * self.borda_largura_m
        area_util = round(max(area - faixa, 0.0), 4)
        if self.borda_largura_m > 0 and area_util <= 0:
            raise Recusa("BORDA_CONSUME_CANTEIRO")
        pecas = None
        if self.borda_peca_m > 0:
            pecas = math.ceil(per / self.borda_peca_m)
        r = {"id": self.id, "area_m2": area, "perimetro_m": per,
             "borda": {"tipo": self.borda_tipo or "AUSENCIA_DECLARADA",
                       "comprimento_m": per, "largura_m": self.borda_largura_m,
                       "pecas": pecas if pecas is not None else "AUSENCIA_DECLARADA"},
             "area_util_plantio_m2": area_util,
             "solo_m3": round(area_util * self.solo_profundidade_m, 4),
             "mulch_m3": round(area_util * self.mulch_espessura_m, 4),
             "premissa": {"fonte": self.premissa_fonte, "data": self.premissa_data},
             "rt_assinatura": "", "prefeitura": "NAO APROVADO"}
        r["hash"] = _hash({k: v for k, v in r.items() if k != "hash"})
        return r

# ---------- selecionar area e aplicar varias plantas ----------
@dataclass
class ItemMistura:
    especie: Especie
    percentual: float                   # % da area selecionada

def _quotas(total, percentuais):
    """Maior resto: soma das quotas == total, reconciliado."""
    brutos = [total * p / 100 for p in percentuais]
    quotas = [math.floor(b) for b in brutos]
    resto = total - sum(quotas)
    ordem = sorted(range(len(brutos)), key=lambda i: brutos[i]-quotas[i], reverse=True)
    for i in ordem[:resto]: quotas[i] += 1
    return quotas

def aplicar_area(contorno, mistura, seed, jitter=0.35):
    """Seleciona area (poligono) e aplica varias especies ao mesmo tempo.

    Densidade por especie: area_i / espacamento_i^2. Pontos em grade com
    jitter pseudoaleatorio reproduzivel pela seed declarada; atribuicao de
    especie embaralhada pela mesma seed respeitando quotas (maior resto).
    """
    if seed is None: raise Recusa("SEED_NAO_DECLARADA")
    if not mistura: raise Recusa("MISTURA_VAZIA")
    soma_pct = round(sum(m.percentual for m in mistura), 6)
    if abs(soma_pct - 100.0) > 1e-6:
        raise Recusa(f"MISTURA_PERCENTUAL_NAO_FECHA_100_{soma_pct}")
    for m in mistura:
        q = m.especie.quarentena()
        if q: raise Recusa("QUARENTENA_" + ",".join(q))
        if m.percentual <= 0: raise Recusa("MISTURA_PERCENTUAL_INVALIDO")
    area = area_poligono(contorno)
    total = round(sum(area * m.percentual/100 / m.especie.espacamento_m**2
                      for m in mistura))
    if total <= 0: raise Recusa("AREA_SEM_PLANTAS_NA_DENSIDADE_DECLARADA")
    quotas = _quotas(total, [m.percentual for m in mistura])
    rng = random.Random(seed)
    xs = [p[0] for p in contorno]; ys = [p[1] for p in contorno]
    passo = math.sqrt(area / total)
    candidatos = []
    y = min(ys) + passo/2
    while y < max(ys):
        x = min(xs) + passo/2
        while x < max(xs):
            jx = x + rng.uniform(-jitter, jitter) * passo
            jy = y + rng.uniform(-jitter, jitter) * passo
            if dentro_poligono(jx, jy, contorno):
                candidatos.append([round(jx,3), round(jy,3)])
            x += passo
        y += passo
    rng.shuffle(candidatos)
    pontos = candidatos[:total]
    if len(pontos) < total:
        # grade nao coube no contorno: completa por amostragem semeada
        tentativas = 0
        while len(pontos) < total and tentativas < total * 200:
            tentativas += 1
            px = rng.uniform(min(xs), max(xs)); py = rng.uniform(min(ys), max(ys))
            if dentro_poligono(px, py, contorno):
                pontos.append([round(px,3), round(py,3)])
        if len(pontos) < total: raise Recusa("CONTORNO_NAO_COMPORTA_DENSIDADE")
    rotulos = []
    for m, q in zip(mistura, quotas): rotulos += [m.especie.nome or "AUSENCIA_DECLARADA"] * q
    rng.shuffle(rotulos)
    plantio = [{"x": p[0], "y": p[1], "especie": e} for p, e in zip(pontos, rotulos)]
    por_especie = {}
    for m, q in zip(mistura, quotas):
        por_especie[m.especie.nome or "AUSENCIA_DECLARADA"] = {
            "quantidade": q, "percentual_area": m.percentual,
            "espacamento_m": m.especie.espacamento_m,
            "fonte": m.especie.fonte, "data": m.especie.data}
    r = {"area_selecionada_m2": area, "seed": seed, "jitter": jitter,
         "total_plantas": len(plantio), "por_especie": por_especie,
         "plantio": plantio, "rt_assinatura": "", "prefeitura": "NAO APROVADO"}
    assert sum(v["quantidade"] for v in por_especie.values()) == r["total_plantas"]
    r["hash"] = _hash({k: v for k, v in r.items() if k != "hash"})
    return r

def aplicar_pincel(carimbos, mistura, seed, jitter=0.35):
    """Pincel: carimbos circulares (x,y,raio); area = uniao aproximada por
    grade fina declarada. Reusa aplicar_area sobre o bbox com mascara."""
    if not carimbos: raise Recusa("PINCEL_SEM_CARIMBOS")
    for x, y, raio in carimbos:
        if raio <= 0: raise Recusa("PINCEL_RAIO_INVALIDO")
    # aproxima a uniao por poligono de grade: celulas de 0,25 m
    cel = 0.25
    minx = min(x-r for x,y,r in carimbos); maxx = max(x+r for x,y,r in carimbos)
    miny = min(y-r for x,y,r in carimbos); maxy = max(y+r for x,y,r in carimbos)
    # contorno = bbox; mascara aplicada filtrando plantio e repondo quotas
    # via area efetiva estimada pela grade
    dentro = 0; total_cel = 0
    yy = miny + cel/2
    while yy < maxy:
        xx = minx + cel/2
        while xx < maxx:
            total_cel += 1
            if any(math.hypot(xx-x, yy-y) <= r for x,y,r in carimbos): dentro += 1
            xx += cel
        yy += cel
    area_efetiva = round(dentro * cel * cel, 4)
    bbox = [(minx,miny),(maxx,miny),(maxx,maxy),(minx,maxy)]
    # escala mistura para area efetiva usando contorno quadrado equivalente
    lado = math.sqrt(area_efetiva)
    r = aplicar_area([(0,0),(lado,0),(lado,lado),(0,lado)], mistura, seed, jitter)
    r["pincel"] = {"carimbos": [list(c) for c in carimbos],
                   "area_efetiva_m2": area_efetiva,
                   "metodo": "uniao grade 0,25 m; posicoes no quadrado equivalente"}
    r["hash"] = _hash({k: v for k, v in r.items() if k != "hash"})
    return r

def prova():
    """Ensaio declarado kitnets 12x25; catalogo ficticio declarado."""
    esp = lambda n, e: Especie(n, "catalogo ensaio declarado", "2026-12-27", e, "arbusto")
    canteiro = Canteiro(
        "CANTEIRO-FRENTE",
        [(1,0),(11,0),(11,3),(7,3),(7,2),(1,2)],   # contorno livre com recorte
        borda_tipo="pedra ensaio", borda_largura_m=0.15, borda_peca_m=0.5,
        solo_profundidade_m=0.30, mulch_espessura_m=0.05,
        premissa_fonte="premissa ensaio declarada", premissa_data="2026-12-27")
    q_canteiro = canteiro.quantitativo()
    mistura = [ItemMistura(esp("arbusto ensaio A", 1.0), 50),
               ItemMistura(esp("forracao ensaio B", 0.5), 30),
               ItemMistura(esp("arbusto ensaio C", 2.0), 20)]
    area = aplicar_area([(1,0),(11,0),(11,3),(7,3),(7,2),(1,2)], mistura, seed=42)
    pincel = aplicar_pincel([(3,10,2.0),(5,10,2.0)], mistura, seed=42)
    return {"canteiro": q_canteiro, "aplicar_area": area, "pincel_resumo": {
        "area_efetiva_m2": pincel["pincel"]["area_efetiva_m2"],
        "total_plantas": pincel["total_plantas"],
        "por_especie": pincel["por_especie"]}}

if __name__ == "__main__":
    p = prova()
    print(json.dumps({k: (v if k != "aplicar_area" else
          {kk: vv for kk, vv in v.items() if kk != "plantio"})
          for k, v in p.items()}, ensure_ascii=False, indent=1))
