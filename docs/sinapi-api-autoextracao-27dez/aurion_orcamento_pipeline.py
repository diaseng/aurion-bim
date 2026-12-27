#!/usr/bin/env python3
"""Aurion BIM — Saturno: pipeline de orçamento SINAPI fim-a-fim (backend).

Interface congelada: nada aqui muda UI/layout/tela. Este módulo fecha a
junção das peças que existiam soltas (ingestão R68/R69, BDI/ABC R66,
fichas/de-para R75) num fluxo único, testável e fail-closed:

  arquivo oficial do dono (CSV/XLSX/ZIP) -> manifesto+quarentena
  -> candidatos nas 147 fichas -> fila RT persistida (SQLite, auditoria
     encadeada por hash) -> confirmação do profissional -> orçamento
     Decimal com BDI por componentes declarados + curva ABC
  -> exportação CSV/JSON/XLSX com fonte/mês/UF e selo RT vazio.

Regras duras: preço nunca inventado (ausência declarada, fora do total,
nunca zero); modo oficial exige fonte CAIXA/SINAPI declarada; fixture
só em modo teste rotulado; base não redistribuída (só manifesto/hash);
software é ferramenta, veredito é do profissional habilitado (RT 0/21).
Sem rede. Stdlib apenas.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import sqlite3
import unicodedata
import zipfile
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape as xml_escape

import aurion_sinapi_mapeamento as mapa

SELO = mapa.SELO
MAX_BYTES = 64 * 1024 * 1024          # arquivo de entrada
MAX_ENTRADAS_ZIP = 200
MAX_EXPANDIDO = 256 * 1024 * 1024     # soma descomprimida (anti zip-bomb)
CENT = Decimal("0.01")


class RecusaPipeline(ValueError):
    pass


def _norm(s) -> str:
    s = "".join(c for c in unicodedata.normalize("NFKD", str(s or ""))
                if not unicodedata.combining(c)).lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", s)).strip()


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ------------------------------------------------------------------ preço
def parse_preco(v) -> Decimal | None:
    """Preço BR/US -> Decimal; inválido/<=0 -> None (quarentena, não clamp)."""
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float, Decimal)):
        try:
            d = Decimal(str(v))
        except InvalidOperation:
            return None
        return d if d > 0 else None
    s = str(v).strip().replace("R$", "").replace("\xa0", "").strip()
    if not s or s in {"-", "--"}:
        return None
    if "," in s:                       # 1.234,56 ou 1234,56
        s = s.replace(".", "").replace(",", ".")
    try:
        d = Decimal(s)
    except InvalidOperation:
        return None
    return d if d > 0 else None


# ------------------------------------------------------------------ leitura
_ALIASES = {
    "codigo": {"codigo", "codigo composicao", "codigo insumo", "cod",
               "codigo sinapi", "item"},
    "descricao": {"descricao", "descricao composicao", "descricao insumo",
                  "descricao do item", "nome"},
    "unidade": {"unidade", "un", "und", "unidade de medida"},
    "preco": {"preco", "custo", "custo unitario", "preco unitario",
              "valor", "custo total", "preco mediano"},
    "uf": {"uf", "estado"},
    "mes": {"mes", "referencia", "mes referencia", "data referencia"},
}


def _mapa_cabecalho(linha) -> dict | None:
    idx = {}
    for i, cel in enumerate(linha):
        n = _norm(cel)
        for campo, nomes in _ALIASES.items():
            if n in nomes and campo not in idx:
                idx[campo] = i
    if {"codigo", "descricao", "unidade", "preco"} <= set(idx):
        return idx
    return None


def _linhas_csv(data: bytes):
    texto = None
    for enc in ("utf-8-sig", "latin-1"):
        try:
            texto = data.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if texto is None:
        raise RecusaPipeline("CSV ilegível (encoding)")
    amostra = texto[:8192]
    delim = max(";\t,", key=amostra.count)
    return [l for l in csv.reader(io.StringIO(texto), delimiter=delim)]


def _xml_seguro(data: bytes):
    if b"<!DOCTYPE" in data or b"<!ENTITY" in data:
        raise RecusaPipeline("XML com DOCTYPE/ENTITY recusado (XXE)")
    return ET.fromstring(data)


def _col_idx(ref: str) -> int:
    n = 0
    for ch in re.match(r"[A-Z]+", ref).group(0):
        n = n * 26 + (ord(ch) - 64)
    return n - 1


def _linhas_xlsx(data: bytes):
    """Primeira planilha do XLSX (sharedStrings + inlineStr + valores)."""
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise RecusaPipeline("XLSX inválido (não é ZIP)")
    nomes = zf.namelist()
    if len(nomes) > MAX_ENTRADAS_ZIP or \
            sum(i.file_size for i in zf.infolist()) > MAX_EXPANDIDO:
        raise RecusaPipeline("XLSX excede limites de segurança")
    compartilhadas = []
    if "xl/sharedStrings.xml" in nomes:
        raiz = _xml_seguro(zf.read("xl/sharedStrings.xml"))
        for si in raiz:
            compartilhadas.append("".join(
                t.text or "" for t in si.iter() if t.tag.endswith("}t")))
    folhas = sorted(n for n in nomes
                    if re.match(r"xl/worksheets/sheet\d+\.xml$", n))
    if not folhas:
        raise RecusaPipeline("XLSX sem planilha")
    raiz = _xml_seguro(zf.read(folhas[0]))
    linhas = []
    for row in raiz.iter():
        if not row.tag.endswith("}row"):
            continue
        celulas = {}
        for c in row:
            if not c.tag.endswith("}c"):
                continue
            ref = c.get("r", "")
            if not re.match(r"[A-Z]+\d+$", ref):
                continue
            tipo = c.get("t")
            valor = ""
            for filho in c:
                if filho.tag.endswith("}v"):
                    valor = filho.text or ""
                elif filho.tag.endswith("}is"):
                    valor = "".join(t.text or "" for t in filho.iter()
                                    if t.tag.endswith("}t"))
            if tipo == "s" and valor.isdigit() and \
                    int(valor) < len(compartilhadas):
                valor = compartilhadas[int(valor)]
            celulas[_col_idx(ref)] = valor
        if celulas:
            linhas.append([celulas.get(i, "")
                           for i in range(max(celulas) + 1)])
    return linhas


def _extrair_linhas(nome: str, data: bytes):
    """-> (linhas, formato, entradas). ZIP oficial: escolhe XLSX/CSV interno."""
    ext = Path(nome).suffix.lower()
    if ext == ".csv":
        return _linhas_csv(data), "csv", [nome]
    if ext == ".xlsx":
        return _linhas_xlsx(data), "xlsx", [nome]
    if ext == ".zip":
        try:
            zf = zipfile.ZipFile(io.BytesIO(data))
        except zipfile.BadZipFile:
            raise RecusaPipeline("ZIP inválido")
        infos = [i for i in zf.infolist() if not i.is_dir()]
        if len(infos) > MAX_ENTRADAS_ZIP or \
                sum(i.file_size for i in infos) > MAX_EXPANDIDO:
            raise RecusaPipeline("ZIP excede limites de segurança")
        for info in infos:  # path traversal nunca vira caminho em disco
            if ".." in Path(info.filename).parts or \
                    Path(info.filename).is_absolute():
                raise RecusaPipeline(
                    f"entrada ZIP insegura recusada: {info.filename!r}")
        candidatos = [i for i in infos
                      if Path(i.filename).suffix.lower() in (".xlsx", ".csv")]
        if not candidatos:
            raise RecusaPipeline("ZIP sem XLSX/CSV de base")
        # maior arquivo = relatório principal; demais ficam no manifesto
        escolhido = max(candidatos, key=lambda i: i.file_size)
        linhas, fmt, _ = _extrair_linhas(escolhido.filename,
                                         zf.read(escolhido))
        return linhas, f"zip+{fmt}", [i.filename for i in infos]
    raise RecusaPipeline(f"formato recusado: {ext or nome!r} (CSV/XLSX/ZIP)")


# ------------------------------------------------------------------ ingestão
def ingerir(nome: str, data: bytes, *, fonte: str, uf: str, mes: str,
            desonerado: bool, modo: str = "oficial",
            hoje: date | None = None) -> dict:
    """Ingere base fornecida pelo dono. Nunca baixa, nunca inventa preço.

    modo='oficial': fonte precisa declarar CAIXA+SINAPI.
    modo='teste':   fonte precisa declarar TESTE/FIXTURE (fixture rotulada,
                    jamais precifica proposta real — ver orcar()).
    Preço zerado/inválido, linha incompleta, UF divergente e código
    duplicado divergente vão para quarentena nomeada, fora da base.
    """
    hoje = hoje or date.today()
    if not data or len(data) > MAX_BYTES:
        raise RecusaPipeline("arquivo vazio ou acima do limite de 64 MiB")
    if modo not in ("oficial", "teste"):
        raise RecusaPipeline(f"modo inválido: {modo!r}")
    fonte_n = _norm(fonte)
    if modo == "oficial" and not ("caixa" in fonte_n and "sinapi" in fonte_n):
        raise RecusaPipeline(
            "modo oficial exige fonte declarada CAIXA/SINAPI; "
            f"recebido {fonte!r} — sem procedência, sem preço")
    if modo == "teste" and not ("teste" in fonte_n or "fixture" in fonte_n):
        raise RecusaPipeline("modo teste exige fonte rotulada TESTE/FIXTURE")
    if not re.fullmatch(r"[A-Z]{2}", uf or ""):
        raise RecusaPipeline(f"UF inválida: {uf!r}")
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", mes or ""):
        raise RecusaPipeline(f"mês de referência inválido: {mes!r}")
    if mes > hoje.strftime("%Y-%m"):
        raise RecusaPipeline(f"mês de referência futuro recusado: {mes}")
    if not isinstance(desonerado, bool):
        raise RecusaPipeline("desonerado precisa ser declarado (True/False)")

    linhas, formato, entradas = _extrair_linhas(nome, data)
    cab_idx, cab = None, None
    for i, linha in enumerate(linhas[:30]):  # título oficial antes do cabeçalho
        cab = _mapa_cabecalho(linha)
        if cab:
            cab_idx = i
            break
    if cab is None:
        raise RecusaPipeline(
            "cabeçalho não reconhecido (esperado código/descrição/"
            "unidade/preço) — layout mudou: parar e remapear, sem chute")

    registros, quarentena, vistos = {}, [], {}
    for n, linha in enumerate(linhas[cab_idx + 1:], start=cab_idx + 2):
        def cel(campo):
            i = cab.get(campo)
            return str(linha[i]).strip() if i is not None and i < len(linha) else ""
        codigo, descricao, unidade = cel("codigo"), cel("descricao"), cel("unidade")
        if not any((codigo, descricao, unidade, cel("preco"))):
            continue
        if not codigo or not descricao or not unidade:
            quarentena.append({"linha": n, "codigo": codigo or None,
                               "motivo": "linha incompleta "
                                         "(código/descrição/unidade)"})
            continue
        if cel("uf") and cel("uf").upper() != uf:
            quarentena.append({"linha": n, "codigo": codigo,
                               "motivo": f"UF {cel('uf')!r} divergente da "
                                         f"declarada {uf}"})
            continue
        preco = parse_preco(cel("preco"))
        if preco is None:
            quarentena.append({"linha": n, "codigo": codigo,
                               "motivo": "preço zerado/inválido — quarentena "
                                         "(relatório zerado não precifica)"})
            continue
        item = {"descricao": descricao, "unidade": mapa.norm_unidade(unidade),
                "preco": str(preco.quantize(CENT, rounding=ROUND_HALF_UP))}
        if codigo in vistos:
            if vistos[codigo] == item:
                quarentena.append({"linha": n, "codigo": codigo,
                                   "motivo": "duplicado idêntico ignorado"})
            else:
                registros.pop(codigo, None)
                quarentena.append({"linha": n, "codigo": codigo,
                                   "motivo": "duplicado DIVERGENTE — código "
                                             "inteiro em quarentena"})
            continue
        vistos[codigo] = item
        registros[codigo] = item
    if not registros:
        raise RecusaPipeline("nenhum registro válido — base recusada "
                             f"({len(quarentena)} em quarentena)")
    manifesto = {
        "arquivo": nome, "formato": formato, "entradas_zip": entradas,
        "sha256": _sha(data), "bytes": len(data), "fonte": fonte,
        "uf": uf, "mes": mes, "desonerado": desonerado, "modo": modo,
        "layout_fingerprint": _sha(json.dumps(
            sorted(cab), ensure_ascii=False).encode())[:16],
        "registros_validos": len(registros),
        "quarentena": len(quarentena),
        "ingerido_em": hoje.isoformat(),
        "aviso": "base do dono, não redistribuída; preço ausente = "
                 "ausência declarada, nunca zero nem estimativa",
        "selo": SELO,
    }
    return {"manifesto": manifesto, "registros": registros,
            "quarentena": quarentena}


def base_para_mapa(ingerida: dict) -> dict:
    """Adapta p/ o motor R75 (preço float só p/ compatibilidade interna)."""
    return {cod: {"descricao": r["descricao"], "unidade": r["unidade"],
                  "preco": float(r["preco"])}
            for cod, r in ingerida["registros"].items()}


# ------------------------------------------------------------------ fila RT
class FilaRT:
    """Fila de confirmação persistida + auditoria encadeada por hash."""

    def __init__(self, db_path: str | Path):
        self.db = sqlite3.connect(str(db_path))
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS fila(
          elemento_id TEXT PRIMARY KEY, categoria TEXT, prioridade TEXT,
          estado TEXT, veredito TEXT, candidatos TEXT, codigo TEXT,
          confirmado_por TEXT, justificativa TEXT, mes_base TEXT,
          registro TEXT);
        CREATE TABLE IF NOT EXISTS auditoria(
          seq INTEGER PRIMARY KEY AUTOINCREMENT, evento TEXT, detalhe TEXT,
          hash_anterior TEXT, hash TEXT);
        """)
        self.db.commit()

    def _auditar(self, evento, detalhe):
        ant = self.db.execute(
            "SELECT hash FROM auditoria ORDER BY seq DESC LIMIT 1").fetchone()
        anterior = ant["hash"] if ant else "GENESIS"
        corpo = json.dumps({"evento": evento, "detalhe": detalhe,
                            "anterior": anterior}, ensure_ascii=False,
                           sort_keys=True)
        self.db.execute(
            "INSERT INTO auditoria(evento,detalhe,hash_anterior,hash) "
            "VALUES(?,?,?,?)", (evento, json.dumps(detalhe, ensure_ascii=False),
                                anterior, _sha(corpo.encode())))

    def verificar_auditoria(self) -> bool:
        anterior = "GENESIS"
        for r in self.db.execute("SELECT * FROM auditoria ORDER BY seq"):
            corpo = json.dumps({"evento": r["evento"],
                                "detalhe": json.loads(r["detalhe"]),
                                "anterior": anterior},
                               ensure_ascii=False, sort_keys=True)
            if r["hash_anterior"] != anterior or r["hash"] != _sha(corpo.encode()):
                return False
            anterior = r["hash"]
        return True

    def sincronizar(self, fichas, ingerida: dict) -> dict:
        """(Re)avalia candidatos. Confirmado vigente NÃO é sobrescrito."""
        base = base_para_mapa(ingerida)
        mes = ingerida["manifesto"]["mes"]
        contagem = {}
        for f in fichas:
            atual = self.db.execute(
                "SELECT estado FROM fila WHERE elemento_id=?",
                (f["id"],)).fetchone()
            if atual and atual["estado"] == "confirmado_vigente":
                contagem["confirmado_vigente"] = \
                    contagem.get("confirmado_vigente", 0) + 1
                continue
            av = mapa.avaliar_candidatos(f, base)
            estado = {"nao_precificavel": "nao_precificavel",
                      "ambiguo_fila_humana": "ambiguo",
                      "sem_candidato": "sem_candidato"}.get(
                          av["veredito"], "pendente")
            self.db.execute(
                "INSERT INTO fila(elemento_id,categoria,prioridade,estado,"
                "veredito,candidatos,mes_base) VALUES(?,?,?,?,?,?,?) "
                "ON CONFLICT(elemento_id) DO UPDATE SET categoria=excluded."
                "categoria,prioridade=excluded.prioridade,estado=excluded."
                "estado,veredito=excluded.veredito,candidatos=excluded."
                "candidatos,mes_base=excluded.mes_base",
                (f["id"], f["categoria"], f.get("prioridade"), estado,
                 av["veredito"],
                 json.dumps(av["candidatos"], ensure_ascii=False), mes))
            contagem[estado] = contagem.get(estado, 0) + 1
        self._auditar("sincronizar", {"mes": mes, "contagem": contagem,
                                      "sha256_base":
                                      ingerida["manifesto"]["sha256"]})
        self.db.commit()
        return contagem

    def confirmar(self, ficha, codigo, ingerida, *, confirmado_por,
                  justificativa="", data_confirmacao=None):
        if ficha["categoria"] in (mapa.CAT_RECEITA, mapa.CAT_CONDICIONAL) \
                and not justificativa.strip():
            raise RecusaPipeline(
                f"{ficha['id']} é {ficha['categoria']}: confirmação exige "
                "justificativa registrada do profissional/RT")
        registro = mapa.confirmar_depara(
            ficha, codigo, base_para_mapa(ingerida),
            mes_base=ingerida["manifesto"]["mes"],
            confirmado_por=confirmado_por,
            data_confirmacao=data_confirmacao or date.today().isoformat(),
            justificativa=justificativa)
        self.db.execute(
            "INSERT INTO fila(elemento_id,categoria,prioridade,estado,"
            "veredito,candidatos,codigo,confirmado_por,justificativa,"
            "mes_base,registro) VALUES(?,?,?,'confirmado_vigente',"
            "'confirmado','[]',?,?,?,?,?) ON CONFLICT(elemento_id) DO "
            "UPDATE SET estado='confirmado_vigente',codigo=excluded.codigo,"
            "confirmado_por=excluded.confirmado_por,justificativa=excluded."
            "justificativa,mes_base=excluded.mes_base,registro=excluded.registro",
            (ficha["id"], ficha["categoria"], ficha.get("prioridade"), codigo,
             confirmado_por, justificativa, registro["mes_base"],
             json.dumps(registro, ensure_ascii=False)))
        self._auditar("confirmar", {"elemento_id": ficha["id"],
                                    "codigo": codigo,
                                    "confirmado_por": confirmado_por,
                                    "hash_registro": registro["hash"]})
        self.db.commit()
        return registro

    def recusar(self, elemento_id, *, recusado_por, motivo):
        if not (recusado_por or "").strip() or not (motivo or "").strip():
            raise RecusaPipeline("recusa exige quem e motivo")
        cur = self.db.execute(
            "UPDATE fila SET estado='recusado_rt',confirmado_por=?,"
            "justificativa=? WHERE elemento_id=?",
            (recusado_por, motivo, elemento_id))
        if cur.rowcount == 0:
            raise RecusaPipeline(f"elemento fora da fila: {elemento_id}")
        self._auditar("recusar", {"elemento_id": elemento_id,
                                  "por": recusado_por, "motivo": motivo})
        self.db.commit()

    def revalidar(self, fichas_por_id, ingerida_nova) -> dict:
        """Mês novo: de-para que não sobrevive suspende e bloqueia preço."""
        base = base_para_mapa(ingerida_nova)
        mes = ingerida_nova["manifesto"]["mes"]
        resultado = {"vigentes": 0, "suspensos": []}
        for r in self.db.execute(
                "SELECT * FROM fila WHERE estado='confirmado_vigente'"):
            registro = json.loads(r["registro"])
            novo = mapa.revalidar_depara(
                registro, fichas_por_id[r["elemento_id"]], base, mes_novo=mes)
            if novo["estado"] == "vigente":
                resultado["vigentes"] += 1
                self.db.execute(
                    "UPDATE fila SET mes_base=?,registro=? WHERE elemento_id=?",
                    (mes, json.dumps(novo, ensure_ascii=False),
                     r["elemento_id"]))
            else:
                resultado["suspensos"].append(
                    {"elemento_id": r["elemento_id"],
                     "motivo": novo["revalidacao"]})
                self.db.execute(
                    "UPDATE fila SET estado='suspenso',mes_base=?,registro=? "
                    "WHERE elemento_id=?",
                    (mes, json.dumps(novo, ensure_ascii=False),
                     r["elemento_id"]))
        self._auditar("revalidar", {"mes": mes, **resultado})
        self.db.commit()
        return resultado

    def deparas_vigentes(self) -> dict:
        return {r["elemento_id"]: json.loads(r["registro"])
                for r in self.db.execute(
                    "SELECT * FROM fila WHERE estado='confirmado_vigente'")}

    def cobertura(self, fichas) -> dict:
        vigentes = len(self.deparas_vigentes())
        mapeaveis = sum(1 for f in fichas
                        if f["categoria"] != mapa.CAT_NAO)
        estados = {}
        for r in self.db.execute(
                "SELECT estado,COUNT(*) n FROM fila GROUP BY estado"):
            estados[r["estado"]] = r["n"]
        return {"confirmados_vigentes": vigentes,
                "cobertura": f"{vigentes}/{len(fichas)}",
                "cobertura_sobre_mapeaveis": f"{vigentes}/{mapeaveis}",
                "mapeaveis": mapeaveis, "total": len(fichas),
                "estados_fila": estados, "selo": SELO}


