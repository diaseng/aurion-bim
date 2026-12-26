#!/usr/bin/env python3
"""Entrega comercial (rodada 49), sobre o mesmo federado um GUID
das rodadas 20-48 (lote-base Lavras 10x20).

Quatro fatias que faltavam para vender sem depender de bastidor:
(1) SBOM CycloneDX gerado da varredura real de imports (so
biblioteca padrao + modulos locais; dependencia externa zero,
licencas declaradas e ausencia nomeada onde falta decisao do
dono) com scanner de segredos sobre os textos do pacote;
(2) instalacao limpa de um comando (CLI aurion.py: demo,
diagnostico, sbom, rt-validar) provada em copia isolada, sem o
fundador e sem rede; (3) intake do RT: os 21 campos do
consolidado R45 viram formulario validavel (valor, fonte,
registro e ART/RRT obrigatorios; campo desconhecido ou sem
fonte recusa sem clamp) — continua 0/21 declarado de verdade,
executivo bloqueado ate o RT assinar cada folha; (4)
pre-checagem do arquivo aberto antes do visualizador de
terceiro (referencias pendentes, GlobalId duplicado ou fora do
formato e esquema sao detectados aqui; abertura em programa de
terceiro segue ausencia declarada, certificado false).
Indice R49: 35 folhas (33 da R48 + ENT-01/ENT-02). Software e
ferramenta; veredito e do RT. Cleber e projetista, nunca
engenheiro ou arquiteto.
"""
from __future__ import annotations

import ast
import hashlib
import re
import sys
from pathlib import Path

from comum import SELO, guid
import calculo_combinacoes as cc
import calculo_completo as cx
import calculo_disciplinas as cd
import ifc_viewer as iv
import navegacao as nv
import sinapi_mensal as sm

AUS = cx.AUS
BASE = Path(__file__).resolve().parent
VERSAO = "0.49.0-anteprojeto"
TRI_LEVE, TRI_RENDER = 220, 16000
ABAS_R49 = nv.ABAS + [("entrega", "Entrega")]
GRUPOS_R49 = [
    (g, r, (m + ["entrega"]) if g == "projeto" else list(m))
    for g, r, m in nv.GRUPOS]
FOLHAS_R49 = nv.FOLHAS_R48 + [
    ("ENT-01", "Entrega",
     "ENT-01-sbom-instalacao.svg",
     "licenca do produto (dono) e assinatura RT/ART-RRT"),
    ("ENT-02", "Entrega",
     "ENT-02-intake-rt-ifc.svg",
     "21 campos do RT, viewer de terceiro e ART/RRT"),
]
NORMAS = [
    "CycloneDX (formato de SBOM): citado por nome e assunto; "
    "conformidade do formato nao certificada pelo software",
    "buildingSMART IFC4 (arquivo aberto): citado por nome; "
    "certificado false, abertura em terceiro ausencia declarada",
    "ABNT NBR 6492 (representacao de projetos): citada por "
    "numero e assunto, tabela nao copiada",
]
AUSENCIAS = [
    "licenca de distribuicao do produto decidida pelo dono "
    "(SBOM declara a ausencia; nada e presumido)",
    "assinatura de codigo/instalador e canal de cobranca "
    "ligados (dono; instalacao limpa local provada)",
    "21 campos do RT declarados de verdade (intake pronto, "
    "0/21; exemplo ficticio nao aplicado ao modelo)",
    "abertura do IFC em visualizador de terceiro registrada "
    "(pre-checagem local nao substitui o terceiro)",
    "arquivo mensal SINAPI real, vinculos e BDI "
    "(orcamentista/RT, rodada 46: 0/5 precificados)",
    "check do PR, merge e validacao com cliente real "
    "(dono/cliente; sem isso nao ha venda de prateleira)",
    "assinatura do RT e ART/RRT em cada folha (sem isso o "
    "pacote segue anteprojeto, nao executivo)",
]


def modelo_caso_entrega():
    """Federado da rodada 48 intacto + instancia entrega."""
    m = nv.modelo_caso_navegacao()
    inst = {"nome": "entrega-comercial",
            "tipo": "entrega-comercial",
            "guid": guid("entrega-comercial"),
            "hospedeiro_guid": guid("navegacao-disciplinas"),
            "triangulos_modelo_leve": TRI_LEVE,
            "triangulos_render": TRI_RENDER, "selo": SELO}
    m.instancias[inst["guid"]] = inst
    return m


# --- SBOM + scanner -------------------------------------------------

def _arquivos_pacote(base=BASE):
    return sorted(
        p for p in Path(base).rglob("*")
        if p.is_file() and "__pycache__" not in p.parts
        and p.suffix != ".png"
        and "identidade" not in p.relative_to(base).parts)


