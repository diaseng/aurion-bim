#!/usr/bin/env python3
"""Pranchas EST-04 (contraventamento) e MAR-02 (cozinha sala inteira)
da rodada 36. Mesmo federado um GUID, A3/1:20/carimbo Rev. R36,
selo anteprojeto, assinatura RT/ART-RRT vazia. Resistencia/secao/
ligacoes, medida de campo, impermeabilizacao, aparelho/circuito e
preco seguem ausencia declarada. Norma citada, tabela nao embutida.
"""
from __future__ import annotations

import json
from pathlib import Path

from comum import SELO
import contraventamento
import cozinha_sala
import pranchas

_x, _y = pranchas._x, pranchas._y


def _base36(*args):
    return pranchas._base(*args).replace("Rev. R33", "Rev. R36")


def _contra(modelo):
    mem = contraventamento.memoria(modelo)
    r = mem["resultados"]
    corpo = f'''
<rect x="{_x(0.3)}" y="{_y(2.8)}" width="{3.6 * 50}" height="{2.8 * 50}"
 fill="none" stroke="#23282e" stroke-width="1.2"/>
<line x1="{_x(0.3)}" y1="{_y(0)}" x2="{_x(3.9)}" y2="{_y(2.8)}"
 stroke="#1f5fa6" stroke-width="2"/>
<line x1="{_x(0.3)}" y1="{_y(2.8)}" x2="{_x(3.9)}" y2="{_y(0)}"
 stroke="#1f5fa6" stroke-width="1" stroke-dasharray="5 3"/>
<text x="{_x(0.3)}" y="{_y(3.05)}" class="rot">painel 3,60x2,80 m · diagonal {r['diagonal_m']:.2f} m · {r['angulo_diagonal_graus']:.1f} graus</text>
<text x="{_x(0.3)}" y="{_y(-0.28)}" class="nota">cortante {r['cortante_base_kn']:.2f} kN em {r['linhas']} linhas declaradas · {r['cortante_por_linha_kn']:.2f} kN/linha · fluxo diafragma {r['fluxo_diafragma_kn_m']:.2f} kN/m</text>
<text x="{_x(0.3)}" y="{_y(-0.55)}" class="nota">axial diagonal ativa {r['axial_diagonal_kn']:.2f} kN · componente vertical {r['componente_vertical_kn']:.2f} kN · binario fundacao {r['binario_fundacao_kn']:.2f} kN</text>
<text x="{_x(0.3)}" y="{_y(-0.82)}" class="nota">deslocamento estimado {r['deslocamento_estimado_mm']:.2f} mm (rigidez declarada) · secao/ligacoes/ancoragem: ausencia declarada (RT)</text>'''
    notas = [
        "Solicitacao do caminho horizontal com premissas declaradas do",
        "caso; resistencia, secao, ligacoes, combinacoes e deslocamento",
        "admissivel: ausencia declarada, responsabilidade do RT.",
        "Sem veredito do software; executivo so com RT e ART/RRT.",
    ]
    guids = {k: mem["guids"][k] for k in (
        "parede-cozinha", "contraventamento-cozinha", "sapata-cozinha")}
    return _base36("Elevacao estrutural — contraventamento e diafragma",
                   "EST-04", "Estrutural",
                   "ABNT NBR 6492, NBR 6123 (vento), NBR 8681 (acoes), "
                   "NBR 6118/8800 conforme aplicavel",
                   notas, guids).replace("{corpo}", corpo)