# ------------------------------------------------------------------ BDI/ABC
def bdi_componentes(ac=0, df=0, r=0, sg=0, l=0, tributos=0) -> dict:
    """BDI % = ((1+AC+SG+R)(1+DF)(1+L))/(1−T)−1, componentes declarados.

    Faixas de referência TCU são AVISO, nunca clamp: quem declara é o
    profissional; componente fora de [0,1) é recusado.
    """
    comp = {"AC": ac, "DF": df, "R": r, "SG": sg, "L": l, "T": tributos}
    dec = {}
    for nome, v in comp.items():
        try:
            d = Decimal(str(v))
        except InvalidOperation:
            raise RecusaPipeline(f"componente BDI {nome} inválido: {v!r}")
        if d < 0 or d >= 1:
            raise RecusaPipeline(f"componente BDI {nome}={v} fora de [0,1)")
        dec[nome] = d
    pct = (((1 + dec["AC"] + dec["SG"] + dec["R"]) * (1 + dec["DF"])
            * (1 + dec["L"])) / (1 - dec["T"]) - 1) * 100
    avisos = []
    if pct > 30:
        avisos.append("BDI acima de 30%: conferir contra referência TCU "
                      "do tipo de obra (aviso, sem clamp)")
    if all(d == 0 for d in dec.values()):
        avisos.append("BDI zerado declarado: total sem BDI — confirmar "
                      "se é intenção do profissional")
    return {"bdi_pct": str(pct.quantize(CENT, rounding=ROUND_HALF_UP)),
            "componentes": {k: str(v) for k, v in dec.items()},
            "formula": "((1+AC+SG+R)(1+DF)(1+L))/(1-T)-1",
            "avisos": avisos,
            "declaracao": "componentes declarados pelo profissional; "
                          "software não escolhe BDI"}


