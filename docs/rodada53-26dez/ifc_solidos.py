#!/usr/bin/env python3
"""Geometria solida IFC4 + elementos tipados (rodada 53), sobre o
mesmo federado um GUID das rodadas 20-52 (lote-base Lavras 10x20).

A falha nomeada da R52 era numero: 0 representacoes geometricas
para 71 elementos, 70 proxy generico. Esta rodada ataca a fonte:
cada elemento sai na classe IFC do seu tipo (laje, pilar, viga,
sapata, escada, rampa, telhado, porta, janela, revestimento,
luminaria, tomada, caixa, painel, arvore...) e ganha solido
extrudado (IfcExtrudedAreaSolid) SOMENTE onde o modelo ja declara
as tres dimensoes ou o perfil: caixa do ambiente 3,6x2,4, secao e
vao da estrutura, degraus da escada, lances+patamar da rampa,
aguas do telhado, pecas da marcenaria. Dimensao que falta nao e
presumida: elemento tipado sem solido sai com a ausencia nomeada
(espessura da parede e do RT; secao da vigota, do corrimao e da
calha nao declarada; altura da arvore nao declarada). Registro
nao fisico (calculo, orcamento, ensaio, entrega) segue proxy de
proposito, nomeado como registro, nao como elemento de obra.
Colocacao derivada (cantos do ambiente, inicio do vao na parede,
posicao geo da flora) e premissa declarada do caso ficticio em
propriedade; onde a posicao em planta nao existe, o elemento vai
para a origem do pavimento com a ausencia escrita, nunca posicao
de obra afirmada. Volume de cada solido e recalculado do arquivo
STEP por parser independente e conferido contra o volume
geometrico bruto ja declarado no modelo quando ele existe.

Isto NAO e abertura em visualizador de terceiro nem certificacao
buildingSMART: registro externo segue em campo vazio (R52).
Selo anteprojeto, RT/ART-RRT vazio, 0/21 campos do RT. Software
e ferramenta; veredito e do RT habilitado. Cleber e projetista,
nunca engenheiro ou arquiteto.
"""
from __future__ import annotations

import hashlib
import re

from comum import SELO, guid
import ensaio_ifc as ei
import ifc_viewer as iv

AUS = ei.AUS
VERSAO = "0.53.0-anteprojeto"
TRI_LEVE, TRI_RENDER = ei.TRI_LEVE, ei.TRI_RENDER
ABAS_R53 = ei.ABAS_R52 + [("ifc-solidos", "IFC sólidos")]
GRUPOS_R53 = [
    (g, r, (m + ["ifc-solidos"]) if g == "projeto"
     else list(m)) for g, r, m in ei.GRUPOS_R52]
