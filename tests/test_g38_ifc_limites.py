"""G38 (gate P0): arquivo BIM/IFC como entrada hostil.

Tetos duros de tamanho/complexidade no parser IFC vigente
(docs/rodada52-26dez/ifc_viewer.py) e na leitura de arquivo
(ensaio_ifc.ensaiar_arquivo): acima do teto, recusa nomeada
sem clamp -- nunca truncar nem processar em parte. Arquivo
valido dentro dos tetos continua aceito e a recusa nao altera
estado anterior. Roda no CI da main (pytest na raiz).
"""
import sys
from pathlib import Path

import pytest

BASE = (Path(__file__).resolve().parent.parent
        / "docs" / "rodada52-26dez")
sys.path.insert(0, str(BASE))

import ensaio_ifc as ei  # noqa: E402
import ifc_viewer as iv  # noqa: E402

CABECALHO = [
    "ISO-10303-21;",
    "HEADER;",
    "FILE_DESCRIPTION(('g38'),'2;1');",
    "FILE_NAME('g38.ifc','2026-12-26T00:00:00',(''),(''),"
    "'','','');",
    "FILE_SCHEMA(('IFC4'));",
    "ENDSEC;",
    "DATA;",
]
RODAPE = ["ENDSEC;", "END-ISO-10303-21;"]
PROJETO = "#1=IFCPROJECT('0000000000000000000000',$,'g38',"
PROJETO += "$,$,$,$,$,$);"


def _ifc(entidades_extra=()):
    linhas = CABECALHO + [PROJETO] + list(entidades_extra)
    return "\n".join(linhas + RODAPE) + "\n"


def test_tetos_declarados():
    assert iv.LIMITE_BYTES_IFC == 50 * 1024 * 1024
    assert iv.LIMITE_ENTIDADES_IFC == 250_000
    assert iv.LIMITE_LINHAS_IFC == 400_000
    assert iv.LIMITE_LINHA_IFC == 1_000_000


def test_valido_dentro_dos_tetos_aceito():
    analise = iv.analisar_ifc(_ifc(["#2=IFCPERSON($,$,$,$,$,$,$,$);"]))
    assert analise["total_entidades"] == 2


def test_acima_do_teto_de_bytes_recusado(monkeypatch):
    monkeypatch.setattr(iv, "LIMITE_BYTES_IFC", 200)
    with pytest.raises(ValueError, match="teto de 200 bytes"):
        iv.analisar_ifc(_ifc())


def test_acima_do_teto_de_entidades_recusado(monkeypatch):
    monkeypatch.setattr(iv, "LIMITE_ENTIDADES_IFC", 3)
    extras = [f"#{n}=IFCPERSON($,$,$,$,$,$,$,$);"
              for n in range(2, 6)]
    with pytest.raises(ValueError, match="teto de 3 entidades"):
        iv.analisar_ifc(_ifc(extras))


def test_linha_gigante_recusada(monkeypatch):
    monkeypatch.setattr(iv, "LIMITE_LINHA_IFC", 120)
    gigante = "#2=IFCPERSON('" + "A" * 200 + "',$,$,$,$,$,$,$);"
    with pytest.raises(ValueError, match="linha IFC acima do teto"):
        iv.analisar_ifc(_ifc([gigante]))


def test_acima_do_teto_de_linhas_recusado(monkeypatch):
    monkeypatch.setattr(iv, "LIMITE_LINHAS_IFC", 10)
    extras = [f"#{n}=IFCPERSON($,$,$,$,$,$,$,$);"
              for n in range(2, 8)]
    with pytest.raises(ValueError, match="teto de 10 linhas"):
        iv.analisar_ifc(_ifc(extras))


def test_arquivo_acima_do_teto_recusado_sem_ler_tudo(
        tmp_path, monkeypatch):
    monkeypatch.setattr(iv, "LIMITE_BYTES_IFC", 200)
    alvo = tmp_path / "grande.ifc"
    alvo.write_text(_ifc(), encoding="utf-8")
    with pytest.raises(ValueError, match="teto de 200 bytes"):
        ei.ensaiar_arquivo(alvo)


def test_binario_glb_e_ifczip_recusados(tmp_path):
    for nome, dados in (("modelo.glb", b"glTF\x02\x00\x00\x00"),
                        ("modelo.ifczip", b"PK\x03\x04\xff\xfe")):
        alvo = tmp_path / nome
        alvo.write_bytes(dados)
        with pytest.raises(ValueError, match="recusado sem clamp"):
            ei.ensaiar_arquivo(alvo)


def test_recusa_nao_altera_estado_anterior(monkeypatch):
    class Modelo:
        pass

    modelo = Modelo()
    modelo.ifc_importado = {"total_entidades": 1}
    antes = dict(modelo.ifc_importado)
    monkeypatch.setattr(iv, "LIMITE_ENTIDADES_IFC", 1)
    with pytest.raises(ValueError, match="entidades"):
        iv.importar_ifc(
            modelo, _ifc(["#2=IFCPERSON($,$,$,$,$,$,$,$);"]))
    assert modelo.ifc_importado == antes
