#!/usr/bin/env python3
"""Pranchas EST-03 (vento) e MAR-01 (torre quente) da rodada 35.

Mesmo federado um GUID e mesmo formato A3/1:20/carimbo das folhas
anteriores (pranchas.py), Rev. R35: EST-03 traz a fachada com a
forca de vento declarada, cortante/tombamento/excentricidade e a
succao da cobertura; MAR-01 traz a elevacao da torre quente com
mascara calculada, folga do aparelho declarada, tamponamento e
fundo. Ancoragem, contraventamento, aparelho real, circuito do
forno, ferragem com modelo e preco seguem ausencia declarada.
Norma citada por numero e assunto, tabela licenciada nao embutida;
selo anteprojeto, assinatura do RT/ART-RRT vazia.
"""
from __future__ import annotations

import json
from pathlib import Path

from comum import SELO
import pranchas
import torre_quente
import vento

_x, _y = pranchas._x, pranchas._y


def _base35(*args):
    return pranchas._base(*args).replace("Rev. R33", "Rev. R35")


def _vento(modelo):
    mem = vento.memoria(modelo)
    r = mem["resultados"]
    corpo = f'''
<g stroke="#1f5fa6" stroke-width="1.4">
 <line x1="{_x(0) - 34}" y1="{_y(0.5)}" x2="{_x(0) - 6}" y2="{_y(0.5)}"/>
 <line x1="{_x(0) - 34}" y1="{_y(1.2)}" x2="{_x(0) - 6}" y2="{_y(1.2)}"/>
 <line x1="{_x(0) - 34}" y1="{_y(1.9)}" x2="{_x(0) - 6}" y2="{_y(1.9)}"/>
</g>
<g fill="#1f5fa6">
 <path d="M{_x(0) - 6} {_y(0.5)} l-7 -3 v6 z"/>
 <path d="M{_x(0) - 6} {_y(1.2)} l-7 -3 v6 z"/>
 <path d="M{_x(0) - 6} {_y(1.9)} l-7 -3 v6 z"/>
</g>
<text x="{_x(0.15)}" y="{_y(0.35)}" class="rot">vento declarado Vk 30 m/s · q {r['pressao_dinamica_n_m2']:.0f} N/m2 · Ca 1,2 declarado</text>
<text x="{_x(0.15)}" y="{_y(0.62)}" class="nota">fachada {r['area_fachada_m2']:.2f} m2 (parede ancorada 3,60x2,80) · forca/cortante {r['forca_fachada_kn']:.2f} kN</text>
<text x="{_x(0.15)}" y="{_y(0.89)}" class="nota">tombamento na base {r['momento_tombamento_knm']:.2f} kN.m · excentricidade {r['excentricidade_m']:.2f} m contra Nd {r['nd_pilar_kn']:.2f} kN</text>
<text x="{_x(0.15)}" y="{_y(1.16)}" class="nota">succao cobertura {r['succao_cobertura_kn']:.2f} kN · peso declarado {r['peso_cobertura_kn']:.2f} kN · liquido {r['levantamento_liquido_kn']:.2f} kN</text>
<text x="{_x(0.15)}" y="{_y(1.43)}" class="nota">ancoragem da cobertura e contraventamento: ausencia declarada (RT)</text>
<text x="{_x(0.15)}" y="{_y(1.70)}" class="nota">velocidade basica do local, fatores e coeficientes reais: ausencia declarada</text>
<rect x="{_x(2.9)}" y="{_y(1.85)}" width="30" height="18" fill="none"
 stroke="#7c8794" stroke-dasharray="3 2"/>
<text x="{_x(2.75)}" y="{_y(1.78)}" class="nota">contraventamento: ausencia declarada</text>'''
    notas = [
        "Premissas declaradas do caso na memoria de vento (Vk, Ca, succao,",
        "peso): nao sao tabela de norma nem dado do local. Combinacoes,",
        "estabilidade global e ancoragem: ausencia declarada, campo do RT.",
        "Sem veredito do software; executivo so com RT e ART/RRT.",
    ]
    guids = {k: mem["guids"][k] for k in (
        "parede-cozinha", "pilar-estrutura-cozinha", "sapata-cozinha")}
    return _base35("Fachada — acoes horizontais de vento declaradas",
                   "EST-03", "Estrutural",
                   "ABNT NBR 6492, NBR 6123 (vento), NBR 8681 (acoes)",
                   notas, guids).replace("{corpo}", corpo)


