#!/usr/bin/env python3
"""Rodada 49: entrega comercial — SBOM CycloneDX da varredura
real, scanner de segredos, instalacao limpa de um comando em
copia isolada, intake do RT com os 21 campos e pre-checagem
do arquivo aberto; ENT-01/ENT-02, indice R49 das 35 folhas e
viewport com aba Entrega. Licenca, cobranca, campos do RT e
abertura em terceiro seguem ausencia declarada."""
import csv
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

import entrega as en  # noqa: E402
import ifc_viewer as iv  # noqa: E402
import navegacao as nv  # noqa: E402
import pranchas_rodada49 as pr49  # noqa: E402

AUS = "ausencia_declarada"


def _modelo():
    return en.modelo_caso_entrega()


def _conteudos(modelo):
    conteudos = dict(pr49.pranchas_rodada49(modelo))
    for _c, _d, arquivo, _p in en.FOLHAS_R49:
        caminho = BASE / "pranchas" / arquivo
        if arquivo not in conteudos and caminho.exists():
            conteudos[arquivo] = caminho.read_text(
                encoding="utf-8")
    return conteudos


def _recusa(fn):
    try:
        fn()
    except ValueError:
        return True
    return False


def test_abas_grupos_r49_cobertura():
    v = nv.validar_grupos(en.GRUPOS_R49, en.ABAS_R49)
    assert v["grupos"] == 6 and v["abas"] == 33
    assert v["maior_grupo"] == 11
    projeto = dict((g, m) for g, _r, m in en.GRUPOS_R49)
    assert len(projeto["projeto"]) == 7
    assert "entrega" in projeto["projeto"]


def test_sbom_cyclonedx_hashes_e_licencas():
    sbom = en.sbom()
    assert sbom["bomFormat"] == "CycloneDX"
    assert sbom["specVersion"] == "1.5"
    nomes = {c["name"] for c in sbom["components"]}
    assert {"entrega.py", "aurion.py", "navegacao.py"} <= nomes
    comp = next(c for c in sbom["components"]
                if c["name"] == "entrega.py")
    esperado = hashlib.sha256(
        (BASE / "entrega.py").read_bytes()).hexdigest()
    assert comp["hashes"][0]["content"] == esperado
    licenca = sbom["metadata"]["component"]["licenses"][0]
    assert AUS in licenca["license"]["name"]  # dono decide
    assert sbom["aurion_dependencias_externas"] == []


def test_imports_so_stdlib_e_local():
    imp = en.varredura_imports()
    assert imp["externos"] == []
    assert "entrega" in imp["modulos_locais"]
    assert "hashlib" in imp["biblioteca_padrao"]


def test_scanner_segredos_zero_e_detecta():
    scan = en.scanner_segredos()
    assert scan["total_achados"] == 0
    assert scan["arquivos_varridos"] > 100
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "x.py").write_text(
            "api" + "_key = 'valor-ficticio-longo'\n",
            encoding="utf-8")
        achado = en.scanner_segredos(Path(tmp))
        assert achado["total_achados"] == 1
        assert "valor-ficticio" not in json.dumps(achado)


def test_manifesto_instalacao_um_comando():
    man = en.manifesto_instalacao()
    assert man["dependencias_externas"] == []
    assert man["rede_necessaria"] is False
    assert "aurion.py demo" in man["comandos"]["demo"]
    assert man["total_arquivos"] == len(man["arquivos"]) > 100
    assert all(len(a["sha256"]) == 64 for a in man["arquivos"])


def test_instalacao_limpa_copia_isolada():
    """Copia isolada sem o fundador: demo de um comando gera
    viewport, arquivo aberto, indice, SBOM e formulario."""
    with tempfile.TemporaryDirectory() as tmp:
        copia = Path(tmp) / "aurion"
        shutil.copytree(
            BASE, copia,
            ignore=shutil.ignore_patterns(
                "__pycache__", "screenshots", "identidade",
                "*.png"))
        saida = Path(tmp) / "saida"
        env = {**os.environ, "PYTHONPATH": "",
               "PYTHONNOUSERSITE": "1"}
        proc = subprocess.run(
            [sys.executable, "-I", "aurion.py", "demo",
             "--saida", str(saida)],
            cwd=copia, env=env, capture_output=True,
            text=True, timeout=120)
        assert proc.returncode == 0, proc.stderr
        resultado = json.loads(proc.stdout)
        assert resultado["estado"] == "anteprojeto"
        for nome in ("index.html", "modelo-anteprojeto.ifc",
                     "indice-entrega.json", "sbom.cdx.json",
                     "rt-formulario.json"):
            assert (saida / nome).exists(), nome
        html = (saida / "index.html").read_text(
            encoding="utf-8")
        assert "Entrega — pacote do projeto" in html
        diag = subprocess.run(
            [sys.executable, "-I", "aurion.py", "diagnostico"],
            cwd=copia, env=env, capture_output=True,
            text=True, timeout=120)
        assert diag.returncode == 0, diag.stderr
        assert json.loads(diag.stdout)[
            "dependencias_externas"] == []


def test_campos_rt_21_nomeados_ausentes():
    campos = en.campos_rt(_modelo())
    assert len(campos) == 21
    assert len({c["id"] for c in campos}) == 21
    assert all(c["estado"] == AUS for c in campos)
    origens = {c["origem"] for c in campos}
    assert origens == {"comercial", "combinacoes", "limites"}
    form = en.formulario_rt(_modelo())
    assert form["declarados_reais"] == 0


def test_validar_rt_ficticio_contagem_sem_veredito():
    r = en.validar_declaracao_rt(
        _modelo(), en.declaracao_rt_exemplo_ficticia())
    assert r["campos_declarados"] == 2
    assert r["campos_total"] == 21
    assert len(r["campos_ausentes"]) == 19
    assert r["executivo"].startswith("bloqueado")
    assert r["veredito"] == AUS


