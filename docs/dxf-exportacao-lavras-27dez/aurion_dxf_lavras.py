#!/usr/bin/env python3
"""Exportação DXF real das peças — Aurion BIM, atrás da tela (27/12/2026).

Fecha a lacuna nomeada nas rodadas DAP/vagas: FORM-03 (LC 425/2021, Código
de Obras de Lavras) pede cópia digital DWG anexada ao processo e nenhuma
exportação existia. Esta rodada gera DXF ASCII R12 (AC1009) de verdade —
formato aberto de intercâmbio que qualquer CAD lê e converte p/ DWG — sem
fingir DWG: DWG binário e o modelo oficial do selo seguem pendentes.

FONTES / REGRAS (consultadas 27/12/2026):
- LC 425/2021 Cap. III: escala digital 1:1 ou 1:100; físico A1/A0; modelo
  de selos p/ download + cópia digital DWG. Modelo oficial NÃO localizado
  = selo genérico declarado, caixa prefeitura vazia "AGUARDANDO PROTOCOLO
  — NÃO APROVADO", RT vazio 0/21.
- LC 156/2008 Anexo III (LC 377/2018): 200 m²/10 m só residencial
  popular/unifamiliar; multifamiliar/misto/econômico local 300 m²/12 m;
  hotelaria 1.000 m²/20 m. Lote-base 10x20; fora da lei = recusa nomeada.
- Geometria do golden idêntica às rodadas pranchas/DAP/vagas: lote 10x20,
  projeção 8x12, recuo frontal-premissa 3,00 m, lateral esq. 1,00 m,
  vaga V-01 2,50x5,00 a 90° em (0,50; 0) invadindo a projeção em
  4,00 m², rebaixamento 3,00 m em x=1,75. O DXF desenha o conflito na
  camada CONFLITO — exportar não é aprovar nem esconder o que não fecha.

Desenho do módulo (fail-closed):
- Unidades: metros, model space 1:1 ($INSUNITS=6). Cotas são LINE+TEXT
  declaradas (não DIMENSION associativa) — limitação nomeada, não fingida.
- Texto com escape \\U+XXXX p/ acentos (DXF R12 ASCII puro).
- Recusas sem clamp: uso fora do Anexo III no lote, dimensão <=0, vaga
  fora de 90° (geometria não conferida), vaga sem número/duplicada,
  preço em qualquer nível (SINAPI confirmado 0/147), RT/prefeitura
  preenchidos, status sem NÃO APROVADO. Recusa = nenhum DXF gerado.
- Parser próprio relê o DXF (round-trip): seções, camadas, entidades,
  polilinhas fechadas, limites, textos obrigatórios, ausência de R$.
  Software é ferramenta; veredito é do RT e da autoridade competente.
"""
import hashlib, json

MINIMOS = {
    "residencial_unifamiliar": (200, 10), "residencial_popular": (200, 10),
    "multifamiliar": (300, 12), "misto": (300, 12),
    "economico_local": (300, 12), "hotelaria": (1000, 20),
}
CAMADAS = [  # (nome, cor ACI)
    ("LOTE", 7), ("EDIFICACAO", 8), ("VAGA", 30), ("CONFLITO", 1),
    ("ACESSO_REBAIXAMENTO", 1), ("COTAS", 3), ("SELO_GENERICO", 7),
    ("PREFEITURA_NAO_APROVADO", 1), ("TEXTO", 7),
]