def _torre(modelo):
    mem = torre_quente.memoria(modelo)
    r = mem["resultados"]
    # elevacao esquematica da torre dentro do quadro: 800x2100 mm
    tx, tw = _x(0.3), 0.8 * 50
    base = _y(2.3)
    esc = 42.0 / 1000  # mm -> unidade da folha
    def ty(cota_mm):
        return base - cota_mm * esc
    corpo = f'''
<rect x="{tx}" y="{ty(2100)}" width="{tw}" height="{2100 * esc:.0f}"
 fill="#f3e2cf" stroke="#23282e" stroke-width="1"/>
<rect x="{tx}" y="{ty(150 + 650 + 850)}" width="{tw}" height="{450 * esc:.0f}"
 fill="#e8d5bd" stroke="#46525f"/>
<text x="{tx + tw + 6}" y="{ty(1875):.0f}" class="nota">basculante superior 450 mm</text>
<rect x="{tx + 6}" y="{ty(150 + 650 + 625):.0f}" width="{tw - 12}"
 height="{595 * esc:.0f}" fill="#fff" stroke="#b45309" stroke-width="1.1"/>
<text x="{tx + tw + 6}" y="{ty(1225):.0f}" class="nota">mascara calculada {r['mascara_calculada_mm']:.0f} mm · aparelho ficticio 595x595</text>
<text x="{tx + tw + 6}" y="{ty(1225) + 7:.0f}" class="nota">folga declarada lateral 20 / superior 30 / traseira 40 mm (manual ficticio do caso)</text>
<line x1="{tx}" y1="{ty(800):.0f}" x2="{tx + tw}" y2="{ty(800):.0f}" stroke="#46525f"/>
<line x1="{tx}" y1="{ty(583):.0f}" x2="{tx + tw}" y2="{ty(583):.0f}" stroke="#46525f"/>
<line x1="{tx}" y1="{ty(367):.0f}" x2="{tx + tw}" y2="{ty(367):.0f}" stroke="#46525f"/>
<text x="{tx + tw + 6}" y="{ty(475):.0f}" class="nota">gaveteiro inferior 650 mm, 3 gavetas, puxador perfil gola</text>
<rect x="{tx}" y="{ty(150):.0f}" width="{tw}" height="{150 * esc:.0f}"
 fill="#dbe4ee" stroke="#46525f" stroke-dasharray="3 2"/>
<text x="{tx + tw + 6}" y="{ty(75):.0f}" class="nota">rodape 150 mm · rodape de alvenaria ausencia declarada (obra/RT)</text>
<text x="{_x(1.55)}" y="{_y(0.35)}" class="rot">torre 800x2100x600 mm · {r['total_pecas']} pecas · {r['chapas_total']} chapas · fita {r['fita_borda_m']:.1f} m</text>
<text x="{_x(1.55)}" y="{_y(0.62)}" class="nota">tamponamento faixa lateral/superior 70 mm · painel inferior inteiro · lateral encostada desligada</text>
<text x="{_x(1.55)}" y="{_y(0.89)}" class="nota">fundo {r['fundo']} · fora Pau Ferro Natural / dentro Branco TX (cor declarada, sem textura)</text>
<text x="{_x(1.55)}" y="{_y(1.16)}" class="nota">circuito do forno, aparelho real e ferragem com modelo: ausencia declarada</text>'''
    notas = [
        "Premissas declaradas do caso na memoria da torre (medidas, aparelho",
        "ficticio, folgas): conferir manual real do fabricante e medida de",
        "campo com RT/marceneiro. Plano de corte local com veio e kerf.",
        "Sem veredito do software; executivo so com RT e ART/RRT.",
    ]
    guids = {k: mem["guids"][k] for k in (
        "parede-cozinha", "torre-quente-cozinha")}
    return _base35("Elevacao marcenaria — torre quente parametrica",
                   "MAR-01", "Marcenaria",
                   "ABNT NBR 6492, NBR 14033 (moveis de cozinha), "
                   "NBR 5410 (aparelho)",
                   notas, guids).replace("{corpo}", corpo)


def pranchas_rodada35(modelo):
    return {"EST-03-vento-fachada.svg": _vento(modelo),
            "MAR-01-torre-quente.svg": _torre(modelo)}


def memoria_markdown(modelo):
    linhas = ["# Memoria vento + torre quente (rodada 35)", ""]
    for titulo, mem in (("Vento — acoes horizontais", vento.memoria(modelo)),
                        ("Torre quente parametrica",
                         torre_quente.memoria(modelo))):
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
    modelo = modelo or torre_quente.modelo_caso_torre()
    destino = Path(destino or Path(__file__).parent)
    (destino / "pranchas").mkdir(exist_ok=True)
    arquivos = []
    for nome, svg in pranchas_rodada35(modelo).items():
        (destino / "pranchas" / nome).write_text(svg, encoding="utf-8")
        arquivos.append(f"pranchas/{nome}")
    (destino / "memoria-vento-torre.md").write_text(
        memoria_markdown(modelo), encoding="utf-8")
    (destino / "memoria-vento-torre.json").write_text(
        json.dumps({"vento": vento.memoria(modelo),
                    "torre_quente": torre_quente.memoria(modelo)},
                   ensure_ascii=False, indent=1), encoding="utf-8")
    arquivos += ["memoria-vento-torre.md", "memoria-vento-torre.json"]
    return {"arquivos": arquivos, "selo": SELO}


if __name__ == "__main__":
    print(gerar())
