#!/usr/bin/env python3
"""Aurion BIM — materiais extras oficiais CAIXA/SINAPI como referência.

O ZIP mensal oficial traz 4 arquivos; até aqui só a planilha de
Referência (preços por UF) era ingerida e o resto era descartado.
Este módulo ingere os extras como REFERÊNCIA TÉCNICA atrás da tela
congelada, sem redistribuir tabela de preços:

- Analítico de composições (aba "Analítico" da Referência): estrutura
  da composição — itens, tipo, coeficiente e situação. A aba
  "Analítico com Custo" é recusada por desenho (custo não entra aqui;
  preço só no orçamento com de-para confirmado do RT).
- Famílias e coeficientes: família homogênea do insumo e coeficiente
  de representatividade (CR) por UF — explica a origem CR do preço,
  não é preço.
- Porcentagem de mão de obra: %MO da composição por UF e regime —
  insumo de análise do RT (encargos/BDI), não é preço.
- Manutenções do mês: códigos alterados/criados/excluídos — sinal
  para o RT na virada, ao lado do diff entre meses.
- Aferição AF_MM/AAAA extraída da descrição da composição (caderno
  técnico de referência nomeado; nenhum caderno é baixado nem
  redistribuído — ausência declarada).

Fail-closed: mês divergente entre arquivos recusa; layout sem
cabeçalho reconhecido recusa nomeado; arquivo extra ausente vira
ausência declarada no manifesto (não inventa, não bloqueia o resto).
Coeficiente/%MO ausente na UF é ausência, nunca zero. Stdlib apenas.
"""
from __future__ import annotations

import hashlib
import io
import re
import zipfile
from decimal import Decimal, InvalidOperation

import aurion_sinapi_elementos as el
import sinapi_connector as conn

SELO = el.SELO
UFS = sorted(conn.UFS)
_AF = re.compile(r"\bAF_(\d{2})/(\d{4})\b")


class RecusaExtras(ValueError):
    pass


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _dec(v):
    if v is None or str(v).strip() == "":
        return None
    try:
        d = Decimal(str(v).strip().replace(",", "."))
    except InvalidOperation:
        return None
    return d if d.is_finite() else None


def _cel(linha, j):
    return str(linha[j]).strip() if j < len(linha) and linha[j] is not None else ""


def _cabecalho(linhas, obrigatorias):
    """(índice, {nome_norm: coluna}) da 1ª linha com as colunas pedidas."""
    for i, linha in enumerate(linhas[:30]):
        mapa = {}
        for j, cel in enumerate(linha):
            nome = conn._norm(str(cel)).replace("\n", " ")
            nome = re.sub(r"\s+", " ", nome).strip()
            if nome and nome not in mapa:
                mapa[nome] = j
        if all(any(o in nome for nome in mapa) for o in obrigatorias):
            return i, mapa
    raise RecusaExtras(
        f"cabeçalho {obrigatorias} não reconhecido nas 30 primeiras "
        "linhas — layout mudou: parar e remapear, sem chute")


def _col(mapa, trecho):
    for nome, j in mapa.items():
        if trecho in nome:
            return j
    raise RecusaExtras(f"coluna {trecho!r} ausente — layout recusado")


def _cols_uf(linha):
    return {str(c).strip().upper(): j for j, c in enumerate(linha)
            if str(c).strip().upper() in conn.UFS}


def _abrir_xlsx(data: bytes):
    zf = zipfile.ZipFile(io.BytesIO(data))
    return zf, dict(el._abas_do_workbook(zf)), el._compartilhadas(zf)


def _linhas(zf, caminho, comp):
    return list(el._linhas_xlsx_stream(zf, caminho, comp))


def _mes(linhas, rotulo):
    mes = el._mes_do_titulo(linhas)
    if not mes:
        raise RecusaExtras(f"{rotulo}: mês de referência não localizado "
                           "no título — recusado, sem chute")
    return mes


