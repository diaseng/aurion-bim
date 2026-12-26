#!/usr/bin/env python3
"""IFC4 exportado + viewer proprio + validacao estrutural
independente (rodada 47), sobre o mesmo federado um GUID das
rodadas 20-46 (lote-base Lavras 10x20).

Fatia seguinte ao SINAPI mensal da rodada 46, na fila "IFC em
viewer real": o modelo sai em IFC4 (STEP Part 21, ISO 10303-21;
esquema IFC4 da ISO 16739-1 citado por numero e assunto, nenhuma
tabela copiada), com projeto/terreno/edificio/pavimentos, parede
ancorada nos niveis e cada instancia do federado como elemento,
GUID do modelo convertido para o GlobalId IFC de 22 caracteres
(bijecao conferida em teste, round-trip). Um parser independente
do exportador le o arquivo de volta: cabecalho, ids unicos,
referencias existentes, GlobalId valido e unico, contagens por
tipo e selo anteprojeto; arquivo truncado, esquema errado, id
duplicado ou referencia quebrada sao recusados sem clamp e sem
alterar o estado anterior. O viewer proprio le o mesmo arquivo
exportado (arvore espacial, contagens, parede comprimento x
altura do modelo) — nao e viewer de terceiro: abertura em
IfcOpenShell/BlenderBIM ou outro visualizador externo segue
ausencia declarada, nao afirmada. Espessura da parede e campo do
RT: sem ela nao ha solido extrudado inventado; a parede sai sem
representacao solida e com a ausencia nomeada em propriedade.
Posicao das instancias sem colocacao no modelo sai sem colocacao,
nunca posicao presumida. Indice R47: 31 folhas (29 da R46 +
IFC-01 exportacao/validacao e IFC-02 viewer/arvore), hash por
folha, executivo bloqueado sem RT + ART/RRT assinando cada folha,
selo RT vazio. Software e ferramenta; veredito e do RT. Cleber e
projetista, nunca engenheiro ou arquiteto.
"""
from __future__ import annotations

import copy
import hashlib
import re
import uuid

from comum import SELO, guid
import calculo_completo as cx
import sinapi_mensal as sm

AUS = cx.AUS
TRI_LEVE, TRI_RENDER = 220, 16000
# G38 (gate P0): arquivo IFC e entrada hostil. Tetos duros de
# tamanho/complexidade do parser, recusa nomeada sem clamp --
# nunca truncar, amostrar ou corrigir em silencio. Valores
# declarados aqui para o dono revisar num lugar so; arquivo
# legitimo acima do teto e recusado inteiro, nao processado
# em parte. Sandbox/fila isolada seguem necessarios se um dia
# houver upload/worker remoto (hoje a entrada e arquivo local).
LIMITE_BYTES_IFC = 50 * 1024 * 1024
LIMITE_ENTIDADES_IFC = 250_000
LIMITE_LINHAS_IFC = 400_000
LIMITE_LINHA_IFC = 1_000_000
# Carimbo fixo declarado: exportacao deterministica, hash estavel
# entre rodadas; nao e data de obra nem de aprovacao.
CARIMBO = "2026-12-26T00:00:00"
ALFABETO_GID = ("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
                "abcdefghijklmnopqrstuvwxyz_$")
NORMAS = [
    "ISO 16739-1 (IFC, Industry Foundation Classes): esquema "
    "IFC4 citado por numero e assunto, tabela nao copiada",
    "ISO 10303-21 (STEP Part 21): formato texto do arquivo "
    "exportado, citado por numero e assunto",
    "ABNT NBR 6492 (representacao de projetos de arquitetura)",
]
AUSENCIAS = [
    "abertura do IFC em visualizador de terceiro "
    "(IfcOpenShell/BlenderBIM ou equivalente) com registro: "
    "viewer desta rodada e proprio, nao de terceiro",
    "espessura da parede declarada pelo RT (sem ela nao ha "
    "solido extrudado; parede sai sem representacao solida)",
    "colocacao (posicao/orientacao) real das instancias no "
    "modelo (projeto/RT); sem colocacao, elemento sai sem "
    "placement, nunca posicao presumida",
    "arquivo mensal SINAPI real, vinculo item-codigo e BDI "
    "(orcamentista/RT, rodada 46: 0/5 precificados)",
    "campos do RT do consolidado R45 (0/21 declarados)",
    "assinatura do RT e ART/RRT em cada folha (sem isso o "
    "pacote segue anteprojeto, nao executivo)",
]
FOLHAS_R47 = sm.FOLHAS_R46 + [
    ("IFC-01", "Interoperabilidade",
     "IFC-01-exportacao-validacao.svg",
     "abertura em visualizador de terceiro e espessura RT"),
    ("IFC-02", "Interoperabilidade",
     "IFC-02-viewer-arvore-espacial.svg",
     "colocacao real das instancias e assinatura RT/ART-RRT"),
]


