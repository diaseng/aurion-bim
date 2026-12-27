import unittest
from aurion_stadium_e3 import *
class T(unittest.TestCase):
 def test_prova(self):
  r=prova_ensaio(); q=r["quantitativo"]
  self.assertEqual(q["quadras"],2)
  # futsal impl 43x23=989; praia 22x14=308; lote 2160
  self.assertEqual(q["area_implantacao_m2"],1297.0)
  self.assertEqual(q["area_jogo_m2"],928.0)
  self.assertEqual(r["contexto_osm_lazer"]["total_contexto"],2)
  self.assertEqual(r["selo"]["rt"],"")
 def test_modalidade_sem_fonte(self):
  with self.assertRaises(Recusa): dimensionar_quadra(Quadra("X","padel"))
 def test_superficie_sem_fonte(self):
  with self.assertRaises(Recusa):
   dimensionar_quadra(Quadra("X","futsal",superficie="piso"))
 def test_norte_ausente(self):
  with self.assertRaises(Recusa):
   dimensionar_quadra(Quadra("X","futsal",orientacao_graus=10))
 def test_alambrado_sem_fonte(self):
  with self.assertRaises(Recusa):
   dimensionar_quadra(Quadra("X","futsal"),{"altura_alambrado_m":4})
 def test_drenagem_sem_fonte(self):
  with self.assertRaises(Recusa):
   dimensionar_quadra(Quadra("X","futsal"),{"chuva_mm_h":100,"coef_escoamento":0.8})
 def test_ausencias(self):
  r=dimensionar_quadra(Quadra("X","volei"))
  self.assertIn("ausencia",r["alambrado"]); self.assertIn("ausencia",r["drenagem"])
  self.assertEqual(r["implantacao_m"],[24.0,15.0])
 def test_sobreposicao(self):
  with self.assertRaises(Recusa):
   complexo([Quadra("A","futsal",0,0),Quadra("B","volei",10,2)],80,40)
 def test_fora_lote(self):
  with self.assertRaises(Recusa): complexo([Quadra("A","futsal",60,0)],72,30)
 def test_osm_sem_atribuicao(self):
  with self.assertRaises(Recusa): contexto_osm_lazer({"licenca":"ODbL","itens":[]})
 def test_tenis_recuos(self):
  r=dimensionar_quadra(Quadra("T","tenis_duplas"))
  self.assertEqual(r["implantacao_m"],[36.57,18.29])
 def test_vagas_pcd(self):
  r=prova_ensaio(); self.assertEqual(r["quadras"][0]["acessibilidade"]["vagas_pcd"],1)
if __name__=="__main__": unittest.main()