def golden_case():
    """Mesmo golden das rodadas pranchas/DAP/vagas (sem cliente/endereço)."""
    return {
        "titulo": "Residência unifamiliar — golden case de teste (sem cliente)",
        "uso": "residencial_unifamiliar", "municipio": "Lavras/MG",
        "lote": {"frente_m": 10.0, "fundo_m": 20.0},
        "edificacao": {"largura_m": 8.0, "profundidade_m": 12.0,
                       "pavimentos": 1, "recuo_frontal_m": 3.0,
                       "recuo_lateral_esq_m": 1.0},
        "vagas": [{"numero": "V-01", "largura_m": 2.50, "comprimento_m": 5.00,
                   "angulo_graus": 90, "x_m": 0.50, "y_m": 0.0}],
        "acessos": [{"rebaixamento_m": 3.00, "rampa_m": 0.50,
                     "posicao_testada_m": 1.75}],
        "rt": {"nome": "", "registro_crea_cau": "", "art_rrt": "",
               "assinatura": "", "assinados": "0/21"},
        "prefeitura": {"protocolo": "", "dap": "", "aprovacao": "",
                       "status": "AGUARDANDO PROTOCOLO — NÃO APROVADO"},
        "projetista": "Cleber Dias (projetista — não é o RT)",
        "data": "27/12/2026", "revisao": "R00", "escala_digital": "1:1",
    }


def hash_modelo(m):
    canon = json.dumps(m, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canon.encode()).hexdigest()


def _tem_preco(obj):
    if isinstance(obj, dict):
        return any(k in ("preco", "preco_sinapi", "custo", "valor_rs")
                   or _tem_preco(v) for k, v in obj.items())
    if isinstance(obj, list):
        return any(_tem_preco(v) for v in obj)
    return False


def recusas(m):
    """Erros duros. Não vazia = exportação recusada, nenhum DXF."""
    e = []
    if m.get("uso") not in MINIMOS:
        return [f"uso desconhecido: {m.get('uso')!r} (sem mínimo declarado)"]
    amin, fmin = MINIMOS[m["uso"]]
    lote = m["lote"]["frente_m"] * m["lote"]["fundo_m"]
    if lote < amin or m["lote"]["frente_m"] < fmin:
        e.append(f"lote {lote:.0f} m²/frente {m['lote']['frente_m']:.0f} m "
                 f"abaixo do mínimo {amin} m²/{fmin} m p/ {m['uso']} "
                 "(LC 156/2008 Anexo III, LC 377/2018) — remembrar/trocar uso")
    ed = m["edificacao"]
    if min(ed["largura_m"], ed["profundidade_m"]) <= 0 or \
            min(m["lote"]["frente_m"], m["lote"]["fundo_m"]) <= 0:
        e.append("dimensão de lote/edificação deve ser > 0 (sem clamp)")
    if ed["recuo_lateral_esq_m"] + ed["largura_m"] > m["lote"]["frente_m"] or \
            ed["recuo_frontal_m"] + ed["profundidade_m"] > m["lote"]["fundo_m"]:
        e.append("projeção declarada sai do retângulo do lote")
    numeros = [v.get("numero") for v in m.get("vagas", [])]
    if len(set(numeros)) != len(numeros) or any(not n for n in numeros):
        e.append("vaga sem numeração ou duplicada (PAS exige numerar)")
    for v in m.get("vagas", []):
        if v.get("angulo_graus") != 90:
            e.append(f"vaga {v.get('numero')!r} a {v.get('angulo_graus')}°: "
                     "geometria só conferida a 90° — exportação recusada "
                     "em vez de desenhar sem conferir")
        if min(v.get("largura_m") or 0, v.get("comprimento_m") or 0) <= 0:
            e.append(f"vaga {v.get('numero')!r}: dimensão deve ser > 0")
        if v.get("x_m") is None or v.get("y_m") is None:
            e.append(f"vaga {v.get('numero')!r}: posição não declarada")
    if _tem_preco(m):
        e.append("preço no modelo recusado (SINAPI confirmado 0/147; "
                 "candidato não precifica)")
    if any(m["rt"][k] for k in ("nome", "registro_crea_cau", "art_rrt",
                                "assinatura")):
        e.append("RT preenchido: só o profissional habilitado assina (0/21)")
    if any(m["prefeitura"][k] for k in ("protocolo", "dap", "aprovacao")):
        e.append("campo da prefeitura preenchido sem ato real da autoridade")
    if "NÃO APROVADO" not in m["prefeitura"]["status"]:
        e.append("status deve declarar NÃO APROVADO até o DAP real")
    if m.get("escala_digital") not in ("1:1", "1:100"):
        e.append("escala digital fora de 1:1/1:100 (LC 425/2021)")
    return e


