#!/usr/bin/env python3
"""Guarda herdada da rodada 22, atualizada na rodada 23: a
identidade proposta foi aprovada pelo dono em 26/12/2026 e o manual
a registra como vigente (sem push); fatia geo/arvores/OSM/biblioteca
instanciada no federado um GUID, com ausencia declarada."""
import hashlib
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "identidade"))
import geo_familias as geo
import propriedades
from federado import ModeloFederado, lavras_regua
import gerar_identidade as ident

BASE = Path(__file__).parent.parent
PESSOAL = ["#17211a", "#14532d", "#d97706", "#f4f1e8", "#6d28d9"]


def modelo_geo():
    m = ModeloFederado("casa ficticia lote 10x20 declive")
    m.definir_nivel("terreo", 0.0)
    return m, geo.caso_geo(m)


class IdentidadeVigente(unittest.TestCase):
    def test_vinte_logos_leves_sem_paleta_pessoal(self):
        self.assertEqual(len(ident.LOGOS), 20)
        for nome in ident.LOGOS:
            texto = (BASE / "identidade" / "logos" / f"{nome}.svg") \
                .read_text(encoding="utf-8")
            self.assertLess(len(texto.encode()), 1024, nome)
            self.assertIn('viewBox="0 0 64 64"', texto, nome)
            self.assertNotIn("<image", texto, nome)
            for cor in PESSOAL:
                self.assertNotIn(cor, texto.lower(), (nome, cor))

    def test_acentos_por_disciplina(self):
        esperado = {"netuno": "#2e6f73", "naiade": "#2e6f73",
                    "flora": "#3f7a5e", "topos": "#3f7a5e",
                    "jupiter": "#b45309", "apolo": "#b45309",
                    "saturno": "#5b5ea6", "mercurio": "#5b5ea6"}
        for nome, cor in esperado.items():
            texto = (BASE / "identidade" / "logos" / f"{nome}.svg") \
                .read_text(encoding="utf-8")
            self.assertIn(cor, texto, nome)
            self.assertEqual(ident.ACENTOS[nome], cor, nome)

    def test_minerva_tres_estados_coracao_aceso(self):
        for estado in ("aguardando", "aprova", "rejeita"):
            texto = (BASE / "identidade" / "minerva"
                     / f"minerva-{estado}.svg").read_text(encoding="utf-8")
            for cor in PESSOAL:
                self.assertNotIn(cor, texto.lower(), (estado, cor))
        aguardando = (BASE / "identidade" / "minerva"
                      / "minerva-aguardando.svg").read_text(encoding="utf-8")
        self.assertIn("#b45309", aguardando)  # coracao aceso ambar

    def test_manifesto_hashes_conferem(self):
        manifesto = (BASE / "identidade" / "MANIFESTO.md") \
            .read_text(encoding="utf-8")
        self.assertIn("aprovada pelo dono em 26/12/2026", manifesto)
        self.assertIn("Sem push", manifesto)
        for nome in ident.LOGOS:
            bruto = (BASE / "identidade" / "logos" / f"{nome}.svg") \
                .read_bytes()
            self.assertIn(hashlib.sha256(bruto).hexdigest(), manifesto, nome)

    def test_manual_vigente_aprovado_sem_push(self):
        manual = (BASE / "identidade"
                  / "MANUAL-IDENTIDADE-PRODUTO.md") \
            .read_text(encoding="utf-8")
        for termo in ["identidade vigente", "aprovada pelo dono em",
                      "26/12/2026", "grafite/aço", "Minerva",
                      "coração aceso âmbar", "Cartografia do Passo",
                      "Diana e Janus", "contraste", "sem push",
                      "PR#1 segue draft"]:
            self.assertIn(termo.lower(), manual.lower(), termo)
        self.assertNotIn("aguardando aprovação do dono", manual)
        self.assertNotIn("Não é identidade vigente", manual)
        # arquivos da proposta nao coexistem com o vigente
        self.assertFalse((BASE / "identidade"
                          / "MANUAL-IDENTIDADE-PRODUTO-PROPOSTA.md").exists())
        self.assertFalse((BASE / "identidade"
                          / "MANIFESTO-PROPOSTA.md").exists())


