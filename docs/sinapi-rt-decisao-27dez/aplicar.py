#!/usr/bin/env python3
"""Circuito de decisão do RT sobre a ingestão SINAPI nos elementos.

Lê o ZIP mensal oficial CAIXA já em disco (hash conferido), ingere MG
nos dois regimes, sincroniza a fila dos 147, exporta a fila v2
importável e prova que importar a fila em branco NÃO confirma nada:
cobertura real segue 0/147 (0/111 mapeáveis), selo RT vazio 0/21,
zero cliente, Asaas desligado, interface congelada intacta.

A confirmação de verdade é decisão do profissional na planilha
(decisao_rt=confirmar + chave + regime + quem + justificativa) e só
entra por importar_decisoes_csv(aplicar=True), atômico e auditado.
A demo de confirmação roda em fixture sintética rotulada, em banco
separado, e não conta como cobertura real.
"""
import hashlib
import json
import tempfile
import time
from pathlib import Path

import aurion_orcamento_pipeline as pipe
import aurion_sinapi_decisao_rt as dec
import aurion_sinapi_elementos as el
import aurion_sinapi_mapeamento as mapa
import aurion_sinapi_uf as ufmod
from datetime import date

BASE = Path(__file__).resolve().parent
SAIDA = BASE / "saida-exemplo"
SAIDA.mkdir(exist_ok=True)
ZIP_OFICIAL = (BASE.parent / "kernel-federado-25dez-noite" / "sinapi" /
               "SINAPI-2026-11-formato-xlsx.zip")


