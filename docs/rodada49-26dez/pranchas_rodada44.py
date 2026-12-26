#!/usr/bin/env python3
"""Pranchas EST-11 e CAL-02 (combinacoes e vaos RT declarados)
da rodada 44 + indice R44 das 22 folhas (CSV/JSON/MD). Mesmo
federado um GUID, A3/1:20/carimbo Rev. R44, selo anteprojeto,
assinatura RT/ART-RRT vazia. Demanda vem do modelo; coeficiente
e vao sem declaracao do RT saem campo vazio nomeado ausencia
declarada. Exemplo ficticio nao entra nas folhas. Norma citada,
tabela nao embutida. Pacote nao e executivo sem RT assinando
cada folha."""
from __future__ import annotations

import csv
import io
import json
from pathlib import Path

from comum import SELO
import pranchas
import calculo_combinacoes as cc

AUS = cc.AUS


def _base44(*args):
    return pranchas._base(*args).replace("Rev. R33", "Rev. R44")


def _est11(modelo):
    mem = cc.memoria(modelo)
    linhas = []
    for det in mem["combinacoes"]["acoes"].values():
        if det["estado"] == AUS:
            linhas.append(
                f"{det['item']}: demanda {det['demanda']:.3f} "
                f"{det['unidade']} (modelo) · coeficiente "
                f"____ (RT)")
        else:
            linhas.append(
                f"{det['item']}: {det['coeficiente']:.3f} x "
                f"{det['demanda']:.3f} = "
                f"{det['demanda_combinada']:.3f} "
                f"{det['unidade']} (sem veredito)")
    for vao in mem["vaos_declarados"]:
        linhas.append(
            f"vao {vao['nome']}: L {vao['vao_m']:.2f} m · w "
            f"{vao['carga_linear_kn_m']:.2f} kN/m · momento "
            f"{vao['momento_knm']:.3f} kN.m · reacao "
            f"{vao['reacao_kn']:.3f} kN (premissa do RT)")
    if not mem["vaos_declarados"]:
        linhas.append("vaos adicionais: ____ m · carga ____ "
                      "kN/m (RT) · ausencia declarada")
    textos = "".join(
        f'<text x="70" y="{92 + i * 13}" class="nota">{t}</text>'
        for i, t in enumerate(linhas))
    corpo = f'''
<rect x="62" y="62" width="220" height="140" fill="#f7f8f9"
 stroke="#46525f" stroke-width="0.6"/>
<text x="70" y="74" class="rot">Combinacoes e vaos — demanda do modelo x declaracao do RT</text>
{textos}
<text x="70" y="214" class="nota">declarado: {"sim" if mem["declarado"] else "nenhum"} · ausencia declarada: coeficientes e vaos do RT</text>
<text x="70" y="222" class="nota">indice R44: 22 folhas · preco: ausencia declarada</text>'''
    notas = [
        "Demanda calculada no modelo; coeficiente e vao so",
        "com declaracao do RT com fonte. Combinada e soma",
        "aritmetica nomeada, sem limite nem veredito.",
        "Executivo so com RT/ART-RRT assinando a folha.",
    ]
    guids = {k: mem["guids"][k] for k in (
        "calculo-disciplinas-rt", "combinacoes-vaos-rt")}
    return _base44("Combinacoes e vaos — RT declarado",
                   "EST-11", "Estrutural",
                   "ABNT NBR 8681, NBR 6118, NBR 6122, "
                   "NBR 6492",
                   notas, guids).replace("{corpo}", corpo)


def _cal02(modelo):
    mem = cc.memoria(modelo)
    linhas = []
    for linha in mem["quadro_disciplinas"]["linhas"]:
        linhas.append(
            f"{linha['disciplina'][:3].upper()} {linha['item']}: "
            f"{linha['valor']:.3f} {linha['unidade']} "
            f"(modelo) -> {linha['folha']}")
    somas = mem["combinacoes"]["soma_aritmetica_por_unidade"]
    resumo = ("; ".join(f"{u}: {v:.3f}" for u, v in
                        sorted(somas.items()))
              if somas else "nenhuma — ausencia declarada")
    textos = "".join(
        f'<text x="70" y="{88 + i * 7.5}" class="nota">{t}</text>'
        for i, t in enumerate(linhas))
    corpo = f'''
<rect x="62" y="62" width="220" height="140" fill="#f7f8f9"
 stroke="#46525f" stroke-width="0.6"/>
<text x="70" y="74" class="rot">Quadro de combinacoes por disciplina — demanda x declaracao do RT</text>
{textos}
<text x="70" y="214" class="nota">soma aritmetica combinada por unidade: {resumo}</text>
<text x="70" y="222" class="nota">indice R44: 22 folhas · EST-11 · preco: ausencia declarada</text>'''
    notas = [
        "Quadro geral das disciplinas (rodada 43) com a",
        "combinacao estrutural declarada do RT ao lado;",
        "HID/ELE/ARQ sem coeficiente inventado. Sem",
        "veredito; executivo so com RT/ART-RRT por folha.",
    ]
    guids = {k: mem["guids"][k] for k in (
        "calculo-disciplinas-rt", "calculo-rt-consolidado",
        "combinacoes-vaos-rt")}
    return _base44("Quadro de combinacoes — disciplinas RT",
                   "CAL-02", "Calculo",
                   "ABNT NBR 8681, NBR 6118, NBR 5626, "
                   "NBR 5410, NBR 6492",
                   notas, guids).replace("{corpo}", corpo)


