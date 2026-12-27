#!/usr/bin/env python3
"""Aurion BIM — Saturno: ingestão SINAPI oficial nos 147 elementos.

O sprint100 fechou o pipeline genérico (arquivo -> manifesto/quarentena
-> fila RT -> orçamento Decimal+BDI+ABC), mas ele lê uma tabela única e
a base oficial real não é uma tabela única: o ZIP mensal da CAIXA traz
a planilha de Referência com abas ISD/ICD (insumos sem/com desoneração)
e CSD/CCD (composições), preço em coluna por UF (insumos) ou pares
Custo/%AS por UF (composições). Este módulo é a camada que faltava
entre esse arquivo e as 147 fichas:

1. `ingerir_zip_oficial` lê o ZIP mensal em streaming (só a coluna da UF
   pedida, os dois regimes), com manifesto SHA-256/fonte/mês/UF,
   fingerprint de layout, quarentena nomeada e abas não-preço ignoradas
   por título (famílias/coeficientes, manutenções, mão de obra,
   analítico, sem encargos). Preço em branco ou zerado na UF é ausência
   na fonte: o registro existe, o preço não — nunca vira zero.
2. `IndiceBase` vincula cada ficha a composições/insumos por
   código/descrição/unidade com confiança explicável (núcleo obrigatório
   + apoio + tipo compatível + unidade exata), índice invertido por
   token (não varre a base 147 vezes), ambiguidade nomeada e eixos de
   escolha (tokens que diferem entre os candidatos do topo: é a
   especificação que a ficha não declara e o RT precisa decidir).
   Preço nunca entra no escore: candidato se julga por
   descrição/unidade/tipo, não por ser o mais barato.
3. `FilaElementos` grava a fila RT real (SQLite, auditoria encadeada do
   sprint100) e confirma vínculo por código com laudo: unidade e
   exclusão são gates duros sem override; núcleo ausente só com
   override justificado e auditado do profissional. Receita e
   condicional exigem justificativa, como já exigia o pipeline.
4. `validar_itens` valida unidade/quantidade do modelo contra a ficha
   (conversão só de grandeza declarada, `un` inteiro, teto de sanidade
   com recusa sem clamp, duplicado somado com registro).
5. `materializar` entrega a base de um regime declarado no formato do
   pipeline do sprint100 (orçar/BDI/ABC/exportar sem mudar nada lá).

Regras duras: interface congelada (nada aqui toca UI); nenhum preço
inventado nem escolhido pelo motor; confirmação é do profissional/RT
(selo vazio 0/21); base oficial não é redistribuída (saídas levam
manifesto/hash e candidatos sem preço; preço só aparece no orçamento
de item confirmado). Sem rede. Stdlib apenas. Módulos vendorizados
byte a byte: aurion_sinapi_mapeamento (R75), aurion_orcamento_pipeline
(sprint100) e sinapi_connector (25/12, parser do layout oficial).
"""
from __future__ import annotations

import bisect
import csv
import hashlib
import io
import json
import re
import zipfile
from collections import Counter
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from xml.etree import ElementTree as ET

import aurion_orcamento_pipeline as pipe
import aurion_sinapi_mapeamento as mapa
import sinapi_connector as conn

SELO = mapa.SELO
MAX_BYTES = conn.MAX_BYTES                  # 120 MiB, teto do conector
MAX_ENTRADAS = conn.MAX_ENTRIES
MAX_EXPANDIDO = conn.MAX_UNCOMPRESSED
REGIMES = ("sem_desoneracao", "com_desoneracao")
# Nome de aba conhecido -> (tipo, desonerado). Título da aba manda; se o
# nome conhecido contradiz o título, o layout mudou: parar, sem chute.
_ABAS_CONHECIDAS = {"ISD": ("I", False), "ICD": ("I", True),
                    "CSD": ("C", False), "CCD": ("C", True),
                    "ISE": ("I", None), "CSE": ("C", None)}
_TIPO_NOME = {"C": "composicao", "I": "insumo"}


class RecusaElementos(ValueError):
    """Recusa nomeada, sem clamp e sem escolha silenciosa."""


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def chave(tipo: str, codigo: str) -> str:
    """Chave interna tipo:codigo — código de insumo e de composição são
    espaços distintos e nunca colidem nem se confundem na fila."""
    return f"{_TIPO_NOME.get(tipo, tipo)}:{codigo}"


# ------------------------------------------------- leitura XLSX streaming
def _linhas_xlsx_stream(zf: zipfile.ZipFile, caminho: str, compartilhadas):
    """Gera linhas (listas de str) de uma aba sem carregar a aba inteira.
    Fórmula HYPERLINK do código da composição: extrai o código, como no
    conector de 25/12 (valor cacheado era 0)."""
    with zf.open(caminho) as fh:
        cabeca = fh.read(8192)
        if b"<!DOCTYPE" in cabeca or b"<!ENTITY" in cabeca:
            raise RecusaElementos("XML com DOCTYPE/ENTITY recusado (XXE)")
        fh.seek(0)
        for _ev, row in ET.iterparse(fh, events=("end",)):
            if not row.tag.endswith("}row"):
                continue
            celulas: dict[int, str] = {}
            for c in row.findall("m:c", conn._NS):
                idx = conn._col_idx(c.get("r", ""))
                tipo, v = c.get("t"), c.find("m:v", conn._NS)
                if tipo == "s" and v is not None and v.text is not None:
                    valor = compartilhadas[int(v.text)]
                elif tipo == "inlineStr":
                    valor = "".join(t.text or "" for t in
                                    c.iter(f"{{{conn._NS['m']}}}t"))
                elif v is not None:
                    valor = v.text or ""
                    f = c.find("m:f", conn._NS)
                    if f is not None and f.text:
                        m = re.fullmatch(r"HYPERLINK\(.+,\s*(\d+)\)",
                                         f.text.strip(), re.DOTALL)
                        if m:
                            valor = m.group(1)
                else:
                    valor = ""
                celulas[idx] = valor
            if celulas:
                yield [celulas.get(i, "") for i in range(max(celulas) + 1)]
            row.clear()


