#!/usr/bin/env python3
"""CLI do Aurion BIM (rodada 49): instalacao limpa de um comando.

    python3 aurion.py demo --saida <pasta>
    python3 aurion.py diagnostico
    python3 aurion.py sbom
    python3 aurion.py rt-validar <declaracao.json>
    python3 aurion.py pdf --saida <arquivo.pdf>
    python3 aurion.py novo --entrada <intake.json> --saida <pasta>
    python3 aurion.py ifc-ensaio <arquivo.ifc>
    python3 aurion.py ifc-solidos --saida <arquivo.ifc>

Sem rede e sem dependencia externa (biblioteca padrao apenas).
A demo gera, na pasta de saida, a viewport do projeto ficticio
10x20, o arquivo aberto, o indice das folhas, o SBOM e o
formulario do RT — tudo anteprojeto, selo RT vazio; executivo
so com RT habilitado + ART/RRT. Software e ferramenta, o
veredito e do profissional habilitado.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import entrega as en  # noqa: E402
import pacote_pdf as pp  # noqa: E402
import ifc_viewer as iv  # noqa: E402
import onboarding as onb  # noqa: E402
import ensaio_ifc as ei  # noqa: E402
import ifc_solidos as gs  # noqa: E402


def _demo(saida):
    destino = Path(saida)
    destino.mkdir(parents=True, exist_ok=True)
    modelo = en.modelo_caso_entrega()
    import gerar_viewport
    (destino / "index.html").write_text(
        gerar_viewport.HTML, encoding="utf-8")
    (destino / "modelo-anteprojeto.ifc").write_text(
        iv.exportar_ifc(modelo), encoding="utf-8")
    (destino / "indice-entrega.json").write_text(json.dumps(
        en.indice_r49(modelo), ensure_ascii=False, indent=1),
        encoding="utf-8")
    (destino / "sbom.cdx.json").write_text(json.dumps(
        en.sbom(), ensure_ascii=False, indent=1),
        encoding="utf-8")
    (destino / "rt-formulario.json").write_text(json.dumps(
        en.formulario_rt(modelo), ensure_ascii=False, indent=1),
        encoding="utf-8")
    pdf, manifesto = pp.gerar_pdf(pp._svgs_do_indice())
    (destino / "pacote-pranchas.pdf").write_bytes(pdf)
    (destino / "manifesto-pdf.json").write_text(json.dumps(
        manifesto, ensure_ascii=False, indent=1),
        encoding="utf-8")
    arquivos = sorted(p.name for p in destino.iterdir())
    return {"demo": "gerada", "saida": str(destino),
            "arquivos": arquivos,
            "estado": "anteprojeto",
            "executivo": "bloqueado_sem_assinatura_rt_art_rrt",
            "selo": en.SELO}


def main(argv=None):
    parser = argparse.ArgumentParser(prog="aurion")
    sub = parser.add_subparsers(dest="comando", required=True)
    p_demo = sub.add_parser("demo")
    p_demo.add_argument("--saida", required=True)
    sub.add_parser("diagnostico")
    sub.add_parser("sbom")
    p_pdf = sub.add_parser("pdf")
    p_pdf.add_argument("--saida", required=True)
    p_novo = sub.add_parser("novo")
    p_novo.add_argument("--entrada", required=True)
    p_novo.add_argument("--saida", required=True)
    p_ens = sub.add_parser("ifc-ensaio")
    p_ens.add_argument("arquivo")
    p_geo = sub.add_parser("ifc-solidos")
    p_geo.add_argument("--saida", required=True)
    p_rt = sub.add_parser("rt-validar")
    p_rt.add_argument("arquivo")
    args = parser.parse_args(argv)
    try:
        if args.comando == "demo":
            resultado = _demo(args.saida)
        elif args.comando == "diagnostico":
            resultado = en.diagnostico()
        elif args.comando == "sbom":
            resultado = en.sbom()
        elif args.comando == "novo":
            dados = json.loads(
                Path(args.entrada).read_text(encoding="utf-8"))
            resultado = onb.criar_projeto(dados, args.saida)
        elif args.comando == "ifc-solidos":
            modelo = gs.modelo_caso_solidos()
            texto = gs.exportar_ifc_solidos(modelo)
            Path(args.saida).write_text(texto,
                                        encoding="utf-8")
            resultado = {"arquivo": args.saida,
                         **gs.ensaiar_solidos(modelo, texto)}
        elif args.comando == "ifc-ensaio":
            resultado = ei.ensaiar_arquivo(args.arquivo)
        elif args.comando == "pdf":
            pdf, manifesto = pp.gerar_pdf(pp._svgs_do_indice())
            Path(args.saida).write_bytes(pdf)
            resultado = {"pdf": args.saida, **manifesto}
        else:
            declaracao = json.loads(
                Path(args.arquivo).read_text(encoding="utf-8"))
            resultado = en.validar_declaracao_rt(
                en.modelo_caso_entrega(), declaracao)
    except (ValueError, OSError) as erro:
        print(json.dumps({"erro": str(erro)},
                         ensure_ascii=False))
        return 2
    print(json.dumps(resultado, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
