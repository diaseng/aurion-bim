"""Automação de painelização a partir da arquitetura — Aurion.

Inspiração Strucsoft Metal/MWF e Be.Smart Metal (ex-AGACAD), plugins de
painelização LSF sobre modelo arquitetônico, em engenharia reversa limpa:
fluxo público arquitetura -> paredes -> painéis/montantes -> lista/saída
estudado, nada copiado de tela/texto/dataset/biblioteca/formato proprietário
(nem dependência de Revit). Entrada genérica própria: JSON de arquitetura
ou subconjunto IFC STEP (IfcWall/IfcOpeningElement com dimensões declaradas
em propriedades simples). Saída genérica própria JSON/CSV de painéis e peças.
Normas citadas: NBR 16970:2022 (LSF), NBR 14762, NBR 6355, SiNAT 003 —
citação + premissa RT fonte/data; nenhuma tabela paga transcrita.
Preço fora do módulo: SINAPI sempre por estado no Saturno, BDI do perfil
declarado, auditoria RT. RT vazio, prefeitura NÃO APROVADO.
Interface congelada: cobertura atrás da tela.
"""
import csv, hashlib, io, json, math, re

def _premissa(p, nome):
    if not p or not p.get("fonte") or not p.get("data"):
        raise ValueError(f"PREMISSA_SEM_FONTE_DATA:{nome}")
    return p

def _guid(*partes):
    return hashlib.sha256("|".join(str(p) for p in partes).encode()).hexdigest()[:22]

# ---------- entrada genérica: arquitetura JSON ----------
def validar_arquitetura(arq):
    paredes = arq.get("paredes") or []
    if not paredes:
        raise ValueError("ARQUITETURA_SEM_PAREDES")
    vistos = set()
    for p in paredes:
        if not p.get("id") or p["id"] in vistos:
            raise ValueError("PAREDE_ID_AUSENTE_OU_DUPLICADO")
        vistos.add(p["id"])
        if p.get("comprimento_m", 0) <= 0 or p.get("altura_m", 0) <= 0:
            raise ValueError(f"PAREDE_DIMENSAO_INVALIDA:{p['id']}")
        for a in p.get("aberturas", []):
            if a["x_m"] < 0 or a["largura_m"] <= 0 or a["altura_m"] <= 0 \
               or a["x_m"] + a["largura_m"] > p["comprimento_m"] + 1e-9 \
               or a.get("peitoril_m", 0) + a["altura_m"] > p["altura_m"] + 1e-9:
                raise ValueError(f"ABERTURA_FORA_PAREDE:{p['id']}")
    return paredes

# ---------- entrada genérica: subconjunto IFC STEP ----------
_RE_ENT = re.compile(r"#(\d+)\s*=\s*(IFCWALL|IFCOPENINGELEMENT)\s*\('([^']*)'[^;]*?;", re.I | re.S)
_RE_DIM = re.compile(r"(Length|Height|Width)\s*[:=]\s*([0-9]+(?:\.[0-9]+)?)", re.I)

def importar_ifc(texto):
    """Subconjunto declarado: entidades IfcWall/IfcOpeningElement cuja
    descrição carrega Length/Height (m). Sem dimensão = quarentena nomeada,
    nunca inventada. Abertura liga à parede por 'Wall:<id>' na descrição."""
    paredes, quarentena = [], []
    for m_ent in _RE_ENT.finditer(texto or ""):
        _num, tipo, gid = m_ent.groups()
        trecho = m_ent.group(0)
        dims = {k.lower(): float(v) for k, v in _RE_DIM.findall(trecho)}
        if tipo.upper() == "IFCWALL":
            if "length" not in dims or "height" not in dims:
                quarentena.append({"guid": gid, "motivo": "IFC_PAREDE_SEM_DIMENSAO_DECLARADA"})
                continue
            paredes.append({"id": gid, "comprimento_m": dims["length"],
                            "altura_m": dims["height"], "aberturas": []})
        else:
            m = re.search(r"Wall:([\w\-]+)", trecho)
            alvo = next((p for p in paredes if p["id"] == (m.group(1) if m else "")), None)
            if alvo is None or "width" not in dims or "height" not in dims:
                quarentena.append({"guid": gid, "motivo": "IFC_ABERTURA_SEM_PAREDE_OU_DIMENSAO"})
                continue
            alvo["aberturas"].append({"x_m": dims.get("length", 0.0),
                                      "largura_m": dims["width"],
                                      "altura_m": dims["height"], "peitoril_m": 0.0})
    if not paredes:
        raise ValueError("IFC_SEM_PAREDE_VALIDA")
    return {"paredes": paredes, "quarentena": quarentena, "fonte": "ifc_subconjunto_declarado"}

