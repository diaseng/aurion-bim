import unittest
from aurion_irrigacao_e7 import Recusa, zona, rede, pressao, reservatorio, prova
PREM={"fonte":"ensaio declarado","data":"2026-12-27"}
def z(nome="a",**kw):
    d=dict(area_m2=30.0,lamina_mm_dia=4.0,eficiencia=0.9,tipo_emissor="gotejador",
           vazao_emissor_lh=2.0,n_emissores=60,pressao_requerida_kpa=100.0,
           comprimento_ramal_m=18.0,premissa=PREM)
    d.update(kw); return zona(nome,**d)
class T(unittest.TestCase):
    def test_zona_volume_vazao_tempo(self):
        r=z(); self.assertAlmostEqual(r["volume_dia_l"],133.3333,3)
        self.assertEqual(r["vazao_zona_lh"],120.0)
        self.assertAlmostEqual(r["tempo_rega_h"],1.1111,3)
        self.assertAlmostEqual(r["precipitacao_mm_h"],4.0,3)
    def test_sem_premissa_recusa(self):
        with self.assertRaises(Recusa): z(premissa={"fonte":"x"})
        with self.assertRaises(Recusa): z(premissa=None)
    def test_emissor_desconhecido(self):
        with self.assertRaises(Recusa): z(tipo_emissor="canhao")
    def test_eficiencia_invalida(self):
        with self.assertRaises(Recusa): z(eficiencia=1.2)
        with self.assertRaises(Recusa): z(eficiencia=0)
    def test_area_lamina_invalidas(self):
        with self.assertRaises(Recusa): z(area_m2=0)
        with self.assertRaises(Recusa): z(lamina_mm_dia=-1)
    def test_pressao_requerida_invalida(self):
        with self.assertRaises(Recusa): z(pressao_requerida_kpa=0)
    def test_rede_sequencial(self):
        r=rede([z("a"),z("b",area_m2=50.0,lamina_mm_dia=5.0,eficiencia=0.75,
                         tipo_emissor="aspersor",vazao_emissor_lh=120.0,n_emissores=5,
                         pressao_requerida_kpa=250.0,comprimento_ramal_m=22.0)],25.0,PREM)
        self.assertEqual(r["vazao_projeto_lh"],600.0)
        self.assertAlmostEqual(r["consumo_dia_l"],466.6666,3)
        self.assertEqual(r["quantitativo"]["tubo_total_m"],65.0)
        self.assertEqual(r["quantitativo"]["emissores"],65)
    def test_grupo_simultaneo(self):
        r=rede([z("a"),z("b")],10.0,PREM,grupos_simultaneos=[["a","b"]])
        self.assertEqual(r["vazao_projeto_lh"],240.0)
        self.assertAlmostEqual(r["tempo_total_rega_h"],1.1111,3)
    def test_grupo_invalido(self):
        with self.assertRaises(Recusa): rede([z("a")],10.0,PREM,grupos_simultaneos=[["a","x"]])
        with self.assertRaises(Recusa): rede([z("a"),z("a")],10.0,PREM)
    def test_pressao_atende(self):
        r=rede([z("a",pressao_requerida_kpa=250.0)],10.0,PREM)
        p=pressao(r,300.0,30.0,PREM)
        self.assertEqual(p["veredito"],"ATENDE"); self.assertEqual(p["margem_kpa"],20.0)
    def test_pressao_nao_atende(self):
        r=rede([z("a",pressao_requerida_kpa=250.0)],10.0,PREM)
        self.assertEqual(pressao(r,260.0,30.0,PREM)["veredito"],"NAO_ATENDE")
    def test_pressao_sem_premissa_sem_veredito(self):
        r=rede([z("a")],10.0,PREM)
        self.assertEqual(pressao(r)["veredito"],"SEM_VEREDITO")
        self.assertEqual(pressao(r,300.0,30.0,{"fonte":"x"})["veredito"],"SEM_VEREDITO")
    def test_reservatorio(self):
        r=reservatorio(506.6667,2.0,PREM,tamanhos_declarados_l=[500,1000,1500])
        self.assertAlmostEqual(r["volume_util_l"],1013.3334,3)
        self.assertEqual(r["tamanho_adotado_l"],1500)
    def test_reservatorio_sem_tamanho_declarado(self):
        r=reservatorio(100.0,1.0,PREM)
        self.assertIsNone(r["tamanho_adotado_l"])
        r2=reservatorio(2000.0,1.0,PREM,tamanhos_declarados_l=[500])
        self.assertIsNone(r2["tamanho_adotado_l"])
    def test_prova_reconcilia(self):
        p=prova()
        self.assertAlmostEqual(p["rede"]["consumo_dia_l"],506.6666,3)
        self.assertEqual(p["rede"]["vazao_projeto_lh"],600.0)
        self.assertEqual(p["rede"]["quantitativo"]["emissores"],71)
        self.assertEqual(p["rede"]["quantitativo"]["tubo_total_m"],77.0)
        self.assertEqual(p["pressao"]["veredito"],"ATENDE")
        self.assertEqual(p["reservatorio"]["tamanho_adotado_l"],1500)
        self.assertEqual(p["rt"],"vazio")
if __name__=="__main__": unittest.main()
