import unittest
from aurion_flora_e2 import *
class T(unittest.TestCase):
 def esp(self,n="x",f="fonte",d="2026-12-27",e=1.0): return EspecieCatalogo(n,f,d,e,1,"arbusto")
 def area(self,**k):
  base=dict(id="A",tipo="canteiro",largura_m=10,comprimento_m=3,coef_permeavel=1.0,coef_fonte="p",coef_data="2026-12-27",especie=self.esp())
  base.update(k); return AreaPlantio(**base)
 def test_prova(self):
  q=prova(); self.assertEqual(q["area_paisagismo_m2"],132.0)
  self.assertEqual(q["permeavel_m2"],100.0); self.assertEqual(q["lei_permeavel"]["veredito"],"ATENDE")
 def test_dist_area(self): self.assertEqual(distribuir_area(self.area())["quantidade"],30)
 def test_caminho(self): self.assertEqual(distribuir_caminho([(0,0),(12,0)],2.0,self.esp(e=2))["quantidade"],6)
 def test_sem_especie_ausencia(self):
  d=distribuir_area(self.area(especie=None)); self.assertEqual(d["ausencia"],"SEM_ESPECIE_DECLARADA")
 def test_especie_sem_fonte(self):
  with self.assertRaises(Recusa): self.area(especie=self.esp(f="")).validar()
 def test_coef_sem_fonte(self):
  with self.assertRaises(Recusa): self.area(coef_fonte="").validar()
 def test_coef_ausente(self):
  with self.assertRaises(Recusa): self.area(coef_permeavel=-1).validar()
 def test_sobreposicao(self):
  with self.assertRaises(Recusa): quantitativo([self.area(),self.area(id="B")],300)
 def test_excede_lote(self):
  with self.assertRaises(Recusa): quantitativo([self.area(largura_m=20,comprimento_m=20)],300)
 def test_sem_lei_sem_veredito(self):
  q=quantitativo([self.area()],300); self.assertEqual(q["lei_permeavel"]["veredito"],"SEM_VEREDITO")
 def test_lei_nao_atende(self):
  class R: valor=0.9; citacao={}
  class P:
   def regra_vigente(self,c,u=""): return R()
  q=quantitativo([self.area()],300,P()); self.assertEqual(q["lei_permeavel"]["veredito"],"NAO_ATENDE")
 def test_caminho_sem_espacamento(self):
  with self.assertRaises(Recusa): distribuir_caminho([(0,0),(1,0)],0)
 def test_hash_rt(self):
  q=prova(); self.assertTrue(q["hash"]); self.assertEqual(q["rt_assinatura"],"")
if __name__=="__main__": unittest.main()