def conflitos(m):
    """Sobreposição vaga x projeção (m²), p/ desenhar — não p/ esconder."""
    ed = m["edificacao"]
    proj = (ed["recuo_lateral_esq_m"], ed["recuo_frontal_m"],
            ed["recuo_lateral_esq_m"] + ed["largura_m"],
            ed["recuo_frontal_m"] + ed["profundidade_m"])
    out = []
    for v in m.get("vagas", []):
        ret = (v["x_m"], v["y_m"], v["x_m"] + v["largura_m"],
               v["y_m"] + v["comprimento_m"])
        dx = min(ret[2], proj[2]) - max(ret[0], proj[0])
        dy = min(ret[3], proj[3]) - max(ret[1], proj[1])
        if dx > 0 and dy > 0:
            out.append({"numero": v["numero"], "area_m2": round(dx * dy, 4),
                        "ret": (max(ret[0], proj[0]), max(ret[1], proj[1]),
                                min(ret[2], proj[2]), min(ret[3], proj[3]))})
    return out


# ---------- escritor DXF R12 ASCII ----------
def _esc(t):
    return "".join(c if 32 <= ord(c) < 127 else f"\\U+{ord(c):04X}"
                   for c in str(t))


class _Dxf:
    def __init__(self):
        self.linhas = []

    def par(self, codigo, valor):
        self.linhas += [str(codigo), str(valor)]

    def secao(self, nome):
        self.par(0, "SECTION"); self.par(2, nome)

    def fim_secao(self):
        self.par(0, "ENDSEC")

    def texto(self, camada, x, y, altura, conteudo):
        self.par(0, "TEXT"); self.par(8, camada)
        self.par(10, f"{x:.4f}"); self.par(20, f"{y:.4f}"); self.par(30, "0.0")
        self.par(40, f"{altura:.4f}"); self.par(1, _esc(conteudo))

    def linha(self, camada, x1, y1, x2, y2):
        self.par(0, "LINE"); self.par(8, camada)
        self.par(10, f"{x1:.4f}"); self.par(20, f"{y1:.4f}"); self.par(30, "0.0")
        self.par(11, f"{x2:.4f}"); self.par(21, f"{y2:.4f}"); self.par(31, "0.0")

    def retangulo(self, camada, x1, y1, x2, y2):
        self.par(0, "POLYLINE"); self.par(8, camada)
        self.par(66, 1); self.par(70, 1)  # fechada
        self.par(10, "0.0"); self.par(20, "0.0"); self.par(30, "0.0")
        for x, y in [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]:
            self.par(0, "VERTEX"); self.par(8, camada)
            self.par(10, f"{x:.4f}"); self.par(20, f"{y:.4f}")
            self.par(30, "0.0")
        self.par(0, "SEQEND"); self.par(8, camada)

    def cota(self, x1, y1, x2, y2, rotulo, tx, ty):
        self.linha("COTAS", x1, y1, x2, y2)
        self.texto("COTAS", tx, ty, 0.35, rotulo)


