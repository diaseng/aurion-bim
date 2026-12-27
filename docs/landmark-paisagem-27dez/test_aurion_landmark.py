import aurion_landmark as L

P = {"fonte": "ensaio declarado", "data": "2026-12-27"}
EXIST = [[100 + 0.2 * i + 0.1 * j for i in range(6)] for j in range(5)]

def modelo():
    return L.aplicar_modificadores(EXIST, 2.0, [
        {"tipo": "pad", "retangulo_celulas": [1, 1, 5, 4], "cota_alvo_m": 100.5}])

def test_pad_corte_aterro_reconcilia():
    m = modelo()
    assert m["corte_m3"] > 0 and m["aterro_m3"] > 0
    assert abs(m["saldo_m3"] - (m["aterro_m3"] - m["corte_m3"])) < 0.001
    assert all(m["proposto"][j][i] == 100.5 for j in range(1, 4) for i in range(1, 5))
    assert m["proposto"][0][0] == EXIST[0][0]

def test_pad_fora_recusa():
    try:
        L.aplicar_modificadores(EXIST, 2.0, [
            {"tipo": "pad", "retangulo_celulas": [0, 0, 99, 2], "cota_alvo_m": 1}])
        assert False
    except ValueError as e:
        assert "PAD_FORA" in str(e)

def test_arrimo_sem_premissa_recusa():
    try:
        L.aplicar_modificadores(EXIST, 2.0, [{"tipo": "arrimo"}]); assert False
    except ValueError as e:
        assert "PREMISSA_SEM_FONTE_DATA" in str(e)

def test_cota_pontual_e_fora():
    m = modelo()
    assert L.cota_pontual(m, 4.0, 4.0) == 100.5
    try:
        L.cota_pontual(m, 999, 0); assert False
    except ValueError:
        pass

def test_declividade_classes_somam_100():
    a = L.analise_declividade(modelo())
    assert abs(sum(c["pct_area"] for c in a["classes"].values()) - 100) < 0.1
    assert a["declividade_max_pct"] > 0

def test_drenagem_d8_acumula():
    d = L.drenagem_d8(modelo())
    assert d["saida_celulas"] >= 5
    assert d["area_contribuicao_m2"] == d["saida_celulas"] * 4.0

def test_jardim_chuva_premissa():
    j = L.jardim_chuva(200, {**P, "chuva_mm": 25, "coef_escoamento": 0.6,
                             "profundidade_util_m": 0.3})
    assert j["volume_m3"] == 3.0 and j["area_jardim_m2"] == 10.0
    try:
        L.jardim_chuva(200, {"chuva_mm": 25}); assert False
    except ValueError:
        pass

def test_hidrico_com_e_sem_teto():
    zonas = [{"nome": "canteiro", "area_m2": 30, "lamina_mm_dia": 4,
              "eficiencia": 0.9, "premissa": P},
             {"nome": "gramado", "area_m2": 50, "lamina_mm_dia": 5,
              "eficiencia": 0.75, "premissa": P}]
    h = L.orcamento_hidrico(zonas)
    assert h["veredito"] == "SEM_TETO_DECLARADO"
    assert abs(h["total_l_dia"] - (133.33 + 333.33)) < 0.1
    h2 = L.orcamento_hidrico(zonas, teto_l_dia=500, premissa_teto=P)
    assert h2["veredito"] == "ATENDE" and h2["margem_l_dia"] > 0

def test_planilha_quarentena_e_total():
    p = L.planilha_plantio([
        {"especie": "ipe", "porte": "muda", "quantidade": 42, **P},
        {"especie": "ipe", "porte": "muda", "quantidade": 8, **P},
        {"especie": "sem fonte", "quantidade": 10}])
    assert p["total_plantas"] == 50 and len(p["quarentena"]) == 1
    assert p["planilha"][0]["quantidade"] == 50

def test_geo_e_norte():
    g = L.geolocalizar({"lat": -21.23, "lon": -45.0, **P,
                        "norte_referencia": "verdadeiro"}, [(100, 100)])
    assert g["pontos"][0]["lat"] > -21.23 and g["pontos"][0]["lon"] > -45.0
    try:
        L.geolocalizar({"lat": -21.23, "lon": -45.0}, [(0, 0)]); assert False
    except ValueError:
        pass

def test_preservacao_conflito_e_sem_dap():
    r = L.preservacao_arvores(
        [{"id": "A1", "x_m": 5, "y_m": 5, "dap_m": 0.4},
         {"id": "A2", "x_m": 50, "y_m": 50, "dap_m": 0.3},
         {"id": "A3", "x_m": 9, "y_m": 9}],
        [(2, 2, 10, 8)], {**P, "raio_por_dap": 12})
    estados = {a["id"]: a["estado"] for a in r["arvores"]}
    assert estados == {"A1": "CONFLITO_COM_PAD", "A2": "PRESERVADA",
                       "A3": "SEM_DAP_DECLARADO"}

def test_pacote_documental_rt_vazio():
    m = modelo()
    p = L.planilha_plantio([{"especie": "ipe", "quantidade": 42, **P}])
    h = L.orcamento_hidrico([{"nome": "z", "area_m2": 10, "lamina_mm_dia": 4,
                              "eficiencia": 0.9, "premissa": P}])
    doc = L.pacote_documental(m, p, h)
    assert doc["rt"] == "" and doc["prefeitura"] == "NAO APROVADO"
    assert len(doc["documentos"]) == 5 and doc["manifesto_hash"]

if __name__ == "__main__":
    import inspect, sys
    testes = [(n, f) for n, f in sorted(globals().items())
              if n.startswith("test_") and inspect.isfunction(f)]
    for nome, fn in testes:
        fn(); print("OK", nome)
    print(f"{len(testes)}/{len(testes)} testes OK")
