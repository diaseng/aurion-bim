#!/usr/bin/env python3
"""Pranchas ARQ-01 (fachadas) e EST-09 (detalhes de dobra RT) da
rodada 41 + indice executivo-ready das 16 folhas (CSV/JSON/MD).
Mesmo federado um GUID, A3/1:20/carimbo Rev. R41, selo
anteprojeto, assinatura RT/ART-RRT vazia. Fachada deriva dos
niveis do modelo; abertura/revestimento e dobra/raio/gancho sem
declaracao do RT saem campo vazio nomeado ausencia declarada.
Exemplo ficticio nao entra na folha. Norma citada, tabela nao
embutida. Pacote nao e executivo sem RT assinando."""
from __future__ import annotations

import csv
import io
import json
from pathlib import Path

from comum import SELO
import pranchas
import pranchas_executivas as pe

AUS = pe.AUS


def _base41(*args):
    return pranchas._base(*args).replace("Rev. R33", "Rev. R41")


def _fachadas(modelo):
    mem = pe.memoria(modelo)
    f = mem["fachadas"]
    fr, la = f["frontal"], f["lateral"]
    # elevacao frontal esquematica 1:20: 3,60 m -> 180 mm de largura
    # no desenho-base; altura proporcional a cota do modelo.
    h = fr["altura_m"] * 50.0
    y0 = 190.0
    corpo = f'''
<rect x="70" y="{y0 - h:.0f}" width="180" height="{h:.0f}"
 fill="#f7f8f9" stroke="#23282e" stroke-width="0.9"/>
<line x1="62" y1="{y0 - h:.0f}" x2="258" y2="{y0 - h:.0f}"
 stroke="#b45309" stroke-width="1.6"/>
<line x1="62" y1="{y0:.0f}" x2="258" y2="{y0:.0f}"
 stroke="#46525f" stroke-width="0.8"/>
<rect x="96" y="{y0 - h + 34:.0f}" width="52" height="52" fill="none"
 stroke="#7c8794" stroke-width="0.6" stroke-dasharray="3 2"/>
<rect x="196" y="{y0 - 104:.0f}" width="34" height="104" fill="none"
 stroke="#7c8794" stroke-width="0.6" stroke-dasharray="3 2"/>
<text x="70" y="{y0 - h - 8:.0f}" class="rot">Fachada frontal — derivada dos niveis do modelo</text>
<text x="70" y="{y0 + 14:.0f}" class="nota">frontal {fr["largura_m"]:.2f} x {fr["altura_m"]:.2f} m · area {fr["area_m2"]:.2f} m2 · lateral {la["largura_m"]:.2f} x {la["altura_m"]:.2f} m · area {la["area_m2"]:.2f} m2</text>
<text x="70" y="{y0 + 24:.0f}" class="nota">cotas: terreo {f["cota_base_m"]:.2f} / cobertura {f["cota_topo_m"]:.2f} · mover nivel propaga, mesmo GUID {f["guid_parede"][:8]}…</text>
<text x="96" y="{y0 - h + 28:.0f}" class="nota">abertura: ausencia declarada (RT)</text>
<text x="70" y="{y0 + 34:.0f}" class="nota">revestimento/soleira/esquadria real: ausencia declarada (projeto/RT)</text>
<text x="70" y="{y0 + 44:.0f}" class="nota">preco: ausencia declarada</text>'''
    notas = [
        "Elevacao derivada da parede ancorada nos niveis;",
        "abertura, revestimento e soleira so com projeto/RT",
        "com fonte. Sem declaracao: ausencia declarada,",
        "tracejado. Executivo so com RT/ART-RRT assinando.",
    ]
    guids = {k: mem["guids"][k] for k in (
        "parede-cozinha", "janela-cozinha", "porta-cozinha",
        "pranchas-executivas-rt")}
    return _base41("Fachadas — derivadas do modelo federado",
                   "ARQ-01", "Arquitetura",
                   "ABNT NBR 6492, NBR 15575 (conforme aplicavel)",
                   notas, guids).replace("{corpo}", corpo)


