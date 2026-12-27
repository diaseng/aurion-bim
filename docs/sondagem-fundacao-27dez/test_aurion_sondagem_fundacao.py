import copy, unittest
from aurion_sondagem_fundacao import (Recusa, intake_sondagem,
    modelo_geotecnico, calcular_fundacoes, registrar_decisao_rt,
    gerar_pacote_projetos, prancha_svg)

LAUDO = b"%PDF-ficticio-declarado-ensaio"
DADOS = {"responsavel": "RT laudo ficticio", "empresa": "Empresa ficticia",
         "data": "2026-12-27", "nivel_agua_m": 3.5,
         "furos": [
             {"id": "SP1", "x_m": 0, "y_m": 0, "cota_m": 100.0, "camadas": [
                 {"de_m": 0, "ate_m": 2, "nspt": 6, "solo": "argila ficticia"},
                 {"de_m": 2, "ate_m": 5, "nspt": 12, "solo": "silte ficticio"},
                 {"de_m": 5, "ate_m": 8, "nspt": 22, "solo": "areia ficticia"}]},
             {"id": "SP2", "x_m": 10, "y_m": 0, "cota_m": 100.2, "camadas": [
                 {"de_m": 0, "ate_m": 2, "nspt": 5, "solo": "argila ficticia"},
                 {"de_m": 2, "ate_m": 5, "nspt": 10, "solo": "silte ficticio"},
                 {"de_m": 5, "ate_m": 8, "nspt": 20, "solo": "areia ficticia"}]}]}
PREM = {"fonte": "premissa ensaio declarada", "data": "2026-12-27",
        "coef_sigma_kPa_por_nspt": 20, "sigma_adm_max_kPa": 300,
        "profundidade_apoio_m": 2.0, "coef_recalque_mm_por_kPa_nspt": 0.5,
        "gama_carga": 1.4, "altura_sapata_min_m": 0.5, "taxa_aco_kg_m3": 80,
        "sigma_limite_sapata_kPa": 80, "capacidade_estaca_kN": 300,
        "profundidade_estaca_m": 8, "secao_estaca_m2": 0.09,
        "altura_bloco_m": 0.8}
CARGAS = [{"id": f"P{i+1}", "x_m": (i % 5) * 3.0, "y_m": (i // 5) * 3.75,
           "carga_kN": 283.5 if i == 0 else 150.0} for i in range(15)]

class T(unittest.TestCase):
    def intake(self): return intake_sondagem(LAUDO, "laudo-ficticio.pdf", copy.deepcopy(DADOS))
    def test_sem_laudo_recusa(self):
        with self.assertRaises(Recusa) as e: intake_sondagem(b"", "x.pdf", DADOS)
        self.assertEqual(e.exception.codigo, "SONDAGEM_AUSENTE")
    def test_hash_e_aceito(self):
        i = self.intake(); self.assertEqual(len(i["sha256"]), 64)
        self.assertEqual(i["estado"], "aceito_para_calculo"); self.assertEqual(i["quarentena"], [])
    def test_quarentena_campo_ausente(self):
        d = copy.deepcopy(DADOS); del d["empresa"]
        i = intake_sondagem(LAUDO, "l.pdf", d)
        self.assertEqual(i["estado"], "quarentena")
        with self.assertRaises(Recusa): modelo_geotecnico(i, PREM)
    def test_quarentena_descontinuidade(self):
        d = copy.deepcopy(DADOS); d["furos"][0]["camadas"][1]["de_m"] = 2.5
        i = intake_sondagem(LAUDO, "l.pdf", d)
        self.assertTrue(any("descontinuidade" in q for q in i["quarentena"]))
    def test_modelo_nspt_minimo(self):
        m = modelo_geotecnico(self.intake(), PREM)
        self.assertEqual(m["nspt_min_apoio"], 5.0)  # minimo SP2 0-2m
        self.assertEqual(m["sigma_adm_kPa"], 100.0)  # 20*5
    def test_premissa_sem_fonte_recusa(self):
        p = dict(PREM); del p["fonte"]
        with self.assertRaises(Recusa): modelo_geotecnico(self.intake(), p)
    def test_sondagem_rasa_recusa(self):
        p = dict(PREM, profundidade_apoio_m=9)
        with self.assertRaises(Recusa) as e: modelo_geotecnico(self.intake(), p)
        self.assertEqual(e.exception.codigo, "SONDAGEM_RASA")
    def test_sapatas_quantitativo(self):
        c = calcular_fundacoes(CARGAS, self.intake(), PREM)
        self.assertEqual(c["quantitativo"]["n_elementos"], 15)
        self.assertTrue(all(e["tipo"] == "sapata" for e in c["elementos"]))
        self.assertTrue(all(e["sigma_aplicada_kPa"] <= 100.0 for e in c["elementos"]))
        self.assertGreater(c["quantitativo"]["concreto_m3"], 0)
    def test_estaca_sigma_baixo(self):
        p = dict(PREM, coef_sigma_kPa_por_nspt=10)  # sigma 50 < limite 80
        c = calcular_fundacoes(CARGAS, self.intake(), p)
        self.assertTrue(all(e["tipo"] == "estaca+bloco" for e in c["elementos"]))
        self.assertTrue(all(e["capacidade_total_kN"] >= e["carga_majorada_kN"]
                            for e in c["elementos"]))
    def test_sem_cargas_recusa(self):
        with self.assertRaises(Recusa): calcular_fundacoes([], self.intake(), PREM)
    def test_pacote_sem_concordancia_recusa(self):
        c = calcular_fundacoes(CARGAS, self.intake(), PREM)
        with self.assertRaises(Recusa) as e:
            gerar_pacote_projetos(c, None, self.intake())
        self.assertEqual(e.exception.codigo, "PACOTE_SEM_CONCORDANCIA_RT")
    def test_recusa_rt_nao_gera_pacote(self):
        c = calcular_fundacoes(CARGAS, self.intake(), PREM)
        d = registrar_decisao_rt(c, "recuso", "revisar apoio")
        with self.assertRaises(Recusa): gerar_pacote_projetos(c, d, self.intake())
    def test_pacote_apos_concordancia_assinatura_vazia(self):
        i = self.intake(); c = calcular_fundacoes(CARGAS, i, PREM)
        d = registrar_decisao_rt(c, "concordo")
        pac = gerar_pacote_projetos(c, d, i)
        self.assertEqual(pac["estado"], "pronto_para_RT_assinar")
        self.assertEqual(pac["assinatura_rt"], ""); self.assertEqual(pac["art_rrt"], "")
        self.assertIn("ART/RRT: ______", pac["prancha_svg"])
    def test_calculo_alterado_recusa(self):
        i = self.intake(); c = calcular_fundacoes(CARGAS, i, PREM)
        d = registrar_decisao_rt(c, "concordo")
        c2 = copy.deepcopy(c); c2["quantitativo"]["concreto_m3"] += 1
        with self.assertRaises(Recusa): gerar_pacote_projetos(c2, d, i)
    def test_decisao_invalida(self):
        c = calcular_fundacoes(CARGAS, self.intake(), PREM)
        with self.assertRaises(Recusa): registrar_decisao_rt(c, "talvez")
    def test_prancha_svg_selo(self):
        c = calcular_fundacoes(CARGAS, self.intake(), PREM)
        self.assertIn("veredito do RT", prancha_svg(c))

if __name__ == "__main__":
    unittest.main(verbosity=2)