def _abas_do_workbook(zf: zipfile.ZipFile):
    """[(nome_aba, caminho_xml)] na ordem do workbook, via rels."""
    nomes = set(zf.namelist())
    if "xl/workbook.xml" not in nomes:
        raise RecusaElementos("XLSX sem xl/workbook.xml — layout recusado")
    wb = conn._xml_seguro(zf.read("xl/workbook.xml"))
    rels = {}
    if "xl/_rels/workbook.xml.rels" in nomes:
        raiz = conn._xml_seguro(zf.read("xl/_rels/workbook.xml.rels"))
        for rel in raiz:
            rels[rel.get("Id")] = rel.get("Target") or ""
    abas = []
    ns_r = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
    for sheet in wb.iter(f"{{{conn._NS['m']}}}sheet"):
        alvo = rels.get(sheet.get(ns_r), "")
        caminho = alvo.lstrip("/")
        if not caminho.startswith("xl/"):
            caminho = "xl/" + caminho
        abas.append((sheet.get("name") or "?", caminho))
    if not abas:
        raise RecusaElementos("workbook sem abas — layout recusado")
    return abas


def _compartilhadas(zf: zipfile.ZipFile):
    if "xl/sharedStrings.xml" not in zf.namelist():
        return []
    raiz = conn._xml_seguro(zf.read("xl/sharedStrings.xml"))
    return ["".join(t.text or "" for t in si.iter(f"{{{conn._NS['m']}}}t"))
            for si in raiz.findall("m:si", conn._NS)]


def _classificar_aba(buffer):
    """Título das primeiras linhas -> (tipo, desonerado) ou (None, motivo).
    Mesma guarda do conector: aba que não é preço nunca vira preço."""
    titulo = conn._norm(" ".join(str(c) for linha in buffer[:5]
                                 for c in linha))
    if "relatorio de precos de insumos" in titulo or \
            "relatorio de custos de composicoes" in titulo:
        tipo = "I" if "insumos" in titulo else "C"
        if "sem desoneracao" in titulo:
            return tipo, False, titulo
        if "com desoneracao" in titulo:
            return tipo, True, titulo
        return None, "aba de preço sem regime no título (sem encargos) — ignorada", titulo
    return None, "aba não-preço ignorada pelo título", titulo


def _mes_do_titulo(buffer):
    for linha in buffer[:10]:
        texto = " ".join(str(c) for c in linha)
        if "referencia" in conn._norm(texto):
            m = re.search(r"\b(0[1-9]|1[0-2])/(\d{4})\b", texto)
            if m:
                return f"{m.group(2)}-{m.group(1)}"
    return None


def _mapa_colunas(buffer, uf):
    """Acha cabeçalho nas 30 primeiras linhas e a coluna de preço da UF.
    Insumos: coluna da UF no próprio cabeçalho. Composições: UF no topo
    + pares Custo/%AS na mesma ordem (layout real conferido em 25/12)."""
    for i, linha in enumerate(buffer[:30]):
        mapa_col = conn._mapa_cabecalho([str(c) for c in linha])
        if not mapa_col:
            continue
        if not {"codigo", "descricao", "unidade"} <= set(mapa_col):
            raise RecusaElementos(
                "cabeçalho sem código/descrição/unidade — layout mudou: "
                "parar e remapear, sem chute")
        if f"uf:{uf}" in mapa_col:
            return i, mapa_col, mapa_col[f"uf:{uf}"]
        ufs_topo = []
        for topo in buffer[:i]:
            for cel in topo:
                u = str(cel).strip().upper()
                if u in conn.UFS and u not in ufs_topo:
                    ufs_topo.append(u)
        cols_custo = [j for j, cel in enumerate(linha)
                      if conn._norm(cel) in conn._SINONIMOS["preco"]]
        if len(ufs_topo) >= 2 and len(cols_custo) == len(ufs_topo) \
                and uf in ufs_topo:
            return i, mapa_col, cols_custo[ufs_topo.index(uf)]
        raise RecusaElementos(
            f"coluna de preço da UF {uf} não localizada no layout — "
            "parar e remapear, sem chute")
    raise RecusaElementos(
        "cabeçalho não reconhecido nas 30 primeiras linhas — layout "
        "mudou: parar e remapear, sem chute")


