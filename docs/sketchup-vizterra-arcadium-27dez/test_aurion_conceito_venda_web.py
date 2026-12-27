import unittest
from aurion_conceito_venda_web import *

class T(unittest.TestCase):
    def test_push_pull_volume(self):
        m = push_pull([(0,0),(10,0),(10,8),(0,8)], 3)
        self.assertEqual(m["volume_m3"], 240.0)
        self.assertFalse(m["executivo"])
    def test_escava(self):
        self.assertEqual(push_pull([(0,0),(6,0),(6,4),(0,4)], -1.5)
                         ["sentido"], "escava")
    def test_altura_zero_recusa(self):
        with self.assertRaises(ValueError):
            push_pull([(0,0),(1,0),(1,1)], 0)
    def test_cena(self):
        self.assertGreater(cena("a",(10,0,0),(0,0,0))["distancia_m"], 0)
    def test_estilo_recusa(self):
        with self.assertRaises(ValueError):
            cena("a",(1,0,0),(0,0,0),"copiado")
    def test_componente_exige_fonte(self):
        with self.assertRaises(ValueError):
            componente("x", [(0,0)])
    def test_componente_instancing(self):
        c = componente("x", [(i,0) for i in range(12)],
                       "aurion", "2026-12-27", "propria")
        self.assertEqual((c["instancias"], c["draw_calls"]), (12, 1))
    def test_antes_depois_sem_promessa(self):
        ad = antes_depois({"a": 10}, {"a": 14})
        self.assertEqual(ad["linhas"]["a"]["delta"], 4)
        self.assertFalse(ad["promessa_valorizacao"])
    def test_pacote_exige_consentimento(self):
        with self.assertRaises(ValueError):
            pacote_venda([{"x":1}])
    def test_pacote_sem_preco(self):
        with self.assertRaises(ValueError):
            pacote_venda([{"preco": 1}], True, "demo")
    def test_planta_areas(self):
        p = planta_web([{"nome":"sala","largura":5,"comprimento":4}])
        self.assertEqual(p["area_total_m2"], 20.0)
    def test_link_local_nao_publica(self):
        self.assertFalse(link_local({"a":1})["publicado"])
    def test_hash_deterministico(self):
        self.assertEqual(prova()["hash"], prova()["hash"])

if __name__ == "__main__":
    unittest.main()