class GeoBiblioteca(unittest.TestCase):
    def test_instancias_no_lote_um_guid(self):
        m, r = modelo_geo()
        for chave in ("arvore", "arbusto", "banco"):
            inst = r[chave]
            self.assertIs(m.instancias[inst["guid"]], inst)
            self.assertEqual(inst["nivel"], "terreo")
            self.assertIn("anteprojeto", inst["selo"])
        self.assertEqual(r["arvore"]["geo"]["distancia_casa_m"], 0.9)
        self.assertTrue(r["arvore"]["geo"]["copa_sobre_casa"])
        self.assertEqual(r["arvore"]["geo"]["especie"],
                         "ausencia_declarada")

    def test_fora_do_lote_recusa_sem_grampear(self):
        m, r = modelo_geo()
        with self.assertRaises(ValueError):
            geo.inserir_no_lote(m, "arbusto", "fora", 10.5, 5.0)
        guid_arvore = r["arvore"]["guid"]
        with self.assertRaises(ValueError):
            geo.mover_instancia(m, guid_arvore, 8.9, 21.0)
        # ficou onde estava, mesmo GUID
        self.assertEqual(r["arvore"]["geo"]["y_m"], 18.3)

    def test_mover_mantem_guid_e_recalcula(self):
        m, r = modelo_geo()
        guid_arvore = r["arvore"]["guid"]
        movida = geo.mover_instancia(m, guid_arvore, 1.0, 18.5)
        self.assertEqual(movida["guid"], guid_arvore)
        self.assertEqual(movida["geo"]["distancia_casa_m"], 1.0)
        self.assertTrue(movida["geo"]["copa_sobre_casa"])  # raio 1,8
        longe = geo.mover_instancia(m, guid_arvore, 1.0, 10.0)
        self.assertFalse(longe["geo"]["copa_sobre_casa"])

    def test_copa_sem_fonte_nao_conclui(self):
        m = modelo_geo()[0]
        inst = geo.inserir_no_lote(m, "arvore-generica", "sem-fonte",
                                   5.0, 5.0, raio_copa_m=3.0)
        self.assertEqual(inst["geo"]["raio_copa_m"], "ausencia_declarada")
        self.assertEqual(inst["geo"]["copa_sobre_casa"],
                         "ausencia_declarada")

    def test_osm_atribuicao_e_ausencias(self):
        reg = geo.registro_osm()
        self.assertEqual(reg["atribuicao"],
                         "© OpenStreetMap contributors (ODbL)")
        self.assertEqual(reg["data_extracao"], "ausencia_declarada")
        self.assertEqual(reg["recorte"], "ausencia_declarada")

    def test_quantidades_sem_preco_e_cena_separada(self):
        m, r = modelo_geo()
        q = r["quantidades"]
        self.assertEqual(q["total_instancias_geo"], 3)
        self.assertIn("ausencia_declarada", q["preco"])
        cena = r["cena"]
        self.assertEqual(cena["valor"], 320 + 140 + 90)  # leve viewport
        self.assertEqual(cena["detalhes"]["triangulos_render"],
                         48000 + 18000 + 7000)  # render a parte

    def test_fichas_geo_na_viewport(self):
        fichas = propriedades.fichas()
        arvore = dict(fichas["arvore"]["campos"])
        self.assertEqual(arvore["Posição no lote"], "x 8,9 m · y 18,3 m")
        self.assertEqual(arvore["Distância à casa"], "0,90 m")
        self.assertIn("ausente", arvore["Espécie"])
        banco = dict(fichas["banco"]["campos"])
        self.assertIn("ausente", banco["Material"])
        self.assertNotIn("Espécie", banco)

    def test_lavras_multifamiliar_fora_do_10x20(self):
        r = lavras_regua("multifamiliar", 10, 20,
                         certidao_rt="ficticia do caso")
        self.assertEqual(r["estado"], "abaixo_do_minimo_rt")
        self.assertEqual(r["detalhes"]["minimo_area_m2"], 300)
        self.assertEqual(r["detalhes"]["minima_frente_m"], 12)


if __name__ == "__main__":
    unittest.main()
