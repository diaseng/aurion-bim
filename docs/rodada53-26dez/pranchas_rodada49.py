#!/usr/bin/env python3
"""Pranchas ENT-01 e ENT-02 (SBOM/instalacao limpa + intake do
RT/pre-checagem do arquivo aberto) da rodada 49 + indice R49
das 35 folhas (CSV/JSON/MD), SBOM CycloneDX, formulario do RT
e manifesto de instalacao. Mesmo federado um GUID, A3
paisagem, 1:20 declarada, carimbo Rev. R49, selo anteprojeto,
assinatura RT/ART-RRT vazia. Licenca do produto, cobranca,
campos do RT e abertura em terceiro sem declaracao saem campo
vazio nomeado ausencia declarada. Pacote nao e executivo sem
RT assinando cada folha.
"""
from __future__ import annotations

import csv
import io
import json
from pathlib import Path

from comum import SELO
import entrega as en
import pranchas

AUS = en.AUS


def _base49(*args):
    return pranchas._base(*args).replace("Rev. R33", "Rev. R49")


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
    return _base49(titulo, codigo, disciplina, normas, notas,
                   guids).replace("{corpo}", corpo)


def _ent01(modelo):
    mem = en.memoria(modelo)
    r = mem["entrega"]
    linhas = [
        f"versao: {r['versao']} · abas: {r['abas']} em "
        f"{len(r['grupos'])} grupos",
        f"SBOM CycloneDX: {r['sbom_componentes']} componentes "
        "com SHA-256",
        "dependencias externas: 0 (biblioteca padrao apenas)",
        f"scanner de segredos: {r['segredos_achados']} achados",
        "instalacao: python3 aurion.py demo --saida &lt;pasta&gt;",
        "sem rede, sem dependencia externa, copia isolada",
        "licenca do produto: ____ (decisao do dono)",
        "instalador assinado/cobranca: ____ (dono)",
    ]
    return _folha(
        "SBOM e instalacao limpa", "ENT-01", "Entrega",
        "CycloneDX, ABNT NBR 6492", linhas,
        ["indice R49: 35 folhas · ENT-02 intake/arquivo aberto",
         "anteprojeto: executivo so com RT + ART/RRT"],
        ["SBOM gerado da varredura real de imports;",
         "externo seria achado nomeado, nunca escondido.",
         "Licenca e cobranca: ausencia declarada (dono).",
         "Veredito e do RT; software e ferramenta."],
        dict(mem["guids"]))


def _ent02(modelo):
    mem = en.memoria(modelo)
    r = mem["entrega"]
    linhas = [
        f"formulario do RT: {r['campos_rt_total']} campos "
        "nomeados um a um",
        f"declarados de verdade: {r['campos_rt_declarados']}/"
        f"{r['campos_rt_total']} (intake pronto)",
        "obrigatorio: nome, registro, ART/RRT e fonte",
        "campo desconhecido ou sem fonte: recusa sem clamp",
        f"arquivo aberto: {r['ifc_entidades']} entidades, "
        f"pre-checagem {r['ifc_precheque']}",
        "referencia pendente/GlobalId duplicado: detectado",
        "abertura em terceiro: ____ (ausencia declarada)",
        "certificado: false · assinatura RT: ____",
    ]
    return _folha(
        "Intake do RT — arquivo aberto", "ENT-02", "Entrega",
        "buildingSMART IFC4, ABNT NBR 6492", linhas,
        ["indice R49: 35 folhas · pre-checagem nao certifica",
         "anteprojeto: executivo so com RT + ART/RRT"],
        ["Declarar nao e aprovar: veredito e do RT",
         "assinando cada folha com ART/RRT.",
         "Exemplo ficticio nao aplicado ao modelo.",
         "Terceiro segue ausencia declarada nomeada."],
        dict(mem["guids"]))