def modelo_caso_ifc():
    """Federado da rodada 46 intacto + instancia IFC/viewer."""
    m = sm.modelo_caso_sinapi()
    m.ifc_importado = {}
    inst = {"nome": "ifc-exportacao-viewer",
            "tipo": "ifc-exportacao-viewer",
            "guid": guid("ifc-exportacao-viewer"),
            "hospedeiro_guid": guid("orcamento-sinapi-mensal"),
            "triangulos_modelo_leve": TRI_LEVE,
            "triangulos_render": TRI_RENDER, "selo": SELO}
    m.instancias[inst["guid"]] = inst
    return m


# --- GlobalId IFC (22 caracteres) <-> GUID do modelo -----------
def guid_para_globalid(guid_texto):
    """UUID de 128 bits -> GlobalId IFC de 22 caracteres
    (primeiro caractere 0-3, resto base 64 do alfabeto IFC)."""
    valor = uuid.UUID(str(guid_texto)).int
    chars = [ALFABETO_GID[valor >> 126]]
    resto = valor & ((1 << 126) - 1)
    for _ in range(21):
        chars.append(ALFABETO_GID[resto & 63])
        resto >>= 6
    return "".join(chars)


def globalid_para_guid(globalid):
    if not re.fullmatch(r"[0-3][0-9A-Za-z_$]{21}",
                        str(globalid or "")):
        raise ValueError("GlobalId fora do formato IFC de 22 "
                         "caracteres: recusado sem clamp")
    valor = ALFABETO_GID.index(globalid[0]) << 126
    for i, c in enumerate(globalid[1:]):
        valor |= ALFABETO_GID.index(c) << (6 * i)
    return str(uuid.UUID(int=valor))


def _txt(texto):
    """String STEP: aspas simples dobradas, sem quebra de linha."""
    return "'" + str(texto).replace("'", "''").replace(
        "\n", " ") + "'"


def _num(valor):
    return f"{float(valor):.6f}".rstrip("0").rstrip(".") \
        if float(valor) % 1 else f"{float(valor):.1f}"


class _Escritor:
    def __init__(self):
        self.linhas = []
        self._prox = 0

    def add(self, tipo, args):
        self._prox += 1
        self.linhas.append(f"#{self._prox}={tipo}({args});")
        return self._prox


