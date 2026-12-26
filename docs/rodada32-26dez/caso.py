#!/usr/bin/env python3
"""Caso de referencia ficticio rotulado da rodada 20: casa
unifamiliar em lote 10x20 m em Lavras (regua da casa), terreno em
declive de 4 m, cozinha planejada em L e familias instanciadas no
modelo federado de um GUID. Limites de RT sao ficticios declarados
so para conferir a aritmetica; faltas de proposito provam que o
sistema acusa em vez de encolher no papel."""
from __future__ import annotations
import json
from pathlib import Path
from comum import SELO
import cozinha
import familias
import topos
from federado import ModeloFederado, lavras_regua

KML_FICTICIO = """<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2"><Document>
<Placemark><name>lote ficticio 10x20</name>
<ExtendedData><Data name="uso"><value>unifamiliar ficticio</value></Data></ExtendedData>
<Polygon><outerBoundaryIs><LinearRing><coordinates>
-45.000000,-21.250000,0 -44.999904,-21.250000,0
-44.999904,-21.249819,4 -45.000000,-21.249819,4
-45.000000,-21.250000,0
</coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark>
<Placemark><name>acesso ficticio</name><LineString><coordinates>
-45.000000,-21.250000,0 -44.999950,-21.249900,2
</coordinates></LineString></Placemark>
</Document></kml>"""