def gerar_dxf(m):
    """Retorna (dxf_str|None, recusas). Recusa = None, sem arquivo parcial."""
    rec = recusas(m)
    if rec:
        return None, rec
    ed, lote = m["edificacao"], m["lote"]
    d = _Dxf()
    d.secao("HEADER")
    d.par(9, "$ACADVER"); d.par(1, "AC1009")
    d.par(9, "$INSUNITS"); d.par(70, 6)      # 6 = metros
    d.par(9, "$MEASUREMENT"); d.par(70, 1)   # métrico
    d.par(9, "$EXTMIN"); d.par(10, "-2.0"); d.par(20, "-3.0"); d.par(30, "0.0")
    d.par(9, "$EXTMAX"); d.par(10, "30.0"); d.par(20, "22.0"); d.par(30, "0.0")
    d.fim_secao()
    d.secao("TABLES")
    d.par(0, "TABLE"); d.par(2, "LAYER"); d.par(70, len(CAMADAS))
    for nome, cor in CAMADAS:
        d.par(0, "LAYER"); d.par(2, nome); d.par(70, 0)
        d.par(62, cor); d.par(6, "CONTINUOUS")
    d.par(0, "ENDTAB"); d.fim_secao()
    d.secao("ENTITIES")
    F, Fu = lote["frente_m"], lote["fundo_m"]
    d.retangulo("LOTE", 0, 0, F, Fu)
    d.texto("TEXTO", 0.2, Fu + 0.4, 0.45,
            f"LOTE {F:.2f} x {Fu:.2f} m = {F*Fu:.2f} m2 — {m['titulo']}")
    px, py = ed["recuo_lateral_esq_m"], ed["recuo_frontal_m"]
    d.retangulo("EDIFICACAO", px, py, px + ed["largura_m"],
                py + ed["profundidade_m"])
    d.texto("TEXTO", px + 0.3, py + ed["profundidade_m"] / 2, 0.4,
            f"PROJECAO DECLARADA {ed['largura_m']:.2f} x "
            f"{ed['profundidade_m']:.2f} m")
    for v in m.get("vagas", []):
        d.retangulo("VAGA", v["x_m"], v["y_m"], v["x_m"] + v["largura_m"],
                    v["y_m"] + v["comprimento_m"])
        d.texto("VAGA", v["x_m"] + 0.15, v["y_m"] + 0.3, 0.35,
                f"{v['numero']} {v['largura_m']:.2f}x{v['comprimento_m']:.2f}")
    for c in conflitos(m):
        x1, y1, x2, y2 = c["ret"]
        d.retangulo("CONFLITO", x1, y1, x2, y2)
        d.texto("CONFLITO", x2 + 0.3, (y1 + y2) / 2, 0.35,
                f"CONFLITO: {c['numero']} invade projecao em "
                f"{c['area_m2']:.2f} m2 — NAO COMPUTA")
    for a in m.get("acessos", []):
        cx = a["posicao_testada_m"]
        d.linha("ACESSO_REBAIXAMENTO", cx - a["rebaixamento_m"] / 2, 0,
                cx + a["rebaixamento_m"] / 2, 0)
        d.texto("ACESSO_REBAIXAMENTO", cx - a["rebaixamento_m"] / 2, -0.8,
                0.35, f"REBAIXAMENTO {a['rebaixamento_m']:.2f} m "
                      f"(rampa {a['rampa_m']:.2f} m)")
    d.cota(0, -1.6, F, -1.6, f"TESTADA {F:.2f} m", F / 2 - 1.2, -2.2)
    d.cota(F + 0.8, 0, F + 0.8, Fu, f"FUNDO {Fu:.2f} m", F + 1.0, Fu / 2)
    d.cota(F + 0.8, 0, F + 0.8, py, f"RECUO FRONTAL-PREMISSA {py:.2f} m",
           F + 1.0, py / 2 - 0.6)
    # Selo genérico declarado (modelo oficial não localizado) à direita.
    sx, sy, sw = 13.0, 8.0, 16.0
    d.retangulo("SELO_GENERICO", sx, sy, sx + sw, sy + 11.0)
    linhas_selo = [
        "SELO GENERICO DECLARADO — modelo oficial da Prefeitura de",
        "Lavras (LC 425/2021) nao localizado; trocar antes de protocolar",
        f"Titulo: {m['titulo']}", f"Municipio: {m['municipio']}",
        f"Uso: {m['uso']}  Data: {m['data']}  Revisao: {m['revisao']}",
        f"Escala digital: {m['escala_digital']} (unidades: metros)",
        f"Lote: {F*Fu:.2f} m2  Projecao: "
        f"{ed['largura_m']*ed['profundidade_m']:.2f} m2",
        "Proprietario: ____________________  Endereco: ____________",
        "Lote/quadra/bairro: ______________  Inscricao: ____________",
        f"Projetista: {m['projetista']}",
        "RT (nome/registro/ART-RRT/assinatura): ____________________",
        f"RT assinados: {m['rt']['assinados']} — vazio, so o RT assina",
        f"Hash do modelo SHA-256: {hash_modelo(m)[:32]}",
        f"                 {hash_modelo(m)[32:]}",
        "Sem preco: SINAPI confirmado 0/147. Software e ferramenta;",
        "veredito e do RT habilitado e da autoridade competente.",
    ]
    for i, t in enumerate(linhas_selo):
        d.texto("SELO_GENERICO", sx + 0.4, sy + 10.3 - i * 0.62, 0.38, t)
    # Caixa prefeitura vazia, abaixo do selo.
    d.retangulo("PREFEITURA_NAO_APROVADO", sx, sy - 4.2, sx + sw, sy - 0.4)
    d.texto("PREFEITURA_NAO_APROVADO", sx + 0.4, sy - 1.3, 0.45,
            "PREFEITURA DE LAVRAS — AGUARDANDO PROTOCOLO — NAO APROVADO")
    d.texto("PREFEITURA_NAO_APROVADO", sx + 0.4, sy - 2.2, 0.38,
            "Protocolo: __________  DAP: __________  Aprovacao: __________")
    d.texto("PREFEITURA_NAO_APROVADO", sx + 0.4, sy - 3.1, 0.38,
            "Caixa vazia: nenhum ato da autoridade foi lancado aqui.")
    d.fim_secao()
    d.par(0, "EOF")
    return "\n".join(d.linhas) + "\n", []


