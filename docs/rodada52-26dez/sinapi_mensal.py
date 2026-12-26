#!/usr/bin/env python3
"""SINAPI mensal importado (rodada 46): base de precos mensal
importada pelo usuario + vinculo declarado item a item sobre o
quantitativo Saturno do mesmo federado um GUID (lote-base Lavras
10x20).

Fatia seguinte ao calculo completo RT da rodada 45, na fila
SINAPI mensal/pranchas ABNT: a tabela SINAPI (CAIXA/IBGE) NAO e
embutida, raspada nem inventada. Preco so entra de arquivo mensal
importado pelo usuario/orcamentista, com fonte, mes de referencia
e UF declarados, hash SHA-256 do arquivo registrado e linha casada
por codigo em vinculo declarado (item do quantitativo -> codigo da
base), com unidade compativel. Sem base ou sem vinculo: ausencia
declarada, preco nunca zero nem presumido. Com vinculo, so a
aritmetica conferivel a mao: subtotal = quantidade do modelo x
preco importado; total parcial nomeado parcial enquanto houver
item sem preco; soma completa nomeada soma dos itens vinculados,
sem BDI e sem veredito. BDI e declaracao do RT/orcamentista com
fonte; sem ela, ausencia declarada. Recusa sem clamp em importacao,
vinculo e BDI invalidos, sem alterar o estado anterior. Exemplo
ficticio separado, rotulado, nao aplicado ao modelo nem as folhas.
Indice R46: 29 folhas (27 da R45 + ORC-01 base mensal importada e
ORC-02 quantitativo precificado parcial), hash por folha, executivo
bloqueado sem RT + ART/RRT assinando cada folha, selo RT vazio.
Norma citada por numero e assunto, nenhuma norma inventada.
Software e ferramenta; veredito e do RT. Cleber e projetista,
nunca engenheiro ou arquiteto.
"""
from __future__ import annotations

import copy
import csv
import hashlib
import io
import math
import re

from comum import SELO, guid, preco_com_fonte
import acabamentos as ac
import calculo_completo as cx

AUS = cx.AUS
CABECALHO = ["codigo", "descricao", "unidade", "preco"]
UFS = {"AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA",
       "MT", "MS", "MG", "PA", "PB", "PR", "PE", "PI", "RJ", "RN",
       "RS", "RO", "RR", "SC", "SP", "SE", "TO"}
NORMAS = [
    "ABNT NBR 6492 (representacao de projetos de arquitetura)",
    "SINAPI (CAIXA/IBGE): base mensal de precos importada pelo "
    "usuario com fonte, mes e UF; tabela nao embutida",
]
AUSENCIAS = [
    "arquivo mensal SINAPI real importado, com fonte, mes de "
    "referencia e UF (usuario/orcamentista)",
    "vinculo real item do quantitativo -> codigo da base, com "
    "composicao conferida (orcamentista/RT)",
    "BDI, encargos e desoneracao declarados com fonte "
    "(orcamentista/RT)",
    "perda, recorte e vaos reais do quantitativo (projeto/RT)",
    "campos do RT do consolidado R45 (0/21 declarados)",
    "assinatura do RT e ART/RRT em cada folha (sem isso o pacote "
    "segue anteprojeto, nao executivo)",
]
TRI_LEVE, TRI_RENDER = 220, 16000

FOLHAS_R46 = cx.FOLHAS_R45 + [
    ("ORC-01", "Orcamento",
     "ORC-01-base-mensal-importada.svg",
     "arquivo mensal SINAPI real com fonte, mes e UF"),
    ("ORC-02", "Orcamento",
     "ORC-02-quantitativo-precificado-parcial.svg",
     "vinculo item-codigo e BDI declarados do orcamentista/RT"),
]


def modelo_caso_sinapi():
    """Federado da rodada 45 intacto, SEM base mensal importada."""
    m = cx.modelo_caso_completo()
    m.base_sinapi = {}
    m.vinculos_sinapi = {}
    m.declaracao_bdi = {}
    inst = {"nome": "orcamento-sinapi-mensal",
            "tipo": "orcamento-sinapi-mensal",
            "guid": guid("orcamento-sinapi-mensal"),
            "hospedeiro_guid": guid("calculo-completo-rt"),
            "triangulos_modelo_leve": TRI_LEVE,
            "triangulos_render": TRI_RENDER, "selo": SELO}
    m.instancias[inst["guid"]] = inst
    return m


