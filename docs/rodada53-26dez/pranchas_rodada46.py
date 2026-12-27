#!/usr/bin/env python3
"""Pranchas ORC-01 e ORC-02 (SINAPI mensal importado) da rodada
46 + indice R46 das 29 folhas (CSV/JSON/MD). Mesmo federado um
GUID, A3 paisagem, 1:20 declarada, carimbo Rev. R46, selo
anteprojeto, assinatura RT/ART-RRT vazia. Quantidade vem do
modelo; base mensal, vinculo item-codigo e BDI sem declaracao
saem campo vazio nomeado ausencia declarada. Exemplo ficticio
nao entra nas folhas. Tabela SINAPI nao embutida; norma ABNT
citada por numero e assunto. Pacote nao e executivo sem RT
assinando cada folha.
"""
from __future__ import annotations

import csv
import io
import json
from pathlib import Path

from comum import SELO
import pranchas
import sinapi_mensal as sm

AUS = sm.AUS


def _base46(*args):
    return pranchas._base(*args).replace("Rev. R33", "Rev. R46")


def _folha(titulo, codigo, disciplina, normas, linhas, rodape,
           notas, guids):
    textos = "".join(
        f'<text x="70" y="{88 + i * 9}" class="nota">{t}</text>'
        for i, t in enumerate(linhas))
    corpo = f'''
<rect x="62" y="62" width="220" height="140" fill="#f7f8f9"
 stroke="#46525f" stroke-width="0.6"/>
<text x="70" y="74" class="rot">{titulo}</text>
{textos}
<text x="70" y="214" class="nota">{rodape[0]}</text>
<text x="70" y="222" class="nota">{rodape[1]}</text>'''
    return _base46(titulo, codigo, disciplina, normas, notas,
                   guids).replace("{corpo}", corpo)


def _orc01(modelo):
    mem = sm.memoria(modelo)
    orc = mem["orcamento"]
    if orc["base"] == AUS:
        linhas = [
            "arquivo mensal SINAPI: ____ (importar com fonte)",
            "mes de referencia: ____ · UF: ____",
            "hash SHA-256 do arquivo: ____",
            "linhas de preco importadas: 0 (ausencia declarada)",
        ]
    else:
        base = orc["base"]
        linhas = [
            f"fonte declarada: {base['fonte']}",
            f"mes de referencia: {base['mes_ref']} · "
            f"UF: {base['uf']}",
            f"linhas importadas: {base['total_linhas']}",
            f"SHA-256 arquivo: {base['sha256_arquivo'][:24]}...",
        ]
    linhas += [
        "formato: codigo;descricao;unidade;preco (CSV ;)",
        "tabela nao embutida nem raspada pelo software",
        f"itens precificados: {orc['precificados']}/"
        f"{orc['total_itens']} (contagem)",
    ]
    return _folha(
        "Base mensal SINAPI — importada", "ORC-01", "Orcamento",
        "SINAPI (CAIXA/IBGE) importado, ABNT NBR 6492", linhas,
        ["base e vinculo: ausencia declarada sem importacao",
         "indice R46: 29 folhas · preco: ausencia declarada"],
        ["Preco so de arquivo mensal importado pelo",
         "usuario/orcamentista, com fonte, mes e UF.",
         "Sem base, quantidade pronta e preco ausente,",
         "nunca zero. Executivo so com RT/ART-RRT."],
        dict(mem["guids"]))


def _orc02(modelo):
    mem = sm.memoria(modelo)
    orc = mem["orcamento"]
    linhas = []
    for det in orc["itens"].values():
        if det["estado"] == AUS:
            linhas.append(
                f"{det['item']}: {det['quantidade']:.2f} "
                f"{det['unidade']} (modelo) · codigo ____ · "
                "preco ____")
        else:
            linhas.append(
                f"{det['item']}: {det['quantidade']:.2f} "
                f"{det['unidade']} x R$ "
                f"{det['preco']['preco']:.2f} = R$ "
                f"{det['subtotal']:.2f} ({det['codigo']})")
    if orc["total_parcial"] != AUS:
        linhas.append(f"total parcial: R$ "
                      f"{orc['total_parcial']:.2f} (parcial)")
    elif orc["soma_itens_vinculados"] != AUS:
        linhas.append("soma itens vinculados: R$ "
                      f"{orc['soma_itens_vinculados']:.2f} "
                      "(sem BDI)")
    else:
        linhas.append("total: ausencia declarada (nunca zero)")
    linhas.append("BDI: ____ (orcamentista/RT com fonte)"
                  if orc["bdi"] == AUS else
                  f"BDI declarado: {orc['bdi']['percentual']}% "
                  f"({orc['bdi']['fonte']})")
    return _folha(
        "Quantitativo precificado — parcial", "ORC-02",
        "Orcamento", "SINAPI (CAIXA/IBGE) importado, "
        "ABNT NBR 6492", linhas,
        [f"contagem: {orc['contagem']}",
         "indice R46: 29 folhas · ORC-01 base mensal"],
        ["Quantidade do mesmo modelo federado; preco so",
         "com base importada e vinculo declarado.",
         "Total parcial e nomeado parcial, sem veredito.",
         "Executivo so com RT/ART-RRT assinando a folha."],
        dict(mem["guids"]))


