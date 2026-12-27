"""Aurion BIM — importação XLS/XLSX SINAPI + auditoria RT + orçamento lançado.

Ordem do dono 27/12/2026 19:43: importar tabela XLS com preços levantados
pela tabela SINAPI para o RT auditar e confirmar; mesmo assim lançar o
orçamento. Seleção Muse por autonomia não é confirmação RT: confirmado só
sobe com decisão registrada do RT importada de volta. Preço nunca inventado:
linha inválida vai para quarentena nomeada, recusa sem clamp. Decimal em tudo.
Interface congelada: módulo atrás da tela, nenhum arquivo de UI tocado.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import unicodedata
from dataclasses import asdict, dataclass, field
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

ROTULO = ("seleção Muse por autonomia do dono 27/12/2026; "
          "selo RT vazio 0/21; veredito profissional do RT")
CENT = Decimal("0.01")

# Colunas obrigatórias da tabela de preços importada (aliases aceitos).
ALIASES = {
    "codigo": {"codigo", "cod", "codigo_sinapi", "cod_sinapi"},
    "descricao": {"descricao", "descricao_sinapi", "servico", "insumo"},
    "unidade": {"unidade", "un", "und"},
    "preco": {"preco", "preco_unitario", "preco_unitario_rs", "valor", "custo"},
    "elemento_id": {"elemento_id", "elemento", "ficha"},
    "tipo": {"tipo"},
    "decisao_rt": {"decisao_rt", "decisao", "confirmacao_rt"},
    "observacao_rt": {"observacao_rt", "observacao", "obs_rt"},
    "quantidade": {"quantidade", "qtd", "quantitativo"},
}
OBRIGATORIAS = ("codigo", "descricao", "unidade", "preco")
DECISOES = {"confirmar": "confirmado_rt", "confirmado": "confirmado_rt",
            "sim": "confirmado_rt", "recusar": "recusado_rt",
            "recusado": "recusado_rt", "nao": "recusado_rt"}


def _norm(s) -> str:
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def _decimal(v) -> Decimal | None:
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    if isinstance(v, Decimal):
        return v
    if isinstance(v, (int, float)):
        return Decimal(str(v))
    s = str(v).strip().replace("R$", "").strip()
    if "," in s:  # formato brasileiro 1.234,56
        s = s.replace(".", "").replace(",", ".")
    try:
        return Decimal(s)
    except InvalidOperation:
        return None


@dataclass
class LinhaPreco:
    codigo: str
    descricao: str
    unidade: str
    preco: str  # Decimal serializado
    elemento_id: str = ""
    tipo: str = ""
    quantidade: str = ""
    decisao_rt: str = ""
    observacao_rt: str = ""
    linha_planilha: int = 0


@dataclass
class Importacao:
    fonte: str
    data_base: str
    uf: str
    regime: str
    sha256_arquivo: str
    fingerprint_layout: str
    linhas: list = field(default_factory=list)
    quarentena: list = field(default_factory=list)  # {linha, motivo, conteudo}

    def resumo(self) -> dict:
        return {"fonte": self.fonte, "data_base": self.data_base, "uf": self.uf,
                "regime": self.regime, "sha256_arquivo": self.sha256_arquivo,
                "fingerprint_layout": self.fingerprint_layout,
                "linhas_validas": len(self.linhas),
                "quarentena": len(self.quarentena), "rotulo": ROTULO}


def _ler_grade(caminho: Path) -> list[list]:
    """Lê XLSX (openpyxl) ou XLS legado (xlrd se presente). Recusa nomeada."""
    suf = caminho.suffix.lower()
    if suf == ".xlsx":
        from openpyxl import load_workbook
        wb = load_workbook(caminho, read_only=True, data_only=True)
        ws = wb[wb.sheetnames[0]]
        return [list(r) for r in ws.iter_rows(values_only=True)]
    if suf == ".xls":
        try:
            import xlrd
        except ImportError as e:
            raise ValueError("XLS_LEGADO_SEM_XLRD: converta para XLSX ou instale xlrd") from e
        wb = xlrd.open_workbook(str(caminho))
        ws = wb.sheet_by_index(0)
        return [ws.row_values(i) for i in range(ws.nrows)]
    if suf == ".csv":
        texto = caminho.read_text(encoding="utf-8-sig")
        delim = ";" if texto.count(";") >= texto.count(",") else ","
        return list(csv.reader(io.StringIO(texto), delimiter=delim))
    raise ValueError(f"FORMATO_NAO_SUPORTADO: {suf}")


def importar_tabela(caminho, *, fonte: str, data_base: str, uf: str,
                    regime: str) -> Importacao:
    """Importa tabela de preços levantada do SINAPI com quarentena nomeada.

    Fonte/data/UF/regime são declarados pelo importador, nunca presumidos:
    ausência de qualquer um recusa a importação inteira (sem clamp).
    """
    for nome, valor in (("fonte", fonte), ("data_base", data_base),
                        ("uf", uf), ("regime", regime)):
        if not str(valor or "").strip():
            raise ValueError(f"DECLARACAO_AUSENTE: {nome}")
    caminho = Path(caminho)
    sha = hashlib.sha256(caminho.read_bytes()).hexdigest()
    grade = _ler_grade(caminho)
    if not grade:
        raise ValueError("PLANILHA_VAZIA")
    cab = [_norm(c) for c in grade[0]]
    fingerprint = hashlib.sha256("|".join(cab).encode()).hexdigest()
    mapa = {}
    for canonico, aliases in ALIASES.items():
        for i, c in enumerate(cab):
            if c in aliases:
                mapa[canonico] = i
                break
    faltam = [c for c in OBRIGATORIAS if c not in mapa]
    if faltam:
        raise ValueError(f"COLUNA_OBRIGATORIA_AUSENTE: {','.join(faltam)} "
                         f"(fingerprint {fingerprint[:12]})")
    imp = Importacao(fonte, data_base, uf.upper(), regime, sha, fingerprint)
    vistos = set()
    for n, row in enumerate(grade[1:], start=2):
        if row is None or all(c is None or str(c).strip() == "" for c in row):
            continue
        if _norm(row[0]).startswith("instrucao"):
            continue  # linha de instrução da planilha de auditoria
        def cel(campo):
            i = mapa.get(campo)
            return row[i] if i is not None and i < len(row) else None
        codigo = str(cel("codigo") or "").strip()
        if codigo.endswith(".0"):
            codigo = codigo[:-2]
        descricao = str(cel("descricao") or "").strip()
        unidade = str(cel("unidade") or "").strip()
        preco = _decimal(cel("preco"))
        motivo = None
        if not codigo:
            motivo = "CODIGO_AUSENTE"
        elif not descricao:
            motivo = "DESCRICAO_AUSENTE"
        elif not unidade:
            motivo = "UNIDADE_AUSENTE"
        elif preco is None:
            motivo = "PRECO_INVALIDO_OU_AUSENTE"
        elif preco <= 0:
            motivo = "PRECO_NAO_POSITIVO_SEM_CLAMP"
        elif (str(cel("elemento_id") or "").strip(), codigo) in vistos:
            motivo = "CODIGO_DUPLICADO_NA_TABELA"
        if motivo:
            imp.quarentena.append({"linha": n, "motivo": motivo,
                                   "conteudo": [str(c) for c in row]})
            continue
        vistos.add((str(cel("elemento_id") or "").strip(), codigo))
        qtd = _decimal(cel("quantidade"))
        imp.linhas.append(LinhaPreco(
            codigo=codigo, descricao=descricao, unidade=unidade,
            preco=str(preco.quantize(CENT, ROUND_HALF_UP)),
            elemento_id=str(cel("elemento_id") or "").strip(),
            tipo=str(cel("tipo") or "").strip(),
            quantidade=str(qtd) if qtd is not None else "",
            decisao_rt=_norm(cel("decisao_rt")),
            observacao_rt=str(cel("observacao_rt") or "").strip(),
            linha_planilha=n))
    return imp


def gerar_xlsx_auditoria(selecao: list[dict], caminho, *, fonte: str,
                         data_base: str, uf: str, regime: str) -> dict:
    """XLSX de auditoria RT: candidatos selecionados + decisão vazia p/ assinar."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook()
    ws = wb.active
    ws.title = "Auditoria RT SINAPI"
    cab = ["elemento_id", "elemento", "codigo", "tipo", "descricao", "unidade",
           "preco_unitario_rs", "uf", "mes_base", "regime", "fonte",
           "criterio_selecao", "decisao_rt", "observacao_rt", "assinatura_rt"]
    ws.append(cab)
    for c in ws[1]:
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor="D9DEE6")
    n = 0
    for s in selecao:
        if s.get("estado") != "selecionado_por_claude":
            continue
        ws.append([s.get("elemento_id", ""), s.get("elemento", ""),
                   s.get("codigo", ""), s.get("tipo", ""),
                   s.get("descricao_sinapi", ""), s.get("unidade", ""),
                   float(Decimal(s["preco_unitario_rs"])), uf, data_base,
                   regime, fonte,
                   f"escore_final {s.get('escore_final','')} — {s.get('premissas_ou_motivo','')}",
                   "", "", ""])
        n += 1
    ws.append([])
    ws.append(["INSTRUÇÃO RT", "Em decisao_rt escreva confirmar ou recusar; "
               "observação e assinatura são suas. Sem decisão registrada, "
               "confirmado RT segue 0. " + ROTULO])
    for col, larg in zip("ABCDEFGHIJKLMNO",
                         [22, 30, 10, 12, 60, 9, 15, 6, 10, 16, 34, 40, 13, 30, 18]):
        ws.column_dimensions[col].width = larg
    ws.freeze_panes = "A2"
    wb.save(caminho)
    return {"linhas_auditoria": n, "arquivo": str(caminho),
            "sha256": hashlib.sha256(Path(caminho).read_bytes()).hexdigest()}


