import unittest
from aurion_osm_camadas import *
class T(unittest.TestCase):
 def test_prova(self):
  r=prova_osm(); self.assertEqual(r["total"],10)
  self.assertEqual(r["por_camada"]["predio"],2); self.assertEqual(r["por_camada"]["praia"],1)
 def test_altura_estimada(self):
  i=prova_osm()["itens"][0]; self.assertEqual(i["altura_m"],9.0)
  self.assertIn("ESTIMADA",i["altura_origem"])
 def test_altura_ausencia(self):
  i=prova_osm()["itens"][-1]; self.assertIsNone(i["altura_m"])
 def test_sem_atribuicao_recusa(self):
  with self.assertRaises(Recusa): ImportacaoOSM("OSM","2026","ODbL","").validar()
 def test_sem_licenca_recusa(self):
  with self.assertRaises(Recusa): ImportacaoOSM("OSM","2026","","(c) OpenStreetMap").validar()
 def test_modulos(self):
  r=prova_osm(); mods={i["camada"]:i["modulo_aurion"] for i in r["itens"]}
  self.assertIn("Naiade",mods["agua_lago"]); self.assertIn("Flora",mods["vegetacao_arborea"])
  self.assertIn("Stadium",mods["lazer_esporte"])
 def test_nao_classificado(self):
  imp=ImportacaoOSM("OSM","2026-12-27","ODbL","(c) OpenStreetMap contributors")
  i=classificar({"id":"x","properties":{"foo":"bar"}},imp)
  self.assertEqual(i["confianca"],0.0)
if __name__=="__main__": unittest.main()
