#!/usr/bin/env python3
"""Pranchas EST-12, HID-04, ELE-04, ARQ-02 e CAL-03 (calculo
completo RT consolidado por disciplinas) da rodada 45 + indice R45
das 27 folhas (CSV/JSON/MD). Mesmo federado um GUID, A3 paisagem,
1:20 declarada, carimbo Rev. R45, selo anteprojeto, assinatura
RT/ART-RRT vazia. Demanda vem do modelo; limite, comercial e
coeficiente sem declaracao do RT saem campo vazio nomeado ausencia
declarada. Exemplo ficticio nao entra nas folhas. Norma ABNT citada
por numero e assunto, tabela nao embutida, nenhuma norma inventada.
Pacote nao e executivo sem RT assinando cada folha.
"""
from __future__ import annotations

import csv
import io
import json
from pathlib import Path

from comum import SELO
import pranchas
import calculo_completo as cx

AUS = cx.AUS


def _base45(*args):
    return pranchas._base(*args).replace("Rev. R33", "Rev. R45")


def _folha(modelo, titulo, codigo, disciplina, normas, linhas,
           rodape, notas, guids):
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
    return _base45(titulo, codigo, disciplina, normas, notas,
                   guids).replace("{corpo}", corpo)


def _linha_limite(det):
    if det["estado"] == AUS:
        return (f"{det['item']}: demanda {det['demanda']:.3f} "
                f"{det['unidade']} (modelo) · limite ____ (RT)")
    return (f"{det['item']}: limite {det['limite']:.3f} - "
            f"{det['demanda']:.3f} = margem "
            f"{det['margem_aritmetica']:.3f} {det['unidade']} "
            f"(sem veredito)")


def _est12(modelo):
    mem = cx.memoria(modelo)
    linhas = [_linha_limite(d)
              for d in mem["limites"]["itens"].values()
              if d["disciplina"] == "Estrutural"]
    cons = mem["consolidado"]["disciplinas"]["Estrutural"]
    return _folha(
        modelo, "Limites de servico — RT declarado", "EST-12",
        "Estrutural",
        "ABNT NBR 8681, NBR 6118, NBR 6122, NBR 6492", linhas,
        [f"campos do RT estruturais: "
         f"{cons['campos_rt_declarados']}/"
         f"{cons['campos_rt_total']} declarados (contagem)",
         "indice R45: 27 folhas · preco: ausencia declarada"],
        ["Demanda calculada no modelo; limite so com",
         "declaracao do RT com fonte. Margem e aritmetica",
         "nomeada, sem suficiencia nem veredito.",
         "Executivo so com RT/ART-RRT assinando a folha."],
        {k: mem["guids"][k] for k in (
            "combinacoes-vaos-rt", "calculo-completo-rt")})


def _hid04(modelo):
    mem = cx.memoria(modelo)
    linhas = [
        f"{l['item']}: {l['valor']:.3f} {l['unidade']} "
        f"(modelo) -> {l['folha']}"
        for l in mem["quadro_disciplinas"]["linhas"]
        if l["disciplina"] == "Hidraulica"]
    for det in mem["comercial_declarado"].values():
        if det["disciplina"] != "Hidraulica":
            continue
        if det["estado"] == AUS:
            linhas.append(f"{det['rotulo']}: ____ "
                          f"{det['unidade']} (RT)")
        else:
            linhas.append(
                f"{det['rotulo']}: {det['declarado']:.3f} "
                f"{det['unidade']} (diferenca "
                f"{det['diferenca_aritmetica']:.3f}, sem veredito)")
    linhas.append(_linha_limite(
        mem["limites"]["itens"]["limite_pressao_residual_mca"]))
    return _folha(
        modelo, "Calculo completo hidraulico — RT", "HID-04",
        "Hidraulica", "ABNT NBR 5626, NBR 8160, NBR 6492", linhas,
        ["comercial e limite de pressao: ausencia declarada "
         "sem RT",
         "indice R45: 27 folhas · preco: ausencia declarada"],
        ["Requerido continuo do modelo; diametro, volume",
         "e limite so com declaracao do RT com fonte.",
         "Diferenca e margem sao aritmetica nomeada.",
         "Executivo so com RT/ART-RRT assinando a folha."],
        {k: mem["guids"][k] for k in (
            "calculo-disciplinas-rt", "calculo-completo-rt")})