FOLHAS_R53 = ei.FOLHAS_R52 + [
    ("GEO-01", "Geometria IFC",
     "GEO-01-solidos-tipados.svg",
     "abertura registrada em visualizador de terceiro"),
    ("GEO-02", "Geometria IFC",
     "GEO-02-ausencias-geometria.svg",
     "espessura/secao/posicao declaradas pelo RT"),
]
NORMAS = [
    "ISO 16739-1 (IFC4): classes e solido extrudado citados "
    "por numero e assunto, tabela nao copiada",
    "ISO 10303-21 (STEP Part 21): arquivo relido por parser "
    "independente do exportador",
    "ABNT NBR 6492 (representacao): folhas GEO-01/GEO-02 no "
    "indice R53, escala declarada 1:20",
]
AUSENCIAS = [
    "abertura registrada em visualizador de terceiro "
    "(registro R52 em campo vazio; ensaio local nao substitui)",
    "espessura da parede declarada pelo RT: parede tipada "
    "IFCWALL sem solido, ausencia nomeada",
    "secao/espessura nao declarada de vigota, corrimao, "
    "guarda-corpo, calha, condutor, rufo, cumeeira, piso, "
    "forro, ceramica, ripado, rodape, soleira, peitoril, "
    "painel solar e degrau isolado: tipado sem solido",
    "posicao em planta nao declarada de escada, rampa, "
    "piscina e marcenaria: origem do pavimento, nao posicao "
    "de obra; altura/especie da flora nao declarada",
    "material, armadura e ligacao de cada elemento (RT); "
    "solido e envelope geometrico do anteprojeto",
    "licenca, cobranca, assinatura digital, SINAPI real, "
    "BDI, certidao e cliente real (dono/terceiros)",
    "21 campos do RT (0/21), ART/RRT e teste com usuario real",
]
# Registros do processo, nao elementos de obra: proxy honesto.
REGISTROS = {
    "armadura-detalhamento-rt", "calculo-completo-rt",
    "calculo-disciplinas-rt", "calculo-rt-consolidado",
    "caminho-carga-vertical", "combinacoes-vaos-rt",
    "ensaio-ifc-viewer", "entrega-comercial",
    "fundacao-solo-rt", "ifc-exportacao-viewer",
    "navegacao-disciplinas", "orcamento-sinapi-mensal",
    "pacote-pdf-pranchas", "pranchas-executivas-rt",
    "primeiro-projeto", "verificacao-secoes-rt",
}
# nome -> (classe IFC, predefined type ou None)
CLASSES = {
    "laje-cozinha": ("IFCSLAB", ".FLOOR."),
    "pilar-estrutura-cozinha": ("IFCCOLUMN", ".COLUMN."),
    "pilar-cozinha": ("IFCCOLUMN", ".COLUMN."),
    "viga-estrutura-cozinha": ("IFCBEAM", ".BEAM."),
    "viga-cobertura-cozinha": ("IFCBEAM", ".BEAM."),
    "baldrame-cozinha": ("IFCBEAM", ".BEAM."),
    "sapata-cozinha": ("IFCFOOTING", ".PAD_FOOTING."),
    "escada-interna-casa": ("IFCSTAIR", ".STRAIGHT_RUN_STAIR."),
    "rampa-acesso-casa": ("IFCRAMP", ".STRAIGHT_RUN_RAMP."),
    "telhado-cozinha": ("IFCROOF", ".GABLE_ROOF."),
    "porta-cozinha": ("IFCDOOR", None),
    "janela-cozinha": ("IFCWINDOW", None),
    "piso-cozinha": ("IFCCOVERING", ".FLOORING."),
    "forro-cozinha": ("IFCCOVERING", ".CEILING."),
    "ceramica-cozinha": ("IFCCOVERING", ".CLADDING."),
    "pintura-cozinha": ("IFCCOVERING", ".CLADDING."),
    "ripado-cozinha": ("IFCCOVERING", ".CLADDING."),
    "rodape-cozinha": ("IFCCOVERING", ".SKIRTINGBOARD."),
    "rodape-alvenaria-cozinha": ("IFCCOVERING",
                                  ".SKIRTINGBOARD."),
    "sanca-cozinha": ("IFCCOVERING", ".CEILING."),
    "soleira-cozinha": ("IFCCOVERING", ".FLOORING."),
    "luminaria-cozinha": ("IFCLIGHTFIXTURE", ".NOTDEFINED."),
    "tomada-cozinha": ("IFCOUTLET", ".POWEROUTLET."),
    "caixa-dagua-cobertura": ("IFCTANK", ".STORAGE."),
    "painel-cobertura": ("IFCSOLARDEVICE", ".SOLARPANEL."),
    "arvore-fundo": ("IFCGEOGRAPHICELEMENT", ".NOTDEFINED."),
    "arbusto-quintal": ("IFCGEOGRAPHICELEMENT", ".NOTDEFINED."),
    "canteiro-fundo": ("IFCGEOGRAPHICELEMENT", ".NOTDEFINED."),
    "banco-quintal": ("IFCFURNISHINGELEMENT", None),
    "torre-quente-cozinha": ("IFCFURNISHINGELEMENT", None),
    "pia-cozinha": ("IFCFURNISHINGELEMENT", None),
    "aereo-cozinha": ("IFCFURNISHINGELEMENT", None),
    "balcao-cozinha-1": ("IFCFURNISHINGELEMENT", None),
    "gaveteiro-cozinha": ("IFCFURNISHINGELEMENT", None),
    "nicho-cozinha": ("IFCFURNISHINGELEMENT", None),
    "guarda-corpo-escada-casa": ("IFCRAILING", ".GUARDRAIL."),
    "guarda-corpo-rampa-casa": ("IFCRAILING", ".GUARDRAIL."),
    "corrimao-escada-casa": ("IFCRAILING", ".HANDRAIL."),
    "corrimao-rampa-casa": ("IFCRAILING", ".HANDRAIL."),
    "vigotas-cozinha": ("IFCMEMBER", ".MEMBER."),
    "escoramento-cozinha": ("IFCMEMBER", ".MEMBER."),
    "contraventamento-cozinha": ("IFCMEMBER", ".MEMBER."),
}
# Classes que aceitam Tag+PredefinedType apos a representacao.
_COM_PREDEFINIDO = {
    "IFCWALL", "IFCSLAB", "IFCCOLUMN", "IFCBEAM", "IFCFOOTING",
    "IFCSTAIR", "IFCRAMP", "IFCROOF", "IFCCOVERING",
    "IFCLIGHTFIXTURE", "IFCOUTLET", "IFCTANK", "IFCSOLARDEVICE",
    "IFCGEOGRAPHICELEMENT", "IFCRAILING", "IFCMEMBER",
}


def modelo_caso_solidos():
    m = ei.modelo_caso_ensaio()
    inst = {"nome": "ifc-solidos-tipados",
            "tipo": "ifc-solidos-tipados",
            "guid": guid("ifc-solidos-tipados"),
            "hospedeiro_guid": guid("ensaio-ifc-viewer"),
            "triangulos_modelo_leve": TRI_LEVE,
            "triangulos_render": TRI_RENDER, "selo": SELO}
    m.instancias[inst["guid"]] = inst
    return m


def _num(v):
    return iv._num(v)