def exportar_ifc(modelo):
    """IFC4 STEP deterministico do federado: espacos, parede
    ancorada e instancias com o mesmo GUID (GlobalId), selo
    anteprojeto e campos RT vazios em propriedade. Sem espessura
    do RT nao ha solido; sem colocacao nao ha placement."""
    e = _Escritor()
    pessoa = e.add("IFCPERSON", "$,$,'Cleber Dias',$,$,$,$,$")
    org = e.add("IFCORGANIZATION",
                "$,'Aurion BIM','projetista; software e "
                "ferramenta, veredito e do RT',$,$")
    pessoa_org = e.add("IFCPERSONANDORGANIZATION",
                       f"#{pessoa},#{org},$,$")
    app = e.add("IFCAPPLICATION",
                f"#{org},'rodada 47','Aurion BIM','AURION'")
    dono = e.add("IFCOWNERHISTORY",
                 f"#{pessoa_org},#{app},$,.ADDED.,$,$,$,"
                 "1766707200")
    unid_comp = e.add("IFCSIUNIT", "*,.LENGTHUNIT.,$,.METRE.")
    unid_area = e.add("IFCSIUNIT",
                      "*,.AREAUNIT.,$,.SQUARE_METRE.")
    unid_vol = e.add("IFCSIUNIT", "*,.VOLUMEUNIT.,$,.CUBIC_METRE.")
    unid_ang = e.add("IFCSIUNIT", "*,.PLANEANGLEUNIT.,$,.RADIAN.")
    unidades = e.add("IFCUNITASSIGNMENT",
                     f"(#{unid_comp},#{unid_area},#{unid_vol},"
                     f"#{unid_ang})")
    origem = e.add("IFCCARTESIANPOINT", "(0.,0.,0.)")
    eixo = e.add("IFCAXIS2PLACEMENT3D", f"#{origem},$,$")
    contexto = e.add("IFCGEOMETRICREPRESENTATIONCONTEXT",
                     f"$,'Model',3,1.0E-5,#{eixo},$")

    def gid(nome_ou_guid):
        texto = str(nome_ou_guid)
        try:
            uuid.UUID(texto)
            return guid_para_globalid(texto)
        except ValueError:
            return guid_para_globalid(guid(texto))

    projeto = e.add(
        "IFCPROJECT",
        f"'{gid(modelo.guid)}',#{dono},{_txt(modelo.nome)},"
        f"{_txt(SELO)},$,$,$,(#{contexto}),#{unidades}")
    colocacao = e.add("IFCLOCALPLACEMENT", f"$,#{eixo}")
    terreno = e.add(
        "IFCSITE",
        f"'{gid('terreno-lote-10x20')}',#{dono},"
        "'lote-base 10x20 m Lavras',"
        "'frente de 10 m; certidao e campo do RT',$,"
        f"#{colocacao},$,$,.ELEMENT.,$,$,$,$,$")
    edificio = e.add(
        "IFCBUILDING",
        f"'{gid('edificio-casa-ficticia')}',#{dono},"
        "'casa unifamiliar ficticia',"
        "'caso de conferencia, sem dado real',$,"
        f"#{colocacao},$,$,.ELEMENT.,$,$,$")
    pavimentos = {}
    for nome, cota in sorted(modelo.niveis.items(),
                             key=lambda kv: kv[1]):
        ponto = e.add("IFCCARTESIANPOINT",
                      f"(0.,0.,{_num(cota)})")
        eixo_nivel = e.add("IFCAXIS2PLACEMENT3D", f"#{ponto},$,$")
        coloca_nivel = e.add("IFCLOCALPLACEMENT",
                             f"#{colocacao},#{eixo_nivel}")
        pavimentos[nome] = e.add(
            "IFCBUILDINGSTOREY",
            f"'{gid('pavimento-' + nome)}',#{dono},"
            f"{_txt(nome)},'nivel do modelo federado',$,"
            f"#{coloca_nivel},$,$,.ELEMENT.,{_num(cota)}")
    e.add("IFCRELAGGREGATES",
          f"'{gid('rel-projeto-terreno')}',#{dono},$,$,"
          f"#{projeto},(#{terreno})")
    e.add("IFCRELAGGREGATES",
          f"'{gid('rel-terreno-edificio')}',#{dono},$,$,"
          f"#{terreno},(#{edificio})")
    lista_pav = ",".join(f"#{p}" for p in pavimentos.values())
    e.add("IFCRELAGGREGATES",
          f"'{gid('rel-edificio-pavimentos')}',#{dono},$,$,"
          f"#{edificio},({lista_pav})")

    elementos = []
    for parede in modelo.paredes.values():
        # Sem espessura declarada pelo RT: representacao solida
        # ausente nomeada, nunca espessura presumida.
        rep = "$"
        if parede.get("espessura_m"):
            perfil = e.add(
                "IFCRECTANGLEPROFILEDEF",
                f".AREA.,$,#{eixo},"
                f"{_num(parede['comprimento_m'])},"
                f"{_num(parede['espessura_m'])}")
            direcao = e.add("IFCDIRECTION", "(0.,0.,1.)")
            solido = e.add(
                "IFCEXTRUDEDAREASOLID",
                f"#{perfil},#{eixo},#{direcao},"
                f"{_num(parede['altura_m'])}")
            forma = e.add("IFCSHAPEREPRESENTATION",
                          f"#{contexto},'Body','SweptSolid',"
                          f"(#{solido})")
            rep_id = e.add("IFCPRODUCTDEFINITIONSHAPE",
                           f"$,$,(#{forma})")
            rep = f"#{rep_id}"
        parede_id = e.add(
            "IFCWALL",
            f"'{gid(parede['guid'])}',#{dono},"
            f"{_txt(parede['nome'])},"
            f"'comprimento {_num(parede['comprimento_m'])} m x "
            f"altura {_num(parede['altura_m'])} m derivada dos "
            f"niveis {parede['nivel_base']} a "
            f"{parede['nivel_topo']}; area "
            f"{_num(parede['area_m2'])} m2; espessura: "
            "ausencia declarada (campo do RT)',$,"
            f"#{colocacao},{rep},$,$")
        elementos.append(parede_id)
    for inst in sorted(modelo.instancias.values(),
                       key=lambda i: i["nome"]):
        elementos.append(e.add(
            "IFCBUILDINGELEMENTPROXY",
            f"'{gid(inst['guid'])}',#{dono},"
            f"{_txt(inst['nome'])},"
            f"{_txt('tipo ' + str(inst.get('tipo', '')) + '; '
                    'colocacao: ausencia declarada')},"
            "$,$,$,$,$"))
    lista_elem = ",".join(f"#{i}" for i in elementos)
    terreo = pavimentos.get("terreo") or next(
        iter(pavimentos.values()))
    e.add("IFCRELCONTAINEDINSPATIALSTRUCTURE",
          f"'{gid('rel-pavimento-elementos')}',#{dono},$,$,"
          f"({lista_elem}),#{terreo}")

    def propriedade(nome, valor):
        return e.add("IFCPROPERTYSINGLEVALUE",
                     f"{_txt(nome)},$,IFCTEXT({_txt(valor)}),$")

    props = [
        propriedade("Estado", "anteprojeto"),
        propriedade("Executivo",
                    "bloqueado sem RT habilitado + ART/RRT "
                    "assinando cada folha"),
        propriedade("ResponsavelTecnico", ""),
        propriedade("ART_RRT", ""),
        propriedade("Selo", SELO),
        propriedade("IndiceFolhas", "R47: 31 folhas, 1:20 "
                    "declarada, selo RT vazio"),
        propriedade("ViewerTerceiro",
                    "ausencia declarada: abertura em "
                    "visualizador externo nao registrada"),
    ]
    conjunto = e.add(
        "IFCPROPERTYSET",
        f"'{gid('pset-aurion-anteprojeto')}',#{dono},"
        "'Pset_AurionAnteprojeto',$,("
        + ",".join(f"#{p}" for p in props) + ")")
    e.add("IFCRELDEFINESBYPROPERTIES",
          f"'{gid('rel-pset-projeto')}',#{dono},$,$,"
          f"(#{projeto}),#{conjunto}")

    cabecalho = [
        "ISO-10303-21;",
        "HEADER;",
        "FILE_DESCRIPTION(('Aurion BIM anteprojeto; executivo "
        "so com RT + ART/RRT'),'2;1');",
        f"FILE_NAME('aurion-anteprojeto.ifc','{CARIMBO}',"
        "('Cleber Dias'),('Aurion BIM'),'Aurion BIM rodada 47',"
        "'','');",
        "FILE_SCHEMA(('IFC4'));",
        "ENDSEC;",
        "DATA;",
    ]
    return "\n".join(cabecalho + e.linhas +
                     ["ENDSEC;", "END-ISO-10303-21;", ""])


