#!/usr/bin/env python3
"""Prancha EST-08 (fundacao/solo com RT declarado) da rodada 40.
Mesmo federado um GUID, A3/1:20/carimbo Rev. R40, selo
anteprojeto, assinatura RT/ART-RRT vazia. Sem declaracao do RT,
tipo/dimensao/tensao admissivel saem campo vazio nomeado
ausencia declarada; com declaracao, a folha mostra demanda,
dimensoes declaradas, pressao de contato e razao q/q_adm sem
veredito. Exemplo ficticio nao entra na folha. Norma citada,
tabela nao embutida."""
from __future__ import annotations

import json
from pathlib import Path

from comum import SELO
import fundacao_solo as fs
import pranchas

AUS = fs.AUS


def _base40(*args):
    return pranchas._base(*args).replace("Rev. R33", "Rev. R40")


def _fundacao_solo(modelo):
    mem = fs.memoria(modelo)
    r = mem["resultado"]
    dem = r["demanda"]
    if r["estado"] == AUS:
        linhas = [
            f"N total {dem['reacao_total_kn']:.2f} kN · tipo ____ (RT)",
            "sapata ____ x ____ m · altura ____ m · "
            "assentamento ____ m (RT)",
            "tensao admissivel do solo ____ kPa · sondagem ____ (RT)",
            "pressao de contato/razao q/q_adm: ausencia declarada",
            "volume concreto/escavacao: ausencia declarada",
        ]
    else:
        linhas = [
            f"N total {dem['reacao_total_kn']:.2f} kN · "
            f"{r['tipo_declarado']}",
            f"sapata {r['largura_declarada_m']:.2f} x "
            f"{r['comprimento_declarado_m']:.2f} m · altura "
            f"{r['altura_declarada_m']:.2f} m · assentamento "
            f"{r['profundidade_declarada_m']:.2f} m",
            f"tensao admissivel declarada "
            f"{r['tensao_admissivel_declarada_kpa']:.1f} kPa · "
            f"fonte: {r['fonte']}",
            f"A {r['area_contato_m2']:.2f} m2 · q "
            f"{r['pressao_contato_kpa']:.2f} kPa · razao q/q_adm "
            f"{r['razao_q_qadm']:.3f} (sem veredito)",
            f"concreto {r['volume_concreto_m3']:.3f} m3 · "
            f"escavacao {r['volume_escavacao_m3']:.3f} m3 · "
            f"{r['estado']}",
        ]
    textos = "".join(
        f'<text x="70" y="{88 + i * 14}" class="nota">{t}</text>'
        for i, t in enumerate(linhas))
    corpo = f'''
<rect x="62" y="62" width="212" height="118" fill="#f7f8f9"
 stroke="#46525f" stroke-width="0.6"/>
<text x="70" y="72" class="rot">Fundacao/solo — demanda do modelo, solo do RT</text>
{textos}
<text x="70" y="162" class="nota">preco: ausencia declarada · GUID {r["guid"][:8]}…</text>
<text x="70" y="172" class="nota">declarado: {"sim" if mem["declarado"] else "nenhum"} · ausencia declarada: {"nenhum" if mem["declarado"] else "fundacao/solo"}</text>
<text x="70" y="182" class="nota">capacidade/recalque/puncao/armadura da sapata: ausencia declarada (RT)</text>
<text x="70" y="192" class="nota">sondagem/nivel d'agua: campo do RT, nao presumido sem declaracao</text>'''
    notas = [
        "Demanda das rodadas 37-39 no mesmo modelo; tipo,",
        "dimensoes, profundidade e tensao admissivel so com",
        "declaracao do RT/geotecnia com fonte nomeada. Sem",
        "declaracao: ausencia declarada, campo vazio. Sem",
        "veredito do software; executivo so com RT/ART-RRT.",
    ]
    guids = {k: mem["guids"][k] for k in (
        "sapata-cozinha", "armadura-detalhamento-rt",
        "fundacao-solo-rt")}
    return _base40("Fundacao e solo — RT declarado",
                   "EST-08", "Estrutural",
                   "ABNT NBR 6492, NBR 6122 (fundacoes), "
                   "NBR 6484 (sondagem), NBR 6118, NBR 6120/8681",
                   notas, guids).replace("{corpo}", corpo)


def pranchas_rodada40(modelo):
    return {"EST-08-fundacao-solo-rt-declarado.svg":
            _fundacao_solo(modelo)}


def memoria_markdown(modelo):
    mem = fs.memoria(modelo)
    ex = fs.memoria_exemplo_ficticio(modelo)
    linhas = ["# Memoria fundacao e solo com RT declarado "
              "(rodada 40)", "",
              mem["projeto_tipo"] + ".", "",
              "Demanda: " + mem["demanda_fonte"] + ".", "",
              "Declaracao do RT: "
              + ("registrada" if mem["declarado"]
                 else "nenhuma — ausencia declarada") + ".", "",
              "Normas citadas: " + "; ".join(mem["normas_citadas"])
              + ".", "",
              "## Exemplo ficticio (so aritmetica, nao aplicado)",
              "", ex["exemplo"] + ".", "",
              "| Passo | Formula | Substituicao | Valor |",
              "|---|---|---|---|"]
    for p in ex["passos"]:
        linhas.append(f"| {p['passo']} | {p['formula']} | "
                      f"{p['substituicao']} | {p['valor']} "
                      f"{p['unidade']} |")
    linhas += ["", "Ausencias declaradas (campo do RT):"]
    linhas += [f"- {a}" for a in mem["ausencias_declaradas"]]
    linhas += ["", "Veredito: " + mem["veredito"] + ".", "",
               "Selo: " + SELO + ".", ""]
    return "\n".join(linhas)


def gerar(modelo=None, destino=None):
    modelo = modelo or fs.modelo_caso_fundacao_solo()
    destino = Path(destino or Path(__file__).parent)
    (destino / "pranchas").mkdir(exist_ok=True)
    arquivos = []
    for nome, svg in pranchas_rodada40(modelo).items():
        (destino / "pranchas" / nome).write_text(svg,
                                                 encoding="utf-8")
        arquivos.append(f"pranchas/{nome}")
    (destino / "memoria-fundacao-solo.md").write_text(
        memoria_markdown(modelo), encoding="utf-8")
    (destino / "memoria-fundacao-solo.json").write_text(
        json.dumps({"fundacao_solo": fs.memoria(modelo),
                    "exemplo_ficticio":
                        fs.memoria_exemplo_ficticio(modelo)},
                   ensure_ascii=False, indent=1), encoding="utf-8")
    arquivos += ["memoria-fundacao-solo.md",
                 "memoria-fundacao-solo.json"]
    return {"arquivos": arquivos, "selo": SELO}


if __name__ == "__main__":
    print(gerar())