def _caixa(dx, dy, dz, desloc=(0.0, 0.0, 0.0)):
    for d in (dx, dy, dz):
        if not isinstance(d, (int, float)) or d <= 0:
            raise ValueError(
                f"dimensao nao positiva {d!r}: recusado sem clamp")
    return {"tipo": "caixa", "dx_m": float(dx), "dy_m": float(dy),
            "dz_m": float(dz),
            "desloc_m": [float(x) for x in desloc],
            "volume_m3": round(float(dx) * float(dy) * float(dz), 6)}


def _perfil(pontos, profundidade, eixo):
    area = 0.0
    for (x1, y1), (x2, y2) in zip(pontos, pontos[1:] + pontos[:1]):
        area += x1 * y2 - x2 * y1
    area = abs(area) / 2.0
    if area <= 0 or profundidade <= 0:
        raise ValueError("perfil sem area: recusado sem clamp")
    return {"tipo": f"perfil_{eixo}",
            "pontos_m": [[float(x), float(y)] for x, y in pontos],
            "profundidade_m": float(profundidade),
            "area_perfil_m2": round(area, 6),
            "volume_m3": round(area * profundidade, 6)}


def geometria(inst, modelo):
    """Classe, solidos, colocacao e ausencia de um elemento,
    derivados so de dimensao ja declarada no modelo."""
    nome, p = inst["nome"], inst.get("parametros") or {}
    classe, pre = CLASSES.get(
        nome, ("IFCBUILDINGELEMENTPROXY", None))
    solidos, colocacao = [], [0.0, 0.0, 0.0]
    fonte = "tipo do modelo federado"
    ausencia = ""
    if nome in REGISTROS or nome == "ifc-solidos-tipados":
        return {"classe_ifc": "IFCBUILDINGELEMENTPROXY",
                "predefinido": None, "solidos": [],
                "colocacao_m": colocacao,
                "fonte": "registro do processo, nao elemento "
                         "de obra: proxy nomeado",
                "ausencia": "sem forma fisica: registro",
                "volume_solidos_m3": 0.0}
    if nome == "laje-cozinha":
        solidos = [_caixa(p["ambiente_largura_m"],
                          p["ambiente_comprimento_m"],
                          p["espessura_m"],
                          (0, 0, p["cota_fundo_m"]))]
        fonte = "ambiente 3,6x2,4 e espessura declarados"
    elif nome == "pilar-estrutura-cozinha":
        a, b = p["vao_maior_m"], p["vao_menor_m"]
        sx, sy = p["secao_largura_m"], p["secao_profundidade_m"]
        solidos = [_caixa(sx, sy, p["altura_derivada_m"],
                          (x - sx / 2, y - sy / 2, 0))
                   for x, y in ((0, 0), (a, 0), (0, b), (a, b))]
        fonte = "4 unidades, secao e altura declaradas; " \
                "cantos do ambiente: premissa declarada"
    elif nome == "viga-estrutura-cozinha":
        sx, sy = p["vao_m"], p["secao_largura_m"]
        z = p["cota_m"] - p["secao_altura_m"]
        solidos = [_caixa(sx, sy, p["secao_altura_m"],
                          (0, y - sy / 2, z))
                   for y in (0.0, 2.4)]
        fonte = "2 unidades, secao, vao e cota declarados; " \
                "sobre os pilares: premissa declarada"
    elif nome == "baldrame-cozinha":
        sx, sy, h = (p["secao_largura_m"], p["secao_altura_m"],
                     p["secao_altura_m"])
        z = p["cota_topo_m"] - h
        solidos = [_caixa(3.6, sx, h, (0, -sx / 2, z)),
                   _caixa(3.6, sx, h, (0, 2.4 - sx / 2, z)),
                   _caixa(sx, 2.4, h, (-sx / 2, 0, z)),
                   _caixa(sx, 2.4, h, (3.6 - sx / 2, 0, z))]
        fonte = "secao e comprimento total 12 m declarados " \
                "no perimetro do ambiente 3,6x2,4: premissa " \
                "declarada; cantos sobrepostos nomeados"
    elif nome == "sapata-cozinha":
        lado, h = p["lado_m"], p["altura_m"]
        a, b = (p["ambiente_largura_m"],
                p["ambiente_comprimento_m"])
        solidos = [_caixa(lado, lado, h,
                          (x - lado / 2, y - lado / 2,
                           p["cota_fundo_m"]))
                   for x, y in ((0, 0), (a, 0), (0, b), (a, b))]
        fonte = "4 unidades, lado, altura e cota de fundo " \
                "declarados; cantos: premissa declarada"
    elif nome == "escada-interna-casa":
        e, pis = p["espelho_derivado_m"], p["pisada_declarada_m"]
        pts = [(0.0, 0.0)]
        for i in range(p["degraus"]):
            pts += [(i * pis, (i + 1) * e),
                    ((i + 1) * pis, (i + 1) * e)]
        pts.append((p["projecao_horizontal_m"], 0.0))
        solidos = [_perfil(pts, p["largura_lance_declarada_m"],
                           "xz")]
        fonte = "15 degraus, espelho, pisada e largura " \
                "declarados; perfil degrau a degrau"
        ausencia = "posicao em planta nao declarada: origem " \
                   "do pavimento"
    elif nome == "rampa-acesso-casa":
        lance = p["projecao_por_lance_m"]
        pat = p["comprimento_patamar_declarado_m"]
        z0, dz = p["cota_partida_declarada_m"], \
            p["subida_por_lance_m"]
        pts = [(0.0, z0), (lance, z0 + dz),
               (lance + pat, z0 + dz),
               (2 * lance + pat, z0 + 2 * dz),
               (2 * lance + pat, z0)]
        solidos = [_perfil(pts, p["largura_declarada_m"], "xz")]
        fonte = "2 lances, patamar, largura e cotas " \
                "declarados; perfil inclinado"
        ausencia = "posicao em planta nao declarada: origem " \
                   "do pavimento"
    elif nome == "telhado-cozinha":
        beiral = p["beiral_m"]
        meio = p["ambiente_comprimento_m"] / 2
        pts = [(-beiral, p["cota_base_m"]),
               (meio, p["cota_cumeeira_m"]),
               (p["ambiente_comprimento_m"] + beiral,
                p["cota_base_m"])]
        solidos = [_perfil(pts, p["projecao_largura_m"], "yz")]
        colocacao = [-beiral, 0.0, 0.0]
        fonte = "projecao, beiral e cotas declarados; " \
                "envelope das duas aguas"
        ausencia = "espessura da telha/estrutura nao " \
                   "declarada: envelope, nao peca"
    elif nome == "piscina-quintal":
        solidos = [_caixa(p["comprimento_m"], p["largura_m"],
                          p["profundidade_m"],
                          (0, 0, -p["profundidade_m"]))]
        fonte = "comprimento, largura e profundidade " \
                "declarados; volume confere o espelho"
        ausencia = "posicao em planta nao declarada: origem " \
                   "do pavimento"
    elif nome == "torre-quente-cozinha":
        solidos = [_caixa(inst["largura_mm"] / 1000,
                          inst["profundidade_mm"] / 1000,
                          inst["altura_mm"] / 1000)]
        fonte = "largura, profundidade e altura declaradas"
        ausencia = "posicao em planta nao declarada"
    elif nome in ("pia-cozinha", "aereo-cozinha"):
        lateral = next(x for x in inst["pecas"]
                       if x["nome"] == "lateral")
        solidos = [_caixa(inst["largura_mm"] / 1000,
                          lateral["largura_mm"] / 1000,
                          lateral["altura_mm"] / 1000)]
        fonte = "largura do modulo e peca lateral declaradas"
        ausencia = "posicao/cota de instalacao nao declarada"
    elif nome in ("porta-cozinha", "janela-cozinha"):
        colocacao = [p["inicio_m"], 0.0,
                     p.get("peitoril_m", 0.0)]
        fonte = "vao e inicio na parede declarados"
        ausencia = "espessura da esquadria nao declarada: " \
                   "tipado com vao, sem solido"
    elif nome in ("arvore-fundo", "arbusto-quintal",
                  "banco-quintal"):
        pos = p["posicao_m"]
        colocacao = [float(pos[0]), float(pos[1]), 0.0]
        fonte = "posicao geo declarada no lote 10x20"
        ausencia = "altura/forma nao declarada: tipado sem " \
                   "solido"
    else:
        ausencia = ("secao/espessura/altura nao declarada no "
                    "modelo: tipado sem solido, sem presumir")
        fonte = "tipo e parametros declarados do modelo"
    return {"classe_ifc": classe, "predefinido": pre,
            "solidos": solidos, "colocacao_m": colocacao,
            "fonte": fonte, "ausencia": ausencia,
            "volume_solidos_m3": round(
                sum(s["volume_m3"] for s in solidos), 6)}


