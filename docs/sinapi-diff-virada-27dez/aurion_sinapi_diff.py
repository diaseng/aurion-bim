#!/usr/bin/env python3
"""Aurion BIM — diff entre meses SINAPI + prévia de virada (27/12/2026).

Fecha o elo que faltava no ciclo mensal: depois de ingerir a base nova
(API de autoextração), o dono/RT precisa saber O QUE MUDOU antes de a
virada valer — códigos que entraram/saíram, descrição/unidade que
mudou, preço que apareceu/sumiu por regime, movimento de preço em %
(mediana/percentis, maiores altas/baixas por código), encargos e
localidade, e o impacto na fila RT: quais de-paras confirmados seriam
suspensos na revalidação e quais candidatos da fila somem na base nova.

Contratos (mesmos das rodadas anteriores):
- SEM redistribuição: nenhuma saída leva preço. Movimento é só % por
  código e estatística agregada; código/descrição/unidade são os mesmos
  campos que a fila RT já exporta para decisão interna.
- Ausência nunca vira zero: preço que some é transição nomeada
  ("perdeu_preco"), nunca variação de -100%; preço que aparece é
  "ganhou_preco", nunca variação infinita.
- Prévia é dry-run puro: não grava, não suspende, não ativa versão.
  Suspensão de verdade só na ingestão/revalidação já existente, e
  reconfirmar é ato do RT — nunca automático.
- Fail-closed: UF divergente, mês regredindo ou fonte divergente
  recusam com motivo nomeado. Mesmo mês + hash novo = retificação
  (diff válido e rotulado); mesmo hash = diff zero declarado.
- Software é ferramenta: o diff informa, o RT decide.
"""
from __future__ import annotations

import csv
import io
from decimal import Decimal, InvalidOperation

import aurion_sinapi_elementos as el
import aurion_sinapi_mapeamento as mapa

SELO = el.SELO
REGIMES = el.REGIMES
TETO_LISTA = 200          # listas nomeadas têm teto + contagem total
TETO_MOVEDORES = 20


class RecusaDiff(ValueError):
    pass


def _dec(v):
    if v is None:
        return None
    try:
        return Decimal(str(v))
    except InvalidOperation:
        return None


def _percentil(ordenados, p):
    """Percentil por interpolação linear sobre Decimals ordenados."""
    if not ordenados:
        return None
    if len(ordenados) == 1:
        return ordenados[0]
    k = (len(ordenados) - 1) * Decimal(str(p))
    lo = int(k)
    hi = min(lo + 1, len(ordenados) - 1)
    frac = k - lo
    return ordenados[lo] + (ordenados[hi] - ordenados[lo]) * frac


def _fmt_pct(d):
    return None if d is None else str(d.quantize(Decimal("0.01")))


def _resumo_movimento(variacoes):
    """variacoes: lista de (chave, Decimal % ). Sem preço na saída."""
    if not variacoes:
        return {"comparados": 0, "subiram": 0, "cairam": 0,
                "estaveis": 0, "mediana_pct": None, "p10_pct": None,
                "p90_pct": None, "maiores_altas": [],
                "maiores_baixas": []}
    valores = sorted(v for _, v in variacoes)
    altas = sorted((x for x in variacoes if x[1] > 0),
                   key=lambda x: -x[1])[:TETO_MOVEDORES]
    baixas = sorted((x for x in variacoes if x[1] < 0),
                    key=lambda x: x[1])[:TETO_MOVEDORES]
    return {
        "comparados": len(variacoes),
        "subiram": sum(1 for v in valores if v > 0),
        "cairam": sum(1 for v in valores if v < 0),
        "estaveis": sum(1 for v in valores if v == 0),
        "mediana_pct": _fmt_pct(_percentil(valores, "0.5")),
        "p10_pct": _fmt_pct(_percentil(valores, "0.1")),
        "p90_pct": _fmt_pct(_percentil(valores, "0.9")),
        "maiores_altas": [{"chave": c, "variacao_pct": _fmt_pct(v)}
                          for c, v in altas],
        "maiores_baixas": [{"chave": c, "variacao_pct": _fmt_pct(v)}
                           for c, v in baixas],
    }


