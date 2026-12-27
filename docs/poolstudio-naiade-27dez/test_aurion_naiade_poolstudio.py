import unittest
from aurion_naiade_poolstudio import (Recusa, faixas_profundidade, perfil_profundidade,
    borda_infinita, cascata, quantitativo, plano_cotado_svg, plano_cotado_dxf, prova)
CONT=[(0,0),(8,1),(11,4),(9,8),(4,10),(1,6)]
AM=[(2,3,0.0),(5,5,1.2),(8,4,1.8),(6,8,0.8),(3,7,0.4)]
PREM={"fonte":"ensaio","data":"2026-12-27","coef_vertedouro":1.84,"folga_escavacao_m":0.5}
class T(unittest.TestCase):
    def test_faixas_soma(self):
        f=faixas_profundidade(CONT,AM,[(0,0.5),(0.5,1.0),(1.0,1.5),(1.5,2.5)])
        soma=sum(x["area_m2"] for x in f["faixas"])+f["area_fora_faixas_m2"]
        self.assertAlmostEqual(soma, f["celulas"]*0.0625, places=3)
        self.assertGreater(f["volume_m3"],0)
    def test_faixa_invalida(self):
        with self.assertRaises(Recusa): faixas_profundidade(CONT,AM,[(1,0.5)])
    def test_faixas_sem_amostra(self):
        with self.assertRaises(Recusa): faixas_profundidade(CONT,[],[(0,1)])
    def test_perfil(self):
        p=perfil_profundidade(CONT,AM,((1,3),(10,5)))
        self.assertEqual(len(p["pontos"]),21); self.assertGreater(p["prof_max_m"],0)
    def test_perfil_eixo_zero(self):
        with self.assertRaises(Recusa): perfil_profundidade(CONT,AM,((1,1),(1,1)))
    def test_borda_infinita(self):
        b=borda_infinita(6.0,0.01,1.2,PREM); self.assertGreater(b["vazao_transbordo_l_s"],0)
    def test_borda_sem_premissa(self):
        with self.assertRaises(Recusa): borda_infinita(6.0,0.01,1.2,None)
    def test_borda_sem_coef(self):
        with self.assertRaises(Recusa): borda_infinita(6.0,0.01,1.2,{"fonte":"x","data":"2026-12-27"})
    def test_cascata(self):
        c=cascata(1.2,0.02,0.8,PREM); self.assertGreater(c["vazao_l_s"],0)
    def test_cascata_invalida(self):
        with self.assertRaises(Recusa): cascata(0,0.02,0.8,PREM)
    def test_quantitativo(self):
        q=quantitativo(CONT,AM,PREM)
        self.assertGreater(q["revestimento_m2"],q["area_agua_m2"])
        self.assertGreater(q["escavacao_m3"],q["volume_agua_m3"])
    def test_quantitativo_sem_folga(self):
        with self.assertRaises(Recusa):
            quantitativo(CONT,AM,{"fonte":"x","data":"2026-12-27"})
    def test_plano_svg_dxf(self):
        f=faixas_profundidade(CONT,AM,[(0,1),(1,2.5)])
        self.assertIn("NAO APROVADO", plano_cotado_svg(CONT,f))
        self.assertIn("LWPOLYLINE", plano_cotado_dxf(CONT))
    def test_prova_hash(self):
        r=prova(); self.assertEqual(r["hash"],prova()["hash"]); self.assertEqual(r["rt"],"vazio")
if __name__=="__main__": unittest.main()
