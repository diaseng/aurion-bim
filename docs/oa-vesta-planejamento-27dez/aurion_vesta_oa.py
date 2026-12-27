"""Vesta OA arquitetonica - item 7 fila OA (27/12/2026).
Ambientes/paredes/esquadrias/areas, luz-ventilacao por premissa
declarada fail-closed. Interface congelada: kernel atras da tela.
Software ferramenta; veredito do RT. Nada inventado sem fonte/data.
"""
from dataclasses import dataclass, field
import hashlib, json

@dataclass
class Esquadria:
    tipo: str; largura: float; altura: float; abre: bool = True
    @property
    def area(self): return round(self.largura * self.altura, 4)

@dataclass
class Ambiente:
    nome: str; largura: float; comprimento: float; pe_direito: float
    esquadrias: list = field(default_factory=list)
    @property
    def area(self): return round(self.largura * self.comprimento, 4)
    @property
    def perimetro(self): return round(2*(self.largura+self.comprimento), 4)
    @property
    def area_abertura(self):
        return round(sum(e.area for e in self.esquadrias if e.abre), 4)

def parede_area_bruta(amb, espessura=0.15):
    return round(amb.perimetro * amb.pe_direito, 4)

def parede_area_liquida(amb):
    return round(parede_area_bruta(amb) - sum(e.area for e in amb.esquadrias), 4)

def luz_ventilacao(amb, razao_premissa=None, fonte=None):
    """Sem razao com fonte/data: recusa nomeada, nunca veredito."""
    if razao_premissa is None or not fonte:
        return {"ambiente": amb.nome, "veredito": None,
                "recusa": "LUZ_VENTILACAO_SEM_PREMISSA_RT",
                "area": amb.area, "abertura": amb.area_abertura}
    exigida = round(amb.area * razao_premissa, 4)
    return {"ambiente": amb.nome, "area": amb.area,
            "abertura": amb.area_abertura, "exigida_premissa": exigida,
            "razao_premissa": razao_premissa, "fonte": fonte,
            "atende_premissa": amb.area_abertura >= exigida,
            "veredito": "premissa declarada - RT confirma"}

def quadro_areas(ambientes):
    total = round(sum(a.area for a in ambientes), 4)
    return {"ambientes": len(ambientes), "area_total": total,
            "por_ambiente": {a.nome: a.area for a in ambientes},
            "paredes_liquidas_m2": round(sum(parede_area_liquida(a) for a in ambientes), 4),
            "esquadrias": sum(len(a.esquadrias) for a in ambientes)}

def guid(nome):
    return hashlib.sha256(("vesta:"+nome).encode()).hexdigest()[:16]

def prova_kitnet():
    # ensaio declarado, nao normativo: 1 unidade kitnet
    ambs = [
        Ambiente("sala-quarto", 3.0, 4.0, 2.7, [Esquadria("janela",1.5,1.2), Esquadria("porta",0.8,2.1)]),
        Ambiente("cozinha", 2.0, 2.5, 2.7, [Esquadria("janela",1.0,1.0), Esquadria("porta",0.7,2.1)]),
        Ambiente("banho", 1.2, 2.0, 2.7, [Esquadria("basculante",0.6,0.6), Esquadria("porta",0.6,2.1)]),
    ]
    q = quadro_areas(ambs)
    lv = [luz_ventilacao(a, 1/6, "premissa ensaio declarada 27/12 - RT confirma razao municipal") for a in ambs]
    return {"ensaio_declarado": True, "quadro": q, "luz_ventilacao": lv,
            "guids": {a.nome: guid(a.nome) for a in ambs},
            "rt": "0/21 selo vazio", "veredito": "anteprojeto - RT assina"}

if __name__ == "__main__":
    print(json.dumps(prova_kitnet(), indent=1, ensure_ascii=False))
