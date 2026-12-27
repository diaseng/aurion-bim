import unittest
from aurion_hardscape_e6 import *
PREM={"fonte":"ensaio","data":"2026-12-27"}
class T(unittest.TestCase):
 def test_piso_area_permeavel(self):
  e=elemento("piso",[(0,0),(10,0),(10,4),(0,4)],0.6,PREM)
  self.assertEqual(e["area_m2"],40); self.assertEqual(e["area_permeavel_m2"],24)
 def test_pecas_com_perda(self):
  e=elemento("piso",[(0,0),(10,0),(10,4),(0,4)],0.6,PREM,peca_m2=0.25,perda_pct=5)
  self.assertEqual(e["pecas"],168)
 def test_volume(self):
  e=elemento("deck",[(0,0),(8,0),(8,3),(0,3)],0.1,PREM,espessura_m=0.03)
  self.assertEqual(e["volume_m3"],0.72)
 def test_sem_premissa(self):
  with self.assertRaises(Recusa): elemento("piso",[(0,0),(1,0),(1,1)],0.5,None)
 def test_coef_fora(self):
  with self.assertRaises(Recusa): elemento("piso",[(0,0),(1,0),(1,1)],1.5,PREM)
 def test_tipo_desconhecido(self):
  with self.assertRaises(Recusa): elemento("muro",[(0,0),(1,0),(1,1)],0.5,PREM)
 def test_mobiliario_unidades(self):
  e=elemento("mobiliario",[(0,0),(4,0),(4,1.5),(0,1.5)],0.5,PREM,unidades=6)
  self.assertEqual(e["unidades"],6)
 def test_mobiliario_sem_unidades(self):
  with self.assertRaises(Recusa): elemento("mobiliario",[(0,0),(4,0),(4,1.5),(0,1.5)],0.5,PREM)
 def test_pergolado(self):
  p=pergolado(3,6,0.6,4,PREM); self.assertEqual(p["vigas"],11); self.assertEqual(p["madeira_vigas_m"],33)
 def test_pergolado_sem_premissa(self):
  with self.assertRaises(Recusa): pergolado(3,6,0.6,4,{})
 def test_conjunto_atende_lei(self):
  els=[elemento("piso",[(0,0),(10,0),(10,4),(0,4)],0.6,PREM)]
  c=conjunto(els,300,54,{"min_permeavel_pct":20,"citacao":"art X","confirmado":True})
  self.assertEqual(c["permeavel_pct"],26.0); self.assertEqual(c["lei"]["veredito"],"ATENDE")
 def test_conjunto_nao_atende(self):
  els=[elemento("piso",[(0,0),(10,0),(10,4),(0,4)],0.0,PREM)]
  c=conjunto(els,300,0,{"min_permeavel_pct":20,"citacao":"art X","confirmado":True})
  self.assertEqual(c["lei"]["veredito"],"NAO_ATENDE")
 def test_sem_regra_sem_veredito(self):
  els=[elemento("piso",[(0,0),(10,0),(10,4),(0,4)],0.6,PREM)]
  self.assertEqual(conjunto(els,300)["lei"]["veredito"],"SEM_VEREDITO")
 def test_excede_lote(self):
  els=[elemento("piso",[(0,0),(20,0),(20,20),(0,20)],0.6,PREM)]
  with self.assertRaises(Recusa): conjunto(els,300)
 def test_prova(self):
  p=prova(); self.assertEqual(p["conjunto"]["lei"]["veredito"],"ATENDE")
  self.assertEqual(p["rt"],"vazio"); self.assertGreater(p["conjunto"]["quantitativo"]["pecas"],0)
if __name__=="__main__": unittest.main()
