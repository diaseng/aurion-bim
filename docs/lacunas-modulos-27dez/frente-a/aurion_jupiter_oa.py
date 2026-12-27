"""Jupiter OA eletrico: ambiente -> circuito -> quantitativo reconciliado.

Engenharia reversa limpa de fluxo (playlist publica "Modelagem
Eletrica com AltoQi Builder", 6 modulos OA BIM, insumo do dono
27/12/2026): arquitetura -> pontos luz/tomadas -> circuitos/condutos
-> dimensionamento -> lista/quantitativo reconciliado -> prancha/clash.
Nenhuma tela, texto, dataset ou biblioteca AltoQi copiado; fluxo e
generico de projeto eletrico. Premissas declaradas de entrada,
fail-closed, selo ferramenta/RT vazio.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

SELO = {"ferramenta": "Aurion Jupiter OA", "rt": None,
        "veredito": "profissional habilitado"}


class Recusa(Exception):
    def __init__(self, codigo, detalhe):
        super().__init__(f"{codigo}: {detalhe}")
        self.codigo = codigo


@dataclass
class Ambiente:
    id: str
    unidade: str
    nome: str
    area_m2: float
    perimetro_m: float
    pontos_luz: int
    tomadas: int
    carga_tomada_w: float = 100.0  # premissa declarada
    carga_luz_w: float = 60.0      # premissa declarada
    uso_especifico_w: float = 0.0  # ex. chuveiro, premissa declarada


@dataclass
class Ponto:
    id: str
    ambiente_id: str
    tipo: str  # luz | tomada | tue
    carga_w: float
    x: float
    y: float
    circuito_id: str | None = None


def gerar_pontos(ambientes):
    """Arquitetura -> pontos. Posicoes deterministicas no perimetro
    esquematico do ambiente (premissa de lancamento, nao executivo)."""
    pontos = []
    for amb in ambientes:
        if amb.area_m2 <= 0 or amb.perimetro_m <= 0:
            raise Recusa("AMBIENTE_INVALIDO", amb.id)
        lado = math.sqrt(amb.area_m2)
        for i in range(amb.pontos_luz):
            pontos.append(Ponto(f"{amb.id}-L{i+1}", amb.id, "luz",
                                amb.carga_luz_w, lado / 2, lado / 2))
        for i in range(amb.tomadas):
            frac = (i + 1) / (amb.tomadas + 1)
            pontos.append(Ponto(f"{amb.id}-T{i+1}", amb.id, "tomada",
                                amb.carga_tomada_w, lado * frac, 0.0))
        if amb.uso_especifico_w > 0:
            pontos.append(Ponto(f"{amb.id}-TUE", amb.id, "tue",
                                amb.uso_especifico_w, lado, lado))
    return pontos


def atribuir_circuitos(pontos, ambientes, max_pontos_circuito=12,
                       tensao_v=220.0, corrente_max_a=20.0):
    """Pontos -> circuitos por unidade/tipo, respeitando tetos
    declarados. TUE sempre circuito dedicado."""
    if tensao_v <= 0 or corrente_max_a <= 0:
        raise Recusa("PREMISSA_INVALIDA", "tensao/corrente")
    unidade_de = {a.id: a.unidade for a in ambientes}
    circuitos = []
    grupos = {}
    for p in pontos:
        chave = (unidade_de[p.ambiente_id],
                 "tue" if p.tipo == "tue" else p.tipo)
        grupos.setdefault(chave, []).append(p)
    for (unidade, tipo), pts in sorted(grupos.items()):
        lote, carga = [], 0.0
        def fechar(lote, carga):
            cid = f"{unidade}-{tipo.upper()}-{len(circuitos)+1:02d}"
            for p in lote:
                p.circuito_id = cid
            circuitos.append({
                "id": cid, "unidade": unidade, "tipo": tipo,
                "pontos": [p.id for p in lote],
                "carga_w": round(carga, 2),
                "corrente_a": round(carga / tensao_v, 3),
                "tensao_v_premissa": tensao_v,
            })
        for p in pts:
            if tipo == "tue":
                fechar([p], p.carga_w)
                continue
            if lote and (len(lote) >= max_pontos_circuito or
                         (carga + p.carga_w) / tensao_v > corrente_max_a):
                fechar(lote, carga)
                lote, carga = [], 0.0
            lote.append(p)
            carga += p.carga_w
        if lote:
            fechar(lote, carga)
    return circuitos


def quantitativo_reconciliado(pontos, circuitos, ambientes,
                              comprimento_medio_trecho_m=4.0,
                              condutores_por_circuito=3):
    """Lista reconciliada: soma dos pontos == soma dos circuitos;
    divergencia = recusa, nunca ajuste silencioso."""
    if comprimento_medio_trecho_m <= 0:
        raise Recusa("PREMISSA_INVALIDA", "comprimento trecho")
    carga_pontos = sum(p.carga_w for p in pontos)
    carga_circuitos = sum(c["carga_w"] for c in circuitos)
    if abs(carga_pontos - carga_circuitos) > 0.01:
        raise Recusa("NAO_RECONCILIA",
                     f"pontos {carga_pontos} != circuitos {carga_circuitos}")
    sem_circuito = [p.id for p in pontos if not p.circuito_id]
    if sem_circuito:
        raise Recusa("PONTO_SEM_CIRCUITO", ",".join(sem_circuito))
    por_tipo = {}
    for p in pontos:
        por_tipo[p.tipo] = por_tipo.get(p.tipo, 0) + 1
    trechos = len(pontos)  # um trecho lancado por ponto, premissa
    conduto_m = trechos * comprimento_medio_trecho_m
    cabo_m = conduto_m * condutores_por_circuito
    return {
        "selo": SELO,
        "ambientes": len(ambientes),
        "pontos_total": len(pontos),
        "pontos_por_tipo": por_tipo,
        "circuitos": len(circuitos),
        "carga_total_w": round(carga_pontos, 2),
        "trechos_conduto": trechos,
        "conduto_m_premissa_trecho": round(conduto_m, 2),
        "cabo_m": round(cabo_m, 2),
        "disjuntores": len(circuitos),
        "reconciliado": True,
        "prova_numero_um_por_vez": (
            f"{len(pontos)} pontos em {len(ambientes)} ambientes -> "
            f"{len(circuitos)} circuitos -> {round(carga_pontos)} W "
            f"reconciliado ponto a ponto"),
    }


def clash_pontos(pontos, obstaculos, raio_m=0.15):
    """Prancha/clash: ponto dentro do raio de pilar/peca hidraulica
    declarada = clash nomeado, sem mover ponto sozinho."""
    clashes = []
    for p in pontos:
        for ob in obstaculos:
            d = math.hypot(p.x - ob["x"], p.y - ob["y"])
            if d < raio_m:
                clashes.append({"ponto": p.id, "obstaculo": ob["id"],
                                "distancia_m": round(d, 3)})
    return {"selo": SELO, "clashes": clashes, "total": len(clashes)}


def demo_kitnets(unidades=8):
    """Prova numero um por vez no programa da tela: 8 kitnets,
    ambientes tipo declarados (sala/quarto, cozinha, banho c/ chuveiro
    TUE premissa 5.500 W)."""
    ambientes = []
    for u in range(1, unidades + 1):
        un = f"UN{u}"
        ambientes += [
            Ambiente(f"{un}-SALA", un, "sala/quarto", 16.0, 16.0, 1, 4),
            Ambiente(f"{un}-COZ", un, "cozinha", 6.0, 10.0, 1, 3),
            Ambiente(f"{un}-BAN", un, "banho", 3.0, 7.0, 1, 1,
                     uso_especifico_w=5500.0),
        ]
    pontos = gerar_pontos(ambientes)
    circuitos = atribuir_circuitos(pontos, ambientes)
    quant = quantitativo_reconciliado(pontos, circuitos, ambientes)
    return {"ambientes": ambientes, "pontos": pontos,
            "circuitos": circuitos, "quantitativo": quant}