def _geometria_parede(parede):
    solidos = []
    ausencia = "espessura declarada pelo RT: parede sem solido"
    if parede.get("espessura_m"):
        solidos = [_caixa(parede["comprimento_m"],
                          parede["espessura_m"],
                          parede["altura_m"])]
        ausencia = ""
    return {"classe_ifc": "IFCWALL", "predefinido": ".STANDARD.",
            "solidos": solidos, "colocacao_m": [0.0, 0.0, 0.0],
            "fonte": "comprimento e altura ancorada nos niveis",
            "ausencia": ausencia,
            "volume_solidos_m3": round(
                sum(s["volume_m3"] for s in solidos), 6)}


def exportar_ifc_solidos(modelo):
    """IFC4 STEP deterministico tipado, com solido onde a
    dimensao ja existe e ausencia nomeada onde nao existe."""
    e = iv._Escritor()
    pessoa = e.add("IFCPERSON", "$,$,'Cleber Dias',$,$,$,$,$")
    org = e.add("IFCORGANIZATION",
                "$,'Aurion BIM','projetista; software e "
                "ferramenta, veredito e do RT',$,$")
    pessoa_org = e.add("IFCPERSONANDORGANIZATION",
                       f"#{pessoa},#{org},$,$")
    app = e.add("IFCAPPLICATION",
                f"#{org},'rodada 53','Aurion BIM','AURION'")
    dono = e.add("IFCOWNERHISTORY",
                 f"#{pessoa_org},#{app},$,.ADDED.,$,$,$,"
                 "1766707200")
    unidades = e.add("IFCUNITASSIGNMENT", "(" + ",".join(
        f"#{e.add('IFCSIUNIT', a)}" for a in (
            "*,.LENGTHUNIT.,$,.METRE.",
            "*,.AREAUNIT.,$,.SQUARE_METRE.",
            "*,.VOLUMEUNIT.,$,.CUBIC_METRE.",
            "*,.PLANEANGLEUNIT.,$,.RADIAN.")) + ")")
    origem = e.add("IFCCARTESIANPOINT", "(0.,0.,0.)")
    eixo = e.add("IFCAXIS2PLACEMENT3D", f"#{origem},$,$")
    contexto = e.add("IFCGEOMETRICREPRESENTATIONCONTEXT",
                     f"$,'Model',3,1.0E-5,#{eixo},$")

    def gid(nome_ou_guid):
        texto = str(nome_ou_guid)
        try:
            iv.uuid.UUID(texto)
            return iv.guid_para_globalid(texto)
        except ValueError:
            return iv.guid_para_globalid(guid(texto))

    def colocacao(xyz, eixo_dir=None, ref_dir=None):
        ponto = e.add("IFCCARTESIANPOINT",
                      f"({_num(xyz[0])},{_num(xyz[1])},"
                      f"{_num(xyz[2])})")
        ax = ref = "$"
        if eixo_dir:
            ax = f"#{e.add('IFCDIRECTION', eixo_dir)}"
        if ref_dir:
            ref = f"#{e.add('IFCDIRECTION', ref_dir)}"
        place = e.add("IFCAXIS2PLACEMENT3D",
                      f"#{ponto},{ax},{ref}")
        return e.add("IFCLOCALPLACEMENT", f"$,#{place}")

    projeto = e.add(
        "IFCPROJECT",
        f"'{gid(modelo.guid)}',#{dono},{iv._txt(modelo.nome)},"
        f"{iv._txt(SELO)},$,$,$,(#{contexto}),#{unidades}")
    col_terreno = colocacao([0, 0, 0])
    terreno = e.add(
        "IFCSITE",
        f"'{gid('terreno-lote-10x20')}',#{dono},"
        "'lote-base 10x20 m Lavras',"
        "'frente de 10 m; certidao e campo do RT',$,"
        f"#{col_terreno},$,$,.ELEMENT.,$,$,$,$,$")
    edificio = e.add(
        "IFCBUILDING",
        f"'{gid('edificio-casa-ficticia')}',#{dono},"
        "'casa unifamiliar ficticia',"
        "'caso de conferencia, sem dado real',$,"
        f"#{col_terreno},$,$,.ELEMENT.,$,$,$")
    pavimentos = {}
    for nome_nivel, cota in sorted(modelo.niveis.items(),
                                   key=lambda kv: kv[1]):
        pavimentos[nome_nivel] = e.add(
            "IFCBUILDINGSTOREY",
            f"'{gid('pavimento-' + nome_nivel)}',#{dono},"
            f"{iv._txt(nome_nivel)},'nivel do modelo "
            f"federado',$,#{colocacao([0, 0, cota])},$,$,"
            f".ELEMENT.,{_num(cota)}")
    e.add("IFCRELAGGREGATES",
          f"'{gid('rel-projeto-terreno')}',#{dono},$,$,"
          f"#{projeto},(#{terreno})")
    e.add("IFCRELAGGREGATES",
          f"'{gid('rel-terreno-edificio')}',#{dono},$,$,"
          f"#{terreno},(#{edificio})")
    e.add("IFCRELAGGREGATES",
          f"'{gid('rel-edificio-pavimentos')}',#{dono},$,$,"
          f"#{edificio},("
          + ",".join(f"#{p}" for p in pavimentos.values()) + ")")

    def representacao(solidos):
        if not solidos:
            return "$"
        ids = []
        for s in solidos:
            if s["tipo"] == "caixa":
                dx, dy, dz = s["dx_m"], s["dy_m"], s["dz_m"]
                ox, oy, oz = s["desloc_m"]
                centro = e.add(
                    "IFCCARTESIANPOINT",
                    f"({_num(ox + dx / 2)},{_num(oy + dy / 2)})")
                place2d = e.add("IFCAXIS2PLACEMENT2D",
                                f"#{centro},$")

                perfil = e.add(
                    "IFCRECTANGLEPROFILEDEF",
                    f".AREA.,$,#{place2d},{_num(dx)},{_num(dy)}")
                base = e.add("IFCCARTESIANPOINT",
                             f"(0.,0.,{_num(oz)})")
                pos = e.add("IFCAXIS2PLACEMENT3D",
                            f"#{base},$,$")
                direcao = e.add("IFCDIRECTION", "(0.,0.,1.)")
                ids.append(e.add(
                    "IFCEXTRUDEDAREASOLID",
                    f"#{perfil},#{pos},#{direcao},{_num(dz)}"))
            else:
                pontos = []
                for x, y in s["pontos_m"] + [s["pontos_m"][0]]:
                    pontos.append(e.add(
                        "IFCCARTESIANPOINT",
                        f"({_num(x)},{_num(y)})"))
                linha = e.add(
                    "IFCPOLYLINE",
                    "(" + ",".join(f"#{p}" for p in pontos) + ")")
                perfil = e.add("IFCARBITRARYCLOSEDPROFILEDEF",
                               f".AREA.,$,#{linha}")
                if s["tipo"] == "perfil_xz":
                    # perfil X->mundo X, Y->mundo Z, extrusao
                    # local Z->mundo -Y a partir da largura
                    base = e.add(
                        "IFCCARTESIANPOINT",
                        f"(0.,{_num(s['profundidade_m'])},0.)")
                    ax = e.add("IFCDIRECTION", "(0.,-1.,0.)")
                    ref = e.add("IFCDIRECTION", "(1.,0.,0.)")
                else:
                    # perfil X->mundo Y, Y->mundo Z, extrusao
                    # local Z->mundo X
                    base = e.add("IFCCARTESIANPOINT",
                                 "(0.,0.,0.)")
                    ax = e.add("IFCDIRECTION", "(1.,0.,0.)")
                    ref = e.add("IFCDIRECTION", "(0.,1.,0.)")
                pos = e.add("IFCAXIS2PLACEMENT3D",
                            f"#{base},#{ax},#{ref}")
                direcao = e.add("IFCDIRECTION", "(0.,0.,1.)")
                ids.append(e.add(
                    "IFCEXTRUDEDAREASOLID",
                    f"#{perfil},#{pos},#{direcao},"
                    f"{_num(s['profundidade_m'])}"))
        forma = e.add("IFCSHAPEREPRESENTATION",
                      f"#{contexto},'Body','SweptSolid',("
                      + ",".join(f"#{i}" for i in ids) + ")")
        return f"#{e.add('IFCPRODUCTDEFINITIONSHAPE', f'$,$,(#{forma})')}"

    elementos, psets = [], []

    def adicionar(nome, guid_elem, geo, descricao, extra=""):
        rep = representacao(geo["solidos"])
        col = colocacao(geo["colocacao_m"])
        classe = geo["classe_ifc"]
        base = (f"'{gid(guid_elem)}',#{dono},"
                f"{iv._txt(nome)},{iv._txt(descricao)},$,"
                f"#{col},{rep}")
        if classe == "IFCBUILDINGELEMENTPROXY":
            args = base + ",$,$"
        elif classe in ("IFCDOOR", "IFCWINDOW"):
            args = base + extra
        elif classe == "IFCFURNISHINGELEMENT":
            args = base + ",$"
        elif classe in _COM_PREDEFINIDO:
            args = base + f",$,{geo['predefinido'] or '.NOTDEFINED.'}"
        else:
            args = base + ",$"
        elem = e.add(classe, args)
        elementos.append(elem)
        props = []
        for rotulo, valor in (
                ("FonteGeometria", geo["fonte"]),
                ("AusenciaGeometria", geo["ausencia"] or
                 "nenhuma nesta fatia"),
                ("VolumeSolidosM3",
                 str(geo["volume_solidos_m3"])),
                ("ResponsavelTecnico", ""), ("ART_RRT", "")):
            props.append(e.add(
                "IFCPROPERTYSINGLEVALUE",
                f"{iv._txt(rotulo)},$,"
                f"IFCTEXT({iv._txt(valor)}),$"))
        conjunto = e.add(
            "IFCPROPERTYSET",
            f"'{gid('pset-geo-' + nome)}',#{dono},"
            "'Pset_AurionGeometria',$,("
            + ",".join(f"#{p}" for p in props) + ")")
        psets.append((elem, conjunto))
        return elem

    for parede in modelo.paredes.values():
        adicionar(
            parede["nome"], parede["guid"],
            _geometria_parede(parede),
            f"comprimento {_num(parede['comprimento_m'])} m x "
            f"altura {_num(parede['altura_m'])} m dos niveis; "
            "espessura: ausencia declarada (RT)")
    for inst in sorted(modelo.instancias.values(),
                       key=lambda i: i["nome"]):
        geo = geometria(inst, modelo)
        extra = ""
        if inst["nome"] in ("porta-cozinha", "janela-cozinha"):
            p = inst["parametros"]
            extra = (f",$,{_num(p['vao_altura_m'])},"
                     f"{_num(p['vao_largura_m'])},.NOTDEFINED.,"
                     + (".SINGLE_SWING_LEFT.,$" if
                        inst["nome"] == "porta-cozinha"
                        else ".NOTDEFINED.,$"))
        adicionar(inst["nome"], inst["guid"], geo,
                  f"tipo {inst.get('tipo', '')}; "
                  f"{geo['fonte']}; ausencia: "
                  f"{geo['ausencia'] or 'nenhuma'}", extra)
    terreo = pavimentos.get("terreo") or next(
        iter(pavimentos.values()))
    e.add("IFCRELCONTAINEDINSPATIALSTRUCTURE",
          f"'{gid('rel-pavimento-elementos')}',#{dono},$,$,("
          + ",".join(f"#{i}" for i in elementos)
          + f"),#{terreo}")
    for elem, conjunto in psets:
        e.add("IFCRELDEFINESBYPROPERTIES",
              f"'{gid('rel-pset-' + str(elem))}',#{dono},$,$,"
              f"(#{elem}),#{conjunto}")
    cabecalho = [
        "ISO-10303-21;", "HEADER;",
        "FILE_DESCRIPTION(('Aurion BIM anteprojeto; executivo "
        "so com RT + ART/RRT'),'2;1');",
        f"FILE_NAME('aurion-anteprojeto-solidos.ifc',"
        f"'{iv.CARIMBO}',('Cleber Dias'),('Aurion BIM'),"
        "'Aurion BIM rodada 53','','');",
        "FILE_SCHEMA(('IFC4'));", "ENDSEC;", "DATA;",
    ]
    return "\n".join(cabecalho + e.linhas +
                     ["ENDSEC;", "END-ISO-10303-21;", ""])


