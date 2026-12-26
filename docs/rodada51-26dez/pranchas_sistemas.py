#!/usr/bin/env python3
"""Pranchas dimensionadas HID-02/ELE-02 + corte EST-02 (rodada 34).

Mesmo federado um GUID e mesmo formato A3/1:20/carimbo das folhas
da rodada 33 (pranchas.py), agora com o dimensionamento continuo
de sistemas.py na folha: diametro/secao REQUERIDOS, nunca bitola
comercial presumida; protecao, quadro, fabricante e preco seguem
ausencia declarada. EST-02 e o corte AA do subsistema estrutural
da rodada 33 (sapata-pilar-viga-laje, niveis do modelo), detalhe
de armadura ausencia declarada campo RT. Norma citada por numero
e assunto, tabela licenciada nao embutida; selo anteprojeto,
assinatura do RT/ART-RRT vazia, software e ferramenta.
"""
from __future__ import annotations

import json
from pathlib import Path

from comum import SELO
import calculo
import pranchas
import sistemas

_x, _y = pranchas._x, pranchas._y


def _base34(*args):
    return pranchas._base(*args).replace("Rev. R33", "Rev. R34")


def _hidraulico_dim(modelo):
    mem = sistemas.memoria(modelo)
    r = mem["resultados"]
    corpo = f'''
<circle cx="{_x(0.6)}" cy="{_y(0.3)}" r="6" fill="#fff" stroke="#2e6f73" stroke-width="1.2"/>
<text x="{_x(0.6)}" y="{_y(0.3) + 2}" text-anchor="middle" class="rot">AF</text>
<text x="{_x(0.75)}" y="{_y(0.3)}" class="rot">ponto de agua da pia · Q {r['vazao_pia_l_s']:.2f} L/s declarado</text>
<path d="M{_x(0.6)} {_y(0.3)} L{_x(0.6)} {_y(2.4)} L{_x(3.6)} {_y(2.4)}"
 fill="none" stroke="#2e6f73" stroke-width="1.4"/>
<text x="{_x(1.15)}" y="{_y(2.28)}" class="nota">ramal 5,10 m · D requerido continuo {r['diametro_ramal_requerido_mm']:.1f} mm · bitola comercial ausencia declarada (RT/fabricante)</text>
<text x="{_x(0.75)}" y="{_y(0.62)}" class="nota">perda {r['perda_carga_ramal_mca']:.2f} mca · gravidade {r['carga_gravidade_mca']:.2f} mca · residual {r['pressao_residual_mca']:.2f} mca (limite ausencia declarada)</text>
<rect x="{_x(2.85)}" y="{_y(1.75)}" width="30" height="20" fill="#eef4f4"
 stroke="#2e6f73" stroke-width="1"/>
<text x="{_x(1.95)}" y="{_y(1.66)}" class="nota">reservatorio: volume requerido {r['volume_reservatorio_requerido_l']:.0f} L</text>
<text x="{_x(1.95)}" y="{_y(1.78)}" class="nota">comercial/estrutura ausencia declarada</text>
<path d="M{_x(0.6)} {_y(0.45)} L{_x(0.6)} {_y(1.2)} L{_x(0)} {_y(1.2)}"
 fill="none" stroke="#7c8794" stroke-width="1" stroke-dasharray="5 3"/>
<text x="{_x(0.72)}" y="{_y(1.15)}" class="nota">esgoto Qe {r['vazao_esgoto_l_s']:.2f} L/s · D requerido {r['diametro_esgoto_requerido_mm']:.1f} mm · ventilacao ausencia declarada</text>'''
    notas = [
        "Premissas declaradas do caso na memoria de sistemas (Q, velocidade,",
        "C de Hazen-Williams, retorno, Manning, consumo): nao sao tabela de",
        "norma. Vazao real, rede, bitola comercial, agua quente e ventilacao:",
        "ausencia declarada, campo do RT/fabricante. Sem veredito do software.",
    ]
    guids = {k: mem["guids"][k] for k in ("parede-cozinha", "ponto-agua-pia")}
    return _base34("Planta hidraulica dimensionada — agua fria, esgoto e reservatorio",
                   "HID-02", "Hidraulico",
                   "ABNT NBR 6492, NBR 5626 (agua fria), NBR 8160 (esgoto)",
                   notas, guids).replace("{corpo}", corpo)


