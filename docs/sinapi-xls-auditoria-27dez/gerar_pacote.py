"""Gera pacote real: XLSX auditoria RT (54 selecionados), reimportação da
tabela de preços, circuito RT (decisões vazias => confirmado 0) e orçamento
lançado F4 mesmo sem confirmação, por ordem do dono 27/12/2026 19:43."""
import csv
import json
from pathlib import Path

from aurion_sinapi_xls import (exportar_orcamento, gerar_xlsx_auditoria,
                               importar_auditoria_rt, importar_tabela,
                               lancar_orcamento)

AQUI = Path(__file__).parent
SEL = AQUI.parent / "sinapi-selecao-autonomia-27dez" / "pacote" / "selecao-sinapi-autonomia.csv"
FONTE = "SINAPI — CAIXA/IBGE (relatório mensal oficial 11/2026), levantamento Aurion"
KW = dict(fonte=FONTE, data_base="2026-11", uf="MG", regime="sem_desoneracao")

selecao = list(csv.DictReader(open(SEL, encoding="utf-8"), delimiter=";"))
pacote = AQUI / "pacote"
pacote.mkdir(exist_ok=True)

auditoria = gerar_xlsx_auditoria(selecao, pacote / "auditoria-rt-sinapi.xlsx", **KW)
# Reimporta a própria tabela gerada como tabela de preços levantada (roundtrip).
imp = importar_tabela(pacote / "auditoria-rt-sinapi.xlsx", **KW)
circuito = importar_auditoria_rt(imp, selecao)
orc = lancar_orcamento([
    {"item": "Parede vedação 14 cm — área líquida paginada (F4)",
     "quantidade": "98.24", "unidade": "m2", "codigo_sinapi": "103324"},
    {"item": "Canaleta de verga/contraverga (11 x 0,40 m, F4)",
     "quantidade": "4.40", "unidade": "m", "codigo_sinapi": ""},
], imp)
exports = exportar_orcamento(orc, pacote)
estado = {"auditoria_xlsx": auditoria, "importacao": imp.resumo(),
          "circuito_rt": circuito, "orcamento": orc, "exports": exports}
(AQUI / "estado.json").write_text(json.dumps(estado, ensure_ascii=False, indent=2),
                                  encoding="utf-8")
print(json.dumps({"auditoria_linhas": auditoria["linhas_auditoria"],
                  "importadas": len(imp.linhas), "quarentena": len(imp.quarentena),
                  "confirmado_rt": circuito["confirmado_rt"],
                  "pendente_rt": circuito["pendente_rt"],
                  "total_parcial_rs": orc["total_rs"],
                  "rotulo_total": orc["rotulo_total"]}, ensure_ascii=False, indent=2))