# ------------------------------------------------------------ analítico
def _parse_analitico(linhas):
    i, mapa = _cabecalho(linhas, ["codigo da composicao", "coeficiente"])
    c_grupo, c_comp = _col(mapa, "grupo"), _col(mapa, "codigo da composicao")
    c_tipo, c_item = _col(mapa, "tipo item"), _col(mapa, "codigo do item")
    c_desc, c_un = _col(mapa, "descricao"), _col(mapa, "unidade")
    c_coef, c_sit = _col(mapa, "coeficiente"), _col(mapa, "situacao")
    comps, atual = {}, None
    for linha in linhas[i + 1:]:
        cod_comp = _cel(linha, c_comp)
        if not cod_comp.isdigit():
            continue
        if _cel(linha, c_tipo) == "" and _cel(linha, c_item) == "":
            desc = _cel(linha, c_desc)
            m = _AF.search(desc)
            atual = {"codigo": cod_comp, "grupo": _cel(linha, c_grupo),
                     "descricao": desc, "unidade": _cel(linha, c_un),
                     "situacao": _cel(linha, c_sit),
                     "afericao": f"AF_{m.group(1)}/{m.group(2)}" if m else None,
                     "itens": []}
            comps[cod_comp] = atual
            continue
        if atual is None or atual["codigo"] != cod_comp:
            raise RecusaExtras(
                f"analítico: item da composição {cod_comp} sem linha-"
                "cabeçalho anterior — layout recusado")
        coef = _dec(_cel(linha, c_coef))
        atual["itens"].append({
            "tipo": _cel(linha, c_tipo), "codigo": _cel(linha, c_item),
            "descricao": _cel(linha, c_desc), "unidade": _cel(linha, c_un),
            "coeficiente": str(coef) if coef is not None else None,
            "situacao": _cel(linha, c_sit)})
    if not comps:
        raise RecusaExtras("analítico sem composições — layout recusado")
    return comps


# -------------------------------------------------------------- famílias
def _parse_familias(linhas):
    i, mapa = _cabecalho(linhas, ["codigo da familia", "codigo do insumo"])
    ufs = _cols_uf(linhas[i])
    if len(ufs) < 2:
        raise RecusaExtras("famílias: colunas de UF não localizadas")
    c_fam = _col(mapa, "codigo da familia")
    c_ins = _col(mapa, "codigo do insumo")
    c_desc, c_un = _col(mapa, "descricao"), _col(mapa, "unidade")
    c_cat = _col(mapa, "categoria")
    insumos, familias = {}, set()
    for linha in linhas[i + 1:]:
        cod = _cel(linha, c_ins)
        if not cod.isdigit():
            continue
        fam = _cel(linha, c_fam)
        familias.add(fam)
        insumos[cod] = {
            "codigo_insumo": cod, "codigo_familia": fam,
            "descricao": _cel(linha, c_desc), "unidade": _cel(linha, c_un),
            "categoria": _cel(linha, c_cat),
            "coeficientes_uf": {
                uf: (str(d) if (d := _dec(_cel(linha, j))) is not None
                     else None) for uf, j in sorted(ufs.items())}}
    if not insumos:
        raise RecusaExtras("famílias sem insumos — layout recusado")
    return {"insumos": insumos, "familias": len(familias),
            "ufs": sorted(ufs)}


# ---------------------------------------------------------- mão de obra
def _parse_mao_de_obra(abas_linhas):
    """abas_linhas: {regime: linhas}. %MO por composição/UF/regime."""
    por_regime = {}
    for regime, linhas in abas_linhas.items():
        i, mapa = _cabecalho(linhas, ["codigo da composicao"])
        ufs = _cols_uf(linhas[i])
        if len(ufs) < 2:
            raise RecusaExtras(f"mão de obra {regime}: UFs não localizadas")
        c_cod = _col(mapa, "codigo da composicao")
        c_grupo, c_un = _col(mapa, "grupo"), _col(mapa, "unidade")
        comps = {}
        for linha in linhas[i + 1:]:
            cod = _cel(linha, c_cod)
            if not cod.isdigit():
                continue
            comps[cod] = {
                "codigo": cod, "grupo": _cel(linha, c_grupo),
                "unidade": _cel(linha, c_un),
                "pct_mo_uf": {
                    uf: (str(d) if (d := _dec(_cel(linha, j))) is not None
                         else None) for uf, j in sorted(ufs.items())}}
        if not comps:
            raise RecusaExtras(f"mão de obra {regime} vazia — recusado")
        por_regime[regime] = comps
    return por_regime


