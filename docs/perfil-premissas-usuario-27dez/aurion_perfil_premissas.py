"""Aurion perfil de premissas do escritório/usuário (27/12/2026).

Ordem do dono 19:47-19:48: RT do escritório pré-preenchido ENTRA no
pacote early adopter; "inclusive BDI e outras questões dependentes do
projetista ou usuário". Tudo que depende de projetista/usuário/RT pode
vir pré-preenchido AUTORIZADO no onboarding; software calcula, RT
concorda e assina (assinatura/ART-RRT sempre ato do RT, campos vazios).

Regras: cada campo carrega quem declarou + fonte + data; ausência =
ausência declarada (nunca inventar, nunca default silencioso); BDI só
entra no orçamento Saturno quando declarado (direto ou por componentes
completos); SINAPI sempre por estado (UF/regime/data-base do perfil só
valem declarados e conferem com o projeto); revogação a qualquer tempo
volta campo a vazio; trilha/hash de cada declaração e de cada uso.
Interface congelada: módulo atrás da tela.
"""
from __future__ import annotations
import hashlib, json, sys
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "oa-saturno-27dez"))
from aurion_saturno_oa import orcar, prova_kitnets  # noqa: E402

CENT = Decimal("0.01")
def _d(v): return Decimal(str(v))
def _q(v): return v.quantize(CENT, rounding=ROUND_HALF_UP)
def _hash(obj): return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

# Inventário: campo -> quem declara (papel). Ausência sempre declarada.
CAMPOS = {
 # RT / escritório
 "rt_nome": "RT", "rt_titulo": "RT", "rt_registro_crea_cau_uf": "RT",
 "rt_disciplinas": "RT", "rt_email": "RT", "rt_validade_registro": "escritório",
 "escritorio_razao_social": "escritório", "escritorio_logo_hash": "escritório",
 "selo_padrao": "escritório", "padrao_prancha": "escritório",
 # Orçamento / comercial
 "bdi_direto_pct": "projetista/usuário",
 "bdi_ac_pct": "projetista/usuário", "bdi_sg_pct": "projetista/usuário",
 "bdi_r_pct": "projetista/usuário", "bdi_df_pct": "projetista/usuário",
 "bdi_l_pct": "projetista/usuário", "bdi_i_pct": "projetista/usuário",
 "encargos_sociais_pct": "projetista/usuário",
 "sinapi_uf": "projetista/usuário", "sinapi_regime": "projetista/usuário",
 "sinapi_data_base": "projetista/usuário",
 "margem_pct": "escritório", "prazo_padrao_dias": "escritório",
 "condicoes_comerciais": "escritório", "validade_proposta_dias": "escritório",
 # Premissas técnicas por disciplina (coeficientes do RT/projetista)
 "premissa_estrutural": "RT", "premissa_eletrica": "RT",
 "premissa_hidraulica": "RT", "premissa_mep_incendio": "RT",
 "premissa_fundacao_sondagem": "RT", "biblioteca_familias": "escritório",
}
BDI_COMPONENTES = ["bdi_ac_pct", "bdi_sg_pct", "bdi_r_pct",
                   "bdi_df_pct", "bdi_l_pct", "bdi_i_pct"]

@dataclass
class Declaracao:
    campo: str; valor: str; declarante: str; papel: str
    fonte: str; data: str; revogada: bool = False
    def registro(self):
        r = {"campo": self.campo, "valor": self.valor,
             "declarante": self.declarante, "papel": self.papel,
             "fonte": self.fonte, "data": self.data, "revogada": self.revogada}
        r["hash"] = _hash(r); return r

