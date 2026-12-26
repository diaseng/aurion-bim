#!/usr/bin/env python3
"""Modelo federado de um GUID so (rodada 20): terreno (Topos),
arquitetura, cozinha/marcenaria e familias escrevem no mesmo
modelo. Parede ancorada em niveis: a altura deriva dos niveis e
mudar o nivel propaga para parede, movel hospedado e quantidade.
Editar a largura de um modulo de cozinha muda pecas e plano de
corte com o mesmo GUID da instancia. Nada de espelho por modulo.

Lavras na regua da casa antes de programa: envelope, vagas,
luz/ventilacao e incendio antes de unidade/renda; certidao e
campo do RT. Preco so com fonte e data.
"""
from __future__ import annotations
import hashlib
import json
from comum import N, SELO, _aus, _r, guid
import cozinha
import familias

MOD = "federado_um_guid"

class ModeloFederado:
    def __init__(self, nome_projeto):
        self.nome = nome_projeto
        self.guid = guid(nome_projeto)
        self.niveis = {}      # nome -> cota m
        self.paredes = {}     # guid -> parede ancorada
        self.instancias = {}  # guid -> familia/modulo
        self.terreno = None

    def definir_nivel(self, nome, cota_m):
        self.niveis[nome] = cota_m
        return {"nivel": nome, "cota_m": cota_m, "selo": SELO}

    def parede_ancorada(self, nome, comprimento_m, nivel_base,
                        nivel_topo, espessura_m_rt=None):
        """Altura nao e digitada: deriva dos niveis ancorados."""
        for n in (nivel_base, nivel_topo):
            if n not in self.niveis:
                raise ValueError(f"nivel nao definido: {n}")
        altura = self.niveis[nivel_topo] - self.niveis[nivel_base]
        parede = {"nome": nome, "guid": guid(nome),
                  "comprimento_m": comprimento_m,
                  "nivel_base": nivel_base, "nivel_topo": nivel_topo,
                  "altura_m": round(altura, 3),
                  "area_m2": round(comprimento_m * altura, 3),
                  "espessura_m": espessura_m_rt,
                  "espessura_ausente": espessura_m_rt is None,
                  "selo": SELO}
        self.paredes[parede["guid"]] = parede
        return parede

    def mover_nivel(self, nome, nova_cota_m):
        """Mudar um nivel propaga: parede ancorada recalcula altura
        e area com o mesmo GUID, sem reeditar a parede."""
        if nome not in self.niveis:
            raise ValueError(f"nivel nao definido: {nome}")
        self.niveis[nome] = nova_cota_m
        afetadas = []
        for parede in self.paredes.values():
            if nome in (parede["nivel_base"], parede["nivel_topo"]):
                altura = (self.niveis[parede["nivel_topo"]]
                          - self.niveis[parede["nivel_base"]])
                parede["altura_m"] = round(altura, 3)
                parede["area_m2"] = round(parede["comprimento_m"] * altura, 3)
                afetadas.append(parede["guid"])
        return {"nivel": nome, "cota_m": nova_cota_m,
                "paredes_atualizadas": afetadas, "selo": SELO}

    def inserir_familia(self, nome_tipo, nome_instancia, parametros=None,
                        dados=None, nivel=None, hospedeiro_guid=None):
        inst = familias.instanciar(nome_tipo, nome_instancia, parametros,
                                   dados, nivel, hospedeiro_guid)
        self.instancias[inst["guid"]] = inst
        return inst

    def inserir_modulo_cozinha(self, tipo, nome_instancia, largura_mm,
                               parede_guid=None):
        """Modulo de cozinha hospedado na parede: pecas e corte
        derivam da largura; editar a largura mantem o GUID."""
        mod = cozinha.modulo_ajustavel(tipo, largura_mm=largura_mm)
        pecas = cozinha.pecas_modulo_mm(
            largura_mm, mod["detalhes"]["altura_mm"],
            mod["detalhes"]["profundidade_mm"])
        inst = {"nome": nome_instancia, "tipo": tipo,
                "guid": guid(nome_instancia), "largura_mm": largura_mm,
                "hospedeiro_guid": parede_guid,
                "estado": mod["estado"],
                "area_chapa_m2": pecas["valor"],
                "pecas": pecas["detalhes"]["pecas"],
                "triangulos_modelo_leve": mod["detalhes"]["triangulos_modelo_leve"],
                "triangulos_render": mod["detalhes"]["triangulos_render"],
                "selo": SELO}
        self.instancias[inst["guid"]] = inst
        return inst

    def editar_largura_cozinha(self, instancia_guid, nova_largura_mm):
        inst = self.instancias[instancia_guid]
        nova = self.inserir_modulo_cozinha(
            inst["tipo"], inst["nome"], nova_largura_mm,
            inst["hospedeiro_guid"])
        assert nova["guid"] == instancia_guid
        return nova

    def plano_corte_do_modelo(self, **kw):
        pecas = [p for i in self.instancias.values()
                 for p in i.get("pecas", [])]
        return cozinha.plano_corte(pecas, **kw)

    def manifesto(self):
        corpo = {"projeto": self.nome, "guid": self.guid,
                 "niveis": self.niveis,
                 "paredes": sorted(self.paredes),
                 "instancias": sorted(self.instancias),
                 "selo": SELO}
        corpo["hash"] = hashlib.sha256(
            json.dumps(corpo, sort_keys=True).encode()).hexdigest()
        return corpo

def lavras_regua(uso, frente_m, profundidade_m, certidao_rt=None):
    """Regua de Lavras antes do programa: 10x20 so unifamiliar/
    popular; multifamiliar/misto/economico local pede 300 m2/12 m.
    Sem certidao do RT, o enquadramento fica declarado ausente."""
    area = frente_m * profundidade_m
    if uso in ("unifamiliar", "residencial_popular"):
        minimo_area, minima_frente = 200, 10
    elif uso in ("multifamiliar", "misto", "economico_local"):
        minimo_area, minima_frente = 300, 12
    else:
        return _aus(MOD, "lavras_regua", N["lavras"],
                    f"enquadramento do uso {uso} na lei (RT)", "m2",
                    valor=area)
    cabe = area >= minimo_area and frente_m >= minima_frente
    det = {"uso": uso, "area_lote_m2": area, "frente_m": frente_m,
           "minimo_area_m2": minimo_area, "minima_frente_m": minima_frente,
           "certidao": certidao_rt or "ausencia_declarada"}
    if not certidao_rt:
        return _aus(MOD, "lavras_regua", N["lavras"],
                    "certidao de zoneamento (RT/prefeitura)", "m2",
                    valor=area, detalhes={**det, "cabe_na_regua": cabe})
    return _r(MOD, "lavras_regua", N["lavras"],
              ["ideia dimensionada dentro da lei; envelope, vagas, "
               "luz/ventilacao e incendio antes de unidade/renda"],
              area, "m2 de lote", limite=minimo_area,
              estado="dentro_do_limite_rt" if cabe else "abaixo_do_minimo_rt",
              limite_fonte="LC 156/2008 Anexo III (redacao LC 377/2018)",
              detalhes=det)
