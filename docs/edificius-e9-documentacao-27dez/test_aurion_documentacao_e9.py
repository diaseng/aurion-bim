import json, tempfile
from pathlib import Path
from aurion_documentacao_e9 import (Conjunto, Elemento, Norte, Prancha, Recusa,
                                    conjunto_dxf, conjunto_pdf, gerar_pacote,
                                    lista_pranchas, prancha_svg, prova_kitnets,
                                    selo_texto)

def recusa(fn, trecho):
    try:
        fn()
    except Recusa as e:
        assert trecho in str(e), e
    else:
        raise AssertionError(f"esperava recusa {trecho}")

def test_prova_cobertura():
    c = prova_kitnets(); cob = c.cobertura()
    assert cob["pranchas"] == 5 and cob["sem_prancha"] == []
    assert cob["elementos"] == cob["elementos_documentados"] == 12
    assert "TOP-0004" in cob["guid_em_varias_pranchas"]

def test_selo_norte_rt_prefeitura():
    c = prova_kitnets(); txt = "\n".join(selo_texto(c, c.pranchas[0]))
    assert "SELO GENÉRICO DECLARADO" in txt and "NÃO APROVADO" in txt
    assert "NORTE VERDADEIRO" in txt and "ART/RRT: ____" in txt

def test_norte_magnetico_exige_fonte():
    recusa(lambda: Norte("magnetico").validar(), "SEM_DECLINACAO")
    recusa(lambda: Norte("magnetico", -21.0).validar(), "SEM_FONTE_DATA")
    n = Norte("magnetico", -21.0, "ensaio declarado", "2026-12-27").validar()
    assert "declinação -21.0" in n.rotulo()

def test_norte_projeto_exige_declarante():
    recusa(lambda: Norte("projeto", angulo_projeto_graus=12.0).validar(),
           "SEM_DECLARANTE_DATA")
    recusa(lambda: Norte("qualquer").validar(), "REFERENCIA_INVALIDA")

def test_recusas_selo():
    c = prova_kitnets(); c.pranchas[0].rt = "Fulano"
    recusa(c.validar, "RT_PREENCHIDO")
    c = prova_kitnets(); c.pranchas[0].prefeitura = "aprovado"
    recusa(c.validar, "PREFEITURA_PREENCHIDA")
    c = prova_kitnets(); c.pranchas[0].status = "APROVADO"
    recusa(c.validar, "STATUS_SEM_NAO_APROVADO")

def test_recusas_codigo_guid_lote():
    c = prova_kitnets(); c.pranchas[0].codigo = "XXX-01"
    recusa(c.validar, "CODIGO_FORA_DO_PREFIXO")
    c = prova_kitnets(); c.pranchas[0].guids.append("TOP-9999")
    recusa(c.validar, "GUID_ORFAO")
    c = prova_kitnets(); c.lote = "10x20"
    recusa(c.validar, "USO_RECUSADO_LOTE_10X20")
    c = prova_kitnets(); c.elementos.append(c.elementos[0])
    recusa(c.validar, "GUID_DUPLICADO")

def test_svg_vista_e_norte():
    c = prova_kitnets(); svg = prancha_svg(c, c.pranchas[3])
    assert "<polyline" in svg and "PIS-0001" in svg and "N ↑ verdadeiro" in svg

def test_pdf_dxf():
    c = prova_kitnets()
    assert conjunto_pdf(c).startswith(b"%PDF-1.4")
    dxf = conjunto_dxf(c)
    assert "AC1009" in dxf and "POLYLINE" in dxf
    assert "PREFEITURA_NAO_APROVADO" in dxf and "NORTE" in dxf

def test_lista_e_hash_deterministico():
    c = prova_kitnets(); lista = lista_pranchas(c)
    assert [p["codigo"] for p in lista] == sorted(p["codigo"] for p in lista)
    assert all(p["rt"] == "" and p["prefeitura"] == "" for p in lista)
    assert all(p["protocolo_formato_ok"] for p in lista)
    assert c.hash_modelo() == prova_kitnets().hash_modelo()

def test_pacote_manifesto():
    with tempfile.TemporaryDirectory() as d:
        m = gerar_pacote(prova_kitnets(), d)
        nomes = {p.name for p in Path(d).iterdir()}
        assert {"TOP-01.svg", "PAI-01.svg", "VIA-01.svg", "PIS-01.svg",
                "CMP-01.svg", "conjunto-terreno.pdf", "conjunto-terreno.dxf",
                "lista-pranchas.json", "lista-pranchas.csv",
                "manifesto.json"} <= nomes
        assert len(m["arquivos_sha256"]) == 9
        assert "não gerado" in m["dwg"]

if __name__ == "__main__":
    testes = [(k, v) for k, v in sorted(globals().items())
              if k.startswith("test_")]
    for nome, fn in testes:
        fn(); print(f"OK {nome}")
    print(f"{len(testes)}/{len(testes)} testes OK")
