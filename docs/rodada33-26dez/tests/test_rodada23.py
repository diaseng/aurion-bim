#!/usr/bin/env python3
"""Rodada 23: identidade vigente registrada (aprovada pelo dono em
26/12/2026, sem push) e abas de disciplina no mesmo modelo
federado, par a par, um GUID, ausencia declarada campo RT."""
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import disciplinas as d
import geo_familias as geo
import propriedades
from comum import guid

BASE = Path(__file__).parent.parent
HTML = (BASE / "index.html").read_text(encoding="utf-8")
AUS = "ausencia_declarada"


class AbasMesmoFederado(unittest.TestCase):
    def test_cinco_abas_mesma_parede_um_guid(self):
        m = d.modelo_caso()
        v = d.vistas(m)
        parede_guid = guid("parede-cozinha")
        for aba in ("arquitetura", "estrutura", "instalacoes",
                    "orcamento"):
            self.assertEqual(v[aba]["parede_guid"], parede_guid, aba)
            self.assertIn("anteprojeto", v[aba]["selo"], aba)
        self.assertEqual(v["arquitetura"]["area_parede_m2"], 10.08)
        self.assertEqual(v["estrutura"]["area_parede_m2"], 10.08)
        self.assertEqual(v["orcamento"]["area_parede_m2"], 10.08)
        # hospedados da arquitetura incluem estrutura+instalacoes+cozinha
        nomes = {h["nome"] for h in v["arquitetura"]["hospedados"]}
        self.assertTrue({"pia-cozinha", "pilar-cozinha",
                         "viga-cobertura-cozinha", "tomada-cozinha",
                         "ponto-agua-pia"} <= nomes)
        pares = d.matriz_par_a_par(m)
        self.assertEqual(len(pares), 8)
        self.assertTrue(all(p["guid_no_modelo"] for p in pares))

    def test_arquitetura_nivel_propaga_estrutura_orcamento(self):
        m = d.modelo_caso()
        antes = d.vistas(m)
        d.mover_nivel_arquitetura(m, "cobertura", 3.0)
        depois = d.vistas(m)
        self.assertEqual(depois["estrutura"]["pilar"]
                         ["altura_derivada_m"], 3.0)
        self.assertEqual(depois["estrutura"]["area_parede_m2"], 10.8)
        self.assertEqual(depois["orcamento"]["area_parede_m2"], 10.8)
        self.assertEqual(depois["estrutura"]["pilar"]["guid"],
                         antes["estrutura"]["pilar"]["guid"])
        self.assertEqual(depois["orcamento"]["parede_guid"],
                         antes["orcamento"]["parede_guid"])

    def test_estrutura_escreve_aparece_arquitetura_orcamento(self):
        m = d.modelo_caso()
        apoio = d.estrutura_adicionar_apoio(m, "pilar-fundo-cozinha")
        v = d.vistas(m)
        self.assertIn(apoio["guid"],
                      {h["guid"] for h in v["arquitetura"]["hospedados"]})
        self.assertEqual(v["orcamento"]["quantidades"]["pilar-madeira"], 2)
        self.assertEqual(apoio["hospedeiro_guid"], guid("parede-cozinha"))

    def test_instalacoes_escrevem_e_recusam_tipo_errado(self):
        m = d.modelo_caso()
        ponto = d.instalacoes_adicionar_ponto(m, "tomada",
                                              "tomada-bancada")
        v = d.vistas(m)
        self.assertEqual(v["instalacoes"]["total_pontos"], 3)
        self.assertEqual(v["orcamento"]["quantidades"]["tomada"], 2)
        self.assertIn(ponto["guid"],
                      {h["guid"] for h in v["arquitetura"]["hospedados"]})
        with self.assertRaises(ValueError):
            d.instalacoes_adicionar_ponto(m, "sofa", "sofa-instalacao")
        # carga/vazao nao inventadas
        self.assertEqual(v["instalacoes"]["carga_eletrica"], AUS)
        self.assertEqual(v["instalacoes"]["vazao_agua"], AUS)

    def test_orcamento_quantidade_sem_preco_total_ausente(self):
        m = d.modelo_caso()
        orc = d.vista_orcamento(m)
        self.assertEqual(orc["total_instancias"], 10)
        self.assertEqual(orc["total_parcial"], AUS)
        self.assertEqual(orc["total_geral"], AUS)
        self.assertEqual(orc["bdi"], AUS)
        self.assertGreater(orc["area_chapa_cozinha_m2"], 0)
        # proxy na viewport, render a parte, nunca misturados
        self.assertLess(orc["triangulos_modelo_leve"],
                        orc["triangulos_render"])
        # preco sem fonte/data recusa e nada muda
        with self.assertRaises(ValueError):
            d.orcamento_registrar_preco(m, "tomada", preco=10.0)
        self.assertEqual(d.vista_orcamento(m)["total_parcial"], AUS)
        # com fonte+data ficticias rotuladas: parcial so desse item
        d.orcamento_registrar_preco(
            m, "tomada", preco=10.0,
            fonte="ficticia do caso, nao e preco de mercado",
            data="2026-12-26")
        orc2 = d.vista_orcamento(m)
        self.assertEqual(orc2["total_parcial"], 10.0)
        self.assertEqual(orc2["total_geral"], AUS)  # resto sem preco
        self.assertEqual(orc2["bdi"], AUS)

    def test_cozinha_edita_orcamento_instalacoes_mesmo_guid(self):
        m = d.modelo_caso()
        pia_guid = guid("pia-cozinha")
        chapa_antes = d.vista_orcamento(m)["area_chapa_cozinha_m2"]
        m.editar_largura_cozinha(pia_guid, 1000)
        self.assertIn(pia_guid, m.instancias)
        self.assertNotEqual(d.vista_orcamento(m)
                            ["area_chapa_cozinha_m2"], chapa_antes)
        pontos = d.vista_instalacoes(m)["pontos"]
        self.assertTrue(all(p["hospedeiro_guid"]
                            == guid("parede-cozinha") for p in pontos))

    def test_terreno_orcamento_e_lavras_regua(self):
        m = d.modelo_caso()
        ter = d.vista_terreno(m)
        self.assertEqual(ter["certidao_zoneamento"], AUS)
        self.assertEqual(ter["lavras_multifamiliar"]["estado"],
                         "abaixo_do_minimo_rt")
        self.assertEqual(ter["osm"]["atribuicao"],
                         "© OpenStreetMap contributors (ODbL)")
        arvore_guid = guid("arvore-fundo")
        geo.mover_instancia(m, arvore_guid, 1.0, 10.0)
        ter2 = d.vista_terreno(m)
        arvore = [i for i in ter2["instancias"]
                  if i["guid"] == arvore_guid][0]
        # casa x2..8/y14..19, arvore em (1,10): dx=1, dy=4
        self.assertEqual(arvore["distancia_casa_m"], 4.123)
        self.assertEqual(d.vista_orcamento(m)["quantidades"]
                         ["arvore-generica"], 1)

    def test_estrutura_ausencias_rt_sem_dimensionar(self):
        est = d.vista_estrutura(d.modelo_caso())
        for campo in ("secao", "material", "carga", "fundacao"):
            self.assertEqual(est[campo], AUS, campo)
        self.assertIn("ART/RRT", est["aviso"])