# ----------------------------------------------------------- manutenções
def _parse_manutencoes(linhas):
    i, mapa = _cabecalho(linhas, ["referencia", "manutencao"])
    c_ref, c_tipo = _col(mapa, "referencia"), _col(mapa, "tipo")
    c_cod, c_desc = _col(mapa, "codigo"), _col(mapa, "descricao")
    c_man = _col(mapa, "manutencao")
    itens, por_codigo = [], {}
    for linha in linhas[i + 1:]:
        cod = _cel(linha, c_cod)
        if not cod.isdigit():
            continue
        item = {"referencia": _cel(linha, c_ref), "tipo": _cel(linha, c_tipo),
                "codigo": cod, "descricao": _cel(linha, c_desc),
                "manutencao": _cel(linha, c_man)}
        itens.append(item)
        por_codigo.setdefault(cod, []).append(item)
    return {"itens": itens, "por_codigo": por_codigo}


# -------------------------------------------------------------- ingestão
def ingerir_extras_zip(nome: str, data: bytes) -> dict:
    """Extras do ZIP mensal oficial. Referência sem preço; mês único."""
    if not zipfile.is_zipfile(io.BytesIO(data)):
        raise RecusaExtras("arquivo não é ZIP — esperado o ZIP mensal "
                           "oficial CAIXA/SINAPI")
    with zipfile.ZipFile(io.BytesIO(data)) as outer:
        nomes = outer.namelist()
        arquivos = {n: outer.read(n) for n in nomes
                    if n.lower().endswith(".xlsx")}
    if not arquivos:
        raise RecusaExtras("ZIP sem planilhas XLSX — layout recusado")

    def achar(trecho):
        hits = [n for n in arquivos if trecho in conn._norm(n)]
        return hits[0] if len(hits) == 1 else None

    manifesto = {"arquivo_zip": nome, "sha256_zip": _sha(data),
                 "arquivos": {}, "ausencias": []}
    meses = {}
    extras = {"manifesto": manifesto}

    # Referência: só a aba Analítico (sem custo). "com Custo" recusada.
    ref = achar("referencia")
    if ref is None:
        manifesto["ausencias"].append(
            "planilha de Referência ausente/ambígua — analítico não ingerido")
        extras["analitico"] = {}
    else:
        manifesto["arquivos"][ref] = _sha(arquivos[ref])
        zf, abas, comp = _abrir_xlsx(arquivos[ref])
        with zf:
            alvo = [a for a in abas
                    if conn._norm(a) == "analitico"]
            if not alvo:
                manifesto["ausencias"].append(
                    "aba Analítico ausente na Referência — declarado")
                extras["analitico"] = {}
            else:
                linhas = _linhas(zf, abas[alvo[0]], comp)
                meses["analitico"] = _mes(linhas, "analítico")
                extras["analitico"] = _parse_analitico(linhas)

    fam = achar("familias")
    if fam is None:
        manifesto["ausencias"].append(
            "relatório de famílias/coeficientes ausente — declarado")
        extras["familias"] = {"insumos": {}, "familias": 0, "ufs": []}
    else:
        manifesto["arquivos"][fam] = _sha(arquivos[fam])
        zf, abas, comp = _abrir_xlsx(arquivos[fam])
        with zf:
            linhas = _linhas(zf, next(iter(abas.values())), comp)
        meses["familias"] = _mes(linhas, "famílias")
        extras["familias"] = _parse_familias(linhas)

    mo = achar("mao_de_obra") or achar("mao de obra")
    if mo is None:
        manifesto["ausencias"].append(
            "relatório de % mão de obra ausente — declarado")
        extras["mao_de_obra"] = {}
    else:
        manifesto["arquivos"][mo] = _sha(arquivos[mo])
        zf, abas, comp = _abrir_xlsx(arquivos[mo])
        abas_linhas = {}
        with zf:
            for titulo, caminho in abas.items():
                norm = conn._norm(titulo)
                regime = ("sem_desoneracao" if "sem desoneracao" in norm
                          else "com_desoneracao" if "com desoneracao" in norm
                          else None)
                if regime is None:
                    raise RecusaExtras(
                        f"mão de obra: aba {titulo!r} sem regime no "
                        "título — recusado, sem chute")
                linhas = _linhas(zf, caminho, comp)
                meses[f"mao_de_obra_{regime}"] = _mes(linhas, "mão de obra")
                abas_linhas[regime] = linhas
        extras["mao_de_obra"] = _parse_mao_de_obra(abas_linhas)

    man = achar("manutenc")
    if man is None:
        manifesto["ausencias"].append(
            "relatório de manutenções ausente — declarado")
        extras["manutencoes"] = {"itens": [], "por_codigo": {}}
    else:
        manifesto["arquivos"][man] = _sha(arquivos[man])
        zf, abas, comp = _abrir_xlsx(arquivos[man])
        with zf:
            linhas = _linhas(zf, next(iter(abas.values())), comp)
        meses["manutencoes"] = _mes(linhas, "manutenções")
        extras["manutencoes"] = _parse_manutencoes(linhas)

    distintos = sorted(set(meses.values()))
    if len(distintos) > 1:
        raise RecusaExtras(
            f"mês divergente entre extras {meses} — recusado: extras "
            "de meses diferentes não se misturam")
    manifesto["mes"] = distintos[0] if distintos else None
    manifesto["meses_por_arquivo"] = meses
    manifesto["contagens"] = {
        "composicoes_analitico": len(extras["analitico"]),
        "itens_analitico": sum(len(c["itens"])
                               for c in extras["analitico"].values()),
        "com_afericao_af": sum(1 for c in extras["analitico"].values()
                               if c["afericao"]),
        "insumos_familias": len(extras["familias"]["insumos"]),
        "familias": extras["familias"]["familias"],
        "composicoes_mao_de_obra": {
            r: len(c) for r, c in extras["mao_de_obra"].items()},
        "manutencoes": len(extras["manutencoes"]["itens"])}
    manifesto["cadernos_tecnicos"] = (
        "aferição AF_MM/AAAA nomeada por composição a partir da "
        "descrição oficial; caderno técnico em si não baixado nem "
        "redistribuído — ausência declarada, consulta no canal oficial")
    manifesto["aviso"] = ("referência técnica sem preço: coeficiente, "
                          "%MO e estrutura não precificam; preço só no "
                          "orçamento com de-para confirmado do RT")
    manifesto["selo"] = SELO
    return extras


