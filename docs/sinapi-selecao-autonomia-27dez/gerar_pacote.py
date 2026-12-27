#!/usr/bin/env python3
"""Gera pacote/ da seleção SINAPI por autonomia a partir da base oficial.

Uso: python3 gerar_pacote.py [caminho-do-zip-oficial]
Sem argumento, procura o ZIP já ingerido em
../kernel-federado-25dez-noite/sinapi/SINAPI-2026-11-formato-xlsx.zip
Nada é baixado; preço só sai da base oficial local, com fonte/UF/mês/regime.
"""
import csv
import hashlib
import io
import json
import sys
from pathlib import Path

import aurion_sinapi_elementos as el
import aurion_sinapi_mapeamento as mapa
import aurion_sinapi_selecao as sel

BASE = Path(__file__).resolve().parent
ZIP_PADRAO = (BASE.parent / "kernel-federado-25dez-noite" / "sinapi"
              / "SINAPI-2026-11-formato-xlsx.zip")
# Quantitativo F4 (paginacao-f4-sinapi-candidato-27dez): área corrente
# derivada das fiadas + canaleta fora do m².
QUANTITATIVO_F4 = [
    {"elemento_id": "fam64-961927d835",
     "descricao_item": "Parede vedação 14 cm — área líquida paginada "
                       "derivada das fiadas (F4)",
     "quantidade": "98.24", "unidade": "m2"},
    {"elemento_id": "vul-verga",
     "descricao_item": "Canaleta de verga/contraverga (11 x 0,40 m, F4)",
     "quantidade": "4.40", "unidade": "m"},
]


def main():
    zip_path = Path(sys.argv[1]) if len(sys.argv) > 1 else ZIP_PADRAO
    terreno = sel.validar_terreno_golden()
    ingerida = sel.ingerir_base(zip_path)
    registros = ingerida["registros"]
    fichas = mapa.fichas_todas(
        mapa.carregar_elementos(str(BASE / "elementos-147.json")))
    linhas = sel.selecionar_todas(fichas, el.IndiceBase(registros), registros)
    orcamento = sel.orcamento_ensaio(linhas, QUANTITATIVO_F4)
    pacote = BASE / "pacote"
    pacote.mkdir(exist_ok=True)

    selecao = {
        "rotulo": sel.ROTULO, "data": "2026-12-27",
        "autonomia": "dono, 27/12/2026 19:21 — Muse escolhe candidatos; "
                     "confirmação é ato do RT",
        "base": {"arquivo": ingerida["manifesto"]["arquivo"],
                 "sha256": ingerida["manifesto"]["sha256"],
                 "fonte": sel.FONTE, "uf": sel.UF, "mes": sel.MES_BASE,
                 "registros_mg": len(registros)},
        "regime": sel.REGIME, "regime_rotulo": sel.REGIME_ROTULO,
        "regime_justificativa": sel.REGIME_JUSTIFICATIVA,
        "terreno_golden": terreno,
        "resumo": sel.resumo(linhas),
        "hash_selecao": sel.hash_selecao(linhas),
        "linhas": linhas,
    }
    (pacote / "selecao-sinapi-autonomia.json").write_text(
        json.dumps(selecao, ensure_ascii=False, indent=1), encoding="utf-8")
    (pacote / "orcamento-ensaio-f4.json").write_text(
        json.dumps(orcamento, ensure_ascii=False, indent=1), encoding="utf-8")

    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["elemento_id", "elemento", "categoria", "estado", "codigo",
                "tipo", "descricao_sinapi", "unidade", "uf", "mes_base",
                "regime", "preco_unitario_rs", "fonte", "escore_vinculo",
                "escore_final", "premissas_ou_motivo", "rotulo"])
    for l in linhas:
        w.writerow([l["elemento_id"], l["elemento"], l["categoria"],
                    l["estado"], l.get("codigo") or "", l.get("tipo") or "",
                    l.get("descricao") or "", l.get("unidade") or "",
                    sel.UF, sel.MES_BASE, sel.REGIME,
                    l.get("preco_unitario_rs") or "", sel.FONTE,
                    l.get("escore_vinculo", ""), l.get("escore_final", ""),
                    " | ".join(l.get("premissas") or [l.get("motivo", "")]),
                    sel.ROTULO])
    (pacote / "selecao-sinapi-autonomia.csv").write_text(
        buf.getvalue(), encoding="utf-8")

    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["item", "quantidade", "unidade", "codigo_sinapi",
                "descricao_sinapi", "preco_unitario_rs", "subtotal_rs",
                "uf", "mes_base", "regime", "fonte", "estado", "rotulo"])
    for i in orcamento["itens"]:
        w.writerow([i["descricao_item"], i["quantidade"], i["unidade"],
                    i["codigo"] or "", i["descricao"] or "",
                    i["preco_unitario_rs"] or "", i["subtotal_rs"] or "",
                    sel.UF, sel.MES_BASE, sel.REGIME, sel.FONTE,
                    i["estado"], sel.ROTULO])
    w.writerow(["TOTAL PARCIAL DE ENSAIO (só parede; canaleta sem preço; "
                "BDI ausente)", "", "", "", "", "",
                orcamento["total_parcial_rs"], sel.UF, sel.MES_BASE,
                sel.REGIME, sel.FONTE, "parcial_nomeado", sel.ROTULO])
    (pacote / "orcamento-ensaio-f4.csv").write_text(
        buf.getvalue(), encoding="utf-8")

    manifesto = {"rotulo": sel.ROTULO, "resumo": sel.resumo(linhas),
                 "hash_selecao": selecao["hash_selecao"],
                 "total_parcial_ensaio_rs": orcamento["total_parcial_rs"],
                 "arquivos": {}}
    for nome in ("selecao-sinapi-autonomia.json",
                 "selecao-sinapi-autonomia.csv",
                 "orcamento-ensaio-f4.json", "orcamento-ensaio-f4.csv"):
        manifesto["arquivos"][nome] = hashlib.sha256(
            (pacote / nome).read_bytes()).hexdigest()
    (pacote / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"resumo": sel.resumo(linhas),
                      "hash_selecao": selecao["hash_selecao"],
                      "total_parcial_rs": orcamento["total_parcial_rs"]},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
