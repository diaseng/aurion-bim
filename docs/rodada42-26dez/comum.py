#!/usr/bin/env python3
"""Aurion BIM rodada 20 (25/12/2026): base comum.

Regra de fonte (rodadas 11-19): tabela licenciada da ABNT nao e
embutida. Norma citada por numero e assunto; edicao vigente, limite,
tabela, dado de fabricante, certidao, levantamento e medicao sao
campo do RT/fabricante/autoridade. Sem o campo: ausencia_declarada,
nenhum valor presumido. Preco so com fonte e data; sem isso sai
quantidade para o Saturno e preco ausente declarado.

Lavras (regra petrea 22/12/2026): frente de 10 m e lote-base 10x20
como regua; 200 m2/10 m so residencial popular/unifamiliar;
multifamiliar, misto e economico local 300 m2/12 m (LC 156/2008,
Anexo III, redacao LC 377/2018). A ideia se adapta a lei.
Envelope, vagas, luz/ventilacao e incendio antes de unidade/renda.

Selo: anteprojeto; executivo so com RT habilitado + ART/RRT. Cleber
e projetista, nunca engenheiro ou arquiteto nas pecas. Software e
ferramenta; veredito e do profissional habilitado e da autoridade.
"""
from __future__ import annotations
import uuid

SELO = ("anteprojeto; executivo so com responsavel tecnico habilitado "
        "+ ART/RRT; Cleber e projetista; software e ferramenta, "
        "veredito e do profissional habilitado")
ED = "edicao vigente a conferir pelo RT na copia licenciada"
ATRIBUICAO_OSM = "© OpenStreetMap contributors (ODbL)"
NS_AURION = uuid.UUID("6f1a2b3c-0000-4000-8000-000000000020")

N = {
    "topos": ("levantamento topografico, divisa, cota legal e talude "
              "executado sao campo do RT/topografo com ART/RRT; KML e "
              "arquivo do usuario; Google Earth so referencia/link "
              "oficial, sem imagem ou textura embutida; OSM ODbL com "
              "atribuicao em toda saida derivada"),
    "talude": (f"ABNT NBR 11682 (estabilidade de encostas) e NBR 5629 "
               f"(tirantes, conforme aplicavel); {ED}; estabilidade, "
               "drenagem e contencao sao campo do RT/geotecnia"),
    "drenagem": f"ABNT NBR 10844 (aguas pluviais); {ED}",
    "acess": f"ABNT NBR 9050 (acessibilidade); {ED}",
    "cozinha": (f"ABNT NBR 14033 (moveis para cozinha), NBR 15316 "
                f"(MDF) e NBR 14810 (MDP), conforme aplicavel; {ED}"),
    "madeira": (f"ABNT NBR 7190 (estruturas de madeira, conforme "
                f"aplicavel); {ED}; especie, classe e origem so com fonte"),
    "lavras": ("LC 156/2008 Anexo III (redacao LC 377/2018): "
               "unifamiliar/popular 200 m2/10 m; multifamiliar/misto/"
               "economico local 300 m2/12 m; certidao e campo do RT"),
    "familia": ("familia procedural propria do Aurion; dado de "
                "fabricante, norma e preco so com fonte; terceiro so "
                "com licenca auditada, um candidato por vez"),
}

def guid(nome):
    """GUID deterministico estavel da instancia no modelo federado."""
    return str(uuid.uuid5(NS_AURION, nome))

def _r(mod, fn, norma, prem, valor, unidade, limite=None,
       estado="calculado", limite_fonte=None, detalhes=None):
    return {"modulo": mod, "funcao": fn, "norma": norma,
            "premissas": prem, "valor": valor, "unidade": unidade,
            "limite": limite, "limite_fonte": limite_fonte,
            "estado": estado, "detalhes": detalhes or {}, "selo": SELO}

def _aus(mod, fn, norma, campo, unidade, valor=None, detalhes=None):
    return _r(mod, fn, norma,
              [f"{campo}: campo do RT/fabricante/autoridade; sem ele "
               "nenhum valor e presumido"],
              valor, unidade, None, "ausencia_declarada",
              "RT/fabricante/autoridade", detalhes)

def _pos(nome, v):
    if v is None or v <= 0:
        raise ValueError(f"{nome} deve ser positivo, recebido {v!r}")

def _min(mod, fn, norma, valor, unidade, minima, prem, detalhes=None):
    if minima is None:
        return _aus(mod, fn, norma, "minimo aplicavel", unidade,
                    valor=valor, detalhes=detalhes)
    return _r(mod, fn, norma, prem, valor, unidade, minima,
              "dentro_do_limite_rt" if valor >= minima
              else "abaixo_do_minimo_rt",
              "campo do RT (ficticio no caso de referencia)", detalhes)

def _max(mod, fn, norma, valor, unidade, maxima, prem, detalhes=None):
    if maxima is None:
        return _aus(mod, fn, norma, "maximo aplicavel", unidade,
                    valor=valor, detalhes=detalhes)
    return _r(mod, fn, norma, prem, valor, unidade, maxima,
              "dentro_do_limite_rt" if valor <= maxima
              else "acima_do_limite_rt",
              "campo do RT (ficticio no caso de referencia)", detalhes)

def preco_com_fonte(preco=None, fonte=None, data=None):
    """Preco so entra com fonte e data; senao ausencia declarada."""
    if preco is not None and fonte and data:
        return {"preco": preco, "fonte": fonte, "data": data,
                "estado": "com_fonte_e_data"}
    return {"preco": None, "fonte": fonte, "data": data,
            "estado": "ausencia_declarada",
            "falta": "preco com fonte e data (quantidade vai ao Saturno)"}
