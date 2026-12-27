import unittest

from aurion_jupiter_oa import (Ambiente, Recusa, atribuir_circuitos,
                               clash_pontos, demo_kitnets, gerar_pontos,
                               quantitativo_reconciliado)


class TestJupiterOA(unittest.TestCase):
    def test_demo_reconcilia(self):
        d = demo_kitnets()
        q = d["quantitativo"]
        # por unidade: luz 3, tomadas 8, tue 1 = 12 pontos; 8 un = 96
        self.assertEqual(q["pontos_total"], 96)
        self.assertEqual(q["pontos_por_tipo"],
                         {"luz": 24, "tomada": 64, "tue": 8})
        # carga/un: luz 180 + tomadas 800 + chuveiro 5500 = 6480 W
        self.assertEqual(q["carga_total_w"], 6480.0 * 8)
        self.assertTrue(q["reconciliado"])
        self.assertIsNone(q["selo"]["rt"])

    def test_tue_circuito_dedicado(self):
        d = demo_kitnets(1)
        tue = [c for c in d["circuitos"] if c["tipo"] == "tue"]
        self.assertEqual(len(tue), 1)
        self.assertEqual(len(tue[0]["pontos"]), 1)
        self.assertAlmostEqual(tue[0]["corrente_a"], 25.0)

    def test_todo_ponto_com_circuito(self):
        d = demo_kitnets()
        self.assertTrue(all(p.circuito_id for p in d["pontos"]))

    def test_clash_nomeado(self):
        amb = [Ambiente("A1", "UN1", "sala", 16.0, 16.0, 1, 0)]
        pts = gerar_pontos(amb)  # luz no centro (2,2)
        r = clash_pontos(pts, [{"id": "PILAR-01", "x": 2.05, "y": 2.0}])
        self.assertEqual(r["total"], 1)
        self.assertEqual(r["clashes"][0]["obstaculo"], "PILAR-01")

    def test_recusa_ambiente_invalido(self):
        with self.assertRaises(Recusa):
            gerar_pontos([Ambiente("A1", "UN1", "x", 0, 0, 1, 1)])

    def test_determinismo(self):
        a = demo_kitnets()["quantitativo"]
        b = demo_kitnets()["quantitativo"]
        self.assertEqual(a, b)


if __name__ == "__main__":
    unittest.main()