def importar_auditoria_rt(imp: Importacao, selecao: list[dict]) -> dict:
    """Circuito RT: decisões importadas viram trilha com hash.

    Confirmado RT só conta decisão 'confirmar' registrada nesta importação,
    casada por elemento_id+código com a seleção. Decisão órfã ou inválida
    vai para quarentena da trilha, nunca vira confirmação.
    """
    por_chave = {(s.get("elemento_id", ""), str(s.get("codigo", ""))): s
                 for s in selecao if s.get("estado") == "selecionado_por_claude"}
    trilha, quarentena = [], []
    for linha in imp.linhas:
        if not linha.decisao_rt:
            continue
        estado = DECISOES.get(linha.decisao_rt)
        chave = (linha.elemento_id, linha.codigo)
        if estado is None:
            quarentena.append({"linha": linha.linha_planilha,
                               "motivo": "DECISAO_RT_INVALIDA", "valor": linha.decisao_rt})
        elif chave not in por_chave:
            quarentena.append({"linha": linha.linha_planilha,
                               "motivo": "DECISAO_SEM_SELECAO_CORRESPONDENTE",
                               "elemento_id": linha.elemento_id, "codigo": linha.codigo})
        else:
            trilha.append({"elemento_id": linha.elemento_id, "codigo": linha.codigo,
                           "estado": estado, "observacao_rt": linha.observacao_rt,
                           "preco_auditado_rs": linha.preco})
    confirmados = sum(1 for t in trilha if t["estado"] == "confirmado_rt")
    recusados = sum(1 for t in trilha if t["estado"] == "recusado_rt")
    corpo = json.dumps({"trilha": trilha, "sha_importacao": imp.sha256_arquivo},
                       ensure_ascii=False, sort_keys=True)
    return {"confirmado_rt": confirmados, "recusado_rt": recusados,
            "pendente_rt": len(por_chave) - confirmados - recusados,
            "selecionado_por_claude": len(por_chave),
            "trilha": trilha, "quarentena": quarentena,
            "hash_trilha": hashlib.sha256(corpo.encode()).hexdigest(),
            "selo_rt": "vazio 0/21 até dados reais do RT", "rotulo": ROTULO}


