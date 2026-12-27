import copy
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from aurion_paginacao import (RecusaPaginacao, catalogo_fixture, guid_parede,
                             modelo_golden, paginar, reconciliar)


def parede(pid, comp, alt=2600, dono="esta", aberturas=None, **kw):
    p = {"id": pid, "guid": guid_parede(pid),
         "eixo": {"inicio": [0, 0], "direcao": [1, 0]},
         "comprimento_mm": comp, "altura_mm": alt, "classificacao": "ausente",
         "corte_declarado": False,
         "encontros": [{"tipo": "L", "posicao_mm": 0, "dono_fiada_par": dono}],
         "aberturas": aberturas or []}
    p.update(kw)
    return p


def modelo(paredes, **kw):
    m = {"uso": "unifamiliar_popular", "lote": {"frente_m": 10, "fundo_m": 20},
         "catalogo": catalogo_fixture(), "rt": "", "prefeitura": "",
         "sinapi": {"uf": "MG", "estado": "candidato"}, "paredes": paredes}
    m.update(kw)
    return m


class TestPaginacao(unittest.TestCase):
    def test_comodo_retangular_contagem_a_mao(self):
        # Cômodo 4.000x3.200, altura 2.600 = 13 fiadas (7 pares, 6 ímpares).
        # Encontro L no início de cada parede, dono alternado; não-dona recua
        # 1 módulo (400) na fiada. À mão:
        # fiada par:   N 4000=10I, E 3200=8I, S 3600=9I, W 2800=7I  -> 34I
        # fiada ímpar: N 3600=8I+2M, E 2800=6I+2M, S 4000=9I+2M, W 3200=7I+2M
        #              -> 30I+8M
        # total: 7*34+6*30 = 418 inteiros; 6*8 = 48 meios; 466 blocos.
        m = modelo([parede("N", 4000, dono="esta"), parede("E", 3200, dono="esta"),
                    parede("S", 4000, dono="outra"), parede("W", 3200, dono="outra")])
        p = paginar(m)
        self.assertEqual(p["quantitativo_por_tipo"], {"inteiro": 418, "meio": 48})
        self.assertEqual(p["total_blocos"], 466)

    def test_encontro_T(self):
        # Parede 4.000, altura 400 (2 fiadas), T em 2.000 dono par = outra.
        # Par: recua [2000,2400] -> 2000+1600 = 5I+4I = 9I.
        # Ímpar: meio+9I+meio. Total 18I+2M.
        p1 = parede("T1", 4000, alt=400, encontros=[
            {"tipo": "T", "posicao_mm": 2000, "dono_fiada_par": "outra"}])
        p = paginar(modelo([p1]))
        self.assertEqual(p["quantitativo_por_tipo"], {"inteiro": 18, "meio": 2})

    def test_porta_e_janela_mesma_parede(self):
        p = paginar(modelo_golden())
        frontal = next(e for e in p["elevacoes"] if e["parede_id"] == "P-FRONTAL")
        c = Counter(b["tipo"] for f in frontal["fiadas"] for b in f["blocos"])
        # canaletas à mão: verga porta (800+2*200)/400=3; verga janela
        # (1200+2*200)/400=4; contraverga janela 4 -> 11.
        self.assertEqual(c["canaleta"], 11)
        rotulos = Counter(b["rotulo"] for f in frontal["fiadas"] for b in f["blocos"]
                          if b["rotulo"])
        self.assertEqual(rotulos, {"verga PORTA-01": 3, "verga JANELA-01": 4,
                                   "contraverga JANELA-01": 4})

    def test_fora_do_modulo_compensador_ou_recusa(self):
        # 4.100 mm, 1 fiada par, sem encontro: 10 inteiros + compensador-100.
        sem_encontro = parede("F1", 4100, alt=200, encontros=[])
        p = paginar(modelo([sem_encontro]))
        self.assertEqual(p["quantitativo_por_tipo"],
                         {"compensador-100": 1, "inteiro": 10})
        # Sem compensador no catálogo declarado: recusa nomeando a sobra.
        m = modelo([copy.deepcopy(sem_encontro)])
        del m["catalogo"]["blocos"]["compensador-100"]
        with self.assertRaisesRegex(RecusaPaginacao, "sobra de 100 mm"):
            paginar(m)
        # 4.150 mm: sobra de 150 mm, compensador-100 não fecha -> recusa.
        with self.assertRaisesRegex(RecusaPaginacao, "sobra de 150 mm"):
            paginar(modelo([parede("F2", 4150, alt=200, encontros=[])]))
        # Corte declarado: contado e nomeado.
        p = paginar(modelo([parede("F3", 4150, alt=200, encontros=[],
                                   corte_declarado=True)]))
        self.assertEqual(p["quantitativo_por_tipo"].get("corte-150"), 1)

    def test_abertura_sem_verga_bloqueia(self):
        ab = [{"id": "P1", "tipo": "porta", "posicao_mm": 1200, "largura_mm": 800,
               "peitoril_mm": 0, "altura_mm": 2000, "verga_declarada": False}]
        with self.assertRaisesRegex(RecusaPaginacao, "sem verga declarada"):
            paginar(modelo([parede("A1", 4000, aberturas=ab)]))
        jan = [{"id": "J1", "tipo": "janela", "posicao_mm": 1200, "largura_mm": 1200,
                "peitoril_mm": 1000, "altura_mm": 1000, "verga_declarada": True,
                "contraverga_declarada": False, "apoio_verga_mm": 200}]
        with self.assertRaisesRegex(RecusaPaginacao, "sem contraverga"):
            paginar(modelo([parede("A2", 4000, aberturas=jan)]))

    def test_reconciliacao_mesmo_guid_hash(self):
        p = paginar(modelo_golden())
        cont_elev = Counter(b["tipo"] for e in p["elevacoes"]
                            for f in e["fiadas"] for b in f["blocos"])
        cont_3d = Counter(b["tipo"] for b in p["lista_3d"])
        self.assertEqual(p["quantitativo_por_tipo"], dict(cont_elev))
        self.assertEqual(p["quantitativo_por_tipo"], dict(cont_3d))
        guids_elev = {e["guid"] for e in p["elevacoes"]}
        self.assertEqual(guids_elev, {b["parede_guid"] for b in p["lista_3d"]})
        # Divergiu 1 bloco: recusa nomeando parede/fiada.
        adulterado = dict(p["quantitativo_por_tipo"])
        adulterado["inteiro"] += 1
        with self.assertRaisesRegex(RecusaPaginacao, "divergiu.*parede P-"):
            reconciliar(adulterado, dict(cont_elev), dict(cont_3d), p["elevacoes"])

    def test_golden_sem_dado_cliente_e_contagem(self):
        m = modelo_golden()
        texto = str(m).lower()
        for proibido in ("cliente", "cpf", "preco", "preço"):
            self.assertNotIn(proibido, texto)
        p = paginar(m)
        # À mão: laterais 12.000 dono outra: par recua 11.600=29I x7=203;
        # ímpar meio+29I+meio x6=174I+12M -> 377I+12M cada.
        # Fundos 8.000 dono esta: par 20I x7=140; ímpar recua 7.600=
        # meio+18I+meio x6=108I+12M -> 248I+12M.
        por_parede = {e["parede_id"]: Counter(b["tipo"] for f in e["fiadas"]
                                              for b in f["blocos"])
                      for e in p["elevacoes"]}
        self.assertEqual(dict(por_parede["P-LATERAL-D"]), {"inteiro": 377, "meio": 12})
        self.assertEqual(dict(por_parede["P-FUNDOS"]), {"inteiro": 248, "meio": 12})
        self.assertEqual(p["total_blocos"], 1274)
        self.assertEqual(p["quantitativo_por_tipo"],
                         {"canaleta": 11, "inteiro": 1193, "meio": 70})
        self.assertEqual(p["rt"], "")
        self.assertIn("NÃO APROVADO", p["prefeitura"])

    def test_estrutural_sem_rt_recusa(self):
        with self.assertRaisesRegex(RecusaPaginacao, "estrutural sem.*RT"):
            paginar(modelo([parede("E1", 4000, classificacao="estrutural")]))
        p = paginar(modelo([parede("E2", 4000)]))
        self.assertEqual(p["elevacoes"][0]["classificacao"],
                         "estudo declarado (sem RT)")

    def test_preco_proibido_sinapi_candidato(self):
        m = modelo_golden()
        m["paredes"][0]["preco"] = 1
        with self.assertRaisesRegex(RecusaPaginacao, "preço proibido.*0/147"):
            paginar(m)
        m = modelo_golden()
        m["sinapi"] = {"uf": "MG", "estado": "confirmado"}
        with self.assertRaisesRegex(RecusaPaginacao, "0/147"):
            paginar(m)
        p = paginar(modelo_golden())
        self.assertEqual(p["sinapi"], {"uf": "MG", "estado": "candidato",
                                       "cobertura_confirmada": "0/147",
                                       "precifica": False})
        self.assertNotIn("R$", str(p))

    def test_multifamiliar_10x20_recusa_citando_lei(self):
        for uso in ("multifamiliar", "misto", "economico_local"):
            m = modelo_golden()
            m["uso"] = uso
            with self.assertRaisesRegex(RecusaPaginacao,
                                        "LC 156/2008 Anexo III.*300 m²/12 m"):
                paginar(m)

    def test_sem_catalogo_declarado_recusa(self):
        m = modelo_golden()
        m["catalogo"] = {"blocos": catalogo_fixture()["blocos"]}
        with self.assertRaisesRegex(RecusaPaginacao, "sem fonte/data"):
            paginar(m)

    def test_regressao_hash(self):
        h1 = paginar(modelo_golden())["hash_modelo"]
        m = modelo_golden()
        m["paredes"][2]["comprimento_mm"] += 400  # muda um bloco por fiada
        h2 = paginar(m)["hash_modelo"]
        self.assertNotEqual(h1, h2)
        self.assertEqual(h1, paginar(modelo_golden())["hash_modelo"])  # desfazer volta


if __name__ == "__main__":
    unittest.main()