def pranchas_rodada46(modelo):
    return {
        "ORC-01-base-mensal-importada.svg": _orc01(modelo),
        "ORC-02-quantitativo-precificado-parcial.svg":
            _orc02(modelo),
    }


def indice_csv(modelo, conteudos):
    idx = sm.indice_r46(modelo, conteudos)
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["folha", "disciplina", "arquivo",
                "escala_declarada", "revisao_pacote", "estado",
                "executivo", "pendencia_rt", "sha256"])
    for f in idx["folhas"]:
        w.writerow([f["folha"], f["disciplina"], f["arquivo"],
                    f["escala_declarada"], f["revisao_pacote"],
                    f["estado"], f["executivo"], f["pendencia_rt"],
                    f["sha256"]])
    return buf.getvalue()


def memoria_markdown(modelo, conteudos):
    mem = sm.memoria(modelo)
    ex = sm.memoria_exemplo_ficticio(modelo)
    idx = sm.indice_r46(modelo, conteudos)
    orc = mem["orcamento"]
    linhas = ["# Memoria SINAPI mensal importado (rodada 46)", "",
              mem["projeto_tipo"] + ".", "",
              "Quantidade do modelo (Saturno); preco so de base "
              "mensal importada com fonte, mes e UF e vinculo "
              "item-codigo declarado:", ""]
    for det in orc["itens"].values():
        if det["estado"] == AUS:
            linhas.append(
                f"- {det['item']}: {det['quantidade']} "
                f"{det['unidade']} (ORC-02, GUID {det['guid']}); "
                "preco: ausencia declarada")
        else:
            linhas.append(
                f"- {det['item']}: {det['quantidade']} "
                f"{det['unidade']} x R$ {det['preco']['preco']} "
                f"= R$ {det['subtotal']} (codigo "
                f"{det['codigo']}, sem veredito)")
    linhas += ["",
               f"Base mensal: {orc['base']}.",
               f"Contagem: {orc['contagem']}.",
               f"Total parcial: {orc['total_parcial']}; soma "
               f"vinculados: {orc['soma_itens_vinculados']}; "
               f"BDI: {orc['bdi']}.", "",
               f"Indice R46: {idx['total_folhas']} folhas, todas "
               "anteprojeto; executivo bloqueado sem assinatura "
               "do RT + ART/RRT em cada folha.", "",
               "| Folha | Disciplina | Pendencia RT | SHA-256 |",
               "|---|---|---|---|"]
    for folha in idx["folhas"]:
        linhas.append(f"| {folha['folha']} | "
                      f"{folha['disciplina']} | "
                      f"{folha['pendencia_rt']} | "
                      f"{folha['sha256'][:16]}… |")
    linhas += ["", "Normas/fontes citadas: "
               + "; ".join(mem["normas_citadas"]) + ".", "",
               "## Exemplo ficticio (so aritmetica, nao aplicado)",
               "", ex["exemplo"] + ".", "",
               "Ausencias declaradas (campo do RT):"]
    linhas += [f"- {a}" for a in mem["ausencias_declaradas"]]
    linhas += ["", "Veredito: " + mem["veredito"] + ".", "",
               "Selo: " + SELO + ".", ""]
    return "\n".join(linhas)


def gerar(modelo=None, destino=None):
    modelo = modelo or sm.modelo_caso_sinapi()
    destino = Path(destino or Path(__file__).parent)
    (destino / "pranchas").mkdir(exist_ok=True)
    novas = pranchas_rodada46(modelo)
    arquivos = []
    for nome, svg in novas.items():
        (destino / "pranchas" / nome).write_text(svg,
                                                 encoding="utf-8")
        arquivos.append(f"pranchas/{nome}")
    conteudos = dict(novas)
    for _codigo, _disc, arquivo, _pend in sm.FOLHAS_R46:
        caminho = destino / "pranchas" / arquivo
        if arquivo not in conteudos and caminho.exists():
            conteudos[arquivo] = caminho.read_text(
                encoding="utf-8")
    (destino / "indice-sinapi-mensal.csv").write_text(
        indice_csv(modelo, conteudos), encoding="utf-8")
    (destino / "memoria-sinapi-mensal.md").write_text(
        memoria_markdown(modelo, conteudos), encoding="utf-8")
    (destino / "memoria-sinapi-mensal.json").write_text(
        json.dumps({"sinapi_mensal": sm.memoria(modelo),
                    "indice_r46": sm.indice_r46(modelo, conteudos),
                    "exemplo_ficticio":
                        sm.memoria_exemplo_ficticio(modelo)},
                   ensure_ascii=False, indent=1),
        encoding="utf-8")
    arquivos += ["indice-sinapi-mensal.csv",
                 "memoria-sinapi-mensal.md",
                 "memoria-sinapi-mensal.json"]
    return {"arquivos": arquivos, "selo": SELO}


if __name__ == "__main__":
    print(gerar())