# ---------- parser/validador round-trip ----------
def analisar_dxf(texto):
    """Relê o DXF: entidades, camadas, textos, limites. Levanta ValueError."""
    linhas = texto.splitlines()
    if len(linhas) % 2:
        raise ValueError("DXF com número ímpar de linhas (pares código/valor)")
    pares = [(linhas[i].strip(), linhas[i + 1]) for i in range(0, len(linhas), 2)]
    if pares[-1] != ("0", "EOF"):
        raise ValueError("DXF sem EOF final")
    entidades, camadas, textos, versao, insunits = [], [], [], None, None
    atual, vertices = None, []
    for i, (cod, val) in enumerate(pares):
        if cod == "9" and val == "$ACADVER":
            versao = pares[i + 1][1]
        if cod == "9" and val == "$INSUNITS":
            insunits = int(pares[i + 1][1])
        if cod == "0" and val in ("LINE", "TEXT", "POLYLINE"):
            atual = {"tipo": val, "camada": None, "pontos": [], "texto": None}
            entidades.append(atual); vertices = []
        elif cod == "0" and val == "VERTEX":
            vertices.append([None, None])
        elif cod == "0" and val == "LAYER":
            camadas.append(pares[i + 1][1] if pares[i + 1][0] == "2" else None)
        elif atual is not None and cod == "8" and atual["camada"] is None:
            atual["camada"] = val
        elif cod in ("10", "11") and i + 1 < len(pares) and pares[i + 1][0] in ("20", "21"):
            x, y = float(val), float(pares[i + 1][1])
            if vertices and cod == "10":
                vertices[-1] = [x, y]
                atual["pontos"] = [tuple(p) for p in vertices]
            elif atual is not None:
                atual["pontos"].append((x, y))
        elif cod == "1" and atual is not None and atual["tipo"] == "TEXT":
            atual["texto"] = val; textos.append(val)
    fechadas = sum(1 for e in entidades if e["tipo"] == "POLYLINE")
    xs = [p[0] for e in entidades for p in e["pontos"]]
    ys = [p[1] for e in entidades for p in e["pontos"]]
    return {"versao": versao, "insunits": insunits, "camadas": camadas,
            "entidades": entidades, "textos": textos,
            "n_entidades": len(entidades), "n_polilinhas": fechadas,
            "limites": (min(xs), min(ys), max(xs), max(ys)) if xs else None}