def orcar(itens, fila: FilaRT, ingerida: dict, *, bdi: dict,
          uso: str = "proposta") -> dict:
    """Orçamento Decimal. Só de-para confirmado vigente precifica.

    uso='proposta' com base modo teste = RECUSA (fixture não vira preço).
    """
    modo = ingerida["manifesto"]["modo"]
    if uso == "proposta" and modo != "oficial":
        raise RecusaPipeline(
            "base em modo teste/fixture não precifica proposta — "
            "ingerir arquivo oficial CAIXA/SINAPI do dono")
    if uso not in ("proposta", "demonstracao"):
        raise RecusaPipeline(f"uso inválido: {uso!r}")
    deparas = fila.deparas_vigentes()
    linhas, ausencias = [], []
    for it in itens:
        eid, q = it.get("elemento_id"), it.get("quantidade")
        try:
            qd = Decimal(str(q))
        except InvalidOperation:
            raise RecusaPipeline(f"quantidade inválida em {eid}: {q!r}")
        if isinstance(q, bool) or qd <= 0:
            raise RecusaPipeline(f"quantidade inválida em {eid}: {q!r}")
        dep = deparas.get(eid)
        if not dep:
            ausencias.append({"elemento_id": eid,
                              "motivo": "sem de-para confirmado vigente "
                                        "(fila RT) — ausência declarada"})
            continue
        reg = ingerida["registros"].get(dep["codigo"])
        if reg is None:
            ausencias.append({"elemento_id": eid,
                              "motivo": f"código {dep['codigo']} ausente "
                                        "na base ingerida"})
            continue
        preco = Decimal(reg["preco"])
        total = (qd * preco).quantize(CENT, rounding=ROUND_HALF_UP)
        linhas.append({"elemento_id": eid, "codigo": dep["codigo"],
                       "descricao": reg["descricao"],
                       "unidade": reg["unidade"],
                       "quantidade": str(qd), "preco_unitario": str(preco),
                       "total": str(total)})
    subtotal = sum((Decimal(l["total"]) for l in linhas), Decimal(0))
    linhas.sort(key=lambda l: -Decimal(l["total"]))
    acum = Decimal(0)
    for l in linhas:
        antes = (100 * acum / subtotal) if subtotal else Decimal(0)
        acum += Decimal(l["total"])
        l["abc"] = "A" if antes < 80 else ("B" if antes < 95 else "C")
        l["pct_acumulado"] = str(
            (100 * acum / subtotal).quantize(Decimal("0.1"))
            if subtotal else Decimal(0))
    bdi_pct = Decimal(bdi["bdi_pct"])
    total_bdi = (subtotal * (1 + bdi_pct / 100)).quantize(
        CENT, rounding=ROUND_HALF_UP)
    m = ingerida["manifesto"]
    return {
        "linhas": linhas, "ausencias_sem_preco": ausencias,
        "subtotal_precificado": str(subtotal.quantize(CENT)),
        "bdi": bdi, "total_com_bdi": str(total_bdi),
        "cobertura_itens": f"{len(linhas)}/{len(itens)} itens precificados",
        "fonte": f"{m['fonte']} · {m['uf']} · {m['mes']} · "
                 f"{'desonerado' if m['desonerado'] else 'não desonerado'}"
                 f" · sha256 {m['sha256'][:12]}…",
        "modo_base": modo, "uso": uso,
        "aviso": "total só dos itens com de-para confirmado vigente e "
                 "preço na base fornecida; ausência nunca entra como zero; "
                 "orçamento parcial não é preço da obra",
        "selo": SELO,
    }


