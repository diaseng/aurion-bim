import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

import ensaio_ifc as ei  # noqa: E402
import ifc_viewer as iv  # noqa: E402
import pranchas_rodada52 as p52  # noqa: E402


class TestRodada52(unittest.TestCase):
    def setUp(self):
        self.m = ei.modelo_caso_ensaio()
        self.e = ei.ensaiar_modelo(self.m)

    def test_abas_grupos(self):
        self.assertEqual(len(ei.ABAS_R52), 36)
        self.assertEqual(len(ei.GRUPOS_R52), 6)
        projeto = [m for g, _r, m in ei.GRUPOS_R52
                   if g == "projeto"][0]
        self.assertIn("ensaio-ifc", projeto)
        self.assertEqual(max(len(m) for _g, _r, m
                             in ei.GRUPOS_R52), 11)

    def test_criterios_estruturais_passam(self):
        estados = {c["criterio"]: c["estado"]
                   for c in self.e["criterios"]}
        for nome in ("moldura_step_e_esquema_ifc4",
                     "referencias_resolvem", "globalid_unico",
                     "arvore_espacial", "contencao_espacial",
                     "unidades_si",
                     "conjuntos_de_propriedades"):
            self.assertEqual(estados[nome], "passa", nome)

    def test_falha_geometrica_nomeada_com_numero(self):
        estados = {c["criterio"]: c for c in self.e["criterios"]}
        geo = estados["representacao_geometrica"]
        self.assertEqual(geo["estado"], "falha_nomeada")
        self.assertIn("0 representacoes", geo["evidencia"])
        self.assertTrue(geo["falta"])
        tipos = estados["tipos_de_elemento"]
        self.assertEqual(tipos["estado"], "falha_nomeada")
        self.assertEqual(self.e["proxies"], 70)
        self.assertEqual(self.e["elementos"], 71)
        self.assertFalse(self.e["pronto_para_terceiro"])
        self.assertEqual(self.e["criterios_passam"], "7/10")

    def test_abertura_terceiro_ausencia_e_registro_vazio(self):
        estados = {c["criterio"]: c["estado"]
                   for c in self.e["criterios"]}
        self.assertEqual(
            estados["abertura_visualizador_terceiro"],
            "ausencia_declarada")
        reg = json.loads((BASE / "registro-abertura-ifc.json")
                         .read_text(encoding="utf-8"))
        self.assertEqual(reg["visualizador"], "")
        self.assertIn("ausencia_declarada", reg["estado"])
        self.assertFalse(self.e["certificado_buildingsmart"])

    def test_ensaio_arquivo_e_recusa_sem_clamp(self):
        with tempfile.TemporaryDirectory() as td:
            bom = Path(td) / "modelo.ifc"
            bom.write_text(iv.exportar_ifc(self.m),
                           encoding="utf-8")
            r = ei.ensaiar_arquivo(bom)
            self.assertEqual(r["criterios_passam"], "7/10")
            ruim = Path(td) / "ruim.ifc"
            ruim.write_text("nao e ifc", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "sem clamp"):
                ei.ensaiar_arquivo(ruim)

    def test_cli_ifc_ensaio(self):
        with tempfile.TemporaryDirectory() as td:
            bom = Path(td) / "modelo.ifc"
            bom.write_text(iv.exportar_ifc(self.m),
                           encoding="utf-8")
            r = subprocess.run(
                [sys.executable, str(BASE / "aurion.py"),
                 "ifc-ensaio", str(bom)], capture_output=True,
                text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("7/10", r.stdout)
            ruim = Path(td) / "ruim.ifc"
            ruim.write_text("x", encoding="utf-8")
            r = subprocess.run(
                [sys.executable, str(BASE / "aurion.py"),
                 "ifc-ensaio", str(ruim)], capture_output=True,
                text=True)
            self.assertEqual(r.returncode, 2)
            self.assertIn("sem clamp", r.stdout)

    def test_indice_41_folhas_hash(self):
        conteudos = {a: (BASE / "pranchas" / a)
                     .read_text(encoding="utf-8")
                     for _c, _d, a, _p in ei.FOLHAS_R52}
        idx = ei.indice_r52(self.m, conteudos)
        self.assertEqual(idx["total"], 41)
        self.assertTrue(all(f["sha256"] for f in idx["folhas"]))
        self.assertEqual(idx["folhas"][-1]["pagina_pdf"], 42)

    def test_csv_indice(self):
        conteudos = {a: (BASE / "pranchas" / a)
                     .read_text(encoding="utf-8")
                     for _c, _d, a, _p in ei.FOLHAS_R52}
        linhas = list(csv.reader(io.StringIO(
            p52.indice_csv(self.m, conteudos))))
        self.assertEqual(len(linhas), 42)

    def test_pranchas_selo_campo_vazio(self):
        for svg in p52.pranchas_rodada52(self.m).values():
            ET.fromstring(svg)
            self.assertIn("Rev. R52", svg)
            self.assertIn("____", svg)

    def test_pdf_42_paginas(self):
        manifesto = json.loads(
            (BASE / "manifesto-pdf.json").read_text(
                encoding="utf-8"))
        self.assertEqual(manifesto["paginas"], 44)
        self.assertEqual(manifesto["revisao"], "R53")
        self.assertTrue((BASE / "pacote-pranchas.pdf")
                        .read_bytes().startswith(b"%PDF"))

    def test_matriz_e_guids(self):
        for par in ei.matriz_par_a_par(self.m):
            self.assertTrue(par["mesmo_modelo"])

    def test_resumo_ausencias_normas(self):
        r = ei.resumo(self.m)
        self.assertEqual(r["folhas"], 41)
        self.assertTrue(any("Actions" in a
                            for a in r["ausencias"]))
        self.assertTrue(any("hf_deploy" in a
                            for a in r["ausencias"]))
        self.assertTrue(any("IFC4" in n for n in r["normas"]))

    def test_viewport_ensaio_ifc(self):
        html = (BASE / "index.html").read_text(encoding="utf-8")
        self.assertIn('data-aba="ensaio-ifc"', html)
        self.assertIn("Ensaio IFC — prontidão", html)
        self.assertIn("41 folhas", html)
        for bastidor in ("Colab", "Cartografia", "Instagram"):
            self.assertNotIn(bastidor, html)

    def test_proxy_render(self):
        r = ei.resumo(self.m)
        self.assertGreater(r["triangulos_render"],
                           r["triangulos_proxy"])


if __name__ == "__main__":
    unittest.main()
