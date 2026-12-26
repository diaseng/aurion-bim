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

import ifc_solidos as gs  # noqa: E402
import ifc_viewer as iv  # noqa: E402
import pranchas_rodada53 as p53  # noqa: E402


class TestRodada53(unittest.TestCase):
    def setUp(self):
        self.m = gs.modelo_caso_solidos()
        self.e = gs.ensaiar_solidos(self.m)
        self.por_nome = {i["nome"]: i
                         for i in self.m.instancias.values()}

    def test_abas_grupos(self):
        self.assertEqual(len(gs.ABAS_R53), 37)
        self.assertEqual(len(gs.GRUPOS_R53), 6)
        projeto = [m for g, _r, m in gs.GRUPOS_R53
                   if g == "projeto"][0]
        self.assertIn("ifc-solidos", projeto)

    def test_solidos_e_tipos_com_numero(self):
        self.assertEqual(self.e["elementos"], 72)
        self.assertEqual(self.e["elementos_com_solido"], 12)
        self.assertEqual(self.e["solidos_extrudados"], 22)
        self.assertEqual(self.e["elementos_tipados"], 43)
        self.assertEqual(self.e["proxies"], 29)
        self.assertEqual(self.e["criterios_passam"], "9/10")
        self.assertFalse(self.e["pronto_para_terceiro"])
        self.assertFalse(self.e["certificado_buildingsmart"])
        estados = {c["criterio"]: c["estado"]
                   for c in self.e["criterios"]}
        self.assertEqual(estados["representacao_geometrica"],
                         "passa")
        self.assertEqual(estados["tipos_de_elemento"], "passa")
        self.assertEqual(
            estados["abertura_visualizador_terceiro"],
            "ausencia_declarada")

    def test_volume_confere_step_e_declarado(self):
        self.assertTrue(self.e["volume_confere"])
        self.assertAlmostEqual(self.e["volume_solidos_m3"],
                               26.54484, places=4)
        for nome, esperado in (
                ("baldrame-cozinha", 0.96),
                ("sapata-cozinha", 1.024),
                ("pilar-estrutura-cozinha", 0.448),
                ("viga-estrutura-cozinha", 0.576),
                ("piscina-quintal", 8.4),
                ("laje-cozinha", 1.0368)):
            g = gs.geometria(self.por_nome[nome], self.m)
            self.assertAlmostEqual(g["volume_solidos_m3"],
                                   esperado, places=4, msg=nome)

    def test_classes_tipadas(self):
        esperado = {
            "laje-cozinha": "IFCSLAB",
            "pilar-estrutura-cozinha": "IFCCOLUMN",
            "sapata-cozinha": "IFCFOOTING",
            "escada-interna-casa": "IFCSTAIR",
            "rampa-acesso-casa": "IFCRAMP",
            "telhado-cozinha": "IFCROOF",
            "porta-cozinha": "IFCDOOR",
            "janela-cozinha": "IFCWINDOW",
            "luminaria-cozinha": "IFCLIGHTFIXTURE",
            "tomada-cozinha": "IFCOUTLET",
            "caixa-dagua-cobertura": "IFCTANK",
            "painel-cobertura": "IFCSOLARDEVICE",
            "calculo-completo-rt": "IFCBUILDINGELEMENTPROXY",
        }
        for nome, classe in esperado.items():
            g = gs.geometria(self.por_nome[nome], self.m)
            self.assertEqual(g["classe_ifc"], classe, nome)

    def test_ausencia_sem_dimensao_presumida(self):
        parede = next(iter(self.m.paredes.values()))
        g = gs._geometria_parede(parede)
        self.assertEqual(g["solidos"], [])
        self.assertIn("espessura", g["ausencia"])
        for nome in ("vigotas-cozinha", "corrimao-escada-casa",
                     "calha-cozinha", "piso-cozinha",
                     "arvore-fundo"):
            g = gs.geometria(self.por_nome[nome], self.m)
            self.assertEqual(g["solidos"], [], nome)
            self.assertTrue(g["ausencia"], nome)
        with self.assertRaisesRegex(ValueError, "sem clamp"):
            gs._caixa(1.0, 0.0, 1.0)

    def test_escada_rampa_perfil(self):
        esc = gs.geometria(self.por_nome["escada-interna-casa"],
                           self.m)
        self.assertEqual(esc["solidos"][0]["tipo"], "perfil_xz")
        self.assertGreater(len(esc["solidos"][0]["pontos_m"]),
                           30)
        ram = gs.geometria(self.por_nome["rampa-acesso-casa"],
                           self.m)
        self.assertAlmostEqual(
            ram["volume_solidos_m3"], 3.132, places=3)

    def test_globalid_round_trip_todos(self):
        texto = gs.exportar_ifc_solidos(self.m)
        analise = iv.analisar_ifc(texto)
        self.assertEqual(
            analise["contagem"]["IFCEXTRUDEDAREASOLID"], 22)
        self.assertEqual(
            analise["contagem"]["IFCPROPERTYSET"], 72)
        with self.assertRaisesRegex(ValueError, "sem clamp"):
            gs.ensaiar_solidos(self.m, "nao e ifc")

    def test_cli_ifc_solidos(self):
        with tempfile.TemporaryDirectory() as td:
            saida = Path(td) / "modelo-solidos.ifc"
            r = subprocess.run(
                [sys.executable, str(BASE / "aurion.py"),
                 "ifc-solidos", "--saida", str(saida)],
                capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn('"9/10"', r.stdout)
            self.assertTrue(saida.read_text(
                encoding="utf-8").startswith("ISO-10303-21;"))

    def test_registro_ifcopenshell_e_grafico_vazio(self):
        reg = json.loads(
            (BASE / "registro-abertura-ifcopenshell.json")
            .read_text(encoding="utf-8"))
        self.assertEqual(reg["validate_ocorrencias"], 0)
        self.assertEqual(reg["geometrias_tesselladas"], "12/12")
        self.assertEqual(reg["visualizador_grafico"], "")
        self.assertTrue(reg["arquivo_sha256"])

    def test_indice_43_folhas_hash_csv(self):
        conteudos = {a: (BASE / "pranchas" / a)
                     .read_text(encoding="utf-8")
                     for _c, _d, a, _p in gs.FOLHAS_R53}
        idx = gs.indice_r53(self.m, conteudos)
        self.assertEqual(idx["total"], 43)
        self.assertTrue(all(f["sha256"] for f in idx["folhas"]))
        self.assertEqual(idx["folhas"][-1]["pagina_pdf"], 44)
        linhas = list(csv.reader(io.StringIO(
            p53.indice_csv(self.m, conteudos))))
        self.assertEqual(len(linhas), 44)

    def test_pranchas_selo_campo_vazio(self):
        for svg in p53.pranchas_rodada53(self.m).values():
            ET.fromstring(svg)
            self.assertIn("Rev. R53", svg)
            self.assertIn("____", svg)

    def test_pdf_44_paginas(self):
        manifesto = json.loads(
            (BASE / "manifesto-pdf.json").read_text(
                encoding="utf-8"))
        self.assertEqual(manifesto["paginas"], 44)
        self.assertEqual(manifesto["revisao"], "R53")
        self.assertTrue((BASE / "pacote-pranchas.pdf")
                        .read_bytes().startswith(b"%PDF"))

    def test_viewport_ifc_solidos(self):
        html = (BASE / "index.html").read_text(encoding="utf-8")
        self.assertIn('data-aba="ifc-solidos"', html)
        self.assertIn("IFC sólidos — forma", html)
        self.assertIn("43 folhas", html)
        for bastidor in ("Colab", "Cartografia", "Instagram"):
            self.assertNotIn(bastidor, html)

    def test_resumo_ausencias(self):
        r = gs.resumo(self.m)
        self.assertEqual(r["folhas"], 43)
        self.assertTrue(any("visualizador de terceiro" in a
                            for a in r["ausencias"]))
        self.assertTrue(any("SINAPI" in a
                            for a in r["ausencias"]))


if __name__ == "__main__":
    unittest.main()