# ---------- automação: parede -> painéis ----------
def _posicoes(comprimento, esp):
    if esp <= 0 or esp > 1.2:
        raise ValueError("ESPACAMENTO_FORA_FAIXA_DECLARADA")
    n = math.floor(comprimento / esp + 1e-9)
    xs = [round(i * esp, 4) for i in range(n + 1)]
    if xs[-1] < comprimento - 1e-9:
        xs.append(round(comprimento, 4))
    return xs

def painelizar(arq, premissas):
    """premissas fonte/data: espacamento_montante, comprimento_max_painel,
    perfil (nome, kg_m), chapa (largura_m, comprimento_m)."""
    for k in ("espacamento_montante", "comprimento_max_painel", "perfil", "chapa"):
        _premissa(premissas.get(k), k)
    paredes = validar_arquitetura(arq)
    esp = premissas["espacamento_montante"]["valor_m"]
    maxp = premissas["comprimento_max_painel"]["valor_m"]
    if maxp <= 0:
        raise ValueError("PAINEL_MAX_INVALIDO")
    perfil = premissas["perfil"]["nome"]; kg_m = premissas["perfil"]["kg_m"]
    paineis, pecas = [], []
    for p in paredes:
        L, H = p["comprimento_m"], p["altura_m"]
        n = math.ceil(L / maxp - 1e-9)
        comp = L / n
        for i in range(n):
            x0 = round(i * comp, 4)
            pid = f"{p['id']}-P{i+1:02d}"
            aberturas = [a for a in p.get("aberturas", [])
                         if a["x_m"] + a["largura_m"] > x0 and a["x_m"] < x0 + comp]
            # abertura cruzando junta de painel: nomeada, nunca movida
            cruzam = [a for a in aberturas
                      if a["x_m"] < x0 - 1e-9 or a["x_m"] + a["largura_m"] > x0 + comp + 1e-9]
            xs = _posicoes(round(comp, 4), esp)
            montantes = []
            for x in xs:
                dentro = [a for a in aberturas
                          if x0 + x > a["x_m"] + 1e-9 and x0 + x < a["x_m"] + a["largura_m"] - 1e-9]
                if dentro:  # montante interrompido vira verga/peitoril (cripple)
                    a = dentro[0]
                    montantes.append({"tipo": "montante_curto_sobre_verga",
                                      "x_m": round(x0 + x, 4),
                                      "comprimento_m": round(H - a.get("peitoril_m", 0) - a["altura_m"], 4)})
                    if a.get("peitoril_m", 0) > 0:
                        montantes.append({"tipo": "montante_curto_sob_peitoril",
                                          "x_m": round(x0 + x, 4),
                                          "comprimento_m": round(a["peitoril_m"], 4)})
                else:
                    montantes.append({"tipo": "montante", "x_m": round(x0 + x, 4),
                                      "comprimento_m": H})
            painel_pecas = list(montantes)
            painel_pecas.append({"tipo": "guia_inferior", "comprimento_m": round(comp, 4)})
            painel_pecas.append({"tipo": "guia_superior", "comprimento_m": round(comp, 4)})
            for a in aberturas:
                painel_pecas.append({"tipo": "verga", "comprimento_m": a["largura_m"]})
                if a.get("peitoril_m", 0) > 0:
                    painel_pecas.append({"tipo": "peitoril", "comprimento_m": a["largura_m"]})
                for lado in ("ombreira_esq", "ombreira_dir"):
                    painel_pecas.append({"tipo": lado, "comprimento_m": a["altura_m"]})
            area_liq = comp * H - sum(
                max(0.0, min(a["x_m"] + a["largura_m"], x0 + comp) - max(a["x_m"], x0))
                * a["altura_m"] for a in aberturas)
            chapa = premissas["chapa"]
            n_chapas = math.ceil(area_liq / (chapa["largura_m"] * chapa["comprimento_m"]))
            for pc in painel_pecas:
                pc.update({"painel": pid, "parede": p["id"], "perfil": perfil,
                           "guid": _guid(pid, pc["tipo"], pc.get("x_m", ""), pc["comprimento_m"])})
                pecas.append(pc)
            paineis.append({"id": pid, "parede": p["id"], "x0_m": x0,
                            "comprimento_m": round(comp, 4), "altura_m": H,
                            "n_pecas": len(painel_pecas), "area_liquida_m2": round(area_liq, 4),
                            "chapas": n_chapas,
                            "aberturas_cruzam_junta": len(cruzam),
                            "guid": _guid(pid, comp, H)})
    linear = round(sum(pc["comprimento_m"] for pc in pecas), 4)
    resumo = {"n_paredes": len(paredes), "n_paineis": len(paineis),
              "n_pecas": len(pecas), "linear_m": linear,
              "massa_kg": round(linear * kg_m, 3),
              "chapas": sum(pn["chapas"] for pn in paineis),
              "area_liquida_m2": round(sum(pn["area_liquida_m2"] for pn in paineis), 4),
              "aberturas_cruzam_junta": sum(pn["aberturas_cruzam_junta"] for pn in paineis),
              "perfil": perfil, "rt": "", "prefeitura": "NÃO APROVADO",
              "preco": "fora_do_modulo_sinapi_por_estado"}
    resumo["hash"] = hashlib.sha256(json.dumps(
        {"paineis": paineis, "pecas": pecas}, sort_keys=True).encode()).hexdigest()
    return {"paineis": paineis, "pecas": pecas, "resumo": resumo}