# --- Parser/validador independente do exportador ---------------
_RE_ENTIDADE = re.compile(
    r"#(\d+)\s*=\s*([A-Z0-9_]+)\s*\((.*)\)\s*;\s*$")
_RE_REF = re.compile(r"#(\d+)")
_RE_GID = re.compile(r"'([0-3][0-9A-Za-z_$]{21})'")


def _sem_strings(texto):
    return re.sub(r"'(?:[^']|'')*'", "''", texto)


def analisar_ifc(texto):
    """Le o STEP sem usar o exportador. Invalido: recusa sem
    clamp (ValueError), nada e corrigido em silencio."""
    if not isinstance(texto, str) or not texto.strip():
        raise ValueError("arquivo IFC vazio: recusado sem clamp")
    # G38: teto de bytes antes de qualquer varredura. Caracteres
    # ja acima do teto recusam sem codificar; na faixa em que
    # UTF-8 multibyte pode estourar, confere o tamanho real.
    if len(texto) > LIMITE_BYTES_IFC:
        raise ValueError(
            f"arquivo IFC acima do teto de {LIMITE_BYTES_IFC} "
            "bytes: recusado sem clamp")
    if len(texto) > LIMITE_BYTES_IFC // 4:
        try:
            tamanho = len(texto.encode("utf-8"))
        except UnicodeEncodeError:
            raise ValueError(
                "arquivo IFC nao e texto UTF-8 valido: "
                "recusado sem clamp") from None
        if tamanho > LIMITE_BYTES_IFC:
            raise ValueError(
                f"arquivo IFC acima do teto de "
                f"{LIMITE_BYTES_IFC} bytes: recusado sem clamp")
    linhas = []
    for bruta in texto.splitlines():
        if len(linhas) >= LIMITE_LINHAS_IFC:
            raise ValueError(
                f"arquivo IFC acima do teto de "
                f"{LIMITE_LINHAS_IFC} linhas: recusado sem clamp")
        if len(bruta) > LIMITE_LINHA_IFC:
            raise ValueError(
                f"linha IFC acima do teto de {LIMITE_LINHA_IFC} "
                "caracteres: recusado sem clamp")
        limpa = bruta.strip()
        if limpa:
            linhas.append(limpa)
    if linhas[0] != "ISO-10303-21;" or \
            linhas[-1] != "END-ISO-10303-21;":
        raise ValueError("arquivo truncado ou sem moldura "
                         "ISO-10303-21: recusado sem clamp")
    esquema = [l for l in linhas
               if l.startswith("FILE_SCHEMA")]
    if esquema != ["FILE_SCHEMA(('IFC4'));"]:
        raise ValueError("esquema fora de IFC4: recusado "
                         "sem clamp")
    entidades = {}
    for linha in linhas:
        m = _RE_ENTIDADE.match(linha)
        if not m:
            continue
        numero, tipo, args = int(m.group(1)), m.group(2), \
            m.group(3)
        if numero in entidades:
            raise ValueError(f"id duplicado #{numero}: "
                             "recusado sem clamp")
        if len(entidades) >= LIMITE_ENTIDADES_IFC:
            raise ValueError(
                f"arquivo IFC acima do teto de "
                f"{LIMITE_ENTIDADES_IFC} entidades: recusado "
                "sem clamp")
        entidades[numero] = {"tipo": tipo, "args": args}
    if not entidades:
        raise ValueError("sem entidades IFC: recusado sem clamp")
    for numero, ent in entidades.items():
        for ref in _RE_REF.findall(_sem_strings(ent["args"])):
            if int(ref) not in entidades:
                raise ValueError(
                    f"referencia quebrada #{ref} em "
                    f"#{numero}: recusado sem clamp")
    contagem = {}
    globalids = {}
    for numero, ent in entidades.items():
        contagem[ent["tipo"]] = contagem.get(ent["tipo"], 0) + 1
        if ent["tipo"].startswith("IFCREL") or \
                ent["tipo"] in ("IFCPROJECT", "IFCSITE",
                                "IFCBUILDING",
                                "IFCBUILDINGSTOREY", "IFCWALL",
                                "IFCBUILDINGELEMENTPROXY",
                                "IFCPROPERTYSET"):
            m = _RE_GID.search(ent["args"])
            if not m:
                raise ValueError(
                    f"{ent['tipo']} #{numero} sem GlobalId "
                    "valido: recusado sem clamp")
            if m.group(1) in globalids:
                raise ValueError(
                    f"GlobalId duplicado {m.group(1)}: "
                    "recusado sem clamp")
            globalids[m.group(1)] = numero
    if contagem.get("IFCPROJECT", 0) != 1:
        raise ValueError("IFCPROJECT ausente ou duplicado: "
                         "recusado sem clamp")
    return {"entidades": entidades, "contagem": contagem,
            "globalids": globalids,
            "total_entidades": len(entidades),
            "sha256_arquivo": hashlib.sha256(
                texto.encode("utf-8")).hexdigest()}