def test_validar_rt_recusa_sem_clamp():
    m = _modelo()
    base = en.declaracao_rt_exemplo_ficticia()
    sem_fonte = {**base, "fonte": ""}
    assert _recusa(lambda: en.validar_declaracao_rt(m, sem_fonte))
    sem_registro = json.loads(json.dumps(base))
    sem_registro["rt"]["registro"] = ""
    assert _recusa(
        lambda: en.validar_declaracao_rt(m, sem_registro))
    desconhecido = json.loads(json.dumps(base))
    desconhecido["campos"]["campo_inventado"] = 1.0
    assert _recusa(
        lambda: en.validar_declaracao_rt(m, desconhecido))
    negativo = json.loads(json.dumps(base))
    negativo["campos"]["limite_momento_viga_knm"] = -1
    assert _recusa(lambda: en.validar_declaracao_rt(m, negativo))
    texto = json.loads(json.dumps(base))
    texto["campos"]["limite_momento_viga_knm"] = "25"
    assert _recusa(lambda: en.validar_declaracao_rt(m, texto))


def test_precheque_ifc_limpo_e_defeito_detectado():
    texto = iv.exportar_ifc(_modelo())
    pre = en.prechecar_ifc(texto)
    assert pre["esquema_declarado"] == "IFC4"
    assert pre["referencias_pendentes"] == []
    assert pre["globalids_duplicados"] == []
    assert pre["precheque"] == "sem_defeito_detectado"
    assert pre["certificado"] is False
    assert pre["abertura_terceiro"] == AUS
    cabeca, _, corpo = texto.partition("DATA;")
    adulterado = (cabeca + "DATA;"
                  + corpo.replace(
                      "ENDSEC;",
                      "#999999=IFCWALL(#888888);\nENDSEC;", 1))
    defeito = en.prechecar_ifc(adulterado)
    assert defeito["precheque"] == "defeito_detectado"
    assert 888888 in defeito["referencias_pendentes"]


def test_indice_r49_35_folhas_hash_e_bloqueio():
    m = _modelo()
    conteudos = _conteudos(m)
    idx = en.indice_r49(m, conteudos)
    assert idx["total_folhas"] == 35
    codigos = [f["folha"] for f in idx["folhas"]]
    assert codigos[-2:] == ["ENT-01", "ENT-02"]
    for folha in idx["folhas"]:
        assert folha["estado"] == "anteprojeto"
        assert folha["executivo"].startswith("bloqueado")
        svg = conteudos[Path(folha["arquivo"]).name]
        assert folha["sha256"] == hashlib.sha256(
            svg.encode("utf-8")).hexdigest()


def test_indice_csv_35_linhas():
    m = _modelo()
    linhas = list(csv.reader(io.StringIO(
        pr49.indice_csv(m, _conteudos(m)))))
    assert len(linhas) == 36
    assert linhas[-1][0] == "ENT-02"


def test_pranchas_ent_selo_e_campo_vazio():
    m = _modelo()
    pranchas = pr49.pranchas_rodada49(m)
    assert set(pranchas) == {"ENT-01-sbom-instalacao.svg",
                             "ENT-02-intake-rt-ifc.svg"}
    for svg in pranchas.values():
        assert "Rev. R49" in svg
        assert "____" in svg
        assert "anteprojeto" in svg.lower()


def test_guids_normas_ausencias_proxy():
    mem = en.memoria(_modelo())
    assert mem["triangulos_modelo_leve"] == 220
    assert mem["triangulos_render"] == 16000
    assert any("CycloneDX" in n for n in mem["normas_citadas"])
    assert any("0/21" in a for a in mem["ausencias_declaradas"])
    assert "projetista" in mem["selo"]


def test_consolidados_r45_r46_intactos():
    mem = en.memoria(_modelo())
    cons = mem["consolidado_r45"]
    assert cons["campos_rt_total"] == 21
    assert cons["campos_rt_declarados"] == 0
    orc = mem["orcamento_r46"]
    assert orc["precificados"] == 0 or "0/5" in json.dumps(orc)


def test_matriz_par_a_par_no_modelo():
    pares = en.matriz_par_a_par(_modelo())
    assert len(pares) == 4
    assert all(p["no_modelo"] for p in pares)


def test_memoria_md_json_gerados():
    md = (BASE / "memoria-entrega.md").read_text(
        encoding="utf-8")
    assert "35 folhas" in md and "ENT-01" in md
    dados = json.loads((BASE / "memoria-entrega.json")
                       .read_text(encoding="utf-8"))
    assert dados["indice_r49"]["total_folhas"] == 35
    sbom = json.loads((BASE / "sbom.cdx.json").read_text(
        encoding="utf-8"))
    assert sbom["bomFormat"] == "CycloneDX"
    form = json.loads((BASE / "rt-formulario.json").read_text(
        encoding="utf-8"))
    assert form["total_campos"] == 21


def test_viewport_entrega_sem_bastidor():
    html = (BASE / "index.html").read_text(encoding="utf-8")
    assert 'data-aba="entrega"' in html
    assert 'data-grupo="projeto"' in html
    assert "Entrega — pacote do projeto" in html
    assert "35 folhas" in html and "ENT-01" in html
    assert "overlay-entrega" in html
    for bastidor in ("SINAPI", "Cartografia", "Instagram"):
        assert bastidor not in html


def test_lavras_regua_e_selo():
    mem = en.memoria(_modelo())
    assert "10x20" in mem["projeto_tipo"]
    assert "300 m2/12 m" in mem["lavras"]
    assert "anteprojeto" in mem["selo"]