class ViewportAbas(unittest.TestCase):
    def test_abas_e_fichas_disciplina_na_tela(self):
        for aba in ("arquitetura", "estrutura", "instalacoes",
                    "terreno", "orcamento"):
            self.assertIn(f'data-aba="{aba}"', HTML, aba)
        for termo in ["Estrutura — Vulcano",
                      "Instalações — Jupiter e Netuno",
                      "Terreno — Topos e Flora",
                      "Orçamento — Saturno",
                      "pilar e viga na parede",
                      "tomada e ponto de água",
                      "quantidades do modelo"]:
            self.assertIn(termo, HTML, termo)
        fichas = propriedades.fichas_disciplinas()
        self.assertEqual(set(fichas), {"estrutura", "instalacoes",
                                       "terreno", "orcamento"})
        for ficha in fichas.values():
            self.assertIn("anteprojeto", ficha["selo"])
            campos = dict(ficha["campos"])
            self.assertTrue(any("ausente" in v
                                for v in campos.values()), ficha["titulo"])

    def test_tela_limpa_sem_bastidor_nem_pessoal(self):
        visivel = re.sub(r"<(style|script).*?</\1>", "", HTML,
                         flags=re.S | re.I)
        for termo in ["rodada", "GUID", "proxy", "render", "SINAPI",
                      "Cartografia", "Instagram", "Colab", "pool"]:
            self.assertNotIn(termo.lower(), visivel.lower(), termo)
        # identidade vigente na tela: grafite/aco + ambar Minerva
        for cor in ["#2b3138", "#23282e", "#1f5fa6", "#b45309",
                    "#2e6f73", "#5b5ea6"]:
            self.assertIn(cor, HTML, cor)


if __name__ == "__main__":
    unittest.main()