def _unidade_base(unidade):
    """Unidade comparavel: 'm (bruto, vaos ausentes)' -> 'm'."""
    return str(unidade).split("(")[0].strip().lower()


def quantitativo(modelo):
    """Quantitativo Saturno do modelo (acabamentos, rodada 25),
    GUID por item, preco ausente ate base+vinculo declarados."""
    vista = ac.vista_orcamento_acabamentos(
        ac.modelo_caso_acabamentos())
    itens = {}
    for det in vista["quantitativo"]:
        itens[det["item"]] = {
            "item": det["item"],
            "quantidade": det["quantidade"],
            "unidade": det["unidade"],
            "unidade_base": _unidade_base(det["unidade"]),
            "guid": guid(f"quantitativo-{det['item']}"),
            "folha": "ORC-02"}
    return itens


def _preco(texto):
    bruto = str(texto).strip().replace("R$", "").strip()
    if "," in bruto:
        bruto = bruto.replace(".", "").replace(",", ".")
    valor = float(bruto)
    if not math.isfinite(valor):
        raise ValueError("preco nao finito")
    return valor


def _validar_base(texto_csv, fonte, mes_ref, uf):
    if not str(fonte or "").strip():
        raise ValueError("fonte vazia ou ausente: recusado "
                         "sem clamp")
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", str(mes_ref or "")):
        raise ValueError("mes de referencia fora de AAAA-MM: "
                         "recusado sem clamp")
    if str(uf or "").strip().upper() not in UFS:
        raise ValueError("UF fora da lista: recusado sem clamp")
    if not isinstance(texto_csv, str) or not texto_csv.strip():
        raise ValueError("arquivo mensal vazio: recusado sem clamp")
    linhas = [l for l in csv.reader(io.StringIO(texto_csv),
                                     delimiter=";") if any(
                                         c.strip() for c in l)]
    if not linhas or [c.strip().lower() for c in linhas[0]] != \
            CABECALHO:
        raise ValueError("cabecalho fora de codigo;descricao;"
                         "unidade;preco: recusado sem clamp")
    if len(linhas) < 2:
        raise ValueError("base sem nenhuma linha de preco: "
                         "recusado sem clamp")
    itens = {}
    for numero, linha in enumerate(linhas[1:], start=2):
        if len(linha) != 4:
            raise ValueError(f"linha {numero} com {len(linha)} "
                             "colunas: recusado sem clamp")
        codigo, descricao, unidade, preco = (
            c.strip() for c in linha)
        if not codigo or not descricao or not unidade:
            raise ValueError(f"linha {numero} com campo vazio: "
                             "recusado sem clamp")
        if codigo in itens:
            raise ValueError(f"codigo duplicado {codigo}: "
                             "recusado sem clamp")
        try:
            valor = _preco(preco)
        except (TypeError, ValueError):
            raise ValueError(f"preco nao numerico na linha "
                             f"{numero}: recusado sem clamp")
        if valor <= 0:
            raise ValueError(f"preco nao positivo na linha "
                             f"{numero}: recusado sem clamp")
        itens[codigo] = {"codigo": codigo, "descricao": descricao,
                         "unidade": unidade,
                         "unidade_base": _unidade_base(unidade),
                         "preco": valor}
    return {"fonte": str(fonte).strip(), "mes_ref": str(mes_ref),
            "uf": str(uf).strip().upper(), "itens": itens,
            "total_linhas": len(itens),
            "sha256_arquivo": hashlib.sha256(
                texto_csv.encode("utf-8")).hexdigest()}


def importar_base(modelo, texto_csv, fonte, mes_ref, uf):
    """Importa a base mensal declarada sem clamp: invalida nao
    altera a base anterior nem os vinculos."""
    base = _validar_base(texto_csv, fonte, mes_ref, uf)
    modelo.base_sinapi = base
    return memoria(modelo)


def vincular(modelo, vinculos):
    """Vinculo declarado item -> codigo, unidade compativel.
    Invalido nao altera os vinculos anteriores."""
    if not isinstance(vinculos, dict) or not vinculos:
        raise ValueError("vinculos devem ser objeto nao vazio: "
                         "recusado sem clamp")
    base = getattr(modelo, "base_sinapi", {}) or {}
    if not base:
        raise ValueError("sem base mensal importada nao ha "
                         "vinculo: recusado sem clamp")
    quant = quantitativo(modelo)
    for item, codigo in vinculos.items():
        if item not in quant:
            raise ValueError(f"item fora do quantitativo {item}: "
                             "recusado sem clamp")
        if codigo not in base["itens"]:
            raise ValueError(f"codigo fora da base {codigo}: "
                             "recusado sem clamp")
        if base["itens"][codigo]["unidade_base"] != \
                quant[item]["unidade_base"]:
            raise ValueError(
                f"unidade incompativel em {item}: modelo "
                f"{quant[item]['unidade']} x base "
                f"{base['itens'][codigo]['unidade']}: recusado "
                "sem clamp")
    modelo.vinculos_sinapi = dict(vinculos)
    return memoria(modelo)