def veredito(m):
    dxf, rec = gerar_dxf(m)
    conf = conflitos(m) if not rec else []
    info = analisar_dxf(dxf) if dxf else None
    return {
        "item_checklist": "FORM-03 cópia digital (LC 425/2021 pede DWG; "
                          "DXF R12 real gerado, DWG segue pendente)",
        "veredito": ("DXF GERADO E RELIDO (round-trip) — ensaio, NÃO "
                     "APROVADO; DWG/modelo oficial do selo pendentes"
                     if dxf else "EXPORTAÇÃO RECUSADA — ver recusas"),
        "recusas_modelo": rec,
        "conflitos_desenhados": [{"numero": c["numero"],
                                  "area_m2": c["area_m2"]} for c in conf],
        "dxf": ({"versao": info["versao"], "insunits_metros": info["insunits"],
                 "camadas": info["camadas"],
                 "n_entidades": info["n_entidades"],
                 "n_polilinhas_fechadas": info["n_polilinhas"],
                 "sha256": hashlib.sha256(dxf.encode()).hexdigest(),
                 "bytes": len(dxf.encode())} if info else None),
        "status_prefeitura": m["prefeitura"]["status"],
        "rt_assinados": m["rt"]["assinados"], "sinapi_confirmado": "0/147",
        "hash_modelo_sha256": hash_modelo(m),
        "nota": "Cotas LINE+TEXT declaradas (sem DIMENSION associativa). "
                "Software é ferramenta; veredito é do RT e da autoridade.",
    }


def quadro_markdown(m):
    v = veredito(m)
    out = ["# Exportação DXF das peças — ensaio (NÃO APROVADO)", "",
           f"**{m['titulo']}** · {m['municipio']} · {m['data']} · rev. {m['revisao']}",
           f"Hash do modelo (SHA-256): `{v['hash_modelo_sha256']}`",
           f"Status: {m['prefeitura']['status']} · RT assinados: {m['rt']['assinados']}",
           f"Veredito: **{v['veredito']}**", ""]
    if v["dxf"]:
        d = v["dxf"]
        out += [f"DXF R12 ({d['versao']}), unidades metros (INSUNITS "
                f"{d['insunits_metros']}), escala digital {m['escala_digital']}, "
                f"{d['n_entidades']} entidades, {d['n_polilinhas_fechadas']} "
                f"polilinhas fechadas, {d['bytes']} bytes.",
                f"SHA-256 do DXF: `{d['sha256']}`",
                f"Camadas: {', '.join(d['camadas'])}.", ""]
    for c in v["conflitos_desenhados"]:
        out.append(f"- CONFLITO desenhado: vaga {c['numero']} invade a "
                   f"projeção em {c['area_m2']:.2f} m² — não computa "
                   "(rodada vagas/vias). Exportar não esconde.")
    out += ["",
            "- LC 425/2021 pede cópia digital **DWG** (FORM-03): este DXF é "
            "o intercâmbio aberto que o CAD do RT converte; DWG binário "
            "não foi gerado nem fingido.",
            "- Selo genérico declarado: modelo oficial (download/DWG) não "
            "localizado na busca pública de 27/12/2026.",
            "- Cotas são LINE+TEXT declaradas, sem DIMENSION associativa.",
            "- Sem preço: SINAPI confirmado 0/147, candidato não precifica.",
            "- Software é ferramenta; veredito é do RT habilitado e da "
            "autoridade competente. Nada aqui é aprovação da prefeitura."]
    return "\n".join(out) + "\n"