def saida_generica_csv(resultado):
    buf = io.StringIO(); w = csv.writer(buf)
    w.writerow(["painel", "parede", "tipo", "x_m", "comprimento_m", "perfil", "guid"])
    for pc in resultado["pecas"]:
        w.writerow([pc["painel"], pc["parede"], pc["tipo"], pc.get("x_m", ""),
                    pc["comprimento_m"], pc["perfil"], pc["guid"]])
    return buf.getvalue()

PREMISSAS_ENSAIO = {
    "espacamento_montante": {"valor_m": 0.40, "fonte": "ensaio declarado", "data": "2026-12-27"},
    "comprimento_max_painel": {"valor_m": 3.0, "fonte": "ensaio declarado", "data": "2026-12-27"},
    "perfil": {"nome": "Ue 90x40 ensaio", "kg_m": 1.85, "fonte": "ensaio declarado", "data": "2026-12-27"},
    "chapa": {"largura_m": 1.2, "comprimento_m": 2.4, "fonte": "ensaio declarado", "data": "2026-12-27"},
}
ARQ_ENSAIO = {"paredes": [
    {"id": "PAR-EXT-01", "comprimento_m": 8.0, "altura_m": 2.8,
     "aberturas": [{"x_m": 1.2, "largura_m": 1.2, "altura_m": 1.2, "peitoril_m": 1.0},
                   {"x_m": 5.6, "largura_m": 0.9, "altura_m": 2.1, "peitoril_m": 0.0}]},
    {"id": "PAR-INT-01", "comprimento_m": 5.0, "altura_m": 2.8, "aberturas": []},
]}
IFC_ENSAIO = """ISO-10303-21;
#10=IFCWALL('WALL-01',$,'Parede Length:6.0 Height:2.8',$);
#11=IFCWALL('WALL-02',$,'Parede sem dimensao',$);
#12=IFCOPENINGELEMENT('OPEN-01',$,'Wall:WALL-01 Width:1.0 Height:1.2 Length:2.0',$);
END-ISO-10303-21;"""

if __name__ == "__main__":
    r = painelizar(ARQ_ENSAIO, PREMISSAS_ENSAIO)
    print(json.dumps(r["resumo"], ensure_ascii=False, indent=1))
    ri = painelizar(importar_ifc(IFC_ENSAIO), PREMISSAS_ENSAIO)
    print(json.dumps(ri["resumo"], ensure_ascii=False, indent=1))
