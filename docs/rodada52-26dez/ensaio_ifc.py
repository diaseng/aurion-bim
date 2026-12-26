#!/usr/bin/env python3
"""Ensaio de prontidao do IFC para visualizador de terceiro
(rodada 52), sobre o federado um GUID das rodadas 20-51
(lote-base Lavras frente 10 m, 10x20).

O que muda: ate a R51 a ausencia era so nomeada ("nenhum
viewer de terceiro abriu o IFC"). Agora ha um ensaio
repetivel, so com biblioteca padrao, que le o arquivo STEP
sem usar o exportador (reusa o parser independente da R47) e
julga criterios nomeados de prontidao para abertura externa:
moldura/esquema, referencias, GlobalId unico, arvore
espacial, contencao, unidades SI, conjuntos de propriedades
e -- o achado honesto -- representacao geometrica e
colocacao dos elementos. Criterio sem evidencia sai
"falha_nomeada" ou ausencia declarada, nunca verde por
presuncao: no arquivo atual os elementos sao majoritariamente
proxy sem solido nem colocacao, e o ensaio diz isso com
numero, para a correcao ser por blocos na fonte.

Isto NAO e abertura em visualizador de terceiro nem
certificacao buildingSMART: o registro de abertura externa
segue em campo vazio para o dono preencher (visualizador,
versao, data, resultado). Software e ferramenta; veredito e
do RT habilitado. Selo anteprojeto, RT/ART-RRT vazio.
Cleber e projetista, nunca engenheiro ou arquiteto.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from comum import SELO, guid
import ifc_viewer as iv
import onboarding as onb

AUS = onb.AUS
BASE = Path(__file__).resolve().parent
VERSAO = "0.52.0-anteprojeto"
TRI_LEVE, TRI_RENDER = onb.TRI_LEVE, onb.TRI_RENDER
ABAS_R52 = onb.ABAS_R51 + [("ensaio-ifc", "Ensaio IFC")]
GRUPOS_R52 = [
    (g, r, (m + ["ensaio-ifc"]) if g == "projeto"
     else list(m)) for g, r, m in onb.GRUPOS_R51]
FOLHAS_R52 = onb.FOLHAS_R51 + [
    ("ENS-01", "Ensaio IFC",
     "ENS-01-prontidao-viewer.svg",
     "abertura registrada em visualizador de terceiro"),
    ("ENS-02", "Ensaio IFC",
     "ENS-02-registro-abertura.svg",
     "geometria/colocacao dos elementos e registro externo"),
]
NORMAS = [
    "buildingSMART IFC4 (ISO 16739): citado por nome/assunto; "
    "certificado false, ensaio proprio nao e certificacao",
    "ISO 10303-21 (STEP): moldura e referencias conferidas "
    "por parser independente do exportador",
    "ABNT NBR 6492 (representacao): folhas ENS-01/ENS-02 no "
    "indice R52, escala declarada 1:20",
]
AUSENCIAS = [
    "abertura registrada em visualizador de terceiro "
    "(visualizador, versao, data e resultado em campo vazio; "
    "ensaio local nao substitui)",
    "representacao geometrica solida dos elementos "
    "(IfcShapeRepresentation/IfcExtrudedAreaSolid) e "
    "colocacao por elemento: falha nomeada do ensaio",
    "GitHub Actions ligado e primeiro check lido (check runs "
    "0 apos push da R51; clique do dono em Settings)",
    "merge do PR#1: bloqueado sem check verde lido e sem "
    "revisar hf_deploy (dispara na main e publica a demo se "
    "HF_TOKEN e AURION_HF_REPO_ID existirem; push de "
    "workflow pelo conector retorna 403)",
    "licenca, cobranca, assinatura digital, SINAPI real, "
    "BDI, certidao e cliente real (dono/terceiros)",
    "21 campos do RT (0/21), ART/RRT e teste com usuario real",
]
# Registro da abertura externa: vazio de proposito. So o dono
# preenche, depois de abrir de verdade num visualizador.
REGISTRO_ABERTURA = {
    "visualizador": "", "versao": "", "data": "",
    "arquivo_sha256": "", "abriu_sem_erro": "",
    "arvore_espacial_visivel": "", "elementos_visiveis": "",
    "observacoes": "",
    "estado": "ausencia_declarada: nao registrado",
}
_RE_REF = re.compile(r"#(\d+)")


def modelo_caso_ensaio():
    m = onb.modelo_caso_onboarding()
    inst = {"nome": "ensaio-ifc-viewer",
            "tipo": "ensaio-ifc-viewer",
            "guid": guid("ensaio-ifc-viewer"),
            "hospedeiro_guid": guid("primeiro-projeto"),
            "triangulos_modelo_leve": TRI_LEVE,
            "triangulos_render": TRI_RENDER, "selo": SELO}
    m.instancias[inst["guid"]] = inst
    return m


def _refs(args):
    return [int(r) for r in _RE_REF.findall(
        iv._sem_strings(args))]


def _criterio(nome, estado, evidencia, falta=""):
    return {"criterio": nome, "estado": estado,
            "evidencia": evidencia, "falta": falta}


def ensaiar_texto(texto):
    """Ensaio sobre um texto IFC qualquer. Arquivo invalido e
    recusa sem clamp (ValueError do parser da R47); arquivo
    valido sai com criterios pass/falha_nomeada/ausencia."""
    analise = iv.analisar_ifc(texto)
    ent = analise["entidades"]
    cont = analise["contagem"]
    criterios = [
        _criterio("moldura_step_e_esquema_ifc4", "passa",
                  "ISO-10303-21 + FILE_SCHEMA IFC4 conferidos"),
        _criterio("referencias_resolvem", "passa",
                  f"{analise['total_entidades']} entidades, "
                  "nenhuma referencia quebrada"),
        _criterio("globalid_unico", "passa",
                  f"{len(analise['globalids'])} GlobalIds "
                  "unicos de 22 caracteres"),
    ]
    # Arvore espacial: agregacoes projeto>terreno>edificio>
    # pavimentos lidas das relacoes, nao presumidas.
    agregacoes = [e for e in ent.values()
                  if e["tipo"] == "IFCRELAGGREGATES"]
    tipos_espaciais = {t: cont.get(t, 0) for t in (
        "IFCPROJECT", "IFCSITE", "IFCBUILDING",
        "IFCBUILDINGSTOREY")}
    if agregacoes and all(tipos_espaciais.values()):
        criterios.append(_criterio(
            "arvore_espacial", "passa",
            f"{len(agregacoes)} agregacoes; projeto/terreno/"
            f"edificio/{tipos_espaciais['IFCBUILDINGSTOREY']} "
            "pavimentos"))
    else:
        criterios.append(_criterio(
            "arvore_espacial", "falha_nomeada",
            f"agregacoes={len(agregacoes)} tipos="
            f"{tipos_espaciais}",
            "completar agregacoes espaciais na fonte"))
    contidos = 0
    for e in ent.values():
        if e["tipo"] == "IFCRELCONTAINEDINSPATIALSTRUCTURE":
            contidos += max(len(_refs(e["args"])) - 2, 0)
    elementos = cont.get("IFCWALL", 0) + cont.get(
        "IFCBUILDINGELEMENTPROXY", 0)
    criterios.append(_criterio(
        "contencao_espacial",
        "passa" if elementos and contidos >= elementos
        else "falha_nomeada",
        f"{contidos} elementos contidos de {elementos}",
        "" if contidos >= elementos else
        "conter todos os elementos num pavimento"))
    unidades = [e["args"] for e in ent.values()
                if e["tipo"] == "IFCSIUNIT"]
    metro = any(".METRE." in u and ".LENGTHUNIT." in u
                for u in unidades)
    criterios.append(_criterio(
        "unidades_si", "passa" if metro else "falha_nomeada",
        f"{len(unidades)} unidades SI; comprimento em metro"
        if metro else f"{len(unidades)} unidades SI sem metro",
        "" if metro else "declarar unidade de comprimento"))
    psets = cont.get("IFCPROPERTYSET", 0)
    criterios.append(_criterio(
        "conjuntos_de_propriedades",
        "passa" if psets else "falha_nomeada",
        f"{psets} conjunto(s) de propriedades",
        "" if psets else "anexar propriedades ao projeto"))
    # O achado central: geometria e colocacao.
    solidos = sum(cont.get(t, 0) for t in (
        "IFCSHAPEREPRESENTATION", "IFCEXTRUDEDAREASOLID",
        "IFCFACETEDBREP", "IFCPOLYLINE"))
    criterios.append(_criterio(
        "representacao_geometrica",
        "passa" if solidos else "falha_nomeada",
        f"{solidos} representacoes geometricas para "
        f"{elementos} elementos",
        "" if solidos else
        "gerar solido/perfil por elemento na fonte; sem isso "
        "visualizador externo abre arvore vazia de forma"))
    proxies = cont.get("IFCBUILDINGELEMENTPROXY", 0)
    criterios.append(_criterio(
        "tipos_de_elemento",
        "passa" if elementos and proxies * 2 < elementos
        else "falha_nomeada",
        f"{proxies} de {elementos} elementos sao proxy "
        "generico",
        "tipar elementos (parede, laje, esquadria) na fonte"
        if proxies * 2 >= elementos else ""))
    criterios.append(_criterio(
        "abertura_visualizador_terceiro", "ausencia_declarada",
        "nenhum registro de abertura externa",
        "dono abre o arquivo num visualizador e preenche o "
        "registro (visualizador, versao, data, resultado)"))
    passam = sum(1 for c in criterios if c["estado"] == "passa")
    return {
        "total_entidades": analise["total_entidades"],
        "contagem_por_tipo": cont,
        "elementos": elementos, "proxies": proxies,
        "representacoes_geometricas": solidos,
        "criterios": criterios,
        "criterios_passam": f"{passam}/{len(criterios)}",
        "pronto_para_terceiro": all(
            c["estado"] == "passa" for c in criterios),
        "registro_abertura": dict(REGISTRO_ABERTURA),
        "sha256_arquivo": analise["sha256_arquivo"],
        "certificado_buildingsmart": False,
        "selo": SELO}


def ensaiar_modelo(modelo):
    return ensaiar_texto(iv.exportar_ifc(modelo))


def ensaiar_arquivo(caminho):
    # G38: entrada hostil -- teto de bytes conferido no tamanho
    # do arquivo e na leitura limitada (teto+1), nunca lendo o
    # arquivo inteiro sem limite para a memoria. Binario
    # (GLB/IFCZIP) nao decodifica como UTF-8: recusa nomeada.
    caminho = Path(caminho)
    if caminho.stat().st_size > iv.LIMITE_BYTES_IFC:
        raise ValueError(
            f"arquivo IFC acima do teto de "
            f"{iv.LIMITE_BYTES_IFC} bytes: recusado sem clamp")
    with caminho.open("rb") as fluxo:
        dados = fluxo.read(iv.LIMITE_BYTES_IFC + 1)
    if len(dados) > iv.LIMITE_BYTES_IFC:
        raise ValueError(
            f"arquivo IFC acima do teto de "
            f"{iv.LIMITE_BYTES_IFC} bytes: recusado sem clamp")
    try:
        texto = dados.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError(
            "arquivo nao e IFC texto UTF-8 (binario GLB/IFCZIP "
            "ou codificacao invalida): recusado sem clamp"
        ) from None
    resultado = ensaiar_texto(texto)
    resultado["arquivo"] = str(caminho)
    return resultado


def indice_r52(modelo, conteudos=None):
    folhas = []
    for i, (codigo, disc, arquivo, pend) in enumerate(FOLHAS_R52):
        sha = None
        if conteudos and arquivo in conteudos:
            sha = hashlib.sha256(
                conteudos[arquivo].encode()).hexdigest()
        folhas.append({"folha": codigo, "disciplina": disc,
                       "arquivo": arquivo, "pagina_pdf": i + 2,
                       "escala_declarada": "1:20",
                       "revisao_pacote": "R52",
                       "estado": "anteprojeto",
                       "executivo":
                       "bloqueado_sem_assinatura_rt_art_rrt",
                       "pendencia_rt": pend, "sha256": sha})
    return {"revisao": "R52", "folhas": folhas,
            "total": len(folhas), "selo": SELO}


def resumo(modelo):
    ensaio = ensaiar_modelo(modelo)
    return {"versao": VERSAO, "abas": len(ABAS_R52),
            "grupos": GRUPOS_R52, "folhas": len(FOLHAS_R52),
            "criterios_passam": ensaio["criterios_passam"],
            "pronto_para_terceiro":
                ensaio["pronto_para_terceiro"],
            "elementos": ensaio["elementos"],
            "proxies": ensaio["proxies"],
            "representacoes_geometricas":
                ensaio["representacoes_geometricas"],
            "triangulos_proxy": TRI_LEVE,
            "triangulos_render": TRI_RENDER,
            "normas": NORMAS, "ausencias": AUSENCIAS,
            "selo": SELO}


def matriz_par_a_par(modelo):
    nomes = {i["nome"]: i["guid"]
             for i in modelo.instancias.values()}
    pares = [("primeiro-projeto", "ensaio-ifc-viewer"),
             ("ensaio-ifc-viewer", "pacote-pdf-pranchas"),
             ("ensaio-ifc-viewer", "entrega-comercial")]
    return [{"a": a, "b": b, "guid_a": nomes[a],
             "guid_b": nomes[b],
             "mesmo_modelo": nomes[a] in modelo.instancias
             and nomes[b] in modelo.instancias}
            for a, b in pares]


def memoria(modelo, conteudos=None):
    return {"resumo": resumo(modelo),
            "ensaio": ensaiar_modelo(modelo),
            "indice_r52": indice_r52(modelo, conteudos),
            "matriz_par_a_par": matriz_par_a_par(modelo)}
