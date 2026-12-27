"""Aurion E8 — orçamento terraplenagem/exterior SINAPI por estado (27/12/2026).

Fila Edificius (inspiração, engenharia reversa limpa; nada copiado da ACCA).
Quantitativos de ensaio E1–E7 -> composições/insumos SINAPI selecionados por
Muse por autonomia do dono -> orçamento parcial nomeado + auditoria RT XLS.

Regras pétreas aplicadas:
- SINAPI sempre por estado: preço só da UF do projeto + regime + data-base
  declarados em cada linha; divergência = quarentena nomeada, sem conversão
  nem média entre UFs. Preço só da base oficial importada (CAIXA/IBGE
  11/2026, MG, sem desoneração, conferida em disco); sem preço/sem
  especificação = ausência nomeada fora do total, nunca inventado.
- Seleção Muse não é confirmação RT: selo RT vazio, decisão RT vazia na
  auditoria XLS, veredito do RT. BDI só quando declarado no perfil do
  escritório/usuário (declarante/fonte/data); sem declaração, BDI ausente.
- Cenários E1–E7 são ensaios com lotes/escopos distintos e sobreposições
  possíveis (ex.: piso drenante/deck E2×E6): total é soma de cenários de
  ensaio, NÃO orçamento de obra única; sobreposição nomeada fora do total.
- Interface congelada: módulo atrás da tela.
"""
from __future__ import annotations
import csv, hashlib, io, json
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