# ------------------------------------------------------------------ exportar
def exportar_csv(orc: dict) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["Aurion BIM — planilha orçamentária (Saturno)"])
    w.writerow(["Fonte", orc["fonte"]])
    w.writerow(["Cobertura", orc["cobertura_itens"]])
    w.writerow(["Selo", orc["selo"]])
    w.writerow([])
    w.writerow(["elemento", "codigo", "descricao", "unidade", "quantidade",
                "preco_unitario", "total", "abc", "pct_acumulado"])
    for l in orc["linhas"]:
        w.writerow([l["elemento_id"], l["codigo"], l["descricao"],
                    l["unidade"], l["quantidade"], l["preco_unitario"],
                    l["total"], l["abc"], l["pct_acumulado"]])
    w.writerow([])
    w.writerow(["subtotal_precificado", orc["subtotal_precificado"]])
    w.writerow(["bdi_pct", orc["bdi"]["bdi_pct"]])
    w.writerow(["total_com_bdi", orc["total_com_bdi"]])
    w.writerow([])
    w.writerow(["AUSÊNCIAS SEM PREÇO (fora do total, nunca zero)"])
    for a in orc["ausencias_sem_preco"]:
        w.writerow([a["elemento_id"], a["motivo"]])
    return buf.getvalue()