# ------------------------------------------------------- ingestão oficial
def ingerir_zip_oficial(nome: str, data: bytes, *, uf: str = "MG",
                        fonte: str = conn.FONTE_PADRAO,
                        hoje: date | None = None) -> dict:
    """Ingere o ZIP mensal oficial já em disco (nunca baixa, nunca inventa).

    Extrai só a coluna da UF, nos dois regimes, das abas de insumos e
    composições da planilha de Referência. Registro sem preço na UF
    fica com preço None no regime (ausência na fonte). Código duplicado
    divergente ou descrição/unidade divergente entre regimes vai para
    quarentena e sai da base — nunca escolhe um dos lados.
    """
    hoje = hoje or date.today()
    if not data or len(data) > MAX_BYTES:
        raise RecusaElementos("arquivo vazio ou acima do teto de 120 MiB")
    fonte_n = conn._norm(fonte)
    if not ("caixa" in fonte_n and "sinapi" in fonte_n):
        raise RecusaElementos(
            f"fonte oficial exige declarar CAIXA/SINAPI; recebido {fonte!r}")
    uf = conn.validar_uf(uf)
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise RecusaElementos("ZIP inválido")
    infos = [i for i in zf.infolist() if not i.is_dir()]
    if len(infos) > MAX_ENTRADAS or \
            sum(i.file_size for i in infos) > MAX_EXPANDIDO:
        raise RecusaElementos("ZIP excede limites de segurança")
    for info in infos:  # traversal nunca vira caminho em disco
        if ".." in Path(info.filename).parts or \
                Path(info.filename).is_absolute():
            raise RecusaElementos(
                f"entrada ZIP insegura recusada: {info.filename!r}")
    referencias = [i for i in infos
                   if i.filename.lower().endswith(".xlsx")
                   and "referencia" in conn._norm(Path(i.filename).stem)]
    if len(referencias) != 1:
        raise RecusaElementos(
            f"esperada 1 planilha de Referência no ZIP, achei "
            f"{len(referencias)} — layout recusado, sem chute")
    ignorados = [{"arquivo": i.filename,
                  "motivo": "membro não-preço do ZIP mensal "
                            "(famílias/coeficientes, manutenções ou "
                            "mão de obra não são preço)"}
                 for i in infos if i is not referencias[0]]

    ref = referencias[0]
    try:
        xlsx = zipfile.ZipFile(io.BytesIO(zf.read(ref)))
    except zipfile.BadZipFile:
        raise RecusaElementos("planilha de Referência inválida")
    infos_x = [i for i in xlsx.infolist() if not i.is_dir()]
    if len(infos_x) > MAX_ENTRADAS or \
            sum(i.file_size for i in infos_x) > MAX_EXPANDIDO:
        raise RecusaElementos("XLSX excede limites de segurança")
    compartilhadas = _compartilhadas(xlsx)

    registros: dict[str, dict] = {}
    bloqueadas: set[str] = set()
    quarentena_contagem: Counter = Counter()
    quarentena_amostras: list[dict] = []
    abas_lidas, abas_ignoradas, meses = [], [], set()
    fingerprint_partes = []

    def quarentenar(motivo, detalhe):
        quarentena_contagem[motivo] += 1
        if len(quarentena_amostras) < 50:
            quarentena_amostras.append({"motivo": motivo, **detalhe})

    for nome_aba, caminho in _abas_do_workbook(xlsx):
        if caminho not in xlsx.namelist():
            raise RecusaElementos(f"aba {nome_aba!r} aponta para "
                                  f"{caminho!r} ausente — layout recusado")
        linhas = _linhas_xlsx_stream(xlsx, caminho, compartilhadas)
        buffer = []
        for linha in linhas:
            buffer.append(linha)
            if len(buffer) >= 30:
                break
        tipo, regime_ou_motivo, _titulo = _classificar_aba(buffer)
        if tipo is None:
            abas_ignoradas.append({"aba": nome_aba,
                                   "motivo": regime_ou_motivo})
            continue
        desonerado = regime_ou_motivo
        conhecida = _ABAS_CONHECIDAS.get(nome_aba.strip().upper())
        if conhecida and conhecida != (tipo, desonerado):
            raise RecusaElementos(
                f"aba {nome_aba!r} conhecida como {conhecida} mas o "
                f"título diz {(tipo, desonerado)} — layout mudou: parar")
        mes_aba = _mes_do_titulo(buffer)
        if not mes_aba:
            raise RecusaElementos(
                f"aba {nome_aba!r} sem mês de referência no título — "
                "layout recusado")
        meses.add(mes_aba)
        cab_idx, mapa_col, col_preco = _mapa_colunas(buffer, uf)
        fingerprint_partes.append(
            f"{nome_aba}|{tipo}|{desonerado}|" +
            ",".join(conn._norm(c) for c in buffer[cab_idx] if str(c).strip()))
        regime = "com_desoneracao" if desonerado else "sem_desoneracao"
        lidos_aba = 0

        def processar(linha):
            nonlocal lidos_aba
            def cel(campo):
                i = mapa_col.get(campo)
                return str(linha[i]).strip() \
                    if i is not None and i < len(linha) else ""
            codigo = cel("codigo")
            if re.fullmatch(r"\d+\.0", codigo):
                codigo = codigo[:-2]
            descricao, unidade = cel("descricao"), cel("unidade").upper()
            if not any((codigo, descricao, unidade)):
                return
            if not codigo or not descricao or not unidade:
                quarentenar("linha incompleta (código/descrição/unidade)",
                            {"aba": nome_aba, "codigo": codigo or None})
                return
            if not re.fullmatch(r"[A-Za-z0-9._\-]{1,32}", codigo):
                quarentenar("código fora do padrão na fonte",
                            {"aba": nome_aba, "codigo": codigo})
                return
            ch = chave(tipo, codigo)
            if ch in bloqueadas:
                quarentenar("código já em quarentena divergente",
                            {"aba": nome_aba, "chave": ch})
                return
            preco = pipe.parse_preco(
                linha[col_preco] if col_preco < len(linha) else None)
            preco = str(preco.quantize(pipe.CENT)) if preco else None
            atual = registros.get(ch)
            if atual is None:
                registros[ch] = {
                    "codigo": codigo, "tipo": tipo,
                    "descricao": descricao, "unidade": unidade,
                    "precos": {r: None for r in REGIMES}}
                registros[ch]["precos"][regime] = preco
                lidos_aba += 1
                return
            if atual["descricao"] != descricao or \
                    atual["unidade"] != unidade:
                registros.pop(ch)
                bloqueadas.add(ch)
                quarentenar("descrição/unidade divergente entre abas — "
                            "código inteiro em quarentena",
                            {"aba": nome_aba, "chave": ch})
                return
            if atual["precos"][regime] is not None or preco is not None:
                if atual["precos"][regime] == preco and \
                        atual["precos"][regime] is not None:
                    quarentenar("duplicado idêntico ignorado",
                                {"aba": nome_aba, "chave": ch})
                    return
                if atual["precos"][regime] is not None:
                    registros.pop(ch)
                    bloqueadas.add(ch)
                    quarentenar("duplicado DIVERGENTE no regime — código "
                                "inteiro em quarentena",
                                {"aba": nome_aba, "chave": ch})
                    return
            atual["precos"][regime] = preco
            lidos_aba += 1

        for linha in buffer[cab_idx + 1:]:
            processar(linha)
        for linha in linhas:
            processar(linha)
        abas_lidas.append({"aba": nome_aba, "tipo": _TIPO_NOME[tipo],
                           "desonerado": desonerado,
                           "registros_lidos": lidos_aba})

    if len(meses) != 1:
        raise RecusaElementos(
            f"meses de referência divergentes entre abas: {sorted(meses)}")
    mes = meses.pop()
    conn.validar_mes(mes)
    if mes > hoje.strftime("%Y-%m"):
        raise RecusaElementos(f"mês de referência futuro recusado: {mes}")
    m_nome = re.search(r"(20\d{2})[-_](0[1-9]|1[0-2])", nome or "")
    if m_nome and f"{m_nome.group(1)}-{m_nome.group(2)}" != mes:
        raise RecusaElementos(
            f"mês do nome do arquivo ({m_nome.group(0)}) diverge do mês "
            f"do título das abas ({mes}) — recusado")
    if not registros:
        raise RecusaElementos("nenhum registro válido — base recusada")
    if {a["desonerado"] for a in abas_lidas} != {True, False} or \
            {a["tipo"] for a in abas_lidas} != {"insumo", "composicao"}:
        raise RecusaElementos(
            "abas de preço incompletas (esperado insumo+composição nos "
            f"dois regimes); lidas: {abas_lidas}")

    contagens = {}
    for tipo in ("C", "I"):
        do_tipo = [r for r in registros.values() if r["tipo"] == tipo]
        contagens[_TIPO_NOME[tipo]] = {
            "registros": len(do_tipo),
            **{f"com_preco_{r}": sum(1 for x in do_tipo
                                      if x["precos"][r] is not None)
               for r in REGIMES},
            **{f"sem_preco_{r}": sum(1 for x in do_tipo
                                      if x["precos"][r] is None)
               for r in REGIMES},
        }
    manifesto = {
        "arquivo": nome, "sha256": _sha(data), "bytes": len(data),
        "fonte": fonte, "atribuicao": conn.ATRIBUICAO,
        "uf": uf, "mes": mes, "regimes": list(REGIMES),
        "planilha_referencia": ref.filename,
        "membros_ignorados": ignorados,
        "abas_lidas": abas_lidas, "abas_ignoradas": abas_ignoradas,
        "layout_fingerprint": _sha(
            "\n".join(sorted(fingerprint_partes)).encode())[:16],
        "registros": len(registros), "contagens": contagens,
        "quarentena_total": sum(quarentena_contagem.values()),
        "quarentena_por_motivo": dict(quarentena_contagem),
        "ingerido_em": hoje.isoformat(),
        "aviso": "base oficial do dono, não redistribuída; preço em "
                 "branco/zerado na UF é ausência na fonte, nunca zero "
                 "nem estimativa; regime da obra é decisão do RT",
        "selo": SELO,
    }
    return {"manifesto": manifesto, "registros": registros,
            "quarentena_amostras": quarentena_amostras}