def importar_ifc(modelo, texto):
    """Importa para conferencia; invalido nao altera o estado
    anterior do modelo."""
    analise = analisar_ifc(texto)
    modelo.ifc_importado = {
        "total_entidades": analise["total_entidades"],
        "contagem": analise["contagem"],
        "sha256_arquivo": analise["sha256_arquivo"]}
    return memoria(modelo)


def guids_do_modelo(modelo):
    guids = {modelo.guid}
    guids |= set(modelo.paredes)
    guids |= set(modelo.instancias)
    return guids


def round_trip(modelo, texto=None):
    """Exporta e le de volta: todo GUID do federado volta pelo
    GlobalId, nenhum elemento a mais nem a menos."""
    texto = texto if texto is not None else exportar_ifc(modelo)
    analise = analisar_ifc(texto)
    voltados = {globalid_para_guid(g)
                for g in analise["globalids"]}
    do_modelo = guids_do_modelo(modelo)
    return {
        "guids_modelo": len(do_modelo),
        "guids_no_ifc_do_modelo": len(do_modelo & voltados),
        "faltando": sorted(do_modelo - voltados),
        "paredes_ifc": analise["contagem"].get("IFCWALL", 0),
        "paredes_modelo": len(modelo.paredes),
        "proxies_ifc": analise["contagem"].get(
            "IFCBUILDINGELEMENTPROXY", 0),
        "instancias_modelo": len(modelo.instancias),
        "pavimentos_ifc": analise["contagem"].get(
            "IFCBUILDINGSTOREY", 0),
        "total_entidades": analise["total_entidades"],
        "sha256_arquivo": analise["sha256_arquivo"],
        "selo": SELO}