def pranchas_rodada49(modelo):
    return {
        "ENT-01-sbom-instalacao.svg": _ent01(modelo),
        "ENT-02-intake-rt-ifc.svg": _ent02(modelo),
    }


def indice_csv(modelo, conteudos):
    idx = en.indice_r49(modelo, conteudos)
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
    mem = en.memoria(modelo)
    idx = en.indice_r49(modelo, conteudos)
    r = mem["entrega"]
    linhas = ["# Memoria entrega comercial (rodada 49)", "",
              mem["projeto_tipo"] + ".", "",
              f"SBOM CycloneDX com {r['sbom_componentes']} "
              "componentes e SHA-256 por arquivo; dependencias "
              "externas: 0 (biblioteca padrao apenas); scanner "
              f"de segredos: {r['segredos_achados']} achados. "
              "Instalacao limpa de um comando "
              "(`python3 aurion.py demo --saida &lt;pasta&gt;`), sem "
              "rede, provada em copia isolada.", "",
              f"Intake do RT: {r['campos_rt_total']} campos "
              "nomeados, "
              f"{r['campos_rt_declarados']} declarados de "
              "verdade; declarar exige nome, registro, ART/RRT "
              "e fonte, e nao aprova nada — veredito e do RT "
              "assinando cada folha. Arquivo aberto: "
              f"{r['ifc_entidades']} entidades, pre-checagem "
              f"{r['ifc_precheque']}; abertura em terceiro "
              "segue ausencia declarada, certificado false.",
              "",
              f"Indice R49: {idx['total_folhas']} folhas, "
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
               "Ausencias declaradas (campo do dono/RT/terceiro):"]
    linhas += [f"- {a}" for a in mem["ausencias_declaradas"]]
    linhas += ["", "Veredito: " + mem["veredito"] + ".", "",
               "Selo: " + SELO + ".", ""]
    return "\n".join(linhas)


def gerar(modelo=None, destino=None):
    modelo = modelo or en.modelo_caso_entrega()
    destino = Path(destino or Path(__file__).parent)
    (destino / "pranchas").mkdir(exist_ok=True)
    novas = pranchas_rodada49(modelo)
    arquivos = []
    for nome, svg in novas.items():
        (destino / "pranchas" / nome).write_text(svg,
                                                 encoding="utf-8")
        arquivos.append(f"pranchas/{nome}")
    conteudos = dict(novas)
    for _codigo, _disc, arquivo, _pend in en.FOLHAS_R49:
        caminho = destino / "pranchas" / arquivo
        if arquivo not in conteudos and caminho.exists():
            conteudos[arquivo] = caminho.read_text(
                encoding="utf-8")
    (destino / "indice-entrega.csv").write_text(
        indice_csv(modelo, conteudos), encoding="utf-8")
    (destino / "memoria-entrega.md").write_text(
        memoria_markdown(modelo, conteudos), encoding="utf-8")
    (destino / "memoria-entrega.json").write_text(
        json.dumps({"entrega": en.memoria(modelo),
                    "indice_r49": en.indice_r49(modelo,
                                                conteudos)},
                   ensure_ascii=False, indent=1),
        encoding="utf-8")
    (destino / "sbom.cdx.json").write_text(
        json.dumps(en.sbom(destino), ensure_ascii=False,
                   indent=1), encoding="utf-8")
    (destino / "rt-formulario.json").write_text(
        json.dumps(en.formulario_rt(modelo),
                   ensure_ascii=False, indent=1),
        encoding="utf-8")
    (destino / "manifesto-instalacao.json").write_text(
        json.dumps(en.manifesto_instalacao(destino),
                   ensure_ascii=False, indent=1),
        encoding="utf-8")
    arquivos += ["indice-entrega.csv", "memoria-entrega.md",
                 "memoria-entrega.json", "sbom.cdx.json",
                 "rt-formulario.json",
                 "manifesto-instalacao.json"]
    return {"arquivos": arquivos, "selo": SELO}


if __name__ == "__main__":
    print(gerar())
