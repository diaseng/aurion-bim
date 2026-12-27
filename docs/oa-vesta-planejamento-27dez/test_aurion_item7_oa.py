import unittest
from aurion_vesta_oa import Ambiente, Esquadria, quadro_areas, luz_ventilacao, prova_kitnet
from aurion_planejamento_oa import Tarefa, cronograma, curva_s, prova

class Vesta(unittest.TestCase):
    def test_area(self): self.assertEqual(Ambiente("a",3,4,2.7).area,12.0)
    def test_quadro(self):
        q=prova_kitnet()["quadro"]; self.assertEqual(q["ambientes"],3); self.assertEqual(q["area_total"],19.4)
    def test_lv_recusa_sem_premissa(self):
        r=luz_ventilacao(Ambiente("a",3,4,2.7)); self.assertIsNone(r["veredito"]); self.assertIn("SEM_PREMISSA",r["recusa"])
    def test_lv_premissa(self):
        a=Ambiente("a",3,4,2.7,[Esquadria("j",2,1)]); r=luz_ventilacao(a,1/6,"fonte ensaio")
        self.assertTrue(r["atende_premissa"])
    def test_parede_liquida_menor(self):
        q=prova_kitnet()["quadro"]; self.assertGreater(q["paredes_liquidas_m2"],0)
    def test_guid_estavel(self):
        self.assertEqual(prova_kitnet()["guids"],prova_kitnet()["guids"])

class Planejamento(unittest.TestCase):
    def test_prazo(self): self.assertEqual(prova()["cronograma"]["prazo_dias_uteis"],5+9+9+9)
    def test_paralelo_eletrica(self):
        c=prova()["cronograma"]; self.assertEqual(c["inicio"]["1.4"],c["inicio"]["1.5"])
    def test_recusa_sem_produtividade(self):
        c=cronograma([Tarefa("x","x",10,"m")]); self.assertTrue(c["recusas"])
    def test_ciclo(self):
        with self.assertRaises(ValueError):
            cronograma([Tarefa("a","a",1,"m",1,["b"]),Tarefa("b","b",1,"m",1,["a"])])
    def test_curva_s_100(self):
        self.assertEqual(prova()["curva_s"]["pontos"][-1]["pct"],100.0)
    def test_custo_sinapi_estado(self):
        self.assertEqual(prova()["custos"]["1.3"],9484.09)
        self.assertIsNone(Tarefa("y","y",1,"m2",1,[],10).custo)  # sem UF recusa

if __name__=="__main__": unittest.main()