def _ele04(modelo):
    mem = cx.memoria(modelo)
    linhas = [
        f"{l['item']}: {l['valor']:.3f} {l['unidade']} "
        f"(modelo) -> {l['folha']}"
        for l in mem["quadro_disciplinas"]["linhas"]
        if l["disciplina"] == "Eletrica"]
    for det in mem["comercial_declarado"].values():
        if det["disciplina"] != "Eletrica":
            continue
        if det["estado"] == AUS:
            linhas.append(f"{det['rotulo']}: ____ "
                          f"{det['unidade']} (RT)")
        else:
            linhas.append(
                f"{det['rotulo']}: {det['declarado']:.3f} "
                f"{det['unidade']} (diferenca "
                f"{det['diferenca_aritmetica']:.3f}, sem veredito)")
    linhas.append(_linha_limite(
        mem["limites"]["itens"]["limite_queda_tensao_v"]))
    return _folha(
        modelo, "Calculo completo eletrico — RT", "ELE-04",
        "Eletrica", "ABNT NBR 5410, NBR 6492", linhas,
        ["secao, protecao e limite de queda: ausencia "
         "declarada sem RT",
         "indice R45: 27 folhas · preco: ausencia declarada"],
        ["Requerido continuo do modelo; secao, protecao",
         "e limite so com declaracao do RT com fonte.",
         "Diferenca e margem sao aritmetica nomeada.",
         "Executivo so com RT/ART-RRT assinando a folha."],
        {k: mem["guids"][k] for k in (
            "calculo-disciplinas-rt", "calculo-completo-rt")})


def _arq02(modelo):
    mem = cx.memoria(modelo)
    linhas = [
        f"{l['item']}: {l['valor']:.3f} {l['unidade']} "
        f"(modelo) -> {l['folha']}"
        for l in mem["quadro_disciplinas"]["linhas"]
        if l["disciplina"] == "Arquitetura"]
    linhas += [
        "aberturas reais: ____ (projeto/RT)",
        "revestimento e soleira: ____ (projeto/RT)",
        "limite de iluminacao/ventilacao: ____ (RT)",
    ]
    return _folha(
        modelo, "Calculo completo arquitetura — RT", "ARQ-02",
        "Arquitetura", "ABNT NBR 6492", linhas,
        ["areas do modelo; abertura e limite: ausencia "
         "declarada sem RT",
         "indice R45: 27 folhas · preco: ausencia declarada"],
        ["Area derivada dos niveis do mesmo modelo;",
         "aberturas, revestimento e limites so com",
         "declaracao do projeto/RT com fonte.",
         "Executivo so com RT/ART-RRT assinando a folha."],
        {k: mem["guids"][k] for k in (
            "calculo-disciplinas-rt", "calculo-completo-rt")})


def _cal03(modelo):
    mem = cx.memoria(modelo)
    cons = mem["consolidado"]
    linhas = []
    for disc, det in cons["disciplinas"].items():
        linhas.append(
            f"{disc}: {det['linhas_demanda']} linhas de demanda "
            f"· campos RT {det['campos_rt_declarados']}/"
            f"{det['campos_rt_total']} · folhas "
            f"{', '.join(det['folhas']) or '—'}")
    linhas.append(f"vaos declarados: {cons['vaos_declarados']}")
    linhas.append("limites/comercial/coeficientes sem RT: "
                  "ausencia declarada")
    return _folha(
        modelo, "Consolidado completo — disciplinas RT", "CAL-03",
        "Calculo",
        "ABNT NBR 8681, NBR 6118, NBR 5626, NBR 5410, NBR 6492",
        linhas,
        [f"completude: {cons['completude_contagem']}",
         "indice R45: 27 folhas · EST-12/HID-04/ELE-04/ARQ-02 "
         "· preco: ausencia declarada"],
        ["Consolidado do mesmo federado um GUID: demanda,",
         "comercial, combinacoes e limites por disciplina.",
         "Contagem nao e conformidade; sem veredito.",
         "Executivo so com RT/ART-RRT por folha."],
        dict(mem["guids"]))


