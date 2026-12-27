import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from aurion_flora_exterior import deck, pergolado, escada_terreno, pedras, Recusa

P = {"fonte": "ensaio declarado", "data": "2026-12-27"}
ok = 0
def t(cond, nome):
    global ok
    assert cond, nome; ok += 1

d = deck([(0,0),(6,0),(6,4),(0,4)], 0.14, 0.005, 3.0, 0.4, perda_pct=10, premissa=P)
t(d["area_m2"] == 24.0, "deck area")
t(abs(d["linear_tabuas_m"] - 24/0.145) < 0.01, "deck linear")
t(d["pecas_comerciais"] == 61, "deck pecas")  # ceil(165.52*1.1/3)=61
t(d["linear_barrotes_m"] == 60.0, "barrotes")
pg = pergolado(4, 6, 2.6, 0.6, premissa=P)
t(pg["vigas"] == 11 and pg["madeira_vigas_m"] == 44.0, "pergolado vigas")
t(pg["pilares"] == 4 and pg["madeira_pilares_m"] == 10.4, "pergolado pilares")
e = escada_terreno(2.36, 1.2, 0.18, 0.28, patamar_a_cada=8, premissa=P)
t(e["degraus"] == 14, "escada degraus")  # ceil(2.36/0.18)=14
t(abs(e["espelho_real_m"]*14 - 2.36) < 0.01, "espelho reconcilia")
t(e["patamares"] == 1, "patamar")
p1 = pedras("borda_lago", borda_m=33.245, espacamento_m=1.0, seed=42,
            densidade_kg_m3=2600, premissa=P)
t(p1["total"] == 34, "pedras borda total")
t(sum(p1["quotas_por_tamanho"]) == 34, "quotas soma")
t(isinstance(p1["peso_kg"], float) and p1["peso_kg"] > 0, "peso com premissa")
p2 = pedras("borda_lago", borda_m=33.245, espacamento_m=1.0, seed=42)
t(p2["hash_arranjo"] == p1["hash_arranjo"], "seed reproduzivel")
t("AUSENCIA" in p2["peso_kg"], "peso ausencia sem densidade")
pa = pedras("area", area_m2=24, densidade_m2=0.5, seed=7)
t(pa["total"] == 12, "pedras area")
for fn, nome in [(lambda: deck([(0,0),(1,0),(1,1)],0,0,3,0.4), "deck invalido"),
                 (lambda: escada_terreno(0,1.2,0.18,0.28), "escada invalida"),
                 (lambda: pedras("area", area_m2=10), "pedras sem densidade"),
                 (lambda: pedras("quantidade", quantidade=5, mistura_pct=(50,30,10)), "mistura"),
                 (lambda: pergolado(4,6,2.6,0.6, premissa={"fonte":"x"}), "premissa sem data")]:
    try:
        fn(); raise AssertionError(nome)
    except Recusa:
        ok += 1
print(f"{ok}/{ok} testes OK")
