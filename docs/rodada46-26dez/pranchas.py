#!/usr/bin/env python3
"""Pranchas tecnicas por disciplina no mesmo modelo (rodada 33).

Estrutural (EST-01), hidraulico (HID-01) e eletrico (ELE-01) em
SVG A3 paisagem (420x297 mm) geradas do MESMO federado um GUID da
rodada 32 + calculo.py: planta do ambiente 3,60x2,40 m em escala
declarada 1:20, eixos, cotas, carimbo com folha/revisao/escala,
selo anteprojeto e campo de assinatura do RT vazio (ART/RRT).
Elemento sem dimensionamento do RT entra tracejado e nomeado
ausencia declarada (diametro de ramal, circuito/quadro, solo):
prancha nao inventa o que o modelo nao tem. Norma citada por
numero e assunto (NBR 6492 representacao; 6118/6122 estrutural e
fundacoes; 5626 agua fria e 8160 esgoto; 5410 instalacoes
eletricas de baixa tensao), tabela licenciada nao embutida.
Software e ferramenta; executivo so com RT habilitado + ART/RRT.
"""
from __future__ import annotations

import json
from pathlib import Path
from xml.sax.saxutils import escape

from comum import SELO, guid
import calculo

AUS = "ausencia_declarada"
# planta 1:20: 3,60 m -> 180 mm, 2,40 m -> 120 mm, origem (70, 60)
OX, OY, ESC = 70.0, 74.0, 50.0  # mm por metro


def _x(m):
    return OX + m * ESC


def _y(m):
    return OY + m * ESC


def _base(titulo, folha, disciplina, normas, notas, guids):
    notas_svg = "".join(
        f'<text x="18" y="{238 + i * 6}" class="nota">{escape(n)}</text>'
        for i, n in enumerate(notas))
    guids_svg = "".join(
        f'<text x="292" y="{203 + i * 5.2}" class="mini">'
        f'{escape(k)}: {escape(v)}</text>'
        for i, (k, v) in enumerate(guids.items()))
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm"
 viewBox="0 0 420 297" role="img" aria-label="{escape(titulo)}">