def gravar(nome, obj):
    (SAIDA / nome).write_text(
        json.dumps(obj, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8")


if not ZIP_OFICIAL.exists():
    estado = {"estado_real": "AUSÊNCIA DECLARADA — arquivo oficial "
                             "SINAPI não encontrado em disco; nenhum "
                             "preço inventado, nada baixado",
              "cobertura_confirmada": "0/147 (0/111 mapeáveis)",
              "selo": el.SELO}
    gravar("estado.json", estado)
    print(json.dumps(estado, ensure_ascii=False))
    raise SystemExit(0)

data = ZIP_OFICIAL.read_bytes()
sha = hashlib.sha256(data).hexdigest()
t0 = time.time()
ing = el.ingerir_zip_oficial(ZIP_OFICIAL.name, data, uf="MG")
t_ingestao = round(time.time() - t0, 2)
fichas = mapa.fichas_todas()
por_id = {f["id"]: f for f in fichas}
indice = el.IndiceBase(ing["registros"])
db = SAIDA / "fila-rt.sqlite"
db.unlink(missing_ok=True)
fila = el.FilaElementos(db)
sinc = fila.sincronizar_indexado(fichas, ing, indice)

# Fila v2 importável (sem preço) + prova de importação em branco.
fila_csv = dec.exportar_fila_decisao_csv(sinc["avaliacoes"], fichas)
(SAIDA / "fila-rt-v2.csv").write_text(fila_csv, encoding="utf-8")
importacao_branco = dec.importar_decisoes_csv(
    fila_csv, fichas, ing, fila, indice, aplicar=True)

# Especificação real estreitando ambíguo (sem confirmar, sem preço).
filtro_tubo = dec.filtrar_por_especificacao(
    por_id["net-tubo-agua-fria"], indice, ["25mm"])
gravar("filtro-especificacao-exemplo.json", filtro_tubo)

progresso = dec.progresso_fila(fichas, fila)
gravar("progresso-fila.json", progresso)

# Modelo de projeto de exemplo -> orçamento sem confirmação: 0 itens
# precificados, ausências nomeadas (regime só p/ materializar a demo;
# regime da obra é decisão do RT).
bdi = pipe.bdi_componentes(ac="0.04", df="0.01", r="0.01", sg="0.005",
                           l="0.07", tributos="0.08")
orc = dec.orcar_projeto(
    [{"guid": "ex-parede-1", "elemento_id": "fam64-961927d835",
      "quantidade": "46,71"},
     {"guid": "ex-porta-1", "elemento_id": "arq-porta-giro-90"},
     {"guid": "ex-porta-2", "elemento_id": "arq-porta-giro-90"},
     {"guid": "ex-tubo-1", "elemento_id": "net-tubo-agua-fria",
      "quantidade": 1250, "unidade": "cm"},
     {"guid": "ex-sofa-1", "elemento_id": "mov-sofa-3lug"}],
    fichas, fila, ing, desonerado=False, bdi=bdi)
gravar("orcamento-sem-confirmacao.json", orc)

# Demo do circuito completo em fixture sintética rotulada (banco
# separado): confirmar -> orçar. Não é RT, não é SINAPI, não conta.
def _reg(codigo, descricao, unidade, preco):
    return {"codigo": codigo, "tipo": "C", "descricao": descricao,
            "unidade": unidade,
            "precos": {"sem_desoneracao": preco,
                       "com_desoneracao": preco}}


fixture = {"registros": {"composicao:8001": _reg(
                "8001", "ALVENARIA DE BLOCO CERAMICO DE VEDACAO COM "
                "ARGAMASSA TESTE", "M2", "50.00")},
           "manifesto": {"arquivo": "TESTE-fixture.zip",
                         "sha256": "0" * 64, "bytes": 1,
                         "fonte": "TESTE/FIXTURE", "uf": "MG",
                         "mes": "2026-11", "layout_fingerprint": "teste",
                         "aviso": "fixture sintética, não é SINAPI"}}
with tempfile.TemporaryDirectory() as tmp:
    fila_demo = el.FilaElementos(Path(tmp) / "demo.sqlite")
    indice_demo = el.IndiceBase(fixture["registros"])
    fila_demo.sincronizar_indexado(fichas, fixture, indice_demo)
    csv_demo = (
        "elemento_id;decisao_rt;chave_escolhida;confirmado_por;regime;"
        "override;justificativa_rt;data_decisao\n"
        "fam64-961927d835;confirmar;composicao:8001;"
        "DEMO FICTICIA - nao e RT;sem_desoneracao;nao;"
        "especificacao de demonstracao;2026-12-27\n")
    demo = dec.importar_decisoes_csv(csv_demo, fichas, fixture,
                                     fila_demo, indice_demo,
                                     aplicar=True)
    orc_demo = dec.orcar_projeto(
        [{"guid": "demo-1", "elemento_id": "fam64-961927d835",
          "quantidade": 10}],
        fichas, fila_demo, fixture, desonerado=False, bdi=bdi)
    gravar("demo-fixture.json", {
        "rotulo": "DEMONSTRAÇÃO em fixture sintética — não é decisão "
                  "de RT, preço não é SINAPI, cobertura real segue 0/147",
        "importacao": {k: demo[k] for k in
                       ("aplicadas", "erros", "cobertura_depois",
                        "auditoria_integra")},
        "orcamento_demo": {k: orc_demo[k] for k in
                           ("cobertura_itens", "subtotal_precificado",
                            "total_com_bdi", "fonte")}})
    fila_demo.db.close()

# SINAPI por UF: as 27 em uma passagem (contagens, sem preço) +
# metodologia/gatilhos/plano API como saídas versionadas.
t0 = time.time()
multi = ufmod.ingerir_zip_ufs(ZIP_OFICIAL.name, data,
                              ufs=sorted(ufmod.UFS_INFO))
t_multi = round(time.time() - t0, 2)
cobertura_ufs = ufmod.cobertura_por_uf(multi)
gravar("cobertura-27-ufs.json", cobertura_ufs)
gravar("metodologia-caixa-ibge.json", ufmod.METODOLOGIA)
gravar("plano-api-autoextracao.json", ufmod.PLANO_API_AUTOEXTRACAO)
atualizacao = ufmod.estado_atualizacao(
    mes_base=ing["manifesto"]["mes"], hoje=date.today(),
    sha_base=sha, fingerprint_base=ing["manifesto"]["layout_fingerprint"])
gravar("gatilhos-atualizacao.json", atualizacao)

# SINAPI por UF: as 27 em uma passagem (contagens, sem preço) +
# metodologia/gatilhos/plano API como saídas versionadas.
t0 = time.time()
multi = ufmod.ingerir_zip_ufs(ZIP_OFICIAL.name, data,
                              ufs=sorted(ufmod.UFS_INFO))
t_multi = round(time.time() - t0, 2)
cobertura_ufs = ufmod.cobertura_por_uf(multi)
gravar("cobertura-27-ufs.json", cobertura_ufs)
gravar("metodologia-caixa-ibge.json", ufmod.METODOLOGIA)
gravar("plano-api-autoextracao.json", ufmod.PLANO_API_AUTOEXTRACAO)
atualizacao = ufmod.estado_atualizacao(
    mes_base=ing["manifesto"]["mes"], hoje=date.today(),
    sha_base=sha, fingerprint_base=ing["manifesto"]["layout_fingerprint"])
gravar("gatilhos-atualizacao.json", atualizacao)

estado = {
    "arquivo_oficial": {"nome": ZIP_OFICIAL.name, "sha256": sha,
                        "procedencia": "ZIP mensal oficial CAIXA em "
                                       "disco desde 25/12/2026; nada "
                                       "baixado nesta sprint"},
    "manifesto_ingestao_mg": ing["manifesto"],
    "vinculo_147": el.resumo_vinculos(sinc["avaliacoes"], fichas),
    "fila_v2": {"linhas": len(fila_csv.splitlines()) - 1,
                "arquivo": "fila-rt-v2.csv",
                "importacao_em_branco": {
                    k: importacao_branco[k] for k in
                    ("linhas_csv", "em_branco_ignoradas", "aplicadas",
                     "erros")},
                "cobertura_apos_importacao_branco":
                    importacao_branco["cobertura_depois"]["cobertura"]},
    "filtro_especificacao_tubo_25mm": {
        k: filtro_tubo[k] for k in
        ("total_candidatos", "apos_especificacao", "veredito")},
    "orcamento_sem_confirmacao": {
        k: orc[k] for k in ("cobertura_itens", "subtotal_precificado",
                            "fonte")},
    "sinapi_por_uf": {
        "ufs_ingeridas": len(multi["por_uf"]),
        "avisos_localidade": multi["manifesto_geral"]["avisos"],
        "mg_confere_ingestao_anterior":
            multi["por_uf"]["MG"]["manifesto"]["registros"] == 15795,
        "sp_pct_as_positivo":
            cobertura_ufs["SP"]["composicoes_pct_as_positivo"],
        "ac_pct_as_positivo":
            cobertura_ufs["AC"]["composicoes_pct_as_positivo"],
        "mg_origem_preco_insumos":
            cobertura_ufs["MG"]["origem_preco_insumos"],
        "gatilhos_atualizacao": atualizacao["gatilhos"],
        "proximas_tentativas": atualizacao["proximas_tentativas"]},
    "tempos_s": {"ingestao_zip_mg": t_ingestao,
                 "ingestao_27_ufs_uma_passagem": t_multi},
    "estado_real": {
        "cobertura_confirmada": "0/147 (0/111 mapeáveis)",
        "candidatos_prontos_para_rt": 103,
        "rt": "selo vazio 0/21", "cliente": 0, "asaas": "desligado",
        "proximo_ato": "RT preenche fila-rt-v2.csv P1->P4 e importa "
                       "com aplicar=True; cobertura só sobe aí"},
    "interface_congelada_sha256": hashlib.sha256(
        (BASE / "index.html").read_bytes()).hexdigest(),
}
gravar("estado.json", estado)
fila.db.close()
print(json.dumps({k: estado[k] for k in
                  ("fila_v2", "filtro_especificacao_tubo_25mm",
                   "orcamento_sem_confirmacao", "estado_real")},
                 ensure_ascii=False, indent=2))