# -------------------------------------------------------------- consultas
def resumo(extras: dict) -> dict:
    return {"manifesto": extras["manifesto"], "selo": SELO}


def composicao_analitica(extras: dict, codigo: str, *,
                         expandir: bool = False) -> dict:
    cod = str(codigo).strip()
    comp = extras["analitico"].get(cod)
    if comp is None:
        return {"codigo": cod, "ausencia": "composição não consta no "
                "analítico do mês ingerido — ausência declarada, "
                "nunca estrutura inventada", "selo": SELO}
    saida = {"composicao": comp, "mes": extras["manifesto"]["mes"],
             "selo": SELO}
    if expandir:
        saida["expansao_insumos"] = _expandir(extras, cod)
    return saida


def _expandir(extras, cod, *, teto_nos=2000):
    """Insumos-folha por unidade da composição (coeficientes
    multiplicados). Ciclo e teto são recusas nomeadas, sem clamp."""
    folhas, nos = {}, [0]

    def descer(codigo, fator, trilha):
        if codigo in trilha:
            raise RecusaExtras(
                f"ciclo no analítico: {' -> '.join(trilha + [codigo])} "
                "— recusado")
        comp = extras["analitico"].get(codigo)
        if comp is None:
            chave = ("COMPOSICAO_AUSENTE", codigo)
            folhas[chave] = folhas.get(chave, Decimal(0)) + fator
            return
        for item in comp["itens"]:
            nos[0] += 1
            if nos[0] > teto_nos:
                raise RecusaExtras(
                    f"expansão acima do teto de {teto_nos} nós — "
                    "recusado, sem truncar em silêncio")
            coef = _dec(item["coeficiente"])
            if coef is None:
                chave = ("SEM_COEFICIENTE", item["codigo"])
                folhas[chave] = folhas.get(chave, Decimal(0)) + fator
                continue
            if item["tipo"] == "COMPOSICAO":
                descer(item["codigo"], fator * coef, trilha + [codigo])
            else:
                chave = (item["tipo"], item["codigo"], item["unidade"])
                folhas[chave] = folhas.get(chave, Decimal(0)) + fator * coef

    descer(cod, Decimal(1), [])
    return [{"tipo": k[0], "codigo": k[1],
             "unidade": k[2] if len(k) > 2 else None,
             "coeficiente_por_unidade": str(v)}
            for k, v in sorted(folhas.items())]