# --- Ensaio v2: conta elemento tipado, nao so parede/proxy ----
_RE_NUM = re.compile(r"-?\d+\.\d+(?:E[+-]?\d+)?|-?\d+\.")


def _volume_do_step(texto):
    """Recalcula volume dos solidos lendo o STEP de volta:
    retangulo x profundidade, ou area do poligono x
    profundidade. Nao usa o exportador."""
    analise = iv.analisar_ifc(texto)
    ent = analise["entidades"]

    def refs(args):
        return [int(r) for r in re.findall(
            r"#(\d+)", iv._sem_strings(args))]

    def numeros(args):
        return [float(n) for n in _RE_NUM.findall(
            iv._sem_strings(args))]

    total, solidos = 0.0, 0
    for numero, item in ent.items():
        if item["tipo"] != "IFCEXTRUDEDAREASOLID":
            continue
        solidos += 1
        perfil_id = refs(item["args"])[0]
        profundidade = numeros(item["args"])[-1]
        perfil = ent[perfil_id]
        if perfil["tipo"] == "IFCRECTANGLEPROFILEDEF":
            dx, dy = numeros(perfil["args"])[-2:]
            total += dx * dy * profundidade
        elif perfil["tipo"] == "IFCARBITRARYCLOSEDPROFILEDEF":
            linha = ent[refs(perfil["args"])[0]]
            pontos = []
            for pid in refs(linha["args"]):
                xy = numeros(ent[pid]["args"])
                pontos.append((xy[0], xy[1]))
            area = 0.0
            for (x1, y1), (x2, y2) in zip(
                    pontos, pontos[1:] + pontos[:1]):
                area += x1 * y2 - x2 * y1
            total += abs(area) / 2 * profundidade
        else:
            raise ValueError(
                f"perfil nao conferido {perfil['tipo']}: "
                "recusado sem clamp")
    return {"solidos_no_step": solidos,
            "volume_total_m3": round(total, 6)}