@dataclass
class PerfilPremissas:
    escritorio: str
    declaracoes: dict = field(default_factory=dict)
    trilha: list = field(default_factory=list)

    def declarar(self, campo, valor, declarante, fonte, data):
        if campo not in CAMPOS:
            raise ValueError(f"CAMPO_DESCONHECIDO: {campo}")
        if not str(valor).strip() or not declarante or not fonte or not data:
            raise ValueError(f"DECLARACAO_INCOMPLETA: {campo} exige valor/declarante/fonte/data; sem inventar")
        d = Declaracao(campo, str(valor), declarante, CAMPOS[campo], fonte, data)
        self.declaracoes[campo] = d
        self.trilha.append({"acao": "declarar", **d.registro()})
        return d.registro()

    def revogar(self, campo, declarante, data):
        d = self.declaracoes.get(campo)
        if not d or d.revogada:
            raise ValueError(f"REVOGACAO_SEM_DECLARACAO_ATIVA: {campo}")
        d.revogada = True
        self.trilha.append({"acao": "revogar", "campo": campo,
                            "declarante": declarante, "data": data,
                            "hash": _hash({"campo": campo, "data": data})})

    def valor(self, campo):
        d = self.declaracoes.get(campo)
        return d.valor if d and not d.revogada else ""

    def ausencias(self):
        return [c for c in CAMPOS if not self.valor(c)]

    def bdi(self):
        """BDI só declarado: direto, ou componentes completos pela fórmula
        usual (1+AC+SG+R)(1+DF)(1+L)/(1-I)-1. Componente faltando =
        ausência nomeada, BDI não entra. Nunca default."""
        direto = self.valor("bdi_direto_pct")
        if direto:
            return {"bdi_pct": str(_q(_d(direto))), "origem": "declarado_direto"}
        faltam = [c for c in BDI_COMPONENTES if not self.valor(c)]
        if faltam:
            return {"bdi_pct": "", "origem": "ausente_declarado",
                    "componentes_faltantes": faltam}
        ac, sg, r, df, l, i = (_d(self.valor(c)) / 100 for c in BDI_COMPONENTES)
        if i >= 1: raise ValueError("BDI_I_INVALIDO: impostos >=100% sem clamp")
        bdi = ((1 + ac + sg + r) * (1 + df) * (1 + l) / (1 - i) - 1) * 100
        return {"bdi_pct": str(_q(bdi)), "origem": "componentes_declarados",
                "formula": "(1+AC+SG+R)(1+DF)(1+L)/(1-I)-1"}

    def selo(self):
        """Selo pré-preenchido autorizado; assinatura/ART sempre vazias."""
        return {"rt_nome": self.valor("rt_nome"),
                "rt_titulo": self.valor("rt_titulo"),
                "rt_registro": self.valor("rt_registro_crea_cau_uf"),
                "escritorio": self.valor("escritorio_razao_social"),
                "assinatura_rt": "", "art_rrt": "",
                "marca": "anteprojeto — sem assinatura" if not self.valor("rt_nome")
                         else "selo RT do escritório autorizado; assinatura/ART ato do RT"}

    def orcar_com_perfil(self, itens, uf_projeto, regime, data_base):
        """Saturno com BDI do perfil só quando declarado; UF/regime/
        data-base do perfil, se declarados, conferem com o projeto
        (SINAPI por estado: divergência recusa, sem conversão)."""
        for campo, esperado in (("sinapi_uf", uf_projeto),
                                ("sinapi_regime", regime),
                                ("sinapi_data_base", data_base)):
            v = self.valor(campo)
            if v and v.strip().upper() != esperado.strip().upper():
                raise ValueError(f"PERFIL_DIVERGENTE_{campo}: perfil {v} != projeto {esperado}; recusado")
        b = self.bdi()
        orc = orcar(itens, uf_projeto, regime, data_base,
                    bdi_percentual_declarado=b["bdi_pct"])
        self.trilha.append({"acao": "uso_orcamento", "bdi": b,
                            "uf": uf_projeto, "hash": _hash(orc.resumo())})
        return orc, b

    def resumo(self):
        return {"escritorio": self.escritorio,
                "declarados": sorted(c for c in CAMPOS if self.valor(c)),
                "ausencias_declaradas": self.ausencias(),
                "bdi": self.bdi(), "selo": self.selo(),
                "trilha_hash": _hash(self.trilha), "usos": len(self.trilha)}

def prova():
    """Ensaio declarado: perfil fictício de exemplo, BDI por componentes
    declarados entra; sem BDI, orçamento sai sem BDI (ausência)."""
    base = prova_kitnets()  # parede MG R$9.484,09 sem BDI
    p = PerfilPremissas("Escritório Exemplo (ensaio fictício declarado)")
    for campo, valor in (("rt_nome", "RT Exemplo"), ("rt_titulo", "Eng. Civil"),
                         ("rt_registro_crea_cau_uf", "CREA-MG 000000 (fictício)"),
                         ("sinapi_uf", "MG"), ("sinapi_regime", "sem_desoneracao"),
                         ("sinapi_data_base", "2026-11"),
                         ("bdi_ac_pct", "4"), ("bdi_sg_pct", "0.8"),
                         ("bdi_r_pct", "1.27"), ("bdi_df_pct", "1.23"),
                         ("bdi_l_pct", "7.4"), ("bdi_i_pct", "8.65")):
        p.declarar(campo, valor, "usuário ensaio", "declaração ensaio 27/12/2026", "2026-12-27")
    itens = []
    from aurion_saturno_oa import ItemQuantitativo
    fonte = "SINAPI CAIXA/IBGE 11/2026 MG sem_desoneracao, levantamento Aurion"
    itens.append(ItemQuantitativo("parede", "Vesta", "Parede vedação 14 cm",
        "98.24", "m2", "103324", "", "96.54", "MG", "sem_desoneracao", "2026-11", fonte))
    orc, b = p.orcar_com_perfil(itens, "MG", "sem_desoneracao", "2026-11")
    return {"sem_bdi_total_rs": str(base.total()), "bdi": b,
            "com_bdi_resumo": orc.resumo(), "perfil": p.resumo()}

if __name__ == "__main__":
    print(json.dumps(prova(), ensure_ascii=False, indent=2))
