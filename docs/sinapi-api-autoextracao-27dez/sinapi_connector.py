#!/usr/bin/env python3
"""Aurion BIM — conector SINAPI mensal (stdlib apenas).

Regras pétreas:
- Preço só com fonte/data/UF/mês/desoneração. Sem dado = ausência declarada,
  nunca preço inventado, nunca zero disfarçado.
- Download só de URL oficial configurável e verificada pelo dono
  (https + host caixa.gov.br), respeitando robots.txt, 1 requisição por
  execução, com User-Agent identificável. Sem scraping de páginas,
  sem contornar login/captcha/termos.
- Arquivo local (baixado manualmente da fonte oficial) é a via primária
  até o download real ser conferido no navegador vivo.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import sys
import time
import unicodedata
import zipfile
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib import robotparser
from urllib.parse import parse_qs, quote, unquote, urlparse
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

FONTE_PADRAO = "SINAPI — CAIXA/IBGE (relatório mensal oficial)"
ATRIBUICAO = ("Fonte: SINAPI, Sistema Nacional de Pesquisa de Custos e Índices "
              "da Construção Civil — CAIXA Econômica Federal / IBGE. "
              "Preço de referência, sem BDI; conferir mês/UF/regime.")
UFS = {"AC","AL","AM","AP","BA","CE","DF","ES","GO","MA","MG","MS","MT","PA",
       "PB","PE","PI","PR","RJ","RN","RO","RR","RS","SC","SE","SP","TO"}
HOSTS_OFICIAIS = {"caixa.gov.br", "www.caixa.gov.br"}
MAX_BYTES = 120 * 1024 * 1024          # teto do arquivo baixado/lido
MAX_UNCOMPRESSED = 400 * 1024 * 1024   # teto descompactado (zip-bomb)
MAX_ENTRIES = 200
MAX_RATIO = 200                        # razão compressão suspeita
USER_AGENT = "AurionBIM-SINAPI-connector/0.1 (download mensal oficial; contato do dono)"


class SinapiError(ValueError):
    pass


@dataclass
class Registro:
    codigo: str
    descricao: str
    unidade: str
    preco: str | None          # Decimal serializado; None = sem preço na fonte
    uf: str
    mes: str                   # YYYY-MM (mês de referência)
    desonerado: bool
    tipo: str                  # I insumo | C composição | ? não declarado
    fonte: str
    data_referencia: str       # = mes, explícito em toda resposta


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s or ""))
    s = "".join(c for c in s if not unicodedata.combining(c)).strip().lower()
    return re.sub(r"\s+", " ", s)  # cabeçalho real: "Código do\nInsumo"


def parse_preco(v) -> str | None:
    """'1.234,56'/'1234.56' -> '1234.56'; vazio/'-' -> None (ausência)."""
    if v is None:
        return None
    s = str(v).strip().replace("R$", "").strip()
    if s in ("", "-", "--", "—") or _norm(s) in ("sem preco", "sem custo", "n/a"):
        return None
    if "," in s:                       # formato BR
        s = s.replace(".", "").replace(",", ".")
    try:
        d = Decimal(s)
    except InvalidOperation:
        raise SinapiError(f"preço não numérico na fonte: {v!r}")
    if d < 0:
        raise SinapiError(f"preço negativo na fonte: {v!r}")
    return format(d.normalize(), "f")


def validar_mes(mes: str) -> str:
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", mes or ""):
        raise SinapiError(f"mês de referência inválido (esperado YYYY-MM): {mes!r}")
    return mes


def validar_uf(uf: str) -> str:
    uf = (uf or "").strip().upper()
    if uf not in UFS:
        raise SinapiError(f"UF inválida: {uf!r}")
    return uf


def parse_desonerado(v, padrao: bool | None) -> bool:
    if v is None or str(v).strip() == "":
        if padrao is None:
            raise SinapiError("regime desonerado/não-desonerado não declarado "
                              "(coluna ausente e --desonerado não informado)")
        return padrao
    n = _norm(v)
    if n in ("sim", "s", "true", "1", "desonerado", "com desoneracao"):
        return True
    if n in ("nao", "n", "false", "0", "nao desonerado", "sem desoneracao", "onerado"):
        return False
    raise SinapiError(f"valor de desoneração não reconhecido: {v!r}")


# ---------------------------------------------------------------- parsers
_SINONIMOS = {
    "codigo": {"codigo", "cod", "codigo sinapi", "codigo do insumo",
               "codigo da composicao", "item"},
    "descricao": {"descricao", "descricao do insumo", "descricao da composicao",
                  "nome", "servico", "insumo/composicao"},
    "unidade": {"unidade", "un", "und", "unidade de medida"},
    "preco": {"preco", "custo", "preco mediano", "custo unitario",
              "preco unitario", "valor", "mediana", "custo (r$)",
              "preco (r$)", "precos medianos (r$)"},
    "uf": {"uf", "estado"},
    "desonerado": {"desonerado", "regime", "desoneracao"},
    "tipo": {"tipo", "insumo/composicao (i/c)", "i/c"},
}


def _mapa_cabecalho(linha: list[str]) -> dict[str, int] | None:
    mapa: dict[str, int] = {}
    for i, cel in enumerate(linha):
        n = _norm(cel)
        for campo, nomes in _SINONIMOS.items():
            if n in nomes and campo not in mapa:
                mapa[campo] = i
        if n.upper() in UFS:           # formato largo: coluna por UF
            mapa[f"uf:{n.upper()}"] = i
    if "codigo" in mapa and "descricao" in mapa and (
            "preco" in mapa or any(k.startswith("uf:") for k in mapa)):
        return mapa
    return None


def linhas_para_registros(linhas, *, mes, fonte, uf_padrao=None,
                          desonerado_padrao=None, tipo_padrao="?"):
    """Detecta cabeçalho nas primeiras 30 linhas; suporta formato longo
    (coluna preco+uf) e largo (uma coluna de preço por UF, como nos
    relatórios 2025+ com todas as UF — a conferir no arquivo real)."""
    validar_mes(mes)
    mapa, inicio = None, None
    for i, linha in enumerate(linhas[:30]):
        mapa = _mapa_cabecalho([str(c) for c in linha])
        if mapa:
            inicio = i + 1
            if not any(k.startswith("uf:") for k in mapa):
                # Composições reais: UF no topo (linha 4), cabeçalho só
                # repete "Custo (R$)" + "%AS" por UF, na mesma ordem.
                ufs_topo = []
                for topo in linhas[:i]:
                    for cel in topo:
                        u = str(cel).strip().upper()
                        if u in UFS and u not in ufs_topo:
                            ufs_topo.append(u)
                cols_custo = [j for j, cel in enumerate(linha)
                              if _norm(cel) in _SINONIMOS["preco"]]
                if len(ufs_topo) >= 2 and len(cols_custo) == len(ufs_topo):
                    for uf, j in zip(ufs_topo, cols_custo):
                        mapa[f"uf:{uf}"] = j
            break
    if mapa is None:
        raise SinapiError("cabeçalho não reconhecido (precisa código+descrição+"
                          "preço ou colunas por UF) — conferir layout real da planilha")
    registros, ignoradas = [], 0
    for linha in linhas[inicio:]:
        def cel(campo):
            i = mapa.get(campo)
            return linha[i] if i is not None and i < len(linha) else None
        codigo = str(cel("codigo") or "").strip()
        # códigos numéricos vindos do XLSX podem vir como '12345.0'
        if re.fullmatch(r"\d+\.0", codigo):
            codigo = codigo[:-2]
        descricao = str(cel("descricao") or "").strip()
        if not codigo or not descricao:
            ignoradas += 1
            continue
        if not re.fullmatch(r"[A-Za-z0-9._\-]{1,32}", codigo):
            raise SinapiError(f"código fora do padrão na fonte: {codigo!r}")
        deson = parse_desonerado(cel("desonerado"), desonerado_padrao)
        tipo = str(cel("tipo") or tipo_padrao).strip().upper()[:1] or "?"
        if tipo not in ("I", "C"):
            tipo = "?"
        base = dict(codigo=codigo, descricao=descricao,
                    unidade=str(cel("unidade") or "").strip().upper(),
                    mes=mes, desonerado=deson, tipo=tipo, fonte=fonte,
                    data_referencia=mes)
        colunas_uf = {k[3:]: i for k, i in mapa.items() if k.startswith("uf:")}
        if colunas_uf:
            for uf, i in sorted(colunas_uf.items()):
                preco = parse_preco(linha[i] if i < len(linha) else None)
                registros.append(Registro(preco=preco, uf=uf, **base))
        else:
            uf = validar_uf(str(cel("uf") or uf_padrao or ""))
            registros.append(Registro(preco=parse_preco(cel("preco")), uf=uf, **base))
    if not registros:
        raise SinapiError("nenhum registro válido após o cabeçalho")
    return registros, {"linhas_ignoradas": ignoradas, "cabecalho_linha": inicio}


def parse_csv_bytes(data: bytes, **kw):
    texto = None
    for enc in ("utf-8-sig", "latin-1"):
        try:
            texto = data.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    amostra = texto[:8192]
    try:
        dialeto = csv.Sniffer().sniff(amostra, delimiters=";,\t|")
        delim = dialeto.delimiter
    except csv.Error:
        delim = ";" if amostra.count(";") >= amostra.count(",") else ","
    linhas = list(csv.reader(io.StringIO(texto), delimiter=delim))
    return linhas_para_registros(linhas, **kw)


# --- XLSX mínimo (zip + XML), sem dependência externa --------------------
_NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
       "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}


def _xml_seguro(data: bytes):
    if b"<!DOCTYPE" in data[:4096] or b"<!ENTITY" in data[:8192]:
        raise SinapiError("XML com DOCTYPE/ENTITY recusado (XXE/billion-laughs)")
    return ET.fromstring(data)


def _col_idx(ref: str) -> int:
    letras = re.match(r"[A-Z]+", ref or "")
    n = 0
    for ch in (letras.group(0) if letras else ""):
        n = n * 26 + (ord(ch) - 64)
    return n - 1


def _zip_seguro(zf: zipfile.ZipFile) -> list[zipfile.ZipInfo]:
    infos = zf.infolist()
    if len(infos) > MAX_ENTRIES:
        raise SinapiError(f"zip com entradas demais ({len(infos)} > {MAX_ENTRIES})")
    total = 0
    for info in infos:
        nome = info.filename
        if nome.startswith("/") or ".." in Path(nome).parts or "\\" in nome:
            raise SinapiError(f"entrada zip com path traversal recusada: {nome!r}")
        total += info.file_size
        if info.file_size > MAX_UNCOMPRESSED or total > MAX_UNCOMPRESSED:
            raise SinapiError("zip descompactado acima do teto (zip-bomb?)")
        if info.compress_size and info.file_size / max(info.compress_size, 1) > MAX_RATIO \
                and info.file_size > 10 * 1024 * 1024:
            raise SinapiError(f"razão de compressão suspeita em {nome!r} (zip-bomb?)")
    return infos


def parse_xlsx_bytes(data: bytes, **kw):
    """Lê a primeira aba (ou todas, concatenando as que tiverem cabeçalho
    reconhecível). Fórmulas: usa o valor cacheado <v>, nunca avalia."""
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as e:
        raise SinapiError(f"XLSX inválido: {e}")
    _zip_seguro(zf)
    nomes = set(zf.namelist())
    compartilhadas: list[str] = []
    if "xl/sharedStrings.xml" in nomes:
        raiz = _xml_seguro(zf.read("xl/sharedStrings.xml"))
        for si in raiz.findall("m:si", _NS):
            compartilhadas.append("".join(t.text or "" for t in si.iter(
                f"{{{_NS['m']}}}t")))
    abas = sorted(n for n in nomes
                  if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n))
    if not abas:
        raise SinapiError("XLSX sem abas (xl/worksheets/sheet*.xml)")
    todos, meta_total = [], {"abas_lidas": 0, "linhas_ignoradas": 0}
    ultimo_erro = None
    for aba in abas:
        raiz = _xml_seguro(zf.read(aba))
        linhas = []
        for row in raiz.iter(f"{{{_NS['m']}}}row"):
            celulas: dict[int, str] = {}
            for c in row.findall("m:c", _NS):
                idx = _col_idx(c.get("r", ""))
                tipo = c.get("t")
                v = c.find("m:v", _NS)
                if tipo == "s" and v is not None and v.text is not None:
                    valor = compartilhadas[int(v.text)]
                elif tipo == "inlineStr":
                    valor = "".join(t.text or "" for t in c.iter(f"{{{_NS['m']}}}t"))
                elif v is not None:
                    valor = v.text or ""
                    # Composições reais: código só na fórmula
                    # HYPERLINK("..."&...,104658), <v> cacheado = 0.
                    f = c.find("m:f", _NS)
                    if f is not None and f.text:
                        m = re.fullmatch(
                            r'HYPERLINK\(.+,\s*(\d+)\)', f.text.strip(),
                            re.DOTALL)
                        if m:
                            valor = m.group(1)
                else:
                    valor = ""
                celulas[idx] = valor
            if celulas:
                linhas.append([celulas.get(i, "") for i in range(max(celulas) + 1)])
        # Layout real 2025+: regime/tipo vêm do título da aba; abas que
        # não são preço (coeficientes, % mão de obra, manutenções,
        # sem encargos, analítico) NUNCA viram preço.
        titulo = _norm(" ".join(str(c) for linha in linhas[:5] for c in linha))
        kw_aba = dict(kw)
        if "relatorio de precos de insumos" in titulo or \
                "relatorio de custos de composicoes" in titulo:
            if "sem desoneracao" in titulo:
                kw_aba["desonerado_padrao"] = False
            elif "com desoneracao" in titulo:
                kw_aba["desonerado_padrao"] = True
            else:
                ultimo_erro = SinapiError(
                    "aba de preço sem regime no título — ignorada")
                continue
            kw_aba["tipo_padrao"] = "I" if "insumos" in titulo else "C"
        elif any(t in titulo for t in (
                "familias e coeficientes", "manutencoes",
                "porcentagem de mao de obra", "sem encargos sociais",
                "analitico", "pesquisa por termos")):
            ultimo_erro = SinapiError("aba não-preço ignorada (título real)")
            continue
        try:
            regs, meta = linhas_para_registros(linhas, **kw_aba)
        except SinapiError as e:
            ultimo_erro = e
            continue
        todos.extend(regs)
        meta_total["abas_lidas"] += 1
        meta_total["linhas_ignoradas"] += meta["linhas_ignoradas"]
    if not todos:
        raise ultimo_erro or SinapiError("nenhuma aba com cabeçalho reconhecível")
    return todos, meta_total


def parse_bundle_zip(data: bytes, **kw):
    """ZIP oficial mensal: lê membros .xlsx/.csv em memória, sem extrair
    para disco (sem traversal), com tetos anti zip-bomb."""
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as e:
        raise SinapiError(f"ZIP inválido: {e}")
    infos = _zip_seguro(zf)
    todos, membros = [], []
    for info in infos:
        nome = info.filename.lower()
        if nome.endswith("/"):
            continue
        if not (nome.endswith(".xlsx") or nome.endswith(".csv")):
            membros.append({"arquivo": info.filename, "ignorado": "formato não lido"})
            continue
        conteudo = zf.read(info)
        try:
            regs, _ = (parse_xlsx_bytes if nome.endswith(".xlsx")
                       else parse_csv_bytes)(conteudo, **kw)
        except SinapiError as e:
            membros.append({"arquivo": info.filename, "ignorado": str(e)})
            continue
        todos.extend(regs)
        membros.append({"arquivo": info.filename, "registros": len(regs)})
    if not todos:
        raise SinapiError(f"nenhum membro legível no ZIP: {membros}")
    return todos, {"membros": membros}


def parse_arquivo(nome: str, data: bytes, **kw):
    if len(data) > MAX_BYTES:
        raise SinapiError(f"arquivo acima do teto ({len(data)} > {MAX_BYTES})")
    n = nome.lower()
    if n.endswith(".csv"):
        return parse_csv_bytes(data, **kw)
    if n.endswith(".xlsx"):
        return parse_xlsx_bytes(data, **kw)
    if n.endswith(".zip"):
        return parse_bundle_zip(data, **kw)
    raise SinapiError(f"formato não suportado: {nome!r} (csv/xlsx/zip oficial)")


# ---------------------------------------------------------------- cache
def ingerir(cache_dir: Path, nome_origem: str, data: bytes, *, mes, fonte,
            uf_padrao=None, desonerado_padrao=None, tipo_padrao="?",
            url_origem=None) -> dict:
    """Cache versionado por mês+hash; idempotente: mesmo conteúdo no mesmo
    mês não reescreve nem duplica."""
    validar_mes(mes)
    sha = hashlib.sha256(data).hexdigest()
    destino = Path(cache_dir) / mes / sha[:16]
    manifesto_path = destino / "manifesto.json"
    if manifesto_path.exists():
        m = json.loads(manifesto_path.read_text(encoding="utf-8"))
        m["idempotente"] = True
        return m
    registros, meta = parse_arquivo(
        nome_origem, data, mes=mes, fonte=fonte, uf_padrao=uf_padrao,
        desonerado_padrao=desonerado_padrao, tipo_padrao=tipo_padrao)
    destino.mkdir(parents=True, exist_ok=True)
    manifesto = {
        "fonte": fonte, "atribuicao": ATRIBUICAO, "mes_referencia": mes,
        "arquivo_origem": Path(nome_origem).name, "url_origem": url_origem,
        "sha256": sha, "bytes": len(data), "registros": len(registros),
        "com_preco": sum(1 for r in registros if r.preco is not None),
        "sem_preco": sum(1 for r in registros if r.preco is None),
        "ufs": sorted({r.uf for r in registros}),
        "desonerado": sorted({r.desonerado for r in registros}),
        "ingerido_em": datetime.now(timezone.utc).isoformat(),
        "meta_parser": meta, "idempotente": False,
    }
    tmp = destino / ".tmp"
    tmp.write_text(json.dumps([asdict(r) for r in registros],
                              ensure_ascii=False), encoding="utf-8")
    tmp.replace(destino / "registros.json")
    tmp.write_text(json.dumps(manifesto, ensure_ascii=False, indent=2),
                   encoding="utf-8")
    tmp.replace(manifesto_path)
    return manifesto


def carregar_cache(cache_dir: Path):
    registros, manifestos = [], []
    base = Path(cache_dir)
    if base.exists():
        for mp in sorted(base.glob("*/*/manifesto.json")):
            manifestos.append(json.loads(mp.read_text(encoding="utf-8")))
            registros.extend(json.loads(
                (mp.parent / "registros.json").read_text(encoding="utf-8")))
    return registros, manifestos


# ------------------------------------------------------- download oficial
def validar_url_oficial(url: str) -> str:
    p = urlparse(url)
    if p.scheme != "https" or (p.hostname or "") not in HOSTS_OFICIAIS:
        raise SinapiError("URL recusada: só https em caixa.gov.br "
                          "(URL oficial conferida pelo dono, nunca inventada)")
    if p.username or p.password:
        raise SinapiError("URL com credencial recusada")
    return url


def baixar_oficial(url: str, *, timeout=60) -> bytes:
    """1 requisição, robots.txt respeitado (fail-closed), teto de tamanho.
    Não segue para host fora da allowlist."""
    validar_url_oficial(url)
    p = urlparse(url)
    rp = robotparser.RobotFileParser()
    rp.set_url(f"https://{p.hostname}/robots.txt")
    try:
        rp.read()
    except Exception as e:                     # sem robots legível: não baixa
        raise SinapiError(f"robots.txt ilegível, download abortado: {e}")
    if not rp.can_fetch(USER_AGENT, url):
        raise SinapiError("robots.txt não permite este caminho — não baixar; "
                          "usar download manual no navegador e ingestão local")
    req = Request(url, headers={"User-Agent": USER_AGENT,
                                "Accept": "application/zip,application/octet-stream"})
    with urlopen(req, timeout=timeout) as resp:  # noqa: S310 (allowlist acima)
        validar_url_oficial(resp.geturl())       # redirect p/ fora = recusa
        data = resp.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise SinapiError("download acima do teto de tamanho")
    return data


# ---------------------------------------------------------------- API
class _RateLimit:
    def __init__(self, limite=120, janela=60):
        self.limite, self.janela, self.hits = limite, janela, {}

    def ok(self, ip: str) -> bool:
        agora = time.monotonic()
        fila = [t for t in self.hits.get(ip, []) if agora - t < self.janela]
        if len(fila) >= self.limite:
            self.hits[ip] = fila
            return False
        fila.append(agora)
        self.hits[ip] = fila
        return True


def buscar(registros, *, codigo=None, descricao=None, uf=None, mes=None,
           desonerado=None, limite=50):
    """Busca literal normalizada (sem SQL/eval: injection vira texto)."""
    limite = max(1, min(int(limite), 200))
    achados = []
    for r in registros:
        if codigo and r["codigo"] != codigo:
            continue
        if descricao and _norm(descricao) not in _norm(r["descricao"]):
            continue
        if uf and r["uf"] != uf:
            continue
        if mes and r["mes"] != mes:
            continue
        if desonerado is not None and r["desonerado"] is not desonerado:
            continue
        achados.append(r)
        if len(achados) >= limite:
            break
    return achados


def criar_handler(registros, manifestos):
    limiter = _RateLimit()

    class Handler(BaseHTTPRequestHandler):
        server_version = "AurionSINAPI/0.1"

        def log_message(self, *a):  # sem log de query (pode ter dado do usuário)
            pass

        def _json(self, status, payload):
            corpo = json.dumps(payload, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'none'")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(corpo)

        def _envelope(self, dados, ausencia=None):
            return {"fonte": FONTE_PADRAO, "atribuicao": ATRIBUICAO,
                    "meses_no_cache": sorted({m["mes_referencia"]
                                               for m in manifestos}),
                    "gerado_em": datetime.now(timezone.utc).isoformat(),
                    "dados": dados, "ausencia": ausencia}

        def do_GET(self):
            if not limiter.ok(self.client_address[0]):
                return self._json(429, self._envelope(
                    None, "rate limit local excedido; tente depois"))
            if len(self.path) > 2048:
                return self._json(414, self._envelope(None, "URI longa demais"))
            p = urlparse(self.path)
            q = {k: v[0] for k, v in parse_qs(p.query).items()}
            try:
                if p.path == "/health":
                    return self._json(200, self._envelope({
                        "status": "ok" if registros else "sem_dados",
                        "registros": len(registros),
                        "manifestos": len(manifestos)},
                        None if registros else
                        "cache vazio: nenhum mês ingerido; nenhum preço disponível"))
                if p.path == "/v1/fontes":
                    return self._json(200, self._envelope(manifestos))
                codigo = q.get("codigo")
                if p.path.startswith("/v1/codigo/"):
                    codigo = unquote(p.path[len("/v1/codigo/"):])
                    if not re.fullmatch(r"[A-Za-z0-9._\-]{1,32}", codigo):
                        return self._json(400, self._envelope(
                            None, "código inválido"))
                elif p.path != "/v1/busca":
                    return self._json(404, self._envelope(None, "rota inexistente"))
                uf = validar_uf(q["uf"]) if q.get("uf") else None
                mes = validar_mes(q["mes"]) if q.get("mes") else None
                deson = (parse_desonerado(q["desonerado"], None)
                         if q.get("desonerado") else None)
                dados = buscar(registros, codigo=codigo,
                               descricao=q.get("descricao"), uf=uf, mes=mes,
                               desonerado=deson,
                               limite=int(q.get("limite", 50)))
                if not dados:
                    return self._json(404, self._envelope(
                        [], "ausência declarada: nenhum registro no cache "
                            "para esses filtros; preço NÃO inventado — "
                            "ingerir o mês oficial ou conferir UF/regime"))
                return self._json(200, self._envelope(dados))
            except (SinapiError, ValueError) as e:
                return self._json(400, self._envelope(None, str(e)))

        def do_POST(self):
            self._json(405, self._envelope(None, "somente leitura (GET)"))

        do_PUT = do_DELETE = do_PATCH = do_POST

    return Handler


def servir(cache_dir: Path, host="127.0.0.1", porta=8765):
    registros, manifestos = carregar_cache(cache_dir)
    servidor = ThreadingHTTPServer((host, porta),
                                   criar_handler(registros, manifestos))
    print(f"SINAPI local em http://{host}:{porta} "
          f"({len(registros)} registros, {len(manifestos)} manifestos)")
    servidor.serve_forever()


# ---------------------------------------------------------------- CLI
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for nome in ("ingerir", "ingerir-url"):
        s = sub.add_parser(nome)
        s.add_argument("--cache", default="cache-sinapi")
        s.add_argument("--mes", required=True, help="mês de referência YYYY-MM")
        s.add_argument("--uf", help="UF padrão (formato longo sem coluna UF)")
        s.add_argument("--desonerado", choices=("sim", "nao"),
                       help="regime, se a planilha não trouxer coluna")
        s.add_argument("--tipo", choices=("I", "C", "?"), default="?")
        s.add_argument("--fonte", default=FONTE_PADRAO)
        if nome == "ingerir":
            s.add_argument("--arquivo", required=True,
                           help="CSV/XLSX/ZIP oficial baixado manualmente")
        else:
            s.add_argument("--url", required=True,
                           help="URL oficial caixa.gov.br CONFERIDA pelo dono "
                                "(aceita {ano} {mes} {ano_mes})")
    s = sub.add_parser("servir")
    s.add_argument("--cache", default="cache-sinapi")
    s.add_argument("--host", default="127.0.0.1")
    s.add_argument("--porta", type=int, default=8765)
    args = ap.parse_args(argv)
    try:
        if args.cmd == "servir":
            servir(Path(args.cache), args.host, args.porta)
            return 0
        deson = {"sim": True, "nao": False}.get(args.desonerado)
        if args.cmd == "ingerir":
            caminho = Path(args.arquivo)
            data = caminho.read_bytes()
            m = ingerir(Path(args.cache), caminho.name, data, mes=args.mes,
                        fonte=args.fonte, uf_padrao=args.uf,
                        desonerado_padrao=deson, tipo_padrao=args.tipo)
        else:
            ano, mes_num = args.mes.split("-")
            url = args.url.format(ano=ano, mes=mes_num, ano_mes=args.mes)
            data = baixar_oficial(url)
            nome = Path(urlparse(url).path).name or "sinapi-oficial.zip"
            m = ingerir(Path(args.cache), nome, data, mes=args.mes,
                        fonte=args.fonte, uf_padrao=args.uf,
                        desonerado_padrao=deson, tipo_padrao=args.tipo,
                        url_origem=url)
        print(json.dumps(m, ensure_ascii=False, indent=2))
        return 0
    except (SinapiError, OSError) as e:
        print(f"ERRO (fail-closed, nada ingerido): {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