def declarar_bdi(modelo, declaracao):
    if not isinstance(declaracao, dict) or not declaracao:
        raise ValueError("declaracao de BDI deve ser objeto nao "
                         "vazio: recusado sem clamp")
    if set(declaracao) - {"fonte", "percentual"}:
        raise ValueError("campo fora do escopo: recusado sem clamp")
    if not str(declaracao.get("fonte") or "").strip():
        raise ValueError("fonte vazia ou ausente: recusado "
                         "sem clamp")
    pct = declaracao.get("percentual")
    if isinstance(pct, bool) or not isinstance(pct, (int, float)) \
            or not math.isfinite(pct) or pct < 0:
        raise ValueError("percentual de BDI invalido: recusado "
                         "sem clamp")
    modelo.declaracao_bdi = copy.deepcopy(declaracao)
    return memoria(modelo)


def orcamento(modelo):
    """Por item: sem base/vinculo, ausencia com quantidade pronta;
    com vinculo, subtotal aritmetico quantidade x preco importado.
    Total parcial nomeado parcial; soma completa so com todos os
    itens precificados, sem BDI e sem veredito."""
    base = getattr(modelo, "base_sinapi", {}) or {}
    vinculos = getattr(modelo, "vinculos_sinapi", {}) or {}
    itens = {}
    for item, det in quantitativo(modelo).items():
        codigo = vinculos.get(item)
        if not base or codigo not in base.get("itens", {}):
            itens[item] = {**det, "estado": AUS,
                           "preco": preco_com_fonte(),
                           "falta": "base mensal importada e "
                                    "vinculo item-codigo "
                                    "declarados"}
            continue
        linha = base["itens"][codigo]
        itens[item] = {
            **det, "estado": "precificado_base_importada",
            "codigo": codigo, "descricao_base": linha["descricao"],
            "preco": preco_com_fonte(
                linha["preco"],
                f"{base['fonte']} · SINAPI {base['mes_ref']} "
                f"{base['uf']} · codigo {codigo}",
                base["mes_ref"]),
            "subtotal": round(det["quantidade"] * linha["preco"], 2),
            "veredito": AUS}
    precificados = [i for i in itens.values()
                    if i["estado"] != AUS]
    soma = round(sum(i["subtotal"] for i in precificados), 2)
    completo = len(precificados) == len(itens)
    bdi = getattr(modelo, "declaracao_bdi", {}) or {}
    total_bdi = AUS
    if completo and bdi:
        total_bdi = {
            "percentual": bdi["percentual"], "fonte": bdi["fonte"],
            "valor": round(soma * (1 + bdi["percentual"] / 100), 2),
            "estado": "aritmetica_declarada_sem_veredito"}
    return {
        "itens": itens,
        "base": ({k: base[k] for k in
                  ("fonte", "mes_ref", "uf", "total_linhas",
                   "sha256_arquivo")} if base else AUS),
        "precificados": len(precificados),
        "total_itens": len(itens),
        "contagem": f"{len(precificados)}/{len(itens)} itens "
                    "precificados (contagem, nao orcamento "
                    "fechado)",
        "total_parcial": (soma if precificados and not completo
                          else AUS),
        "soma_itens_vinculados": (soma if completo else AUS),
        "bdi": (bdi if bdi else AUS),
        "total_com_bdi_declarado": total_bdi,
        "selo": SELO}


def base_exemplo_ficticia():
    """CSV FICTICIO so para conferir a aritmetica; nao e tabela
    SINAPI, nao aplicado ao modelo."""
    return ("codigo;descricao;unidade;preco\n"
            "FIC-001;revestimento ficticio;m2;100,00\n"
            "FIC-002;pintura ficticia;m2;50,00\n")