CENT = Decimal("0.01")
FONTE = "SINAPI CAIXA/IBGE 11/2026 MG sem_desoneracao, base oficial importada"
ROTULO = "seleção Muse por autonomia; selo RT vazio; veredito do RT"
UFS = set("AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split())

def _d(v): return Decimal(str(v))
def _q(v): return v.quantize(CENT, rounding=ROUND_HALF_UP)
def _hash(obj): return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

@dataclass
class ItemE8:
    origem: str; cenario: str; guid: str; item: str
    quantidade: str; unidade: str
    codigo_sinapi: str = ""; descricao_sinapi: str = ""
    preco_unitario_rs: str = ""; uf_preco: str = ""; regime_preco: str = ""
    data_base: str = ""; premissa_selecao: str = ""; ausencia: str = ""

def _precificado(origem, cenario, guid, item, qtd, un, codigo, desc, preco, premissa):
    return ItemE8(origem, cenario, guid, item, qtd, un, codigo, desc, preco,
                  "MG", "sem_desoneracao", "2026-11", premissa)

def _ausente(origem, cenario, guid, item, qtd, un, ausencia, codigo="", desc=""):
    return ItemE8(origem, cenario, guid, item, qtd, un, codigo, desc,
                  ausencia=ausencia)

def itens_e1_e7():
    """Quantitativos dos resumos de ensaio E1–E7 (arquivos exemplos/*.json
    de cada item da fila; valores reconciliados na origem)."""
    return [
        # E1 Topos — kitnets 12x25, corte 32,9609 / aterro 14,1367 m3
        _ausente("E1 Topos", "kitnets_12x25", "e1-corte", "Corte terraplenagem platôs",
                 "32.9609", "m3",
                 "SEM_COMPOSICAO_CAMPO_ABERTO: SINAPI só tem escavação de vala/bloco; composição SICRO/RT pendente"),
        _precificado("E1 Topos", "kitnets_12x25", "e1-espalhamento", "Espalhamento material aterro",
                     "14.1367", "m3", "100574",
                     "ESPALHAMENTO DE MATERIAL COM TRATOR DE ESTEIRAS. AF_09/2024", "1.57",
                     "volume geométrico de aterro E1; exclusive escavação/carga/transporte"),
        _ausente("E1 Topos", "kitnets_12x25", "e1-compactacao", "Compactação corpo de aterro",
                 "14.1367", "m3",
                 "ESPECIFICACAO_RT_PENDENTE: tipo de solo/camada/Proctor não declarados",
                 "96386", "EXECUÇÃO E COMPACTAÇÃO DE CORPO DE ATERRO (95% PROCTOR NORMAL) SOLO ARENOSO 15CM (candidato)"),
        _ausente("E1 Topos", "kitnets_12x25", "e1-transporte-saldo", "Transporte saldo bota-fora (solto)",
                 "25.4938", "m3",
                 "SEM_DMT_DECLARADA: composição é m3xkm; distância/local de descarte do RT/usuário",
                 "95875", "TRANSPORTE CAMINHÃO BASCULANTE 10M3 VIA URBANA PAVIMENTADA DMT ATÉ 30KM (candidato m3xkm)"),
        _precificado("E1 Topos", "kitnets_12x25", "e1-regularizacao", "Regularização superfícies platôs",
                     "152", "m2", "100575",
                     "REGULARIZAÇÃO DE SUPERFÍCIES COM MOTONIVELADORA. AF_09/2024", "0.55",
                     "área platôs 120+32 m2 E1"),
        # E2 Flora — kitnets 12x25
        _precificado("E2 Flora", "kitnets_12x25", "e2-grama", "Plantio grama gramado",
                     "50", "m2", "98504", "PLANTIO DE GRAMA BATATAIS EM PLACAS. AF_07/2024",
                     "14.34", "espécie batatais = seleção Muse; RT confirma espécie"),
        _precificado("E2 Flora", "kitnets_12x25", "e2-arbusto", "Plantio arbustos canteiro+caminho",
                     "36", "un", "98509", "PLANTIO DE ARBUSTO OU CERCA VIVA. AF_07/2024",
                     "70.06", "30 canteiro + 6 caminho E2; muda/catálogo à parte"),
        _ausente("E2 Flora", "kitnets_12x25", "e2-piso-drenante", "Piso drenante",
                 "40", "m2",
                 "SOBREPOSICAO_E6_E_SEM_PRECO_MG: mesmo piso do E6; composição drenante sem preço MG 11/2026",
                 "104427", "PAVIMENTO INTERTRAVADO BLOCO PERMEÁVEL DRENANTE 20X10CM E=6CM (sem preço MG)"),
        _ausente("E2 Flora", "kitnets_12x25", "e2-deck", "Deck",
                 "12", "m2",
                 "SOBREPOSICAO_E6_E_SEM_COMPOSICAO: deck madeira sem composição SINAPI (steel deck é falso amigo)"),
        # E3 Stadium — lote 72x30 (cenário distinto)
        _precificado("E3 Stadium", "lote_72x30", "e3-alambrado", "Alambrado quadras tela",
                     "816", "m2", "102363",
                     "ALAMBRADO QUADRA POLIESPORTIVA TUBOS AÇO GALVANIZADO TELA FIO 12 BWG MALHA 5X5CM (EXCETO MURETA). AF_12/2025",
                     "170.48", "fio 12 BWG = seleção Muse; mureta fora"),
        _precificado("E3 Stadium", "lote_72x30", "e3-marcacao", "Marcação quadras",
                     "288", "m", "102504",
                     "PINTURA DE DEMARCAÇÃO DE QUADRA POLIESPORTIVA TINTA ACRÍLICA E=5CM MANUAL. AF_05/2021",
                     "12.07", "tinta acrílica = seleção Muse"),
        _ausente("E3 Stadium", "lote_72x30", "e3-superficie", "Superfície quadras (piso/areia)",
                 "928", "m2",
                 "ESPECIFICACAO_RT_PENDENTE: superfície ensaio sem especificação/catálogo"),
        _ausente("E3 Stadium", "lote_72x30", "e3-canaleta", "Canaleta perimetral drenagem",
                 "204", "m",
                 "ESPECIFICACAO_RT_PENDENTE: seção/material canaleta não declarados; IDF RT"),
        # E4 Vias — via ensaio 120,8276 m (cenário distinto)
        _precificado("E4 Vias", "via_ensaio", "e4-base", "Base pavimento brita graduada 15cm",
                     "126.869", "m3", "96396",
                     "CONSTRUÇÃO BASE E SUB-BASE PAVIMENTAÇÃO BRITA GRADUADA SIMPLES E=15CM - EXCLUSIVE CARGA E TRANSPORTE. AF_09/2024",
                     "220.66", "espessura 0,15 m da camada base E4; material brita graduada = seleção Muse"),
        _precificado("E4 Vias", "via_ensaio", "e4-sarjeta", "Sarjeta concreto",
                     "241.6552", "m", "94287",
                     "EXECUÇÃO SARJETA CONCRETO USINADO MOLDADA IN LOCO TRECHO RETO 30CM BASE X 10CM ALTURA. AF_01/2024",
                     "34.96", "seção 30x10 trecho reto = seleção Muse; RT confirma geometria"),
        _ausente("E4 Vias", "via_ensaio", "e4-revestimento", "Revestimento pavimento 5cm",
                 "42.2897", "m3",
                 "SEM_COMPOSICAO_COMPATIVEL: revestimento ensaio sem material; recomposição asfáltica de vala é falso amigo"),
        _ausente("E4 Vias", "via_ensaio", "e4-bueiros", "Bueiros drenagem",
                 "5", "un",
                 "ESPECIFICACAO_RT_PENDENTE: diâmetro/material bueiro não declarados"),
        # E5 Naiade — espelho d'água ensaio
        _precificado("E5 Naiade", "lago_ensaio", "e5-geomembrana", "Geomembrana PEAD 1,00mm (insumo)",
                     "72.5", "m2", "44507",
                     "MANTA TERMOPLASTICA PEAD GEOMEMBRANA LISA E=1,00MM (NBR 15352)", "43.77",
                     "só insumo/material; instalação/estrutura borda RT fora; espessura seleção Muse"),
        _precificado("E5 Naiade", "lago_ensaio", "e5-areia-praia", "Areia média praia (insumo jazida)",
                     "2.7", "m3", "370",
                     "AREIA MEDIA - POSTO JAZIDA/FORNECEDOR (SEM TRANSPORTE)", "164.15",
                     "só insumo posto jazida; transporte/espalhamento/contenção fora"),
        _ausente("E5 Naiade", "lago_ensaio", "e5-escavacao-lago", "Escavação lago batimetria",
                 "63.6432", "m3",
                 "SEM_COMPOSICAO_CAMPO_ABERTO: idem E1; composição SICRO/RT pendente"),
        _ausente("E5 Naiade", "lago_ensaio", "e5-bomba-filtro", "Bomba/filtro recirculação 10,6072 m3/h",
                 "1", "un",
                 "SEM_CATALOGO_FONTE_DATA: equipamento sem catálogo fabricante declarado"),
        # E6 Hardscape — kitnets 12x25
        _ausente("E6 Hardscape", "kitnets_12x25", "e6-piso-drenante", "Piso drenante",
                 "40", "m2",
                 "SEM_PRECO_MG: composição drenante 104427 sem preço MG 11/2026; intertravado comum não substitui",
                 "104427", "PAVIMENTO INTERTRAVADO BLOCO PERMEÁVEL DRENANTE 20X10CM E=6CM (sem preço MG)"),
        _ausente("E6 Hardscape", "kitnets_12x25", "e6-deck", "Deck",
                 "24", "m2",
                 "SEM_COMPOSICAO: deck madeira sem composição SINAPI; catálogo RT/usuário"),
        _precificado("E6 Hardscape", "kitnets_12x25", "e6-pergolado", "Pergolado madeira sobre solo",
                     "18", "m2", "103315",
                     "INSTALAÇÃO PERGOLADO MADEIRA MAÇARANDUBA/ANGELIM/EQUIVALENTE FIXADO CONCRETO SOBRE SOLO. AF_11/2021",
                     "420.75", "sobre solo conforme E6; espécie equivalente RT confirma"),
        _precificado("E6 Hardscape", "kitnets_12x25", "e6-bancos", "Bancos mobiliário",
                     "6", "un", "103304",
                     "INSTALAÇÃO BANCO METÁLICO COM ENCOSTO 1,60M TUBO AÇO CARBONO PINTURA ELETROSTÁTICA SOBRE PISO CONCRETO. AF_11/2021",
                     "1256.52", "mobiliário ensaio = banco metálico seleção Muse; RT confirma"),
        # E7 Irrigação — kitnets 12x25
        _precificado("E7 Irrigacao", "kitnets_12x25", "e7-tubo", "Tubo PEAD 20mm rede irrigação (insumo)",
                     "77", "m", "9813",
                     "TUBO PEAD PE-80 DE=20MM X 2,3MM LIGACAO AGUA PREDIAL (NBR 15561)", "8.45",
                     "só insumo; diâmetro 20mm seleção Muse, instalação/conexões fora"),
        _ausente("E7 Irrigacao", "kitnets_12x25", "e7-emissores", "Emissores gotejador/aspersor/microaspersor",
                 "71", "un",
                 "SEM_CANDIDATO_SINAPI: gotejador/aspersor sem registro na base MG; catálogo fabricante"),
        _ausente("E7 Irrigacao", "kitnets_12x25", "e7-valvulas-controlador", "Válvulas zona/controlador/filtro",
                 "5", "un",
                 "SEM_CATALOGO_FONTE_DATA: automação irrigação sem catálogo declarado"),
        _ausente("E7 Irrigacao", "kitnets_12x25", "e7-reservatorio", "Reservatório irrigação 1500L declarado",
                 "1", "un",
                 "ESPECIFICACAO_RT_PENDENTE: material/tipo reservatório não declarados"),
    ]

@dataclass
class OrcamentoE8:
    uf_projeto: str; regime: str; data_base: str
    linhas: list = field(default_factory=list)
    quarentena: list = field(default_factory=list)
    bdi: dict = field(default_factory=dict)
    def subtotal(self):
        return _q(sum((_d(l["subtotal_rs"]) for l in self.linhas if l["subtotal_rs"]), Decimal(0)))
    def total(self):
        s = self.subtotal()
        pct = self.bdi.get("bdi_pct", "")
        return _q(s * (1 + _d(pct) / 100)) if pct else s
    def por_cenario(self):
        out = {}
        for l in self.linhas:
            c = out.setdefault(l["cenario"], {"subtotal_rs": Decimal(0), "precificados": 0, "sem_preco": 0})
            if l["subtotal_rs"]:
                c["subtotal_rs"] += _d(l["subtotal_rs"]); c["precificados"] += 1
            else:
                c["sem_preco"] += 1
        return {k: {"subtotal_rs": str(_q(v["subtotal_rs"])),
                    "precificados": v["precificados"], "sem_preco": v["sem_preco"]}
                for k, v in sorted(out.items())}
    def resumo(self):
        sem = sum(1 for l in self.linhas if not l["subtotal_rs"])
        prec = len(self.linhas) - sem
        return {"uf_projeto": self.uf_projeto, "regime": self.regime,
                "data_base": self.data_base, "linhas": len(self.linhas),
                "precificados": prec, "itens_sem_preco_fora_do_total": sem,
                "quarentena": self.quarentena,
                "subtotal_rs": str(self.subtotal()), "bdi": self.bdi,
                "total_rs": str(self.total()),
                "por_cenario": self.por_cenario(),
                "rotulo_total": (f"TOTAL PARCIAL E8 (soma cenários ensaio E1-E7, não obra única; "
                                 f"{prec} precificados SINAPI {self.uf_projeto}/{self.regime}/{self.data_base}, "
                                 f"{sem} sem preço fora; BDI {'declarado' if self.bdi.get('bdi_pct') else 'ausente'}; "
                                 f"confirmação RT pendente)"),
                "fonte": FONTE, "rotulo": ROTULO,
                "rt": "", "prefeitura": "NÃO APROVADO"}

def validar_bdi_perfil(perfil_bdi):
    """BDI só declarado no perfil: exige pct/declarante/fonte/data."""
    if not perfil_bdi:
        return {"bdi_pct": "", "origem": "ausente_declarado"}
    faltam = [k for k in ("bdi_pct", "declarante", "fonte", "data") if not str(perfil_bdi.get(k, "")).strip()]
    if faltam:
        raise ValueError(f"BDI_DECLARACAO_INCOMPLETA: faltam {faltam}; BDI não entra sem declaração")
    pct = _d(perfil_bdi["bdi_pct"])
    if pct < 0 or pct >= 100:
        raise ValueError("BDI_INVALIDO: percentual fora de [0,100) sem clamp")
    return {"bdi_pct": str(_q(pct)), "origem": "perfil_declarado",
            "declarante": perfil_bdi["declarante"], "fonte": perfil_bdi["fonte"],
            "data": perfil_bdi["data"]}

def orcar_e8(itens, uf_projeto="MG", regime="sem_desoneracao", data_base="2026-11", perfil_bdi=None):
    uf = uf_projeto.strip().upper()
    if uf not in UFS: raise ValueError(f"UF_PROJETO_INVALIDA: {uf_projeto}")
    if not regime or not data_base:
        raise ValueError("REGIME_E_DATA_BASE_OBRIGATORIOS: SINAPI por estado")
    orc = OrcamentoE8(uf, regime, data_base, bdi=validar_bdi_perfil(perfil_bdi))
    for it in itens:
        linha = {"origem": it.origem, "cenario": it.cenario, "guid": it.guid,
                 "item": it.item, "quantidade": it.quantidade, "unidade": it.unidade,
                 "codigo_sinapi": it.codigo_sinapi, "descricao_sinapi": it.descricao_sinapi,
                 "preco_unitario_rs": "", "subtotal_rs": "", "uf": uf,
                 "regime": regime, "data_base": data_base, "fonte_preco": FONTE,
                 "premissa_selecao": it.premissa_selecao, "ausencia": it.ausencia,
                 "estado": "", "rotulo": ROTULO}
        if not it.preco_unitario_rs:
            linha["estado"] = "sem_preco_ausencia_nomeada_fora_do_total"
            orc.linhas.append(linha); continue
        if it.uf_preco.strip().upper() != uf:
            orc.quarentena.append({"guid": it.guid, "motivo":
                f"UF_DIVERGENTE: preço {it.uf_preco or 'sem UF'} != projeto {uf}; recusado, sem conversão"}); continue
        if it.regime_preco != regime:
            orc.quarentena.append({"guid": it.guid, "motivo":
                f"REGIME_DIVERGENTE: {it.regime_preco or 'sem regime'} != {regime}"}); continue
        if it.data_base != data_base:
            orc.quarentena.append({"guid": it.guid, "motivo":
                f"DATA_BASE_DIVERGENTE: {it.data_base or 'sem data'} != {data_base}"}); continue
        if _d(it.quantidade) <= 0:
            orc.quarentena.append({"guid": it.guid, "motivo": "QUANTIDADE_NAO_POSITIVA sem clamp"}); continue
        preco = _d(it.preco_unitario_rs)
        if preco <= 0:
            orc.quarentena.append({"guid": it.guid, "motivo": "PRECO_NAO_POSITIVO sem clamp"}); continue
        linha["preco_unitario_rs"] = str(_q(preco))
        linha["subtotal_rs"] = str(_q(_d(it.quantidade) * preco))
        linha["estado"] = "precificado_sinapi_" + uf.lower()
        orc.linhas.append(linha)
    return orc

def curva_abc(orc):
    prec = sorted((l for l in orc.linhas if l["subtotal_rs"]),
                  key=lambda l: -_d(l["subtotal_rs"]))
    total = orc.subtotal(); acum = Decimal(0); out = []
    for l in prec:
        acum += _d(l["subtotal_rs"])
        pct = (acum / total * 100) if total else Decimal(0)
        classe = "A" if pct <= 80 or not out else ("B" if pct <= 95 else "C")
        out.append({"guid": l["guid"], "item": l["item"], "cenario": l["cenario"],
                    "uf": l["uf"], "subtotal_rs": l["subtotal_rs"],
                    "acumulado_pct": str(_q(pct)), "classe_abc": classe})
    return out

CAB = ["origem", "cenario", "guid", "item", "quantidade", "unidade",
       "codigo_sinapi", "descricao_sinapi", "preco_unitario_rs", "subtotal_rs",
       "uf", "regime", "data_base", "fonte_preco", "premissa_selecao",
       "ausencia", "estado", "decisao_rt", "observacao_rt", "assinatura_rt", "rotulo"]

def exportar(orc, pasta):
    pasta = Path(pasta); pasta.mkdir(parents=True, exist_ok=True)
    linhas = [dict(l, decisao_rt="", observacao_rt="", assinatura_rt="") for l in orc.linhas]
    buf = io.StringIO(); w = csv.DictWriter(buf, fieldnames=CAB, delimiter=";")
    w.writeheader(); w.writerows({k: l.get(k, "") for k in CAB} for l in linhas)
    (pasta / "orcamento-e8.csv").write_text(buf.getvalue(), encoding="utf-8")
    dados = {"resumo": orc.resumo(), "linhas": linhas, "abc": curva_abc(orc)}
    dados["hash"] = _hash(dados)
    (pasta / "orcamento-e8.json").write_text(
        json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        from openpyxl import Workbook
        for nome in ("orcamento-e8.xlsx", "auditoria-rt-e8.xlsx"):
            wb = Workbook(); ws = wb.active; ws.title = "SINAPI " + orc.uf_projeto
            ws.append(CAB)
            for l in linhas: ws.append([l.get(k, "") for k in CAB])
            wb.save(pasta / nome)
    except ImportError:
        pass
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(pasta.iterdir()) if p.is_file()}

def prova(perfil_bdi=None):
    return orcar_e8(itens_e1_e7(), perfil_bdi=perfil_bdi)

if __name__ == "__main__":
    orc = prova()
    print(json.dumps({"resumo": orc.resumo(), "abc": curva_abc(orc)},
                     ensure_ascii=False, indent=2))
    print(exportar(orc, Path(__file__).parent / "exemplos"))