def lancar_orcamento(itens: list[dict], imp: Importacao | None, *,
                     bdi_percentual: str | None = None) -> dict:
    """Lança o orçamento mesmo sem confirmação RT (ordem do dono).

    itens: {item, quantidade, unidade, codigo_sinapi (opcional)}.
    Preço vem da tabela importada (ou do item, se já trouxer preco_rs da
    seleção). Sem preço = fora do total, ausência nomeada. BDI só declarado.
    Total é PARCIAL rotulado enquanto houver item sem preço ou sem RT.
    """
    precos = {l.codigo: l for l in imp.linhas} if imp else {}
    linhas, total = [], Decimal("0")
    for it in itens:
        qtd = _decimal(it.get("quantidade"))
        codigo = str(it.get("codigo_sinapi") or "").strip()
        preco = _decimal(it.get("preco_rs"))
        descricao = it.get("descricao_sinapi", "")
        if preco is None and codigo in precos:
            preco = Decimal(precos[codigo].preco)
            descricao = descricao or precos[codigo].descricao
        if qtd is None or qtd <= 0:
            estado, subtotal = "quantidade_invalida_fora_do_total", None
        elif preco is None:
            estado, subtotal = "sem_preco_ausencia_nomeada_fora_do_total", None
        else:
            subtotal = (qtd * preco).quantize(CENT, ROUND_HALF_UP)
            total += subtotal
            estado = "precificado_no_lancamento"
        linhas.append({"item": it["item"], "quantidade": str(qtd) if qtd else "",
                       "unidade": it.get("unidade", ""), "codigo_sinapi": codigo,
                       "descricao_sinapi": descricao,
                       "preco_unitario_rs": str(preco) if preco is not None else "",
                       "subtotal_rs": str(subtotal) if subtotal is not None else "",
                       "estado": estado, "rotulo": ROTULO})
    bdi_valor = None
    if bdi_percentual is not None:
        bdi = _decimal(bdi_percentual)
        if bdi is None or bdi < 0:
            raise ValueError("BDI_INVALIDO_SEM_CLAMP")
        bdi_valor = (total * bdi / Decimal("100")).quantize(CENT, ROUND_HALF_UP)
    sem_preco = sum(1 for l in linhas if l["estado"] != "precificado_no_lancamento")
    return {"linhas": linhas, "subtotal_rs": str(total),
            "bdi_percentual_declarado": bdi_percentual or "",
            "bdi_valor_rs": str(bdi_valor) if bdi_valor is not None else "",
            "total_rs": str(total + (bdi_valor or Decimal("0"))),
            "itens_sem_preco": sem_preco,
            "rotulo_total": ("TOTAL PARCIAL DE LANÇAMENTO (ensaio; "
                             f"{sem_preco} item(ns) sem preço fora do total; "
                             "BDI " + ("declarado" if bdi_valor is not None else "ausente") +
                             "; confirmação RT pendente)"),
            "fonte_precos": imp.resumo() if imp else None, "rotulo": ROTULO}


def exportar_orcamento(orc: dict, pasta) -> dict:
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "orcamento-lancado.json").write_text(
        json.dumps(orc, ensure_ascii=False, indent=2), encoding="utf-8")
    campos = ["item", "quantidade", "unidade", "codigo_sinapi", "descricao_sinapi",
              "preco_unitario_rs", "subtotal_rs", "estado", "rotulo"]
    with open(pasta / "orcamento-lancado.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campos, delimiter=";")
        w.writeheader()
        w.writerows({k: l.get(k, "") for k in campos} for l in orc["linhas"])
        w.writerow({"item": orc["rotulo_total"], "subtotal_rs": orc["total_rs"],
                    "estado": "parcial_nomeado", "rotulo": ROTULO})
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "Orçamento lançado"
    ws.append(campos)
    for l in orc["linhas"]:
        ws.append([l.get(k, "") for k in campos])
    ws.append([orc["rotulo_total"], "", "", "", "", "", float(Decimal(orc["total_rs"])),
               "parcial_nomeado", ROTULO])
    wb.save(pasta / "orcamento-lancado.xlsx")
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(pasta.glob("orcamento-lancado.*"))}
