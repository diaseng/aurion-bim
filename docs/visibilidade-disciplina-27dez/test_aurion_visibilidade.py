import aurion_visibilidade_disciplina as V

def test_tubos_so_hidraulica():
    for tubo in ("tubo-agua-fria","tubo-esgoto","tubo-pluvial","tubo-agua-quente"):
        assert V.estado_visibilidade("Netuno", tubo) == "solido"
        for m in ("Jupiter","Vulcano","Vesta","Flora","Apolo"):
            assert V.estado_visibilidade(m, tubo) == "oculto", (m, tubo)

def test_condutos_cada_um_na_sua():
    assert V.estado_visibilidade("Jupiter","eletroduto") == "solido"
    assert V.estado_visibilidade("Netuno","eletroduto") == "oculto"
    assert V.estado_visibilidade("MEP","duto-hvac") == "solido"
    assert V.estado_visibilidade("Jupiter","duto-hvac") == "oculto"
    assert V.estado_visibilidade("Apolo","cabo-cc-ca-solar") == "solido"
    assert len(V.CONDUTOS) >= 12

def test_alvenaria_fantasma_todas():
    for m in V.MODULOS:
        esperado = "solido" if m == "Vesta" else "fantasma"
        assert V.estado_visibilidade(m, "parede-alvenaria") == esperado, m

def test_arquitetura_base2d():
    for m in ("Netuno","Jupiter","Vulcano","MEP"):
        assert V.estado_visibilidade(m, "porta") == "base2d"
        assert V.estado_visibilidade(m, "janela") == "base2d"

def test_todos_modulos_tem_solidos():
    for m in V.MODULOS:
        solidos = [e[0] for e in V.ELEMENTOS if V.estado_visibilidade(m,e[0])=="solido"]
        assert solidos, m
        assert all(V.DONO[s] == m for s in solidos), m

def test_matriz_completa():
    mat = V.matriz()
    assert set(mat) == set(V.MODULOS)
    for m in V.MODULOS:
        assert len(mat[m]) == len(V.ELEMENTOS)
        assert set(mat[m].values()) <= {"solido","fantasma","base2d","oculto"}

def test_prancha_2d_netuno():
    p = V.prancha_2d("Netuno")
    assert "tubo-esgoto" in p["solidos"] and "eletroduto" not in p["solidos"]
    assert all(i["simbolo_2d"] for i in p["itens"])
    fantasma = [i for i in p["itens"] if i["elemento"]=="parede-alvenaria"][0]
    assert fantasma["estado"] == "fantasma" and fantasma["alpha"] == V.ALPHA_FANTASMA
    assert p["selo_rt"] == "vazio" and p["prefeitura"] == "NÃO APROVADO"

def test_viewport_3d_jupiter():
    v = V.viewport_3d("Jupiter")
    assert "eletroduto" in v["solidos_3d"] and "tubo-esgoto" not in v["solidos_3d"]
    assert "parede-alvenaria" in v["fantasmas_3d"]
    assert v["proxy_tris"] < v["render_tris_solidos"]

def test_clash_oculto_continua_federado():
    cena = V.cena_ensaio()
    pares = {(c["a"], c["b"]) for c in cena["clash"]}
    assert ("viga","tubo-esgoto") in pares
    clash = [c for c in cena["clash"] if c["a"]=="viga" and c["b"]=="tubo-esgoto"][0]
    # na tela Netuno a viga está oculta, mas o clash existe e nomeia as duas
    assert clash["visivel_em"]["Netuno"] == ["oculto","solido"]
    assert clash["disciplinas"] == ["Vulcano","Netuno"]

def test_mercurio_federado_fantasma():
    assert V.estado_visibilidade("Mercurio","tubo-esgoto") == "fantasma"
    assert V.estado_visibilidade("Mercurio","marcador-clash") == "solido"

def test_saturno_tabela_geometria_fantasma():
    assert V.estado_visibilidade("Saturno","item-orcamento") == "solido"
    assert V.estado_visibilidade("Saturno","pilar") == "fantasma"

def test_ocultar_nao_apaga():
    cena = V.cena_ensaio()
    assert len(cena["cena"]) == 8 and cena["elementos"] == len(V.ELEMENTOS)
    assert cena["matriz_resumo"]["Netuno"]["oculto"] > 0

def test_recusas():
    for fn in (lambda: V.estado_visibilidade("X","pilar"),
               lambda: V.estado_visibilidade("Vesta","inexistente")):
        try: fn(); assert False
        except ValueError: pass

def test_guid_estavel():
    g1,_ = V.guid_elemento("tubo-esgoto",{"dn":100})
    g2,_ = V.guid_elemento("tubo-esgoto",{"dn":100})
    assert g1 == g2