def materializar(ingerida: dict, *, desonerado: bool) -> dict:
    """Base de UM regime declarado, no formato do pipeline sprint100.

    Só entra registro com preço no regime; sem preço vira quarentena
    nomeada (ausência), fora do orçamento. Regime não se escolhe aqui:
    quem declara é o profissional, conforme a obra.
    """
    if not isinstance(desonerado, bool):
        raise RecusaElementos("desonerado precisa ser declarado (True/False)")
    regime = "com_desoneracao" if desonerado else "sem_desoneracao"
    registros, quarentena = {}, []
    for ch, r in sorted(ingerida["registros"].items()):
        preco = r["precos"][regime]
        if preco is None:
            quarentena.append({"codigo": ch, "motivo":
                               f"sem preço {ingerida['manifesto']['uf']} "
                               f"no regime {regime} — ausência na fonte"})
            continue
        registros[ch] = {"descricao": r["descricao"],
                         "unidade": mapa.norm_unidade(r["unidade"]),
                         "preco": preco}
    m = ingerida["manifesto"]
    return {
        "manifesto": {
            "arquivo": m["arquivo"], "formato": "zip-oficial-referencia",
            "sha256": m["sha256"], "bytes": m["bytes"],
            "fonte": m["fonte"], "uf": m["uf"], "mes": m["mes"],
            "desonerado": desonerado, "modo": "oficial",
            "layout_fingerprint": m["layout_fingerprint"],
            "registros_validos": len(registros),
            "quarentena": len(quarentena),
            "aviso": m["aviso"], "selo": SELO},
        "registros": registros, "quarentena": quarentena}


# ------------------------------------------------- vínculo com confiança
# Escore explicável, sem preço: núcleo completo é gate (não pontua
# parcial), apoio mede especificidade, tipo e unidade exata completam.
# Receita/condicional têm teto de confiança média: composição única só
# vale se cobrir o conjunto (receita) ou depois do projeto (condicional)
# — quem decide é o RT, com justificativa.
PESO_APOIO, PESO_TIPO, PESO_UNIDADE = 0.30, 0.10, 0.05
BASE_NUCLEO = 0.55
TETO_RECEITA_CONDICIONAL = 0.84
LIMIAR_ALTA, LIMIAR_MEDIA = 0.85, 0.70
MARGEM_AMBIGUIDADE = 0.05
_TIPO_ESPERADO = {mapa.CAT_DIRETA: "C", mapa.CAT_RECEITA: "C",
                  mapa.CAT_CONDICIONAL: "C", mapa.CAT_INSUMO: "I"}
