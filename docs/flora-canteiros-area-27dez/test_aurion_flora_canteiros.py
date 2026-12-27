import unittest
from aurion_flora_canteiros import (Canteiro, Especie, ItemMistura, Recusa,
    aplicar_area, aplicar_pincel, area_poligono, prova)

ESP = lambda n, e: Especie(n, "catalogo ensaio", "2026-12-27", e, "arbusto")
MISTURA = lambda: [ItemMistura(ESP("A", 1.0), 50),
                   ItemMistura(ESP("B", 0.5), 30),
                   ItemMistura(ESP("C", 2.0), 20)]
CONTORNO = [(1,0),(11,0),(11,3),(7,3),(7,2),(1,2)]

class TestCanteiro(unittest.TestCase):
    def test_area_contorno_livre(self):
        self.assertEqual(area_poligono(CONTORNO), 24.0)
    def test_quantitativo(self):
        q = prova()["canteiro"]
        self.assertEqual(q["perimetro_m"], 26.0)
        self.assertEqual(q["borda"]["pecas"], 52)
        self.assertAlmostEqual(q["area_util_plantio_m2"], 24 - 26*0.15)
        self.assertAlmostEqual(q["solo_m3"], q["area_util_plantio_m2"]*0.30)
        self.assertAlmostEqual(q["mulch_m3"], q["area_util_plantio_m2"]*0.05)
    def test_premissa_sem_fonte_recusa(self):
        c = Canteiro("X", CONTORNO, "pedra", 0.15, 0.5, 0.3, 0.05, "", "")
        with self.assertRaises(Recusa): c.quantitativo()
    def test_borda_sem_tipo_recusa(self):
        c = Canteiro("X", CONTORNO, "", 0.15, 0.5, 0.3, 0.05, "f", "2026-12-27")
        with self.assertRaises(Recusa): c.quantitativo()
    def test_ausencia_declarada(self):
        c = Canteiro("X", CONTORNO)
        q = c.quantitativo()
        self.assertEqual(q["borda"]["tipo"], "AUSENCIA_DECLARADA")
        self.assertEqual(q["solo_m3"], 0.0)

class TestAplicarArea(unittest.TestCase):
    def test_total_e_quotas_reconciliados(self):
        r = aplicar_area(CONTORNO, MISTURA(), seed=42)
        # 24*(0.5/1 + 0.3/0.25 + 0.2/4) = 24*1.75 = 42
        self.assertEqual(r["total_plantas"], 42)
        self.assertEqual(sum(v["quantidade"] for v in r["por_especie"].values()), 42)
        self.assertEqual(r["por_especie"]["A"]["quantidade"], 21)
        self.assertEqual(r["por_especie"]["B"]["quantidade"], 13)
        self.assertEqual(r["por_especie"]["C"]["quantidade"], 8)
    def test_seed_reproduzivel(self):
        a = aplicar_area(CONTORNO, MISTURA(), seed=42)
        b = aplicar_area(CONTORNO, MISTURA(), seed=42)
        self.assertEqual(a["hash"], b["hash"])
        c = aplicar_area(CONTORNO, MISTURA(), seed=7)
        self.assertNotEqual(a["plantio"], c["plantio"])
    def test_pontos_dentro_contorno(self):
        from aurion_flora_canteiros import dentro_poligono
        r = aplicar_area(CONTORNO, MISTURA(), seed=42)
        self.assertTrue(all(dentro_poligono(p["x"], p["y"], CONTORNO)
                            for p in r["plantio"]))
    def test_percentual_nao_fecha_recusa(self):
        m = [ItemMistura(ESP("A", 1.0), 50), ItemMistura(ESP("B", 1.0), 40)]
        with self.assertRaises(Recusa): aplicar_area(CONTORNO, m, seed=1)
    def test_especie_sem_fonte_quarentena(self):
        m = [ItemMistura(Especie("A", "", "", 1.0), 100)]
        with self.assertRaises(Recusa): aplicar_area(CONTORNO, m, seed=1)
    def test_sem_seed_recusa(self):
        with self.assertRaises(Recusa): aplicar_area(CONTORNO, MISTURA(), seed=None)
    def test_pincel(self):
        r = aplicar_pincel([(3,10,2.0),(5,10,2.0)], MISTURA(), seed=42)
        self.assertGreater(r["pincel"]["area_efetiva_m2"], 15)
        self.assertLess(r["pincel"]["area_efetiva_m2"], 2*3.1416*4)
        self.assertEqual(sum(v["quantidade"] for v in r["por_especie"].values()),
                         r["total_plantas"])
    def test_prova_hash(self):
        p = prova()
        self.assertIn("hash", p["canteiro"]); self.assertIn("hash", p["aplicar_area"])

if __name__ == "__main__":
    unittest.main(verbosity=2)