def _item(chave, r):
    return {"chave": chave, "codigo": r["codigo"],
            "tipo": el._TIPO_NOME[r["tipo"]],
            "descricao": r["descricao"], "unidade": r["unidade"]}


def diff_bases(antiga: dict, nova: dict) -> dict:
    """Diff determinístico entre duas bases ingeridas da MESMA UF.

    `antiga`/`nova`: dicts {manifesto, registros} de
    aurion_sinapi_uf.ingerir_zip_ufs. Retorna relatório sem preço.
    """
    ma, mn = antiga["manifesto"], nova["manifesto"]
    if ma["uf"] != mn["uf"]:
        raise RecusaDiff(
            f"UF divergente: {ma['uf']} ≠ {mn['uf']} — diff é por UF; "
            "preço de outra UF não entra nem como comparação silenciosa")
    if mn["mes"] < ma["mes"]:
        raise RecusaDiff(
            f"mês regredindo: {ma['mes']} -> {mn['mes']} recusado; "
            "diff anda para frente (retificação é mesmo mês, hash novo)")
    if ma.get("fonte") != mn.get("fonte"):
        raise RecusaDiff(
            f"fonte divergente: {ma.get('fonte')!r} ≠ "
            f"{mn.get('fonte')!r} — comparar só a mesma fonte oficial")
    ra, rn = antiga["registros"], nova["registros"]
    chaves_a, chaves_n = set(ra), set(rn)
    entraram = sorted(chaves_n - chaves_a)
    sairam = sorted(chaves_a - chaves_n)
    comuns = sorted(chaves_a & chaves_n)

    mud_desc, mud_unid, mud_origem = [], [], []
    transicoes = {reg: {"ganhou_preco": [], "perdeu_preco": [],
                         "manteve_com_preco": 0,
                         "manteve_sem_preco": 0}
                  for reg in REGIMES}
    variacoes = {reg: [] for reg in REGIMES}
    variacoes_tipo = {(reg, t): [] for reg in REGIMES
                      for t in ("C", "I")}
    pct_as_mudou = {reg: 0 for reg in REGIMES}
    for ch in comuns:
        a, n = ra[ch], rn[ch]
        if a["descricao"] != n["descricao"]:
            mud_desc.append({**_item(ch, n),
                             "descricao_anterior": a["descricao"]})
        if mapa.norm_unidade(a["unidade"]) != \
                mapa.norm_unidade(n["unidade"]):
            mud_unid.append({**_item(ch, n),
                             "unidade_anterior": a["unidade"]})
        if (a.get("origem_preco") or None) != \
                (n.get("origem_preco") or None):
            mud_origem.append({"chave": ch,
                               "de": a.get("origem_preco"),
                               "para": n.get("origem_preco")})
        for reg in REGIMES:
            pa, pn = _dec(a["precos"].get(reg)), _dec(n["precos"].get(reg))
            t = transicoes[reg]
            if pa is None and pn is not None:
                t["ganhou_preco"].append(ch)
            elif pa is not None and pn is None:
                t["perdeu_preco"].append(ch)
            elif pa is not None and pn is not None:
                t["manteve_com_preco"] += 1
                if pa > 0:
                    var = (pn - pa) / pa * 100
                    variacoes[reg].append((ch, var))
                    variacoes_tipo[(reg, a["tipo"])].append((ch, var))
            else:
                t["manteve_sem_preco"] += 1
            if _dec(a.get("pct_as", {}).get(reg)) != \
                    _dec(n.get("pct_as", {}).get(reg)):
                pct_as_mudou[reg] += 1

    def _lista(itens):
        return {"total": len(itens), "itens": itens[:TETO_LISTA],
                "truncado": len(itens) > TETO_LISTA}

    encargos_a = ma.get("encargos_sociais") or {}
    encargos_n = mn.get("encargos_sociais") or {}
    mesmo_arquivo = ma["sha256"] == mn["sha256"]
    return {
        "uf": ma["uf"],
        "de": {"mes": ma["mes"], "sha256": ma["sha256"],
               "registros": len(ra),
               "layout_fingerprint": ma.get("layout_fingerprint"),
               "localidade_coleta": ma.get("localidade_coleta")},
        "para": {"mes": mn["mes"], "sha256": mn["sha256"],
                 "registros": len(rn),
                 "layout_fingerprint": mn.get("layout_fingerprint"),
                 "localidade_coleta": mn.get("localidade_coleta")},
        "tipo_virada": ("mesmo_arquivo" if mesmo_arquivo else
                        "retificacao_mesmo_mes" if ma["mes"] == mn["mes"]
                        else "mes_novo"),
        "layout_mudou": ma.get("layout_fingerprint") !=
                        mn.get("layout_fingerprint"),
        "localidade_mudou": ma.get("localidade_coleta") !=
                            mn.get("localidade_coleta"),
        "encargos_sociais": {
            "de": encargos_a, "para": encargos_n,
            "mudou": encargos_a != encargos_n},
        "codigos": {
            "entraram": _lista([_item(c, rn[c]) for c in entraram]),
            "sairam": _lista([_item(c, ra[c]) for c in sairam]),
            "comuns": len(comuns)},
        "descricao_mudou": _lista(mud_desc),
        "unidade_mudou": _lista(mud_unid),
        "origem_preco_mudou": _lista(mud_origem),
        "preco_por_regime": {
            reg: {
                "ganhou_preco": _lista(
                    [{"chave": c} for c in transicoes[reg]["ganhou_preco"]]),
                "perdeu_preco": _lista(
                    [{"chave": c} for c in transicoes[reg]["perdeu_preco"]]),
                "manteve_com_preco":
                    transicoes[reg]["manteve_com_preco"],
                "manteve_sem_preco":
                    transicoes[reg]["manteve_sem_preco"],
                "movimento": _resumo_movimento(variacoes[reg]),
                "movimento_por_tipo": {
                    el._TIPO_NOME[t]: _resumo_movimento(
                        variacoes_tipo[(reg, t)])
                    for t in ("C", "I")},
                "pct_as_mudou": pct_as_mudou[reg],
            } for reg in REGIMES},
        "aviso": "diff interno sem preço: movimento é % por código e "
                 "estatística; ausência que aparece/some é transição "
                 "nomeada, nunca zero; veredito é do RT",
        "selo": SELO,
    }