def memoria_exemplo_ficticio(modelo):
    clone = copy.deepcopy(modelo)
    importar_base(clone, base_exemplo_ficticia(),
                  "exemplo ficticio, so aritmetica; nao e SINAPI",
                  "2026-12", "MG")
    vincular(clone, {"revestimento-ceramico-parede": "FIC-001",
                     "pintura-parede": "FIC-002"})
    orc = orcamento(clone)
    return {"exemplo": "ficticio: ceramica 5,40 m2 x R$ 100,00 = "
                       "R$ 540,00; pintura 1,32 m2 x R$ 50,00 = "
                       "R$ 66,00; total parcial R$ 606,00 "
                       "(2/5 itens, sem BDI, sem veredito)",
            "passos": [
                {"passo": "subtotal ceramica",
                 "formula": "quantidade do modelo x preco "
                            "importado",
                 "substituicao": "5,40 x 100,00",
                 "valor": orc["itens"]
                 ["revestimento-ceramico-parede"]["subtotal"],
                 "unidade": "R$"},
                {"passo": "subtotal pintura",
                 "formula": "quantidade do modelo x preco "
                            "importado",
                 "substituicao": "1,32 x 50,00",
                 "valor": orc["itens"]["pintura-parede"]
                 ["subtotal"], "unidade": "R$"},
                {"passo": "total parcial",
                 "formula": "soma dos subtotais precificados",
                 "substituicao": "540,00 + 66,00",
                 "valor": orc["total_parcial"],
                 "unidade": "R$"}],
            "aplicado_ao_modelo": False, "selo": SELO}


def indice_r46(modelo, conteudos=None):
    conteudos = conteudos or {}
    folhas = []
    for codigo, disciplina, arquivo, pendencia in FOLHAS_R46:
        svg = conteudos.get(arquivo)
        folhas.append({
            "folha": codigo, "disciplina": disciplina,
            "arquivo": f"pranchas/{arquivo}",
            "escala_declarada": "1:20",
            "revisao_pacote": "R46",
            "estado": "anteprojeto",
            "executivo": "bloqueado_sem_assinatura_rt_art_rrt",
            "pendencia_rt": pendencia,
            "sha256": (hashlib.sha256(
                svg.encode("utf-8")).hexdigest()
                if svg is not None else AUS)})
    return {"total_folhas": len(folhas), "folhas": folhas,
            "manifesto_modelo": modelo.manifesto(),
            "selo": SELO}


def matriz_par_a_par(modelo):
    nomes = {i["nome"]: i["guid"]
             for i in modelo.instancias.values()}
    pares = [
        ("sinapi-completo", nomes["orcamento-sinapi-mensal"],
         nomes["calculo-completo-rt"]),
        ("sinapi-combinacoes", nomes["orcamento-sinapi-mensal"],
         nomes["combinacoes-vaos-rt"]),
        ("sinapi-disciplinas", nomes["orcamento-sinapi-mensal"],
         nomes["calculo-disciplinas-rt"]),
    ]
    for item, det in quantitativo(modelo).items():
        pares.append((f"quantitativo-{item}",
                      nomes["orcamento-sinapi-mensal"],
                      det["guid"]))
    guids_modelo = set(nomes.values()) | set(modelo.paredes) | {
        d["guid"] for d in quantitativo(modelo).values()}
    return [{"par": nome, "guid_a": a, "guid_b": b,
             "no_modelo": a in guids_modelo and b in guids_modelo}
            for nome, a, b in pares]


def vista_orcamento(modelo):
    orc = orcamento(modelo)
    return {"precificados": orc["precificados"],
            "total_itens": orc["total_itens"],
            "base": orc["base"],
            "total_parcial": orc["total_parcial"],
            "preco": preco_com_fonte(), "selo": SELO}


def memoria(modelo):
    nomes = {i["nome"]: i["guid"]
             for i in modelo.instancias.values()}
    return {
        "projeto_tipo": "casa unifamiliar ficticia, lote-base "
                        "10x20 m em Lavras, mesmo federado um GUID",
        "guids": {
            "calculo-completo-rt": nomes["calculo-completo-rt"],
            "orcamento-sinapi-mensal":
                nomes["orcamento-sinapi-mensal"]},
        "quantitativo": quantitativo(modelo),
        "orcamento": orcamento(modelo),
        "consolidado_r45": cx.consolidado_disciplinas(modelo),
        "indice_r46": indice_r46(modelo),
        "normas_citadas": NORMAS,
        "triangulos_modelo_leve": TRI_LEVE,
        "triangulos_render": TRI_RENDER,
        "ausencias_declaradas": AUSENCIAS,
        "veredito": AUS + ": executivo so com RT habilitado + "
                    "ART/RRT assinando cada folha",
        "selo": SELO}
