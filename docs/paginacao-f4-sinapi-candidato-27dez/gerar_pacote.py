"""Gera pacote F4: quadro CSV/MD + modelo JSON + manifesto com hashes."""
import csv
import hashlib
import io
import json
from pathlib import Path

from aurion_paginacao_f4 import fechar_f4

BASE = Path(__file__).parent
PACOTE = BASE / "pacote"


def main():
    r = fechar_f4()
    PACOTE.mkdir(exist_ok=True)
    linhas = []
    for it in r["itens"]:
        linhas.append({
            "item": it["item"], "ficha": it["ficha"],
            "descricao": it["descricao_ficha"],
            "quantidade": it["quantidade"], "unidade": it["unidade"],
            "estado": it["estado"],
            "candidatos_base_mg_2026_11": it["total_candidatos_base_mg"],
            "candidato_selecionado": (it["candidato_selecionado"] or {})
                                     .get("chave", "NENHUM — fila do RT"),
            "preco": "", "acao_rt": it["acao_rt"]})
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(linhas[0]), delimiter=";")
    w.writeheader(); w.writerows(linhas)
    (PACOTE / "quantitativo-sinapi-candidato.csv").write_text(
        buf.getvalue(), encoding="utf-8")

    md = ["# Quantitativo das fiadas → candidato SINAPI MG (F4)",
          "",
          f"- Hash do modelo F1: `{r['hash_modelo_f1']}` · hash F4: "
          f"`{r['hash_f4']}`",
          f"- Blocos contados: {r['total_blocos']} "
          f"({r['quantitativo_por_tipo']})",
          "- SINAPI MG base 11/2026: candidato, confirmado 0/147, sem preço",
          "- RT vazio (0/21); selo genérico declarado; caixa da prefeitura "
          "AGUARDANDO PROTOCOLO/APROVAÇÃO — NÃO APROVADO",
          ""]
    for it in r["itens"]:
        md += [f"## Item {it['item']} — {it['descricao_ficha']} "
               f"({it['ficha']})",
               f"- Quantidade derivada: **{it['quantidade']} "
               f"{it['unidade']}** — {it['origem_quantidade']}",
               f"- Estado: {it['estado']}; candidatos na base MG: "
               f"{it['total_candidatos_base_mg']}; selecionado: nenhum",
               f"- Ação do RT: {it['acao_rt']}", ""]
        for c in it["candidatos_top5"]:
            md.append(f"  - `{c['chave']}` ({c['unidade']}, escore "
                      f"{c['escore']}): {c['descricao']}")
        md.append("")
    md += ["## Ausências declaradas"] + [f"- {a}" for a in r["ausencias"]]
    (PACOTE / "quadro-f4-sinapi-candidato.md").write_text(
        "\n".join(md) + "\n", encoding="utf-8")
    (PACOTE / "modelo-f4.json").write_text(
        json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")

    manifesto = {"fatia": r["fatia"], "hash_modelo_f1": r["hash_modelo_f1"],
                 "hash_f4": r["hash_f4"], "preco": None,
                 "sinapi": r["sinapi"], "rt_cobertura": "0/21",
                 "arquivos": {}}
    for nome in ("quantitativo-sinapi-candidato.csv",
                 "quadro-f4-sinapi-candidato.md", "modelo-f4.json"):
        manifesto["arquivos"][nome] = hashlib.sha256(
            (PACOTE / nome).read_bytes()).hexdigest()
    (PACOTE / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"hash_f4": r["hash_f4"],
                      "area_m2": r["itens"][0]["quantidade"],
                      "canaleta_m": r["itens"][1]["quantidade"],
                      "preco": None}, ensure_ascii=False))


if __name__ == "__main__":
    main()