def previa_impacto_fila(fila, nova: dict) -> dict:
    """Dry-run do impacto da base nova na fila RT da UF. NÃO grava.

    Espelha os motivos de suspensão de
    ServicoSinapi._revalidar_confirmados e lista candidatos da fila
    (não confirmados) cujo código some ou muda na base nova — para o RT
    ver o tamanho do trabalho antes de a virada valer.
    """
    import json as _json
    registros = nova["registros"]
    mes = nova["manifesto"]["mes"]
    suspensos_previstos, vigentes = [], 0
    candidatos_afetados = []
    for r in fila.db.execute(
            "SELECT elemento_id,estado,codigo,candidatos,registro "
            "FROM fila ORDER BY elemento_id"):
        if r["estado"] == "confirmado_vigente":
            registro = _json.loads(r["registro"])
            reg = registros.get(registro["codigo"])
            motivo = None
            if reg is None:
                motivo = (f"código {registro['codigo']} ausente na "
                          f"base {mes}")
            elif reg["descricao"] != registro.get(
                    "descricao_na_confirmacao") or \
                    mapa.norm_unidade(reg["unidade"]) != \
                    mapa.norm_unidade(
                        registro.get("unidade_na_confirmacao", "")):
                motivo = "descrição/unidade mudou na nova base"
            elif reg["precos"].get(
                    registro.get("regime_confirmado")) is None:
                motivo = ("sem preço no regime confirmado na nova "
                          "base — ausência na fonte")
            if motivo is None:
                vigentes += 1
            else:
                suspensos_previstos.append({
                    "elemento_id": r["elemento_id"],
                    "codigo": registro["codigo"], "motivo": motivo})
        elif r["candidatos"]:
            try:
                cands = _json.loads(r["candidatos"])
            except ValueError:
                continue
            sumiram = [c["chave"] for c in cands
                       if isinstance(c, dict) and c.get("chave")
                       and c["chave"] not in registros]
            if sumiram and len(sumiram) == len(
                    [c for c in cands if isinstance(c, dict)
                     and c.get("chave")]):
                candidatos_afetados.append({
                    "elemento_id": r["elemento_id"],
                    "estado": r["estado"],
                    "candidatos_que_somem": sumiram,
                    "efeito": "fica sem candidato na base nova — "
                              "volta para decisão do RT (receita/"
                              "ausência), nunca auto-substituído"})
            elif sumiram:
                candidatos_afetados.append({
                    "elemento_id": r["elemento_id"],
                    "estado": r["estado"],
                    "candidatos_que_somem": sumiram,
                    "efeito": "perde parte dos candidatos; restantes "
                              "seguem para decisão do RT"})
    return {
        "mes_base_nova": mes, "uf": nova["manifesto"]["uf"],
        "confirmados_vigentes_que_seguem": vigentes,
        "suspensos_previstos": suspensos_previstos,
        "candidatos_afetados": candidatos_afetados,
        "dry_run": True,
        "aviso": "prévia não grava nem suspende: suspensão acontece "
                 "na ingestão/revalidação; reconfirmar é ato do RT",
        "selo": SELO,
    }


