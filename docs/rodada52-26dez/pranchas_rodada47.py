#!/usr/bin/env python3
"""Pranchas IFC-01 e IFC-02 (exportacao IFC4 + viewer proprio)
da rodada 47 + indice R47 das 31 folhas (CSV/JSON/MD) e o
arquivo modelo-anteprojeto.ifc. Mesmo federado um GUID, A3
paisagem, 1:20 declarada, carimbo Rev. R47, selo anteprojeto,
assinatura RT/ART-RRT vazia. Viewer de terceiro e espessura da
parede sem declaracao saem campo vazio nomeado ausencia
declarada. Norma ISO/ABNT citada por numero e assunto. Pacote
nao e executivo sem RT assinando cada folha.
"""
from __future__ import annotations

import csv
import io
import json
from pathlib import Path

from comum import SELO
import ifc_viewer as iv
import pranchas

AUS = iv.AUS


def _base47(*args):
    return pranchas._base(*args).replace("Rev. R33", "Rev. R47")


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
    return _base47(titulo, codigo, disciplina, normas, notas,
                   guids).replace("{corpo}", corpo)


def _ifc01(modelo):
    mem = iv.memoria(modelo)
    rt = mem["round_trip"]
    linhas = [
        "arquivo: modelo-anteprojeto.ifc (IFC4, STEP texto)",
        f"entidades: {rt['total_entidades']} · elementos: "
        f"{rt['paredes_ifc']} parede + {rt['proxies_ifc']} "
        "instancias",
        f"GUIDs do modelo no arquivo: "
        f"{rt['guids_no_ifc_do_modelo']}/{rt['guids_modelo']} "
        "(round-trip)",
        f"pavimentos: {rt['pavimentos_ifc']} (terreo 0,00 · "
        "cobertura 2,80 m)",
        f"SHA-256 arquivo: {rt['sha256_arquivo'][:24]}...",
        "validacao estrutural propria: ids, referencias,",
        "GlobalId unico, esquema IFC4 (sem certificacao)",
        "viewer de terceiro: ____ (ausencia declarada)",
        "espessura da parede: ____ (RT; sem solido inventado)",
    ]
    return _folha(
        "Exportacao IFC4 — validacao", "IFC-01",
        "Interoperabilidade",
        "ISO 16739-1 IFC4, ISO 10303-21, ABNT NBR 6492",
        linhas,
        ["indice R47: 31 folhas · IFC-02 viewer/arvore",
         "anteprojeto: executivo so com RT + ART/RRT"],
        ["Mesmo GUID do modelo vira GlobalId no arquivo;",
         "parser independente le de volta e recusa",
         "truncado, esquema errado e referencia quebrada.",
         "Abertura em viewer externo: ausencia declarada."],
        dict(mem["guids"]))


def _ifc02(modelo):
    mem = iv.memoria(modelo)
    v = mem["viewer"]
    p = v["parede"]
    linhas = [
        "arvore: projeto > terreno 10x20 > edificio >",
        "pavimentos terreo/cobertura (cotas do modelo)",
        f"elementos lidos do arquivo: {v['elementos']} "
        f"de {v['total_entidades']} entidades",
        f"parede {p['nome']}: {p['comprimento_m']:.2f} m x "
        f"{p['altura_m']:.2f} m = {p['area_m2']:.2f} m2",
        "espessura/solido: ____ (campo do RT)",
        "colocacao das instancias: ____ (projeto/RT)",
        "viewer proprio le o arquivo exportado;",
        "viewer de terceiro: ____ (ausencia declarada)",
        "campos do RT: 0/21 declarados (consolidado R45)",
    ]
    return _folha(
        "Viewer proprio — arvore espacial", "IFC-02",
        "Interoperabilidade",
        "ISO 16739-1 IFC4, ABNT NBR 6492", linhas,
        [f"indice R47: 31 folhas · elementos {v['elementos']}",
         "anteprojeto: executivo so com RT + ART/RRT"],
        ["Viewer le o mesmo arquivo IFC4 exportado,",
         "sem posicao presumida de instancia.",
         "Terceiro nao registrado nao e afirmado.",
         "Executivo so com RT/ART-RRT assinando a folha."],
        dict(mem["guids"]))


def pranchas_rodada47(modelo):
    return {
        "IFC-01-exportacao-validacao.svg": _ifc01(modelo),
        "IFC-02-viewer-arvore-espacial.svg": _ifc02(modelo),
    }


def indice_csv(modelo, conteudos):
    idx = iv.indice_r47(modelo, conteudos)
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
    mem = iv.memoria(modelo)
    idx = iv.indice_r47(modelo, conteudos)
    rt, v = mem["round_trip"], mem["viewer"]
    linhas = ["# Memoria IFC4 + viewer proprio (rodada 47)", "",
              mem["projeto_tipo"] + ".", "",
              f"Arquivo `modelo-anteprojeto.ifc`: "
              f"{rt['total_entidades']} entidades, "
              f"{rt['paredes_ifc']} parede + "
              f"{rt['proxies_ifc']} instancias, "
              f"{rt['pavimentos_ifc']} pavimentos; GUIDs do "
              f"modelo no arquivo "
              f"{rt['guids_no_ifc_do_modelo']}/"
              f"{rt['guids_modelo']} (round-trip pelo "
              f"GlobalId); SHA-256 {rt['sha256_arquivo']}.", "",
              f"Viewer proprio: arvore "
              f"{' > '.join(v['arvore'])}; parede "
              f"{v['parede']['comprimento_m']} m x "
              f"{v['parede']['altura_m']} m = "
              f"{v['parede']['area_m2']} m2; espessura e "
              "solido: ausencia declarada (campo do RT); "
              "viewer de terceiro: ausencia declarada.", "",
              f"Indice R47: {idx['total_folhas']} folhas, "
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
    modelo = modelo or iv.modelo_caso_ifc()
    destino = Path(destino or Path(__file__).parent)
    (destino / "pranchas").mkdir(exist_ok=True)
    novas = pranchas_rodada47(modelo)
    arquivos = []
    for nome, svg in novas.items():
        (destino / "pranchas" / nome).write_text(svg,
                                                 encoding="utf-8")
        arquivos.append(f"pranchas/{nome}")
    (destino / "modelo-anteprojeto.ifc").write_text(
        iv.exportar_ifc(modelo), encoding="utf-8")
    arquivos.append("modelo-anteprojeto.ifc")
    conteudos = dict(novas)
    for _codigo, _disc, arquivo, _pend in iv.FOLHAS_R47:
        caminho = destino / "pranchas" / arquivo
        if arquivo not in conteudos and caminho.exists():
            conteudos[arquivo] = caminho.read_text(
                encoding="utf-8")
    (destino / "indice-ifc-viewer.csv").write_text(
        indice_csv(modelo, conteudos), encoding="utf-8")
    (destino / "memoria-ifc-viewer.md").write_text(
        memoria_markdown(modelo, conteudos), encoding="utf-8")
    (destino / "memoria-ifc-viewer.json").write_text(
        json.dumps({"ifc_viewer": iv.memoria(modelo),
                    "indice_r47": iv.indice_r47(modelo,
                                                conteudos)},
                   ensure_ascii=False, indent=1),
        encoding="utf-8")
    arquivos += ["indice-ifc-viewer.csv",
                 "memoria-ifc-viewer.md",
                 "memoria-ifc-viewer.json"]
    return {"arquivos": arquivos, "selo": SELO}


if __name__ == "__main__":
    print(gerar())