_STOP = {"de", "do", "da", "dos", "das", "em", "com", "sem", "para",
         "por", "e", "ou", "a", "o", "as", "os", "no", "na", "nos",
         "nas", "ao", "aos", "um", "uma", "tipo"}


def _banda(score: float) -> str:
    return "alta" if score >= LIMIAR_ALTA else \
        "media" if score >= LIMIAR_MEDIA else "baixa"


class IndiceBase:
    """Índice invertido token -> chaves sobre os registros ingeridos.

    Avaliar uma ficha só visita registros que compartilham token com
    algum termo do núcleo (prefixo, p/ plural), não a base inteira.
    """

    def __init__(self, registros: dict):
        self.registros = registros
        self.desc_n = {}
        self.postagens: dict[str, set] = {}
        for ch, r in registros.items():
            dn = mapa._norm(r["descricao"])
            self.desc_n[ch] = dn
            for tok in set(dn.split()):
                self.postagens.setdefault(tok, set()).add(ch)
        self.vocab = sorted(self.postagens)

    def _pool(self, nucleo):
        pool = None
        for termo in nucleo:
            t = mapa._norm(termo)
            i = bisect.bisect_left(self.vocab, t)
            chaves = set()
            while i < len(self.vocab) and self.vocab[i].startswith(t):
                chaves |= self.postagens[self.vocab[i]]
                i += 1
            pool = chaves if pool is None else pool & chaves
            if not pool:
                break
        return pool or set()

    def _pontuar(self, ficha, ch):
        """-> (candidato, None) ou (None, motivo_rejeicao)."""
        r = self.registros[ch]
        dn = self.desc_n[ch]
        hits_excl = [t for t in ficha["exclusoes"]
                     if mapa._norm(t) in dn]
        if hits_excl:
            return None, f"exclusão presente: {', '.join(hits_excl)}"
        un = mapa.norm_unidade(r["unidade"])
        if ficha["unidades_aceitas"] and un not in ficha["unidades_aceitas"]:
            return None, (f"unidade {un!r} incompatível com "
                          f"{ficha['unidades_aceitas']} do elemento")
        falta = [t for t in ficha["termos_nucleo"]
                 if mapa._norm(t) not in dn]
        if falta:
            return None, f"núcleo ausente: {', '.join(falta)}"
        apoio = ficha["termos_apoio"]
        apoio_presente = [t for t in apoio if mapa._norm(t) in dn]
        frac_apoio = len(apoio_presente) / len(apoio) if apoio else 0.5
        tipo_esperado = _TIPO_ESPERADO.get(ficha["categoria"])
        tipo_ok = r["tipo"] == tipo_esperado
        unidade_exata = un == ficha["unidade_elemento"]
        score = BASE_NUCLEO + PESO_APOIO * frac_apoio + \
            (PESO_TIPO if tipo_ok else 0.0) + \
            (PESO_UNIDADE if unidade_exata else 0.0)
        teto_aplicado = False
        if ficha["categoria"] in (mapa.CAT_RECEITA, mapa.CAT_CONDICIONAL) \
                and score > TETO_RECEITA_CONDICIONAL:
            score, teto_aplicado = TETO_RECEITA_CONDICIONAL, True
        score = round(score, 4)
        return {
            "chave": ch, "codigo": r["codigo"], "tipo": _TIPO_NOME[r["tipo"]],
            "descricao": r["descricao"], "unidade": un,
            "confianca": _banda(score), "escore": score,
            "apoio_presente": apoio_presente,
            "apoio_ausente": [t for t in apoio if t not in apoio_presente],
            "tipo_compativel": tipo_ok, "unidade_exata": unidade_exata,
            "teto_categoria_aplicado": teto_aplicado,
            "tem_preco_mg": {reg: r["precos"][reg] is not None
                             for reg in REGIMES},
            "status": "sugestão — exige confirmação do profissional/RT; "
                      "não precifica",
        }, None

    def avaliar(self, ficha, *, top: int = 5) -> dict:
        if ficha["categoria"] == mapa.CAT_NAO:
            return {"id": ficha["id"], "veredito": "nao_precificavel",
                    "motivo": ficha["motivo"], "candidatos": [],
                    "confianca_top": None, "eixos_de_escolha": [],
                    "acao_rt": "nenhuma — fora do orçamento de obra"}
        pool = self._pool(ficha["termos_nucleo"])
        candidatos, rejeitados = [], Counter()
        for ch in pool:
            cand, motivo = self._pontuar(ficha, ch)
            if cand:
                candidatos.append(cand)
            else:
                rejeitados[motivo.split(":")[0]] += 1
        candidatos.sort(key=lambda c: (-c["escore"], c["chave"]))
        total_candidatos = len(candidatos)
        topo = candidatos[:top]
        if not candidatos:
            veredito = "sem_candidato"
        elif len(candidatos) >= 2 and candidatos[0]["escore"] >= LIMIAR_MEDIA \
                and candidatos[0]["escore"] - candidatos[1]["escore"] \
                <= MARGEM_AMBIGUIDADE:
            veredito = "ambiguo_fila_humana"
        else:
            veredito = f"candidato_{_banda(candidatos[0]['escore'])}_confianca"
        return {
            "id": ficha["id"], "nome": ficha["nome"],
            "categoria": ficha["categoria"],
            "prioridade": ficha["prioridade"],
            "unidade_elemento": ficha["unidade_elemento"],
            "veredito": veredito,
            "confianca_top": topo[0]["confianca"] if topo else None,
            "candidatos": topo, "total_candidatos": total_candidatos,
            "pool_avaliado": len(pool),
            "rejeitados_no_pool": dict(rejeitados),
            "eixos_de_escolha": self._eixos(ficha, topo),
            "acao_rt": self._acao_rt(ficha, veredito, topo),
        }

    def _eixos(self, ficha, topo):
        """Tokens que diferem entre os candidatos do topo: a
        especificação (diâmetro, material, classe) que a ficha não
        declara e separa uma variante da outra."""
        if len(topo) < 2:
            return []
        df = Counter()
        for c in topo:
            df.update(set(self.desc_n[c["chave"]].split()))
        declarados = {mapa._norm(t) for t in
                      ficha["termos_nucleo"] + ficha["termos_apoio"]}
        eixos = [tok for tok, n in df.items()
                 if 1 <= n < len(topo) and tok not in declarados
                 and tok not in _STOP and len(tok) > 1]
        eixos.sort(key=lambda t: (-df[t], t))
        return eixos[:12]

    @staticmethod
    def _acao_rt(ficha, veredito, topo):
        if veredito == "sem_candidato":
            return ("sem candidato na base: RT indica código manual, "
                    "receita própria ou mantém ausência declarada")
        if ficha["categoria"] == mapa.CAT_CONDICIONAL:
            return ("projeto/decisão do RT primeiro (sondagem, "
                    "concessionária, classe, dimensionamento); só então "
                    "confirmar com justificativa")
        if ficha["categoria"] == mapa.CAT_RECEITA:
            return ("confirmar com justificativa só se a composição "
                    "cobrir o conjunto declarado; senão montar receita "
                    "com coeficientes do RT")
        if veredito == "ambiguo_fila_humana":
            return ("variantes empatadas: RT escolhe pela especificação "
                    "(eixos_de_escolha) e justifica; motor não desempata "
                    "nem pelo preço")
        if topo and not any(topo[0]["tem_preco_mg"].values()):
            return ("candidato sem preço MG nos dois regimes: ausência "
                    "na fonte — RT decide código alternativo ou mantém "
                    "ausência")
        return ("RT confere especificação contra o projeto e confirma "
                "ou recusa com motivo")

    def avaliar_todas(self, fichas, *, top: int = 5):
        return [self.avaliar(f, top=top) for f in fichas]