def _eletrico_dim(modelo):
    mem = sistemas.memoria(modelo)
    r = mem["resultados"]
    corpo = f'''
<circle cx="{_x(1.2)}" cy="{_y(0.15)}" r="6" fill="#fff" stroke="#b45309" stroke-width="1.2"/>
<path d="M{_x(1.2) + 2} {_y(0.15) - 4} L{_x(1.2) - 2} {_y(0.15) + 1} L{_x(1.2) + 1} {_y(0.15) + 1} L{_x(1.2) - 2} {_y(0.15) + 5}"
 fill="none" stroke="#b45309" stroke-width="0.9"/>
<text x="{_x(1.35)}" y="{_y(0.15)}" class="rot">tomada da cozinha · carga declarada 2.000 W / 127 V</text>
<path d="M{_x(1.2)} {_y(0.15)} L{_x(1.2)} {_y(2.4)}" fill="none"
 stroke="#b45309" stroke-width="1.4"/>
<text x="{_x(1.32)}" y="{_y(1.05)}" class="nota">circuito {r['comprimento_circuito_m']:.2f} m (planta + parede ancorada) · I {r['corrente_tomada_a']:.2f} A</text>
<text x="{_x(1.32)}" y="{_y(1.32)}" class="nota">secao requerida continua {r['secao_requerida_mm2']:.2f} mm2 · queda {r['queda_tensao_v']:.2f} V ({r['queda_tensao_frac'] * 100:.2f}%)</text>
<text x="{_x(1.32)}" y="{_y(1.59)}" class="nota">secao comercial, protecao/disjuntor e quadro: ausencia declarada (RT/fabricante)</text>
<rect x="{_x(3.0)}" y="{_y(1.9)}" width="24" height="16" fill="none"
 stroke="#7c8794" stroke-dasharray="3 2"/>
<text x="{_x(2.9)}" y="{_y(1.82)}" class="nota">quadro de distribuicao: ausencia declarada</text>
<text x="{_x(0.2)}" y="{_y(2.05)}" class="nota">aterramento/SPDA: ausencia declarada (RT)</text>
<text x="{_x(0.2)}" y="{_y(2.2)}" class="nota">energia do uso declarado {r['energia_mensal_kwh']:.0f} kWh/mes · tarifa ausencia declarada</text>'''
    notas = [
        "Premissas declaradas do caso na memoria de sistemas (carga, tensao,",
        "fp, resistividade, queda alvo, densidade): nao sao tabela de norma.",
        "Carga real, demanda, secao comercial, protecao, quadro e aterramento:",
        "ausencia declarada, campo do RT/fabricante. Sem veredito do software.",
    ]
    guids = {k: mem["guids"][k] for k in ("parede-cozinha", "tomada-cozinha")}
    return _base34("Planta eletrica dimensionada — circuito da tomada",
                   "ELE-02", "Eletrico",
                   "ABNT NBR 6492, NBR 5410 (instalacoes eletricas de baixa tensao)",
                   notas, guids).replace("{corpo}", corpo)


