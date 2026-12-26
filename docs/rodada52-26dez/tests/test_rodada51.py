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

import ci_preparo as ci  # noqa: E402
import onboarding as onb  # noqa: E402
import pacote_pdf as pp  # noqa: E402
import pranchas_rodada51 as p51  # noqa: E402


class TestRodada51(unittest.TestCase):
    def setUp(self):
        self.m = onb.modelo_caso_onboarding()

    def test_abas_grupos(self):
        self.assertEqual(len(onb.ABAS_R51), 35)
        self.assertEqual(len(onb.GRUPOS_R51), 6)
        projeto = [m for g, _r, m in onb.GRUPOS_R51
                   if g == "projeto"][0]
        self.assertIn("primeiro-projeto", projeto)
        self.assertEqual(max(len(m) for _g, _r, m
                             in onb.GRUPOS_R51), 11)

    def test_intake_exemplo_valido(self):
        r = onb.validar_intake(onb.INTAKE_EXEMPLO)
        self.assertEqual(r["area_m2"], 200.0)
        self.assertEqual(r["estado"], "anteprojeto")

    def test_recusa_sem_clamp_multifamiliar_10x20(self):
        dados = {**onb.INTAKE_EXEMPLO, "uso": "multifamiliar"}
        with self.assertRaisesRegex(ValueError, "sem clamp"):
            onb.validar_intake(dados)

    def test_recusa_campo_ausente_e_uso_fora(self):
        with self.assertRaisesRegex(ValueError, "ausentes"):
            onb.validar_intake({"nome_projeto": "x"})
        dados = {**onb.INTAKE_EXEMPLO, "uso": "shopping"}
        with self.assertRaisesRegex(ValueError, "fora da regua"):
            onb.validar_intake(dados)

    def test_multifamiliar_cabe_12x25(self):
        dados = {**onb.INTAKE_EXEMPLO, "uso": "multifamiliar",
                 "frente_m": 12, "profundidade_m": 25}
        self.assertEqual(onb.validar_intake(dados)["area_m2"],
                         300.0)

    def test_criar_projeto_um_comando(self):
        with tempfile.TemporaryDirectory() as td:
            r = onb.criar_projeto(onb.INTAKE_EXEMPLO,
                                  Path(td) / "proj")
            self.assertEqual(r["etapas"], 5)
            projeto = json.loads(
                (Path(td) / "proj" / "projeto.json")
                .read_text(encoding="utf-8"))
            self.assertEqual(projeto["rt_campos_declarados"],
                             "0/21")
            self.assertTrue(projeto["guids"])

    def test_cli_novo(self):
        with tempfile.TemporaryDirectory() as td:
            entrada = Path(td) / "intake.json"
            entrada.write_text(json.dumps(onb.INTAKE_EXEMPLO),
                               encoding="utf-8")
            r = subprocess.run(
                [sys.executable, str(BASE / "aurion.py"), "novo",
                 "--entrada", str(entrada), "--saida",
                 str(Path(td) / "p")], capture_output=True,
                text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("anteprojeto", r.stdout)

    def test_cli_novo_recusa(self):
        with tempfile.TemporaryDirectory() as td:
            entrada = Path(td) / "intake.json"
            entrada.write_text(json.dumps(
                {**onb.INTAKE_EXEMPLO, "uso": "hotelaria"}),
                encoding="utf-8")
            r = subprocess.run(
                [sys.executable, str(BASE / "aurion.py"), "novo",
                 "--entrada", str(entrada), "--saida",
                 str(Path(td) / "p")], capture_output=True,
                text=True)
            self.assertEqual(r.returncode, 2)
            self.assertIn("sem clamp", r.stdout)

    def test_indice_39_folhas_hash(self):
        conteudos = {a: (BASE / "pranchas" / a)
                     .read_text(encoding="utf-8")
                     for _c, _d, a, _p in onb.FOLHAS_R51}
        idx = onb.indice_r51(self.m, conteudos)
        self.assertEqual(idx["total"], 39)
        self.assertTrue(all(f["sha256"] for f in idx["folhas"]))
        self.assertEqual(idx["folhas"][-1]["pagina_pdf"], 40)

    def test_csv_indice(self):
        conteudos = {a: (BASE / "pranchas" / a)
                     .read_text(encoding="utf-8")
                     for _c, _d, a, _p in onb.FOLHAS_R51}
        linhas = list(csv.reader(io.StringIO(
            p51.indice_csv(self.m, conteudos))))
        self.assertEqual(len(linhas), 40)

    def test_pranchas_selo_campo_vazio(self):
        for svg in p51.pranchas_rodada51(self.m).values():
            ET.fromstring(svg)
            self.assertIn("Rev. R51", svg)
            self.assertIn("____", svg)

    def test_pdf_40_paginas(self):
        manifesto = json.loads(
            (BASE / "manifesto-pdf.json").read_text(
                encoding="utf-8"))
        # R52: pacote regenerado (41 folhas, 42 paginas)
        self.assertEqual(manifesto["paginas"], 42)
        self.assertEqual(manifesto["revisao"], "R52")
        self.assertTrue((BASE / "pacote-pranchas.pdf")
                        .read_bytes().startswith(b"%PDF"))

    def test_ci_proposta_sem_mascara_sem_deploy_auto(self):
        for a in ci.auditar_proposto():
            self.assertTrue(a["sem_mascara"], a)
            self.assertTrue(a["permissions_read"], a)
            self.assertFalse(a["deploy_automatico_main"], a)

    def test_ci_checklist_honesto(self):
        c = ci.checklist()
        self.assertEqual(c["check_runs_pr1"], 0)
        self.assertFalse(c["ci_afirmado"])
        self.assertFalse(c["merge_feito"])
        self.assertIn("Settings", c["passo_dono"])
        self.assertTrue(any("hf_deploy" in p
                            for p in c["ordem_merge"]))

    def test_matriz_e_guids(self):
        for par in onb.matriz_par_a_par(self.m):
            self.assertTrue(par["mesmo_modelo"])

    def test_resumo_ausencias_normas(self):
        r = onb.resumo(self.m)
        self.assertEqual(r["folhas"], 39)
        self.assertTrue(any("Actions" in a
                            for a in r["ausencias"]))
        self.assertTrue(any("LC 156" in n for n in r["normas"]))

    def test_viewport_primeiro_projeto(self):
        html = (BASE / "index.html").read_text(encoding="utf-8")
        self.assertIn('data-aba="primeiro-projeto"', html)
        self.assertIn("Primeiro projeto — começo guiado", html)
        self.assertIn("39 folhas", html)
        for bastidor in ("Colab", "Cartografia", "Instagram"):
            self.assertNotIn(bastidor, html)

    def test_proxy_render(self):
        r = onb.resumo(self.m)
        self.assertEqual(r["triangulos_proxy"], pp.TRI_LEVE)
        self.assertGreater(r["triangulos_render"],
                           r["triangulos_proxy"])


if __name__ == "__main__":
    unittest.main()