def resumo_vinculos(avaliacoes, fichas) -> dict:
    por_veredito = Counter(a["veredito"] for a in avaliacoes)
    mapeaveis = [a for a in avaliacoes
                  if a["veredito"] != "nao_precificavel"]
    com_candidato = [a for a in mapeaveis if a["candidatos"]]
    return {
        "total_elementos": len(fichas),
        "mapeaveis": len(mapeaveis),
        "nao_precificaveis": por_veredito.get("nao_precificavel", 0),
        "por_veredito": dict(sorted(por_veredito.items())),
        "com_candidato": len(com_candidato),
        "sem_candidato": por_veredito.get("sem_candidato", 0),
        "ambiguos": por_veredito.get("ambiguo_fila_humana", 0),
        "confianca_top": dict(Counter(a["confianca_top"]
                                      for a in com_candidato)),
        "cobertura_confirmada": "0/147 (0/111 mapeáveis) — candidato "
                                "sugerido não é vínculo confirmado",
        "selo": SELO,
    }


def exportar_fila_csv(avaliacoes, fichas) -> str:
    """Fila de trabalho do RT, P1->P4, sem preço (vínculo se decide por
    descrição/unidade/especificação, não pelo menor valor)."""
    por_id = {f["id"]: f for f in fichas}
    linhas = [a for a in avaliacoes if a["veredito"] != "nao_precificavel"]
    linhas.sort(key=lambda a: (a["prioridade"], a["id"]))
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["prioridade", "elemento_id", "elemento", "categoria",
                "unidade", "veredito", "confianca_top",
                "total_candidatos", "top1_chave", "top1_descricao",
                "top1_unidade", "top1_tem_preco_mg",
                "eixos_de_escolha", "acao_rt", "decisao_rt", "justificativa_rt"])
    for a in linhas:
        top1 = a["candidatos"][0] if a["candidatos"] else {}
        w.writerow([
            f"P{a['prioridade']}", a["id"], por_id[a["id"]]["nome"],
            a["categoria"], a["unidade_elemento"], a["veredito"],
            a["confianca_top"] or "", a["total_candidatos"],
            top1.get("chave", ""), top1.get("descricao", ""),
            top1.get("unidade", ""),
            ("sim" if any(top1.get("tem_preco_mg", {}).values())
             else "não") if top1 else "",
            ", ".join(a["eixos_de_escolha"]), a["acao_rt"], "", ""])
    return buf.getvalue()


# ------------------------------------------- vínculo por código + fila RT
def validar_vinculo(ficha, ch: str, ingerida: dict,
                    indice: IndiceBase | None = None) -> dict:
    """Laudo de um vínculo proposto por código (chave tipo:codigo).

    Gates duros, sem override: código existe, unidade compatível,
    exclusão ausente, elemento precificável. Núcleo ausente e tipo
    divergente são sinalizados — só passam com override justificado.
    """
    if ficha["categoria"] == mapa.CAT_NAO:
        raise RecusaElementos(
            f"{ficha['id']} é não precificável ({ficha['motivo']})")
    r = ingerida["registros"].get(ch)
    if r is None:
        raise RecusaElementos(
            f"código {ch!r} não consta na base "
            f"{ingerida['manifesto']['mes']}/{ingerida['manifesto']['uf']} "
            "— recusado")
    indice = indice or IndiceBase(ingerida["registros"])
    cand, motivo = indice._pontuar(ficha, ch)
    dn = indice.desc_n[ch]
    un = mapa.norm_unidade(r["unidade"])
    exclusoes = [t for t in ficha["exclusoes"] if mapa._norm(t) in dn]
    if exclusoes:
        raise RecusaElementos(
            f"vínculo {ch} rejeitado: exclusão presente "
            f"({', '.join(exclusoes)}) — gate duro, sem override")
    if ficha["unidades_aceitas"] and un not in ficha["unidades_aceitas"]:
        raise RecusaElementos(
            f"vínculo {ch} rejeitado: unidade {un!r} incompatível com "
            f"{ficha['unidades_aceitas']} — gate duro, sem override; "
            "conversão de grandeza é receita do RT, não equivalência")
    return {
        "elemento_id": ficha["id"], "chave": ch, "codigo": r["codigo"],
        "tipo": _TIPO_NOME[r["tipo"]], "descricao": r["descricao"],
        "unidade": un,
        "nucleo_ausente": [t for t in ficha["termos_nucleo"]
                           if mapa._norm(t) not in dn],
        "tipo_compativel": r["tipo"] == _TIPO_ESPERADO.get(ficha["categoria"]),
        "candidato": cand, "motivo_nao_candidato": motivo,
        "tem_preco_mg": {reg: r["precos"][reg] is not None
                         for reg in REGIMES},
        "mes_base": ingerida["manifesto"]["mes"],
        "uf": ingerida["manifesto"]["uf"],
    }