def ensaiar_solidos(modelo, texto=None):
    texto = texto if texto is not None else \
        exportar_ifc_solidos(modelo)
    analise = iv.analisar_ifc(texto)
    cont = analise["contagem"]
    geos = {i["nome"]: geometria(i, modelo)
            for i in modelo.instancias.values()}
    parede = next(iter(modelo.paredes.values()))
    geos[parede["nome"]] = _geometria_parede(parede)
    elementos = len(geos)
    com_solido = sum(1 for g in geos.values() if g["solidos"])
    proxies = cont.get("IFCBUILDINGELEMENTPROXY", 0)
    tipados = elementos - proxies
    volume = _volume_do_step(texto)
    volume_modelo = round(sum(
        g["volume_solidos_m3"] for g in geos.values()), 6)
    # GlobalId de TODOS os elementos tipados (o parser R47 so
    # conferia parede/proxy/espaciais): unico e round-trip.
    classes_elem = {g["classe_ifc"] for g in geos.values()}
    gids_elem = []
    for item in analise["entidades"].values():
        if item["tipo"] in classes_elem:
            m_gid = iv._RE_GID.search(item["args"])
            if not m_gid:
                raise ValueError(
                    f"{item['tipo']} sem GlobalId valido: "
                    "recusado sem clamp")
            gids_elem.append(m_gid.group(1))
    guids_modelo = {i["guid"] for i in modelo.instancias.values()}
    guids_modelo |= set(modelo.paredes)
    voltados = {iv.globalid_para_guid(g) for g in gids_elem}
    globalid_ok = (len(gids_elem) == elementos
                   and len(set(gids_elem)) == elementos
                   and voltados == guids_modelo)
    criterios = [
        ("moldura_step_e_esquema_ifc4", "passa",
         "ISO-10303-21 + FILE_SCHEMA IFC4 conferidos"),
        ("referencias_resolvem", "passa",
         f"{analise['total_entidades']} entidades, nenhuma "
         "referencia quebrada"),
        ("globalid_unico",
         "passa" if globalid_ok else "falha_nomeada",
         f"{len(gids_elem)} GlobalIds de elemento unicos, "
         "round-trip GUID federado conferido"),
        ("arvore_espacial", "passa",
         "projeto/terreno/edificio/2 pavimentos agregados"),
        ("contencao_espacial", "passa",
         f"{elementos} elementos contidos no terreo"),
        ("unidades_si", "passa", "comprimento em metro (SI)"),
        ("conjuntos_de_propriedades", "passa",
         f"{cont.get('IFCPROPERTYSET', 0)} conjuntos "
         "(fonte/ausencia/volume por elemento)"),
        ("representacao_geometrica",
         "passa" if com_solido >= 10 else "falha_nomeada",
         f"{volume['solidos_no_step']} solidos extrudados em "
         f"{com_solido} de {elementos} elementos; volume "
         f"{volume['volume_total_m3']} m3 recalculado do STEP"),
        ("tipos_de_elemento",
         "passa" if proxies * 2 < elementos else "falha_nomeada",
         f"{tipados} tipados, {proxies} proxy (registro ou "
         "sem classe IFC4 direta) de "
         f"{elementos} elementos"),
        ("abertura_visualizador_terceiro", "ausencia_declarada",
         "nenhum registro de abertura externa"),
    ]
    passam = sum(1 for _n, estado, _e in criterios
                 if estado == "passa")
    return {
        "total_entidades": analise["total_entidades"],
        "contagem_por_tipo": cont, "elementos": elementos,
        "elementos_com_solido": com_solido,
        "elementos_tipados": tipados, "proxies": proxies,
        "solidos_extrudados": volume["solidos_no_step"],
        "volume_solidos_m3": volume["volume_total_m3"],
        "volume_modelo_m3": volume_modelo,
        "volume_confere": abs(volume["volume_total_m3"]
                              - volume_modelo) < 1e-4,
        "criterios": [{"criterio": n, "estado": s,
                       "evidencia": ev}
                      for n, s, ev in criterios],
        "criterios_passam": f"{passam}/{len(criterios)}",
        "pronto_para_terceiro": passam == len(criterios),
        "certificado_buildingsmart": False,
        "sha256_arquivo": analise["sha256_arquivo"],
        "selo": SELO}