def familia_do_insumo(extras: dict, codigo_insumo: str, uf: str) -> dict:
    uf = str(uf).strip().upper()
    if uf not in conn.UFS:
        raise RecusaExtras(f"UF inválida: {uf!r}")
    ins = extras["familias"]["insumos"].get(str(codigo_insumo).strip())
    if ins is None:
        return {"codigo_insumo": str(codigo_insumo), "uf": uf,
                "ausencia": "insumo não consta no relatório de "
                "famílias do mês (origem C/coletado ou fora da base) "
                "— ausência declarada", "selo": SELO}
    coef = ins["coeficientes_uf"].get(uf)
    return {"insumo": {k: v for k, v in ins.items()
                       if k != "coeficientes_uf"},
            "uf": uf, "coeficiente_cr_uf": coef,
            "ausencia": None if coef is not None else
            f"sem coeficiente CR para {uf} — ausência, nunca zero "
            "nem coeficiente de outra UF",
            "leitura": "CR = coeficiente de representatividade da "
                       "família homogênea (metodologia CAIXA/IBGE); "
                       "não é preço", "selo": SELO}


def mao_de_obra(extras: dict, codigo: str, uf: str, regime: str) -> dict:
    uf = str(uf).strip().upper()
    if uf not in conn.UFS:
        raise RecusaExtras(f"UF inválida: {uf!r}")
    if regime not in ("sem_desoneracao", "com_desoneracao"):
        raise RecusaExtras(f"regime não declarado/inválido: {regime!r} "
                           "— decisão do profissional")
    comp = extras["mao_de_obra"].get(regime, {}).get(str(codigo).strip())
    if comp is None:
        return {"codigo": str(codigo), "uf": uf, "regime": regime,
                "ausencia": "composição não consta no relatório de "
                "% mão de obra do mês/regime — ausência declarada",
                "selo": SELO}
    pct = comp["pct_mo_uf"].get(uf)
    return {"codigo": comp["codigo"], "grupo": comp["grupo"],
            "unidade": comp["unidade"], "uf": uf, "regime": regime,
            "pct_mao_de_obra": pct,
            "ausencia": None if pct is not None else
            f"sem %MO para {uf} — ausência, nunca zero nem outra UF",
            "leitura": "parcela de mão de obra no custo da composição "
                       "(referência p/ encargos/BDI do RT); não é preço",
            "selo": SELO}


def manutencoes(extras: dict, codigo: str | None = None) -> dict:
    if codigo:
        itens = extras["manutencoes"]["por_codigo"].get(
            str(codigo).strip(), [])
        return {"codigo": str(codigo), "mes": extras["manifesto"]["mes"],
                "manutencoes": itens,
                "ausencia": None if itens else
                "sem manutenção registrada para o código no mês",
                "selo": SELO}
    from collections import Counter
    return {"mes": extras["manifesto"]["mes"],
            "total": len(extras["manutencoes"]["itens"]),
            "por_tipo": dict(Counter(
                i["tipo"] for i in extras["manutencoes"]["itens"])),
            "por_manutencao": dict(Counter(
                i["manutencao"] for i in extras["manutencoes"]["itens"])),
            "selo": SELO}