class FilaElementos(pipe.FilaRT):
    """Fila RT do sprint100 + sincronização indexada e confirmação por
    código com laudo. Mesma tabela, mesma auditoria encadeada."""

    def sincronizar_indexado(self, fichas, ingerida: dict,
                             indice: IndiceBase) -> dict:
        avaliacoes = indice.avaliar_todas(fichas)
        contagem: Counter = Counter()
        for ficha, av in zip(fichas, avaliacoes):
            atual = self.db.execute(
                "SELECT estado FROM fila WHERE elemento_id=?",
                (ficha["id"],)).fetchone()
            if atual and atual["estado"] == "confirmado_vigente":
                contagem["confirmado_vigente"] += 1
                continue
            estado = {"nao_precificavel": "nao_precificavel",
                      "ambiguo_fila_humana": "ambiguo",
                      "sem_candidato": "sem_candidato"}.get(
                          av["veredito"], "pendente")
            self.db.execute(
                "INSERT INTO fila(elemento_id,categoria,prioridade,estado,"
                "veredito,candidatos,mes_base) VALUES(?,?,?,?,?,?,?) "
                "ON CONFLICT(elemento_id) DO UPDATE SET "
                "categoria=excluded.categoria,"
                "prioridade=excluded.prioridade,estado=excluded.estado,"
                "veredito=excluded.veredito,"
                "candidatos=excluded.candidatos,mes_base=excluded.mes_base",
                (ficha["id"], ficha["categoria"], ficha.get("prioridade"),
                 estado, av["veredito"],
                 json.dumps(av["candidatos"], ensure_ascii=False),
                 ingerida["manifesto"]["mes"]))
            contagem[estado] += 1
        self._auditar("sincronizar_indexado", {
            "mes": ingerida["manifesto"]["mes"],
            "uf": ingerida["manifesto"]["uf"],
            "contagem": dict(contagem),
            "sha256_base": ingerida["manifesto"]["sha256"]})
        self.db.commit()
        return {"contagem": dict(contagem), "avaliacoes": avaliacoes}

    def confirmar_vinculo(self, ficha, ch: str, ingerida: dict, *,
                          desonerado: bool, confirmado_por: str,
                          justificativa: str = "", override: bool = False,
                          indice: IndiceBase | None = None,
                          data_confirmacao: str | None = None) -> dict:
        """Confirma vínculo por código. Exige preço no regime declarado
        (sem preço MG no regime, não há o que precificar), quem
        confirmou, e justificativa p/ receita/condicional/ambíguo/
        override. O registro gravado é o mesmo formato do sprint100,
        então orçar/revalidar funcionam sem mudança."""
        if not (confirmado_por or "").strip():
            raise RecusaElementos("vínculo sem quem confirmou é recusado")
        if ficha["categoria"] in (mapa.CAT_RECEITA, mapa.CAT_CONDICIONAL) \
                and not justificativa.strip():
            raise RecusaElementos(
                f"{ficha['id']} é {ficha['categoria']}: confirmação exige "
                "justificativa registrada do profissional/RT")
        laudo = validar_vinculo(ficha, ch, ingerida, indice)
        regime = "com_desoneracao" if desonerado else "sem_desoneracao"
        if not laudo["tem_preco_mg"][regime]:
            raise RecusaElementos(
                f"{ch} sem preço {laudo['uf']} no regime {regime} — "
                "ausência na fonte não confirma vínculo precificável")
        precisa_override = bool(laudo["nucleo_ausente"]) or \
            not laudo["tipo_compativel"]
        if precisa_override and not override:
            raise RecusaElementos(
                f"vínculo {ch} fora do candidato esperado "
                f"(núcleo ausente: {laudo['nucleo_ausente']}; tipo "
                f"compatível: {laudo['tipo_compativel']}) — exige "
                "override explícito do profissional")
        if override and not justificativa.strip():
            raise RecusaElementos(
                "override exige justificativa registrada do profissional")
        if indice is not None and not override:
            av = indice.avaliar(ficha)
            if av["veredito"] == "ambiguo_fila_humana" \
                    and not justificativa.strip():
                raise RecusaElementos(
                    "candidatos empatados: confirmar exige justificativa "
                    "registrada (o motor não desempata, nem pelo preço)")
        data = data_confirmacao or date.today().isoformat()
        try:
            d = date.fromisoformat(data)
        except ValueError:
            raise RecusaElementos(f"data de confirmação inválida: {data!r}")
        if d > date.today():
            raise RecusaElementos("data de confirmação futura recusada")
        registro = {
            "elemento_id": ficha["id"], "codigo": ch,
            "mes_base": laudo["mes_base"],
            "descricao_na_confirmacao": laudo["descricao"],
            "unidade_na_confirmacao": laudo["unidade"],
            "confirmado_por": confirmado_por.strip(),
            "data_confirmacao": data,
            "justificativa": justificativa.strip(),
            "override": bool(override and precisa_override),
            "nucleo_ausente_no_override": laudo["nucleo_ausente"],
            "regime_confirmado": regime,
            "estado": "vigente", "selo": SELO,
        }
        registro["hash"] = _sha(json.dumps(
            {k: registro[k] for k in sorted(registro)},
            ensure_ascii=False, sort_keys=True).encode())
        self.db.execute(
            "INSERT INTO fila(elemento_id,categoria,prioridade,estado,"
            "veredito,candidatos,codigo,confirmado_por,justificativa,"
            "mes_base,registro) VALUES(?,?,?,'confirmado_vigente',"
            "'confirmado','[]',?,?,?,?,?) ON CONFLICT(elemento_id) DO "
            "UPDATE SET estado='confirmado_vigente',codigo=excluded.codigo,"
            "confirmado_por=excluded.confirmado_por,"
            "justificativa=excluded.justificativa,"
            "mes_base=excluded.mes_base,registro=excluded.registro",
            (ficha["id"], ficha["categoria"], ficha.get("prioridade"), ch,
             confirmado_por, justificativa, registro["mes_base"],
             json.dumps(registro, ensure_ascii=False)))
        self._auditar("confirmar_vinculo", {
            "elemento_id": ficha["id"], "chave": ch,
            "confirmado_por": confirmado_por,
            "override": registro["override"],
            "hash_registro": registro["hash"]})
        self.db.commit()
        return registro