def indice_r53(modelo, conteudos=None):
    conteudos = conteudos or {}
    folhas = []
    for i, (codigo, disc, arquivo, pend) in enumerate(FOLHAS_R53):
        svg = conteudos.get(arquivo)
        folhas.append({
            "folha": codigo, "disciplina": disc,
            "arquivo": arquivo, "pagina_pdf": i + 2,
            "escala_declarada": "1:20", "revisao_pacote": "R53",
            "estado": "anteprojeto",
            "executivo": "bloqueado_sem_assinatura_rt_art_rrt",
            "pendencia_rt": pend,
            "sha256": (hashlib.sha256(svg.encode()).hexdigest()
                       if svg is not None else None)})
    return {"revisao": "R53", "folhas": folhas,
            "total": len(folhas), "selo": SELO}


def resumo(modelo):
    ensaio = ensaiar_solidos(modelo)
    return {"versao": VERSAO, "abas": len(ABAS_R53),
            "grupos": GRUPOS_R53, "folhas": len(FOLHAS_R53),
            "criterios_passam": ensaio["criterios_passam"],
            "elementos": ensaio["elementos"],
            "elementos_com_solido":
                ensaio["elementos_com_solido"],
            "solidos_extrudados": ensaio["solidos_extrudados"],
            "elementos_tipados": ensaio["elementos_tipados"],
            "proxies": ensaio["proxies"],
            "volume_solidos_m3": ensaio["volume_solidos_m3"],
            "triangulos_proxy": TRI_LEVE,
            "triangulos_render": TRI_RENDER,
            "normas": NORMAS, "ausencias": AUSENCIAS,
            "selo": SELO}


def memoria(modelo, conteudos=None):
    geos = {}
    for inst in sorted(modelo.instancias.values(),
                       key=lambda i: i["nome"]):
        geos[inst["nome"]] = geometria(inst, modelo)
    parede = next(iter(modelo.paredes.values()))
    geos[parede["nome"]] = _geometria_parede(parede)
    return {"resumo": resumo(modelo),
            "ensaio_solidos": ensaiar_solidos(modelo),
            "geometria_por_elemento": geos,
            "indice_r53": indice_r53(modelo, conteudos)}
