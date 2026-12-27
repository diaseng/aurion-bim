"""Aurion BIM — paginação F5: animação bloco por bloco (27/12/2026, noite11).

Sequência determinística atrás da tela congelada: mesma câmera, mesma seed
(sem jitter — seed registrada, nenhum sorteio), contador de cada frame
reconciliado com o modelo F1 (1.274 = 1.193 inteiros + 70 meios + 11
canaletas). Render local CPU (PIL), sem Colab. Instancing declarado por
tipo: no máximo 3 batches/draw calls (inteiro/meio/canaleta) por frame,
independente do nº de instâncias — desenho teórico do manifesto, fps NÃO
medido nem prometido. Fail-closed: hash do modelo divergente, ordem
duplicada, contador de frame adulterado ou preço presente recusam.
SINAPI candidato 0/147, RT 0/21, selo genérico, caixa NÃO APROVADO.
Software é ferramenta; veredito é do profissional habilitado.
"""
from __future__ import annotations

import hashlib
import io
import json
import math
from collections import Counter

from aurion_paginacao import RecusaPaginacao, modelo_golden, paginar

SEED = 20261227
PASSO_BLOCOS = 16
FPS_REPRODUCAO = 12  # cadência do arquivo GIF/MP4, NÃO fps de render medido
CAMERA = {"projecao": "isometrica_fixa", "azimute_graus": 45, "elevacao_graus": 30,
          "seed": SEED, "jitter": 0, "movimento": "nenhum (camera fixa)"}
HASH_MODELO_F1_ESPERADO = "ae46ddf7b98662a36e16dd9868aa3619588161ecaba9c469faa9cbb3f65c1171"
TIPOS = ("inteiro", "meio", "canaleta")


def _bloco_id(parede_guid, fiada, posicao_mm, tipo):
    bruto = f"{parede_guid}|{fiada}|{posicao_mm}|{tipo}"
    return hashlib.sha256(bruto.encode()).hexdigest()[:16]


def sequencia_blocos(modelo=None):
    """Ordem de assentamento declarada: fiada crescente (parede sobe junta),
    depois ordem das paredes do modelo, depois posição na fiada."""
    modelo = modelo or modelo_golden()
    pacote = paginar(modelo)  # herda fail-closed F1 (lei, RT, preço, catálogo)
    if pacote["hash_modelo"] != HASH_MODELO_F1_ESPERADO:
        raise RecusaPaginacao(
            f"hash do modelo {pacote['hash_modelo'][:12]}… diverge do F1 "
            f"{HASH_MODELO_F1_ESPERADO[:12]}…: animação recusada, sem recontar "
            "por cima de modelo diferente")
    eixos = {p["id"]: p["eixo"] for p in modelo["paredes"]}
    ordem_parede = {p["id"]: i for i, p in enumerate(modelo["paredes"])}
    blocos = []
    for elev in pacote["elevacoes"]:
        eixo = eixos[elev["parede_id"]]
        for fiada in elev["fiadas"]:
            for b in fiada["blocos"]:
                centro = b["posicao_mm"] + b["comprimento_mm"] / 2
                blocos.append({
                    "bloco_id": _bloco_id(elev["guid"], fiada["indice"],
                                          b["posicao_mm"], b["tipo"]),
                    "parede_id": elev["parede_id"], "parede_guid": elev["guid"],
                    "fiada": fiada["indice"], "tipo": b["tipo"],
                    "posicao_mm": b["posicao_mm"],
                    "comprimento_mm": b["comprimento_mm"], "altura_mm": 200,
                    "espessura_mm": 140,
                    "centro_mm": [eixo["inicio"][0] + eixo["direcao"][0] * centro,
                                  eixo["inicio"][1] + eixo["direcao"][1] * centro,
                                  fiada["cota_mm"] + 100],
                    "direcao": eixo["direcao"],
                    "_ordem": (fiada["indice"], ordem_parede[elev["parede_id"]],
                               b["posicao_mm"]),
                })
    blocos.sort(key=lambda x: x["_ordem"])
    ids = [b["bloco_id"] for b in blocos]
    if len(set(ids)) != len(ids):
        raise RecusaPaginacao("bloco duplicado na sequência: animação recusada")
    cont = Counter(b["tipo"] for b in blocos)
    if dict(sorted(cont.items())) != pacote["quantitativo_por_tipo"] or \
            len(blocos) != pacote["total_blocos"]:
        raise RecusaPaginacao(
            f"sequência diverge do modelo: {dict(cont)}/{len(blocos)} vs "
            f"{pacote['quantitativo_por_tipo']}/{pacote['total_blocos']}")
    for i, b in enumerate(blocos):
        b["ordem"] = i + 1
        del b["_ordem"]
    return pacote, blocos


def montar_frames(blocos, passo=PASSO_BLOCOS):
    if passo <= 0:
        raise RecusaPaginacao("passo de blocos por frame deve ser positivo")
    frames, visiveis = [], 0
    marcos = [0] + list(range(passo, len(blocos), passo)) + [len(blocos)]
    for idx, visiveis in enumerate(marcos):
        por_tipo = Counter(b["tipo"] for b in blocos[:visiveis])
        batches = {t: por_tipo.get(t, 0) for t in TIPOS if por_tipo.get(t, 0)}
        frames.append({
            "frame": idx, "blocos_visiveis": visiveis,
            "por_tipo": {t: por_tipo.get(t, 0) for t in TIPOS},
            "fiada_atual": blocos[visiveis - 1]["fiada"] if visiveis else None,
            "ultimo_bloco_id": blocos[visiveis - 1]["bloco_id"] if visiveis else None,
            "instancing": {"batches_por_tipo": batches,
                           "draw_calls": len(batches),
                           "instancias": visiveis},
        })
    return frames


