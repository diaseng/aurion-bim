import unittest
from aurion_vias_e4 import *

def via():
    return Via("V1",[(0,0,100.0),(60,0,101.2),(120,10,101.8)],
        largura_pista_m=7.0,largura_fonte="premissa ensaio",
        largura_data="2026-12-27",faixas=2,acostamento_m=1.0,
        calcada_m=1.5,norte_referencia="verdadeiro")

PREM={"declividade_max_admissivel_pct":8.0,
 "declividade_max_admissivel_pct_fonte":"premissa ensaio",
 "declividade_max_admissivel_pct_data":"2026-12-27"}

class TestVias(unittest.TestCase):
    def test_comprimento_declividade(self):
        r=perfil_longitudinal(via(),PREM)
        self.assertAlmostEqual(r["comprimento_m"],120.8276,places=3)
        self.assertAlmostEqual(r["declividade_max_pct"],2.0,places=3)
        self.assertEqual(r["veredito_declividade"],"ATENDE_PREMISSA_DECLARADA")
    def test_sem_premissa_sem_veredito(self):
        r=perfil_longitudinal(via())
        self.assertEqual(r["veredito_declividade"],"SEM_VEREDITO_PREMISSA_RT")
    def test_premissa_sem_fonte_recusa(self):
        with self.assertRaises(Recusa):
            perfil_longitudinal(via(),{"declividade_max_admissivel_pct":8.0})
    def test_eixo_insuficiente(self):
        with self.assertRaises(Recusa): Via("X",[(0,0,0)]).validar()
    def test_largura_sem_fonte_recusa(self):
        with self.assertRaises(Recusa):
            Via("X",[(0,0,0),(10,0,0)],largura_pista_m=7).validar()
    def test_transversal_area(self):
        r=perfil_transversal(via())
        self.assertEqual(r["largura_total_secao_m"],12.0)
        self.assertAlmostEqual(r["area_pista_m2"],845.7932,places=3)
    def test_pavimento_volume(self):
        r=pavimento(via(),[{"nome":"capa","espessura_m":0.05,
            "fonte":"premissa ensaio","data":"2026-12-27"}])
        self.assertAlmostEqual(r["volume_total_m3"],42.2897,places=3)
    def test_camada_sem_fonte_recusa(self):
        with self.assertRaises(Recusa):
            pavimento(via(),[{"nome":"capa","espessura_m":0.05}])
    def test_drenagem_racional(self):
        p={"coef_escoamento":0.85,"coef_escoamento_fonte":"ensaio",
           "coef_escoamento_data":"2026-12-27",
           "intensidade_chuva_mm_h":120.0,
           "intensidade_chuva_mm_h_fonte":"ensaio IDF RT",
           "intensidade_chuva_mm_h_data":"2026-12-27",
           "espacamento_bueiros_m":40.0,
           "espacamento_bueiros_m_fonte":"ensaio",
           "espacamento_bueiros_m_data":"2026-12-27"}
        r=drenagem(via(),p)
        self.assertAlmostEqual(r["area_contribuicao_m2"],1449.9312,places=3)
        self.assertAlmostEqual(r["vazao_L_s"],41.082,places=2)
        self.assertEqual(r["bueiros_qtd"],5)
    def test_drenagem_sem_idf_ausencia(self):
        self.assertEqual(drenagem(via())["vazao"],"AUSENCIA_DECLARADA_IDF_RT")
    def test_rampa_patamares(self):
        p={"inclinacao_rampa_pct":8.33,
           "inclinacao_rampa_pct_fonte":"premissa ensaio RT cita norma",
           "inclinacao_rampa_pct_data":"2026-12-27",
           "segmento_max_rampa_m":7.2,"segmento_max_rampa_m_fonte":"ensaio",
           "segmento_max_rampa_m_data":"2026-12-27",
           "comprimento_patamar_m":1.2,"comprimento_patamar_m_fonte":"ensaio",
           "comprimento_patamar_m_data":"2026-12-27"}
        r=rampa_acessivel("R1",1.2,p)
        self.assertAlmostEqual(r["comprimento_rampa_m"],14.4058,places=3)
        self.assertEqual(r["segmentos"],3); self.assertEqual(r["patamares_qtd"],2)
        self.assertAlmostEqual(r["comprimento_total_m"],16.8058,places=3)
    def test_rampa_sem_premissa_recusa(self):
        with self.assertRaises(Recusa): rampa_acessivel("R1",1.2)
    def test_osm_highway(self):
        r=contexto_osm([{"id":1,"tags":{"highway":"residential","width":"7"}},
                        {"id":2,"tags":{"highway":"footway"}}],
                       licenca="ODbL",atribuicao="© OpenStreetMap contributors")
        self.assertEqual(r["qtd"],2)
        self.assertEqual(r["vias"][0]["largura_m"],7.0)
        self.assertEqual(r["vias"][1]["largura_m"],"AUSENCIA_DECLARADA")
    def test_osm_sem_licenca_recusa(self):
        with self.assertRaises(Recusa): contexto_osm([])
    def test_quantitativo_hash_rt_vazio(self):
        q=quantitativo(via(),PREM)
        self.assertEqual(q["rt"],""); self.assertEqual(q["prefeitura"],"NAO_APROVADO")
        self.assertEqual(len(q["hash"]),64)

if __name__=="__main__": unittest.main()