<style>
 .titulo{{font:600 7.5px sans-serif;fill:#23282e}}
 .rot{{font:4.4px sans-serif;fill:#333b44}}
 .nota{{font:3.9px sans-serif;fill:#46525f}}
 .mini{{font:2.9px monospace;fill:#5b6572}}
 .cota{{font:4.4px sans-serif;fill:#46525f}}
</style>
<rect x="0" y="0" width="420" height="297" fill="#ffffff"/>
<rect x="10" y="10" width="400" height="277" fill="none"
 stroke="#23282e" stroke-width="0.7"/>
<text x="18" y="26" class="titulo">{escape(titulo)}</text>
<text x="18" y="34" class="rot">Casa unifamiliar ficticia — lote-base 10x20 m, Lavras · ambiente 3,60x2,40 m</text>
<text x="18" y="39" class="rot">Parede ancorada terreo 0,00 / cobertura 2,80 · mesmo modelo federado</text>
<text x="18" y="45" class="nota">Normas citadas: {escape(normas)} —
 edicao vigente e tabelas na copia licenciada do RT.</text>
<!-- eixos -->
<g stroke="#9aa6b2" stroke-width="0.3" stroke-dasharray="4 2">
 <line x1="{_x(0)}" y1="{OY - 10}" x2="{_x(0)}" y2="{_y(2.4) + 14}"/>
 <line x1="{_x(3.6)}" y1="{OY - 10}" x2="{_x(3.6)}" y2="{_y(2.4) + 14}"/>
 <line x1="{_x(0) - 14}" y1="{_y(0)}" x2="{_x(3.6) + 14}" y2="{_y(0)}"/>
 <line x1="{_x(0) - 14}" y1="{_y(2.4)}" x2="{_x(3.6) + 14}" y2="{_y(2.4)}"/>
</g>
<g class="rot" text-anchor="middle">
 <circle cx="{_x(0)}" cy="{OY - 12}" r="4" fill="#fff" stroke="#46525f"/><text x="{_x(0)}" y="{OY - 10}">1</text>
 <circle cx="{_x(3.6)}" cy="{OY - 12}" r="4" fill="#fff" stroke="#46525f"/><text x="{_x(3.6)}" y="{OY - 10}">2</text>
 <circle cx="{_x(0) - 16}" cy="{_y(0)}" r="4" fill="#fff" stroke="#46525f"/><text x="{_x(0) - 16}" y="{_y(0) + 2}">A</text>
 <circle cx="{_x(0) - 16}" cy="{_y(2.4)}" r="4" fill="#fff" stroke="#46525f"/><text x="{_x(0) - 16}" y="{_y(2.4) + 2}">B</text>
</g>
<!-- ambiente -->
<rect x="{_x(0)}" y="{_y(0)}" width="{3.6 * ESC}" height="{2.4 * ESC}"
 fill="#f7f8f9" stroke="#23282e" stroke-width="0.9"/>
<!-- cotas -->
<g stroke="#7c8794" stroke-width="0.35">
 <line x1="{_x(0)}" y1="{_y(2.4) + 10}" x2="{_x(3.6)}" y2="{_y(2.4) + 10}"/>
 <line x1="{_x(3.6) + 10}" y1="{_y(0)}" x2="{_x(3.6) + 10}" y2="{_y(2.4)}"/>
</g>
<text x="{_x(1.8)}" y="{_y(2.4) + 17}" text-anchor="middle" class="cota">3,60</text>
<text x="{_x(3.6) + 15}" y="{_y(1.2)}" class="cota"
 transform="rotate(-90 {_x(3.6) + 15} {_y(1.2)})" text-anchor="middle">2,40</text>
{{corpo}}
{notas_svg}
<!-- carimbo -->
<g>
 <rect x="288" y="188" width="114" height="91" fill="#fff"
  stroke="#23282e" stroke-width="0.7"/>
 <line x1="288" y1="232" x2="402" y2="232" stroke="#46525f" stroke-width="0.4"/>
 <text x="292" y="196" class="rot" font-weight="600">Aurion BIM — {escape(disciplina)}</text>
{guids_svg}
 <text x="292" y="240" class="rot">Folha {folha} · Rev. R33 · Escala 1:20 declarada</text>
 <text x="292" y="247" class="rot">Anteprojeto — executivo so com RT + ART/RRT</text>
 <text x="292" y="254" class="nota">Cleber Dias, projetista · software e ferramenta,</text>
 <text x="292" y="260" class="nota">veredito e do profissional habilitado</text>
 <line x1="292" y1="272" x2="360" y2="272" stroke="#46525f" stroke-width="0.4"/>
 <text x="292" y="277" class="nota">Assinatura do RT / ART-RRT: ______________</text>
</g>
</svg>
'''


def _estrutural(modelo):
    mem = calculo.memoria(modelo)
    r = mem["resultados"]
    corpo = ""
    # sapatas tracejadas 0,80x0,80 nos cantos + pilares 0,20x0,20
    for cx, cy in [(0, 0), (3.6, 0), (0, 2.4), (3.6, 2.4)]:
        corpo += (f'<rect x="{_x(cx) - 20}" y="{_y(cy) - 20}" width="40" '
                  f'height="40" fill="none" stroke="#b45309" '
                  f'stroke-width="0.6" stroke-dasharray="3 2"/>'
                  f'<rect x="{_x(cx) - 5}" y="{_y(cy) - 5}" width="10" '
                  f'height="10" fill="#23282e"/>')
    # vigas no maior lado (eixos A e B) + vigotas da laje
    for cy in (0, 2.4):
        corpo += (f'<line x1="{_x(0)}" y1="{_y(cy)}" x2="{_x(3.6)}" '
                  f'y2="{_y(cy)}" stroke="#b45309" stroke-width="2.2"/>')
    for i in range(10):
        xx = _x(i * 0.4)
        corpo += (f'<line x1="{xx}" y1="{_y(0)}" x2="{xx}" y2="{_y(2.4)}" '
                  f'stroke="#9dbfdd" stroke-width="0.5"/>')
    corpo += f'''
<text x="{_x(1.8)}" y="{_y(1.05)}" text-anchor="middle" class="rot">
 laje trelicada e=12 cm · faixa 1 m: Md {r['momento_laje_knm_m']:.2f} kN.m/m ·
 As {r['as_laje_cm2_m']:.2f} cm2/m</text>
<text x="{_x(1.8)}" y="{_y(1.35)}" text-anchor="middle" class="rot">
 viga 20x40 vao 3,60 m: Md {r['momento_viga_knm']:.2f} kN.m ·
 As {r['as_viga_cm2']:.2f} cm2 · Asw/s {r['asw_viga_cm2_m']:.2f} cm2/m ·
 flecha {r['flecha_viga_mm']:.2f} mm</text>
<text x="{_x(1.8)}" y="{_y(1.65)}" text-anchor="middle" class="rot">
 pilar 20x20 h=2,80 m: Nd {r['nd_pilar_kn']:.2f} kN ·
 esbeltez {r['esbeltez_pilar']:.1f} · sapata 80x80: qk {r['qk_sapata_kpa']:.1f} kPa</text>
<text x="{_x(0) - 20}" y="{_y(0) + 30}" class="nota">sapata 80x80 tracejada</text>'''
    notas = [
        "Premissas declaradas do caso na memoria de calculo (g, q, fck, fyk,",
        "coeficientes): nao sao tabela de norma. Carga real, combinacoes,",
        "vento, armadura minima/bitola, cobrimento, flecha limite, 2a ordem",
        "e solo/tensao admissivel: ausencia declarada, campo do RT/geotecnia.",
        "Sem veredito de conformidade do software.",
    ]
    guids = {k: mem["guids"][k] for k in (
        "parede-cozinha", "laje-cozinha", "viga-estrutura-cozinha",
        "pilar-estrutura-cozinha", "sapata-cozinha")}
    return _base("Planta estrutural — laje, vigas, pilares e sapatas",
                 "EST-01", "Estrutural",
                 "ABNT NBR 6492, NBR 6118, NBR 6120, NBR 8681, NBR 6122",
                 notas, guids).replace("{corpo}", corpo)


def _hidraulico(modelo):
    mem = calculo.memoria(modelo)
    corpo = f'''
<circle cx="{_x(0.6)}" cy="{_y(0.3)}" r="6" fill="#fff" stroke="#2e6f73" stroke-width="1.2"/>
<text x="{_x(0.6)}" y="{_y(0.3) + 2}" text-anchor="middle" class="rot">AF</text>
<text x="{_x(0.75)}" y="{_y(0.3)}" class="rot">ponto de agua da pia (mesmo modelo)</text>
<path d="M{_x(0.6)} {_y(0.3)} L{_x(0.6)} {_y(2.4)} L{_x(3.6)} {_y(2.4)}"
 fill="none" stroke="#2e6f73" stroke-width="0.8" stroke-dasharray="5 3"/>
<text x="{_x(1.9)}" y="{_y(2.28)}" class="nota">ramal tracejado: traçado, diametro e vazao ausencia declarada (RT)</text>
<rect x="{_x(3.0)}" y="{_y(1.9)}" width="24" height="16" fill="none"
 stroke="#7c8794" stroke-dasharray="3 2"/>
<text x="{_x(3.0)}" y="{_y(1.82)}" class="nota">reservatorio: ausencia declarada</text>
<text x="{_x(0.2)}" y="{_y(2.05)}" class="nota">esgoto/ventilacao: ausencia declarada (RT)</text>'''
    notas = [
        "Ponto posicionado nao e ramal dimensionado: vazao, pressao,",
        "diametro, reservatorio, esgoto e ventilacao sao ausencia",
        "declarada, campo do RT/fabricante. Sem veredito do software.",
    ]
    guids = {k: mem["guids"][k] for k in ("parede-cozinha", "ponto-agua-pia")}
    return _base("Planta hidraulica — ponto de agua da cozinha",
                 "HID-01", "Hidraulico",
                 "ABNT NBR 6492, NBR 5626 (agua fria), NBR 8160 (esgoto)",
                 notas, guids).replace("{corpo}", corpo)


def _eletrico(modelo):
    mem = calculo.memoria(modelo)
    corpo = f'''
<circle cx="{_x(1.2)}" cy="{_y(0.15)}" r="6" fill="#fff" stroke="#b45309" stroke-width="1.2"/>
<path d="M{_x(1.2) + 2} {_y(0.15) - 4} L{_x(1.2) - 2} {_y(0.15) + 1} L{_x(1.2) + 1} {_y(0.15) + 1} L{_x(1.2) - 2} {_y(0.15) + 5}"
 fill="none" stroke="#b45309" stroke-width="0.9"/>
<text x="{_x(1.35)}" y="{_y(0.15)}" class="rot">tomada da cozinha (mesmo modelo)</text>
<path d="M{_x(1.2)} {_y(0.15)} L{_x(1.2)} {_y(2.4)}" fill="none"
 stroke="#b45309" stroke-width="0.8" stroke-dasharray="5 3"/>
<text x="{_x(1.3)}" y="{_y(1.6)}" class="nota">circuito tracejado: carga, condutor e protecao ausencia declarada (RT)</text>
<rect x="{_x(3.0)}" y="{_y(1.9)}" width="24" height="16" fill="none"
 stroke="#7c8794" stroke-dasharray="3 2"/>
<text x="{_x(2.9)}" y="{_y(1.82)}" class="nota">quadro de distribuicao: ausencia declarada</text>
<text x="{_x(0.2)}" y="{_y(2.05)}" class="nota">aterramento/SPDA: ausencia declarada (RT)</text>'''
    notas = [
        "Ponto posicionado nao e circuito dimensionado: carga, demanda,",
        "condutor, protecao, quadro e aterramento sao ausencia",
        "declarada, campo do RT/fabricante. Sem veredito do software.",
    ]
    guids = {k: mem["guids"][k] for k in ("parede-cozinha", "tomada-cozinha")}
    return _base("Planta eletrica — tomada da cozinha",
                 "ELE-01", "Eletrico",
                 "ABNT NBR 6492, NBR 5410 (instalacoes eletricas de baixa tensao)",
                 notas, guids).replace("{corpo}", corpo)


def pranchas(modelo):
    """As tres pranchas do mesmo modelo, por disciplina."""
    return {"EST-01-estrutural.svg": _estrutural(modelo),
            "HID-01-hidraulico.svg": _hidraulico(modelo),
            "ELE-01-eletrico.svg": _eletrico(modelo)}


def memoria_markdown(modelo):
    mem = calculo.memoria(modelo)
    linhas = [
        "# Memoria de calculo — projeto-tipo (rodada 33)",
        "",
        mem["projeto_tipo"] + ".",
        "",
        "Premissas declaradas do caso ficticio (nao sao tabela de "
        "norma): " + ", ".join(f"{k}={v}" for k, v in
                               mem["premissas_declaradas"].items()) + ".",
        "",
        "Normas citadas: " + "; ".join(mem["normas_citadas"]) + ".",
        "",
        "| Passo | Formula | Substituicao | Valor |",
        "|---|---|---|---|",
    ]
    for p in mem["passos"]:
        linhas.append(f"| {p['passo']} | {p['formula']} | "
                      f"{p['substituicao']} | {p['valor']} {p['unidade']} |")
    linhas += ["", "Ausencias declaradas (campo do RT/geotecnia):"]
    linhas += [f"- {a}" for a in mem["ausencias_declaradas"]]
    linhas += ["", "Veredito: " + mem["veredito"] + ".",
               "", "Selo: " + SELO + ".", ""]
    return "\n".join(linhas)


def gerar(modelo=None, destino=None):
    """Grava pranchas SVG + memoria MD/JSON; devolve o manifesto."""
    modelo = modelo or calculo.modelo_caso_calculo()
    destino = Path(destino or Path(__file__).parent)
    (destino / "pranchas").mkdir(exist_ok=True)
    arquivos = []
    for nome, svg in pranchas(modelo).items():
        (destino / "pranchas" / nome).write_text(svg, encoding="utf-8")
        arquivos.append(f"pranchas/{nome}")
    (destino / "memoria-calculo.md").write_text(
        memoria_markdown(modelo), encoding="utf-8")
    (destino / "memoria-calculo.json").write_text(
        json.dumps(calculo.memoria(modelo), ensure_ascii=False, indent=1),
        encoding="utf-8")
    arquivos += ["memoria-calculo.md", "memoria-calculo.json"]
    return {"arquivos": arquivos, "selo": SELO}


if __name__ == "__main__":
    print(gerar())
