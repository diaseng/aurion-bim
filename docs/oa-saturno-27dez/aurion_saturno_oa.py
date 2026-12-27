"""Aurion Saturno OA orçamentação — item 4 fila OA (27/12/2026).

Fluxo OA (engenharia reversa limpa, sem copiar Visus/OrçaFascio):
quantitativo federado -> composição SINAPI seleção Muse -> orçamento
ABC/BDI declarado -> auditoria RT XLS -> export.

REGRA PERMANENTE DO DONO (27/12/2026 19:45): SINAPI sempre por estado.
Preço sempre da UF do projeto, regime declarado, nunca preço nacional
genérico nem UF trocada. Cada linha do orçamento e da auditoria XLS
carrega UF + regime + data-base; divergência de UF/regime recusa a
linha (quarentena nomeada), nunca converte nem faz média entre UFs.
Preço só da base importada; sem preço = ausência nomeada fora do total.
BDI só declarado. Seleção Muse não é confirmação RT; selo RT vazio.
Interface congelada: módulo atrás da tela.
"""
from __future__ import annotations
import csv, hashlib, io, json
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

CENT = Decimal("0.01")
ROTULO = "seleção Muse por autonomia; selo RT vazio 0/21; veredito do RT"
UFS = set("AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split())

def _d(v): return Decimal(str(v))
def _q(v): return v.quantize(CENT, rounding=ROUND_HALF_UP)

@dataclass
class ItemQuantitativo:
    guid: str; modulo: str; item: str; quantidade: str; unidade: str
    codigo_sinapi: str = ""; descricao_sinapi: str = ""
    preco_unitario_rs: str = ""; uf_preco: str = ""; regime_preco: str = ""
    data_base: str = ""; fonte_preco: str = ""

@dataclass
class Orcamento:
    uf_projeto: str; regime: str; data_base: str
    linhas: list = field(default_factory=list)
    quarentena: list = field(default_factory=list)
    bdi_percentual_declarado: str = ""
    def subtotal(self):
        return _q(sum((_d(l["subtotal_rs"]) for l in self.linhas if l["subtotal_rs"]), Decimal(0)))
    def total(self):
        s = self.subtotal()
        if not self.bdi_percentual_declarado: return s
        return _q(s * (1 + _d(self.bdi_percentual_declarado) / 100))
    def resumo(self):
        sem = sum(1 for l in self.linhas if not l["subtotal_rs"])
        return {"uf_projeto": self.uf_projeto, "regime": self.regime,
                "data_base": self.data_base, "linhas": len(self.linhas),
                "quarentena": self.quarentena, "itens_sem_preco": sem,
                "subtotal_rs": str(self.subtotal()),
                "bdi_percentual_declarado": self.bdi_percentual_declarado,
                "total_rs": str(self.total()),
                "rotulo_total": ("TOTAL PARCIAL (ensaio; %d sem preço fora; "
                    "BDI %s; confirmação RT pendente; SINAPI %s/%s/%s)" % (
                    sem, "declarado" if self.bdi_percentual_declarado else "ausente",
                    self.uf_projeto, self.regime, self.data_base)),
                "rotulo": ROTULO}

def orcar(itens, uf_projeto, regime, data_base, bdi_percentual_declarado=""):
    uf = uf_projeto.strip().upper()
    if uf not in UFS: raise ValueError(f"UF_PROJETO_INVALIDA: {uf_projeto}")
    if not regime or not data_base:
        raise ValueError("REGIME_E_DATA_BASE_OBRIGATORIOS: SINAPI por estado exige regime e data-base declarados")
    orc = Orcamento(uf, regime, data_base, bdi_percentual_declarado=bdi_percentual_declarado)
    for it in itens:
        linha = {"guid": it.guid, "modulo": it.modulo, "item": it.item,
                 "quantidade": it.quantidade, "unidade": it.unidade,
                 "codigo_sinapi": it.codigo_sinapi,
                 "descricao_sinapi": it.descricao_sinapi,
                 "preco_unitario_rs": "", "subtotal_rs": "",
                 "uf": uf, "regime": regime, "data_base": data_base,
                 "fonte_preco": it.fonte_preco, "estado": "", "rotulo": ROTULO}
        if not it.preco_unitario_rs:
            linha["estado"] = "sem_preco_ausencia_nomeada_fora_do_total"
            orc.linhas.append(linha); continue
        # Regra SINAPI por estado: UF/regime/data-base da linha = projeto.
        if it.uf_preco.strip().upper() != uf:
            orc.quarentena.append({"guid": it.guid, "motivo":
                f"UF_DIVERGENTE: preço {it.uf_preco or 'sem UF'} != projeto {uf}; recusado, sem conversão"})
            continue
        if it.regime_preco != regime:
            orc.quarentena.append({"guid": it.guid, "motivo":
                f"REGIME_DIVERGENTE: {it.regime_preco or 'sem regime'} != {regime}"})
            continue
        if it.data_base != data_base:
            orc.quarentena.append({"guid": it.guid, "motivo":
                f"DATA_BASE_DIVERGENTE: {it.data_base or 'sem data'} != {data_base}"})
            continue
        preco = _d(it.preco_unitario_rs)
        if preco <= 0:
            orc.quarentena.append({"guid": it.guid, "motivo": "PRECO_NAO_POSITIVO sem clamp"})
            continue
        linha["preco_unitario_rs"] = str(_q(preco))
        linha["subtotal_rs"] = str(_q(_d(it.quantidade) * preco))
        linha["estado"] = "precificado_sinapi_" + uf.lower()
        orc.linhas.append(linha)
    return orc

def curva_abc(orc):
    """ABC sobre linhas precificadas: A até 80%, B até 95%, C resto."""
    prec = sorted((l for l in orc.linhas if l["subtotal_rs"]),
                  key=lambda l: -_d(l["subtotal_rs"]))
    total = orc.subtotal(); acum = Decimal(0); out = []
    for l in prec:
        acum += _d(l["subtotal_rs"])
        pct = (acum / total * 100) if total else Decimal(0)
        classe = "A" if pct <= 80 or len(out) == 0 else ("B" if pct <= 95 else "C")
        out.append({"guid": l["guid"], "item": l["item"], "uf": l["uf"],
                    "subtotal_rs": l["subtotal_rs"],
                    "acumulado_pct": str(_q(pct)), "classe_abc": classe})
    return out

CAB = ["guid","modulo","item","quantidade","unidade","codigo_sinapi",
       "descricao_sinapi","preco_unitario_rs","subtotal_rs","uf","regime",
       "data_base","fonte_preco","estado","decisao_rt","observacao_rt",
       "assinatura_rt","rotulo"]

def exportar(orc, pasta):
    pasta = Path(pasta); pasta.mkdir(parents=True, exist_ok=True)
    linhas = [dict(l, decisao_rt="", observacao_rt="", assinatura_rt="")
              for l in orc.linhas]
    buf = io.StringIO(); w = csv.DictWriter(buf, fieldnames=CAB, delimiter=";")
    w.writeheader(); w.writerows({k: l.get(k, "") for k in CAB} for l in linhas)
    (pasta / "orcamento-saturno.csv").write_text(buf.getvalue(), encoding="utf-8")
    dados = {"resumo": orc.resumo(), "linhas": linhas, "abc": curva_abc(orc)}
    (pasta / "orcamento-saturno.json").write_text(
        json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
    hashes = {}
    try:
        from openpyxl import Workbook
        for nome, rows in (("orcamento-saturno.xlsx", linhas),
                           ("auditoria-rt-saturno.xlsx", linhas)):
            wb = Workbook(); ws = wb.active
            ws.title = "SINAPI " + orc.uf_projeto
            ws.append(CAB)
            for l in rows: ws.append([l.get(k, "") for k in CAB])
            wb.save(pasta / nome)
    except ImportError:
        pass
    for p in sorted(pasta.iterdir()):
        if p.is_file():
            hashes[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
    return hashes

def prova_kitnets():
    """Prova com preço real importado MG 11/2026 (103324 R$96,54/m²);
    parede dividida por pavimento reconcilia R$9.484,09 lançado."""
    fonte = "SINAPI CAIXA/IBGE 11/2026 MG sem_desoneracao, levantamento Aurion"
    desc = ("ALVENARIA DE VEDAÇÃO DE BLOCOS CERÂMICOS FURADOS NA VERTICAL "
            "DE 14X19X39 CM (ESPESSURA 14 CM). AF_08/2026")
    itens = [
        ItemQuantitativo("parede-terreo", "Vesta", "Parede vedação 14 cm térreo",
            "60.00", "m2", "103324", desc, "96.54", "MG", "sem_desoneracao", "2026-11", fonte),
        ItemQuantitativo("parede-superior", "Vesta", "Parede vedação 14 cm superior",
            "38.24", "m2", "103324", desc, "96.54", "MG", "sem_desoneracao", "2026-11", fonte),
        ItemQuantitativo("canaleta", "Vesta", "Canaleta verga/contraverga",
            "4.40", "m"),
        ItemQuantitativo("parede-uf-errada", "Vesta", "Parede preço SP (recusa)",
            "10", "m2", "103324", desc, "96.54", "SP", "sem_desoneracao", "2026-11", fonte),
    ]
    return orcar(itens, "MG", "sem_desoneracao", "2026-11")

if __name__ == "__main__":
    orc = prova_kitnets()
    print(json.dumps({"resumo": orc.resumo(), "abc": curva_abc(orc)},
                     ensure_ascii=False, indent=2))
    print(exportar(orc, Path(__file__).parent / "exemplos"))
