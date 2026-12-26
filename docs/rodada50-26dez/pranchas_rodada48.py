#!/usr/bin/env python3
"""Pranchas INT-01 e INT-02 (agrupamento da barra de
disciplinas + mapa de navegacao/contraste calculado) da
rodada 48 + indice R48 das 33 folhas (CSV/JSON/MD). Mesmo
federado um GUID, A3 paisagem, 1:20 declarada, carimbo
Rev. R48, selo anteprojeto, assinatura RT/ART-RRT vazia.
Limiar de legibilidade e teste com usuario real sem
declaracao saem campo vazio nomeado ausencia declarada.
Norma citada por numero e assunto, tabela nao copiada.
Pacote nao e executivo sem RT assinando cada folha.
"""
from __future__ import annotations

import csv
import io
import json
from pathlib import Path

from comum import SELO
import navegacao as nv
import pranchas

AUS = nv.AUS


def _base48(*args):
    return pranchas._base(*args).replace("Rev. R33", "Rev. R48")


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
    return _base48(titulo, codigo, disciplina, normas, notas,
                   guids).replace("{corpo}", corpo)


def _int01(modelo):
    mem = nv.memoria(modelo)
    r = mem["navegacao"]
    linhas = [
        f"grupos: {r['total_grupos']} · abas: {r['total_abas']} "
        "(um grupo visivel por vez)",
    ]
    for g in r["grupos"]:
        linhas.append(f"{g['rotulo']}: {g['total']} abas")
    linhas += [
        f"visiveis: {r['abas_visiveis_antes']} -> max "
        f"{r['abas_visiveis_agora_max']} (sem rolagem da barra)",
        "limiar de legibilidade: ____ (RT/acessibilidade)",
    ]
    return _folha(
        "Agrupamento de disciplinas", "INT-01", "Interface",
        "ABNT NBR 6492, ABNT NBR ISO 9241-11", linhas,
        ["indice R48: 33 folhas · INT-02 mapa/contraste",
         "anteprojeto: executivo so com RT + ART/RRT"],
        ["Mesmo modelo federado, um GUID por instancia;",
         "aba duplicada/desconhecida/faltante recusa",
         "sem clamp e sem alterar o estado anterior.",
         "Limiar aplicavel: ausencia declarada (RT)."],
        dict(mem["guids"]))


def _int02(modelo):
    mem = nv.memoria(modelo)
    r = mem["navegacao"]
    linhas = [
        "busca por nome sem acento; setas/Home/End;",
        "selecionar aba ativa o grupo dela (propagacao)",
    ]
    for c in r["contrastes"]:
        linhas.append(
            f"contraste {c['nome']}: {c['razao']:.2f} "
            f"({c['texto']} sobre {c['fundo']})")
    linhas += [
        "limite aplicavel: ____ (RT; sem veredito)",
        "teste com usuario real: ____ (ausencia declarada)",
        "campos do RT: 0/21 declarados (consolidado R45)",
    ]
    return _folha(
        "Mapa de navegacao — contraste", "INT-02", "Interface",
        "ABNT NBR ISO 9241-11, W3C WCAG, ABNT NBR 6492",
        linhas,
        ["indice R48: 33 folhas · contraste calculado",
         "anteprojeto: executivo so com RT + ART/RRT"],
        ["Razao calculada por luminancia relativa,",
         "premissas declaradas; conformidade nao",
         "afirmada pelo software. Veredito e do RT.",
         "Executivo so com RT/ART-RRT assinando a folha."],
        dict(mem["guids"]))


def pranchas_rodada48(modelo):
    return {
        "INT-01-agrupamento-disciplinas.svg": _int01(modelo),
        "INT-02-mapa-navegacao-contraste.svg": _int02(modelo),
    }


def indice_csv(modelo, conteudos):
    idx = nv.indice_r48(modelo, conteudos)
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
    mem = nv.memoria(modelo)
    idx = nv.indice_r48(modelo, conteudos)
    r = mem["navegacao"]
    grupos = "; ".join(f"{g['rotulo']} {g['total']}"
                       for g in r["grupos"])
    contrastes = "; ".join(
        f"{c['nome']} {c['razao']:.2f}" for c in r["contrastes"])
    linhas = ["# Memoria navegacao agrupada (rodada 48)", "",
              mem["projeto_tipo"] + ".", "",
              f"Barra de disciplinas: {r['total_abas']} abas em "
              f"{r['total_grupos']} grupos ({grupos}); visiveis "
              f"de {r['abas_visiveis_antes']} para no maximo "
              f"{r['abas_visiveis_agora_max']} por vez, sem "
              "rolagem horizontal da barra. Busca por nome sem "
              "acento e teclado (setas/Home/End) na viewport; "
              "selecionar aba ativa o grupo dela.", "",
              f"Contraste calculado (luminancia relativa, "
              f"premissas declaradas): {contrastes}. Limite "
              "aplicavel: ausencia declarada (campo do "
              "RT/acessibilidade); conformidade nao afirmada "
              "pelo software.", "",
              f"Indice R48: {idx['total_folhas']} folhas, "
              "todas anteprojeto; executivo bloqueado sem "
              "assinatura do RT + ART/RRT em cada folha.", "",
              "| Folha | Disciplina | Pendencia RT | SHA-256 |",
              "|---|---|---|---|"]
    for folha in idx["folhas"]:
        linhas.append(f"| {folha['folha']} | "
                      f"{folha['disciplina']} | "
                      f"{folha['pendencia_rt']} | "
                      f"{folha['sha256'][:16]}… |")
    linhas += ["", "Normas/fontes citadas: "
               + "; ".join(mem["normas_citadas"]) + ".", "",
               "Ausencias declaradas (campo do RT/terceiro):"]
    linhas += [f"- {a}" for a in mem["ausencias_declaradas"]]
    linhas += ["", "Veredito: " + mem["veredito"] + ".", "",
               "Selo: " + SELO + ".", ""]
    return "\n".join(linhas)


def gerar(modelo=None, destino=None):
    modelo = modelo or nv.modelo_caso_navegacao()
    destino = Path(destino or Path(__file__).parent)
    (destino / "pranchas").mkdir(exist_ok=True)
    novas = pranchas_rodada48(modelo)
    arquivos = []
    for nome, svg in novas.items():
        (destino / "pranchas" / nome).write_text(svg,
                                                 encoding="utf-8")
        arquivos.append(f"pranchas/{nome}")
    conteudos = dict(novas)
    for _codigo, _disc, arquivo, _pend in nv.FOLHAS_R48:
        caminho = destino / "pranchas" / arquivo
        if arquivo not in conteudos and caminho.exists():
            conteudos[arquivo] = caminho.read_text(
                encoding="utf-8")
    (destino / "indice-navegacao.csv").write_text(
        indice_csv(modelo, conteudos), encoding="utf-8")
    (destino / "memoria-navegacao.md").write_text(
        memoria_markdown(modelo, conteudos), encoding="utf-8")
    (destino / "memoria-navegacao.json").write_text(
        json.dumps({"navegacao": nv.memoria(modelo),
                    "indice_r48": nv.indice_r48(modelo,
                                                conteudos)},
                   ensure_ascii=False, indent=1),
        encoding="utf-8")
    arquivos += ["indice-navegacao.csv",
                 "memoria-navegacao.md",
                 "memoria-navegacao.json"]
    return {"arquivos": arquivos, "selo": SELO}


if __name__ == "__main__":
    print(gerar())