def _dobra(modelo):
    mem = pe.memoria(modelo)
    linhas = []
    for elemento in ("escada", "rampa", "fundacao"):
        d = mem["detalhes_dobra"][elemento]
        if d["estado"] == AUS:
            linhas.append(
                f"{d['posicao']} {elemento}: dobra ____ · angulo "
                "____ graus · raio ____ mm · gancho ____ m (RT)")
        else:
            linhas.append(
                f"{d['posicao']} {elemento}: {d['tipo_dobra']} · "
                f"{d['angulo_graus']:.0f} graus · raio "
                f"{d['raio_interno_mm']:.0f} mm · desenvolvido "
                f"{d['comprimento_desenvolvido_m']:.2f} m "
                "(soma declarada, sem veredito)")
    textos = "".join(
        f'<text x="70" y="{92 + i * 14}" class="nota">{t}</text>'
        for i, t in enumerate(linhas))
    corpo = f'''
<rect x="62" y="62" width="212" height="118" fill="#f7f8f9"
 stroke="#46525f" stroke-width="0.6"/>
<text x="70" y="72" class="rot">Detalhes de dobra — so com declaracao do RT</text>
{textos}
<path d="M84 150h64v18" fill="none" stroke="#1f5fa6" stroke-width="1.6"/>
<text x="156" y="156" class="nota">esquema sem escala: reto + dobra + gancho declarados</text>
<text x="70" y="186" class="nota">declarado: {"sim" if mem["declarado"] else "nenhum"} · ausencia declarada: {"nenhum" if mem["declarado"] else "dobra/raio/gancho"}</text>
<text x="70" y="196" class="nota">ancoragem/emenda/estribo: ausencia declarada (RT) · preco: ausencia declarada</text>'''
    notas = [
        "Dobra, angulo, raio e gancho so com declaracao do",
        "RT com fonte, posicao a posicao. Desenvolvido e a",
        "soma do declarado, sem formula normativa nem",
        "veredito. Executivo so com RT/ART-RRT assinando.",
    ]
    guids = {k: mem["guids"][k] for k in (
        "armadura-detalhamento-rt", "fundacao-solo-rt",
        "pranchas-executivas-rt")}
    return _base41("Detalhes de dobra — RT declarado",
                   "EST-09", "Estrutural",
                   "ABNT NBR 6492, NBR 6118, NBR 7480, NBR 6122",
                   notas, guids).replace("{corpo}", corpo)


def pranchas_rodada41(modelo):
    return {"ARQ-01-fachadas.svg": _fachadas(modelo),
            "EST-09-detalhes-dobra-rt.svg": _dobra(modelo)}


def indice_csv(modelo, conteudos):
    idx = pe.indice(modelo, conteudos)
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
    mem = pe.memoria(modelo)
    ex = pe.memoria_exemplo_ficticio(modelo)
    idx = pe.indice(modelo, conteudos)
    f = mem["fachadas"]
    linhas = ["# Memoria pranchas executivas-ready (rodada 41)", "",
              mem["projeto_tipo"] + ".", "",
              f"Fachada frontal {f['frontal']['largura_m']:.2f} x "
              f"{f['frontal']['altura_m']:.2f} m "
              f"({f['frontal']['area_m2']:.2f} m2), lateral "
              f"{f['lateral']['largura_m']:.2f} x "
              f"{f['lateral']['altura_m']:.2f} m "
              f"({f['lateral']['area_m2']:.2f} m2), derivadas "
              "dos niveis do mesmo modelo.", "",
              "Declaracao de dobra do RT: "
              + ("registrada" if mem["declarado"]
                 else "nenhuma — ausencia declarada") + ".", "",
              f"Indice: {idx['total_folhas']} folhas, todas "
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
    modelo = modelo or pe.modelo_caso_executivas()
    destino = Path(destino or Path(__file__).parent)
    (destino / "pranchas").mkdir(exist_ok=True)
    novas = pranchas_rodada41(modelo)
    arquivos = []
    for nome, svg in novas.items():
        (destino / "pranchas" / nome).write_text(svg,
                                                 encoding="utf-8")
        arquivos.append(f"pranchas/{nome}")
    # hash de todas as folhas do pacote (anteriores lidas do disco)
    conteudos = dict(novas)
    for _codigo, _disc, arquivo, _pend in pe.FOLHAS:
        caminho = destino / "pranchas" / arquivo
        if arquivo not in conteudos and caminho.exists():
            conteudos[arquivo] = caminho.read_text(encoding="utf-8")
    (destino / "indice-pranchas-executivas.csv").write_text(
        indice_csv(modelo, conteudos), encoding="utf-8")
    (destino / "memoria-pranchas-executivas.md").write_text(
        memoria_markdown(modelo, conteudos), encoding="utf-8")
    (destino / "memoria-pranchas-executivas.json").write_text(
        json.dumps({"pranchas_executivas": pe.memoria(modelo),
                    "indice": pe.indice(modelo, conteudos),
                    "exemplo_ficticio":
                        pe.memoria_exemplo_ficticio(modelo)},
                   ensure_ascii=False, indent=1), encoding="utf-8")
    arquivos += ["indice-pranchas-executivas.csv",
                 "memoria-pranchas-executivas.md",
                 "memoria-pranchas-executivas.json"]
    return {"arquivos": arquivos, "selo": SELO}


if __name__ == "__main__":
    print(gerar())