def exportar_xlsx(orc: dict) -> bytes:
    """XLSX mínimo válido (inlineStr), sem dependência externa."""
    linhas = [["Aurion BIM — planilha orçamentária (Saturno)"],
              ["Fonte", orc["fonte"]], ["Cobertura", orc["cobertura_itens"]],
              ["Selo", orc["selo"]], [],
              ["elemento", "codigo", "descricao", "unidade", "quantidade",
               "preco_unitario", "total", "abc", "pct_acumulado"]]
    for l in orc["linhas"]:
        linhas.append([l["elemento_id"], l["codigo"], l["descricao"],
                       l["unidade"], l["quantidade"], l["preco_unitario"],
                       l["total"], l["abc"], l["pct_acumulado"]])
    linhas += [[], ["subtotal_precificado", orc["subtotal_precificado"]],
               ["bdi_pct", orc["bdi"]["bdi_pct"]],
               ["total_com_bdi", orc["total_com_bdi"]], [],
               ["AUSÊNCIAS SEM PREÇO (fora do total, nunca zero)"]]
    linhas += [[a["elemento_id"], a["motivo"]]
               for a in orc["ausencias_sem_preco"]]

    def celula(ref, valor):
        return (f'<c r="{ref}" t="inlineStr"><is><t>'
                f'{xml_escape(str(valor))}</t></is></c>')

    rows = []
    for i, linha in enumerate(linhas, start=1):
        cels = "".join(celula(f"{chr(65+j) if j < 26 else 'A'+chr(65+j-26)}{i}",
                              v) for j, v in enumerate(linha))
        rows.append(f'<row r="{i}">{cels}</row>')
    sheet = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
             '<worksheet xmlns="http://schemas.openxmlformats.org/'
             'spreadsheetml/2006/main"><sheetData>'
             + "".join(rows) + "</sheetData></worksheet>")
    workbook = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<workbook xmlns="http://schemas.openxmlformats.org/'
                'spreadsheetml/2006/main" xmlns:r="http://schemas.'
                'openxmlformats.org/officeDocument/2006/relationships">'
                '<sheets><sheet name="Orcamento" sheetId="1" r:id="rId1"/>'
                "</sheets></workbook>")
    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/'
            'package/2006/relationships"><Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/'
            'relationships/officeDocument" Target="xl/workbook.xml"/>'
            "</Relationships>")
    wb_rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
               '<Relationships xmlns="http://schemas.openxmlformats.org/'
               'package/2006/relationships"><Relationship Id="rId1" '
               'Type="http://schemas.openxmlformats.org/officeDocument/'
               '2006/relationships/worksheet" '
               'Target="worksheets/sheet1.xml"/></Relationships>')
    tipos = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
             '<Types xmlns="http://schemas.openxmlformats.org/package/2006/'
             'content-types"><Default Extension="rels" ContentType='
             '"application/vnd.openxmlformats-package.relationships+xml"/>'
             '<Default Extension="xml" ContentType="application/xml"/>'
             '<Override PartName="/xl/workbook.xml" ContentType='
             '"application/vnd.openxmlformats-officedocument.'
             'spreadsheetml.sheet.main+xml"/>'
             '<Override PartName="/xl/worksheets/sheet1.xml" ContentType='
             '"application/vnd.openxmlformats-officedocument.'
             'spreadsheetml.worksheet+xml"/></Types>')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", tipos)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("xl/workbook.xml", workbook)
        zf.writestr("xl/_rels/workbook.xml.rels", wb_rels)
        zf.writestr("xl/worksheets/sheet1.xml", sheet)
    return buf.getvalue()


# Fixture SINTÉTICA rotulada — prova o motor, NÃO é SINAPI.
FIXTURE_TESTE_CSV = (
    "codigo;descricao;unidade;preco;uf\n"
    "TESTE-ALV-01;Alvenaria de bloco ceramico de vedacao com argamassa;m2;10,00;MG\n"
    "TESTE-POR-01;Porta de madeira de giro com batente ferragem e fechadura;un;40,00;MG\n"
    "TESTE-ZER-01;Item com preco zerado de relatorio;m2;0,00;MG\n"
).encode()
