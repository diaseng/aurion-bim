#!/usr/bin/env python3
"""Onboarding do primeiro projeto (rodada 51) + preparacao do
primeiro CI verde, sobre o federado um GUID das rodadas 20-50
(lote-base Lavras frente 10 m, 10x20).

Primeiro projeto guiado: intake estruturado validado com recusa
nomeada sem clamp (uso que exige lote maior nao cabe no 10x20 e
e recusado, nunca encolhido), etapas nomeadas com pendencia por
etapa, pasta do projeto gerada por um comando (projeto.json com
GUIDs, checklist, formulario RT vazio, README). Zoneamento
citado por lei/assunto (LC 156/2008 Anexo III, LC 377/2018),
tabela nao copiada; certidao e veredito sao do RT/prefeitura.
Software e ferramenta; selo anteprojeto, RT/ART-RRT vazio.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from comum import SELO, guid
import entrega as en
import pacote_pdf as pp

AUS = en.AUS
BASE = Path(__file__).resolve().parent
VERSAO = "0.51.0-anteprojeto"
TRI_LEVE, TRI_RENDER = en.TRI_LEVE, en.TRI_RENDER
ABAS_R51 = pp.ABAS_R50 + [("primeiro-projeto", "Primeiro projeto")]
GRUPOS_R51 = [
    (g, r, (m + ["primeiro-projeto"]) if g == "projeto"
     else list(m)) for g, r, m in pp.GRUPOS_R50]
FOLHAS_R51 = pp.FOLHAS_R50 + [
    ("ONB-01", "Primeiro projeto",
     "ONB-01-primeiro-projeto.svg",
     "intake real do cliente e certidao de zoneamento"),
    ("ONB-02", "Primeiro projeto",
     "ONB-02-ci-merge-checklist.svg",
     "Actions ligado pelo dono, check lido e merge aprovado"),
]
# Regua Lavras declarada (LC 156/2008 Anexo III, LC 377/2018):
# minimo por uso; numero citado, tabela nao copiada.
MINIMOS_LAVRAS = {
    "residencial-unifamiliar": (200.0, 10.0),
    "residencial-popular": (200.0, 10.0),
    "multifamiliar": (300.0, 12.0),
    "misto": (300.0, 12.0),
    "economico-local": (300.0, 12.0),
    "hotelaria": (1000.0, 20.0),
}
CAMPOS_INTAKE = ["nome_projeto", "municipio", "frente_m",
                 "profundidade_m", "uso", "pavimentos"]
ETAPAS = [
    ("1-terreno", "Terreno e zoneamento",
     "certidao de zoneamento da prefeitura (ausencia)"),
    ("2-uso", "Uso e envelope",
     "envelope/vagas/luz/incendio conferidos pelo RT"),
    ("3-modelo", "Modelo federado um GUID",
     "levantamento em loco (trena/fotogrametria) do cliente"),
    ("4-folhas", "Folhas e pacote PDF A3",
     "conferencia impressa em 100% pelo RT"),
    ("5-rt", "Declaracao do RT e ART/RRT",
     "21 campos do RT (0/21) e assinatura em cada folha"),
]
NORMAS = [
    "LC 156/2008 Anexo III (LC 377/2018) Lavras: minimo por uso "
    "citado por lei/assunto, tabela nao copiada; certidao antes "
    "de compromisso, veredito da prefeitura/RT",
    "ABNT NBR 6492 (representacao) e ISO 32000 (PDF): folhas "
    "ONB-01/ONB-02 no indice R51, escala declarada 1:20",
    "buildingSMART IFC4: mesmo GUID do intake ao arquivo "
    "aberto; certificado false, terceiro ausencia declarada",
]
AUSENCIAS = [
    "intake de cliente real e certidao de zoneamento (cliente/"
    "prefeitura; exemplo ficticio 10x20 nao e levantamento)",
    "GitHub Actions ligado, primeiro check lido e merge do "
    "PR#1 (clique e aprovacao do dono; CI nao afirmado)",
    "revisao do hf_deploy.yml antes do merge: dispara em push "
    "na main e publica se HF_TOKEN e AURION_HF_REPO_ID "
    "estiverem definidos (proposta: so manual, dono decide)",
    "licenca, cobranca, assinatura digital, viewer de "
    "terceiro, SINAPI real e BDI (dono/terceiros, R49/R50)",
    "21 campos do RT (0/21), ART/RRT e teste com usuario real",
]


def modelo_caso_onboarding():
    m = pp.modelo_caso_pacote_pdf()
    inst = {"nome": "primeiro-projeto",
            "tipo": "primeiro-projeto",
            "guid": guid("primeiro-projeto"),
            "hospedeiro_guid": guid("pacote-pdf-pranchas"),
            "triangulos_modelo_leve": TRI_LEVE,
            "triangulos_render": TRI_RENDER, "selo": SELO}
    m.instancias[inst["guid"]] = inst
    return m


def validar_intake(dados):
    """Recusa nomeada sem clamp: campo faltando, tipo errado ou
    uso que nao cabe no lote declarado volta erro nomeado; nada
    e ajustado em silencio."""
    if not isinstance(dados, dict):
        raise ValueError("intake recusado: esperado objeto JSON")
    faltam = [c for c in CAMPOS_INTAKE
              if dados.get(c) in (None, "")]
    if faltam:
        raise ValueError("intake recusado: campos ausentes "
                         + ", ".join(faltam))
    uso = str(dados["uso"]).strip().lower()
    if uso not in MINIMOS_LAVRAS:
        raise ValueError(
            f"intake recusado: uso '{uso}' fora da regua "
            "declarada " + ", ".join(sorted(MINIMOS_LAVRAS)))
    try:
        frente = float(dados["frente_m"])
        prof = float(dados["profundidade_m"])
        pav = int(dados["pavimentos"])
    except (TypeError, ValueError):
        raise ValueError("intake recusado: frente/profundidade/"
                         "pavimentos nao numericos") from None
    if frente <= 0 or prof <= 0 or pav < 1:
        raise ValueError("intake recusado: dimensao ou "
                         "pavimentos fora do positivo")
    area_min, frente_min = MINIMOS_LAVRAS[uso]
    area = frente * prof
    if area < area_min or frente < frente_min:
        raise ValueError(
            f"intake recusado sem clamp: uso {uso} exige lote "
            f">= {area_min:.0f} m2 e frente >= {frente_min:.0f} m "
            f"(LC 156/2008 Anexo III); declarado {frente:g}x"
            f"{prof:g} = {area:g} m2. Remembrar lote ou trocar "
            "o uso; o software nao encolhe a ideia nem a lei.")
    return {"nome_projeto": str(dados["nome_projeto"]),
            "municipio": str(dados["municipio"]),
            "frente_m": frente, "profundidade_m": prof,
            "area_m2": area, "uso": uso, "pavimentos": pav,
            "minimo_declarado": {"area_m2": area_min,
                                 "frente_m": frente_min},
            "estado": "anteprojeto",
            "executivo": "bloqueado_sem_assinatura_rt_art_rrt",
            "selo": SELO}


INTAKE_EXEMPLO = {"nome_projeto": "Casa exemplo (ficticio)",
                  "municipio": "Lavras MG", "frente_m": 10,
                  "profundidade_m": 20,
                  "uso": "residencial-unifamiliar",
                  "pavimentos": 1}


def checklist(intake):
    return [{"etapa": e, "titulo": t, "pendencia": p,
             "estado": "pendente_declarado"}
            for e, t, p in ETAPAS]


def criar_projeto(dados, saida):
    """Um comando: pasta do primeiro projeto (sem rede)."""
    intake = validar_intake(dados)
    destino = Path(saida)
    destino.mkdir(parents=True, exist_ok=True)
    modelo = modelo_caso_onboarding()
    projeto = {"intake": intake, "checklist": checklist(intake),
               "guids": sorted(i["guid"] for i in
                               modelo.instancias.values()),
               "folhas_indice_r51": len(FOLHAS_R51),
               "rt_campos_declarados": "0/21",
               "licenca_cobranca": AUS, "selo": SELO}
    (destino / "projeto.json").write_text(
        json.dumps(projeto, ensure_ascii=False, indent=1),
        encoding="utf-8")
    (destino / "intake-exemplo.json").write_text(
        json.dumps(INTAKE_EXEMPLO, ensure_ascii=False, indent=1),
        encoding="utf-8")
    (destino / "rt-formulario.json").write_text(
        json.dumps(en.formulario_rt(
            en.modelo_caso_entrega()),
            ensure_ascii=False, indent=1), encoding="utf-8")
    linhas = [f"# {intake['nome_projeto']} — primeiro projeto",
              "", f"Lote {intake['frente_m']:g}x"
              f"{intake['profundidade_m']:g} m "
              f"({intake['area_m2']:g} m2), uso {intake['uso']}, "
              f"{intake['municipio']}.", "",
              "Anteprojeto: executivo so com RT habilitado e "
              "ART/RRT assinando cada folha. Software e "
              "ferramenta, o veredito e do RT.", "",
              "## Etapas"]
    linhas += [f"- [ ] {t}: {p}" for _, t, p in ETAPAS]
    (destino / "README.md").write_text(
        "\n".join(linhas) + "\n", encoding="utf-8")
    return {"projeto": intake["nome_projeto"],
            "saida": str(destino),
            "arquivos": sorted(p.name for p in destino.iterdir()),
            "etapas": len(ETAPAS), "estado": "anteprojeto",
            "executivo": intake["executivo"], "selo": SELO}


def indice_r51(modelo, conteudos=None):
    folhas = []
    for i, (codigo, disc, arquivo, pend) in enumerate(FOLHAS_R51):
        sha = None
        if conteudos and arquivo in conteudos:
            sha = hashlib.sha256(
                conteudos[arquivo].encode()).hexdigest()
        folhas.append({"folha": codigo, "disciplina": disc,
                       "arquivo": arquivo, "pagina_pdf": i + 2,
                       "escala_declarada": "1:20",
                       "revisao_pacote": "R51",
                       "estado": "anteprojeto",
                       "executivo":
                       "bloqueado_sem_assinatura_rt_art_rrt",
                       "pendencia_rt": pend, "sha256": sha})
    return {"revisao": "R51", "folhas": folhas,
            "total": len(folhas), "selo": SELO}


def resumo(modelo):
    return {"versao": VERSAO, "abas": len(ABAS_R51),
            "grupos": GRUPOS_R51, "folhas": len(FOLHAS_R51),
            "etapas": len(ETAPAS),
            "intake_exemplo": validar_intake(INTAKE_EXEMPLO),
            "triangulos_proxy": TRI_LEVE,
            "triangulos_render": TRI_RENDER,
            "normas": NORMAS, "ausencias": AUSENCIAS,
            "selo": SELO}


def matriz_par_a_par(modelo):
    nomes = {i["nome"]: i["guid"]
             for i in modelo.instancias.values()}
    pares = [("entrega-comercial", "pacote-pdf-pranchas"),
             ("pacote-pdf-pranchas", "primeiro-projeto"),
             ("primeiro-projeto", "entrega-comercial")]
    return [{"a": a, "b": b, "guid_a": nomes[a],
             "guid_b": nomes[b],
             "mesmo_modelo": nomes[a] in modelo.instancias
             and nomes[b] in modelo.instancias}
            for a, b in pares]


def memoria(modelo, conteudos=None):
    return {"resumo": resumo(modelo),
            "indice_r51": indice_r51(modelo, conteudos),
            "checklist_exemplo": checklist(
                validar_intake(INTAKE_EXEMPLO)),
            "matriz_par_a_par": matriz_par_a_par(modelo)}