def viewer(modelo, texto=None):
    """Viewer proprio sobre o arquivo exportado: arvore espacial
    e contagens lidas do IFC, parede com dimensoes do modelo.
    Nao e visualizador de terceiro (ausencia declarada)."""
    texto = texto if texto is not None else exportar_ifc(modelo)
    analise = analisar_ifc(texto)
    parede = next(iter(modelo.paredes.values()))
    return {
        "arvore": ["Projeto", "Terreno (lote 10x20)",
                   "Edificio (casa ficticia)"] +
                  [f"Pavimento {n} (cota {c:.2f} m)"
                   for n, c in sorted(modelo.niveis.items(),
                                      key=lambda kv: kv[1])],
        "contagem_por_tipo": analise["contagem"],
        "total_entidades": analise["total_entidades"],
        "elementos": analise["contagem"].get("IFCWALL", 0) +
        analise["contagem"].get("IFCBUILDINGELEMENTPROXY", 0),
        "parede": {"nome": parede["nome"],
                   "comprimento_m": parede["comprimento_m"],
                   "altura_m": parede["altura_m"],
                   "area_m2": parede["area_m2"],
                   "espessura_m": AUS,
                   "solido": AUS + ": sem espessura do RT"},
        "viewer_terceiro": AUS,
        "sha256_arquivo": analise["sha256_arquivo"],
        "selo": SELO}


def indice_r47(modelo, conteudos=None):
    conteudos = conteudos or {}
    folhas = []
    for codigo, disciplina, arquivo, pendencia in FOLHAS_R47:
        svg = conteudos.get(arquivo)
        folhas.append({
            "folha": codigo, "disciplina": disciplina,
            "arquivo": f"pranchas/{arquivo}",
            "escala_declarada": "1:20",
            "revisao_pacote": "R47",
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
        ("ifc-sinapi", nomes["ifc-exportacao-viewer"],
         nomes["orcamento-sinapi-mensal"]),
        ("ifc-completo", nomes["ifc-exportacao-viewer"],
         nomes["calculo-completo-rt"]),
        ("ifc-disciplinas", nomes["ifc-exportacao-viewer"],
         nomes["calculo-disciplinas-rt"]),
    ]
    parede = next(iter(modelo.paredes.values()))
    pares.append(("ifc-parede", nomes["ifc-exportacao-viewer"],
                  parede["guid"]))
    guids_modelo = set(nomes.values()) | set(modelo.paredes)
    return [{"par": nome, "guid_a": a, "guid_b": b,
             "no_modelo": a in guids_modelo and b in guids_modelo}
            for nome, a, b in pares]


def memoria(modelo):
    nomes = {i["nome"]: i["guid"]
             for i in modelo.instancias.values()}
    texto = exportar_ifc(modelo)
    return {
        "projeto_tipo": "casa unifamiliar ficticia, lote-base "
                        "10x20 m em Lavras, mesmo federado um GUID",
        "guids": {
            "orcamento-sinapi-mensal":
                nomes["orcamento-sinapi-mensal"],
            "ifc-exportacao-viewer":
                nomes["ifc-exportacao-viewer"]},
        "round_trip": round_trip(modelo, texto),
        "viewer": viewer(modelo, texto),
        "consolidado_r45": cx.consolidado_disciplinas(modelo),
        "orcamento_r46": sm.orcamento(modelo),
        "indice_r47": indice_r47(modelo),
        "normas_citadas": NORMAS,
        "triangulos_modelo_leve": TRI_LEVE,
        "triangulos_render": TRI_RENDER,
        "ausencias_declaradas": AUSENCIAS,
        "veredito": AUS + ": executivo so com RT habilitado + "
                    "ART/RRT assinando cada folha",
        "selo": SELO}