# ------------------------------------------- unidade/quantidade do modelo
# Conversão só dentro da mesma grandeza, com fator declarado. cj->un não
# converte (conjunto não é unidade garantida); m2 de parede não vira m3
# de concreto (isso é receita do RT).
_CONVERSOES = {
    "un": {"un": Decimal(1)},
    "m": {"m": Decimal(1), "cm": Decimal("0.01"),
          "mm": Decimal("0.001"), "km": Decimal(1000)},
    "m2": {"m2": Decimal(1), "cm2": Decimal("0.0001"),
           "ha": Decimal(10000)},
    "kg": {"kg": Decimal(1), "g": Decimal("0.001"), "t": Decimal(1000)},
    "m3": {"m3": Decimal(1), "l": Decimal("0.001")},
}
_TETO_SANIDADE = {"un": Decimal(100000), "m": Decimal(100000),
                  "m2": Decimal(1000000), "kg": Decimal(1000000),
                  "m3": Decimal(100000)}


def _quantidade_decimal(v, elemento_id) -> Decimal:
    if isinstance(v, bool) or v is None:
        raise RecusaElementos(
            f"quantidade inválida em {elemento_id}: {v!r}")
    s = str(v).strip()
    if "," in s and "." not in s:
        s = s.replace(",", ".")
    try:
        d = Decimal(s)
    except InvalidOperation:
        raise RecusaElementos(
            f"quantidade inválida em {elemento_id}: {v!r}")
    if not d.is_finite() or d <= 0:
        raise RecusaElementos(
            f"quantidade inválida em {elemento_id}: {v!r} "
            "(finita e > 0, sem clamp)")
    return d


def validar_itens(itens, fichas_por_id: dict) -> dict:
    """Valida itens do modelo contra as fichas antes de orçar.

    itens: [{elemento_id, quantidade, unidade?}] — unidade omitida é a
    da ficha; declarada diferente só passa com conversão de grandeza.
    Elemento desconhecido recusa (erro de modelo, não ausência);
    não precificável vira ausência nomeada; duplicado soma com registro.
    """
    normalizados: dict[str, dict] = {}
    ausencias, avisos = [], []
    for it in itens:
        eid = it.get("elemento_id")
        ficha = fichas_por_id.get(eid)
        if ficha is None:
            raise RecusaElementos(
                f"elemento desconhecido no modelo: {eid!r} — recusado, "
                "não vira ausência silenciosa")
        q = _quantidade_decimal(it.get("quantidade"), eid)
        if ficha["categoria"] == mapa.CAT_NAO:
            ausencias.append({"elemento_id": eid,
                              "quantidade": str(q),
                              "motivo": f"não precificável: {ficha['motivo']}"})
            continue
        un_ficha = ficha["unidade_elemento"]
        un_item = mapa.norm_unidade(it.get("unidade") or un_ficha)
        fatores = _CONVERSOES.get(un_ficha, {})
        if un_item not in fatores:
            raise RecusaElementos(
                f"unidade {un_item!r} do item {eid} incompatível com "
                f"{un_ficha!r} da ficha — conversão de grandeza é "
                "receita do RT, não equivalência")
        q_conv = q * fatores[un_item]
        if un_item != un_ficha:
            avisos.append({"elemento_id": eid,
                           "conversao": f"{q} {un_item} = {q_conv} {un_ficha}"})
        if un_ficha == "un" and q_conv != q_conv.to_integral_value():
            raise RecusaElementos(
                f"quantidade fracionada em unidade inteira: {eid} = "
                f"{q_conv} un — recusado, sem arredondar")
        if q_conv > _TETO_SANIDADE.get(un_ficha, Decimal("Infinity")):
            raise RecusaElementos(
                f"quantidade acima do teto de sanidade: {eid} = {q_conv} "
                f"{un_ficha} — conferir modelo, sem clamp")
        if eid in normalizados:
            normalizados[eid]["quantidade"] = str(
                Decimal(normalizados[eid]["quantidade"]) + q_conv)
            normalizados[eid]["ocorrencias"] += 1
            avisos.append({"elemento_id": eid,
                           "duplicado_somado": "ocorrências do mesmo "
                                              "elemento somadas"})
        else:
            normalizados[eid] = {"elemento_id": eid,
                                 "quantidade": str(q_conv),
                                 "unidade": un_ficha, "ocorrencias": 1}
    return {"itens": sorted(normalizados.values(),
                            key=lambda x: x["elemento_id"]),
            "ausencias_nao_precificaveis": ausencias, "avisos": avisos}