def pranchas_rodada45(modelo):
    return {
        "EST-12-limites-servico-rt.svg": _est12(modelo),
        "HID-04-calculo-completo-rt.svg": _hid04(modelo),
        "ELE-04-calculo-completo-rt.svg": _ele04(modelo),
        "ARQ-02-calculo-completo-rt.svg": _arq02(modelo),
        "CAL-03-consolidado-completo-rt.svg": _cal03(modelo),
    }


def indice_csv(modelo, conteudos):
    idx = cx.indice_r45(modelo, conteudos)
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
    mem = cx.memoria(modelo)
    ex = cx.memoria_exemplo_ficticio(modelo)
    idx = cx.indice_r45(modelo, conteudos)
    cons = mem["consolidado"]
    linhas = ["# Memoria calculo completo RT consolidado "
              "(rodada 45)", "",
              mem["projeto_tipo"] + ".", "",
              "Demanda do modelo por disciplina (quadro geral da "
              "rodada 43), comercial/coeficientes/limites so "
              "declarados do RT:", ""]
    for disc, det in cons["disciplinas"].items():
        linhas.append(
            f"- {disc}: {det['linhas_demanda']} linhas de "
            f"demanda; campos do RT "
            f"{det['campos_rt_declarados']}/"
            f"{det['campos_rt_total']} declarados "
            f"({det['campos_rt_ausentes']} ausencia declarada); "
            f"folhas {', '.join(det['folhas']) or '—'}")
    linhas += ["", "Limites de servico por item:", ""]
    for det in mem["limites"]["itens"].values():
        if det["estado"] == AUS:
            linhas.append(
                f"- {det['item']}: demanda {det['demanda']} "
                f"{det['unidade']} ({det['folha']}, GUID "
                f"{det['guid']}); limite: ausencia declarada")
        else:
            linhas.append(
                f"- {det['item']}: limite {det['limite']} - "
                f"{det['demanda']} = margem aritmetica "
                f"{det['margem_aritmetica']} {det['unidade']} "
                "(sem veredito)")
    linhas += ["",
               f"Completude: {cons['completude_contagem']}.", "",
               f"Indice R45: {idx['total_folhas']} folhas, todas "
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
    modelo = modelo or cx.modelo_caso_completo()
    destino = Path(destino or Path(__file__).parent)
    (destino / "pranchas").mkdir(exist_ok=True)
    novas = pranchas_rodada45(modelo)
    arquivos = []
    for nome, svg in novas.items():
        (destino / "pranchas" / nome).write_text(svg,
                                                 encoding="utf-8")
        arquivos.append(f"pranchas/{nome}")
    conteudos = dict(novas)
    for _codigo, _disc, arquivo, _pend in cx.FOLHAS_R45:
        caminho = destino / "pranchas" / arquivo
        if arquivo not in conteudos and caminho.exists():
            conteudos[arquivo] = caminho.read_text(
                encoding="utf-8")
    (destino / "indice-calculo-completo-rt.csv").write_text(
        indice_csv(modelo, conteudos), encoding="utf-8")
    (destino / "memoria-calculo-completo-rt.md").write_text(
        memoria_markdown(modelo, conteudos), encoding="utf-8")
    (destino / "memoria-calculo-completo-rt.json").write_text(
        json.dumps({"calculo_completo_rt": cx.memoria(modelo),
                    "indice_r45": cx.indice_r45(modelo, conteudos),
                    "exemplo_ficticio":
                        cx.memoria_exemplo_ficticio(modelo)},
                   ensure_ascii=False, indent=1),
        encoding="utf-8")
    arquivos += ["indice-calculo-completo-rt.csv",
                 "memoria-calculo-completo-rt.md",
                 "memoria-calculo-completo-rt.json"]
    return {"arquivos": arquivos, "selo": SELO}


if __name__ == "__main__":
    print(gerar())
