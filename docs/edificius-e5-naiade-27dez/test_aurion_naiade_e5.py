import unittest
from aurion_naiade_e5 import *
class T(unittest.TestCase):
 def test_area(self): self.assertAlmostEqual(batimetria([(0,0),(10,0),(10,10),(0,10)],[(5,5,1)],1)["area_m2"],100)
 def test_volume_constante(self): self.assertAlmostEqual(batimetria([(0,0),(10,0),(10,10),(0,10)],[(5,5,2)],0.5)["volume_m3"],200,places=3)
 def test_sem_amostra(self):
  with self.assertRaises(Recusa): batimetria([(0,0),(1,0),(1,1)],[])
 def test_prof_negativa(self):
  with self.assertRaises(Recusa): batimetria([(0,0),(1,0),(1,1)],[(0,0,-1)])
 def test_contorno_curto(self):
  with self.assertRaises(Recusa): batimetria([(0,0),(1,1)],[(0,0,1)])
 def test_praia(self):
  p=praia_entrada_zero(3,6,0.9,0.15,{"fonte":"x","data":"2026-12-27"}); self.assertEqual(p["areia_m3"],2.7); self.assertEqual(p["inclinacao_pct"],30.0)
 def test_praia_sem_premissa(self):
  with self.assertRaises(Recusa): praia_entrada_zero(3,6,0.9,0.15,None)
 def test_recirculacao(self):
  r=recirculacao(60,2,12,1.5,{"fonte":"x","data":"2026-12-27"}); self.assertEqual(r["vazao_bomba_m3h"],10)
 def test_recirculacao_sem_premissa(self):
  with self.assertRaises(Recusa): recirculacao(60,2,12,0,{})
 def test_osm(self): self.assertEqual(osm_water({"tags":{"natural":"water"},"licenca":"ODbL","atribuicao":"OSM"})["tipo"],"lago/espelho")
 def test_osm_sem_licenca(self):
  with self.assertRaises(Recusa): osm_water({"tags":{"natural":"water"}})
 def test_osm_praia(self): self.assertEqual(osm_water({"tags":{"natural":"beach"},"licenca":"ODbL","atribuicao":"OSM"})["tipo"],"praia")
 def test_prova(self):
  p=prova(); self.assertGreater(p["batimetria"]["volume_m3"],0); self.assertEqual(p["rt"],"vazio")
if __name__=="__main__": unittest.main()
