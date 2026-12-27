"""Aurion — trelica de madeira / painel de fabrica (fila MiTek).

Engenharia reversa limpa de fluxo publico (geometria da trelica -> nos ->
barras -> chapas conectoras -> lista de corte -> folha de montagem/gabarito).
Nada copiado de tela/texto/dataset/biblioteca/formato proprietario; nenhuma
chapa, dente, capacidade ou tabela de terceiro embutida.

Regras da casa:
- Interface congelada: cobertura atras da tela, sem tocar UI.
- Chapa conectora so com premissa do RT declarada com fonte/data
  (dimensao, espessura, material, area minima por no). Sem premissa,
  recusa nomeada; o software nao dimensiona a ligacao nem da veredito.
- Verificacao estrutural, ligacao, ancoragem e contraventamento: RT.
  Normas citadas: NBR 7190:2022, NBR 16936:2023, SiNAT 005
  (citacao + premissa RT, nenhuma tabela paga transcrita).
- Preco fora do modulo: SINAPI sempre por estado no Saturno,
  BDI do perfil declarado, auditoria RT. Selo RT vazio,
  prefeitura NAO APROVADO.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import math
from dataclasses import dataclass, field

NORMAS_CITADAS = ["NBR 7190:2022", "NBR 16936:2023", "SiNAT 005"]
TIPOS = ("fink", "how", "pratt", "paralela")


class RecusaNomeada(ValueError):
    """Recusa com nome estavel; nunca clamp silencioso."""


def _guid(*partes) -> str:
    bruto = "|".join(str(p) for p in partes)
    return hashlib.sha256(bruto.encode("utf-8")).hexdigest()[:16]


def _premissa_ok(premissa, nome):
    if not premissa:
        raise RecusaNomeada(f"{nome}_SEM_PREMISSA_RT")
    if not premissa.get("fonte") or not premissa.get("data"):
        raise RecusaNomeada(f"{nome}_PREMISSA_SEM_FONTE_DATA")
    return premissa


@dataclass
class No:
    id: str
    x: float
    y: float
    tipo: str  # apoio | banzo_inferior | banzo_superior | cumeeira


@dataclass
class Barra:
    id: str
    papel: str  # banzo_superior | banzo_inferior | montante | diagonal
    no_a: str
    no_b: str
    comprimento_m: float
    angulo_graus: float
    secao_m: tuple
    guid: str = ""

    @property
    def volume_m3(self):
        return self.comprimento_m * self.secao_m[0] * self.secao_m[1]


@dataclass
class Chapa:
    no_id: str
    largura_m: float
    altura_m: float
    espessura_mm: float
    material: str
    lados: int = 2

    @property
    def area_m2(self):
        return self.largura_m * self.altura_m * self.lados


@dataclass
class Trelica:
    tipo: str
    vao_m: float
    altura_m: float
    paineis: int
    nos: list = field(default_factory=list)
    barras: list = field(default_factory=list)
    chapas: list = field(default_factory=list)
    premissa_chapa: dict = field(default_factory=dict)
    guid: str = ""

    def resumo(self, densidade_kg_m3=None, perda=None, repeticoes=1):
        vol = sum(b.volume_m3 for b in self.barras)
        lin = sum(b.comprimento_m for b in self.barras)
        r = {
            "tipo": self.tipo, "vao_m": self.vao_m, "altura_m": self.altura_m,
            "paineis": self.paineis, "nos": len(self.nos),
            "barras": len(self.barras), "chapas_nos": len(self.chapas),
            "metros_lineares": round(lin, 4), "volume_m3": round(vol, 6),
            "area_chapas_m2": round(sum(c.area_m2 for c in self.chapas), 4),
            "repeticoes": repeticoes,
            "volume_total_m3": round(vol * repeticoes, 6),
            "guid": self.guid, "normas_citadas": NORMAS_CITADAS,
            "selo_rt": "", "prefeitura": "NAO APROVADO",
            "veredito": "RT — software e ferramenta",
        }
        if perda is not None:
            if not (0 <= perda < 1):
                raise RecusaNomeada("PERDA_FORA_DA_FAIXA")
            r["volume_com_perda_m3"] = round(vol * (1 + perda), 6)
            r["perda_declarada"] = perda
        if densidade_kg_m3 is not None:
            if densidade_kg_m3 <= 0:
                raise RecusaNomeada("DENSIDADE_INVALIDA")
            r["massa_kg"] = round(vol * densidade_kg_m3, 4)
            r["densidade_declarada_kg_m3"] = densidade_kg_m3
        return r


def gerar_trelica(tipo, vao_m, altura_m, paineis, secao_banzo=(0.05, 0.15),
                  secao_alma=(0.05, 0.10), premissa_chapa=None):
    """Gera nos/barras/chapas. Chapa exige premissa RT fonte/data com
    largura_m, altura_m, espessura_mm, material e area_minima_no_m2."""
    if tipo not in TIPOS:
        raise RecusaNomeada(f"TIPO_TRELICA_DESCONHECIDO:{tipo}")
    if vao_m <= 0 or altura_m <= 0:
        raise RecusaNomeada("GEOMETRIA_INVALIDA")
    if paineis < 2 or paineis % 2:
        raise RecusaNomeada("PAINEIS_DEVEM_SER_PAR_MAIOR_IGUAL_2")
    for s in (secao_banzo, secao_alma):
        if len(s) != 2 or s[0] <= 0 or s[1] <= 0:
            raise RecusaNomeada("SECAO_INVALIDA")
    p = _premissa_ok(premissa_chapa, "CHAPA_CONECTORA")
    for campo in ("largura_m", "altura_m", "espessura_mm", "material",
                  "area_minima_no_m2"):
        if campo not in p:
            raise RecusaNomeada(f"CHAPA_PREMISSA_SEM_{campo.upper()}")
    if p["largura_m"] * p["altura_m"] * 2 < p["area_minima_no_m2"]:
        raise RecusaNomeada("CHAPA_AREA_ABAIXO_DO_MINIMO_RT")

    n = paineis
    dx = vao_m / n
    nos, barras = [], []

    def altura_em(i):
        if tipo == "paralela":
            return altura_m
        # perfil triangular (fink/how/pratt): sobe ate a cumeeira central
        return altura_m * (1 - abs(i - n / 2) / (n / 2))

    inf, sup = [], []
    for i in range(n + 1):
        tipo_no = "apoio" if i in (0, n) else "banzo_inferior"
        no = No(f"I{i}", round(i * dx, 6), 0.0, tipo_no)
        nos.append(no); inf.append(no)
    for i in range(n + 1):
        h = altura_em(i)
        if tipo != "paralela" and i in (0, n):
            sup.append(inf[i])  # banzo superior nasce no apoio
            continue
        tipo_no = "cumeeira" if i == n // 2 and tipo != "paralela" \
            else "banzo_superior"
        no = No(f"S{i}", round(i * dx, 6), round(h, 6), tipo_no)
        nos.append(no); sup.append(no)

    def barra(papel, a, b, secao):
        comp = math.hypot(b.x - a.x, b.y - a.y)
        if comp <= 0:
            raise RecusaNomeada("BARRA_COMPRIMENTO_ZERO")
        ang = math.degrees(math.atan2(abs(b.y - a.y), abs(b.x - a.x)))
        bid = f"B{len(barras) + 1:03d}"
        barras.append(Barra(bid, papel, a.id, b.id, round(comp, 6),
                            round(ang, 4), tuple(secao),
                            _guid(tipo, vao_m, altura_m, papel, a.id, b.id)))

    for i in range(n):
        barra("banzo_inferior", inf[i], inf[i + 1], secao_banzo)
        barra("banzo_superior", sup[i], sup[i + 1], secao_banzo)
    for i in range(1, n):
        if sup[i] is not inf[i]:
            barra("montante", inf[i], sup[i], secao_alma)
    for i in range(n):
        # diagonal do painel: pratt/fink descem ao centro; how sobe ao centro
        if tipo == "how":
            a, b = (sup[i], inf[i + 1]) if i < n // 2 else (inf[i], sup[i + 1])
        elif tipo == "paralela":
            a, b = inf[i], sup[i + 1]
        else:  # pratt e fink simplificado
            a, b = (inf[i], sup[i + 1]) if i < n // 2 else (sup[i], inf[i + 1])
        if a is not b:
            barra("diagonal", a, b, secao_alma)
    if tipo == "fink":
        # subdiagonais do W: meio do banzo superior ao no inferior seguinte
        for i in range(0, n, 2):
            meio = No(f"M{i}", round((sup[i].x + sup[i + 1].x) / 2, 6),
                      round((sup[i].y + sup[i + 1].y) / 2, 6), "banzo_superior")
            nos.append(meio)
            barra("diagonal", meio, inf[i + 1], secao_alma)

    # chapa em todo no com 2+ barras ligadas (premissa RT, 2 lados)
    ligacoes = {}
    for b in barras:
        ligacoes[b.no_a] = ligacoes.get(b.no_a, 0) + 1
        ligacoes[b.no_b] = ligacoes.get(b.no_b, 0) + 1
    chapas = [Chapa(no.id, p["largura_m"], p["altura_m"], p["espessura_mm"],
                    p["material"])
              for no in nos if ligacoes.get(no.id, 0) >= 2]

    t = Trelica(tipo, vao_m, altura_m, paineis, nos, barras, chapas, dict(p))
    t.guid = _guid(tipo, vao_m, altura_m, paineis,
                   [b.guid for b in barras])
    return t


def lista_corte(trelica: Trelica, repeticoes=1):
    """Agrupa secao+papel+comprimento+angulo; reconcilia com as barras."""
    if repeticoes < 1:
        raise RecusaNomeada("REPETICOES_INVALIDAS")
    grupos = {}
    for b in trelica.barras:
        chave = (b.papel, b.secao_m, b.comprimento_m, b.angulo_graus)
        g = grupos.setdefault(chave, {"papel": b.papel,
                                      "secao_m": list(b.secao_m),
                                      "comprimento_m": b.comprimento_m,
                                      "angulo_corte_graus": b.angulo_graus,
                                      "quantidade": 0, "barras": []})
        g["quantidade"] += repeticoes
        g["barras"].append(b.id)
    linhas = sorted(grupos.values(),
                    key=lambda g: (g["papel"], -g["comprimento_m"]))
    total = sum(g["quantidade"] for g in linhas)
    assert total == len(trelica.barras) * repeticoes
    return linhas


def lista_corte_csv(trelica: Trelica, repeticoes=1) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["papel", "secao_m", "comprimento_m", "angulo_corte_graus",
                "quantidade", "barras"])
    for g in lista_corte(trelica, repeticoes):
        w.writerow([g["papel"], "x".join(str(s) for s in g["secao_m"]),
                    g["comprimento_m"], g["angulo_corte_graus"],
                    g["quantidade"], " ".join(g["barras"])])
    return buf.getvalue()


def folha_montagem(trelica: Trelica, espacamento_m=None,
                   premissa_contraventamento=None):
    """Sequencia de montagem em gabarito + pontos de gabarito (nos).
    Contraventamento/ancoragem so com premissa RT; sem ela, ausencia
    declarada — nunca inventado."""
    passos = [
        "1. Conferir gabarito pelos pontos de no (x,y) e esquadro do vao",
        "2. Posicionar banzos inferior e superior, conferir cumeeira/apoios",
        "3. Posicionar montantes e diagonais pela lista de corte (GUID)",
        "4. Aplicar chapas conectoras dos dois lados nos nos listados, "
        "conforme premissa do RT (fonte/data registradas)",
        "5. Conferir geometria final contra o resumo e registrar hash",
    ]
    folha = {
        "trelica_guid": trelica.guid, "tipo": trelica.tipo,
        "pontos_gabarito": [{"no": no.id, "x_m": no.x, "y_m": no.y,
                             "tipo": no.tipo} for no in trelica.nos],
        "nos_com_chapa": [c.no_id for c in trelica.chapas],
        "passos": passos, "selo_rt": "", "prefeitura": "NAO APROVADO",
    }
    if espacamento_m is not None:
        if espacamento_m <= 0:
            raise RecusaNomeada("ESPACAMENTO_INVALIDO")
        folha["espacamento_declarado_m"] = espacamento_m
    if premissa_contraventamento:
        _premissa_ok(premissa_contraventamento, "CONTRAVENTAMENTO")
        folha["contraventamento"] = dict(premissa_contraventamento)
    else:
        folha["contraventamento"] = "AUSENCIA_DECLARADA_SEM_PREMISSA_RT"
    folha["hash"] = _guid(json.dumps(folha, sort_keys=True, default=str))
    return folha


PREMISSA_ENSAIO = {
    "largura_m": 0.15, "altura_m": 0.20, "espessura_mm": 1.0,
    "material": "aco galvanizado (ensaio declarado)",
    "area_minima_no_m2": 0.05,
    "fonte": "premissa de ensaio declarada — nao e tabela de fabricante",
    "data": "2026-12-27",
}

if __name__ == "__main__":
    t = gerar_trelica("fink", 8.0, 2.0, 8, premissa_chapa=PREMISSA_ENSAIO)
    print(json.dumps(t.resumo(densidade_kg_m3=600, perda=0.10,
                              repeticoes=9), indent=2, ensure_ascii=False))
