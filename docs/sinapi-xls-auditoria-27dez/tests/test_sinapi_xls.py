import sys
from decimal import Decimal
from pathlib import Path


import pytest
from openpyxl import Workbook

sys.path.insert(0, str(Path(__file__).parent.parent))
from aurion_sinapi_xls import (exportar_orcamento, gerar_xlsx_auditoria,
                               importar_auditoria_rt, importar_tabela,
                               lancar_orcamento)

KW = dict(fonte="SINAPI teste", data_base="2026-11", uf="MG", regime="sem_desoneracao")
SEL = [
    {"elemento_id": "parede", "elemento": "Parede", "estado": "selecionado_por_claude",
     "codigo": "103324", "tipo": "composicao", "descricao_sinapi": "ALVENARIA 14 CM",
     "unidade": "m2", "preco_unitario_rs": "96.54", "escore_final": "0.9",
     "premissas_ou_motivo": ""},
    {"elemento_id": "tomada", "elemento": "Tomada", "estado": "selecionado_por_claude",
     "codigo": "7528", "tipo": "insumo", "descricao_sinapi": "TOMADA 2P+T",
     "unidade": "un", "preco_unitario_rs": "9.52", "escore_final": "0.9",
     "premissas_ou_motivo": ""},
    {"elemento_id": "x", "elemento": "X", "estado": "nao_selecionado", "codigo": "",
     "tipo": "", "descricao_sinapi": "", "unidade": "", "preco_unitario_rs": "",
     "escore_final": "", "premissas_ou_motivo": "ausência nomeada"},
]


def _xlsx(tmp, linhas, cab=None):
    wb = Workbook(); ws = wb.active
    ws.append(cab or ["codigo", "descricao", "unidade", "preco_unitario_rs",
                      "elemento_id", "decisao_rt", "observacao_rt"])
    for l in linhas:
        ws.append(l)
    p = tmp / "tabela.xlsx"; wb.save(p); return p


def test_importa_e_quarentena_nomeada(tmp_path):
    p = _xlsx(tmp_path, [
        ["103324", "ALVENARIA", "m2", "96,54", "parede", "", ""],
        ["7528", "TOMADA", "un", 9.52, "tomada", "", ""],
        ["", "SEM CODIGO", "un", 1, "", "", ""],
        ["999", "PRECO ZERO", "un", 0, "", "", ""],
        ["998", "PRECO TEXTO", "un", "abc", "", "", ""],
        ["103324", "DUPLICADO", "m2", 1, "parede", "", ""],
    ])
    imp = importar_tabela(p, **KW)
    assert len(imp.linhas) == 2
    assert imp.linhas[0].preco == "96.54"  # formato brasileiro, Decimal
    motivos = {q["motivo"] for q in imp.quarentena}
    assert motivos == {"CODIGO_AUSENTE", "PRECO_NAO_POSITIVO_SEM_CLAMP",
                       "PRECO_INVALIDO_OU_AUSENTE", "CODIGO_DUPLICADO_NA_TABELA"}
    assert imp.fingerprint_layout and imp.sha256_arquivo


def test_declaracao_ausente_recusa(tmp_path):
    p = _xlsx(tmp_path, [["1", "A", "un", 1, "", "", ""]])
    with pytest.raises(ValueError, match="DECLARACAO_AUSENTE"):
        importar_tabela(p, fonte="", data_base="2026-11", uf="MG", regime="x")
    p2 = _xlsx(tmp_path, [["1", "A"]], cab=["codigo", "descricao"])
    with pytest.raises(ValueError, match="COLUNA_OBRIGATORIA_AUSENTE"):
        importar_tabela(p2, **KW)


def test_auditoria_xlsx_e_circuito_rt(tmp_path):
    out = tmp_path / "auditoria.xlsx"
    r = gerar_xlsx_auditoria(SEL, out, **KW)
    assert r["linhas_auditoria"] == 2  # não selecionado fora
    imp = importar_tabela(out, **KW)
    circ = importar_auditoria_rt(imp, SEL)
    assert circ["confirmado_rt"] == 0 and circ["pendente_rt"] == 2
    # RT decide: confirma parede, recusa tomada, decisão órfã quarentena
    p = _xlsx(tmp_path, [
        ["103324", "ALVENARIA", "m2", 96.54, "parede", "confirmar", "ok"],
        ["7528", "TOMADA", "un", 9.52, "tomada", "recusar", "trocar"],
        ["777", "ORFAO", "un", 1, "nada", "confirmar", ""],
        ["778", "INVALIDA", "un", 1, "parede", "talvez", ""],
    ])
    circ2 = importar_auditoria_rt(importar_tabela(p, **KW), SEL)
    assert circ2["confirmado_rt"] == 1 and circ2["recusado_rt"] == 1
    assert circ2["pendente_rt"] == 0 and len(circ2["quarentena"]) == 2
    assert circ2["hash_trilha"]


def test_orcamento_lancado_mesmo_sem_rt(tmp_path):
    p = _xlsx(tmp_path, [["103324", "ALVENARIA", "m2", 96.54, "parede", "", ""]])
    imp = importar_tabela(p, **KW)
    orc = lancar_orcamento([
        {"item": "Parede", "quantidade": "98.24", "unidade": "m2",
         "codigo_sinapi": "103324"},
        {"item": "Canaleta", "quantidade": "4.40", "unidade": "m",
         "codigo_sinapi": ""},
    ], imp)
    assert Decimal(orc["total_rs"]) == Decimal("9484.09")
    assert orc["itens_sem_preco"] == 1 and "PARCIAL" in orc["rotulo_total"]
    assert orc["bdi_valor_rs"] == ""  # BDI ausente, nunca presumido
    orc_bdi = lancar_orcamento(
        [{"item": "Parede", "quantidade": "10", "unidade": "m2",
          "codigo_sinapi": "103324"}], imp, bdi_percentual="25")
    assert Decimal(orc_bdi["bdi_valor_rs"]) == Decimal("241.35")
    hashes = exportar_orcamento(orc, tmp_path / "pacote")
    assert set(hashes) == {"orcamento-lancado.json", "orcamento-lancado.csv",
                           "orcamento-lancado.xlsx"}
