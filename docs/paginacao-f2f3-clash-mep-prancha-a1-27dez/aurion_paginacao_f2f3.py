"""Aurion BIM — paginação F2+F3 (27/12/2026, noite9).

F2: elevação por parede em prancha A1 com selo genérico declarado de
Lavras, caixa da prefeitura vazia NÃO APROVADO, RT vazio (0/21),
escala de elevação 1:100 (1:1 digital no JSON) e hash do modelo na folha.
F3: clash MEP nas fiadas — caixa de passagem, eletroduto e tubulação
declarados cruzam o retângulo de cada bloco da elevação F1; clash sem
furo/detalhe declarado, sobre canaleta de verga/contraverga, sobre
abertura ou MEP×MEP bloqueia nomeando parede/fiada/bloco. Bloco furado
com detalhe declarado continua contado e nomeado: a contagem reconciliada
da F1 (1.274 no golden) não muda em silêncio.
Cena leve P0 (atrás da tela): plano de instancing/batching/culling medido
no dado — contagem nunca depende do que está desenhado; fps NÃO medido
nesta rodada, declarado como tal (sem número de marketing sem livro).

Leis: software é ferramenta, veredito é do RT; SINAPI MG só candidato,
confirmado 0/147, preço proibido; golden 10x20 só unifamiliar popular
(LC 156/2008 Anexo III, LC 377/2018); modelo oficial do selo não
localizado = selo genérico declarado, nunca "aprovado pela prefeitura".
Determinístico, mm inteiros, stdlib.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter

from aurion_paginacao import RecusaPaginacao, modelo_golden, paginar

ESPESSURA_PAREDE_MM = 140  # da fixture declarada F1
ALTURA_BLOCO_MM = 200
TIPOS_MEP = {"caixa_passagem", "eletroduto", "tubulacao_hidraulica",
             "ponto_hidraulico"}


def mep_golden() -> list[dict]:
    """MEP do golden: premissas DECLARADAS de ensaio, sem dado de cliente.

    Dimensões são premissa nomeada (não catálogo, não projeto do RT);
    detalhe de furo é premissa de estudo — detalhe executivo é do RT.
    """
    premissa = ("PREMISSA DECLARADA de ensaio Aurion 27/12/2026 "
                "(não é catálogo de fabricante nem projeto do RT)")
    detalhe = ("furo com bloco furado contado e nomeado, premissa de estudo; "
               "detalhe executivo e graute/armação são do RT")
    return [
        {"id": "CX-ELET-01", "tipo": "caixa_passagem", "parede_id": "P-FRONTAL",
         "x_mm": 2850, "z_mm": 1100, "largura_mm": 100, "altura_mm": 100,
         "profundidade_mm": 60, "fonte": premissa, "data": "2026-12-27",
         "furo_declarado": True, "detalhe_declarado": detalhe},
        {"id": "ELET-VERT-01", "tipo": "eletroduto", "parede_id": "P-FRONTAL",
         "x_mm": 2887, "z_mm": 200, "largura_mm": 25, "altura_mm": 900,
         "profundidade_mm": 25, "fonte": premissa, "data": "2026-12-27",
         "furo_declarado": True, "detalhe_declarado": detalhe},
        {"id": "HID-HORIZ-01", "tipo": "tubulacao_hidraulica",
         "parede_id": "P-FUNDOS", "x_mm": 2000, "z_mm": 425,
         "largura_mm": 1600, "altura_mm": 75, "profundidade_mm": 75,
         "fonte": premissa, "data": "2026-12-27",
         "furo_declarado": True, "detalhe_declarado": detalhe},
        {"id": "PONTO-HID-01", "tipo": "ponto_hidraulico",
         "parede_id": "P-LATERAL-E", "x_mm": 5050, "z_mm": 450,
         "largura_mm": 100, "altura_mm": 100, "profundidade_mm": 60,
         "fonte": premissa, "data": "2026-12-27",
         "furo_declarado": True, "detalhe_declarado": detalhe},
    ]


def folha_a1() -> dict:
    """Folha F2: A1 de protocolo físico em Lavras (LC 425/2021), selo
    genérico declarado porque o modelo oficial não foi localizado."""
    return {
        "formato": "A1", "largura_mm": 841, "altura_mm": 594,
        "folha": "PAG-01/01", "revisao": "R00", "data": "2026-12-27",
        "escala_elevacoes": "1:100", "escala_digital": "1:1 (JSON)",
        "selo": "GENÉRICO DECLARADO — modelo oficial da Prefeitura de Lavras "
                "não localizado (busca pública 27/12/2026); trocar pelo "
                "oficial antes de protocolar",
        "proprietario": "", "endereco": "", "lote_quadra_bairro": "",
        "inscricao_cadastral": "", "rt": "", "rt_cobertura": "0/21",
        "projetista": "Cleber Dias, projetista (não RT)",
        "prefeitura": "AGUARDANDO PROTOCOLO/APROVAÇÃO — NÃO APROVADO",
        "protocolo": "", "dap": "", "alvara": "",
        "uso": "unifamiliar_popular", "lote": "10x20 m (200 m²)",
    }


def _intersecao(a_ini, a_fim, b_ini, b_fim):
    ini, fim = max(a_ini, b_ini), min(a_fim, b_fim)
    return fim - ini if fim > ini else 0


def _validar_mep(mep, elev_por_id):
    if mep.get("tipo") not in TIPOS_MEP:
        raise RecusaPaginacao(f"MEP {mep.get('id')}: tipo não declarado "
                              f"{mep.get('tipo')!r}")
    if not mep.get("fonte") or not mep.get("data"):
        raise RecusaPaginacao(
            f"MEP {mep['id']} sem fonte/data declaradas: dimensão não se "
            "chuta; recusa nomeando a ausência")
    elev = elev_por_id.get(mep.get("parede_id"))
    if elev is None:
        raise RecusaPaginacao(f"MEP {mep['id']}: parede "
                              f"{mep.get('parede_id')!r} não existe no modelo")
    if mep.get("parede_guid") and mep["parede_guid"] != elev["guid"]:
        raise RecusaPaginacao(
            f"MEP {mep['id']}: GUID da parede diverge do modelo federado "
            f"({mep['parede_guid']} != {elev['guid']}) — recusado")
    if mep["profundidade_mm"] > ESPESSURA_PAREDE_MM:
        raise RecusaPaginacao(
            f"MEP {mep['id']}: profundidade/diâmetro {mep['profundidade_mm']} mm "
            f"maior que a espessura declarada da parede "
            f"({ESPESSURA_PAREDE_MM} mm) — não cabe, recusa nomeada")
    if (mep["x_mm"] < 0 or mep["z_mm"] < 0
            or mep["x_mm"] + mep["largura_mm"] > elev["comprimento_mm"]
            or mep["z_mm"] + mep["altura_mm"] > elev["altura_mm"]):
        raise RecusaPaginacao(f"MEP {mep['id']} fora da parede "
                              f"{elev['parede_id']} — recusado")
    return elev


def detectar_clashes(pacote: dict, meps: list[dict]) -> list[dict]:
    """Cada interseção MEP×bloco vira um clash nomeado (parede/fiada/tipo)."""
    elev_por_id = {e["parede_id"]: e for e in pacote["elevacoes"]}
    clashes = []
    for mep in meps:
        elev = _validar_mep(mep, elev_por_id)
        mx0, mx1 = mep["x_mm"], mep["x_mm"] + mep["largura_mm"]
        mz0, mz1 = mep["z_mm"], mep["z_mm"] + mep["altura_mm"]
        for ab in elev["aberturas"]:
            if (_intersecao(mx0, mx1, ab["posicao_mm"],
                            ab["posicao_mm"] + ab["largura_mm"])
                    and _intersecao(mz0, mz1, ab["peitoril_mm"],
                                    ab["peitoril_mm"] + ab["altura_mm"])):
                clashes.append({
                    "mep_id": mep["id"], "parede_id": elev["parede_id"],
                    "parede_guid": elev["guid"], "fiada": None,
                    "bloco_tipo": None, "abertura_id": ab["id"],
                    "area_mm2": None, "estado": "bloqueante",
                    "motivo": f"cruza a abertura {ab['id']} — passagem pela "
                              "abertura não é furo em bloco; redesenhar"})
        for f in elev["fiadas"]:
            dz = _intersecao(mz0, mz1, f["cota_mm"],
                             f["cota_mm"] + ALTURA_BLOCO_MM)
            if not dz:
                continue
            for b in f["blocos"]:
                dx = _intersecao(mx0, mx1, b["posicao_mm"],
                                 b["posicao_mm"] + b["comprimento_mm"])
                if not dx:
                    continue
                if b["tipo"] == "canaleta":
                    estado, motivo = "bloqueante", (
                        f"cruza canaleta de {b['rotulo']} — verga/contraverga "
                        "não se fura sem projeto do RT; bloqueio nomeado")
                elif not mep.get("furo_declarado"):
                    estado, motivo = "bloqueante", (
                        "furo não declarado: clash MEP nomeado antes de "
                        "fechar a fiada; declarar furo+detalhe ou desviar")
                elif not mep.get("detalhe_declarado"):
                    estado, motivo = "bloqueante", (
                        "furo declarado sem detalhe declarado: bloqueia até "
                        "o detalhe (premissa/RT) ser nomeado")
                else:
                    estado, motivo = "resolvido_declarado", (
                        "bloco furado contado e nomeado; detalhe declarado "
                        "como premissa de estudo, executivo é do RT")
                clashes.append({
                    "mep_id": mep["id"], "mep_tipo": mep["tipo"],
                    "parede_id": elev["parede_id"],
                    "parede_guid": elev["guid"], "fiada": f["indice"],
                    "bloco_tipo": b["tipo"], "bloco_posicao_mm": b["posicao_mm"],
                    "rotulo": b["rotulo"], "area_mm2": dx * dz,
                    "estado": estado, "motivo": motivo})
    # MEP x MEP na mesma parede
    for i, a in enumerate(meps):
        for b in meps[i + 1:]:
            if a["parede_id"] != b["parede_id"]:
                continue
            dx = _intersecao(a["x_mm"], a["x_mm"] + a["largura_mm"],
                             b["x_mm"], b["x_mm"] + b["largura_mm"])
            dz = _intersecao(a["z_mm"], a["z_mm"] + a["altura_mm"],
                             b["z_mm"], b["z_mm"] + b["altura_mm"])
            if dx and dz:
                clashes.append({
                    "mep_id": a["id"], "mep_tipo": a["tipo"],
                    "parede_id": a["parede_id"], "fiada": None,
                    "bloco_tipo": None, "area_mm2": dx * dz,
                    "estado": "bloqueante",
                    "motivo": f"MEP×MEP: {a['id']} sobrepõe {b['id']} na "
                              "mesma parede — coordenar antes de fechar"})
    return clashes


def plano_cena_leve(pacote: dict, paredes_visiveis=None) -> dict:
    """P0 cena leve medido no dado (instancing/batching/culling/LOD).

    Custo medido = contagens do modelo; fps não medido nesta rodada.
    Culling muda o desenho, nunca o quantitativo.
    """
    por_tipo = pacote["quantitativo_por_tipo"]
    total = pacote["total_blocos"]
    visiveis = total
    if paredes_visiveis is not None:
        visiveis = sum(1 for b in pacote["lista_3d"]
                       if b["parede_id"] in paredes_visiveis)
    return {
        "tecnicas": [
            {"n": 14, "nome": "Instance scattering / instancing",
             "onde": "blocos da paginação, por tipo",
             "parametro": f"{len(por_tipo)} tipos, {total} instâncias, "
                          "GUID por elemento preservado no dado",
             "custo_medido_no_dado": f"draw calls ingênuo {total} → "
                                     f"instanciado {len(por_tipo)}",
             "como_desligar": "toggle instancing na demo; contagem não muda"},
            {"n": 21, "nome": "Draw-call batching",
             "onde": "lote por tipo de bloco, sem fundir GUID",
             "parametro": "1 lote/tipo na viewport; dado completo fora dela",
             "custo_medido_no_dado": f"{len(por_tipo)} lotes p/ {total} blocos",
             "como_desligar": "toggle batching; volta a 1 chamada/bloco"},
            {"n": 19, "nome": "Frustum culling",
             "onde": "paredes fora da câmera não desenham",
             "parametro": f"visíveis {visiveis}/{total} no recorte declarado",
             "custo_medido_no_dado": "quantitativo permanece "
                                     f"{total} com ou sem culling",
             "como_desligar": "toggle culling; desenho completo, mesma conta"},
            {"n": 22, "nome": "LOD / proxy leve",
             "onde": "proxy caixa na viewport, geometria completa no render",
             "parametro": "proxy = 12 triângulos/bloco (caixa)",
             "custo_medido_no_dado": f"{total * 12} triângulos de proxy "
                                     f"p/ {total} blocos",
             "como_desligar": "toggle proxy; render usa geometria completa"},
        ],
        "total_blocos": total, "por_tipo": por_tipo,
        "draw_calls_ingenuo": total,
        "draw_calls_instanciado": len(por_tipo),
        "triangulos_proxy": total * 12,
        "visiveis_no_recorte": visiveis,
        "quantitativo_independente_do_desenho": True,
        "fps": "NÃO MEDIDO nesta rodada (sem aparelho declarado) — "
               "nenhum número de fps entra em marketing",
        "dof_motion_blur_bloom_viewport": "desligados (viewport de projeto)",
    }


def _validar_folha(folha):
    if folha.get("formato") != "A1" or (folha.get("largura_mm"),
                                        folha.get("altura_mm")) != (841, 594):
        raise RecusaPaginacao(
            "folha F2 recusada: protocolo físico em Lavras é A1/A0 "
            "(LC 425/2021); A3 é só ensaio declarado, não prancha F2")
    if folha.get("escala_elevacoes") != "1:100":
        raise RecusaPaginacao("escala de elevação fora de 1:100 recusada "
                              "(digital 1:1 no JSON)")
    if "GENÉRICO DECLARADO" not in (folha.get("selo") or ""):
        raise RecusaPaginacao(
            "selo sem declaração de genérico recusado: modelo oficial da "
            "prefeitura não foi localizado; não fingir modelo oficial")
    for campo in ("rt", "protocolo", "dap", "alvara", "proprietario"):
        if folha.get(campo):
            raise RecusaPaginacao(
                f"campo {campo} preenchido pelo software: recusado "
                "(RT 0/21, caixa da prefeitura vazia NÃO APROVADO)")
    if "NÃO APROVADO" not in (folha.get("prefeitura") or ""):
        raise RecusaPaginacao("caixa da prefeitura sem NÃO APROVADO: recusado")


def fechar_f2f3(modelo=None, meps=None, folha=None) -> dict:
    """Fecha F2+F3 ou recusa nomeando o bloqueio; sem pacote parcial."""
    pacote = paginar(modelo or modelo_golden())  # F1: leis + reconciliação
    meps = mep_golden() if meps is None else meps
    folha = folha_a1() if folha is None else folha
    _validar_folha(folha)
    clashes = detectar_clashes(pacote, meps)
    bloqueantes = [c for c in clashes if c["estado"] == "bloqueante"]
    if bloqueantes:
        nomes = "; ".join(
            f"{c['mep_id']} em {c['parede_id']}"
            + (f" fiada {c['fiada']}" if c["fiada"] is not None else "")
            + f": {c['motivo']}" for c in bloqueantes[:6])
        raise RecusaPaginacao(
            f"{len(bloqueantes)} clash(es) MEP bloqueante(s) — pacote F2/F3 "
            f"recusado, sem ajuste silencioso. {nomes}")
    furados = Counter((c["parede_id"], c["fiada"], c["bloco_posicao_mm"])
                      for c in clashes)
    resultado = {
        "status": "ESTUDO/ENSAIO DECLARADO — NÃO APROVADO",
        "fatia": "F2 prancha A1 + F3 clash MEP nas fiadas (+ cena leve P0)",
        "hash_modelo_f1": pacote["hash_modelo"],
        "total_blocos": pacote["total_blocos"],
        "quantitativo_por_tipo": pacote["quantitativo_por_tipo"],
        "reconciliacao": pacote["reconciliacao"],
        "sinapi": pacote["sinapi"], "rt": "", "rt_cobertura": "0/21",
        "prefeitura": folha["prefeitura"],
        "folha": folha, "mep": meps, "clashes": clashes,
        "resumo_clash": {
            "elementos_mep": len(meps),
            "interseccoes_mep_bloco": len(clashes),
            "bloqueantes": 0,
            "resolvidos_declarados": len(clashes),
            "blocos_furados_contados": len(furados),
            "quantitativo_inalterado": True,
        },
        "cena_leve": plano_cena_leve(pacote),
        "elevacoes": pacote["elevacoes"],
    }
    base = {k: v for k, v in resultado.items() if k != "elevacoes"}
    resultado["hash_f2f3"] = hashlib.sha256(json.dumps(
        base, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    return resultado
