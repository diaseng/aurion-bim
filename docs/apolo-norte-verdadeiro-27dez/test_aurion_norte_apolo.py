import unittest
from aurion_norte_apolo import (NorteProjeto, Azimute, Obstaculo, Recusa,
                                posicao_solar, sombreamento,
                                orientar_placas, prova_ensaio)

def norte(ref="projeto"):
    return NorteProjeto(ref, -21.245, -45.0, -21.0, "fonte ensaio",
                        "2026-12-27", 12.0, "declarante ensaio", "2026-12-27")

class TestNorte(unittest.TestCase):
    def test_conversao_projeto_verdadeiro(self):
        self.assertEqual(norte().converter(348, "projeto", "verdadeiro"), 0.0)
    def test_conversao_magnetico_verdadeiro(self):
        # declinacao -21 (oeste): bussola 21 -> verdadeiro 0
        self.assertEqual(norte().converter(21, "magnetico", "verdadeiro"), 0.0)
    def test_ida_e_volta_tres_referencias(self):
        n = norte()
        for ref in ("verdadeiro", "magnetico", "projeto"):
            self.assertEqual(n.converter(n.converter(77, "verdadeiro", ref),
                                         ref, "verdadeiro"), 77.0)
    def test_sem_fonte_declinacao_recusa(self):
        n = norte(); n.declinacao_fonte = ""
        with self.assertRaises(Recusa): n.validar()
    def test_sem_coordenadas_recusa(self):
        n = norte(); n.latitude = None
        with self.assertRaises(Recusa): n.validar()
    def test_mistura_silenciosa_recusada(self):
        with self.assertRaises(Recusa):
            Azimute(10, "projeto").diferenca(Azimute(10, "verdadeiro"))
    def test_diferenca_com_conversao(self):
        d = Azimute(348, "projeto").diferenca(Azimute(0, "verdadeiro"), norte())
        self.assertEqual(d, 0.0)
    def test_troca_referencia_versiona(self):
        n2 = norte().trocar_referencia("verdadeiro")
        self.assertEqual((n2.referencia, n2.versao), ("verdadeiro", 2))
    def test_rotulo_prancha(self):
        r = norte("magnetico").rotulo_prancha()
        self.assertIn("NORTE MAGNETICO", r["rotulo"])
        self.assertIn("NAO APROVADO", r["rotulo"])
        self.assertIn("Apolo", r["modulos"])

class TestApolo(unittest.TestCase):
    def test_sol_meio_dia_sul_hemisferio_sul(self):
        # Lavras, solsticio de inverno (dia 172): meio-dia Sol ao norte
        s = posicao_solar(-21.245, 172, 12)
        self.assertGreater(s["altitude_graus"], 40)
        self.assertTrue(s["azimute_verdadeiro_graus"] < 10
                        or s["azimute_verdadeiro_graus"] > 350)
    def test_prova_ensaio_placa_norte_verdadeiro(self):
        p = prova_ensaio()
        self.assertEqual(p["azimute_placa_verdadeiro_graus"], 0.0)
        self.assertEqual(p["desvio_ideal_graus"], 0.0)
        self.assertEqual(p["azimute_placa_magnetico_graus"], 21.0)
        self.assertIsNone(p["geracao"])  # sem irradiacao fonte/data
        self.assertIn("GERACAO_SEM_IRRADIACAO", p["ausencia_declarada"])
        self.assertEqual(p["ligacao_jupiter"]["demanda_kw"], 46.1)
    def test_geracao_so_com_fonte_data_e_pr(self):
        with self.assertRaises(Recusa):
            orientar_placas(norte(), Azimute(348, "projeto"), 21, 10,
                            irradiacao={"valor_kwh_m2_dia": 5.0})
        ok = orientar_placas(
            norte(), Azimute(348, "projeto"), 21, 10,
            irradiacao={"valor_kwh_m2_dia": 5.0, "fonte": "ensaio",
                        "data": "2026-12-27"}, performance_ratio=0.8)
        self.assertEqual(ok["geracao"]["kwh_dia_estimado"], 40.0)
    def test_sombreamento_predio_norte_inverno(self):
        ob = Obstaculo("predio", "predio_osm", 30.0, "estimada_osm", 15.0,
                       Azimute(0, "verdadeiro"), 60.0)
        s = sombreamento(norte(), [ob], 172, horas=(12,))
        self.assertEqual(s["horas_sombreadas"], 1)
    def test_obstaculo_sem_origem_altura_recusa(self):
        ob = Obstaculo("x", "vegetacao", 5, "", 10, Azimute(0, "verdadeiro"), 20)
        with self.assertRaises(Recusa): ob.validar()
    def test_desvio_azimute_fator_cos(self):
        p = orientar_placas(norte(), Azimute(60, "verdadeiro"), 21, 10)
        self.assertEqual(p["desvio_ideal_graus"], 60.0)
        self.assertAlmostEqual(p["fator_azimute_premissa_cos"], 0.5, places=3)

if __name__ == "__main__":
    unittest.main(verbosity=2)