def _corte_estrutural(modelo):
    mem = calculo.memoria(modelo)
    r = mem["resultados"]
    # corte AA esquematico dentro do quadro da planta: x = eixo 1->2,
    # vertical = cota -1,00 (fundo sapata) a 2,80 (cobertura)
    def cy(cota):
        return _y(2.4) - (cota + 1.0) * 28.0
    corpo = f'''
<g stroke="#46525f" stroke-width="0.4" stroke-dasharray="5 3">
 <line x1="{_x(0) - 12}" y1="{cy(2.8)}" x2="{_x(3.6) + 12}" y2="{cy(2.8)}"/>
 <line x1="{_x(0) - 12}" y1="{cy(0)}" x2="{_x(3.6) + 12}" y2="{cy(0)}"/>
 <line x1="{_x(0) - 12}" y1="{cy(-1.0)}" x2="{_x(3.6) + 12}" y2="{cy(-1.0)}"/>
</g>
<text x="{_x(3.6) + 14}" y="{cy(2.8) + 2}" class="nota">cobertura 2,80</text>
<text x="{_x(3.6) + 14}" y="{cy(0) + 2}" class="nota">terreo 0,00</text>
<text x="{_x(3.6) + 14}" y="{cy(-1.0) + 2}" class="nota">fundo sapata -1,00</text>
<rect x="{_x(0)}" y="{cy(2.8)}" width="{3.6 * 50}" height="7" fill="#dbe4ee" stroke="#23282e"/>
<text x="{_x(1.8)}" y="{cy(2.8) - 4}" text-anchor="middle" class="rot">laje e=12 cm · Md {r['momento_laje_knm_m']:.2f} kN.m/m · As {r['as_laje_cm2_m']:.2f} cm2/m</text>
<rect x="{_x(0) - 5}" y="{cy(2.8)}" width="10" height="{cy(0) - cy(2.8):.0f}" fill="#23282e"/>
<rect x="{_x(3.6) - 5}" y="{cy(2.8)}" width="10" height="{cy(0) - cy(2.8):.0f}" fill="#23282e"/>
<text x="{_x(0.25)}" y="{cy(1.4)}" class="nota">pilar 20x20 h=2,80 · Nd {r['nd_pilar_kn']:.2f} kN · esbeltez {r['esbeltez_pilar']:.1f}</text>
<rect x="{_x(0)}" y="{cy(2.8) + 8}" width="{3.6 * 50}" height="11" fill="#f3e2cf" stroke="#b45309"/>
<text x="{_x(1.8)}" y="{cy(2.8) + 26}" text-anchor="middle" class="rot">viga 20x40 vao 3,60 m · Md {r['momento_viga_knm']:.2f} kN.m · As {r['as_viga_cm2']:.2f} cm2 · flecha {r['flecha_viga_mm']:.2f} mm</text>
<rect x="{_x(0) - 20}" y="{cy(-0.6)}" width="40" height="{cy(-1.0) - cy(-0.6):.0f}" fill="none" stroke="#b45309" stroke-dasharray="3 2"/>
<rect x="{_x(3.6) - 20}" y="{cy(-0.6)}" width="40" height="{cy(-1.0) - cy(-0.6):.0f}" fill="none" stroke="#b45309" stroke-dasharray="3 2"/>
<text x="{_x(1.8)}" y="{cy(-0.75)}" text-anchor="middle" class="nota">sapatas 80x80 · qk {r['qk_sapata_kpa']:.1f} kPa · solo/tensao admissivel ausencia declarada (RT/geotecnia)</text>
<text x="{_x(1.8)}" y="{cy(0.45)}" text-anchor="middle" class="nota">parede ancorada terreo-cobertura · armadura/bitola ausencia declarada (RT)</text>'''
    notas = [
        "Corte do mesmo modelo da planta EST-01; resultados da memoria da",
        "rodada 33. Armadura minima/bitola, cobrimento, 2a ordem e solo:",
        "ausencia declarada, campo do RT/geotecnia. Sem veredito do software.",
    ]
    guids = {k: mem["guids"][k] for k in (
        "parede-cozinha", "laje-cozinha", "viga-estrutura-cozinha",
        "pilar-estrutura-cozinha", "sapata-cozinha")}
    return _base34("Corte AA estrutural — sapata, pilar, viga e laje",
                   "EST-02", "Estrutural",
                   "ABNT NBR 6492, NBR 6118, NBR 6120, NBR 8681, NBR 6122",
                   notas, guids).replace("{corpo}", corpo)


def pranchas_sistemas(modelo):
    return {"HID-02-hidraulico-dimensionado.svg": _hidraulico_dim(modelo),
            "ELE-02-eletrico-dimensionado.svg": _eletrico_dim(modelo),
            "EST-02-corte-estrutural.svg": _corte_estrutural(modelo)}


def memoria_markdown(modelo):
    mem = sistemas.memoria(modelo)
    linhas = [
        "# Memoria de sistemas — hidraulico e eletrico (rodada 34)",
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
    linhas += ["", "Ausencias declaradas (campo do RT/fabricante):"]
    linhas += [f"- {a}" for a in mem["ausencias_declaradas"]]
    linhas += ["", "Veredito: " + mem["veredito"] + ".",
               "", "Selo: " + SELO + ".", ""]
    return "\n".join(linhas)


def gerar(modelo=None, destino=None):
    modelo = modelo or sistemas.modelo_caso_sistemas()
    destino = Path(destino or Path(__file__).parent)
    (destino / "pranchas").mkdir(exist_ok=True)
    arquivos = []
    for nome, svg in pranchas_sistemas(modelo).items():
        (destino / "pranchas" / nome).write_text(svg, encoding="utf-8")
        arquivos.append(f"pranchas/{nome}")
    (destino / "memoria-sistemas.md").write_text(
        memoria_markdown(modelo), encoding="utf-8")
    (destino / "memoria-sistemas.json").write_text(
        json.dumps(sistemas.memoria(modelo), ensure_ascii=False, indent=1),
        encoding="utf-8")
    arquivos += ["memoria-sistemas.md", "memoria-sistemas.json"]
    return {"arquivos": arquivos, "selo": SELO}


if __name__ == "__main__":
    print(gerar())
