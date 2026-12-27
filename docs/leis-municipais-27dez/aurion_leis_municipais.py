"""Pacote de leis municipais Aurion — usuário carrega a lei da cidade dele,
o programa trabalha dentro das premissas de zoneamento confirmadas.

Fluxo: intake documento (fonte oficial/data/hash) -> extração assistida de
regras estruturadas com citação artigo/página (RASCUNHO) -> revisão e
confirmação do usuário/RT -> perfil de jurisdição versionado por município
-> Topos/Vesta/documentação consomem só regra confirmada, com citação.
Ausência = premissa declarada/recusa nomeada. Conflito entre documentos é
nomeado, nunca resolvido sozinho. Atrás da interface congelada.
Software ferramenta; veredito do RT/prefeitura. SINAPI sempre por estado
(preço fora deste módulo)."""
import hashlib, json, re
from dataclasses import dataclass, field

UFS = set("AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split())
CAMPOS = ("lote_minimo_m2", "frente_minima_m", "to_max", "ca_max",
          "recuo_frontal_m", "recuo_lateral_m", "recuo_fundos_m",
          "vagas_min", "permeavel_min", "altura_max_m", "usos_permitidos")

class Recusa(Exception): pass

def _hash(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

@dataclass
class DocumentoLei:
    municipio: str = ""
    uf: str = ""
    titulo: str = ""            # ex.: "Lei de Uso e Ocupação do Solo"
    fonte_oficial: str = ""     # URL/diário oficial declarado pelo usuário
    data_publicacao: str = ""
    data_carga: str = ""
    paginas: list = field(default_factory=list)   # texto por página (PDF já extraído)
    hash_arquivo: str = ""
    def quarentena(self):
        q = []
        if not self.municipio: q.append("DOC_SEM_MUNICIPIO")
        if self.uf not in UFS: q.append("DOC_UF_INVALIDA_OU_AUSENTE")
        if not self.titulo: q.append("DOC_SEM_TITULO")
        if not self.fonte_oficial: q.append("DOC_SEM_FONTE_OFICIAL_DECLARADA")
        if not self.data_publicacao: q.append("DOC_SEM_DATA_PUBLICACAO")
        if not self.data_carga: q.append("DOC_SEM_DATA_CARGA")
        if not self.hash_arquivo: q.append("DOC_SEM_HASH")
        if not self.paginas or not any(p.strip() for p in self.paginas):
            q.append("DOC_TEXTO_VAZIO")
        return q
    def validar(self):
        q = self.quarentena()
        if q: raise Recusa("QUARENTENA_" + ",".join(q))
        return self

def _artigo_antes(texto, pos):
    achados = list(_ART.finditer(texto[max(0, pos - 200):pos]))
    return achados[-1].group(1) if achados else ""

def _num(s):
    return float(s.replace(".", "").replace(",", ".")) if "," in s else float(s)

# Padrões de extração assistida (PT-BR). Cada regra nasce RASCUNHO com citação.
_PADROES = [
    ("lote_minimo_m2", r"lote m[ií]nimo[^0-9]{0,40}([\d.,]+)\s*m[²2]"),
    ("frente_minima_m", r"frente m[ií]nima[^0-9]{0,40}([\d.,]+)\s*m\b"),
    ("to_max", r"taxa de ocupa[çc][ãa]o[^0-9]{0,40}([\d.,]+)\s*(%|por cento)?"),
    ("ca_max", r"coeficiente de aproveitamento[^0-9]{0,40}([\d.,]+)"),
    ("recuo_frontal_m", r"recuo frontal[^0-9]{0,40}([\d.,]+)\s*m\b"),
    ("recuo_lateral_m", r"recuo lateral[^0-9]{0,40}([\d.,]+)\s*m\b"),
    ("recuo_fundos_m", r"recuo de fundos[^0-9]{0,40}([\d.,]+)\s*m\b"),
    ("vagas_min", r"([\d]+)\s*vagas?\b[^.]{0,60}(?:unidade|habita)"),
    ("permeavel_min", r"[áa]rea perme[áa]vel[^0-9]{0,40}([\d.,]+)\s*(%|por cento)?"),
    ("altura_max_m", r"(?:altura m[áa]xima|gabarito)[^0-9]{0,40}([\d.,]+)\s*m\b"),
]
_ART = re.compile(r"art(?:igo)?\.?\s*(\d+)", re.I)

@dataclass
class Regra:
    campo: str
    valor: object
    unidade: str = ""
    uso: str = ""               # uso a que se aplica; vazio = geral
    citacao: dict = field(default_factory=dict)  # documento/artigo/pagina/trecho/hash
    status: str = "RASCUNHO"    # RASCUNHO -> CONFIRMADA -> REVOGADA
    confirmacao: dict = field(default_factory=dict)

def extrair_regras(doc):
    """Extração assistida: rascunho citável, nunca vale sem confirmação."""
    doc.validar()
    regras = []
    for pagina, texto in enumerate(doc.paginas, start=1):
        for campo, padrao in _PADROES:
            for m in re.finditer(padrao, texto, re.I):
                valor = _num(m.group(1))
                unidade = ""
                if campo in ("to_max", "permeavel_min"):
                    if (m.lastindex or 0) >= 2 and m.group(2):
                        valor = round(valor / 100.0, 6); unidade = "fracao"
                    elif valor > 1:
                        valor = round(valor / 100.0, 6); unidade = "fracao_assumida_pct_revisar"
                    else:
                        unidade = "fracao"
                elif campo.endswith("_m2"): unidade = "m2"
                elif campo.endswith("_m"): unidade = "m"
                elif campo == "vagas_min": unidade = "vagas"; valor = int(valor)
                trecho = texto[max(0, m.start() - 60):m.end() + 60].replace("\n", " ").strip()
                regras.append(Regra(campo, valor, unidade, citacao={
                    "documento": doc.titulo, "municipio": doc.municipio, "uf": doc.uf,
                    "fonte_oficial": doc.fonte_oficial, "data_publicacao": doc.data_publicacao,
                    "artigo": _artigo_antes(texto, m.start()), "pagina": pagina,
                    "trecho": trecho, "hash_documento": doc.hash_arquivo}))
        m = re.search(r"usos permitidos\s*:\s*([^.]+)\.", texto, re.I)
        if m:
            usos = [u.strip().lower() for u in re.split(r",| e ", m.group(1)) if u.strip()]
            regras.append(Regra("usos_permitidos", usos, "lista", citacao={
                "documento": doc.titulo, "municipio": doc.municipio, "uf": doc.uf,
                "fonte_oficial": doc.fonte_oficial, "data_publicacao": doc.data_publicacao,
                "artigo": _artigo_antes(texto, m.start()), "pagina": pagina,
                "trecho": m.group(0)[:160], "hash_documento": doc.hash_arquivo}))
    return regras

def detectar_conflitos(regras):
    """Mesmo campo+uso com valores diferentes = conflito nomeado.
    O programa não escolhe sozinho: usuário/RT resolve confirmando uma."""
    grupos = {}
    for r in regras:
        if r.status == "REVOGADA": continue
        grupos.setdefault((r.campo, r.uso), []).append(r)
    conflitos = []
    for (campo, uso), rs in sorted(grupos.items()):
        valores = {json.dumps(r.valor, sort_keys=True) for r in rs}
        if len(valores) > 1:
            conflitos.append({"campo": campo, "uso": uso,
                "valores": sorted(valores),
                "citacoes": [r.citacao for r in rs],
                "resolucao": "USUARIO_RT_CONFIRMA_UMA_O_PROGRAMA_NAO_ESCOLHE"})
    return conflitos

@dataclass
class PerfilJurisdicao:
    municipio: str
    uf: str
    versao: int = 1
    regras: list = field(default_factory=list)
    trilha: list = field(default_factory=list)
    def adicionar_rascunhos(self, regras):
        for r in regras:
            if r.citacao.get("municipio") != self.municipio or r.citacao.get("uf") != self.uf:
                raise Recusa("REGRA_DE_OUTRO_MUNICIPIO_UF")
        self.regras.extend(regras)
        return self
    def confirmar(self, campo, valor, quem, data, uso=""):
        """Confirmação é ato do usuário/RT; extração sozinha não vale."""
        if not quem or not data: raise Recusa("CONFIRMACAO_SEM_QUEM_DATA")
        alvo = None
        for r in self.regras:
            if r.campo == campo and r.uso == uso and r.valor == valor and r.status == "RASCUNHO":
                alvo = r; break
        if alvo is None: raise Recusa("REGRA_RASCUNHO_NAO_ENCONTRADA")
        alvo.status = "CONFIRMADA"
        alvo.confirmacao = {"quem": quem, "data": data,
                            "hash": _hash([campo, valor, uso, alvo.citacao, quem, data])}
        self.versao += 1
        self.trilha.append({"acao": "confirmar", "campo": campo, "valor": valor,
                            "quem": quem, "data": data, "versao": self.versao})
        return alvo
    def revogar(self, campo, quem, data, uso=""):
        for r in self.regras:
            if r.campo == campo and r.uso == uso and r.status == "CONFIRMADA":
                r.status = "REVOGADA"; self.versao += 1
                self.trilha.append({"acao": "revogar", "campo": campo,
                                    "quem": quem, "data": data, "versao": self.versao})
                return r
        raise Recusa("REGRA_CONFIRMADA_NAO_ENCONTRADA")
    def regra_vigente(self, campo, uso=""):
        conf = [r for r in self.regras if r.campo == campo and r.status == "CONFIRMADA"
                and r.uso in (uso, "")]
        # regra específica do uso prevalece sobre a geral, se confirmada
        esp = [r for r in conf if r.uso == uso and uso]
        if esp: return esp[-1]
        return conf[-1] if conf else None
    def resumo(self):
        return {"municipio": self.municipio, "uf": self.uf, "versao": self.versao,
                "confirmadas": sorted({r.campo for r in self.regras if r.status == "CONFIRMADA"}),
                "rascunhos": sum(1 for r in self.regras if r.status == "RASCUNHO"),
                "conflitos": detectar_conflitos(self.regras),
                "ausentes": [c for c in CAMPOS if self.regra_vigente(c) is None]}

def aplicar(perfil, projeto):
    """Topos/Vesta/documentação consomem daqui. projeto: frente, fundo, uso,
    area_construida, projecao, recuos{frontal,lateral,fundos}, vagas,
    permeavel_m2, altura_m. Cada check carrega a citação da regra confirmada;
    regra ausente/não confirmada = ausência declarada, sem veredito naquele item."""
    area = projeto["frente"] * projeto["fundo"]
    uso = projeto.get("uso", "")
    checks = {}
    def check(nome, campo, valor_projeto, atende):
        r = perfil.regra_vigente(campo, uso)
        if r is None:
            rasc = [x for x in perfil.regras if x.campo == campo and x.status == "RASCUNHO"]
            checks[nome] = {"projeto": valor_projeto, "limite": None,
                "resultado": "REGRA_NAO_CONFIRMADA_SEM_VEREDITO" if rasc else "AUSENCIA_DECLARADA_SEM_VEREDITO",
                "citacao": rasc[0].citacao if rasc else None}
            return
        checks[nome] = {"projeto": valor_projeto, "limite": r.valor,
            "resultado": "ATENDE" if atende(valor_projeto, r.valor) else "NAO_ATENDE",
            "citacao": r.citacao, "confirmacao": r.confirmacao}
    check("LOTE_MINIMO", "lote_minimo_m2", area, lambda v, lim: v >= lim)
    check("FRENTE_MINIMA", "frente_minima_m", projeto["frente"], lambda v, lim: v >= lim)
    check("TO", "to_max", round(projeto["projecao"] / area, 4), lambda v, lim: v <= lim)
    check("CA", "ca_max", round(projeto["area_construida"] / area, 4), lambda v, lim: v <= lim)
    rec = projeto.get("recuos", {})
    for nome, campo, chave in (("RECUO_FRONTAL", "recuo_frontal_m", "frontal"),
                               ("RECUO_LATERAL", "recuo_lateral_m", "lateral"),
                               ("RECUO_FUNDOS", "recuo_fundos_m", "fundos")):
        if chave in rec: check(nome, campo, rec[chave], lambda v, lim: v >= lim)
    if "vagas" in projeto:
        check("VAGAS", "vagas_min", projeto["vagas"], lambda v, lim: v >= lim)
    if "permeavel_m2" in projeto:
        check("PERMEAVEL", "permeavel_min", round(projeto["permeavel_m2"] / area, 4),
              lambda v, lim: v >= lim)
    if "altura_m" in projeto:
        check("ALTURA", "altura_max_m", projeto["altura_m"], lambda v, lim: v <= lim)
    r_usos = perfil.regra_vigente("usos_permitidos", uso)
    if r_usos is None:
        checks["USO"] = {"projeto": uso, "limite": None,
                         "resultado": "AUSENCIA_DECLARADA_SEM_VEREDITO", "citacao": None}
    else:
        checks["USO"] = {"projeto": uso, "limite": r_usos.valor,
            "resultado": "ATENDE" if uso.lower() in r_usos.valor else "NAO_ATENDE",
            "citacao": r_usos.citacao, "confirmacao": r_usos.confirmacao}
    resultados = [c["resultado"] for c in checks.values()]
    if "NAO_ATENDE" in resultados: veredito = "NAO_ATENDE_LEI_CONFIRMADA"
    elif any("SEM_VEREDITO" in r for r in resultados):
        veredito = "PARCIAL_AUSENCIAS_DECLARADAS_RT_CONFIRMA"
    else: veredito = "ATENDE_LEI_CONFIRMADA_RT_CONFIRMA"
    return {"municipio": perfil.municipio, "uf": perfil.uf, "versao_perfil": perfil.versao,
            "area_lote": area, "uso": uso, "checks": checks, "veredito": veredito,
            "rt": "", "prefeitura": "NÃO APROVADO",
            "hash": _hash([perfil.municipio, perfil.uf, perfil.versao, projeto, checks])}

def citacao_para_prancha(perfil):
    """Documentação: linha de citação da jurisdição para o selo/memorial."""
    conf = [r for r in perfil.regras if r.status == "CONFIRMADA"]
    docs = sorted({f"{r.citacao.get('documento','')} ({r.citacao.get('municipio','')}/"
                   f"{r.citacao.get('uf','')}, publ. {r.citacao.get('data_publicacao','')})"
                   for r in conf})
    return {"jurisdicao": f"{perfil.municipio}/{perfil.uf}", "versao_perfil": perfil.versao,
            "documentos_confirmados": docs,
            "regras_confirmadas": len(conf),
            "ausentes": [c for c in CAMPOS if perfil.regra_vigente(c) is None],
            "prefeitura": "NÃO APROVADO"}

def perfil_lavras():
    """Exemplo existente: Lavras/MG, LC 156/2008 Anexo III (LC 377/2018).
    Só o que a fonte sustenta; TO/CA/recuos/vagas/permeável/altura seguem
    ausência declarada até documento carregado e confirmado."""
    cit = {"documento": "LC 156/2008 Anexo III (LC 377/2018)", "municipio": "Lavras",
           "uf": "MG", "fonte_oficial": "legislacao_municipal_lavras_declarada",
           "data_publicacao": "2008", "artigo": "Anexo III", "pagina": "",
           "trecho": "dimensoes minimas de lote por uso", "hash_documento": "perfil_existente_aurion"}
    p = PerfilJurisdicao("Lavras", "MG")
    for uso, lote, frente in (("residencial_unifamiliar", 200, 10),
                              ("residencial_popular", 200, 10),
                              ("multifamiliar", 300, 12), ("misto", 300, 12),
                              ("economico_local", 300, 12), ("kitnets", 300, 12),
                              ("hotelaria", 1000, 20)):
        for campo, valor, un in (("lote_minimo_m2", lote, "m2"),
                                 ("frente_minima_m", frente, "m")):
            r = Regra(campo, valor, un, uso=uso, citacao=dict(cit))
            p.regras.append(r)
            p.confirmar(campo, valor, "perfil_existente_aurion_regra_petrea_dono",
                        "2026-12-22", uso=uso)
    return p

LEI_FICTICIA = [
    "LEI FICTICIA DE ENSAIO DECLARADA - nao e lei real de municipio algum. "
    "Art. 10. O lote minimo tera 250 m2 e a frente minima de 10 m. "
    "Art. 11. A taxa de ocupacao maxima e de 60% e o coeficiente de "
    "aproveitamento maximo e 1,5. Art. 12. Recuo frontal minimo de 3 m, "
    "recuo lateral minimo de 1,5 m e recuo de fundos minimo de 2 m.",
    "Art. 13. Serao exigidas 4 vagas por unidade habitacional coletiva. "
    "Art. 14. A area permeavel minima e de 20% do lote. "
    "Art. 15. A altura maxima da edificacao e de 12 m. "
    "Art. 16. Usos permitidos: residencial unifamiliar, kitnets e misto."]

def prova():
    doc = DocumentoLei("Vale Exemplo", "MG", "Lei ficticia de ensaio declarada",
                       "fonte_ficticia_declarada", "2026-01-01", "2026-12-27",
                       LEI_FICTICIA, _hash(LEI_FICTICIA))
    regras = extrair_regras(doc)
    perfil = PerfilJurisdicao("Vale Exemplo", "MG").adicionar_rascunhos(regras)
    projeto = {"frente": 12, "fundo": 25, "uso": "kitnets", "area_construida": 360,
               "projecao": 150, "recuos": {"frontal": 3, "lateral": 1.5, "fundos": 2},
               "vagas": 4, "permeavel_m2": 75, "altura_m": 9}
    antes = aplicar(perfil, projeto)  # nada confirmado: sem veredito
    for r in list(perfil.regras):
        perfil.confirmar(r.campo, r.valor, "usuario_ensaio_declarado", "2026-12-27", uso=r.uso)
    depois = aplicar(perfil, projeto)
    lavras = perfil_lavras()
    recusa_lavras = aplicar(lavras, {"frente": 10, "fundo": 20, "uso": "kitnets",
        "area_construida": 200, "projecao": 100,
        "recuos": {"frontal": 3, "lateral": 1.5, "fundos": 2}, "vagas": 2})
    return {"regras_extraidas_rascunho": len(regras),
            "antes_confirmacao": antes["veredito"],
            "depois_confirmacao": depois,
            "lavras_kitnets_10x20": {"lote": recusa_lavras["checks"]["LOTE_MINIMO"],
                                     "veredito": recusa_lavras["veredito"]},
            "citacao_prancha": citacao_para_prancha(perfil)}

if __name__ == "__main__":
    print(json.dumps(prova(), ensure_ascii=False, indent=1, default=str))