def varredura_imports(base=BASE):
    """Imports reais dos .py do pacote, classificados:
    biblioteca padrao, modulo local ou externo. Externo e
    achado nomeado, nunca escondido."""
    base = Path(base)
    locais = {p.stem for p in base.glob("*.py")}
    stdlib, local, externo = set(), set(), set()
    for p in sorted(base.glob("*.py")):
        arvore = ast.parse(p.read_text(encoding="utf-8"))
        for no in ast.walk(arvore):
            nomes = []
            if isinstance(no, ast.Import):
                nomes = [a.name.split(".")[0] for a in no.names]
            elif isinstance(no, ast.ImportFrom) and no.module:
                nomes = [no.module.split(".")[0]]
            for nome in nomes:
                if nome in locais:
                    local.add(nome)
                elif nome in sys.stdlib_module_names:
                    stdlib.add(nome)
                else:
                    externo.add(nome)
    return {"biblioteca_padrao": sorted(stdlib),
            "modulos_locais": sorted(local),
            "externos": sorted(externo)}


_PADROES_SEGREDO = [
    ("chave_privada", re.compile(
        r"-{5}BEGIN [A-Z ]*PRIVATE" + r" KEY-{5}")),
    ("token_github", re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}")),
    ("token_aws", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("atribuicao_segredo", re.compile(
        r"(?i)(api[_-]?key|secret|passwd|password)\s*=\s*"
        r"['\"][^'\"]{8,}['\"]")),
]


def scanner_segredos(base=BASE):
    """Varre os textos do pacote; achado sai nomeado por
    arquivo e tipo, sem reproduzir o valor."""
    achados = []
    for p in _arquivos_pacote(base):
        try:
            texto = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for tipo, padrao in _PADROES_SEGREDO:
            if padrao.search(texto):
                achados.append({
                    "arquivo": str(p.relative_to(base)),
                    "tipo": tipo})
    return {"arquivos_varridos": len(_arquivos_pacote(base)),
            "achados": achados, "total_achados": len(achados),
            "selo": SELO}


def sbom(base=BASE):
    """SBOM CycloneDX 1.5 do pacote: componente por arquivo de
    codigo com SHA-256, runtime declarado, licencas e
    ausencias nomeadas. Sem dependencia externa inventada."""
    base = Path(base)
    imp = varredura_imports(base)
    componentes = []
    for p in sorted(base.glob("*.py")):
        dados = p.read_bytes()
        componentes.append({
            "type": "file", "name": p.name,
            "hashes": [{"alg": "SHA-256",
                        "content": hashlib.sha256(
                            dados).hexdigest()}],
            "properties": [{"name": "aurion:origem",
                            "value": "codigo proprio"}]})
    return {
        "bomFormat": "CycloneDX", "specVersion": "1.5",
        "version": 1,
        "metadata": {
            "component": {
                "type": "application", "name": "Aurion BIM",
                "version": VERSAO,
                "licenses": [{"license": {
                    "name": "ausencia_declarada: licenca de "
                            "distribuicao a decidir pelo dono"}}]},
            "tools": [{"vendor": "Aurion", "name": "entrega.py",
                       "version": VERSAO}],
            "properties": [
                {"name": "aurion:runtime",
                 "value": "Python >= 3.11 (biblioteca padrao; "
                          "licenca PSF do runtime, nao "
                          "embutido no pacote)"},
                {"name": "aurion:dados_mapa",
                 "value": "OpenStreetMap (ODbL), atribuicao "
                          "em toda saida derivada"},
                {"name": "aurion:base_orcamento",
                 "value": "nao embutida; importacao do "
                          "usuario com fonte/mes/UF/hash"},
                {"name": "aurion:selo", "value": SELO}]},
        "components": componentes,
        "dependencies": [{
            "ref": "Aurion BIM",
            "dependsOn": [c["name"] for c in componentes]}],
        "aurion_imports": imp,
        "aurion_dependencias_externas": imp["externos"],
        "aurion_ausencias": AUSENCIAS}


def manifesto_instalacao(base=BASE):
    """Contrato da instalacao limpa: um comando, sem rede, sem
    dependencia externa, arquivos com hash."""
    base = Path(base)
    arquivos = []
    for p in _arquivos_pacote(base):
        arquivos.append({
            "arquivo": str(p.relative_to(base)),
            "bytes": p.stat().st_size,
            "sha256": hashlib.sha256(
                p.read_bytes()).hexdigest()})
    return {
        "produto": "Aurion BIM", "versao": VERSAO,
        "runtime": "Python >= 3.11, biblioteca padrao apenas",
        "dependencias_externas": varredura_imports(
            base)["externos"],
        "comandos": {
            "demo": "python3 aurion.py demo --saida <pasta>",
            "diagnostico": "python3 aurion.py diagnostico",
            "sbom": "python3 aurion.py sbom",
            "rt_validar": "python3 aurion.py rt-validar "
                          "<declaracao.json>"},
        "rede_necessaria": False,
        "arquivos": arquivos, "total_arquivos": len(arquivos),
        "ausencias_declaradas": [
            "instalador assinado e canal de cobranca: dono",
            "licenca de distribuicao: dono"],
        "selo": SELO}


def diagnostico(base=BASE):
    imp = varredura_imports(base)
    scan = scanner_segredos(base)
    return {
        "produto": "Aurion BIM", "versao": VERSAO,
        "python": sys.version.split()[0],
        "modulos_locais": len(imp["modulos_locais"]),
        "dependencias_externas": imp["externos"],
        "segredos_achados": scan["total_achados"],
        "estado": "anteprojeto",
        "executivo": "bloqueado_sem_assinatura_rt_art_rrt",
        "selo": SELO}


# --- Intake do RT (21 campos) ---------------------------------------

def campos_rt(modelo):
    """Os 21 campos do consolidado R45 nomeados um a um, com
    disciplina e origem; todos ausencia declarada ate o RT
    declarar com fonte."""
    campos = []
    for nome, d in cd.comercial_declarado(modelo).items():
        campos.append({"id": nome, "origem": "comercial",
                       "disciplina": d.get("disciplina", AUS),
                       "estado": AUS})
    for nome, d in cc.combinacoes_declaradas(
            modelo)["acoes"].items():
        campos.append({"id": nome, "origem": "combinacoes",
                       "disciplina": d.get(
                           "disciplina", "Estrutural"),
                       "estado": AUS})
    for nome, d in cx.limites_declarados(modelo)["itens"].items():
        campos.append({"id": nome, "origem": "limites",
                       "disciplina": d.get("disciplina", AUS),
                       "estado": AUS})
    return campos


def formulario_rt(modelo):
    campos = campos_rt(modelo)
    return {
        "formulario": "declaracao do RT — Aurion BIM",
        "total_campos": len(campos), "campos": campos,
        "obrigatorios": ["rt.nome", "rt.registro",
                         "rt.art_rrt", "fonte",
                         "campos.<id> numerico positivo"],
        "regra": "campo desconhecido, sem fonte ou valor nao "
                 "positivo recusa sem clamp; declarar nao e "
                 "aprovar: veredito e do RT assinando a folha",
        "declarados_reais": 0, "selo": SELO}


def validar_declaracao_rt(modelo, declaracao):
    """Valida a declaracao do RT. Recusa nomeando o defeito;
    contagem aritmetica, nunca conformidade. Executivo segue
    bloqueado: assinatura por folha nao e do software."""
    if not isinstance(declaracao, dict):
        raise ValueError("declaracao deve ser um objeto JSON")
    rt = declaracao.get("rt") or {}
    for chave in ("nome", "registro", "art_rrt"):
        if not str(rt.get(chave, "")).strip():
            raise ValueError(f"rt.{chave} obrigatorio")
    if not str(declaracao.get("fonte", "")).strip():
        raise ValueError("fonte obrigatoria (sem fonte, "
                         "nenhum valor entra)")
    valores = declaracao.get("campos") or {}
    conhecidos = {c["id"] for c in campos_rt(modelo)}
    desconhecidos = sorted(set(valores) - conhecidos)
    if desconhecidos:
        raise ValueError(f"campos desconhecidos: "
                         f"{desconhecidos}")
    for nome, valor in valores.items():
        if (not isinstance(valor, (int, float))
                or isinstance(valor, bool) or valor <= 0):
            raise ValueError(
                f"campo {nome}: valor numerico positivo "
                f"obrigatorio, recebido {valor!r}")
    return {
        "campos_declarados": len(valores),
        "campos_total": len(conhecidos),
        "campos_ausentes": sorted(conhecidos - set(valores)),
        "fonte": declaracao["fonte"],
        "rt": {k: rt[k] for k in ("nome", "registro",
                                  "art_rrt")},
        "executivo": "bloqueado_sem_assinatura_rt_art_rrt",
        "veredito": AUS, "selo": SELO}


def declaracao_rt_exemplo_ficticia():
    """Exemplo FICTICIO so para conferir o validador; nao
    aplicado ao modelo, nao e valor de norma."""
    return {"rt": {"nome": "RT ficticio do exemplo",
                   "registro": "registro ficticio",
                   "art_rrt": "ART/RRT ficticia"},
            "fonte": "declaracao ficticia do exemplo, so para "
                     "conferir o validador",
            "campos": {"limite_momento_viga_knm": 25.0,
                       "secao_comercial_circuito_mm2": 2.5}}


# --- Pre-checagem do arquivo aberto ---------------------------------

_ENTIDADE = re.compile(r"#(\d+)\s*=\s*([A-Z0-9_]+)\s*\(")
_REFERENCIA = re.compile(r"#(\d+)")
_GLOBALID = re.compile(r"'([0-9A-Za-z_$]{22})'")


def prechecar_ifc(texto):
    """Pre-checagem local do STEP/IFC: esquema declarado,
    referencias pendentes, GlobalId fora do formato ou
    duplicado. Nao substitui o visualizador de terceiro:
    abertura externa segue ausencia declarada."""
    entidades = {int(n): tipo
                 for n, tipo in _ENTIDADE.findall(texto)}
    corpo = texto.split("DATA;", 1)[-1]
    referencias = {int(n) for n in _REFERENCIA.findall(corpo)}
    pendentes = sorted(referencias - set(entidades))
    globalids = _GLOBALID.findall(texto)
    duplicados = sorted({g for g in globalids
                         if globalids.count(g) > 1})
    esquema = ("IFC4" if "FILE_SCHEMA" in texto
               and "IFC4" in texto else AUS)
    return {
        "esquema_declarado": esquema,
        "entidades": len(entidades),
        "referencias_pendentes": pendentes,
        "globalids": len(globalids),
        "globalids_duplicados": duplicados,
        "precheque": ("sem_defeito_detectado"
                      if not pendentes and not duplicados
                      and esquema == "IFC4"
                      else "defeito_detectado"),
        "certificado": False,
        "abertura_terceiro": AUS, "selo": SELO}


# --- Resumo / indice / memoria --------------------------------------

def resumo(modelo):
    imp = varredura_imports()
    scan = scanner_segredos()
    pre = prechecar_ifc(iv.exportar_ifc(modelo))
    form = formulario_rt(modelo)
    return {
        "versao": VERSAO,
        "abas": len(ABAS_R49),
        "grupos": [{"id": g, "rotulo": r, "total": len(m)}
                   for g, r, m in GRUPOS_R49],
        "sbom_componentes": len(sbom()["components"]),
        "dependencias_externas": imp["externos"],
        "segredos_achados": scan["total_achados"],
        "campos_rt_total": form["total_campos"],
        "campos_rt_declarados": 0,
        "ifc_precheque": pre["precheque"],
        "ifc_entidades": pre["entidades"],
        "normas_citadas": NORMAS,
        "ausencias_declaradas": AUSENCIAS, "selo": SELO}


def indice_r49(modelo, conteudos=None):
    conteudos = conteudos or {}
    folhas = []
    for codigo, disciplina, arquivo, pendencia in FOLHAS_R49:
        svg = conteudos.get(arquivo)
        folhas.append({
            "folha": codigo, "disciplina": disciplina,
            "arquivo": f"pranchas/{arquivo}",
            "escala_declarada": "1:20",
            "revisao_pacote": "R49",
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
        ("ent-nav", nomes["entrega-comercial"],
         nomes["navegacao-disciplinas"]),
        ("ent-ifc", nomes["entrega-comercial"],
         nomes["ifc-exportacao-viewer"]),
        ("ent-sinapi", nomes["entrega-comercial"],
         nomes["orcamento-sinapi-mensal"]),
    ]
    parede = next(iter(modelo.paredes.values()))
    pares.append(("ent-parede", nomes["entrega-comercial"],
                  parede["guid"]))
    guids_modelo = set(nomes.values()) | set(modelo.paredes)
    return [{"par": nome, "guid_a": a, "guid_b": b,
             "no_modelo": a in guids_modelo and b in guids_modelo}
            for nome, a, b in pares]


def memoria(modelo):
    nomes = {i["nome"]: i["guid"]
             for i in modelo.instancias.values()}
    return {
        "projeto_tipo": "casa unifamiliar ficticia, lote-base "
                        "10x20 m em Lavras, mesmo federado um GUID",
        "lavras": "frente de 10 m, lote-base 10x20; "
                  "multifamiliar/misto/economico local "
                  "300 m2/12 m (kitnet/loja so 12x25 ou dois "
                  "lotes); certidao e campo do RT",
        "guids": {
            "navegacao-disciplinas":
                nomes["navegacao-disciplinas"],
            "entrega-comercial": nomes["entrega-comercial"]},
        "entrega": resumo(modelo),
        "consolidado_r45": cx.consolidado_disciplinas(modelo),
        "orcamento_r46": sm.orcamento(modelo),
        "indice_r49": indice_r49(modelo),
        "normas_citadas": NORMAS,
        "triangulos_modelo_leve": TRI_LEVE,
        "triangulos_render": TRI_RENDER,
        "ausencias_declaradas": AUSENCIAS,
        "veredito": AUS + ": executivo so com RT habilitado + "
                    "ART/RRT assinando cada folha",
        "selo": SELO}