def relatorio_virada_csv(diff: dict, previa: dict | None = None) -> str:
    """CSV interno da virada (sem preço) p/ o RT arquivar/conferir."""
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["secao", "chave", "codigo", "tipo", "descricao",
                "unidade", "detalhe"])
    w.writerow(["virada", diff["uf"], "", "",
                f"{diff['de']['mes']} -> {diff['para']['mes']}", "",
                f"tipo={diff['tipo_virada']}; "
                f"layout_mudou={diff['layout_mudou']}; "
                f"registros {diff['de']['registros']} -> "
                f"{diff['para']['registros']}"])
    for secao in ("entraram", "sairam"):
        for it in diff["codigos"][secao]["itens"]:
            w.writerow([f"codigo_{secao}", it["chave"], it["codigo"],
                        it["tipo"], it["descricao"], it["unidade"], ""])
    for it in diff["descricao_mudou"]["itens"]:
        w.writerow(["descricao_mudou", it["chave"], it["codigo"],
                    it["tipo"], it["descricao"], it["unidade"],
                    f"antes: {it['descricao_anterior']}"])
    for it in diff["unidade_mudou"]["itens"]:
        w.writerow(["unidade_mudou", it["chave"], it["codigo"],
                    it["tipo"], it["descricao"], it["unidade"],
                    f"antes: {it['unidade_anterior']}"])
    for reg, dados in diff["preco_por_regime"].items():
        mov = dados["movimento"]
        w.writerow(["movimento", reg, "", "", "", "",
                    f"comparados={mov['comparados']}; "
                    f"subiram={mov['subiram']}; "
                    f"cairam={mov['cairam']}; "
                    f"estaveis={mov['estaveis']}; "
                    f"mediana_pct={mov['mediana_pct']}; "
                    f"p10_pct={mov['p10_pct']}; "
                    f"p90_pct={mov['p90_pct']}"])
        for lado in ("maiores_altas", "maiores_baixas"):
            for m in mov[lado]:
                w.writerow([lado, m["chave"], "", "", "", "",
                            f"{reg}; variacao_pct={m['variacao_pct']}"])
        for trans in ("ganhou_preco", "perdeu_preco"):
            for it in dados[trans]["itens"]:
                w.writerow([trans, it["chave"], "", "", "", "", reg])
    if previa:
        for s in previa["suspensos_previstos"]:
            w.writerow(["suspenso_previsto", s["codigo"], "", "",
                        s["elemento_id"], "", s["motivo"]])
        for c in previa["candidatos_afetados"]:
            w.writerow(["candidatos_afetados",
                        ",".join(c["candidatos_que_somem"]), "", "",
                        c["elemento_id"], "", c["efeito"]])
    w.writerow(["selo", SELO, "", "", "", "", ""])
    return buf.getvalue()
