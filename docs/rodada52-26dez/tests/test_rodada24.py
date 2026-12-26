import math, pathlib, sys, unittest
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
import disciplinas, modulos_par_a_par as mp
from comum import guid

AUS = "ausencia_declarada"

class T(unittest.TestCase):
    def test_apolo_area_derivada_e_ausencias(self):
        m = mp.modelo_caso_ampliado(); v = mp.vista_apolo(m)
        assert v["painel"]["area_m2"] == 2.0  # 1,0 x 2,0 a mao
        assert v["painel"]["hospedeiro_guid"] == disciplinas._parede(m)["guid"]
        assert v["potencia_wp"] == v["geracao_kwh"] == AUS

    def test_apolo_editar_propaga_orcamento_mesmo_guid(self):
        m = mp.modelo_caso_ampliado(); g = guid("painel-cobertura")
        mp.apolo_editar_painel(m, 1.1, 2.0)
        assert mp.vista_apolo(m)["painel"]["guid"] == g
        assert mp.vista_orcamento_ampliada(m)["area_painel_solar_m2"] == 2.2
        assert mp.vista_orcamento_ampliada(m)["quantidades"]["painel-solar"] == 1

    def test_naiade_volume_a_mao_e_edicao(self):
        m = mp.modelo_caso_ampliado()
        assert mp.vista_naiade(m)["piscina"]["volume_m3"] == 8.4  # 2x3x1,4
        mp.naiade_editar_profundidade(m, 1.5)
        assert mp.vista_orcamento_ampliada(m)["volume_piscina_m3"] == 9.0
        assert mp.vista_naiade(m)["vazao_bomba_filtro"] == AUS

    def test_flora_copa_pi_r2_e_especie_ausente(self):
        m = mp.modelo_caso_ampliado(); v = mp.vista_flora(m)
        assert v["canteiro"]["area_copa_m2"] == round(math.pi * 1.5**2, 3)
        assert v["especie_porte"] == AUS and "arvore-fundo" in v["instancias_geo_no_lote"]
        mp.flora_editar_copa(m, 2.0)
        assert mp.vista_orcamento_ampliada(m)["area_copa_flora_m2"] == round(math.pi*4, 3)

    def test_mep_itens_e_recusa_fora_escopo(self):
        m = mp.modelo_caso_ampliado(); v = mp.vista_mep(m)
        assert v["total_itens"] == 3 and v["carga_eletrica"] == AUS
        assert v["itens"][0]["hospedeiro_guid"] == disciplinas._parede(m)["guid"]
        try:
            mp.mep_adicionar_item(m, "sofa", "sofa-mep"); assert False
        except ValueError: pass
        mp.mep_adicionar_item(m, "spot-embutido", "spot-cozinha")
        assert mp.vista_orcamento_ampliada(m)["quantidades"]["spot-embutido"] == 1

    def test_matriz_ampliada_guids_no_modelo(self):
        m = mp.modelo_caso_ampliado(); pares = mp.matriz_par_a_par_ampliada(m)
        assert len(pares) == 9 and all(p["guid_no_modelo"] for p in pares)
        assert {p["origem"] for p in pares} >= {"apolo","naiade","flora","mep"}

    def test_orcamento_ampliado_sem_preco_inventado(self):
        o = mp.vista_orcamento_ampliada(mp.modelo_caso_ampliado())
        assert o["total_geral"] == AUS and o["bdi"] == AUS and o["total_parcial"] == AUS
        assert o["triangulos_modelo_leve"] < o["triangulos_render"]

    def test_parede_niveis_intactos_com_modulos(self):
        m = mp.modelo_caso_ampliado()
        disciplinas.mover_nivel_arquitetura(m, "cobertura", 3.0)
        assert disciplinas.vista_estrutura(m)["altura_parede_m"] == 3.0
        assert mp.vista_apolo(m)["painel"]["nivel"] == "cobertura"

    def test_viewport_abas_modulos_sem_bastidor(self):
        html = (pathlib.Path(__file__).parent.parent / "index.html").read_text()
        for aba in ("apolo","naiade","flora","mep"):
            assert f'data-aba="{aba}"' in html and f'id="overlay-{aba}"' in html
        for proibido in ("#17211a","#14532d","#d97706","#f4f1e8","Cartografia","Instagram"):
            assert proibido not in html
        assert "Solar — Apolo" in html and "painel solar na cobertura" in html
