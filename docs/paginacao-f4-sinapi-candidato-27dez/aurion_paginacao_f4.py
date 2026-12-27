"""Aurion BIM — paginação F4: quantitativo das fiadas → candidato SINAPI MG
(27/12/2026, noite10). Atrás da tela congelada; nenhum preço.

Fecha a fatia F4 da skill paginacao-alvenaria-estrutural-aurion sobre o
modelo F1/F2/F3 já entregue (hash ae46ddf7…): a área de alvenaria corrente
derivada bloco a bloco das fiadas liga na ficha fam64-961927d835
("Parede vedação 14 cm", m2) e o comprimento de canaleta de
verga/contraverga liga na ficha vul-verga (m, receita a montar), com os
candidatos REAIS da base oficial SINAPI CAIXA 11/2026 já ingerida
(sinapi-elementos-27dez, candidatos-147.json) — código/descrição/unidade,
sem nenhum valor.

Leis fail-closed:
- Candidato não precifica e não se escolhe sozinho: cobertura confirmada
  segue 0/147, RT 0/21. Os 33 candidatos da ficha de parede empatam em
  escore; o topo (101159) é espessura 10 cm contra parede de 14 cm —
  escolher pelo topo ou pelo preço é recusa nomeada.
- Escolha só vira "candidato selecionado para a fila do RT" com
  especificação declarada (material/tipo/espessura/preparo, fonte/data e
  justificativa) que case exatamente com UM candidato do retrato; mesmo
  assim estado continua candidato, nunca confirmado pelo software.
- Canaleta não entra no m2 da alvenaria corrente (dupla contagem
  recusada): sai em metros, ficha de receita, candidato de insumo de
  madeira incompatível nomeado como ausência de composição — receita é
  do RT, coeficiente não se inventa.
- Critério de medição da composição (vão descontado ou não) é NÃO
  DECLARADO nesta fatia: a quantidade é "área líquida paginada derivada
  das fiadas", nomeada como tal; quem fecha o critério é o RT.
- UF diferente de MG, mês da base divergente, hash do modelo divergente,
  quantitativo divergente, unidade incompatível ou qualquer chave de
  preço: recusa nomeada, sem pacote parcial.
- Terreno/uso herdados da F1 (LC 156/2008 Anexo III, LC 377/2018):
  multifamiliar/misto/econômico local no 10x20 e hotelaria recusam
  citando a lei, antes de qualquer vínculo.
- Software é ferramenta; veredito é do profissional habilitado (RT).
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from collections import Counter

from aurion_paginacao import RecusaPaginacao, modelo_golden, paginar

HASH_MODELO_F1 = "ae46ddf7b98662a36e16dd9868aa3619588161ecaba9c469faa9cbb3f65c1171"
ALTURA_BLOCO_MM = 200

# Retrato dos candidatos REAIS (top-5) da base oficial SINAPI CAIXA 11/2026
# ingerida em sinapi-elementos-27dez/saida-exemplo/candidatos-147.json.
# Só código/descrição/unidade/escore — nenhum preço foi copiado.
FONTE_CANDIDATOS = ("SINAPI CAIXA/IBGE, base oficial 11/2026, UF MG, "
                    "candidatos de sinapi-elementos-27dez (27/12/2026); "
                    "sugestão — exige confirmação do profissional/RT; "
                    "não precifica")
MES_BASE = "2026-11"

CANDIDATOS_PAREDE = [
    {"chave": "composicao:101159", "codigo": "101159", "tipo": "composicao",
     "descricao": "ALVENARIA DE VEDAÇÃO DE BLOCOS CERÂMICOS MACIÇOS DE "
                  "5X10X20CM (ESPESSURA 10CM) E ARGAMASSA DE ASSENTAMENTO "
                  "COM PREPARO EM BETONEIRA. AF_05/2020",
     "unidade": "m2", "escore": 1.0},
    {"chave": "composicao:103322", "codigo": "103322", "tipo": "composicao",
     "descricao": "ALVENARIA DE VEDAÇÃO DE BLOCOS CERÂMICOS FURADOS NA "
                  "VERTICAL DE 9X19X39 CM (ESPESSURA 9 CM) E ARGAMASSA DE "
                  "ASSENTAMENTO COM PREPARO EM BETONEIRA. AF_08/2026",
     "unidade": "m2", "escore": 1.0},
    {"chave": "composicao:103324", "codigo": "103324", "tipo": "composicao",
     "descricao": "ALVENARIA DE VEDAÇÃO DE BLOCOS CERÂMICOS FURADOS NA "
                  "VERTICAL DE 14X19X39 CM (ESPESSURA 14 CM) E ARGAMASSA DE "
                  "ASSENTAMENTO COM PREPARO EM BETONEIRA. AF_08/2026",
     "unidade": "m2", "escore": 1.0},
    {"chave": "composicao:103326", "codigo": "103326", "tipo": "composicao",
     "descricao": "ALVENARIA DE VEDAÇÃO DE BLOCOS CERÂMICOS FURADOS NA "
                  "VERTICAL DE 19X19X39 CM (ESPESSURA 19 CM) E ARGAMASSA DE "
                  "ASSENTAMENTO COM PREPARO EM BETONEIRA. AF_08/2026",
     "unidade": "m2", "escore": 1.0},
    {"chave": "composicao:103328", "codigo": "103328", "tipo": "composicao",
     "descricao": "ALVENARIA DE VEDAÇÃO DE BLOCOS CERÂMICOS FURADOS NA "
                  "HORIZONTAL DE 9X19X19 CM (ESPESSURA 9 CM) E ARGAMASSA DE "
                  "ASSENTAMENTO COM PREPARO EM BETONEIRA. AF_08/2026",
     "unidade": "m2", "escore": 1.0},
]
TOTAL_CANDIDATOS_PAREDE = 33
EIXOS_PAREDE = ["material (cerâmico maciço × furado)", "furação (vertical × "
                "horizontal)", "dimensão do bloco", "espessura (9/10/14/19 "
                "cm)", "preparo da argamassa", "aferição AF"]

CANDIDATOS_VERGA = [
    {"chave": "insumo:20211", "codigo": "20211", "tipo": "insumo",
     "descricao": "VIGA APARELHADA *6 X 16* CM, EM MACARANDUBA/"
                  "MASSARANDUBA, ANGELIM OU EQUIVALENTE DA REGIAO",
     "unidade": "m", "escore": 0.6},
]
TOTAL_CANDIDATOS_VERGA = 8

_CHAVES_PRECO = {"preco", "preço", "valor_unitario", "custo", "rs",
                 "total_rs", "valor", "bdi"}


def _sem_preco(obj, caminho="f4"):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if str(k).lower() in _CHAVES_PRECO:
                raise RecusaPaginacao(
                    f"preço proibido em {caminho}.{k}: candidato SINAPI não "
                    "precifica; cobertura confirmada 0/147, RT 0/21")
            _sem_preco(v, f"{caminho}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            _sem_preco(v, f"{caminho}[{i}]")


def _norm(s):
    s = unicodedata.normalize("NFKD", str(s).lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def quantitativo_derivado(pacote_f1: dict) -> dict:
    """Área corrente (m2, sem canaleta) e canaleta (m) das fiadas, por parede.

    Reconcilia com o quantitativo por tipo do F1: divergiu 1 bloco, recusa.
    """
    por_parede, contagem = {}, Counter()
    for e in pacote_f1["elevacoes"]:
        area_mm2 = canaleta_mm = 0
        for f in e["fiadas"]:
            for b in f["blocos"]:
                contagem[b["tipo"]] += 1
                if b["tipo"] == "canaleta":
                    canaleta_mm += b["comprimento_mm"]
                else:
                    area_mm2 += b["comprimento_mm"] * ALTURA_BLOCO_MM
        por_parede[e["parede_id"]] = {
            "guid": e["guid"],
            "area_corrente_m2": round(area_mm2 / 1e6, 4),
            "canaleta_m": round(canaleta_mm / 1000, 4),
        }
    if dict(sorted(contagem.items())) != pacote_f1["quantitativo_por_tipo"]:
        raise RecusaPaginacao(
            f"quantitativo derivado {dict(contagem)} diverge do F1 "
            f"{pacote_f1['quantitativo_por_tipo']} — vínculo recusado, sem "
            "ajuste silencioso")
    return {
        "por_parede": por_parede,
        "area_corrente_m2": round(sum(v["area_corrente_m2"]
                                      for v in por_parede.values()), 4),
        "canaleta_m": round(sum(v["canaleta_m"]
                                for v in por_parede.values()), 4),
        "quantitativo_por_tipo": pacote_f1["quantitativo_por_tipo"],
        "total_blocos": pacote_f1["total_blocos"],
    }


def _espessura_cm(descricao):
    m = re.search(r"espessura\s*(\d+)\s*cm", _norm(descricao))
    return int(m.group(1)) if m else None


def _selecionar_parede(especificacao, espessura_parede_cm=14):
    """Sem especificação declarada: nenhum candidato é escolhido (empate).

    Com especificação completa casando exatamente um candidato do retrato,
    ele vira 'candidato selecionado para a fila do RT' — nunca confirmado.
    """
    if not especificacao:
        return None, ("33 candidatos empatados em escore na base MG 11/2026; "
                      "o topo 101159 é espessura 10 cm contra parede de "
                      "14 cm — motor não desempata nem pelo topo nem pelo "
                      "preço; RT escolhe pela especificação e justifica")
    for campo in ("material", "tipo_bloco", "espessura_cm", "preparo",
                  "fonte", "data", "justificativa"):
        if not especificacao.get(campo):
            raise RecusaPaginacao(
                f"especificação para selecionar candidato sem '{campo}' "
                "declarado: seleção recusada (candidato não se escolhe no "
                "escuro; RT 0/21)")
    if especificacao["espessura_cm"] != espessura_parede_cm:
        raise RecusaPaginacao(
            f"especificação declara espessura {especificacao['espessura_cm']} "
            f"cm contra parede de {espessura_parede_cm} cm do modelo: "
            "seleção recusada nomeando a divergência")
    casam = []
    for c in CANDIDATOS_PAREDE:
        d = _norm(c["descricao"])
        if (_espessura_cm(c["descricao"]) == espessura_parede_cm
                and _norm(especificacao["material"]) in d
                and _norm(especificacao["tipo_bloco"]) in d
                and _norm(especificacao["preparo"]) in d):
            casam.append(c)
    if len(casam) != 1:
        raise RecusaPaginacao(
            f"especificação declarada casa com {len(casam)} candidatos do "
            "retrato top-5 (de 33): seleção recusada — RT refina a "
            "especificação ou avalia a fila completa; motor não desempata")
    return casam[0], ("candidato selecionado para a fila do RT pela "
                      "especificação declarada; estado segue candidato, "
                      "cobertura confirmada 0/147 até o RT confirmar")


def fechar_f4(modelo=None, especificacao=None, uf="MG", mes_base=MES_BASE,
              incluir_canaleta_no_m2=False) -> dict:
    """Fecha o vínculo F4 do golden (ou modelo dado) sem precificar."""
    _sem_preco({"especificacao": especificacao} if especificacao else {})
    if incluir_canaleta_no_m2:
        raise RecusaPaginacao(
            "canaleta de verga/contraverga dentro do m2 da alvenaria "
            "corrente é dupla contagem: canaleta sai em metros na ficha "
            "vul-verga (receita a montar pelo RT)")
    if uf != "MG":
        raise RecusaPaginacao(
            f"UF {uf} recusada: candidatos do retrato são da base MG "
            "(marketing começa em Lavras, onda 0); outra UF exige base e "
            "revalidação do RT — candidato de MG não orça outra UF")
    if mes_base != MES_BASE:
        raise RecusaPaginacao(
            f"mês da base {mes_base} diverge do retrato {MES_BASE}: vínculo "
            "recusado até reingerir a base do mês e revalidar candidatos")
    pacote = paginar(modelo or modelo_golden())  # leis F1: terreno/preço/RT
    if pacote["hash_modelo"] != HASH_MODELO_F1 and modelo is None:
        raise RecusaPaginacao("hash do modelo golden divergiu do F1/F2/F3 "
                              f"({pacote['hash_modelo']}): vínculo recusado")
    q = quantitativo_derivado(pacote)
    selecionado, nota_selecao = _selecionar_parede(especificacao)
    for c in CANDIDATOS_PAREDE:
        if c["unidade"] != "m2":
            raise RecusaPaginacao(f"candidato {c['chave']} com unidade "
                                  f"{c['unidade']} incompatível com m2")

    itens = [
        {"item": 1, "ficha": "fam64-961927d835",
         "descricao_ficha": "Parede vedação 14 cm (tipo)",
         "quantidade": q["area_corrente_m2"], "unidade": "m2",
         "origem_quantidade": "área líquida paginada derivada das fiadas "
                              "(inteiros+meios, sem canaleta); critério de "
                              "medição da composição NÃO DECLARADO — RT fecha",
         "por_parede_m2": {k: v["area_corrente_m2"]
                           for k, v in q["por_parede"].items()},
         "estado": "candidato", "precifica": False,
         "total_candidatos_base_mg": TOTAL_CANDIDATOS_PAREDE,
         "candidatos_top5": CANDIDATOS_PAREDE,
         "candidato_selecionado": selecionado,
         "eixos_de_escolha": EIXOS_PAREDE,
         "acao_rt": nota_selecao},
        {"item": 2, "ficha": "vul-verga",
         "descricao_ficha": "Verga / contraverga (vão)",
         "quantidade": q["canaleta_m"], "unidade": "m",
         "origem_quantidade": "comprimento das canaletas de verga/"
                              "contraverga contadas nas fiadas (11 × 0,40 m)",
         "estado": "receita_a_montar", "precifica": False,
         "total_candidatos_base_mg": TOTAL_CANDIDATOS_VERGA,
         "candidatos_top5": CANDIDATOS_VERGA,
         "candidato_selecionado": None,
         "eixos_de_escolha": ["concreto", "forma", "armação", "graute"],
         "acao_rt": "candidatos da base são insumos de viga de madeira, "
                    "incompatíveis com canaleta de alvenaria: ausência de "
                    "composição nomeada; receita com coeficientes é do RT, "
                    "software não inventa coeficiente"},
    ]
    resultado = {
        "status": "ESTUDO/ENSAIO DECLARADO — NÃO APROVADO",
        "fatia": "F4 quantitativo das fiadas → candidato SINAPI MG",
        "hash_modelo_f1": pacote["hash_modelo"],
        "quantitativo_por_tipo": q["quantitativo_por_tipo"],
        "total_blocos": q["total_blocos"],
        "sinapi": {"uf": "MG", "mes_base": MES_BASE, "estado": "candidato",
                   "cobertura_confirmada": "0/147", "precifica": False,
                   "fonte_candidatos": FONTE_CANDIDATOS},
        "rt": "", "rt_cobertura": "0/21",
        "prefeitura": "AGUARDANDO PROTOCOLO/APROVAÇÃO — NÃO APROVADO",
        "selo": "genérico declarado (modelo oficial não localizado)",
        "itens": itens,
        "preco": None,
        "ausencias": [
            "especificação do bloco (material/tipo) não declarada na "
            "fixture F1 — catálogo de fabricante é a fatia F6",
            "critério de medição da composição não declarado",
            "composição SINAPI para canaleta de verga/contraverga: ausente "
            "no retrato; receita do RT",
            "confirmação do RT: 0/147 e 0/21, só ato do RT move",
        ],
    }
    _sem_preco({k: v for k, v in resultado.items() if k != "preco"})
    resultado["hash_f4"] = hashlib.sha256(json.dumps(
        resultado, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    return resultado
