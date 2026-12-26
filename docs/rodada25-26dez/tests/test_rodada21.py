#!/usr/bin/env python3
"""Guarda da rodada 21: tela limpa, identidade do produto separada
da identidade pessoal, viewport de projeto com selecao e
propriedades, e escrita de volta nivel -> parede ancorada."""
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import propriedades

BASE = Path(__file__).parent.parent
HTML = (BASE / "index.html").read_text(encoding="utf-8")
FONTE = (BASE / "gerar_viewport.py").read_text(encoding="utf-8")

# paleta/tipografia da identidade pessoal (Cartografia do Passo e
# tela anterior): nao podem voltar para a interface do software
PESSOAL = ["#173528", "#1f4d3a", "#14532d", "#2e6b4f", "#f4efe3",
           "#f4f1e8", "#fffdf6", "#e9c46a", "#d97706", "#17211a",
           "Georgia", "Big Shoulders", "Instrument Sans", "DM Mono",
           "Cartografia", "dez_de_oro", "Instagram", "Cleber"]
BASTIDOR = ["rodada", "fila", "hash", "agente", "pool", "Colab",
            "GUID", "proxy", "render", "SINAPI", "clash", "teste"]


class T(unittest.TestCase):
    def test_sem_identidade_pessoal(self):
        for termo in PESSOAL:
            self.assertNotIn(termo.lower(), HTML.lower(), termo)

    def test_sem_bastidor_na_tela(self):
        # texto visivel: fora <style> e <script>
        visivel = re.sub(r"<(style|script).*?</\1>", "", HTML,
                         flags=re.S | re.I)
        for termo in BASTIDOR:
            self.assertNotIn(termo.lower(), visivel.lower(), termo)

    def test_estrutura_profissional(self):
        for termo in ["Navegador do projeto", "Propriedades",
                      "Planta — Térreo", "Parede — Cozinha",
                      "Minerva", "Anteprojeto", "ART ou RRT",
                      "OpenStreetMap contributors (ODbL)",
                      "Selecionar", "Parede", "Nível", "Cota"]:
            self.assertIn(termo, HTML, termo)
        # paleta neutra de ferramenta e fonte de sistema
        self.assertIn("#2b3138", HTML)
        self.assertIn("#1f5fa6", HTML)
        self.assertIn('"Segoe UI"', HTML)
        # selecao visivel na planta
        self.assertIn('class="selecionavel selecionado"', HTML)
        self.assertIn('data-sel="parede-cozinha"', HTML)

    def test_fichas_do_modelo_com_ausencia_declarada(self):
        f = propriedades.fichas()
        # rodada 22 soma arbusto/banco geo ao conjunto da rodada 21
        self.assertEqual(set(f), {"parede-cozinha", "escada-declive",
                                  "estrada-acesso", "lote", "arvore",
                                  "talude", "arbusto", "banco"})
        parede = dict(f["parede-cozinha"]["campos"])
        self.assertEqual(parede["Comprimento"], "3,60 m")
        self.assertEqual(parede["Altura (derivada dos níveis)"], "2,80 m")
        self.assertEqual(parede["Área"], "10,08 m²")
        self.assertIn("ausente", parede["Espessura"])
        self.assertIn("ausente", dict(f["arvore"]["campos"])["Espécie"])
        for ficha in f.values():
            self.assertIn("anteprojeto", ficha["selo"])
            self.assertTrue(ficha["aviso"])

    def test_escrever_de_volta_nivel_parede(self):
        # cobertura 2,80 -> 3,00: altura e area propagam, mesma parede
        r = propriedades.editar_cota_cobertura(3.0)
        self.assertTrue(r["identidade_estavel"])
        self.assertEqual(r["altura_m"], 3.0)
        self.assertEqual(r["area_m2"], 10.8)
        with self.assertRaises(ValueError):
            propriedades.editar_cota_cobertura(0)
        with self.assertRaises(ValueError):
            propriedades.editar_cota_cobertura(None)


if __name__ == "__main__":
    unittest.main(verbosity=2)