def _sala(modelo):
    mem = cozinha_sala.memoria(modelo)
    r = mem["resultados"]
    # elevacao esquematica: parede 3600, modulos inferiores+torre 2900
    esc = 150.0 / 3600
    x0, base = _x(0.2), _y(0.4)

    def rx(mm):
        return x0 + mm * esc

    def ry(mm):
        return base - mm * esc
    corpo = f'''
<rect x="{x0}" y="{ry(2800):.0f}" width="{3600 * esc:.0f}" height="{2800 * esc:.0f}"
 fill="none" stroke="#7c8794"/>
<rect x="{rx(0):.0f}" y="{ry(850):.0f}" width="{2100 * esc:.0f}" height="{700 * esc:.0f}"
 fill="#e8d5bd" stroke="#46525f"/>
<rect x="{rx(2100):.0f}" y="{ry(2250):.0f}" width="{800 * esc:.0f}" height="{2100 * esc:.0f}"
 fill="#f3e2cf" stroke="#23282e" stroke-width="1.2"/>
<rect x="{rx(0):.0f}" y="{ry(2200):.0f}" width="{800 * esc:.0f}" height="{700 * esc:.0f}"
 fill="#dbe4ee" stroke="#46525f"/>
<rect x="{rx(800):.0f}" y="{ry(2230):.0f}" width="{500 * esc:.0f}" height="{730 * esc:.0f}"
 fill="#f3e2cf" stroke="#b45309" stroke-width="1.2"/>
<rect x="{rx(1300):.0f}" y="{ry(2200):.0f}" width="{800 * esc:.0f}" height="{700 * esc:.0f}"
 fill="#dbe4ee" stroke="#46525f"/>
<rect x="{rx(0):.0f}" y="{ry(150):.0f}" width="{2900 * esc:.0f}" height="{150 * esc:.0f}"
 fill="#c9d4e2" stroke="#46525f" stroke-dasharray="3 2"/>
<line x1="{rx(2900):.0f}" y1="{base}" x2="{rx(3600):.0f}" y2="{base}"
 stroke="#b45309" stroke-width="2"/>
<text x="{_x(0.2)}" y="{_y(3.35)}" class="rot">cozinha inteira · 7 modulos · {r['total_pecas']} pecas · {r['total_chapas']} chapas · fita {r['total_fita_borda_m']:.1f} m</text>
<text x="{_x(0.2)}" y="{_y(0.05)}" class="nota">vao ate a parede (cota viva) {r['vao_inferiores_mm']:.0f} mm · alerta declarado {r['alerta_vao_mm']:.0f} mm · resolver e decisao do dono/marceneiro</text>
<text x="{_x(0.2)}" y="{_y(-0.22)}" class="nota">nicho 500x{r['nicho']['altura_mm']:.0f}x{r['nicho']['profundidade_mm']:.0f} mm sem portas, 2 prateleiras · rodape de alvenaria {r['rodape_alvenaria']['volume_m3']:.4f} m3</text>
<text x="{_x(0.2)}" y="{_y(-0.49)}" class="nota">medida de campo, impermeabilizacao, aparelho/circuito/coifa e preco: ausencia declarada</text>'''
    notas = [
        "Resumo por grupo com plano de corte local (veio e kerf) e",
        "premissas declaradas do caso; conferir medida de campo e",
        "manual real do aparelho com RT/marceneiro antes de executar.",
        "Sem veredito do software; executivo so com RT e ART/RRT.",
    ]
    guids = {k: mem["guids"][k] for k in (
        "parede-cozinha", "torre-quente-cozinha", "nicho-cozinha",
        "rodape-alvenaria-cozinha")}
    return _base36("Elevacao marcenaria — cozinha sala inteira",
                   "MAR-02", "Marcenaria",
                   "ABNT NBR 6492, NBR 14033 (moveis de cozinha), "
                   "NBR 5410 (aparelho)",
                   notas, guids).replace("{corpo}", corpo)


def pranchas_rodada36(modelo):
    return {"EST-04-contraventamento.svg": _contra(modelo),
            "MAR-02-cozinha-sala-inteira.svg": _sala(modelo)}


def memoria_markdown(modelo):
    linhas = ["# Memoria contraventamento + cozinha sala inteira "
              "(rodada 36)", ""]
    for titulo, mem in (
            ("Contraventamento — caminho de carga horizontal",
             contraventamento.memoria(modelo)),
            ("Cozinha sala inteira", cozinha_sala.memoria(modelo))):
        linhas += [f"## {titulo}", "", mem["projeto_tipo"] + ".", "",
                   "Premissas declaradas do caso ficticio (nao sao "
                   "tabela de norma): " + ", ".join(
                       f"{k}={v}" for k, v in
                       mem["premissas_declaradas"].items()) + ".", "",
                   "Normas citadas: " + "; ".join(mem["normas_citadas"])
                   + ".", "",
                   "| Passo | Formula | Substituicao | Valor |",
                   "|---|---|---|---|"]
        for p in mem["passos"]:
            linhas.append(f"| {p['passo']} | {p['formula']} | "
                          f"{p['substituicao']} | {p['valor']} "
                          f"{p['unidade']} |")
        linhas += ["", "Ausencias declaradas (campo do RT/fabricante):"]
        linhas += [f"- {a}" for a in mem["ausencias_declaradas"]]
        linhas += ["", "Veredito: " + mem["veredito"] + ".", ""]
    linhas += ["Selo: " + SELO + ".", ""]
    return "\n".join(linhas)


def gerar(modelo=None, destino=None):
    modelo = modelo or cozinha_sala.modelo_caso_sala()
    destino = Path(destino or Path(__file__).parent)
    (destino / "pranchas").mkdir(exist_ok=True)
    arquivos = []
    for nome, svg in pranchas_rodada36(modelo).items():
        (destino / "pranchas" / nome).write_text(svg, encoding="utf-8")
        arquivos.append(f"pranchas/{nome}")
    (destino / "memoria-contraventamento-sala.md").write_text(
        memoria_markdown(modelo), encoding="utf-8")
    (destino / "memoria-contraventamento-sala.json").write_text(
        json.dumps({"contraventamento":
                    contraventamento.memoria(modelo),
                    "cozinha_sala": cozinha_sala.memoria(modelo)},
                   ensure_ascii=False, indent=1), encoding="utf-8")
    arquivos += ["memoria-contraventamento-sala.md",
                 "memoria-contraventamento-sala.json"]
    return {"arquivos": arquivos, "selo": SELO}


if __name__ == "__main__":
    print(gerar())