def pranchas_rodada44(modelo):
    return {
        "EST-11-combinacoes-vaos-rt.svg": _est11(modelo),
        "CAL-02-quadro-combinacoes-rt.svg": _cal02(modelo),
    }


def indice_csv(modelo, conteudos):
    idx = cc.indice_r44(modelo, conteudos)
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
    mem = cc.memoria(modelo)
    ex = cc.memoria_exemplo_ficticio(modelo)
    idx = cc.indice_r44(modelo, conteudos)
    linhas = ["# Memoria combinacoes e vaos RT declarados "
              "(rodada 44)", "",
              mem["projeto_tipo"] + ".", "",
              "Demanda estrutural do modelo (quadro geral da "
              "rodada 43), coeficiente so declarado do RT:", ""]
    for acao, det in mem["combinacoes"]["acoes"].items():
        if det["estado"] == AUS:
            linhas.append(
                f"- {det['item']}: demanda {det['demanda']} "
                f"{det['unidade']} ({det['folha']}, GUID "
                f"{det['guid']}); coeficiente: ausencia "
                "declarada")
        else:
            linhas.append(
                f"- {det['item']}: {det['coeficiente']} x "
                f"{det['demanda']} = "
                f"{det['demanda_combinada']} {det['unidade']} "
                "(sem veredito)")
    linhas += ["",
               "Vaos declarados do RT: "
               + (str(len(mem["vaos_declarados"]))
                  if mem["vaos_declarados"]
                  else "nenhum — ausencia declarada") + ".", "",
               f"Indice R44: {idx['total_folhas']} folhas, todas "
               "anteprojeto; executivo bloqueado sem assinatura "
               "do RT + ART/RRT em cada folha.", "",
               "| Folha | Disciplina | Pendencia RT | SHA-256 |",
               "|---|---|---|---|"]
    for folha in idx["folhas"]:
        linhas.append(f"| {folha['folha']} | "
                      f"{folha['disciplina']} | "
                      f"{folha['pendencia_rt']} | "
                      f"{folha['sha256'][:16]}… |")
    linhas += ["", "Normas citadas: "
               + "; ".join(mem["normas_citadas"]) + ".", "",
               "## Exemplo ficticio (so aritmetica, nao aplicado)",
               "", ex["exemplo"] + ".", "",
               "Ausencias declaradas (campo do RT):"]
    linhas += [f"- {a}" for a in mem["ausencias_declaradas"]]
    linhas += ["", "Veredito: " + mem["veredito"] + ".", "",
               "Selo: " + SELO + ".", ""]
    return "\n".join(linhas)


def gerar(modelo=None, destino=None):
    modelo = modelo or cc.modelo_caso_combinacoes()
    destino = Path(destino or Path(__file__).parent)
    (destino / "pranchas").mkdir(exist_ok=True)
    novas = pranchas_rodada44(modelo)
    arquivos = []
    for nome, svg in novas.items():
        (destino / "pranchas" / nome).write_text(svg,
                                                 encoding="utf-8")
        arquivos.append(f"pranchas/{nome}")
    conteudos = dict(novas)
    for _codigo, _disc, arquivo, _pend in cc.FOLHAS_R44:
        caminho = destino / "pranchas" / arquivo
        if arquivo not in conteudos and caminho.exists():
            conteudos[arquivo] = caminho.read_text(
                encoding="utf-8")
    (destino / "indice-combinacoes-rt.csv").write_text(
        indice_csv(modelo, conteudos), encoding="utf-8")
    (destino / "memoria-combinacoes-rt.md").write_text(
        memoria_markdown(modelo, conteudos), encoding="utf-8")
    (destino / "memoria-combinacoes-rt.json").write_text(
        json.dumps({"combinacoes_rt": cc.memoria(modelo),
                    "indice_r44": cc.indice_r44(modelo, conteudos),
                    "exemplo_ficticio":
                        cc.memoria_exemplo_ficticio(modelo)},
                   ensure_ascii=False, indent=1),
        encoding="utf-8")
    arquivos += ["indice-combinacoes-rt.csv",
                 "memoria-combinacoes-rt.md",
                 "memoria-combinacoes-rt.json"]
    return {"arquivos": arquivos, "selo": SELO}


if __name__ == "__main__":
    print(gerar())