def caso():
    r = {}
    kml = topos.kml_importar(KML_FICTICIO)
    anel = [(p[0], p[1]) for p in kml["detalhes"]["_pontos"][0]["pontos_lonlatalt"]]
    r["kml"] = {k: v for k, v in kml.items()}
    r["kml"]["detalhes"] = {k: v for k, v in kml["detalhes"].items()
                            if k != "_pontos"}
    r["area_lote"] = topos.area_perimetro(anel, -21.25)
    r["lavras_unifamiliar"] = lavras_regua("unifamiliar", 10, 20)
    r["lavras_multifamiliar_no_10x20"] = lavras_regua(
        "multifamiliar", 10, 20, certidao_rt="ficticia do caso")
    r["declividade_lote"] = topos.declividade(4, 20, maxima_rt=0.30)
    r["curvas"] = topos.curvas_nivel(
        [(0, 0, 0), (10, 0, 0), (0, 20, 4), (10, 20, 4), (5, 10, 2)],
        equidistancia_m=1.0)
    r["curvas_sem_rt"] = topos.curvas_nivel(
        [(0, 0, 0), (10, 0, 0), (0, 20, 4)])
    r["secao_acesso"] = topos.secao_perfil(
        [(0, 0, 0), (5, 10, 1.8), (5, 20, 4.3)])
    r["talude_bancadas"] = topos.talude_bancadas(
        4, relacao_hv_rt=1.5, altura_bancada_rt=1.5, largura_berma_rt=0.6)
    r["talude_estreito_falta"] = topos.talude_relacao_hv(
        4, 4.0, minima_h_por_v_rt=1.5)
    r["estrada"] = topos.estrada_trechos(
        [(18, 1.8), (10, 2.5)], largura_m=3.0, inclinacao_maxima_rt=0.15)
    r["escada_declive"] = topos.escada_declive(
        4, espelho_alvo_rt=0.17, piso_m_rt=0.28,
        degraus_por_lance_rt=12, largura_m=1.2)
    r["plato"] = topos.plato_corte_aterro(
        [[4, 4, 4], [2, 2, 2], [0, 0, 0]], cota_plato_m=2, celula_m=5)
    r["valeta_sem_fonte"] = topos.valeta_drenagem(200)
    r["valeta_caso"] = topos.valeta_drenagem(
        200, intensidade_mm_h=100,
        intensidade_fonte="ficticia do caso, nao e dado de Lavras",
        coeficiente_rt=0.8)
    r["muro_arrimo"] = topos.muro_arrimo_familia(10, 1.5, espessura_m_rt=0.2)
    r["muro_sem_espessura"] = topos.muro_arrimo_familia(10, 1.5)
    r["fotogrametria_sem_captura"] = topos.ficha_fotogrametria()
    r["link_google_earth"] = topos.link_google_earth(-21.25, -45.0)

    # cozinha em L: parede 2 nao cabe de proposito (-200 mm)
    r["cozinha_layout_l"] = cozinha.layout_paredes([
        (3600, [("balcao_pia", 1200), ("balcao_gaveteiro", 600),
                ("balcao_canto_l", 900), ("balcao_portas", 700)]),
        (2400, [("balcao_canto_l", 900), ("nicho_cooktop", 800),
                ("balcao_portas", 900)])], layout="L")
    r["cozinha_fora_da_faixa"] = cozinha.modulo_ajustavel(
        "balcao_portas", largura_mm=1500)
    r["triangulo"] = cozinha.triangulo_trabalho(
        (0.6, 0.3), (2.4, 0.3), (3.3, 2.1), soma_maxima_rt=8.0)
    r["acabamento_madeira_sem_fonte"] = cozinha.acabamento_ficha(
        "madeira_macica", especie="especie afirmada sem fonte")
    r["ferragens"] = cozinha.ferragens(
        [("balcao_portas", 2), ("balcao_gaveteiro", 1),
         ("aereo_portas", 2), ("paneleiro", 1)])
    r["eletro_sem_fabricante"] = cozinha.eletro_nicho("geladeira", 800)
    r["eletro_caso"] = cozinha.eletro_nicho(
        "geladeira", 800, dimensoes_fabricante_mm=(700, 1800, 650),
        folga_rt_mm=25)

    # federado: parede ancorada, cozinha hospedada, familias
    modelo = ModeloFederado("casa ficticia lote 10x20 declive")
    modelo.definir_nivel("terreo", 0.0)
    modelo.definir_nivel("cobertura", 2.8)
    parede = modelo.parede_ancorada("parede-cozinha", 3.6,
                                    "terreo", "cobertura")
    r["parede_antes"] = dict(parede)
    modelo.mover_nivel("cobertura", 3.0)
    r["parede_depois_nivel"] = dict(modelo.paredes[parede["guid"]])
    mod = modelo.inserir_modulo_cozinha("balcao_pia", "pia-cozinha",
                                        1200, parede["guid"])
    r["modulo_antes"] = {k: mod[k] for k in
                         ("guid", "largura_mm", "area_chapa_m2", "estado")}
    mod2 = modelo.editar_largura_cozinha(mod["guid"], 1000)
    r["modulo_depois"] = {k: mod2[k] for k in
                          ("guid", "largura_mm", "area_chapa_m2", "estado")}
    modelo.inserir_modulo_cozinha("balcao_gaveteiro", "gaveteiro-cozinha",
                                  600, parede["guid"])
    modelo.inserir_modulo_cozinha("aereo_portas", "aereo-cozinha",
                                  800, parede["guid"])
    r["plano_corte_modelo"] = modelo.plano_corte_do_modelo()
    r["plano_corte_veio"] = modelo.plano_corte_do_modelo(
        veio_respeitado=True)
    pecas = [p for i in modelo.instancias.values() for p in i.get("pecas", [])]
    r["fita_borda"] = cozinha.fita_borda_m(pecas)
    insts = [modelo.inserir_familia(t, n, nivel="terreo")
             for t, n in [("muro-arrimo", "muro-fundo"),
                          ("escada-terreno", "escada-declive"),
                          ("arvore-generica", "arvore-frente"),
                          ("geladeira-nicho", "nicho-geladeira"),
                          ("rampa-acessivel", "rampa-acesso")]]
    r["familias_instancias"] = [
        {k: i[k] for k in ("nome", "tipo", "guid", "nivel",
                           "campos_ausentes")} for i in insts]
    r["cena"] = familias.orcamento_cena(
        list(modelo.instancias.values()), orcamento_triangulos_rt=5000)
    r["catalogo_total"] = familias.catalogo()["total"]
    r["terceiro_sem_licenca"] = familias.ficha_terceiro("modelo-de-terceiro")
    r["manifesto"] = modelo.manifesto()
    return {"resultados": r, "selo": SELO,
            "rotulo": "caso ficticio de conferencia, sem dado real"}

def vista_svg():
    return topos.vista_aerea_svg(
        [(0, 0), (10, 0), (10, 20), (0, 20)],
        curvas_xy=[{"pontos": [(0, y), (10, y)], "rotulo": f"cota {c} m"}
                   for y, c in [(5, 1), (10, 2), (15, 3)]],
        estrada_xy=[(1.5, 0), (1.5, 12)],
        escada_xy=[(8.5, 2), (8.5, 10)],
        elementos=[{"tipo": "casa", "x": 5, "y": 14, "rotulo": "Casa no plato"},
                   {"tipo": "arvore", "x": 8.5, "y": 17, "rotulo": "Arvore"}],
        titulo="Lote 10 x 20 m em declive (caso ficticio)")

if __name__ == "__main__":
    saida = Path(__file__).parent / "saida"
    saida.mkdir(exist_ok=True)
    (saida / "caso-referencia.json").write_text(
        json.dumps(caso(), ensure_ascii=False, indent=1), encoding="utf-8")
    (saida / "biblioteca-familias.json").write_text(
        json.dumps(familias.catalogo(), ensure_ascii=False, indent=1),
        encoding="utf-8")
    (saida / "vista-aerea-terreno.svg").write_text(vista_svg(),
                                                   encoding="utf-8")
    print("saida gravada em", saida)