def validar_frames(frames, blocos):
    """Reconcilia cada contador; 1 bloco divergente recusa o manifesto."""
    anterior = -1
    for f in frames:
        v = f["blocos_visiveis"]
        if v <= anterior and not (anterior == -1 and v == 0):
            raise RecusaPaginacao(f"frame {f['frame']}: contador não monotônico")
        esperado = Counter(b["tipo"] for b in blocos[:v])
        if f["por_tipo"] != {t: esperado.get(t, 0) for t in TIPOS} or \
                sum(f["por_tipo"].values()) != v:
            raise RecusaPaginacao(
                f"frame {f['frame']}: contador {f['por_tipo']} diverge da "
                f"sequência ({dict(esperado)} em {v} blocos) — manifesto recusado")
        if f["instancing"]["draw_calls"] > len(TIPOS) or \
                f["instancing"]["instancias"] != v:
            raise RecusaPaginacao(f"frame {f['frame']}: instancing divergente")
        anterior = v
    if frames[-1]["blocos_visiveis"] != len(blocos):
        raise RecusaPaginacao("último frame não fecha no total do modelo")
    return True


def hash_f5(blocos, frames):
    base = {"camera": CAMERA, "passo": PASSO_BLOCOS,
            "ordem": [b["bloco_id"] for b in blocos],
            "frames": [(f["frame"], f["blocos_visiveis"]) for f in frames]}
    return hashlib.sha256(json.dumps(base, sort_keys=True).encode()).hexdigest()


# ------------------------------------------------------------------ render
_CORES = {  # grafite/aço do Aurion; canaleta âmbar (Minerva) p/ leitura
    "inteiro": ((148, 163, 178), (104, 119, 135), (74, 86, 100)),
    "meio": ((186, 198, 210), (140, 154, 168), (102, 116, 130)),
    "canaleta": ((232, 176, 75), (196, 140, 48), (150, 104, 34)),
}
_W, _H, _ESCALA = 960, 540, 0.042


def _proj(x, y, z):
    dx, dy = x - 5000, y - 10000  # centro do lote 10x20
    return (480 + (dx - dy) * math.cos(math.radians(30)) * _ESCALA,
            345 + ((dx + dy) * 0.5 - z * 1.55) * _ESCALA)


def _cantos(b):
    dx, dy = b["direcao"]
    px, py = -dy, dx  # perpendicular (espessura)
    cx, cy, cz = b["centro_mm"]
    hl, he, ha = b["comprimento_mm"] / 2, b["espessura_mm"] / 2, b["altura_mm"] / 2
    pts = {}
    for sl in (-1, 1):
        for se in (-1, 1):
            for sa in (-1, 1):
                pts[(sl, se, sa)] = _proj(cx + dx * hl * sl + px * he * se,
                                          cy + dy * hl * sl + py * he * se,
                                          cz + ha * sa)
    return pts


def render_frame(blocos, visiveis, total):
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGB", (_W, _H), (24, 28, 33))
    d = ImageDraw.Draw(img)
    try:
        fonte = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 26)
        fonte_p = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
    except OSError:
        fonte = fonte_p = ImageFont.load_default()
    # chão do lote 10x20 (referência declarada, sem textura)
    chao = [_proj(0, 0, 0), _proj(10000, 0, 0), _proj(10000, 20000, 0), _proj(0, 20000, 0)]
    d.polygon(chao, fill=(34, 40, 47), outline=(90, 102, 115))
    # painter determinístico por profundidade; batches por tipo = instancing
    ordenados = sorted(blocos[:visiveis],
                       key=lambda b: (b["centro_mm"][0] + b["centro_mm"][1],
                                      b["fiada"], b["ordem"]))
    for b in ordenados:
        p = _cantos(b)
        topo, frente, lado = _CORES[b["tipo"]]
        d.polygon([p[(-1, 1, -1)], p[(1, 1, -1)], p[(1, 1, 1)], p[(-1, 1, 1)]],
                  fill=frente, outline=(24, 28, 33))
        d.polygon([p[(1, -1, -1)], p[(1, 1, -1)], p[(1, 1, 1)], p[(1, -1, 1)]],
                  fill=lado, outline=(24, 28, 33))
        d.polygon([p[(-1, -1, 1)], p[(1, -1, 1)], p[(1, 1, 1)], p[(-1, 1, 1)]],
                  fill=topo, outline=(24, 28, 33))
    fiada = blocos[visiveis - 1]["fiada"] + 1 if visiveis else 0
    d.text((28, 22), f"blocos {visiveis}/{total}", font=fonte, fill=(235, 238, 240))
    d.text((28, 58), f"fiada {fiada}/13 · câmera fixa · seed {SEED}",
           font=fonte_p, fill=(170, 180, 190))
    d.text((28, _H - 34), "ESTUDO DECLARADO — NÃO APROVADO · RT 0/21 · SINAPI 0/147",
           font=fonte_p, fill=(232, 176, 75))
    return img


def png_bytes(img):
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()
